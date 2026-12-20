"""Web server: API for the five screens, plus the static front end.

Env: GEMINI_API_KEY (live runs), GEMINI_MODEL (default gemini-helium),
     LIVE_DAILY_CAP (all visitors, default 40), LIVE_PER_VISITOR (per IP per day, default 3)
"""
import json, os, re, sys, time, uuid
from datetime import date

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import pymupdf
from .products import PRODUCTS
from .pipeline import PACKS, ROOT, RUNS, latest_run, load_manifest, run_pack

sys.path.insert(0, os.path.join(ROOT, "data"))
sys.path.insert(0, ROOT)
from generate import ERRORS, generate_pack  # noqa: E402
from eval.evaluate import scorecard  # noqa: E402

app = FastAPI(title="MEKAR Credit Copilot (prototype)")
MODEL = os.environ.get("GEMINI_MODEL", "gemini-helium")
CAP = int(os.environ.get("LIVE_DAILY_CAP", "40"))
PER = int(os.environ.get("LIVE_PER_VISITOR", "3"))
_usage = {"day": None, "total": 0, "ip": {}}
SAFE = re.compile(r"^[a-z0-9-]+$")


def _pack_dir(pack_id):
    if not SAFE.match(pack_id) or not os.path.isdir(os.path.join(PACKS, pack_id)):
        raise HTTPException(404, "Paket tidak ditemukan")
    return os.path.join(PACKS, pack_id)


def _summary(pack_id):
    m = load_manifest(pack_id)
    r = latest_run(pack_id)
    return {"pack_id": pack_id, "label": m["label"], "product": m["product"], "application": m["application"],
            "custom": pack_id.startswith("custom-"), "planted": len(m["planted_errors"]),
            "run": None if not r else {"mode": r["mode"], "run_at": r["run_at"], "model": r["versions"].get("model"),
                                       "severity_counts": r["severity_counts"], "next_action": r["next_action"], "verdict": r.get("verdict")}}


@app.get("/api/packs")
def packs():
    ids = sorted(p for p in os.listdir(PACKS) if os.path.isfile(os.path.join(PACKS, p, "manifest.json")))
    demo = [i for i in ids if not i.startswith("custom-")]
    custom = sorted((i for i in ids if i.startswith("custom-")), reverse=True)[:6]
    return {"packs": [_summary(i) for i in demo + custom], "live": _live_status()}


@app.get("/api/packs/{pack_id}")
def pack(pack_id: str):
    _pack_dir(pack_id)
    m = load_manifest(pack_id)
    return {"manifest": m, "slots": PRODUCTS[m["product"]], "run": latest_run(pack_id), "live": _live_status()}


@app.get("/api/packs/{pack_id}/file/{name}")
def pack_file(pack_id: str, name: str):
    d = _pack_dir(pack_id)
    if name not in load_manifest(pack_id)["files"].values():
        raise HTTPException(404)
    return FileResponse(os.path.join(d, name), media_type="application/pdf")


