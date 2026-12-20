"use strict";
/* MEKAR Credit Copilot front end. Works against the API, or against window.STATIC_DATA (static site in docs/, built by tools/build_static.py). */

const STATIC = window.STATIC_DATA || null;
const SEV = ["Blocker", "High", "Medium", "Info"];
const rupiah = new Intl.NumberFormat("id-ID", { style: "currency", currency: "IDR", maximumFractionDigits: 0 });
const when = new Intl.DateTimeFormat("id-ID", { dateStyle: "medium", timeStyle: "short" });
const main = document.getElementById("main");

function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "class") el.className = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const k of kids.flat()) {
    if (k === null || k === undefined || k === false) continue;
    el.append(k instanceof Node ? k : document.createTextNode(String(k)));
  }
  return el;
}
const fmtDate = (iso) => { try { return when.format(new Date(iso)); } catch { return iso; } };
const money = (n) => (n === null || n === undefined ? "n/a" : rupiah.format(n));
const sevChip = (s, n) => h("span", { class: `chip sev-${s}` }, n === undefined ? s : `${n} ${s}`);

async function api(path, opts) {
  if (STATIC) return staticApi(path, opts);
  const r = await fetch(path, opts);
  const body = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(body.detail || `Permintaan gagal (${r.status})`);
  return body;
}
function staticApi(path, opts) {
  if (opts && opts.method === "POST") throw new Error("Versi statis ini hanya menampilkan hasil tersimpan. Keputusan analis, run live dan paket uji butuh server (lihat README).");
  if (path === "/api/packs") return { packs: STATIC.packs, live: { enabled: false } };
  if (path === "/api/errors") return STATIC.errors;
  if (path.startsWith("/api/scorecard")) return STATIC.scorecards[new URLSearchParams(path.split("?")[1]).get("mode") || "all"];
  const m = path.match(/^\/api\/packs\/([^/]+)(\/review)?$/);
  if (m && m[2]) return {};
  if (m) return { ...STATIC.detail[m[1]], live: { enabled: false } };
  throw new Error("Tidak tersedia di versi cadangan");
}
const pageImg = (packId, file, p) => STATIC ? (STATIC.images[`${packId}/${file}/${p}`] || "") : `/api/packs/${packId}/page/${encodeURIComponent(file)}/${p}.jpg`;
const fileUrl = (packId, file) => STATIC ? STATIC.files[`${packId}/${file}`] : `/api/packs/${packId}/file/${encodeURIComponent(file)}`;

