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
            why = ("Credit needs this document to assess financial health and compute a limit."
                   if extra else "Required by RIPLAY.")
            c.flag("DOC_PRESENT", "High", slot, f"Missing required document: {label}",
                   why + " Request it from the partner.", [], group="missing:" + slot)
        else:
            c.flag("DOC_PRESENT", "Medium", slot, f"Missing optional document: {label}",
                   "Without it, the buyer terms cannot be checked.", [], group="missing:" + slot)


def hidden_text(c):
    for slot, items in c.x.get("hidden_text", {}).items():
        for it in items:
            c.flag("HIDDEN_TEXT", "High", slot, "Hidden text in document",
                   "White or tiny text that a person cannot see. It was removed before extraction. "
                   "It reads like an instruction, so anti-fraud should review it.",
                   [{"slot": slot, "file": c.x["slots"][slot]["file"], "p": it["p"], "q": it["q"][:220],
                     "label": "Hidden text"}])
    if not c.x.get("hidden_text"):
        c.ok("HIDDEN_TEXT", "No hidden text")


def formats(c):
    nib = c.f("nib", "nib")
    if nib:
        digits = re.sub(r"\D", "", str(nib["v"]))
        if len(digits) != 13:
            c.flag("NIB_FORMAT", "Medium", "nib", f"Invalid NIB format ({len(digits)} digits)",
                   "NIB must have 13 digits. Request the latest NIB from OSS.", [c.ev("nib", nib, "NIB")])
        else:
            c.ok("NIB_FORMAT", "NIB 13 digit")
    npwp = c.f("npwp", "npwp")
    if npwp:
        digits = re.sub(r"\D", "", str(npwp["v"]))
        if len(digits) != 16:
            c.flag("NPWP_FORMAT", "Medium", "npwp", f"Invalid NPWP format ({len(digits)} digits)",
                   "NPWP must have 16 digits.", [c.ev("npwp", npwp, "NPWP")])
        else:
            c.ok("NPWP_FORMAT", "NPWP 16 digit")
    skdu = c.v("skdu", "valid_until")
    if skdu:
        app_date = d(c.m["application"]["planned_disbursement"])
        if d(skdu) < app_date:
            c.flag("SKDU_VALID", "Medium", "skdu", "SKDU expired", f"Valid until {skdu}.",
                   [c.ev("skdu", c.f("skdu", "valid_until"), "SKDU")])
        else:
            c.ok("SKDU_VALID", "SKDU valid")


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
            bad.append(c.ev(slot, n, f"{slot}: entity name"))
    if bad:
        c.flag("ENTITY_NAME_MATCH", "High", "entity", "Entity name differs across documents",
               f"Applicant: {c.m['application']['applicant']}.", bad)
    else:
        c.ok("ENTITY_NAME_MATCH", "Entity name matches in all documents")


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
                problems.append(f"birth date in NIK digits ({day:02d}-{mm:02d}-{yy:02d}) differs from printed birth date ({b:%d-%m-%y})")
            if (dd > 40) != female:
                problems.append("gender code in NIK differs from printed gender")
        tgt = person_key(name["v"])
        if problems:
            c.flag("NIK_MATCHES_KTP", "High", tgt, f"NIK inconsistent: {name['v']}", "; ".join(problems) + ".",
                   [c.ev("ktp", nik, "NIK"), c.ev("ktp", birth, "Birth date"), c.ev("ktp", gender, "Gender")],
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
                c.flag("BOARD_MATCHES_AKTA", "High", role, f"{r['role']['v']} in the akta differs from other documents",
                       f"Latest akta names {r['name']['v']}; {s} names {o['name']['v']}. "
                       "Request the latest amended akta or RAT minutes.",
                       [c.ev(ref_slot, r["name"], "Latest akta"), c.ev(s, o["name"], s.upper())], group="role:" + role)
            elif 85 <= score < 100:
                tgt = person_key(r["name"]["v"])
                if not any(f["check"] == "NAME_SPELLING" and f["target"] == tgt for f in c.flags):
                    c.flag("NAME_SPELLING", "Info", tgt, f"Name spelling variant: {r['name']['v']}",
                           f"{s} spells it {o['name']['v']}. Likely a typo; note only.",
                           [c.ev(ref_slot, r["name"], "Akta"), c.ev(s, o["name"], s.upper())], group="person:" + tgt)
    for r in ref:
        role = str(r.get("role", {}).get("v", "")).lower()
        k = person_key(r["name"]["v"])
        if role in mismatched_roles:
            continue  # same root cause as the role mismatch above
        best = max((fuzz.ratio(k, kk) for kk in ktp), default=0)
        if best < 85:
            c.flag("PERSON_HAS_KTP", "High", k, f"Missing KTP: {r['name']['v']} ({r['role']['v']})",
                   "Named in the akta, but no KTP in the pack. RIPLAY requires a KTP for every board member.",
                   [c.ev(ref_slot, r["name"], "Akta")], group="person:" + k)
        else:
            c.ok("PERSON_HAS_KTP", r["name"]["v"])
    if not mismatched_roles:
        c.ok("BOARD_MATCHES_AKTA", "Board matches the akta")


def history_link(c):
    known = {re.sub(r"\D", "", p["nik"]): p for p in c.h.get("persons", [])}
    hit = False
    for p in c.persons("ktp"):
        nik = p.get("nik", {})
        h = known.get(re.sub(r"\D", "", str(nik.get("v", ""))))
        if h and nik.get("ok", True):
            hit = True
            tgt = person_key(p["name"]["v"])
            c.flag("HISTORY_LINK", "High", tgt, f"Linked to a rejected application: {p['name']['v']}",
                   f"Same NIK listed as {h['role']} of {h['entity']} in application {h['application_id']} "
                   f"({h['date']}): {h['status']}.",
                   [c.ev("ktp", nik, "NIK in this pack"),
                    {"slot": "history", "file": None, "p": None, "q": f"{h['application_id']} - {h['entity']} - {h['status']}",
                     "label": "Mekar history"}], group="person:" + tgt)
    if not hit:
        c.ok("HISTORY_LINK", "No link to rejected applications")


# ------------------------------------------------------------------ invoice checks
def invoice_checks(c):
    inv = {k: c.f("invoice", k) for k in ("invoice_number", "invoice_date", "due_date", "total_amount", "buyer_name", "seller_name")}
    mou = {k: c.f("mou", k) for k in ("mou_date", "valid_until", "max_invoice_amount", "party_buyer")}
    app = c.m["application"]

    if inv["buyer_name"] and mou["party_buyer"]:
        if entity_key(inv["buyer_name"]["v"]) != entity_key(mou["party_buyer"]["v"]):
            c.flag("INV_BUYER_MATCHES_MOU", "High", "invoice", "Invoice buyer differs from MOU buyer",
                   "Legal names must match exactly; a similar name can be another company.",
                   [c.ev("invoice", inv["buyer_name"], "Invoice"), c.ev("mou", mou["party_buyer"], "MOU")])
        else:
            c.ok("INV_BUYER_MATCHES_MOU", "Buyer matches MOU")
    if inv["invoice_date"] and mou["mou_date"] and mou["valid_until"]:
        idt = d(inv["invoice_date"]["v"])
        if not d(mou["mou_date"]["v"]) <= idt <= d(mou["valid_until"]["v"]):
            c.flag("INV_DATE_WITHIN_MOU", "High", "invoice", "Invoice issued outside the MOU period",
                   f"Invoice date {idt}; MOU valid until {mou['valid_until']['v']}.",
                   [c.ev("invoice", inv["invoice_date"], "Invoice"), c.ev("mou", mou["valid_until"], "MOU")])
        else:
            c.ok("INV_DATE_WITHIN_MOU", "Invoice within MOU period")
    if inv["total_amount"] and mou["max_invoice_amount"]:
        if int(inv["total_amount"]["v"]) > int(mou["max_invoice_amount"]["v"]):
            c.flag("INV_AMOUNT_WITHIN_MOU_CAP", "High", "invoice", "Invoice amount above MOU cap",
                   f"Invoice Rp {int(inv['total_amount']['v']):,}; MOU cap Rp {int(mou['max_invoice_amount']['v']):,}.",
                   [c.ev("invoice", inv["total_amount"], "Invoice"), c.ev("mou", mou["max_invoice_amount"], "MOU")])
        else:
            c.ok("INV_AMOUNT_WITHIN_MOU_CAP", "Invoice amount within MOU cap")
    if inv["invoice_number"]:
        seller = entity_key(app["applicant"])
        hit = next((h for h in c.h.get("funded_invoices", []) if norm_no(h["invoice_number"]) == norm_no(inv["invoice_number"]["v"])
                    and entity_key(h["seller"]) == seller), None)
        if hit:
            c.flag("INV_NOT_ALREADY_FUNDED", "Blocker", "invoice", "Invoice already funded by Mekar",
                   f"Same invoice number funded on {hit['funded_on']} ({hit['application_id']}, {hit['status']}). "
                   "Possible double financing. Escalate to anti-fraud.",
                   [c.ev("invoice", inv["invoice_number"], "This invoice"),
                    {"slot": "history", "file": None, "p": None,
                     "q": f"{hit['invoice_number']} - {hit['seller']} - funded {hit['funded_on']}", "label": "Mekar funding history"}])
        else:
            c.ok("INV_NOT_ALREADY_FUNDED", "Invoice not funded before")
    if inv["due_date"]:
        maturity = add_months(d(app["planned_disbursement"]), app["tenor_months"])
        if d(inv["due_date"]["v"]) > maturity:
            c.flag("INV_DUE_WITHIN_TENOR", "Medium", "invoice", "Invoice due after facility maturity",
                   f"Invoice due {inv['due_date']['v']}; facility matures {maturity}. Repayment would arrive after maturity.",
                   [c.ev("invoice", inv["due_date"], "Invoice")])
        else:
            c.ok("INV_DUE_WITHIN_TENOR", "Invoice due within tenor")
    if inv["total_amount"]:
        if app["requested_amount"] > 0.8 * int(inv["total_amount"]["v"]):
            c.flag("INV_ADVANCE_RATE", "Medium", "invoice", "Request above 80% of invoice",
                   "Policy: advance up to 80% of the invoice.", [c.ev("invoice", inv["total_amount"], "Invoice")])
        else:
            c.ok("INV_ADVANCE_RATE", "Request within 80% of invoice")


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
        c.flag("BANK_RUNNING_BALANCE", "High", "bank_statement", "Bank statement running balance breaks",
               f"On {broke['date']}: previous balance + credit - debit does not equal the printed balance. "
               "Rows are parsed from the text layer, so this is not a misread. The row may have been edited.",
               [{"slot": "bank_statement", "file": c.x["slots"]["bank_statement"]["file"], "p": broke["p"], "q": broke["q"],
                 "label": "Bank statement row"}])
    else:
        c.ok("BANK_RUNNING_BALANCE", f"{len(rows)} bank rows consistent")

    buyer = c.v("mou", "party_buyer") or c.v("invoice", "buyer_name")
    if buyer:
        paid = [r for r in rows if r["credit"] and fuzz.partial_ratio(entity_key(buyer).upper(), r["desc"].upper()) >= 90]
        if not paid:
            c.flag("BUYER_PAYMENTS_IN_BANK", "Medium", "bank_statement", "No buyer payments in bank statement",
                   f"No inflow from {buyer} in {len(rows)} rows over 6 months. The trade relationship is unproven.",
                   [c.ev("mou", c.f("mou", "party_buyer"), "MOU buyer")])
        else:
            c.ok("BUYER_PAYMENTS_IN_BANK", f"{len(paid)} buyer payments")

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
            c.flag("REVENUE_VS_BANK_INFLOW", sev, "financials", f"Revenue is {ratio:.1f}x bank inflow",
                   f"Revenue {', '.join(months)}: Rp {total_rev:,}; bank inflow same period: Rp {inflow:,}.",
                   ev)
        else:
            c.ok("REVENUE_VS_BANK_INFLOW", f"Revenue is {ratio:.2f}x bank inflow (normal)")


def balance_sheets(c):
    for slot, a, l, e in [("financials_3m", "total_assets", "total_liabilities", "total_equity"),
                          ("financials_2y", "total_assets_2025", "total_liabilities_2025", "total_equity_2025"),
                          ("financials_koperasi", "total_assets_2025", "total_liabilities_2025", "total_equity_2025")]:
        va, vl, ve = c.v(slot, a), c.v(slot, l), c.v(slot, e)
        if None in (va, vl, ve):
            continue
        if int(va) != int(vl) + int(ve):
            c.flag("BALANCE_SHEET", "High", slot, "Balance sheet does not balance", "Total assets differ from liabilities plus equity.",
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
            c.flag("AGING_MATCHES_FS", "High", "loan_aging", "Loan aging total differs from financial statements",
                   f"Aging: Rp {int(total['v']):,}; member loans in balance sheet: Rp {int(loans['v']):,}; gap Rp {diff:,}. "
                   "The limit uses the lower figure until the gap is explained.",
                   [c.ev("loan_aging", total, "Aging total"), c.ev("financials_koperasi", loans, "Member loans, balance sheet")])
        else:
            c.ok("AGING_MATCHES_FS", "Aging total matches balance sheet")
        npl = sum(int(buckets[k]) for k in AGING[2:]) / max(int(total["v"]), 1)
        if npl > NPL_LIMITS[0]:
            sev = "High" if npl > NPL_LIMITS[1] else "Medium"
            c.flag("NPL_LEVEL", sev, "loan_aging", f"Member loan NPL {npl:.1%}",
                   "Substandard + doubtful + loss over total loans. Threshold: 5%.",
                   [c.ev("loan_aging", total, "Aging total")])
        else:
            c.ok("NPL_LEVEL", f"NPL {npl:.1%} (below 5%)")
    year, held = c.f("rat_report", "book_year"), c.f("rat_report", "rat_date")
    if year and held:
        deadline = add_months(date(int(year["v"]), 12, 28), RAT_MONTHS)
        planned = d(c.m["application"]["planned_disbursement"])
        latest_due = planned.year - 1 if planned.month > RAT_MONTHS else planned.year - 2  # newest book year whose RAT is due
        if d(held["v"]) > deadline or int(year["v"]) < latest_due:
            c.flag("RAT_ON_TIME", "Medium", "rat_report", "RAT late or not for the latest book year",
                   f"RAT for {year['v']} held {held['v']}. Due within {RAT_MONTHS} months of year end; "
                   f"latest book year due: {latest_due}.",
                   [c.ev("rat_report", held, "RAT date")])
        else:
            c.ok("RAT_ON_TIME", f"RAT for {year['v']} held {held['v']}")


def koperasi_checks(c):
    koperasi_financials(c)
    if "adart" in c.x["slots"]:
        if c.v("adart", "approval_number"):
            c.ok("ADART_APPROVED", "AD/ART has its approval page")
        else:
            c.flag("ADART_APPROVED", "High", "adart", "AD/ART approval page missing",
                   "RIPLAY requires the AD/ART with its approval. Request a copy with the approval page.",
                   [{"slot": "adart", "file": c.x["slots"]["adart"]["file"], "p": c.x["slots"]["adart"]["pages"],
                     "q": "(no approval page found)", "label": "AD/ART"}])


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
        return {"code": "fraud", "label": "Possible fraud: escalate to anti-fraud",
                "note": "Hold partner requests and bureau checks until anti-fraud reviews.",
                "reasons": [f["title"] for f in fraud] + [f["title"] for f in open_]}
    if open_ or confirm:
        return {"code": "unclear", "label": "Needs clarification",
                "note": "Resolve the findings, then run again.",
                "reasons": [f["title"] for f in open_] + ([f"{len(confirm)} values to confirm"] if confirm else [])}
    return {"code": "clear", "label": "Data clear: ready for credit review",
            "note": "Documents complete and consistent. Registry, SLIK, FDC and buyer checks "
                    "are still required before committee.",
            "reasons": [f["title"] for f in notes]}


PARTNER_CHECKS = {"DOC_PRESENT", "ADART_APPROVED", "NIB_FORMAT", "NPWP_FORMAT", "SKDU_VALID", "PERSON_HAS_KTP"}


def partner_message(flags, manifest):
    """Only paperwork items go to the partner. Fraud checks stay silent (they would teach a forger what passes)."""
    items = [f["title"] for f in flags if f["check"] in PARTNER_CHECKS]
    if not items:
        return None
    lines = "\n".join(f"{i}. {t}" for i, t in enumerate(items, 1))
    return (f"Dear {manifest['application']['applicant']},\n\nThank you for your {manifest['application']['product']} application. "
            f"To continue, please send or correct these documents:\n{lines}\n\n"
            "Please upload them through the same channel.\nMekar Credit Team")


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
        return {"status": "cannot_compute", "reason": "Source figures not reliable: " + "; ".join(blocking)}
    s, product = extraction["slots"], manifest["product"]
    a = LIMIT_ASSUMPTIONS[product]
    caps = []  # (name, strict, standard, how)
    if product == "invoice":
        inv = _val(s, "invoice", "total_amount")
        revs = [v for v in (_val(s, "financials_2y", "revenue_2024"), _val(s, "financials_2y", "revenue_2025")) if v]
        if not inv or not revs:
            return {"status": "cannot_compute", "reason": "Invoice amount or annual revenue not readable."}
        caps.append(("Invoice advance", a["advance"][0] * inv, a["advance"][1] * inv, "60% to 80% of invoice"))
        caps.append(("Lower annual revenue", min(revs) / 12 * a["omzet_months"][0], min(revs) / 12 * a["omzet_months"][1],
                     "1 to 1.5 months of the lower of 2 years"))
        mou_cap = _val(s, "mou", "max_invoice_amount")
        if mou_cap:
            caps.append(("MOU cap", mou_cap, mou_cap, "max invoice amount in MOU"))
        buyer = s.get("mou", {}).get("fields", {}).get("party_buyer") or {}
        buyer = buyer.get("v") if buyer.get("ok", True) else None
        rows = s.get("bank_statement", {}).get("fields", {}).get("rows") or []
        if buyer and rows:
            months = len({r["date"][:7] for r in rows}) or 1
            avg = sum(r["credit"] for r in rows if fuzz.partial_ratio(entity_key(buyer).upper(), r["desc"].upper()) >= 90) / months
            if not avg:
                return {"status": "cannot_compute", "reason": "No buyer payments in the bank statement, "
                        "so the trade is unproven and no limit can be set."}
            caps.append(("Buyer payments", avg * a["buyer_months"][0], avg * a["buyer_months"][1],
                         "1.5 to 2x average monthly buyer payments"))
    else:
        shu = [v for v in (_val(s, "financials_koperasi", "shu_2024"), _val(s, "financials_koperasi", "shu_2025")) if v]
        lancar = _val(s, "loan_aging", "lancar")
        loans = _val(s, "financials_koperasi", "member_loans_2025")
        bad = [_val(s, "loan_aging", k) for k in AGING[1:]]
        if not shu or lancar is None:
            return {"status": "cannot_compute", "reason": "SHU or loan aging not readable."}
        if loans and None not in bad:
            lancar = min(lancar, loans - sum(bad))  # take the lower figure when aging and statements differ
        per_rupiah = 12 / manifest["application"]["tenor_months"] + a["rate_flat"]  # yearly payment per rupiah of principal
        caps.append(("Debt service from SHU", min(shu) / a["dscr"][0] / per_rupiah, min(shu) / a["dscr"][1] / per_rupiah,
                     "Lower SHU of 2 years / DSCR 1.5 to 1.25, at 18% flat for the requested tenor"))
        caps.append(("Performing loan share", lancar * a["loan_book_share"][0], lancar * a["loan_book_share"][1],
                     "5% to 8% of performing member loans"))
    caps.append(("Product max", a["product_max"], a["product_max"], "RIPLAY product limit"))
    lo = min(caps, key=lambda c: c[1]); hi = min(caps, key=lambda c: c[2])
    requested = manifest["application"]["requested_amount"]
    juta = lambda x: int(x // 1_000_000 * 1_000_000)  # round down to whole millions: conservative
    low, high = juta(lo[1]), juta(hi[2])
    band = {"status": "ok", "low": low, "high": high, "binding_low": lo[0], "binding_high": hi[0],
            "caps": [{"name": n, "strict": juta(x), "standard": juta(y), "how": h} for n, x, y, h in caps],
            "requested": requested, "assumptions": a,
            "position": "below the range" if requested < low else "within the range" if requested <= high else "above the range",
            "note": "Low end uses strict parameters, high end standard parameters. Parameters to be set by Credit policy."}
    if verdict_code == "fraud":
        band["hold"] = "On hold until anti-fraud closes the findings."
    return band
