"use strict";
/* MEKAR Credit Copilot front end. Works against the API, or against window.STATIC_DATA (static site in docs/, built by tools/build_static.py). */

const STATIC = window.STATIC_DATA || null;
const SEV = ["Blocker", "High", "Medium", "Info"];
const when = new Intl.DateTimeFormat("en-GB", { dateStyle: "medium", timeStyle: "short" });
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
const money = (n) => (n === null || n === undefined ? "n/a" : `Rp ${Math.round(n).toLocaleString("en-US")}`);
const mio = (n) => (n === null || n === undefined ? "n/a" : Math.floor(n / 1e6).toLocaleString("en-US"));
const sevChip = (s, n) => h("span", { class: `chip sev-${s}` }, n === undefined ? s : `${n} ${s}`);
const tip = (text, end) => h("span", { class: end ? "tip end" : "tip", tabindex: "0", role: "note", "aria-label": text, "data-tip": text }, "?");
const OFFLINE = "Not available in this demo. It needs the live server.";

async function api(path, opts) {
  if (STATIC) return staticApi(path, opts);
  const r = await fetch(path, opts);
  const body = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(body.detail || `Request failed (${r.status})`);
  return body;
}
function staticApi(path, opts) {
  if (opts && opts.method === "POST") throw new Error(OFFLINE);
  if (path === "/api/packs") return { packs: STATIC.packs, live: { enabled: false } };
  if (path === "/api/errors") return STATIC.errors;
  if (path.startsWith("/api/scorecard")) return STATIC.scorecards[new URLSearchParams(path.split("?")[1]).get("mode") || "all"];
  const m = path.match(/^\/api\/packs\/([^/]+)(\/review)?$/);
  if (m && m[2]) return {};
  if (m) return { ...STATIC.detail[m[1]], live: { enabled: false } };
  throw new Error("Not available");
}
const pageImg = (packId, file, p) => STATIC ? (STATIC.images[`${packId}/${file}/${p}`] || "") : `/api/packs/${packId}/page/${encodeURIComponent(file)}/${p}.jpg`;
const fileUrl = (packId, file) => STATIC ? STATIC.files[`${packId}/${file}`] : `/api/packs/${packId}/file/${encodeURIComponent(file)}`;

