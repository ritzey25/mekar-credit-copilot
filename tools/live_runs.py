"""Live model runs on the demo packs, then the scorecard. Reads GEMINI_API_KEY from the environment or .env.
The key is never printed or written anywhere.

python tools/live_runs.py --model gemini-helium --runs 1      # one run per demo pack
python tools/live_runs.py --model gemini-4-hydrogen --runs 1  # same with the fallback model, to compare
"""
import argparse, os, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from app.pipeline import run_pack  # noqa: E402
from eval.evaluate import scorecard  # noqa: E402

DEMO = ["pack-i", "pack-i-twin", "pack-k", "pack-k-twin"]


def load_env():
    path = os.path.join(ROOT, ".env")
    if os.path.exists(path):
        for line in open(path):
            k, sep, v = line.strip().partition("=")
            if sep and not k.startswith("#") and v and not os.environ.get(k):
                os.environ[k] = v


def main():
    load_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=os.environ.get("GEMINI_MODEL", "gemini-helium"))
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--packs", nargs="*", default=DEMO)
    a = ap.parse_args()
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        sys.exit("GEMINI_API_KEY is not set. Put it in .env (see .env.example).")
    for n in range(a.runs):
        for pack in a.packs:
            for attempt in (1, 2):
                try:
                    r = run_pack(pack, "gemini", key, a.model)
                    c = r["cost"]
                    print(f"run {n + 1} {pack}: {r['verdict']['code']}, {len(r['flags'])} flags, {len(r['confirm'])} to confirm, "
                          f"{c['seconds']}s, {c['calls']} calls, tokens {c['input_tokens']}/{c['output_tokens']}")
                    break
                except Exception as e:
                    msg = str(e).replace(key, "***")[:300]
                    print(f"run {n + 1} {pack}: attempt {attempt} failed: {type(e).__name__}: {msg}")
                    if attempt == 2:
                        sys.exit("Stopped: the same pack failed twice. Check the model name, the key and the rate limit page in AI Studio.")
                    time.sleep(60)
            time.sleep(15)  # free tier allows only a few requests per minute; each pack uses up to 3 calls
    scorecard("gemini", 3, verbose=True)


if __name__ == "__main__":
    main()