function loading(lines = 4) {
  main.replaceChildren(h("div", { class: "panel stack", "aria-busy": "true", "aria-label": "Memuat" },
    ...Array.from({ length: lines }, (_, i) => h("div", { class: "skel", style: `width:${90 - i * 12}%` }))));
}
function showError(e) {
  main.replaceChildren(h("div", { class: "notice err", role: "alert" }, h("strong", {}, "Gagal memuat. "), e.message,
    " ", h("a", { href: "#/" }, "Kembali ke antrian")));
}
function setNav(key) {
  document.querySelectorAll("[data-nav]").forEach((a) => (a.dataset.nav === key ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")));
}
function modeLabel(run) {
  if (!run) return "Belum dijalankan";
  return run.mode === "gemini" ? `Live AI (${run.model || run.versions?.model || "Gemini"})` : "Offline (tanpa AI, dari file kebenaran)";
}
const REC = { fraud: ["sev-Blocker", "Indikasi fraud"], unclear: ["sev-Medium", "Data belum jelas"], clear: ["sev-Pass", "Data jelas"] };
const recChip = (v) => (v ? h("span", { class: `chip ${REC[v.code][0]}` }, REC[v.code][1]) : null);
function counts(sev) {
  const kids = SEV.filter((s) => sev && sev[s]).map((s) => sevChip(s, sev[s]));
  return kids.length ? kids : [h("span", { class: "chip sev-Pass" }, "Tidak ada temuan dokumen")];
}

/* ---------------- queue */
async function viewQueue() {
  setNav("queue");
  loading();
  const { packs, live } = await api("/api/packs");
  const rows = packs.map((p) => h("tr", { class: "qrow" },
    h("td", { "data-l": "Paket" }, h("a", { class: "pack-link", href: `#/pack/${p.pack_id}` }, p.label),
      p.label.includes(p.application.applicant) ? null : h("div", { class: "small muted" }, p.application.applicant)),
    h("td", { "data-l": "Produk" }, p.product === "invoice" ? "Invoice" : "Koperasi"),
    h("td", { class: "num", "data-l": "Pengajuan" }, money(p.application.requested_amount)),
    h("td", { "data-l": "Temuan" }, h("div", { class: "counts", style: "margin:0" }, p.run ? counts(p.run.severity_counts) : h("span", { class: "chip neutral" }, "Belum dijalankan"))),
    h("td", { "data-l": "Rekomendasi" }, p.run ? (recChip(p.run.verdict) || h("span", { class: "small" }, p.run.next_action)) : ""),
    h("td", { class: "small muted", "data-l": "Hasil" }, p.run ? [p.run.mode === "gemini" ? "Live AI" : "Offline", h("br"), fmtDate(p.run.run_at)] : "")));
  main.replaceChildren(
    h("div", { class: "page-head" }, h("div", {},
      h("h1", {}, "Antrian pengajuan"),
      h("p", { class: "muted" }, "Paket Invoice dan Koperasi dengan hasil pemeriksaan terakhir. Paket berlabel twin adalah salinan tanpa kesalahan, untuk mengukur alarm palsu.")),
      STATIC ? null : h("a", { class: "btn ghost", href: "#/builder" }, "Buat paket uji")),
    liveNotice(live),
    h("div", { class: "panel table-wrap", style: "padding:6px 8px" }, packs.length ? h("table", { class: "queue" },
      h("thead", {}, h("tr", {}, h("th", {}, "Paket"), h("th", {}, "Produk"), h("th", { class: "num" }, "Pengajuan"),
        h("th", {}, "Temuan"), h("th", {}, "Rekomendasi copilot"), h("th", {}, "Hasil terakhir"))),
      h("tbody", {}, rows)) : h("p", { class: "muted", style: "padding:14px" }, "Belum ada paket. Jalankan data/generate.py untuk membuat paket demo.")));
}
function staticNotice() {
  return h("div", { class: "notice warn", style: "margin-bottom:16px" },
    "Versi statis: hasil tersimpan dari run terakhir. Run live, paket uji dan keputusan analis butuh server; cara menjalankannya ada di ",
    h("a", { href: STATIC.repo, target: "_blank", rel: "noopener" }, "README GitHub"), ".");
}
function liveNotice(live) {
  if (STATIC) return staticNotice();
  if (!live || !live.enabled) return h("div", { class: "notice", style: "margin-bottom:16px" }, "Run live dengan AI tidak aktif di server ini. Hasil tersimpan tetap bisa dibuka.");
  return h("div", { class: "notice", style: "margin-bottom:16px" },
    `Run live aktif (model ${live.model}). Pemakaian hari ini ${live.used_today} dari ${live.daily_cap}; maksimal ${live.per_visitor} run per pengunjung per hari.`);
}

/* ---------------- pack */
async function viewPack(id, tab) {
  setNav("queue");
  loading(6);
  const data = await api(`/api/packs/${id}`);
  const { manifest: m, run, live } = data;
  const review = run ? await api(`/api/packs/${id}/review`).catch(() => ({})) : {};
  const app = m.application;
  const head = h("section", { class: "panel verdict", "aria-labelledby": "ph" },
    h("div", {},
      h("p", { class: "small muted" }, h("a", { href: "#/" }, "Antrian"), " / ", m.product === "invoice" ? "Pendanaan Invoice" : "Pendanaan Koperasi"),
      h("h1", { id: "ph", style: "margin-top:6px" }, app.applicant),
      h("p", { class: "muted small", style: "margin-top:4px" }, `${m.label}. Pengajuan ${money(app.requested_amount)}, tenor ${app.tenor_months} bulan.`),
      h("div", { class: "counts" }, run ? counts(run.severity_counts) : h("span", { class: "chip neutral" }, "Belum dijalankan")),
      run ? recBox(run) : null),
    runControls(id, run, live));
  const tabs = h("nav", { class: "tabs", "aria-label": "Bagian paket" },
    ...[["", "Ringkasan"], ["flags", "Temuan"], ["memo", "Memo"]].map(([t, label]) =>
      h("a", { href: `#/pack/${id}${t ? "/" + t : ""}`, "aria-current": (tab || "") === t ? "page" : null }, label)));
  let body;
  if (!run) body = h("div", { class: "notice" }, "Paket ini belum dijalankan. Gunakan tombol jalankan di atas.");
  else if (tab === "flags") body = flagsView(id, run, review);
  else if (tab === "memo") body = memoView(id, run, m);
  else body = overviewView(id, run, m, data.slots);
  main.replaceChildren(head, tabs, body);
}

function recBox(run) {
  const v = run.verdict || { code: "unclear", label: run.next_action, note: run.next_action_note, reasons: [] };
  const shown = v.reasons.slice(0, 5);
  return h("section", { class: `action rec-${v.code}`, "aria-label": "Rekomendasi copilot" },
    h("p", { class: "small muted" }, "Rekomendasi copilot atas data (bukan keputusan kredit)"),
    h("strong", {}, v.label), h("span", { class: "small" }, v.note),
    shown.length ? h("ul", { class: "small" }, shown.map((r) => h("li", {}, r)),
      v.reasons.length > shown.length ? h("li", { class: "muted" }, `dan ${v.reasons.length - shown.length} lainnya di tab Temuan`) : null) : null);
}

function runControls(id, run, live) {
  const status = h("p", { class: "small muted", role: "status", "aria-live": "polite" });
  const btn = h("button", { class: "btn", type: "button", disabled: STATIC || !live || !live.enabled ? true : null }, "Jalankan ulang dengan AI");
  btn.addEventListener("click", async () => {
    btn.disabled = true; btn.textContent = "Menjalankan… (1 sampai 2 menit)";
    status.textContent = "AI sedang membaca dokumen. Pemeriksaan berjalan setelahnya.";
    try { await api(`/api/packs/${id}/run`, { method: "POST", headers: { "content-type": "application/json" }, body: "{}" }); route(); }
    catch (e) { status.textContent = e.message; btn.disabled = false; btn.textContent = "Coba lagi"; }
  });
  const why = STATIC ? "Butuh server dengan API key (lihat README)." : (!live || !live.enabled ? "Server ini tidak memiliki API key." : `Sisa kuota hari ini: ${live.daily_cap - live.used_today}.`);
  return h("div", { class: "stack", style: "min-width:240px" },
    h("dl", { class: "kv" },
      h("dt", {}, "Hasil"), h("dd", {}, modeLabel(run)),
      h("dt", {}, "Waktu"), h("dd", {}, run ? fmtDate(run.run_at) : "n/a"),
      h("dt", {}, "Durasi"), h("dd", { class: "num" }, run ? `${run.cost.seconds.toLocaleString("id-ID")} detik` : "n/a"),
      h("dt", {}, "Panggilan AI"), h("dd", { class: "num" }, run ? `${run.cost.calls} (token ${run.cost.input_tokens.toLocaleString("id-ID")} masuk, ${run.cost.output_tokens.toLocaleString("id-ID")} keluar)` : "n/a")),
    btn, h("p", { class: "small muted" }, why), status);
}

function overviewView(id, run, m, slotList) {
  const x = run.extraction;
  const slots = Object.keys(x.slots);
  const fields = slots.reduce((n, s) => n + JSON.stringify(x.slots[s].fields).split('"q"').length - 1, 0);
  const groups = new Set(run.flags.map((f) => f.group)).size;
  const steps = [
    ["Upload", `${new Set(Object.values(m.files)).size} file untuk ${slotList.length} slot checklist`, "Sistem"],
    ["Extract", `${fields} nilai dibaca, ${run.confirm.length} perlu konfirmasi`, run.mode === "gemini" ? "AI + kode" : "Offline"],
    ["Check", `${run.passed.length} lolos, ${run.flags.length} temuan`, "Kode"],
    ["Flag", `${groups} kelompok akar masalah`, "Kode"],
    ["Decide", `Rekomendasi: ${REC[run.verdict?.code || "unclear"][1]}. Analis memutuskan`, "Manusia"],
  ];
  const checklist = slotList.map(([slot, label, req, extra]) => {
    const file = m.files[slot];
    const s = x.slots[slot];
    const chip = file ? (s && s.scan ? h("span", { class: "chip sev-Info" }, "Ada, hasil scan") : h("span", { class: "chip sev-Pass" }, "Ada"))
      : h("span", { class: `chip ${req ? "sev-High" : "sev-Medium"}` }, req ? "Tidak ada (wajib)" : "Tidak ada (opsional)");
    const link = file && fileUrl(id, file) ? h("a", { href: fileUrl(id, file), target: "_blank", rel: "noopener" }, file) : (file || "");
    return h("li", {}, h("div", {}, label, extra ? h("span", { class: "chip neutral", style: "margin-left:6px" }, "Tambahan, di luar RIPLAY") : null,
      h("div", { class: "file" }, link)), chip);
  });
  return h("div", { class: "grid-2" },
    h("section", { class: "panel stack", "aria-labelledby": "s1" },
      h("h2", { id: "s1" }, "Lima langkah"),
      h("ol", { class: "steps" }, steps.map(([t, d, who], i) => h("li", {}, h("b", {}, `${i + 1}. ${t}`), h("span", {}, d), h("div", { class: "who" }, h("span", { class: "chip neutral" }, who))))),
      h("div", {}, h("h3", {}, "Cek produksi (dirancang, belum dipanggil di prototype)"),
        h("p", { class: "small muted", style: "margin-top:4px" }, "Berjalan hanya jika tidak ada Blocker (cost gate), supaya Mekar tidak membayar cek biro untuk paket yang gagal di dokumen."),
        h("div", { class: "locked" }, ["AHU Online", "ODS Kemenkop", "OSS", "Satgas PASTI", "DTTOT", "e-Faktur QR", "SLIK OJK", "Fintech Data Center", "e-KYC Dukcapil", "PEFINDO / CLIK", "Konfirmasi pembeli"]
          .map((t) => h("span", { class: "chip neutral" }, t)))),
      run.confirm.length ? h("div", { class: "notice warn" }, h("strong", {}, `${run.confirm.length} nilai perlu dikonfirmasi analis. `),
        "Kutipan nilai ini tidak ditemukan di halamannya, jadi nilai tidak dipakai dalam pemeriksaan.") : null),
    h("section", { class: "panel", "aria-labelledby": "s2" },
      h("h2", { id: "s2" }, "Checklist RIPLAY"),
      h("p", { class: "small muted", style: "margin:4px 0 8px" }, m.product === "koperasi"
        ? "Dokumen dummy bisa diunduh. Untuk Koperasi, laporan keuangan, aging pinjaman dan RAT ditambahkan karena RIPLAY saat ini tidak memintanya, padahal plafon butuh angka keuangan."
        : "Dokumen dummy bisa diunduh dan diperiksa sendiri."),
      h("ul", { class: "check-list" }, checklist)));
}

/* ---------------- flags */
const REASONS = [["extraction_wrong", "Hasil baca salah"], ["acceptable_variant", "Variasi yang dapat diterima"], ["newer_document", "Sudah ada dokumen terbaru"], ["risk_accepted", "Risiko diterima"]];

function flagsView(id, run, review) {
  const groups = [];
  run.flags.forEach((f, i) => {
    let g = groups.find((x) => x.key === f.group);
    if (!g) groups.push((g = { key: f.group, items: [] }));
    g.items.push({ f, i });
  });
  const detail = h("section", { class: "panel evidence", "aria-live": "polite", "aria-labelledby": "fd" });
  const list = h("div", { class: "flag-list", role: "list" });
  const select = (gi, user) => {
    list.querySelectorAll(".flag-btn").forEach((b, j) => b.setAttribute("aria-current", j === gi ? "true" : "false"));
    renderFlag(detail, id, groups[gi], review);
    if (user && matchMedia("(max-width: 900px)").matches) detail.scrollIntoView({ block: "start" }); // detail sits below the list on narrow screens
  };
  groups.forEach((g, gi) => {
    const top = g.items[0].f;
    const done = g.items.every(({ i }) => review[i]);
    list.append(h("div", { role: "listitem" }, h("button", { class: "flag-btn", type: "button", onclick: () => select(gi, true) },
      h("span", { class: "row", style: "gap:6px" }, sevChip(top.severity), g.items.length > 1 ? h("span", { class: "chip neutral" }, `${g.items.length} temuan`) : null),
      h("span", { class: "t" }, top.title),
      done ? h("span", { class: "reviewed" }, "Sudah ditinjau") : null)));
  });
  const passed = h("details", { class: "panel passed" }, h("summary", {}, `${run.passed.length} pemeriksaan lolos`),
    h("ul", {}, run.passed.map((p) => h("li", {}, `${p.check}: ${p.what}`))));
  if (!groups.length) {
    return h("div", { class: "stack" }, h("div", { class: "notice" }, h("strong", {}, "Tidak ada temuan dokumen. "),
      "Paket tidak berlabel bersih: verifikasi eksternal (registri, biro kredit, konfirmasi pembeli) tetap diperlukan."), passed);
  }
  setTimeout(() => select(0));
  return h("div", { class: "stack" },
    h("div", { class: "work" }, h("div", { class: "stack" }, list, passed), detail));
}

function renderFlag(box, id, group, review) {
  const kids = [];
  group.items.forEach(({ f, i }, n) => {
    kids.push(h("div", { class: n ? "review" : "" },
      h("div", { class: "row", style: "gap:8px" }, sevChip(f.severity), h("span", { class: "chip neutral" }, f.check)),
      h("h2", { id: n ? null : "fd", style: "margin-top:10px" }, f.title),
      h("p", { style: "margin-top:6px" }, f.detail),
      f.evidence.length ? h("div", { class: "ev-grid" }, f.evidence.map((e) => evidence(id, e))) : null,
      reviewForm(id, i, review[i])));
  });
  box.replaceChildren(...kids);
}

function evidence(id, e) {
  const cap = h("figcaption", {}, h("strong", {}, e.label), e.file ? ` (${e.file}${e.p ? `, hal. ${e.p}` : ""})` : "",
    e.q ? h("span", { class: "quote" }, e.q) : null);
  if (!e.file || !e.p) return h("figure", { class: "ev", style: "margin:0" }, cap, h("div", { class: "record" }, "Catatan dari basis data Mekar (mock untuk prototype)."));
  const src = pageImg(id, e.file, e.p);
  return h("figure", { class: "ev", style: "margin:0" }, cap,
    src ? h("img", { src, alt: `${e.file} halaman ${e.p}`, loading: "lazy", width: "595", height: "842" }) : h("div", { class: "record" }, "Pratinjau halaman tidak tersedia."));
}

function reviewForm(id, idx, saved) {
  const status = h("p", { class: "small", role: "status", "aria-live": "polite" }, saved ? savedText(saved) : "");
  const reason = h("select", { id: `r${idx}`, name: "reason", autocomplete: "off" }, REASONS.map(([v, t]) => h("option", { value: v }, t)));
  const note = h("textarea", { id: `n${idx}`, name: "note", autocomplete: "off", placeholder: "Contoh: akta perubahan 2026 sudah diterima…" });
  const send = async (action) => {
    status.textContent = "Menyimpan…";
    try {
      const r = await api(`/api/packs/${id}/review`, { method: "POST", headers: { "content-type": "application/json" },
        body: JSON.stringify({ flag_index: idx, action, reason: action === "override" ? reason.value : "", note: note.value }) });
      status.textContent = savedText(r[String(idx)]);
    } catch (e) { status.textContent = e.message; }
  };
  return h("form", { class: "review", onsubmit: (ev) => ev.preventDefault() },
    h("fieldset", {}, h("legend", {}, "Keputusan analis atas temuan ini"),
      h("div", { class: "grid-2" },
        h("label", { class: "field", for: `r${idx}` }, "Alasan jika ditolak (override)", reason),
        h("label", { class: "field", for: `n${idx}` }, "Catatan", note)),
      h("div", { class: "row", style: "margin-top:10px" },
        h("button", { class: "btn", type: "button", onclick: () => send("accept") }, "Terima temuan"),
        h("button", { class: "btn ghost", type: "button", onclick: () => send("override") }, "Override dengan alasan")),
      status));
}
function savedText(s) {
  if (!s) return "";
  const r = REASONS.find(([v]) => v === s.reason);
  return s.action === "accept" ? "Tersimpan: temuan diterima." : `Tersimpan: override (${r ? r[1] : s.reason}).`;
}

/* ---------------- memo */
function memoView(id, run, m) {
  const app = m.application, L = run.limit, memo = run.memo;
  const bySev = SEV.map((s) => [s, run.flags.filter((f) => f.severity === s)]).filter(([, a]) => a.length);
  const copyBtn = h("button", { class: "btn ghost", type: "button" }, "Salin pesan");
  const copied = h("span", { class: "small muted", role: "status", "aria-live": "polite" });
  copyBtn.addEventListener("click", async () => {
    try { await navigator.clipboard.writeText(memo.partner_message); copied.textContent = "Tersalin."; }
    catch { copied.textContent = "Tidak bisa menyalin otomatis; pilih teks secara manual."; }
  });
  const limit = L.status === "ok"
    ? h("div", { class: "stack" },
      h("p", { class: "band num" }, `${money(L.low)} sampai ${money(L.high)}`),
      h("p", { class: "small" }, `Pengajuan ${money(L.requested)} ${L.position}.`),
      L.hold ? h("div", { class: "notice err" }, L.hold) : null,
      h("div", { class: "table-wrap" }, h("table", {},
        h("thead", {}, h("tr", {}, h("th", {}, "Batas"), h("th", { class: "num" }, "Ketat"), h("th", { class: "num" }, "Standar"))),
        h("tbody", {}, L.caps.map((c) => h("tr", {},
          h("td", {}, c.name, c.name === L.binding_low || c.name === L.binding_high ? h("span", { class: "chip neutral", style: "margin-left:6px" }, "pembatas") : null,
            h("div", { class: "small muted" }, c.how)),
          h("td", { class: "num" }, money(c.strict)), h("td", { class: "num" }, money(c.standard))))))),
      h("p", { class: "small muted" }, L.note))
    : h("div", { class: "notice warn" }, h("strong", {}, "Rentang tidak dihitung. "), L.reason);
  return h("article", { class: "memo stack" },
    h("section", { class: "panel" }, h("h2", {}, "Ringkasan"), h("p", {}, memo.summary),
      h("p", { class: "small muted", style: "margin-top:8px" }, `Sumber ringkasan: ${memo.summary_source}. Angka dan temuan berasal dari kode, bukan dari AI.`)),
    h("div", { class: "grid-2" },
      h("section", { class: "panel" }, h("h2", {}, "Fakta pengajuan"), h("dl", { class: "kv", style: "margin-top:10px" },
        h("dt", {}, "Pemohon"), h("dd", {}, app.applicant), h("dt", {}, "Produk"), h("dd", {}, app.product),
        h("dt", {}, "Jumlah"), h("dd", { class: "num" }, money(app.requested_amount)), h("dt", {}, "Tenor"), h("dd", {}, `${app.tenor_months} bulan`),
        h("dt", {}, "Rencana cair"), h("dd", {}, app.planned_disbursement), h("dt", {}, "Tujuan"), h("dd", {}, app.purpose))),
      h("section", { class: "panel" }, h("h2", {}, "Rentang plafon konservatif"), limit)),
    h("section", { class: "panel" }, h("h2", {}, "Temuan per tingkat"),
      bySev.length ? bySev.map(([s, arr]) => h("div", { style: "margin-top:10px" }, sevChip(s, arr.length),
        h("ul", { class: "small", style: "margin:6px 0 0; padding-left:18px" }, arr.map((f) => h("li", {}, f.title)))))
        : h("p", { class: "muted" }, "Tidak ada temuan dokumen. Verifikasi eksternal tertunda.")),
    h("section", { class: "panel" }, h("h2", {}, "Pesan untuk mitra"),
      memo.partner_message ? [h("p", { class: "small muted", style: "margin:4px 0 10px" }, "Hanya kekurangan dokumen. Temuan fraud tidak dikirim ke mitra."),
        run.verdict?.code === "fraud" ? h("div", { class: "notice err", style: "margin-bottom:10px" },
          h("strong", {}, "Draf ditahan. "), "Jangan kirim ke mitra sebelum anti-fraud selesai meninjau.") : null,
        h("div", { class: "msg" }, memo.partner_message),
        run.verdict?.code === "fraud" ? null : h("div", { class: "row", style: "margin-top:10px" }, copyBtn, copied)]
        : h("p", { class: "muted" }, "Tidak ada dokumen yang perlu diminta.")),
    h("p", { class: "small muted" }, "Copilot memberi rekomendasi atas kejelasan data dan rentang plafon dari kode. Copilot tidak menyetujui atau menolak kredit. Keputusan ada pada analis dan komite kredit."));
}

/* ---------------- builder */
async function viewBuilder() {
  setNav("builder");
  loading(3);
  const errors = await api("/api/errors");
  let product = "invoice";
  const box = h("div", {});
  const status = h("p", { class: "small", role: "status", "aria-live": "polite" });
  const go = h("button", { class: "btn", type: "button", disabled: STATIC ? true : null }, "Buat paket dan periksa");
  const seg = h("div", { class: "seg", role: "group", "aria-label": "Produk" });
  const draw = () => {
    seg.replaceChildren(...[["invoice", "Invoice"], ["koperasi", "Koperasi"]].map(([v, t]) =>
      h("button", { type: "button", "aria-pressed": String(product === v), onclick: () => { product = v; draw(); } }, t)));
    box.replaceChildren(h("ul", { class: "err-list" }, Object.entries(errors[product]).map(([k, label]) =>
      h("li", {}, h("label", {}, h("input", { type: "checkbox", value: k, name: "err" }), h("span", {}, label))))));
  };
  draw();
  go.addEventListener("click", async () => {
    const chosen = [...box.querySelectorAll("input:checked")].map((i) => i.value);
    go.disabled = true; status.textContent = "Membuat dokumen dan menjalankan pemeriksaan…";
    try {
      const r = await api("/api/generate", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ product, errors: chosen }) });
      location.hash = `#/pack/${r.pack_id}/flags`;
    } catch (e) { status.textContent = e.message; go.disabled = false; }
  });
  main.replaceChildren(
    h("div", { class: "page-head" }, h("div", {}, h("h1", {}, "Buat paket uji"),
      h("p", { class: "muted" }, "Pilih kesalahan yang ditanam. Sistem membuat paket dokumen dummy baru, lalu memeriksanya. Hasil pertama memakai pembacaan offline; buka paketnya lalu jalankan ulang dengan AI untuk menguji pembacaan dokumen."))),
    STATIC ? staticNotice() : null,
    h("section", { class: "panel stack" }, seg, box, h("div", { class: "row" }, go, status)));
}

