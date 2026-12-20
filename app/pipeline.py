"""Runs the five steps on one pack and stores the result as JSON (the audit record of the run)."""
import hashlib, json, os, time
from datetime import datetime, timezone

from .checks import limit_band, partner_message, run_checks, verdict
from .extract import extract_gemini, extract_offline, summarize_gemini

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKS = os.path.join(ROOT, "data", "packs")
RUNS = os.path.join(ROOT, "runs")
HISTORY = os.path.join(ROOT, "data", "mekar_history.json")
RULESET = "2026-12-20.1"


def load_manifest(pack_id):
    return json.load(open(os.path.join(PACKS, pack_id, "manifest.json")))


def _offline_summary(facts):
    sev = facts["severity_counts"]
    parts = [f"{facts['applicant']} mengajukan {facts['product']} sebesar Rp {facts['requested']:,}.".replace(",", ".")]
    if sev:
        parts.append("Temuan dokumen: " + ", ".join(f"{n} {k}" for k, n in sev.items()) + ".")
    parts.append("Rekomendasi copilot: " + facts["verdict"] + ".")
    L = facts["limit"]
    if L["status"] == "ok":
        parts.append(f"Rentang plafon konservatif Rp {L['low']:,} sampai Rp {L['high']:,}; pengajuan {L['position']}.".replace(",", "."))
    return " ".join(parts)


def run_pack(pack_id, mode="offline", api_key=None, model=None):
    t0 = time.time()
    pack_dir = os.path.join(PACKS, pack_id)
    manifest = load_manifest(pack_id)
    history = json.load(open(HISTORY))
    if mode == "gemini":
        extraction = extract_gemini(pack_dir, manifest, api_key, model)
    else:
        extraction = extract_offline(pack_dir, manifest)
    flags, passed, confirm = run_checks(extraction, manifest, history)
    v = verdict(flags, confirm)
    sev = {}
    for f in flags:
        sev[f["severity"]] = sev.get(f["severity"], 0) + 1
    limit = limit_band(extraction, manifest, flags, v["code"])
    app = manifest["application"]
    facts = {"applicant": app["applicant"], "product": app["product"], "requested": app["requested_amount"],
             "tenor_months": app["tenor_months"], "severity_counts": sev, "findings": [f["title"] for f in flags][:12],
             "checks_passed": len(passed), "verdict": v["label"],
             "limit": {k: limit.get(k) for k in ("status", "low", "high", "position", "hold", "reason")}}
    meta = extraction["meta"]
    summary_source = "template (offline)"
    if mode == "gemini":
        try:
            summary = summarize_gemini(api_key, model, facts, meta)
            summary_source = f"AI ({model})"
        except Exception as e:  # the memo must still render if the summary call fails
            summary = _offline_summary(facts) + f" [Ringkasan AI gagal: {type(e).__name__}]"
    else:
        summary = _offline_summary(facts)
    files = sorted(set(manifest["files"].values()))
    run = {
        "pack_id": pack_id, "label": manifest["label"], "product": manifest["product"], "application": app,
        "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "mode": mode,
        "versions": {"ruleset": RULESET, "extractor": meta.get("extractor"), "model": meta.get("model")},
        "file_sha256": {f: hashlib.sha256(open(os.path.join(pack_dir, f), "rb").read()).hexdigest() for f in files},
        "cost": {"calls": meta.get("calls", 0), "input_tokens": meta.get("input_tokens", 0),
                 "output_tokens": meta.get("output_tokens", 0), "seconds": round(time.time() - t0, 1)},
        "extraction": extraction, "flags": flags, "passed": passed, "confirm": confirm,
        "severity_counts": sev, "verdict": v, "next_action": v["label"], "next_action_note": v["note"], "limit": limit,
        "memo": {"facts": facts, "summary": summary, "summary_source": summary_source,
                 "partner_message": partner_message(flags, manifest)},
    }
    out_dir = os.path.join(RUNS, pack_id)
    os.makedirs(out_dir, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    path = os.path.join(out_dir, f"{stamp}_{mode}.json")
    json.dump(run, open(path, "w"), indent=1, default=str)
    return run


def latest_run(pack_id):
    """Prefer the newest live (model) run; fall back to the newest offline run."""
    d = os.path.join(RUNS, pack_id)
    if not os.path.isdir(d):
        return None
    files = sorted(f for f in os.listdir(d) if f.endswith(("_offline.json", "_gemini.json")))  # skip review.json
    live = [f for f in files if f.endswith("_gemini.json")]
    pick = (live or files or [None])[-1]
    return json.load(open(os.path.join(d, pick))) if pick else None
