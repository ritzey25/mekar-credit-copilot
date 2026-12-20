# MEKAR Credit Copilot: strategy document

Dicky Haarits Zairul · Mekar Product Test · 21 December 2026 · Appendix to the Option B note, and a stand-alone Option A document

## 1. Problem

Mekar finances B2B invoices and koperasi loans up to Rp2 miliar per ticket. mekar.id (13 Nov 2026) shows Rp432,3 miliar disbursed to 1.426 borrowers this year, so each ticket is large. Every application needs 11 (Invoice) or 13 (Koperasi) RIPLAY documents. An analyst reads them, checks that they agree, looks for forgery and double financing, and writes a memo.

- **Time (assumption):** 3 to 5 hours of document work per pack, plus 1 to 2 "please resend" rounds that add days.
- **Loss:** one missed fraud at Rp2 miliar with 60% loss costs about Rp1,2 miliar, far more than the analyst hours.
- **Trend:** OJK warned in August 2026 that applicants use AI to fake identities and documents. POJK 40/2024 requires identity and document verification. Industry TWP90 was 5,93% in October 2026, above the 5% safe level.

The copilot reduces risk that is visible at application time. It does not predict business decline after disbursement.

## 2. User and workflow

**Primary user:** the credit analyst. **Secondary:** anti-fraud (gets escalations) and the partner (gets document requests, never fraud findings).

| Step | Today | With the copilot | Who |
|---|---|---|---|
| 1. Upload | Files arrive by channel and name | Each file goes into a RIPLAY checklist slot | System |
| 2. Extract | Analyst reads every page | Gemini reads fields with page and quote; bank rows parsed by code | AI + code |
| 3. Check | Manual cross-checking | 30+ checks in code (table below) | Code |
| 4. Flag | Notes in the memo | Findings grouped by root cause, Blocker, High, Medium, Info | Code |
| 5. Decide | Memo from scratch | Data verdict, limit range, memo draft; analyst accepts or overrides with a reason code | Analyst |

Production adds six more nodes behind a cost gate, in the style of a Camunda flow: public registries first (AHU, OSS, ODS Kemenkop, Satgas PASTI, DTTOT, e-Faktur QR), then paid bureaus (SLIK, FDC, e-KYC Dukcapil, PEFINDO or CLIK), then buyer confirmation. Paid calls run only when the pack has no Blocker.

## 3. Solution design

**Principle: AI reads, code checks, the analyst decides.** Rules alone cannot read hundreds of layouts. One model call that "approves" cannot be audited and can invent numbers.

| Check group | Examples |
|---|---|
| Completeness and format | RIPLAY slots present; NIB 13 digits; NPWP 16 digits; SKDU still valid; AD/ART has its approval page |
| Identity | NIK digits match the birth date and gender on the KTP; every board member in the latest akta has a KTP |
| Consistency | Entity name the same in all documents; board in the akta equals structure, KTP and CV by role; spelling variants marked Info |
| Invoice | Buyer equals the MOU buyer; date inside the MOU period; amount within the MOU cap; due date within the tenor; invoice not already funded by Mekar |
| Financial | Bank running balance; buyer payments in the bank statement; revenue vs bank inflow; balance sheet balances; Koperasi aging total vs statements; NPL; RAT on time |
| Integrity | Hidden text removed before the model reads it, then flagged; link to past rejected applicants by NIK |

**Guards.** A value counts only if its quote is found on that page (text layer, or Tesseract OCR for scans); otherwise the analyst confirms it. The model never computes. Fraud findings never go into the partner message, so a forger learns nothing.

**Data verdict.** "Indikasi fraud" when a Blocker or a fraud signal appears (double financing, hidden text, edited bank rows, NIK mismatch, link to a rejected applicant). "Data belum jelas" when High or Medium findings or unconfirmed values remain. "Data jelas" otherwise, which still requires external checks before committee.