@app.get("/api/packs/{pack_id}/page/{name}/{page}.jpg")
def pack_page(pack_id: str, name: str, page: int):
    d = _pack_dir(pack_id)
    if name not in load_manifest(pack_id)["files"].values():
        raise HTTPException(404)
    if page < 1:
        raise HTTPException(404)
    cache = os.path.join(d, f"_page_{name}_{page}.jpg")
    if not os.path.exists(cache):
        try:
            doc = pymupdf.open(os.path.join(d, name))
            open(cache, "wb").write(doc[page - 1].get_pixmap(dpi=110).tobytes("jpeg", jpg_quality=72))
            doc.close()
        except (IndexError, ValueError):
            raise HTTPException(404)
    return FileResponse(cache, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=86400"})


def _live_status():
    today = date.today().isoformat()
    if _usage["day"] != today:
        _usage.update(day=today, total=0, ip={})
    return {"enabled": bool(os.environ.get("GEMINI_API_KEY")), "model": MODEL, "used_today": _usage["total"], "daily_cap": CAP,
            "per_visitor": PER}


def _take_live_slot(ip):
    st = _live_status()
    if not st["enabled"]:
        raise HTTPException(403, "Mode live tidak aktif di server ini (tidak ada API key). Hasil tersimpan tetap bisa dilihat.")
    if _usage["total"] >= CAP:
        raise HTTPException(429, f"Batas harian {CAP} run live tercapai. Silakan lihat hasil tersimpan atau video demo.")
    if _usage["ip"].get(ip, 0) >= PER:
        raise HTTPException(429, f"Batas {PER} run live per pengunjung per hari tercapai.")
    _usage["total"] += 1
    _usage["ip"][ip] = _usage["ip"].get(ip, 0) + 1


@app.post("/api/packs/{pack_id}/run")
def run(pack_id: str, request: Request):
    _pack_dir(pack_id)
    # shortcut: X-Forwarded-For can be faked; fine for a demo quota because the daily total cap still bounds cost
    ip = request.headers.get("x-forwarded-for", "").split(",")[0].strip() or (request.client.host if request.client else "unknown")
    _take_live_slot(ip)
    try:
        return run_pack(pack_id, "gemini", os.environ["GEMINI_API_KEY"], MODEL)
    except Exception as e:
        raise HTTPException(502, f"Run live gagal: {type(e).__name__}: {str(e)[:200]}")


@app.get("/api/errors")
def errors():
    return ERRORS


class GenReq(BaseModel):
    product: str
    errors: list[str] = []


@app.post("/api/generate")
def generate(req: GenReq):
    if req.product not in ERRORS or not set(req.errors) <= set(ERRORS[req.product]):
        raise HTTPException(400, "Produk atau kesalahan tidak dikenal")
    custom = [p for p in os.listdir(PACKS) if p.startswith("custom-")]
    if len(custom) > 30:  # shortcut: simple cap on disk use for a public demo; clean up by hand if reached
        raise HTTPException(429, "Terlalu banyak paket buatan. Coba lagi nanti.")
    pid = f"custom-{time.strftime('%m%d%H%M%S')}-{uuid.uuid4().hex[:4]}"
    label = ("Paket uji Invoice" if req.product == "invoice" else "Paket uji Koperasi") + f" ({len(req.errors)} kesalahan ditanam)"
    m = generate_pack(req.product, req.errors, pid, label)
    run_pack(pid, "offline")
    return {"pack_id": pid, "manifest": m}


REASONS = {"", "extraction_wrong", "acceptable_variant", "newer_document", "risk_accepted"}


class ReviewReq(BaseModel):
    flag_index: int
    action: str  # accept | override
    reason: str = ""
    note: str = ""


@app.post("/api/packs/{pack_id}/review")
def review(pack_id: str, req: ReviewReq):
    d = os.path.join(RUNS, pack_id)
    _pack_dir(pack_id)
    r = latest_run(pack_id)
    if (req.action not in ("accept", "override") or req.reason not in REASONS
            or not r or not 0 <= req.flag_index < len(r["flags"])):
        raise HTTPException(400, "Keputusan tidak valid")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, "review.json")
    data = json.load(open(path)) if os.path.exists(path) else {}
    data[str(req.flag_index)] = {"action": req.action, "reason": req.reason, "note": req.note[:500], "at": time.time()}
    json.dump(data, open(path, "w"), indent=1)
    return data


@app.get("/api/packs/{pack_id}/review")
def get_review(pack_id: str):
    path = os.path.join(RUNS, pack_id, "review.json")
    return json.load(open(path)) if os.path.exists(path) else {}


@app.get("/api/scorecard")
def get_scorecard(mode: str = "all", last: int = 3):
    return scorecard(mode, max(1, min(last, 10)))


@app.get("/healthz")
def health():
    return {"ok": True}


app.mount("/", StaticFiles(directory=os.path.join(ROOT, "web"), html=True), name="web")
