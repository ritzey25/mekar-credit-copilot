# Runbook: Monday 21 December 2026

Goal: real AI numbers in the scorecard and the documents, the public links checked, and everything submitted by **13.00 WIB** (deadline 14.30 WIB).

## Status on Sunday night (already done)

- The repo is on GitHub: `github.com/ritzey25/mekar-credit-copilot` (branch `main`).
- GitHub Pages is on (Settings, Pages, `main`, folder `/docs`): `ritzey25.github.io/mekar-credit-copilot`.
- The Render web service is created from `render.yaml` (free instance). It redeploys on every push to `main`.
- On Dicky's Mac: Python 3.12, Tesseract with the Indonesian language, GitHub CLI (`gh`) and Claude Code are installed.

## 1. Get the code (Dicky, 2 minutes)

```bash
cd ~/Documents
git clone https://github.com/ritzey25/mekar-credit-copilot.git
cd mekar-credit-copilot
```

## 2. Add the key (Dicky, not Claude Code)

Use the new Gemini key from a Google AI Studio project **with no billing account**, so it stays on the free tier.

```bash
cp .env.example .env
open -e .env        # paste the key after GEMINI_API_KEY=, save, close
```

`.env` is in `.gitignore`. It never goes to GitHub. Then start Claude Code in this folder (`claude`) and paste the prompt from `HANDOFF.md`.

## 3. Install and test (Claude Code)

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python tests/test_checks.py          # expect: ok
```

Use Python 3.12, not 3.15: some libraries may not have builds for 3.15 yet.

## 4. Pick the model with our own eval (Claude Code)

One run per pack with each model. Each command takes about 2 to 4 minutes on the free tier.

```bash
python tools/live_runs.py --model gemini-4-hydrogen --runs 1
python tools/live_runs.py --model gemini-helium --runs 1
```

Keep the model with higher recall and fewer false flags. If equal, keep the one with fewer tokens.
Write it in `.env` as `GEMINI_MODEL=...`. On a 429, wait 1 minute and run again. If a model name is not found, use the other.

## 5. Final live runs and the documents (Claude Code)

```bash
python tools/live_runs.py --runs 2     # with step 4 this makes 3 runs per pack for the winner
python eval/evaluate.py --mode gemini --last 3
```

Fill every `{{LIVE: ...}}` placeholder in the four files in `submission/` with the same numbers:
`NOTE_ID.md` and `STRATEGY_ID.md` (main, Bahasa, decimal comma: "97,5%"), `NOTE_EN.md` and `STRATEGY_EN.md` (extra, English).
The values: recall per pack (for example "17 dari 18, 3 dari 3 run"), false flags on the twins, extraction accuracy,
seconds and tokens per pack, the model and runs (for example "gemini-helium, 3 run per paket"), the cost per pack
(tokens times USD 1.50 and 7.50 per million input and output tokens) and which model won in step 4.

```bash
python tools/build_pdf.py     # expect NOTE 1 page, STRATEGY 3 pages, no placeholders left
```

If a document grows past its page limit, cut words. Never make the font smaller.

Plan A (no live runs possible): `python tools/build_pdf.py --plan-a`, then submit `STRATEGY_ID.pdf` as the Option A document.

## 6. Publish (Claude Code asks Dicky before the push)

```bash
python tools/build_static.py           # rebuilds docs/ with the live results
python tests/test_checks.py
git add -A && git status               # .env must NOT be in the list
git commit -m "Live Gemini runs, scorecard and filled documents"
git push
```

After 1 to 2 minutes, check `ritzey25.github.io/mekar-credit-copilot` on the phone: queue, one pack, Temuan, Memo, Scorecard.

### Render check (Dicky, 3 minutes)

1. In the Render dashboard, open the service. The instance type must say **Free**. If it says anything else, change it to Free.
2. Environment: `GEMINI_API_KEY` is set (the same new key), `GEMINI_MODEL` is the winner from step 4.
3. Open `https://<service-name>.onrender.com/healthz`, expect `{"ok":true}`. Then open the app, pick Pack K twin, click "Jalankan ulang dengan AI".

The free service sleeps after 15 minutes without traffic and needs about 1 minute to wake. Open it 2 minutes before you send the link and before the presentation. Live runs on Render are lost on a restart; the stored results in the repo stay.

## 7. Demo video backup (3 minutes, QuickTime screen recording)

1. Queue: two packs with "Indikasi fraud", two twins with "Data jelas".
2. Pack I, Temuan: the Blocker (invoice already funded) with the evidence page next to the funding record.
3. The hidden-text finding: the instruction in the MOU that the AI never saw.
4. Pack K twin, Memo: the conservative limit range and the request above the range.
5. Scorecard: live recall and 0 false alarms on the twins.
6. Buat paket uji on Render or localhost: plant 2 errors, see them caught.

## 8. Submit (by 13.00 WIB)

WhatsApp to Sheren: the GitHub link, the Pages link, the Render link, `submission/NOTE_ID.pdf` and `submission/STRATEGY_ID.pdf` (main), the English PDFs as extra files, and the video link. Say which parts AI tools helped with (README, "AI tools used").

## If something breaks

| Problem | Do this |
|---|---|
| Gemini 429 for a long time | Wait 5 minutes. If still 429, keep the offline results and say so in the note. |
| Both models fail | Plan A: `python tools/build_pdf.py --plan-a`. The prototype still runs offline and shows the rules. |
| Pages shows 404 | Check Settings, Pages, folder `/docs`, and that `docs/.nojekyll` exists. Wait 2 minutes. |
| Render build fails | Open the Render logs. If it is memory, skip Render and use Pages plus the local demo. |
| Live results look wrong | Do not change the checks. Report the run file to Claude and keep the offline results. |
