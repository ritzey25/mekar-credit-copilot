"""Steps 3 and 4, Check and Flag. Every check and every number is code. The model is never asked."""
import re
from datetime import date

from rapidfuzz import fuzz

from .products import PRODUCTS

SEV_ORDER = {"Blocker": 0, "High": 1, "Medium": 2, "Info": 3}
TITLES = r"\b(h|hj|dr|drs|dra|ir|prof|s ?e|s ?h|s ?kom|s ?t|m ?m|m ?kn|m ?si|s ?pd)\b"


def person_key(name):
    s = re.sub(r"[^a-z ]", " ", str(name).lower())
    return re.sub(r"\s+", " ", re.sub(TITLES, " ", s)).strip()


def entity_key(name):
    s = re.sub(r"[^a-z0-9 ]", " ", str(name).lower())
    s = re.sub(r"\b(pt|tbk|cv|persero)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def d(iso):
    return date.fromisoformat(str(iso)[:10])


def add_months(dt, n):
    m = dt.month - 1 + n
    y, m = dt.year + m // 12, m % 12 + 1
    return date(y, m, min(dt.day, 28))


class Ctx:
    def __init__(self, extraction, manifest, history):
        self.x, self.m, self.h = extraction, manifest, history
        self.flags, self.passed, self.confirm = [], [], []

    def f(self, slot, *path):
        """Field dict if present and verified; unverified fields go to the 'Confirm value' list."""
        node = self.x["slots"].get(slot, {}).get("fields", {})
        for k in path:
            node = node.get(k) if isinstance(node, dict) else None
        if not isinstance(node, dict) or node.get("v") in (None, ""):
            return None
        if not node.get("ok", True):
            self.confirm.append({"slot": slot, "field": ".".join(path), "q": node.get("q"), "p": node.get("p")})
            return None
        return node

    def v(self, slot, *path):
        n = self.f(slot, *path)
        return n["v"] if n else None

    def persons(self, slot):
        out = []
        for p in self.x["slots"].get(slot, {}).get("fields", {}).get("persons", []) or []:
            if p.get("name", {}).get("v") and p["name"].get("ok", True):
                out.append(p)
        return out

    def ev(self, slot, node, label=None):
        s = self.x["slots"].get(slot, {})
        return {"slot": slot, "file": s.get("file"), "p": node.get("p") if node else None,
                "q": node.get("q") if node else None, "label": label or slot}

    def flag(self, check, sev, target, title, detail, evidence, group=None):
        self.flags.append({"check": check, "severity": sev, "target": target, "group": group or target,
                           "title": title, "detail": detail, "evidence": evidence})

    def ok(self, check, what):
        self.passed.append({"check": check, "what": what})


# ------------------------------------------------------------------ common checks
def completeness(c):
    for slot, label, required, *extra in PRODUCTS[c.m["product"]]:
        if slot in c.m["files"]:
            c.ok("DOC_PRESENT", label)
        elif required:
            why = ("Tim kredit Mekar meminta dokumen ini untuk menilai kesehatan keuangan dan menghitung plafon."
                   if extra else "RIPLAY mewajibkan dokumen ini.")
            c.flag("DOC_PRESENT", "High", slot, f"Dokumen wajib tidak ada: {label}",
                   why + " Minta mitra mengirimkan dokumen.", [], group="missing:" + slot)
        else:
            c.flag("DOC_PRESENT", "Medium", slot, f"Dokumen opsional tidak ada: {label}",
                   "Tanpa dokumen ini, syarat dengan pembeli tidak dapat diperiksa.", [], group="missing:" + slot)


def hidden_text(c):
    for slot, items in c.x.get("hidden_text", {}).items():
        for it in items:
            c.flag("HIDDEN_TEXT", "High", slot, "Teks tersembunyi di dalam dokumen",
                   "Ada teks putih atau berukuran sangat kecil yang tidak terlihat oleh manusia. Teks ini dibuang "
                   "sebelum dibaca AI. Isinya menyerupai instruksi, sehingga perlu diperiksa tim anti-fraud.",
                   [{"slot": slot, "file": c.x["slots"][slot]["file"], "p": it["p"], "q": it["q"][:220],
                     "label": "Teks tersembunyi"}])
    if not c.x.get("hidden_text"):
        c.ok("HIDDEN_TEXT", "Tidak ada teks tersembunyi")


def formats(c):
    nib = c.f("nib", "nib")
    if nib:
        digits = re.sub(r"\D", "", str(nib["v"]))
        if len(digits) != 13:
            c.flag("NIB_FORMAT", "Medium", "nib", f"Format NIB tidak valid ({len(digits)} digit)",
                   "NIB seharusnya 13 digit. Minta salinan NIB terbaru dari OSS.", [c.ev("nib", nib, "NIB")])
        else:
            c.ok("NIB_FORMAT", "NIB 13 digit")
    npwp = c.f("npwp", "npwp")
    if npwp:
        digits = re.sub(r"\D", "", str(npwp["v"]))
        if len(digits) != 16:
            c.flag("NPWP_FORMAT", "Medium", "npwp", f"Format NPWP tidak valid ({len(digits)} digit)",
                   "NPWP saat ini 16 digit.", [c.ev("npwp", npwp, "NPWP")])
        else:
            c.ok("NPWP_FORMAT", "NPWP 16 digit")
    skdu = c.v("skdu", "valid_until")
    if skdu:
        app_date = d(c.m["application"]["planned_disbursement"])
        if d(skdu) < app_date:
            c.flag("SKDU_VALID", "Medium", "skdu", "SKDU sudah tidak berlaku", f"Berlaku sampai {skdu}.",
                   [c.ev("skdu", c.f("skdu", "valid_until"), "SKDU")])
        else:
            c.ok("SKDU_VALID", "SKDU masih berlaku")


def entity_names(c):
    applicant = entity_key(c.m["application"]["applicant"])
    sources = [("akta", "entity_name"), ("akta_pendirian", "entity_name"), ("akta_perubahan", "entity_name"),
               ("nib", "entity_name"), ("npwp", "entity_name"), ("skdu", "entity_name"),
               ("company_profile", "entity_name"), ("invoice", "seller_name"), ("mou", "party_seller"),
               ("bank_statement", "holder")]
    bad = []
    for slot, key in sources:
        n = c.f(slot, key)
        if n and entity_key(n["v"]) != applicant:
            bad.append(c.ev(slot, n, f"{slot}: nama badan usaha"))
    if bad:
        c.flag("ENTITY_NAME_MATCH", "High", "entity", "Nama badan usaha tidak sama di semua dokumen",
               f"Nama pemohon: {c.m['application']['applicant']}.", bad)
    else:
        c.ok("ENTITY_NAME_MATCH", "Nama badan usaha sama di semua dokumen")


def nik_structure(c):
    for p in c.persons("ktp"):
        name, nik, birth, gender = p["name"], p.get("nik", {}), p.get("birth", {}), p.get("gender", {})
        if not all(x.get("ok", True) and x.get("v") for x in (nik, birth, gender)):
            continue
        digits = re.sub(r"\D", "", str(nik["v"]))
        problems = []
        if len(digits) != 16:
            problems.append(f"NIK {len(digits)} digit, seharusnya 16")
        else:
            dd, mm, yy = int(digits[6:8]), int(digits[8:10]), int(digits[10:12])
            female = "PEREMPUAN" in str(gender["v"]).upper()
            day = dd - 40 if dd > 40 else dd
            b = d(birth["v"])
            if (day, mm, yy) != (b.day, b.month, b.year % 100):
                problems.append(f"digit tanggal lahir di NIK ({day:02d}-{mm:02d}-{yy:02d}) tidak sama dengan tanggal lahir tercetak ({b:%d-%m-%y})")
            if (dd > 40) != female:
                problems.append("kode jenis kelamin di NIK tidak sama dengan jenis kelamin tercetak")
        tgt = person_key(name["v"])
        if problems:
            c.flag("NIK_MATCHES_KTP", "High", tgt, f"NIK tidak konsisten: {name['v']}", "; ".join(problems) + ".",
                   [c.ev("ktp", nik, "NIK"), c.ev("ktp", birth, "Tanggal lahir"), c.ev("ktp", gender, "Jenis kelamin")],
                   group="person:" + tgt)
        else:
            c.ok("NIK_MATCHES_KTP", name["v"])


def board(c):
    """Latest akta is the reference. Structure, KTP and CV must name the same people per role."""
    ref_slot = "akta_perubahan" if "akta_perubahan" in c.x["slots"] else "akta"
    ref = c.persons(ref_slot)
    ktp = {person_key(p["name"]["v"]): p for p in c.persons("ktp")}
    others = {s: c.persons(s) for s in ("structure", "cv") if s in c.x["slots"]}
    mismatched_roles = set()
    for s, people in others.items():
        for r in ref:
            role = str(r.get("role", {}).get("v", "")).lower()
            same_role = [p for p in people if str(p.get("role", {}).get("v", "")).lower() == role]
            if not same_role:
                continue
            o = max(same_role, key=lambda p: fuzz.ratio(person_key(r["name"]["v"]), person_key(p["name"]["v"])))
            score = fuzz.ratio(person_key(r["name"]["v"]), person_key(o["name"]["v"]))
            if score < 85 and role not in mismatched_roles:
                mismatched_roles.add(role)
                c.flag("BOARD_MATCHES_AKTA", "High", role, f"{r['role']['v']} di akta berbeda dengan dokumen lain",
                       f"Akta terbaru menyebut {r['name']['v']}, sedangkan {s} menyebut {o['name']['v']}. "
                       "Minta akta perubahan terbaru atau bukti RAT.",
                       [c.ev(ref_slot, r["name"], "Akta terbaru"), c.ev(s, o["name"], s.upper())], group="role:" + role)
            elif 85 <= score < 100:
                tgt = person_key(r["name"]["v"])
                if not any(f["check"] == "NAME_SPELLING" and f["target"] == tgt for f in c.flags):
                    c.flag("NAME_SPELLING", "Info", tgt, f"Variasi ejaan nama: {r['name']['v']}",
                           f"{s} menulis {o['name']['v']}. Kemungkinan salah ketik; cukup dicatat.",
                           [c.ev(ref_slot, r["name"], "Akta"), c.ev(s, o["name"], s.upper())], group="person:" + tgt)
    for r in ref:
        role = str(r.get("role", {}).get("v", "")).lower()
        k = person_key(r["name"]["v"])
        if role in mismatched_roles:
            continue  # same root cause as the role mismatch above
        best = max((fuzz.ratio(k, kk) for kk in ktp), default=0)
        if best < 85:
            c.flag("PERSON_HAS_KTP", "High", k, f"KTP tidak ada: {r['name']['v']} ({r['role']['v']})",
                   "Akta mencantumkan orang ini, tetapi KTP-nya tidak ada di paket. RIPLAY mewajibkan KTP seluruh pengurus.",
                   [c.ev(ref_slot, r["name"], "Akta")], group="person:" + k)
        else:
            c.ok("PERSON_HAS_KTP", r["name"]["v"])
    if not mismatched_roles:
        c.ok("BOARD_MATCHES_AKTA", "Susunan pengurus sama dengan akta")


def history_link(c):
    known = {re.sub(r"\D", "", p["nik"]): p for p in c.h.get("persons", [])}
    hit = False
    for p in c.persons("ktp"):
        nik = p.get("nik", {})
        h = known.get(re.sub(r"\D", "", str(nik.get("v", ""))))
        if h and nik.get("ok", True):
            hit = True
            tgt = person_key(p["name"]["v"])
            c.flag("HISTORY_LINK", "High", tgt, f"Terkait pengajuan bermasalah: {p['name']['v']}",
                   f"NIK yang sama tercatat sebagai {h['role']} {h['entity']} pada pengajuan {h['application_id']} "
                   f"({h['date']}): {h['status']}.",
                   [c.ev("ktp", nik, "NIK di paket ini"),
                    {"slot": "history", "file": None, "p": None, "q": f"{h['application_id']} - {h['entity']} - {h['status']}",
                     "label": "Riwayat Mekar"}], group="person:" + tgt)
    if not hit:
        c.ok("HISTORY_LINK", "Tidak ada keterkaitan dengan pengajuan bermasalah")


# ------------------------------------------------------------------ invoice checks
def invoice_checks(c):
    inv = {k: c.f("invoice", k) for k in ("invoice_number", "invoice_date", "due_date", "total_amount", "buyer_name", "seller_name")}
    mou = {k: c.f("mou", k) for k in ("mou_date", "valid_until", "max_invoice_amount", "party_buyer")}
    app = c.m["application"]

    if inv["buyer_name"] and mou["party_buyer"]:
        if entity_key(inv["buyer_name"]["v"]) != entity_key(mou["party_buyer"]["v"]):
            c.flag("INV_BUYER_MATCHES_MOU", "High", "invoice", "Pembeli di invoice berbeda dengan pembeli di MOU",
                   "Nama badan hukum harus sama persis; nama yang mirip bisa jadi perusahaan lain.",
                   [c.ev("invoice", inv["buyer_name"], "Invoice"), c.ev("mou", mou["party_buyer"], "MOU")])
        else:
            c.ok("INV_BUYER_MATCHES_MOU", "Pembeli sama dengan MOU")
    if inv["invoice_date"] and mou["mou_date"] and mou["valid_until"]:
        idt = d(inv["invoice_date"]["v"])
        if not d(mou["mou_date"]["v"]) <= idt <= d(mou["valid_until"]["v"]):
            c.flag("INV_DATE_WITHIN_MOU", "High", "invoice", "Invoice diterbitkan di luar masa berlaku MOU",
                   f"Tanggal invoice {idt}, MOU berlaku sampai {mou['valid_until']['v']}.",
                   [c.ev("invoice", inv["invoice_date"], "Invoice"), c.ev("mou", mou["valid_until"], "MOU")])
        else:
            c.ok("INV_DATE_WITHIN_MOU", "Invoice dalam masa berlaku MOU")
    if inv["total_amount"] and mou["max_invoice_amount"]:
        if int(inv["total_amount"]["v"]) > int(mou["max_invoice_amount"]["v"]):
            c.flag("INV_AMOUNT_WITHIN_MOU_CAP", "High", "invoice", "Nilai invoice melebihi batas per invoice di MOU",
                   f"Invoice Rp{int(inv['total_amount']['v']):,} > batas Rp{int(mou['max_invoice_amount']['v']):,}.".replace(",", "."),
                   [c.ev("invoice", inv["total_amount"], "Invoice"), c.ev("mou", mou["max_invoice_amount"], "MOU")])
        else:
            c.ok("INV_AMOUNT_WITHIN_MOU_CAP", "Nilai invoice dalam batas MOU")
    if inv["invoice_number"]:
        seller = entity_key(app["applicant"])
        hit = next((h for h in c.h.get("funded_invoices", []) if norm_no(h["invoice_number"]) == norm_no(inv["invoice_number"]["v"])
                    and entity_key(h["seller"]) == seller), None)
        if hit:
            c.flag("INV_NOT_ALREADY_FUNDED", "Blocker", "invoice", "Invoice ini sudah pernah didanai Mekar",
                   f"Nomor invoice sama didanai pada {hit['funded_on']} ({hit['application_id']}, {hit['status']}). "
                   "Indikasi pendanaan ganda. Eskalasi ke anti-fraud.",
                   [c.ev("invoice", inv["invoice_number"], "Invoice baru"),
                    {"slot": "history", "file": None, "p": None,
                     "q": f"{hit['invoice_number']} - {hit['seller']} - didanai {hit['funded_on']}", "label": "Riwayat pendanaan Mekar"}])
        else:
            c.ok("INV_NOT_ALREADY_FUNDED", "Nomor invoice belum pernah didanai Mekar")
    if inv["due_date"]:
        maturity = add_months(d(app["planned_disbursement"]), app["tenor_months"])
        if d(inv["due_date"]["v"]) > maturity:
            c.flag("INV_DUE_WITHIN_TENOR", "Medium", "invoice", "Jatuh tempo invoice melewati jatuh tempo fasilitas",
                   f"Invoice jatuh tempo {inv['due_date']['v']}, fasilitas berakhir {maturity}. Sumber pelunasan belum masuk saat fasilitas jatuh tempo.",
                   [c.ev("invoice", inv["due_date"], "Invoice")])
        else:
            c.ok("INV_DUE_WITHIN_TENOR", "Jatuh tempo invoice dalam tenor fasilitas")
    if inv["total_amount"]:
        if app["requested_amount"] > 0.8 * int(inv["total_amount"]["v"]):
            c.flag("INV_ADVANCE_RATE", "Medium", "invoice", "Pengajuan di atas 80% nilai invoice",
                   "Asumsi kebijakan: uang muka maksimal 80% dari nilai invoice.", [c.ev("invoice", inv["total_amount"], "Invoice")])
        else:
            c.ok("INV_ADVANCE_RATE", "Pengajuan dalam 80% nilai invoice")


def norm_no(s):
    return re.sub(r"[^A-Z0-9]", "", str(s).upper())


def bank_checks(c):
    bs = c.x["slots"].get("bank_statement", {}).get("fields", {})
    rows = bs.get("rows") or []
    if not rows:
        return
    prev = c.v("bank_statement", "opening_balance")
    broke = None
    for r in rows:
        if prev is not None and prev + r["credit"] - r["debit"] != r["balance"]:
            broke = r
            break
        prev = r["balance"]
    if broke:
        c.flag("BANK_RUNNING_BALANCE", "High", "bank_statement", "Saldo berjalan rekening koran tidak konsisten",
               f"Pada {broke['date']}: saldo sebelumnya + kredit - debit tidak sama dengan saldo tercetak. "
               "Baris ini dibaca oleh kode dari lapisan teks, bukan oleh AI, jadi ini bukan salah baca. Indikasi baris diubah.",
               [{"slot": "bank_statement", "file": c.x["slots"]["bank_statement"]["file"], "p": broke["p"], "q": broke["q"],
                 "label": "Baris rekening koran"}])
    else:
        c.ok("BANK_RUNNING_BALANCE", f"{len(rows)} baris rekening koran konsisten")

    buyer = c.v("mou", "party_buyer") or c.v("invoice", "buyer_name")
    if buyer:
        paid = [r for r in rows if r["credit"] and fuzz.partial_ratio(entity_key(buyer).upper(), r["desc"].upper()) >= 90]
        if not paid:
            c.flag("BUYER_PAYMENTS_IN_BANK", "Medium", "bank_statement", "Tidak ada pembayaran dari pembeli di rekening koran",
                   f"Dalam {len(rows)} baris selama 6 bulan, tidak ada dana masuk dari {buyer}. Hubungan dagang dengan pembeli belum terbukti.",
                   [c.ev("mou", c.f("mou", "party_buyer"), "Pembeli di MOU")])
        else:
            c.ok("BUYER_PAYMENTS_IN_BANK", f"{len(paid)} pembayaran dari pembeli")

    rev = c.x["slots"].get("financials_3m", {}).get("fields", {}).get("revenue_by_month", {}) or {}
    total_rev, months, ev = 0, [], []
    for ym, node in rev.items():
        if node and node.get("ok", True) and node.get("v") is not None:
            total_rev += int(node["v"])
            months.append(ym)
            ev.append(c.ev("financials_3m", node, f"Pendapatan {ym}"))
    inflow = sum(r["credit"] for r in rows if r["date"][:7] in months)
    if total_rev and inflow:
        ratio = total_rev / inflow
        if ratio > 2.0 or ratio < 0.5:
            sev = "High"
        elif ratio > 1.4 or ratio < 0.7:
            sev = "Medium"
        else:
            sev = None
        if sev:
            c.flag("REVENUE_VS_BANK_INFLOW", sev, "financials", f"Pendapatan {ratio:.1f}x dana masuk di rekening koran".replace(".", ","),
                   f"Pendapatan {', '.join(months)}: Rp{total_rev:,}; dana masuk periode sama: Rp{inflow:,}.".replace(",", "."),
                   ev)
        else:
            c.ok("REVENUE_VS_BANK_INFLOW", f"Pendapatan {ratio:.2f}x dana masuk (wajar)".replace(".", ","))


def balance_sheets(c):
    for slot, a, l, e in [("financials_3m", "total_assets", "total_liabilities", "total_equity"),
                          ("financials_2y", "total_assets_2025", "total_liabilities_2025", "total_equity_2025"),
                          ("financials_koperasi", "total_assets_2025", "total_liabilities_2025", "total_equity_2025")]:
        va, vl, ve = c.v(slot, a), c.v(slot, l), c.v(slot, e)
        if None in (va, vl, ve):
            continue
        if int(va) != int(vl) + int(ve):
            c.flag("BALANCE_SHEET", "High", slot, "Neraca tidak seimbang", "Total aset tidak sama dengan liabilitas + ekuitas.",
                   [c.ev(slot, c.f(slot, a), "Aset"), c.ev(slot, c.f(slot, l), "Liabilitas"), c.ev(slot, c.f(slot, e), "Ekuitas")])
        else:
            c.ok("BALANCE_SHEET", slot)


NPL_LIMITS = (0.05, 0.10)  # assumption: above 5% Medium, above 10% High
RAT_MONTHS = 6             # assumption: RAT within 6 months after the book year ends
AGING = ("lancar", "dpk", "kurang_lancar", "diragukan", "macet")


def koperasi_financials(c):
    loans = c.f("financials_koperasi", "member_loans_2025")
    buckets = {k: c.v("loan_aging", k) for k in AGING}
    total = c.f("loan_aging", "total")
    if loans and total and None not in buckets.values():
        diff = abs(int(total["v"]) - int(loans["v"]))
        if diff > 0.01 * int(loans["v"]):
            c.flag("AGING_MATCHES_FS", "High", "loan_aging", "Total aging pinjaman tidak cocok dengan laporan keuangan",
                   f"Aging: Rp{int(total['v']):,}; pinjaman anggota di neraca: Rp{int(loans['v']):,}; selisih Rp{diff:,}. "
                   "Plafon memakai angka yang lebih rendah sampai selisih dijelaskan.".replace(",", "."),
                   [c.ev("loan_aging", total, "Total aging"), c.ev("financials_koperasi", loans, "Pinjaman anggota di neraca")])
        else:
            c.ok("AGING_MATCHES_FS", "Total aging cocok dengan pinjaman anggota di neraca")
        npl = sum(int(buckets[k]) for k in AGING[2:]) / max(int(total["v"]), 1)
        if npl > NPL_LIMITS[0]:
            sev = "High" if npl > NPL_LIMITS[1] else "Medium"
            c.flag("NPL_LEVEL", sev, "loan_aging", f"NPL pinjaman anggota {npl:.1%}".replace(".", ","),
                   "Kurang lancar + diragukan + macet dibagi total pinjaman. Batas asumsi: 5%.",
                   [c.ev("loan_aging", total, "Total aging")])
        else:
            c.ok("NPL_LEVEL", f"NPL {npl:.1%} (di bawah batas asumsi 5%)".replace(".", ","))
    year, held = c.f("rat_report", "book_year"), c.f("rat_report", "rat_date")
    if year and held:
        deadline = add_months(date(int(year["v"]), 12, 28), RAT_MONTHS)
        planned = d(c.m["application"]["planned_disbursement"])
        latest_due = planned.year - 1 if planned.month > RAT_MONTHS else planned.year - 2  # newest book year whose RAT is due
        if d(held["v"]) > deadline or int(year["v"]) < latest_due:
            c.flag("RAT_ON_TIME", "Medium", "rat_report", "RAT tidak tepat waktu atau bukan tahun buku terakhir",
                   f"RAT tahun buku {year['v']} diadakan {held['v']}. Batas asumsi: {RAT_MONTHS} bulan setelah tahun buku; "
                   f"tahun buku terbaru yang wajib sudah RAT: {latest_due}.",
                   [c.ev("rat_report", held, "Tanggal RAT")])
        else:
            c.ok("RAT_ON_TIME", f"RAT tahun buku {year['v']} diadakan {held['v']}")


def koperasi_checks(c):
    koperasi_financials(c)
    if "adart" in c.x["slots"]:
        if c.v("adart", "approval_number"):
            c.ok("ADART_APPROVED", "AD/ART memiliki halaman pengesahan")
        else:
            c.flag("ADART_APPROVED", "High", "adart", "AD/ART tanpa halaman pengesahan",
                   "RIPLAY mewajibkan AD/ART beserta pengesahannya. Minta salinan yang memuat halaman pengesahan.",
                   [{"slot": "adart", "file": c.x["slots"]["adart"]["file"], "p": c.x["slots"]["adart"]["pages"],
                     "q": "(tidak ditemukan halaman pengesahan)", "label": "AD/ART"}])


# ------------------------------------------------------------------ flags, next action, limit
def run_checks(extraction, manifest, history):
    c = Ctx(extraction, manifest, history)
    completeness(c); hidden_text(c); formats(c); entity_names(c); nik_structure(c); board(c); history_link(c)
    if manifest["product"] == "invoice":
        invoice_checks(c); bank_checks(c); balance_sheets(c)
    else:
        koperasi_checks(c); balance_sheets(c)
    c.flags.sort(key=lambda f: SEV_ORDER[f["severity"]])
    seen, confirm = set(), []
    for x in c.confirm:
        k = (x["slot"], x["field"])
        if k not in seen:
            seen.add(k); confirm.append(x)
    return c.flags, c.passed, confirm


FRAUD_SIGNALS = {"HIDDEN_TEXT", "HISTORY_LINK", "BANK_RUNNING_BALANCE", "INV_NOT_ALREADY_FUNDED", "NIK_MATCHES_KTP"}


def verdict(flags, confirm):
    """Copilot recommendation on the data, not on the credit: clear, unclear, or fraud indication."""
    fraud = [f for f in flags if f["severity"] == "Blocker" or (f["check"] in FRAUD_SIGNALS and f["severity"] == "High")]
    open_ = [f for f in flags if f["severity"] in ("High", "Medium") and f not in fraud]
    notes = [f for f in flags if f["severity"] == "Info"]
    if fraud:
        return {"code": "fraud", "label": "Indikasi fraud: eskalasi ke anti-fraud",
                "note": "Jangan minta dokumen ke mitra dan jangan bayar cek biro dulu. Anti-fraud meninjau temuan di bawah.",
                "reasons": [f["title"] for f in fraud] + [f["title"] for f in open_]}
    if open_ or confirm:
        return {"code": "unclear", "label": "Data belum jelas: perlu klarifikasi",
                "note": "Selesaikan temuan di bawah (minta dokumen ke mitra atau klarifikasi analis), lalu jalankan ulang.",
                "reasons": [f["title"] for f in open_] + ([f"{len(confirm)} nilai perlu dikonfirmasi"] if confirm else [])}
    return {"code": "clear", "label": "Data jelas: siap analisis kredit",
            "note": "Dokumen lengkap dan konsisten menurut pemeriksaan ini. Verifikasi eksternal (registri, SLIK, FDC, "
                    "konfirmasi pembeli) tetap wajib sebelum komite. Keputusan kredit ada pada analis.",
            "reasons": [f["title"] for f in notes]}


PARTNER_CHECKS = {"DOC_PRESENT", "ADART_APPROVED", "NIB_FORMAT", "NPWP_FORMAT", "SKDU_VALID", "PERSON_HAS_KTP"}


def partner_message(flags, manifest):
    """Only paperwork items go to the partner. Fraud checks stay silent (they would teach a forger what passes)."""
    items = [f["title"] for f in flags if f["check"] in PARTNER_CHECKS]
    if not items:
        return None
    lines = "\n".join(f"{i}. {t}" for i, t in enumerate(items, 1))
    return (f"Yth. {manifest['application']['applicant']},\n\nTerima kasih atas pengajuan {manifest['application']['product']}. "
            f"Untuk melanjutkan proses, mohon lengkapi atau perbaiki dokumen berikut:\n{lines}\n\n"
            "Mohon unggah dokumen melalui kanal yang sama. Terima kasih.\nTim Kredit Mekar")


LIMIT_ASSUMPTIONS = {
    "invoice": {"advance": (0.6, 0.8), "omzet_months": (1.0, 1.5), "buyer_months": (1.5, 2.0), "product_max": 2_000_000_000},
    "koperasi": {"dscr": (1.5, 1.25), "loan_book_share": (0.05, 0.08), "rate_flat": 0.18, "product_max": 2_000_000_000},
}
LIMIT_INPUT_CHECKS = {"INV_AMOUNT_WITHIN_MOU_CAP", "INV_DATE_WITHIN_MOU", "INV_BUYER_MATCHES_MOU", "INV_NOT_ALREADY_FUNDED",
                      "BANK_RUNNING_BALANCE", "REVENUE_VS_BANK_INFLOW", "BALANCE_SHEET"}


def _val(slots, slot, key):
    n = slots.get(slot, {}).get("fields", {}).get(key) or {}
    return int(n["v"]) if n.get("v") is not None and n.get("ok", True) else None


def limit_band(extraction, manifest, flags, verdict_code):
    """Conservative policy range, computed in code from verified figures and assumed parameters.
    Low end uses strict parameters, high end standard ones. The analyst sets the final limit."""
    blocking = [f["title"] for f in flags if f["check"] in LIMIT_INPUT_CHECKS and f["severity"] in ("Blocker", "High")]
    if blocking:
        return {"status": "cannot_compute", "reason": "Angka sumber batas belum dapat dipercaya: " + "; ".join(blocking)}
    s, product = extraction["slots"], manifest["product"]
    a = LIMIT_ASSUMPTIONS[product]
    caps = []  # (name, strict, standard, how)
    if product == "invoice":
        inv = _val(s, "invoice", "total_amount")
        revs = [v for v in (_val(s, "financials_2y", "revenue_2024"), _val(s, "financials_2y", "revenue_2025")) if v]
        if not inv or not revs:
            return {"status": "cannot_compute", "reason": "Nilai invoice atau omzet tahunan tidak terbaca."}
        caps.append(("Uang muka invoice", a["advance"][0] * inv, a["advance"][1] * inv, "60% sampai 80% nilai invoice"))
        caps.append(("Omzet tahunan terendah", min(revs) / 12 * a["omzet_months"][0], min(revs) / 12 * a["omzet_months"][1],
                     "1 sampai 1,5 bulan omzet tahun terendah dari 2 tahun"))
        mou_cap = _val(s, "mou", "max_invoice_amount")
        if mou_cap:
            caps.append(("Batas MOU", mou_cap, mou_cap, "nilai maksimum invoice di MOU"))
        buyer = s.get("mou", {}).get("fields", {}).get("party_buyer") or {}
        buyer = buyer.get("v") if buyer.get("ok", True) else None
        rows = s.get("bank_statement", {}).get("fields", {}).get("rows") or []
        if buyer and rows:
            months = len({r["date"][:7] for r in rows}) or 1
            avg = sum(r["credit"] for r in rows if fuzz.partial_ratio(entity_key(buyer).upper(), r["desc"].upper()) >= 90) / months
            if not avg:
                return {"status": "cannot_compute", "reason": "Tidak ada pembayaran dari pembeli di rekening koran. "
                        "Hubungan dagang belum terbukti, jadi plafon belum bisa dihitung."}
            caps.append(("Pembayaran pembeli", avg * a["buyer_months"][0], avg * a["buyer_months"][1],
                         "1,5 sampai 2 kali rata-rata pembayaran pembeli per bulan"))
    else:
        shu = [v for v in (_val(s, "financials_koperasi", "shu_2024"), _val(s, "financials_koperasi", "shu_2025")) if v]
        lancar = _val(s, "loan_aging", "lancar")
        loans = _val(s, "financials_koperasi", "member_loans_2025")
        bad = [_val(s, "loan_aging", k) for k in AGING[1:]]
        if not shu or lancar is None:
            return {"status": "cannot_compute", "reason": "SHU atau aging pinjaman tidak terbaca. Dokumen keuangan Koperasi wajib."}
        if loans and None not in bad:
            lancar = min(lancar, loans - sum(bad))  # take the lower figure when aging and statements differ
        per_rupiah = 12 / manifest["application"]["tenor_months"] + a["rate_flat"]  # yearly payment per rupiah of principal
        caps.append(("Kemampuan bayar dari SHU", min(shu) / a["dscr"][0] / per_rupiah, min(shu) / a["dscr"][1] / per_rupiah,
                     "SHU terendah dari 2 tahun dibagi DSCR 1,5 sampai 1,25, untuk tenor pengajuan dan bunga flat 18% per tahun"))
        caps.append(("Porsi pinjaman lancar", lancar * a["loan_book_share"][0], lancar * a["loan_book_share"][1],
                     "5% sampai 8% pinjaman anggota berstatus lancar"))
    caps.append(("Maksimum produk", a["product_max"], a["product_max"], "batas produk di RIPLAY"))
    lo = min(caps, key=lambda c: c[1]); hi = min(caps, key=lambda c: c[2])
    requested = manifest["application"]["requested_amount"]
    juta = lambda x: int(x // 1_000_000 * 1_000_000)  # round down to whole millions: conservative
    low, high = juta(lo[1]), juta(hi[2])
    band = {"status": "ok", "low": low, "high": high, "binding_low": lo[0], "binding_high": hi[0],
            "caps": [{"name": n, "strict": juta(x), "standard": juta(y), "how": h} for n, x, y, h in caps],
            "requested": requested, "assumptions": a,
            "position": "di bawah batas bawah" if requested < low else "di dalam rentang" if requested <= high else "di atas batas atas",
            "note": "Rentang konservatif dihitung oleh kode dari angka laporan keuangan yang terverifikasi. Parameter adalah asumsi "
                    "prototype. Batas bawah memakai parameter ketat, batas atas parameter standar. Analis menetapkan limit akhir."}
    if verdict_code == "fraud":
        band["hold"] = "Rentang ini tidak berlaku sampai anti-fraud menyelesaikan temuan."
    return band