function loading(lines = 4) {
  main.replaceChildren(h("div", { class: "panel stack", "aria-busy": "true", "aria-label": "Loading" },
    ...Array.from({ length: lines }, (_, i) => h("div", { class: "skel", style: `width:${90 - i * 12}%` }))));
}
function showError(e) {
  main.replaceChildren(h("div", { class: "notice err", role: "alert" }, h("strong", {}, "Could not load. "), e.message,
    " ", h("a", { href: "#/" }, "Back to applications")));
}
function setNav(key) {
  document.querySelectorAll("[data-nav]").forEach((a) => (a.dataset.nav === key ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")));
}
const REC = { fraud: ["sev-Blocker", "Possible fraud"], unclear: ["sev-Medium", "Needs clarification"], clear: ["sev-Pass", "Data clear"] };
const recChip = (v) => (v ? h("span", { class: `chip ${REC[v.code][0]}` }, REC[v.code][1]) : null);
function counts(sev) {
  const kids = SEV.filter((s) => sev && sev[s]).map((s) => sevChip(s, sev[s]));
  return kids.length ? kids : [h("span", { class: "chip sev-Pass" }, "No findings")];
}
const productName = (p) => (p === "invoice" ? "Invoice financing" : "Koperasi financing");

/* ---------------- queue */
async function viewQueue() {
  setNav("queue");
  loading();
  const { packs } = await api("/api/packs");
  const rows = packs.map((p) => h("tr", { class: "qrow" },
    h("td", { "data-l": "Applicant" }, h("a", { class: "pack-link", href: `#/pack/${p.pack_id}` }, p.application.applicant),
      h("div", { class: "small muted" }, `Ref ${p.pack_id.toUpperCase()}`)),
    h("td", { "data-l": "Product" }, p.product === "invoice" ? "Invoice" : "Koperasi"),
    h("td", { class: "num", "data-l": "Amount" }, money(p.application.requested_amount)),
    h("td", { "data-l": "Findings" }, h("div", { class: "counts", style: "margin:0" }, p.run ? counts(p.run.severity_counts) : h("span", { class: "chip neutral" }, "Not checked"))),
    h("td", { "data-l": "Recommendation" }, p.run ? (recChip(p.run.verdict) || h("span", { class: "small" }, p.run.next_action)) : ""),
    h("td", { class: "small muted", "data-l": "Checked" }, p.run ? fmtDate(p.run.run_at) : "")));
  main.replaceChildren(
    h("div", { class: "page-head" }, h("h1", {}, "Applications")),
    h("div", { class: "panel table-wrap", style: "padding:6px 8px" }, packs.length ? h("table", { class: "queue" },
      h("thead", {}, h("tr", {}, h("th", {}, "Applicant"), h("th", {}, "Product"), h("th", { class: "num" }, "Amount"),
        h("th", {}, "Findings"), h("th", {}, "Recommendation"), h("th", {}, "Checked"))),
      h("tbody", {}, rows)) : h("p", { class: "muted", style: "padding:14px" }, "No applications yet.")));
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
      h("p", { class: "small muted" }, h("a", { href: "#/" }, "Applications"), " / ", productName(m.product)),
      h("h1", { id: "ph", style: "margin-top:6px" }, app.applicant),
      h("p", { class: "muted small", style: "margin-top:4px" }, `Ref ${id.toUpperCase()} · ${money(app.requested_amount)} · ${app.tenor_months} months`),
      h("div", { class: "counts" }, run ? counts(run.severity_counts) : h("span", { class: "chip neutral" }, "Not checked")),
      run ? recBox(run) : null),
    runControls(id, run, live));
  const tabs = h("nav", { class: "tabs", "aria-label": "Application sections" },
    ...[["", "Documents"], ["flags", "Findings"], ["memo", "Memo"]].map(([t, label]) =>
      h("a", { href: `#/pack/${id}${t ? "/" + t : ""}`, "aria-current": (tab || "") === t ? "page" : null }, label)));
  let body;
  if (!run) body = h("div", { class: "notice" }, "This application has not been checked yet.");
  else if (tab === "flags") body = flagsView(id, run, review);
  else if (tab === "memo") body = memoView(id, run, m);
  else body = overviewView(id, run, m, data.slots);
  main.replaceChildren(head, tabs, body);
}

function recBox(run) {
  const v = run.verdict || { code: "unclear", label: run.next_action, note: run.next_action_note, reasons: [] };
  const shown = v.reasons.slice(0, 5);
  return h("section", { class: `action rec-${v.code}`, "aria-label": "Recommendation" },
    h("p", { class: "lbl" }, "Recommendation", tip("Based on document quality only. It does not approve or decline credit.")),
    h("strong", {}, v.label), h("span", { class: "small" }, v.note),
    shown.length ? h("ul", { class: "small" }, shown.map((r) => h("li", {}, r)),
      v.reasons.length > shown.length ? h("li", { class: "muted" }, `and ${v.reasons.length - shown.length} more in Findings`) : null) : null);
}

function runControls(id, run, live) {
  const status = h("p", { class: "small muted", role: "status", "aria-live": "polite" });
  const off = STATIC || !live || !live.enabled;
  const btn = h("button", { class: "btn", type: "button", disabled: off ? true : null, title: off ? OFFLINE : null }, "Re-run check");
  btn.addEventListener("click", async () => {
    btn.disabled = true; btn.textContent = "Checking… (1 to 2 min)";
    try { await api(`/api/packs/${id}/run`, { method: "POST", headers: { "content-type": "application/json" }, body: "{}" }); route(); }
    catch (e) { status.textContent = e.message; btn.disabled = false; btn.textContent = "Try again"; }
  });
  return h("div", { class: "side" },
    h("dl", { class: "kv" },
      h("dt", {}, "Last checked"), h("dd", {}, run ? fmtDate(run.run_at) : "Never"),
      h("dt", {}, "Values to confirm"), h("dd", { class: "tnum" }, run ? String(run.confirm.length) : "n/a")),
    btn, off ? h("p", { class: "small muted" }, "Re-run needs the live server.") : null, status);
}

