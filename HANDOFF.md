# Handoff for Claude Code (read this first)

You continue work on **MEKAR Credit Copilot**, a prototype for Dicky's Mekar Product Test (Option B).
The deadline is **Monday 21 December 2026, 14.30 WIB**. Dicky submits through WhatsApp by 13.00.

## What the app is

- A credit analyst copilot for two Mekar products: Pendanaan Invoice and Pendanaan Koperasi.
- AI (Gemini) reads the documents. Code runs every check and every number. The analyst decides.
- The copilot gives a recommendation about the **data**, not about the credit: "Data jelas", "Data belum jelas" or "Indikasi fraud", with reasons.
- It shows a **conservative limit range** computed by code from the financial statements, with assumed parameters.
- All documents are dummy. They follow the layout of the real document types, and every page says DATA DUMMY. NIK-like numbers use province 99, which does not exist.

## What is done

- Code, 4 demo packs with an answer key, offline runs, tests, the UI in Mekar's own look (see `DESIGN.md`), the static site in `docs/`.
- Offline result: 18 of 18 planted errors found, 0 false alarms on the two twin packs. Offline means "no AI": it proves the rules, not the model.
- GitHub repo, GitHub Pages and a free Render service are set up. See the status in `RUNBOOK.md`.
- The submission documents in `submission/`: `NOTE_ID.md` and `STRATEGY_ID.md` (main, Bahasa) and `NOTE_EN.md` and `STRATEGY_EN.md` (extra), with `{{LIVE: ...}}` placeholders for the live numbers.

## What you must do

Follow `RUNBOOK.md` steps 3 to 6: install, test, compare the two models, do the final live runs, fill the placeholders in all four documents, build the PDFs, rebuild `docs/`, and push after Dicky says yes.

## Rules

0. Spend nothing. Free tiers only (Gemini free tier, GitHub Pages, Render free). If any step shows a price or asks for a card, stop and ask Dicky.
1. Never print, log, commit or paste the contents of `.env`. Dicky creates `.env` himself.
2. Do not change the check logic, the planted errors, the answer key or the limit parameters. If a live run shows a real extraction bug (a field read wrong), report it to Dicky first.
3. Ask Dicky before every `git push`. A push also redeploys Render and updates Pages.
4. If the same Gemini call fails twice, stop and report the error message (without the key).
5. Use no real personal data. Do not add documents with real names, NIK or company data.
6. Keep the design as it is: the MEKAR logo (Dicky asked for it), the grey prototype bar that says "Bukan layanan resmi MEKAR", and `noindex`. Mekar warns about scams that use its name, so the tool must never look like an official MEKAR service.
7. UI text is in English and written for the end user (credit analyst, verifier, anti-fraud). No explainer or prototype text in the UI; short help goes in `?` tips. Partner-facing data stays as submitted. The documents: Bahasa is the main version, English the extra. Write plainly, without dashes as punctuation, and keep the name, date and links as a plain list under each title.
8. The note stays 1 page and the strategy document 3 pages. Cut words, never the font size.

## Where things are

| Path | What |
|---|---|
| `app/checks.py` | All checks, the verdict and the limit range (code only) |
| `app/extract.py` | Gemini extraction, quote verification, OCR guard |
| `app/pipeline.py` | Runs the five steps on one pack, saves `runs/<pack>/<time>_<mode>.json` |
| `app/main.py` | FastAPI server and API |
| `web/` | Front end (vanilla JS, no build step), Mekar logo in `web/img/` |
| `docs/` | Static site for GitHub Pages, built by `tools/build_static.py` |
| `data/generate.py` | Builds the dummy packs and the answer key |
| `eval/evaluate.py` | Scorecard against the answer key |
| `tools/live_runs.py` | Live runs plus the scorecard, reads the key from `.env` |
| `tools/build_pdf.py` | Builds the four submission PDFs (`--plan-a` without live numbers) |
| `submission/` | The note and the strategy document, ID and EN |
| `tests/test_checks.py` | Offline regression test |

## The prompt Dicky pastes into Claude Code

> Read HANDOFF.md and RUNBOOK.md. I already cloned the repo and created .env with my Gemini key (from a project with no billing). Do RUNBOOK steps 3 to 6 in order: install with Python 3.12, run the tests, compare the two models, do the final live runs, fill the {{LIVE: ...}} placeholders in all four files in submission/ (ID with decimal commas), build the PDFs with tools/build_pdf.py (note 1 page, strategy 3 pages; cut words, never the font size), and rebuild docs/. Rules: spend nothing; never print, log or commit .env; do not change checks, planted errors, the answer key, limit parameters or the design; ask me before every git push; if the same Gemini call fails twice, stop and report. When done, give me a short summary with the numbers and what I must check on Render and Pages.