/* ---------------- scorecard */
async function viewScorecard() {
  setNav("scorecard");
  loading(5);
  const q = new URLSearchParams(location.hash.split("?")[1] || "");
  const mode = q.get("mode") || "all";
  const card = await api(`/api/scorecard?mode=${mode}&last=3`);
  const pct = (x) => (x === null || x === undefined ? "n/a" : `${Math.round(x * 100)}%`);
  const packRows = [];
  for (const [pack, p] of Object.entries(card.packs)) {
    if (!p.runs.length) packRows.push(h("tr", {}, h("td", {}, pack), h("td", { colspan: "7", class: "muted" }, "Belum ada run untuk mode ini")));
    for (const r of p.runs) {
      packRows.push(h("tr", {},
        h("td", {}, h("a", { href: `#/pack/${pack}/flags` }, pack), h("div", { class: "small muted" }, `${p.planted} kesalahan ditanam`)),
        h("td", { class: "small" }, r.mode === "gemini" ? `Live (${r.model})` : "Offline", h("div", { class: "muted" }, fmtDate(r.run_at))),
        h("td", { class: "num" }, p.planted ? pct(r.recall) : "n/a"),
        h("td", { class: "num" }, String(r.false_flags.length)),
        h("td", { class: "num" }, pct(r.extraction_accuracy)),
        h("td", { class: "num" }, String(r.confirm)),
        h("td", { class: "num" }, `${r.seconds} dtk`),
        h("td", { class: "num" }, `${r.input_tokens.toLocaleString("id-ID")} / ${r.output_tokens.toLocaleString("id-ID")}`)));
    }
  }
  const checkRows = Object.entries(card.by_check).map(([err, b]) => h("tr", {},
    h("td", {}, b.description, h("div", { class: "small muted" }, b.check)), h("td", {}, sevChip(b.severity)),
    h("td", { class: "num" }, `${b.hits} / ${b.runs}`),
    h("td", {}, h("div", { class: "bar", role: "img", "aria-label": `${b.hits} dari ${b.runs}` }, h("i", { style: `width:${b.runs ? (100 * b.hits) / b.runs : 0}%` })))));
  const modeSel = h("select", { id: "mode", name: "mode", autocomplete: "off" }, [["all", "Semua run"], ["gemini", "Live AI saja"], ["offline", "Offline saja"]]
    .map(([v, t]) => h("option", { value: v, selected: v === mode ? true : null }, t)));
  modeSel.addEventListener("change", () => (location.hash = `#/scorecard?mode=${modeSel.value}`));
  main.replaceChildren(
    h("div", { class: "page-head" }, h("div", {}, h("h1", {}, "Scorecard"),
      h("p", { class: "muted" }, "Hasil 3 run terakhir per paket, dinilai terhadap kunci jawaban (data/answer_key.json). Run offline hanya membuktikan aturan bekerja jika pembacaan sempurna. Run live mengukur AI.")),
      h("label", { class: "field", for: "mode" }, "Tampilkan", modeSel)),
    h("section", { class: "panel table-wrap" }, h("h2", {}, "Per run"),
      h("table", { style: "margin-top:8px" }, h("thead", {}, h("tr", {}, h("th", {}, "Paket"), h("th", {}, "Mode"), h("th", { class: "num" }, "Recall"),
        h("th", { class: "num" }, "Alarm palsu"), h("th", { class: "num" }, "Akurasi baca"), h("th", { class: "num" }, "Perlu konfirmasi"),
        h("th", { class: "num" }, "Waktu"), h("th", { class: "num" }, "Token masuk / keluar"))), h("tbody", {}, packRows))),
    h("section", { class: "panel table-wrap", style: "margin-top:16px" }, h("h2", {}, "Per kesalahan yang ditanam"),
      h("table", { style: "margin-top:8px" }, h("thead", {}, h("tr", {}, h("th", {}, "Kesalahan"), h("th", {}, "Tingkat"), h("th", { class: "num" }, "Tertangkap"), h("th", {}, ""))),
        h("tbody", {}, checkRows))));
}