function overviewView(id, run, m, slotList) {
  const x = run.extraction;
  const checklist = slotList.map(([slot, label, req, extra]) => {
    const file = m.files[slot];
    const s = x.slots[slot];
    const chip = file ? (s && s.scan ? h("span", { class: "chip sev-Info" }, "Received, scan") : h("span", { class: "chip sev-Pass" }, "Received"))
      : h("span", { class: `chip ${req ? "sev-High" : "sev-Medium"}` }, req ? "Missing" : "Missing, optional");
    const link = file && fileUrl(id, file) ? h("a", { href: fileUrl(id, file), target: "_blank", rel: "noopener" }, file) : (file || "");
    return h("li", {}, h("div", {}, label, extra ? tip("Credit requirement on top of RIPLAY. Needed to compute the limit.") : null,
      h("div", { class: "file" }, link)), chip);
  });
  const received = slotList.filter(([slot]) => m.files[slot]).length;
  return h("div", { class: "stack" },
    run.confirm.length ? h("div", { class: "notice warn" }, h("strong", {}, `${run.confirm.length} values to confirm. `),
      "Their quotes were not found on the page, so the checks did not use them.") : null,
    h("section", { class: "panel", "aria-labelledby": "s2" },
      h("h2", { id: "s2" }, `Documents ${received} of ${slotList.length}`),
      h("ul", { class: "check-list" }, checklist)));
}

/* ---------------- flags */
const REASONS = [["extraction_wrong", "Value read wrongly"], ["acceptable_variant", "Acceptable variant"], ["newer_document", "Newer document received"], ["risk_accepted", "Risk accepted"]];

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
      h("span", { class: "row", style: "gap:6px" }, sevChip(top.severity), g.items.length > 1 ? h("span", { class: "chip neutral" }, `${g.items.length} findings`) : null),
      h("span", { class: "t" }, top.title),
      done ? h("span", { class: "reviewed" }, "Reviewed") : null)));
  });
  const passed = h("details", { class: "panel passed" }, h("summary", {}, `${run.passed.length} checks passed`),
    h("ul", {}, run.passed.map((p) => h("li", {}, p.what))));
  if (!groups.length) {
    return h("div", { class: "stack" }, h("div", { class: "notice" }, h("strong", {}, "No document findings. "),
      "Registry, credit bureau and buyer checks are still required."), passed);
  }
  setTimeout(() => select(0));
  return h("div", { class: "stack" },
    h("div", { class: "work" }, h("div", { class: "stack" }, list, passed), detail));
}

function renderFlag(box, id, group, review) {
  const kids = [];
  group.items.forEach(({ f, i }, n) => {
    kids.push(h("div", { class: n ? "review" : "" },
      sevChip(f.severity),
      h("h2", { id: n ? null : "fd", style: "margin-top:10px" }, f.title),
      h("p", { style: "margin-top:6px" }, f.detail),
      f.evidence.length ? h("div", { class: "ev-grid" }, f.evidence.map((e) => evidence(id, e))) : null,
      reviewForm(id, i, review[i])));
  });
  box.replaceChildren(...kids);
}

function evidence(id, e) {
  const cap = h("figcaption", {}, h("strong", {}, e.label), e.file ? ` (${e.file}${e.p ? `, p. ${e.p}` : ""})` : "",
    e.q ? h("span", { class: "quote" }, e.q) : null);
  if (!e.file || !e.p) return h("figure", { class: "ev", style: "margin:0" }, cap, h("div", { class: "record" }, "Mekar internal record."));
  const src = pageImg(id, e.file, e.p);
  return h("figure", { class: "ev", style: "margin:0" }, cap,
    src ? h("img", { src, alt: `${e.file} page ${e.p}`, loading: "lazy", width: "595", height: "842" }) : h("div", { class: "record" }, "Page preview not available."));
}