**Conservative limit range.** Code computes each cap with strict and with standard parameters; the low end is the lowest strict cap, the high end the lowest standard cap, rounded down to whole millions. Invoice: 60% to 80% of the invoice, 1 to 1,5 months of the lower annual revenue of 2 years, 1,5 to 2 times monthly buyer payments, the MOU cap. Koperasi: lower SHU of 2 years divided by DSCR 1,5 to 1,25 for the requested tenor at an assumed 18% flat rate, and 5% to 8% of performing member loans. If an input is in doubt, no range is shown. All parameters are assumptions for Mekar's credit team to replace. For Koperasi I added three documents beyond today's RIPLAY list (financial statements, loan aging, RAT report), because no limit is possible without them.

## 4. Evidence from the prototype

A script builds dummy packs that follow the real document layouts and plants errors as on/off switches, with an answer key. Error-free twins measure false alarms.

| Measure | Live AI ({{LIVE: model and runs}}) | Rules only (offline) |
|---|---|---|
| Planted errors found (Pack I 10, Pack K 8) | {{LIVE: recall}} | 18 of 18 |
| False alarms on the twins | {{LIVE: false flags}} | 0 |
| Fields read correctly | {{LIVE: extraction accuracy}} | 100% |
| Time and tokens per pack | {{LIVE: seconds}}, {{LIVE: tokens}} | not applicable |

Cost and model choice: {{LIVE: cost per pack at USD 1,50 and 7,50 per million input and output tokens, and which model won on this scorecard}}.

## 5. Measurement and rollout

| Type | Metric | Target |
|---|---|---|
| Success | Analyst minutes of document work per pack; resend rounds | 50% fewer minutes; 1 round or less |
| Quality before release | Recall on Blocker and High errors; field accuracy | 95% or more; 98% or more |
| Guardrail | False flags per clean pack; overrides "extraction wrong"; spend and time per pack | 1 or fewer; under 5%; p95 USD 0,50 and 2 minutes |
| Lagging | Fraud found after funding; TWP90 of assisted loans | not higher than baseline |
| Kill criterion | One funded fraud that a built check should have caught | stop and review |

**Rollout:** shadow mode for 4 to 6 weeks on live packs (output hidden, compared with analyst memos) and 50 or more past packs labeled by analysts; then Assist (Level 0) with a weekly blind review of 20% of packs; then Level 1 (automatic document requests first). Never automatic approval. Every node logs file hash, rule-set and model version, inputs, outputs, cost and the analyst's action.

## 6. Risks and mitigations

| Risk | Mitigation |
|---|---|
| False assurance from documents forged to agree | No "clean" label; checks that do not depend on how a page looks (arithmetic, invoice history, buyer payments); external checks before any fast lane; blind review |
| Wrong reads, invented values, prompt injection | Quote on page or confirm; hidden text removed and flagged; code does all checks and numbers |
| Personal data under UU PDP, data abroad | Paid tier, no training, data processing agreement, impact assessment, masking, retention rule; dummy data in the prototype |
| Analyst over-trust | Verdict is about data only; every flag needs an action; override reasons tracked |
| Wrong limit parameters | Parameters owned by Credit; range shown with its formula and binding cap |

## 7. Alternatives and next steps

- **AI robocall and collection bucketing:** rejected for build. Mekar's borrower count is small for a routing model, the B2B loans carry most of the money, and a negotiating voice agent adds OJK conduct risk. If needed, buy a vendor product.
- **Template OCR plus rules:** one template per layout; breaks on change. **One-call approve or decline:** not auditable.
- **Next:** registry and bureau nodes, buyer confirmation and e-Faktur QR, partner pre-check on upload, verified partner profile for repeat applications, a redacted evidence pack for institutional lenders, post-disbursement monitoring.

**Assumptions:** time per pack, loss given default, all limit, NPL and RAT parameters. **AI tools:** Claude helped with research, code, UI and drafting; Gemini is the model in the app; the product decisions and the review are mine. **Sources:** mekar.id statistics and RIPLAY (13 Nov 2026), OJK statements and POJK 40/2024, OJK industry statistics (Oct 2026).
