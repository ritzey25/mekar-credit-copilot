"""Score runs against the answer key: recall per planted error, false flags, extraction accuracy, run-to-run spread.

python eval/evaluate.py [--mode gemini|offline|all] [--last N]   -> prints a table and writes runs/scorecard.json
"""
import argparse, json, os, re, statistics, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from app.checks import person_key  # noqa: E402


def norm(v):
    return re.sub(r"[^a-z0-9]", "", str(v).lower())


def flat(node, path=""):
    if isinstance(node, dict):
        if "v" in node and "q" in node:
            yield path, node.get("v")
        else:
            for k, v in node.items():
                if k not in ("rows", "persons"):
                    yield from flat(v, f"{path}.{k}" if path else k)


def extraction_accuracy(run, truth):
    total = right = 0
    for slot, t in truth.items():
        got = run["extraction"]["slots"].get(slot, {}).get("fields", {})
        gt = dict(flat(got))
        for path, v in flat(t):
            total += 1
            right += norm(gt.get(path)) == norm(v)
        tp = {person_key(p["name"]["v"]) for p in t.get("persons", [])} if isinstance(t, dict) else set()
        gp = {person_key(p.get("name", {}).get("v", "")) for p in got.get("persons", []) or []}
        total += len(tp)
        right += len(tp & gp)
    return right / total if total else None


def score_run(run, expected):
    flags = run["flags"]
    hit, missed = [], []
    for e in expected:
        ok = any(f["check"] == e["check"] and f["target"] == e["target"] for f in flags)
        (hit if ok else missed).append(e)
    matched_groups = {f["group"] for f in flags for e in expected if f["check"] == e["check"] and f["target"] == e["target"]}
    false_flags = [f for f in flags if f["group"] not in matched_groups]
    return hit, missed, false_flags


def scorecard(mode="all", last=3, verbose=False):
    key = json.load(open(os.path.join(ROOT, "data", "answer_key.json")))
    card = {"packs": {}, "by_check": {}, "mode": mode, "last": last}
    for pack, expected in key.items():
        d = os.path.join(ROOT, "runs", pack)
        files = sorted(f for f in os.listdir(d) if f.endswith(("_offline.json", "_gemini.json")) and (mode == "all" or f.endswith(f"_{mode}.json"))) if os.path.isdir(d) else []
        files = files[-last:]
        truth = json.load(open(os.path.join(ROOT, "data", "packs", pack, "truth.json")))
        per = []
        for f in files:
            run = json.load(open(os.path.join(d, f)))
            hit, missed, false_flags = score_run(run, expected)
            per.append({"run": f, "mode": run["mode"], "model": run["versions"].get("model"), "run_at": run["run_at"],
                        "recall": len(hit) / len(expected) if expected else None,
                        "hit": [h["error"] for h in hit], "missed": [m["error"] for m in missed],
                        "false_flags": [{"check": x["check"], "severity": x["severity"], "title": x["title"]} for x in false_flags],
                        "extraction_accuracy": extraction_accuracy(run, truth), "confirm": len(run.get("confirm", [])),
                        "seconds": run["cost"]["seconds"], "input_tokens": run["cost"]["input_tokens"],
                        "output_tokens": run["cost"]["output_tokens"], "calls": run["cost"]["calls"]})
            for e in expected:
                b = card["by_check"].setdefault(e["error"], {"check": e["check"], "severity": e["severity"],
                                                             "description": e["description"], "hits": 0, "runs": 0})
                b["runs"] += 1
                b["hits"] += e["error"] in [h["error"] for h in hit]
        rec = [p["recall"] for p in per if p["recall"] is not None]
        card["packs"][pack] = {"planted": len(expected), "runs": per,
                               "recall_min": min(rec) if rec else None, "recall_max": max(rec) if rec else None,
                               "false_flags_mean": statistics.mean(len(p["false_flags"]) for p in per) if per else None}
        if verbose:
            print(f"\n{pack}: {len(expected)} planted, {len(per)} runs")
            for p in per:
                r = f"{p['recall']:.0%}" if p["recall"] is not None else "n/a"
                acc = f"{p['extraction_accuracy']:.0%}" if p["extraction_accuracy"] is not None else "n/a"
                print(f"  {p['run']}: recall {r}, false flags {len(p['false_flags'])}, extraction {acc}, "
                      f"confirm {p['confirm']}, {p['seconds']}s, tokens {p['input_tokens']}/{p['output_tokens']}")
                for m in p["missed"]:
                    print("    MISSED", m)
                for x in p["false_flags"]:
                    print("    FALSE ", x["severity"], x["check"], "-", x["title"])
    return card


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all")
    ap.add_argument("--last", type=int, default=3)
    a = ap.parse_args()
    card = scorecard(a.mode, a.last, verbose=True)
    json.dump(card, open(os.path.join(ROOT, "runs", "scorecard.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
