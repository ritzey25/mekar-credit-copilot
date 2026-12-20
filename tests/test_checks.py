"""Regression test: with perfect extraction (offline), every planted error is caught and twins stay quiet."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.pipeline import run_pack
from eval.evaluate import score_run
import json

KEY = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "answer_key.json")))


def test_offline_packs():
    for pack, expected in KEY.items():
        run = run_pack(pack, "offline")
        hit, missed, false_flags = score_run(run, expected)
        assert not missed, (pack, missed)
        assert not false_flags, (pack, [f["title"] for f in false_flags])
        assert run["verdict"]["code"] == ("fraud" if expected else "clear"), (pack, run["verdict"])
        assert run["limit"]["status"] == ("cannot_compute" if pack == "pack-i" else "ok"), (pack, run["limit"])
        band = {"pack-i-twin": (456_000_000, 680_000_000), "pack-k-twin": (845_000_000, 1_352_000_000)}.get(pack)
        if band:
            assert (run["limit"]["low"], run["limit"]["high"]) == band, (pack, run["limit"])


def test_latest_run_ignores_review_file():
    from app.pipeline import RUNS, latest_run
    path = os.path.join(RUNS, "pack-k-twin", "review.json")
    existed = os.path.exists(path)
    if not existed:
        json.dump({}, open(path, "w"))
    try:
        assert latest_run("pack-k-twin")["pack_id"] == "pack-k-twin"
    finally:
        if not existed:
            os.remove(path)


if __name__ == "__main__":
    test_offline_packs()
    test_latest_run_ignores_review_file()
    print("ok")