function reviewForm(id, idx, saved) {
  const status = h("p", { class: "small", role: "status", "aria-live": "polite" }, saved ? savedText(saved) : "");
  const reason = h("select", { id: `r${idx}`, name: "reason", autocomplete: "off" }, REASONS.map(([v, t]) => h("option", { value: v }, t)));
  const note = h("textarea", { id: `n${idx}`, name: "note", autocomplete: "off", placeholder: "e.g. amended akta 2026 received…" });
  const send = async (action) => {
    status.textContent = "Saving…";
    try {
      const r = await api(`/api/packs/${id}/review`, { method: "POST", headers: { "content-type": "application/json" },
        body: JSON.stringify({ flag_index: idx, action, reason: action === "override" ? reason.value : "", note: note.value }) });
      status.textContent = savedText(r[String(idx)]);
    } catch (e) { status.textContent = e.message; }
  };
  return h("form", { class: "review", onsubmit: (ev) => ev.preventDefault() },
    h("fieldset", {}, h("legend", {}, "Your decision"),
      h("div", { class: "grid-2" },
        h("label", { class: "field", for: `r${idx}` }, "Override reason", reason),
        h("label", { class: "field", for: `n${idx}` }, "Note", note)),
      h("div", { class: "row", style: "margin-top:10px" },
        h("button", { class: "btn", type: "button", onclick: () => send("accept") }, "Accept finding"),
        h("button", { class: "btn ghost", type: "button", onclick: () => send("override") }, "Override")),
      status));
}
function savedText(s) {
  if (!s) return "";
  const r = REASONS.find(([v]) => v === s.reason);
  return s.action === "accept" ? "Saved: finding accepted." : `Saved: overridden (${r ? r[1] : s.reason}).`;
}

/* ---------------- memo */
function memoView(id, run, m) {
  const app = m.application, L = run.limit, memo = run.memo;
  const bySev = SEV.map((s) => [s, run.flags.filter((f) => f.severity === s)]).filter(([, a]) => a.length);
  const copyBtn = h("button", { class: "btn ghost", type: "button" }, "Copy message");
  const copied = h("span", { class: "small muted", role: "status", "aria-live": "polite" });
  copyBtn.addEventListener("click", async () => {
    try { await navigator.clipboard.writeText(memo.partner_message); copied.textContent = "Copied."; }
    catch { copied.textContent = "Could not copy. Select the text instead."; }
  });
  const limit = L.status === "ok"
    ? h("div", { class: "stack" },
      h("p", { class: "band tnum" }, `${money(L.low)} to ${money(L.high)}`),
      h("p", { class: "small" }, `Requested ${money(L.requested)}, ${L.position}.`),
      L.hold ? h("div", { class: "notice err" }, L.hold) : null,
      h("div", { class: "table-wrap" }, h("table", {},
        h("thead", {}, h("tr", {}, h("th", {}, "Cap"), h("th", { class: "num" }, "Strict, Rp m"), h("th", { class: "num" }, "Standard, Rp m"))),
        h("tbody", {}, L.caps.map((c) => h("tr", {},
          h("td", {}, c.name, c.name === L.binding_low || c.name === L.binding_high ? h("span", { class: "extra" }, " · binding") : null,
            h("div", { class: "small muted" }, c.how)),
          h("td", { class: "num" }, mio(c.strict)), h("td", { class: "num" }, mio(c.standard))))))))
    : h("div", { class: "notice warn" }, h("strong", {}, "No range. "), L.reason);
  return h("article", { class: "memo stack" },
    h("section", { class: "panel" }, h("h2", {}, "Summary"), h("p", { style: "margin-top:8px" }, memo.summary)),
    h("div", { class: "grid-2" },
      h("section", { class: "panel" }, h("h2", {}, "Application"), h("dl", { class: "kv", style: "margin-top:10px" },
        h("dt", {}, "Applicant"), h("dd", {}, app.applicant), h("dt", {}, "Product"), h("dd", {}, app.product),
        h("dt", {}, "Amount"), h("dd", { class: "tnum" }, money(app.requested_amount)), h("dt", {}, "Tenor"), h("dd", {}, `${app.tenor_months} months`),
        h("dt", {}, "Disbursement"), h("dd", {}, app.planned_disbursement), h("dt", {}, "Purpose"), h("dd", {}, app.purpose))),
      h("section", { class: "panel" }, h("h2", {}, "Limit range", tip(L.note || "Computed from verified financial figures. The analyst sets the final limit.", true)), limit)),
    h("section", { class: "panel" }, h("h2", {}, "Findings by severity"),
      bySev.length ? bySev.map(([s, arr]) => h("div", { style: "margin-top:10px" }, sevChip(s, arr.length),
        h("ul", { class: "small", style: "margin:6px 0 0; padding-left:18px" }, arr.map((f) => h("li", {}, f.title)))))
        : h("p", { class: "muted", style: "margin-top:8px" }, "No document findings. External checks pending.")),
    h("section", { class: "panel" }, h("h2", {}, "Message to partner", tip("Lists missing or wrong documents only. Fraud findings are never sent.")),
      memo.partner_message ? [
        run.verdict?.code === "fraud" ? h("div", { class: "notice err", style: "margin:10px 0" },
          h("strong", {}, "On hold. "), "Do not send until anti-fraud closes its review.") : null,
        h("div", { class: "msg", style: "margin-top:10px" }, memo.partner_message),
        run.verdict?.code === "fraud" ? null : h("div", { class: "row", style: "margin-top:10px" }, copyBtn, copied)]
        : h("p", { class: "muted", style: "margin-top:8px" }, "No documents to request.")));
}

