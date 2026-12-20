# Handoff for Claude Code (read this first)

You continue work on **MEKAR Credit Copilot**, a prototype for Dicky's Mekar Product Test (Option B).
The deadline is **Monday 21 Dec 2026, 14.30 WIB**. Dicky submits through WhatsApp.

## What the app is

- A credit analyst copilot for two Mekar products: Pendanaan Invoice and Pendanaan Koperasi.
- AI (Gemini) reads the documents. Code runs every check and every number. The analyst decides.
- The copilot gives a recommendation about the **data**, not about the credit:
  "Data jelas", "Data belum jelas" or "Indikasi fraud".
- It shows a **conservative limit range** computed by code from the financial statements, with assumed parameters.
- All documents are dummy. NIK-like numbers use province 99, which does not exist.

## What is done

- Code, 4 demo packs with an answer key, offline runs, tests, UI (5 screens), static site in `docs/`.
- Offline result: 18 of 18 planted errors found, 0 false alarms on the two twin packs.
- Offline means "no AI": the extraction comes from the truth file. It proves the rules, not the model.

## What you must do

Follow `RUNBOOK.md` step by step. The main job: live Gemini runs on the 4 demo packs, the scorecard,
then publish the static site and help Dicky set up the free Render service (`render.yaml`).

## Rules

0. Spend nothing. Free tiers only (Gemini free tier, GitHub Pages, Render free). If any step shows a price or asks for a card, stop and ask Dicky.

1. Never print, log, commit or paste the contents of `.env`. Dicky creates `.env` himself.
2. Do not change the check logic, the planted errors, the answer key or the limit parameters.
   If a live run shows a real bug in extraction (for example a field read wrong), report it to Dicky first.
3. Ask Dicky before every `git push` and before anything becomes public.
4. If the same Gemini call fails twice, stop and report the error message (without the key).
5. Use no real personal data. Do not add new documents with real names, NIK or company data.
6. Keep the UI text in Bahasa Indonesia. Keep the docs in simple English (ASD-STE100 style, no dashes as punctuation).

## Where things are

| Path | What |
|---|---|
| `app/checks.py` | All checks, the verdict and the limit range (code only) |
| `app/extract.py` | Gemini extraction, quote verification, OCR guard |
| `app/pipeline.py` | Runs the five steps on one pack, saves `runs/<pack>/<time>_<mode>.json` |
| `app/main.py` | FastAPI server and API |
| `web/` | Front end (vanilla JS, no build step) |
| `docs/` | Static site for GitHub Pages, built by `tools/build_static.py` |
| `data/generate.py` | Builds the dummy packs and the answer key |
| `eval/evaluate.py` | Scorecard against the answer key |
| `tools/live_runs.py` | Live runs plus the scorecard, reads the key from `.env` |
| `tests/test_checks.py` | Offline regression test |

## The prompt Dicky pastes into Claude Code

> Read HANDOFF.md and RUNBOOK.md. I already did step 0, unzipped the repo and created .env with my Gemini key.
> Do RUNBOOK steps 1 to 6 in order: push to GitHub, install, tests, model comparison, final live runs, fill the
> {{LIVE: ...}} placeholders in submission/NOTE.md and submission/STRATEGY.md, build the PDFs with tools/build_pdf.py
> (the note stays 1 page and the strategy 3 pages; cut words, never the font size), rebuild docs/ and push.
> Rules: spend nothing; never print, log or commit .env; do not change checks, planted errors, the answer key or
> limit parameters; ask me before every git push and before anything goes public; if the same Gemini call fails
> twice, stop and report. When done, give me a short summary with the numbers, the links, and the Render steps I
> must do myself.
