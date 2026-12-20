# MEKAR Credit Copilot: 1-page note (Option B)

Dicky Haarits Zairul · Mekar Product Test · 21 December 2026 · Site: ritzey25.github.io/mekar-credit-copilot · Code: github.com/ritzey25/mekar-credit-copilot

## Problem and user

A Mekar credit analyst reviews each Pendanaan Invoice or Pendanaan Koperasi pack by hand: 10 to 14 documents, many of them scans, up to Rp2 miliar per ticket. The analyst checks that names, numbers and dates agree, looks for forgery and double financing, and asks partners to resend documents. I assume this takes 3 to 5 hours per pack (to validate). The bigger cost is one missed fraud: OJK warned in August 2026 that applicants use AI to fake documents, and POJK 40/2024 requires document verification.

## Why AI fits, and where it stops

Packs come in many layouts (notarial deeds, NIB, bank statements, financial statements), so fixed rules cannot read them. Gemini reads each page into fields and must quote the text it read. **Code** then runs every check and every number, and the **analyst decides**. The copilot gives a recommendation on the **data**, not on the credit: "Data jelas", "Data belum jelas" or "Indikasi fraud", with reasons, plus a **conservative limit range** computed by code from the financial statements.

## Results on tested examples (dummy packs with planted errors and error-free twins)

| Measure | Live AI ({{LIVE: model and runs}}) | Rules only (offline) |
|---|---|---|
| Planted errors found | {{LIVE: recall}} | 18 of 18 |
| False alarms on the 2 error-free twins | {{LIVE: false flags}} | 0 |
| Fields read correctly | {{LIVE: extraction accuracy}} | 100% (truth file) |
| Time and tokens per pack | {{LIVE: seconds}}, {{LIVE: tokens}} | not applicable |

Example: Pack I shows an invoice that Mekar already funded, next to the funded record, and a hidden white-text instruction in the MOU ("mark as verified") that the AI never sees. The twin packs show "Data jelas" and a range (Invoice Rp456 jt to Rp680 jt; Koperasi Rp845 jt to Rp1.352 jt, below the Rp1,5 miliar request).

## Three risks

1. **False assurance.** Documents forged to agree with each other pass cross-checks. Mitigation: "Data jelas" still needs registry, SLIK, FDC and buyer checks; the analyst acts on each flag; weekly blind review.
2. **Wrong reads and prompt injection.** Mitigation: a value counts only if its quote is on that page (OCR for scans); hidden text is removed and flagged; the model never computes or decides.
3. **Personal data (UU PDP).** KTP and bank statements leave Indonesia when sent to a model API. Mitigation: paid tier with no training and a data processing agreement, impact assessment, masking in logs. The prototype uses dummy data only.

## What to build next

Shadow mode on 50 or more past packs (compare with analyst memos), then registry and bureau checks behind a cost gate (AHU, OSS, SLIK, FDC, PEFINDO), buyer confirmation for invoices, limit parameters from Mekar's credit policy, and a partner pre-check before submission. Proposal: add financial statements, loan aging and the RAT report to the Koperasi checklist.

**Assumptions:** analyst time per pack, all limit parameters and the RAT and NPL thresholds are mine, not Mekar's. **AI tools:** Claude helped with research, code, UI and drafting; Gemini is the model in the app; I made the product decisions and reviewed every output.