/* ---------------- about */
function viewAbout() {
  setNav("about");
  const step = (t, d) => h("li", {}, h("b", {}, t), h("span", {}, d));
  main.replaceChildren(h("div", { class: "page-head" }, h("div", {}, h("h1", {}, "Cara kerja"),
    h("p", { class: "muted" }, "AI membaca dokumen. Kode menjalankan semua pemeriksaan dan hitungan. Analis memutuskan."))),
    h("div", { class: "grid-2" },
      h("section", { class: "panel stack" }, h("h2", {}, "Lima langkah"),
        h("ol", { class: "steps" },
          step("1. Upload", "Setiap file masuk ke slot checklist RIPLAY Umum, jadi tidak perlu klasifikasi AI."),
          step("2. Extract", "Scan dibaca model vision; dokumen teks dibaca dari lapisan teksnya; baris rekening koran diurai oleh kode. Setiap nilai menyimpan halaman dan kutipannya."),
          step("3. Check", "Kelengkapan, format NIK, NIB dan NPWP, nama dan jabatan antar dokumen, invoice terhadap MOU dan riwayat pendanaan, saldo berjalan, pendapatan terhadap dana masuk, teks tersembunyi."),
          step("4. Flag", "Temuan dikelompokkan per akar masalah dan diberi tingkat Blocker, High, Medium atau Info."),
          step("5. Decide", "Rekomendasi copilot atas data (jelas, belum jelas, indikasi fraud), rentang plafon konservatif dari laporan keuangan, ringkasan AI singkat, lalu keputusan analis dengan kode alasan."))),
      h("section", { class: "panel stack" }, h("h2", {}, "Pengaman"),
        h("ul", { class: "small", style: "margin:0; padding-left:18px; display:grid; gap:8px" },
          h("li", {}, "Teks tersembunyi dibuang sebelum AI membaca halaman, lalu dilaporkan sebagai temuan."),
          h("li", {}, "Nilai hanya dipakai jika kutipannya ada di halaman itu (lapisan teks, atau OCR Tesseract untuk scan). Jika tidak, analis diminta mengonfirmasi."),
          h("li", {}, "AI hanya membaca dan meringkas. Rekomendasi dan rentang plafon dibuat oleh kode dengan aturan yang bisa diperiksa. Tidak ada persetujuan atau penolakan kredit otomatis."),
          h("li", {}, "Paket tanpa temuan tidak diberi label bersih. Verifikasi eksternal tetap diperlukan."),
          h("li", {}, "Pesan ke mitra hanya berisi kekurangan dokumen, bukan temuan fraud.")),
        h("h2", {}, "Batas prototype"),
        h("ul", { class: "small", style: "margin:0; padding-left:18px; display:grid; gap:8px" },
          h("li", {}, "Registri, biro kredit dan konfirmasi pembeli dirancang tetapi belum dipanggil."),
          h("li", {}, "Riwayat pendanaan dan pemohon Mekar adalah file mock."),
          h("li", {}, "Parameter plafon adalah asumsi prototype: Invoice 60% sampai 80% invoice, 1 sampai 1,5 bulan omzet, 1,5 sampai 2 kali pembayaran pembeli per bulan; Koperasi DSCR 1,5 sampai 1,25 atas SHU terendah dan 5% sampai 8% pinjaman lancar."),
          h("li", {}, "Semua dokumen fiktif dan bertanda DATA DUMMY.")))));
}

/* ---------------- router */
async function route() {
  const hash = (location.hash || "#/").split("?")[0];
  const parts = hash.replace(/^#\/?/, "").split("/").filter(Boolean);
  try {
    if (!parts.length) await viewQueue();
    else if (parts[0] === "pack" && parts[1]) await viewPack(parts[1], parts[2] || "");
    else if (parts[0] === "builder") await viewBuilder();
    else if (parts[0] === "scorecard") await viewScorecard();
    else if (parts[0] === "about") viewAbout();
    else { main.replaceChildren(h("div", { class: "notice" }, "Halaman tidak ditemukan. ", h("a", { href: "#/" }, "Kembali ke antrian"))); }
  } catch (e) { showError(e); }
  window.scrollTo(0, 0);
}
window.addEventListener("hashchange", route);
// the hash is the router, so the skip link moves focus instead of changing the hash
document.querySelector(".skip").addEventListener("click", (e) => { e.preventDefault(); main.focus(); });
route();
