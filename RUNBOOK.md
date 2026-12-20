# Runbook: Monday 21 Dec 2026

Goal: real AI numbers in the scorecard, a public link, and the note filled in. Submit by **13.00 WIB** (deadline 14.30 WIB).

Time plan: 07.00 to 10.00 steps 1 to 6. 10.00 to 13.00 note, appendix, demo video.

## 0. Before you start (Dicky, on your Mac)

- Delete the old Gemini key and the old Hugging Face token. Both were pasted in a chat.
- Create a new Gemini API key (free tier) in Google AI Studio. Keep it in your password manager.
- Install Tesseract for the scan check: `brew install tesseract tesseract-lang`

## 1. Get the code onto your Mac and GitHub

The code comes as `mekar-credit-copilot.zip` from the chat. It already holds one commit on `main`.
The GitHub repo `ritzey25/mekar-credit-copilot` is still empty.

```bash
cd ~/Documents
unzip ~/Downloads/mekar-credit-copilot.zip
cd mekar-credit-copilot
git remote add origin https://github.com/ritzey25/mekar-credit-copilot.git
git push -u origin main            # Dicky approves this push
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

If git asks for a password, run `gh auth login` (GitHub CLI) and sign in in the browser yourself.
If the repo is already on GitHub, use `git clone https://github.com/ritzey25/mekar-credit-copilot.git` instead.

## 2. Add the key (Dicky does this, not Claude Code)

```bash
cp .env.example .env
open -e .env        # paste the key after GEMINI_API_KEY=, save, close
```

`.env` is in `.gitignore`. It never goes to GitHub.

## 3. Check that everything works offline

```bash
python tests/test_checks.py          # expect: ok
uvicorn app.main:app --port 7860     # open http://localhost:7860, then Ctrl+C
```

## 4. Pick the model with our own eval

One run per pack with each model. Each command takes about 2 to 4 minutes (free tier rate limit).

```bash
python tools/live_runs.py --model gemini-4-hydrogen --runs 1
python tools/live_runs.py --model gemini-helium --runs 1
```

Compare the two lines per pack: recall, false flags, extraction accuracy, tokens.
Keep the model with higher recall and fewer false flags. If equal, keep the one with fewer tokens.
Write the choice in `.env` as `GEMINI_MODEL=...`.

If a call fails with 429, wait 1 minute and run again. If a model name is not found, use the other model.

## 5. Final live runs (the numbers for the note)

```bash
python tools/live_runs.py --runs 2     # with the winner: with step 4 this makes 3 runs per pack
python eval/evaluate.py --mode gemini --last 3
```

Fill every `{{LIVE: ...}}` placeholder in `submission/NOTE.md` and `submission/STRATEGY.md` from the scorecard:
recall per pack (for example "17 of 18, 3 of 3 runs"), false flags on the twins, extraction accuracy,
seconds and tokens per pack, the model and runs (for example "gemini-helium, 3 runs per pack"), the cost per pack
(tokens times USD 1,50 and 7,50 per million input and output tokens) and which model won in step 4. Then:

```bash
python tools/build_pdf.py     # expect NOTE.pdf 1 page, STRATEGY.pdf 3 pages, no placeholders left
```

If a document grows past its page limit, cut words. Do not make the font smaller.
Check the app shows "Live AI" on each pack.

Plan A (live runs impossible): `python tools/build_pdf.py --fill "not run"` and submit `STRATEGY.pdf` as the Option A document.

## 6. Publish

```bash
python tools/build_static.py           # rebuilds docs/ with the live results
python tests/test_checks.py
git add -A && git status               # .env must NOT be in the list
git commit -m "Live Gemini runs and scorecard"
git push
```

Then turn on GitHub Pages once: repo Settings, Pages, Source "Deploy from a branch", Branch `main`, folder `/docs`, Save.
After 1 to 2 minutes the site is at `https://ritzey25.github.io/mekar-credit-copilot/`.
Open it on your phone and check: queue, one pack, Temuan, Memo, Scorecard.

### 6b. Public "Run live" server on Render (free, no card)

1. Sign in to render.com with GitHub (free plan, no card). Allow access to `mekar-credit-copilot` only.
2. New, Blueprint, pick the repo. Render reads `render.yaml`: one free web service from the Dockerfile.
3. When Render asks for `GEMINI_API_KEY`, paste the key there (not in any chat). Apply.
4. Wait for the first build (about 5 to 10 minutes). Open `https://<service-name>.onrender.com/healthz`, expect `{"ok":true}`.
5. Open the app, pick Pack K twin, click "Jalankan ulang dengan AI". Expect a result in 1 to 2 minutes.

If Render shows any price or asks for a card, stop and choose the Free instance type, or skip Render.
The free service sleeps after 15 minutes without traffic and needs about 1 minute to wake. Open it 2 minutes
before you send the link and before the presentation. Live runs on Render are not kept after a restart;
the stored results in the repo stay.

## 7. Demo video backup (3 minutes, QuickTime screen recording)

1. Queue: two packs with "Indikasi fraud", two twins with "Data jelas".
2. Pack I, Temuan: the Blocker (invoice already funded), with the evidence page.
3. Hidden text finding: the instruction inside the MOU that the AI never saw.
4. Pack K twin, Memo: the conservative limit range and the request above the range.
5. Scorecard: live recall and 0 false alarms on the twins.
6. Test pack builder on localhost: plant 2 errors, see them caught.

## 8. Submit (by 13.00 WIB)

WhatsApp to Sheren: the GitHub link, the Pages link, the Render link, `submission/NOTE.pdf`,
`submission/STRATEGY.pdf` (the appendix), and the video link. Say which parts AI tools helped with (see README, "AI tools used").

## If something breaks

| Problem | Do this |
|---|---|
| Gemini 429 for a long time | Wait 5 minutes. If still 429, use the stored offline results and say so in the note. |
| Both models fail | Use Plan A: the 3-page strategy doc. The prototype still runs offline and shows the rules. |
| Pages shows 404 | Check Settings, Pages, folder `/docs`, and that `docs/.nojekyll` exists. Wait 2 minutes. |
| Live results look wrong | Do not change the checks. Report the run file to Claude and keep the offline results. |