/* ---------------- sandbox */
async function viewBuilder() {
  setNav("builder");
  loading(3);
  const errors = await api("/api/errors");
  let product = "invoice";
  const box = h("div", {});
  const status = h("p", { class: "small", role: "status", "aria-live": "polite" });
  const go = h("button", { class: "btn", type: "button", disabled: STATIC ? true : null, title: STATIC ? OFFLINE : null }, "Create and check");
  const seg = h("div", { class: "seg", role: "group", "aria-label": "Product" });
  const draw = () => {
    seg.replaceChildren(...[["invoice", "Invoice"], ["koperasi", "Koperasi"]].map(([v, t]) =>
      h("button", { type: "button", "aria-pressed": String(product === v), onclick: () => { product = v; draw(); } }, t)));
    box.replaceChildren(h("ul", { class: "err-list" }, Object.entries(errors[product]).map(([k, label]) =>
      h("li", {}, h("label", {}, h("input", { type: "checkbox", value: k, name: "err" }), h("span", {}, label))))));
  };
  draw();
  go.addEventListener("click", async () => {
    const chosen = [...box.querySelectorAll("input:checked")].map((i) => i.value);
    go.disabled = true; status.textContent = "Creating documents and checking…";
    try {
      const r = await api("/api/generate", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ product, errors: chosen }) });
      location.hash = `#/pack/${r.pack_id}/flags`;
    } catch (e) { status.textContent = e.message; go.disabled = false; }
  });
  main.replaceChildren(
    h("div", { class: "page-head" }, h("h1", {}, "Sandbox",
      tip("Creates a dummy application with the errors you pick, then checks it. Use it to test the checks."))),
    h("section", { class: "panel stack" }, seg, box, h("div", { class: "row" }, go, status),
      STATIC ? h("p", { class: "small muted" }, OFFLINE) : null));
}

