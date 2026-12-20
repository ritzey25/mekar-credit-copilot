# MEKAR Credit Copilot (prototype)

A prototype for the Mekar Product Test (Option B). It helps a Mekar credit analyst review **Pendanaan Invoice** and **Pendanaan Koperasi** application packs: the AI reads the documents, code runs the checks, and the analyst decides.

* **Site (stored results):** https://ritzey25.github.io/mekar-credit-copilot/
* **Live demo with "Run live":** a free Render service built from `render.yaml` (sleeps when idle, about 1 minute to wake)
* **Submission documents:** `submission/` (Bahasa main, English extra)
* **Code:** https://github.com/ritzey25/mekar-credit-copilot

> All data in this repo is fictional and marked **DATA DUMMY**. NIK-like numbers use province code 99, which does not exist, so they cannot match a real person.

## What it does

| Step | What happens | AI or code |
|---|---|---|
| 1. Upload | Each file sits in a slot from the RIPLAY Umum checklist | Code |
| 2. Extract | Scans are read by a vision model; text documents by the same model from their text layer; bank rows are parsed in code. Every field keeps its page and quoted text | AI + code |
| 3. Check | Completeness, ID formats (NIK, NIB, NPWP), names and roles across documents, invoice vs MOU, Mekar's funded-invoice history, bank running balance, revenue vs bank inflow, buyer payments, hidden text, links to past applicants | Code |
| 4. Flag | Findings grouped by root cause, ranked Blocker, High, Medium, Info | Code |
| 5. Decide | Copilot recommendation on the data ("Data jelas", "Data belum jelas", "Indikasi fraud") with reasons, a conservative limit range from the financial statements, a short AI summary, and the analyst's accept or override with a reason code | Code + AI summary + analyst |

Guards: hidden text is removed before the model reads a page; a value is used only if its quote appears on that page (text layer, or Tesseract OCR for scans); the model never computes or decides; "Data jelas" still requires external checks before committee; fraud findings never go into the message to the partner.

### Conservative limit range

Code computes each cap twice, with strict and with standard parameters. The low end of the range is the lowest strict cap, the high end the lowest standard cap. Amounts are rounded down to whole millions. All parameters are prototype assumptions.

| Product | Caps (strict to standard) |
|---|---|
| Invoice | 60% to 80% of the invoice; 1 to 1.5 months of the lower annual revenue of 2 years; 1.5 to 2 times average monthly buyer payments in the bank statement; MOU cap; product maximum Rp2 billion |
| Koperasi | Repayment capacity: lower SHU of 2 years divided by DSCR 1.5 to 1.25, for the requested tenor at an assumed 18% flat rate; 5% to 8% of performing member loans (the lower of the aging report and the financial statements); product maximum Rp2 billion |

If an input is in doubt (a High or Blocker finding on it), the range is not computed. If the verdict is "Indikasi fraud", the range is shown but put on hold.

For Koperasi, the pack includes three documents beyond today's RIPLAY list: financial statements for 2 years, the loan aging (kolektibilitas) and the latest RAT report. Without them no limit can be computed. This is also a proposal for Mekar's checklist.

## Try it

* **Stored results:** the app opens on stored runs of the four demo packs.
* **Run live:** re-runs a pack with the model (limited per visitor and per day).
* **Make a test pack:** pick which errors to plant, generate a new pack, run it, and see what is caught.

## Demo packs and answer key

`data/generate.py` builds every pack from one script; each planted error is an on/off switch. Each document follows the layout and field order of its real type (notarial deed with the SK pengesahan, NIB with its KBLI list, NPWP card, SKDU letter, e-KTP field order, invoice, MOU, bank statement, financial statements, RAT minutes, loan aging), so the model is tested on realistic layouts. Every page says "DOKUMEN CONTOH, DATA DUMMY" and carries a watermark. No emblems, logos, QR codes, signatures or stamps are drawn, and the numbers use ranges that do not exist (NIK province 99, AHU and NIB numbers starting with 99).

| Pack | Planted errors |
|---|---|
| `pack-i` Invoice, PT Arunika Rempah Lestari | 10 (invoice over MOU cap, invoice after MOU expiry, buyer mismatch, invoice already funded, due date after tenor, bank balance break, revenue 3x inflows, no buyer payments, director without KTP, hidden instruction text) |
| `pack-i-twin` | 0 (measures false alarms) |
| `pack-k` Koperasi, KSP Srikandi Tumbuh Bersama | 8 (chair differs from latest akta, name spelling variant, AD/ART approval missing, SOP lending missing, NIK birth-date digits wrong, NIB 12 digits, supervisor linked to a rejected application, loan aging total differs from the financial statements) |
| `pack-k-twin` | 0 |

`data/answer_key.json` lists every planted error. `python eval/evaluate.py --mode gemini` scores the last 3 live runs per pack: recall, false flags, extraction accuracy, time and tokens (thinking tokens included).

## Run locally

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt        # plus Tesseract with the Indonesian language: brew install tesseract tesseract-lang
cp .env.example .env                   # put your Gemini key in .env (never commit it)
python tests/test_checks.py            # offline regression test, expect "ok"
python tools/live_runs.py --runs 1     # one live run per demo pack, then the scorecard
uvicorn app.main:app --port 7860       # open http://localhost:7860
python tools/build_static.py           # rebuild the static site in docs/
```

`python data/generate.py` rebuilds the demo packs and the answer key. `RUNBOOK.md` has the full release steps.

## Limits of this prototype

* Registry checks (AHU, ODS Kemenkop, OSS, Satgas PASTI, DTTOT, e-Faktur QR), bureaus (SLIK, FDC, e-KYC, PEFINDO/CLIK) and buyer confirmation are designed, not called.
* The funded-invoice history and applicant history are a small mock file.
* The limit range uses assumed parameters (see above). Mekar's credit policy must replace them before any real use.
* The free Gemini tier may use inputs to improve Google products. This is acceptable only because all data is dummy. Production needs a paid tier with no training on Mekar data, a data processing agreement and a UU PDP impact assessment.

## AI tools used

Claude (Anthropic) helped with the research, the generator, the code, the UI and the docs. Gemini (Google) is the model inside the app; the model was chosen with this repo's own scorecard. Product decisions, the problem choice and the review of every output are the author's (Dicky Haarits Zairul).
