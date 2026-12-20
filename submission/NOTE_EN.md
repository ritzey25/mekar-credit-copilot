# One-page note: MEKAR Credit Copilot

Name: Dicky Haarits Zairul
For: Mekar Product Test, Option B (AI prototype)
Date: 21 December 2026
Prototype: ritzey25.github.io/mekar-credit-copilot
Code: github.com/ritzey25/mekar-credit-copilot

## Problem and user

The user is a Mekar credit analyst. For every Pendanaan Invoice or Koperasi application, the analyst reads 10 to 14 documents, most of them scans, for tickets of up to Rp2 billion. The analyst checks that names, numbers and dates agree across documents, looks for forgery and double financing, and asks the partner to resend what is missing. I estimate 3 to 5 hours per pack (an assumption). The largest cost is one fraud that gets through: in August 2026 OJK warned about documents faked with AI, and POJK 40/2024 requires document verification.

## Why AI fits, and where it stops

The documents come in too many formats for fixed rules, so Gemini reads each page into fields and must quote the text it read. Code runs every check and every number, and the analyst decides. The copilot gives a recommendation about the data, not the credit ("Data clear", "Needs clarification" or "Possible fraud", with reasons), and a conservative limit range that code computes from the financial statements.

## Results on tested examples

The dummy packs follow the real document formats and contain errors that I planted; copies without errors (twins) measure false alarms.

| Measure | Live AI ({{LIVE: model and runs}}) | Rules only (offline) |
|---|---|---|
| Planted errors caught | {{LIVE: recall}} | 18 of 18 |
| False alarms on the 2 twin packs | {{LIVE: false flags}} | 0 |
| Fields read correctly | {{LIVE: extraction accuracy}} | 100% (truth file) |
| Time and tokens per pack | {{LIVE: seconds}}, {{LIVE: tokens}} | not applicable |

In Pack I, the copilot finds an invoice that Mekar already funded (shown next to the funding record) and a white-text instruction in the MOU that never reaches the AI. The twin packs get "Data clear" and a limit range: Invoice Rp456 million to Rp680 million, Koperasi Rp845 million to Rp1.352 billion, below the Rp1.5 billion request.

## Three risks

1. False assurance. Documents forged to agree with each other still pass cross-checks. So "Data clear" still needs registry, SLIK, FDC and buyer checks, and the analyst must act on every finding.
2. Misreads and prompt injection. A value counts only if its quote is on that page (OCR for scans). Hidden text is removed and reported, and the AI never computes or decides.
3. Personal data (UU PDP). KTPs and bank statements leave Indonesia when they go to a model API. Production needs a paid tier with no training on our data, a data processing agreement, an impact assessment and masking in logs. This prototype uses dummy data only.

## What to build next

Shadow mode on 50 or more past packs first. Then registry and bureau checks behind a cost gate (AHU, OSS, SLIK, FDC, PEFINDO), buyer confirmation for invoices, limit parameters from Mekar's credit policy, and a partner pre-check before submission. One small proposal: add financial statements, loan aging and the RAT report to the Koperasi checklist.

Assumptions: the time per pack and all limit, NPL and RAT parameters are mine, not Mekar's. AI help: Claude for research, code, UI and drafts; Gemini as the model in the app. I made the product decisions and checked the outputs myself.