/* ---------------- accuracy */
async function viewScorecard() {
  setNav("scorecard");
  loading(5);
  const q = new URLSearchParams(location.hash.split("?")[1] || "");
  const mode = q.get("mode") || "all";
  const card = await api(`/api/scorecard?mode=${mode}&last=3`);
  const pct = (x) => (x === null || x === undefined ? "n/a" : `${Math.round(x * 100)}%`);
  const packRows = [];
  for (const [pack, p] of Object.entries(card.packs)) {
    if (!p.runs.length) packRows.push(h("tr", {}, h("td", {}, pack.toUpperCase()), h("td", { colspan: "7", class: "muted" }, "No runs")));
    for (const r of p.runs) {
      packRows.push(h("tr", {},
        h("td", {}, h("a", { href: `#/pack/${pack}/flags` }, pack.toUpperCase()), h("div", { class: "small muted" }, `${p.planted} known errors`)),
        h("td", { class: "small" }, r.mode === "gemini" ? r.model : "Reference", h("div", { class: "muted" }, fmtDate(r.run_at))),
        h("td", { class: "num" }, p.planted ? pct(r.recall) : "n/a"),
        h("td", { class: "num" }, String(r.false_flags.length)),
        h("td", { class: "num" }, pct(r.extraction_accuracy)),
        h("td", { class: "num" }, String(r.confirm)),
        h("td", { class: "num" }, `${r.seconds.toLocaleString("en-US")} s`),
        h("td", { class: "num" }, `${r.input_tokens.toLocaleString("en-US")} / ${r.output_tokens.toLocaleString("en-US")}`)));
    }
  }
  const checkRows = Object.entries(card.by_check).map(([err, b]) => h("tr", {},
    h("td", {}, b.description), h("td", {}, sevChip(b.severity)),
    h("td", { class: "num" }, `${b.hits} / ${b.runs}`),
    h("td", {}, h("div", { class: "bar", role: "img", "aria-label": `${b.hits} of ${b.runs}` }, h("i", { style: `width:${b.runs ? (100 * b.hits) / b.runs : 0}%` })))));
  const modeSel = h("select", { id: "mode", name: "mode", autocomplete: "off" }, [["all", "All runs"], ["gemini", "Model runs"], ["offline", "Reference runs"]]
    .map(([v, t]) => h("option", { value: v, selected: v === mode ? true : null }, t)));
  modeSel.addEventListener("change", () => (location.hash = `#/scorecard?mode=${modeSel.value}`));
  const th = (t, help, end) => h("th", { class: "num" }, t, help ? tip(help, end) : null);
  main.replaceChildren(
    h("div", { class: "page-head" }, h("h1", {}, "Accuracy",
      tip("Last 3 runs per application, scored against the known errors. Reference runs read the documents perfectly, so they test the rules only.")),
      h("label", { class: "field", for: "mode" }, "Show", modeSel)),
    h("section", { class: "panel table-wrap" }, h("h2", {}, "By run"),
      h("table", { style: "margin-top:8px" }, h("thead", {}, h("tr", {}, h("th", {}, "Application"), h("th", {}, "Reader"),
        th("Caught", "Share of known errors found."), th("False flags", "Findings that are not real errors."),
        th("Read accuracy", "Share of values read correctly."), th("To confirm", "Values whose quote was not on the page."),
        th("Time"), th("Tokens in / out", null))), h("tbody", {}, packRows))),
    h("section", { class: "panel table-wrap", style: "margin-top:16px" }, h("h2", {}, "By known error"),
      h("table", { style: "margin-top:8px" }, h("thead", {}, h("tr", {}, h("th", {}, "Error"), h("th", {}, "Severity"), h("th", { class: "num" }, "Caught"), h("th", {}, ""))),
        h("tbody", {}, checkRows))));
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
    else { main.replaceChildren(h("div", { class: "notice" }, "Page not found. ", h("a", { href: "#/" }, "Back to applications"))); }
  } catch (e) { showError(e); }
  window.scrollTo(0, 0);
}
window.addEventListener("hashchange", route);
// the hash is the router, so the skip link moves focus instead of changing the hash
document.querySelector(".skip").addEventListener("click", (e) => { e.preventDefault(); main.focus(); });
route();
