"""Build the static site (stored results only) into docs/ for GitHub Pages and the Claude artifact backup.

python tools/build_static.py                         -> docs/ (GitHub Pages, with the PDFs)
python tools/build_static.py /tmp/artifact --no-pdf  -> a copy for the Claude artifact (artifacts refuse PDFs)
"""
import json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import pymupdf  # noqa: E402
from app.main import ERRORS, PRODUCTS, _summary  # noqa: E402
from app.pipeline import PACKS, latest_run, load_manifest  # noqa: E402
from eval.evaluate import scorecard  # noqa: E402

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
OUT = os.path.abspath(ARGS[0]) if ARGS else os.path.join(ROOT, "docs")
PDF = "--no-pdf" not in sys.argv
REPO = "https://github.com/ritzey25/mekar-credit-copilot"


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, "web"), OUT)
    packs = sorted(p for p in os.listdir(PACKS) if not p.startswith("custom-") and os.path.isfile(os.path.join(PACKS, p, "manifest.json")))
    data = {"repo": REPO, "packs": [_summary(p) for p in packs], "detail": {}, "images": {}, "files": {},
            "errors": ERRORS, "scorecards": {m: scorecard(m, 3) for m in ("all", "gemini", "offline")}}
    for p in packs:
        m, run = load_manifest(p), latest_run(p)
        data["detail"][p] = {"manifest": m, "slots": PRODUCTS[m["product"]], "run": run}
        for f in set(m["files"].values()) if PDF else ():
            os.makedirs(os.path.join(OUT, "files", p), exist_ok=True)
            shutil.copy(os.path.join(PACKS, p, f), os.path.join(OUT, "files", p, f))
            data["files"][f"{p}/{f}"] = f"files/{p}/{f}"
        for flag in (run or {}).get("flags", []):
            for e in flag["evidence"]:
                if not e.get("file") or not e.get("p") or f"{p}/{e['file']}/{e['p']}" in data["images"]:
                    continue
                rel = f"pages/{p}/{e['file']}_{e['p']}.jpg"
                os.makedirs(os.path.join(OUT, "pages", p), exist_ok=True)
                with pymupdf.open(os.path.join(PACKS, p, e["file"])) as doc:
                    open(os.path.join(OUT, rel), "wb").write(doc[e["p"] - 1].get_pixmap(dpi=110).tobytes("jpeg", jpg_quality=72))
                data["images"][f"{p}/{e['file']}/{e['p']}"] = rel
    with open(os.path.join(OUT, "data.js"), "w") as fh:
        fh.write("window.STATIC_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
    open(os.path.join(OUT, ".nojekyll"), "w").close()  # serve files as they are on GitHub Pages
    n = sum(len(fs) for _, _, fs in os.walk(OUT))
    print(f"{OUT}: {n} files, {len(data['images'])} page images, data.js {os.path.getsize(os.path.join(OUT, 'data.js')) // 1024} KB")


if __name__ == "__main__":
    main()
