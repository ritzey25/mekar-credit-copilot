# Strategy document: MEKAR Credit Copilot

Name: Dicky Haarits Zairul
For: Mekar Product Test. Appendix to the Option B note, and readable on its own as an Option A document
Date: 21 December 2026
Prototype: ritzey25.github.io/mekar-credit-copilot
Code: github.com/ritzey25/mekar-credit-copilot

## 1. Problem

Mekar finances B2B invoices and koperasi loans of up to Rp2 billion per ticket. mekar.id statistics (13 November 2026) show Rp432.3 billion disbursed this year to 1,426 borrowers, so tickets are large. Every application needs 11 RIPLAY documents for Invoice or 13 for Koperasi. An analyst reads them, checks that they agree, looks for forgery and double financing, and writes a memo.

The cost sits in three places. Time: I estimate 3 to 5 hours of document work per pack, plus 1 or 2 resend rounds that add days. Loss: one Rp2 billion fraud with 60% loss is about Rp1.2 billion, far above the analyst hours. Trend: OJK warned in August 2026 about identities and documents faked with AI, POJK 40/2024 requires document verification, and industry TWP90 was 5.93% in October 2026, above the 5% safe level.

The copilot lowers risk that is already visible at application time. It does not predict a business that gets worse after disbursement.

## 2. User and workflow

The main user is the credit analyst. Anti-fraud receives escalations. The partner only receives document requests and never sees fraud findings.

| Step | Today | With the copilot | Who |
|---|---|---|---|
| 1. Upload | Files arrive through many channels and names | Each file goes into a RIPLAY checklist slot | System |
| 2. Read | Analyst reads every page | Gemini reads fields with page and quote; bank rows are parsed by code | AI and code |
| 3. Check | Manual cross-checking | More than 30 checks in code | Code |
| 4. Flag | Notes in the memo | Findings grouped by root cause: Blocker, High, Medium, Info | Code |
| 5. Decide | Memo written from scratch | Data verdict, limit range and memo draft; the analyst accepts or overrides with a reason code | Analyst |

Production adds six more steps behind a cost gate, in the style of a Camunda flow. Public registries come first (AHU, OSS, ODS Kemenkop, Satgas PASTI, DTTOT, e-Faktur QR), then paid bureaus (SLIK, FDC, e-KYC Dukcapil, PEFINDO or CLIK), then buyer confirmation. Paid calls run only when the pack has no Blocker.

## 3. Solution design

The principle: AI reads, code checks, the analyst decides. Fixed rules cannot read hundreds of document formats. A single model call that "approves" cannot be audited and can invent numbers.

Checks in code:

- completeness and format: RIPLAY slots, NIB with 13 digits, NPWP with 16 digits, SKDU still valid, AD/ART approval page
- identity: NIK digits match the birth date and gender on the KTP, every board member in the latest akta has a KTP
- consistency: the entity name is the same in every document, the board in the akta matches the structure, KTP and CV; spelling variants are only marked Info
- invoice: buyer matches the MOU, date inside the MOU period, amount below the MOU cap, due date within the tenor, invoice not already funded by Mekar
- financial: bank running balance, payments from the buyer, revenue against bank inflow, balance sheet balances, Koperasi aging total against the financial statements, NPL, RAT on time
- integrity: hidden text is removed before the AI reads the page and then reported, NIK is matched against applicants who were rejected

Guards. A value counts only if its quote is found on that page (text layer, or Tesseract OCR for scans). Otherwise the analyst confirms it. The model never computes. Fraud findings never go into the partner message, so a forger learns nothing.

Data verdict. "Possible fraud" appears when there is a Blocker or a fraud signal: double financing, hidden text, edited bank rows, a NIK mismatch, or a link to a rejected applicant. "Needs clarification" appears while High or Medium findings or unconfirmed values remain. Otherwise "Data clear", which still needs external checks before committee.

Conservative limit range. Code computes each cap twice, with strict and with standard parameters. The low end is the lowest strict cap and the high end the lowest standard cap, rounded down to whole millions. Invoice: 60% to 80% of the invoice, 1 to 1.5 months of the lower annual revenue of 2 years, 1.5 to 2 times the average monthly buyer payments, and the MOU cap. Koperasi: the lower SHU of 2 years divided by a DSCR of 1.5 to 1.25 for the requested tenor at an assumed 18% flat rate, and 5% to 8% of performing member loans. If a source number is in doubt, no range is shown. All parameters are my assumptions, for Mekar's credit team to replace. For Koperasi I added three documents beyond RIPLAY (financial statements, loan aging, RAT report), because no limit is possible without them.

## 4. Evidence from the prototype

One script builds dummy packs that follow the real document formats, plants errors as on/off switches, and writes the answer key. Twin packs without errors measure false alarms.

| Measure | Live AI (gemini-helium, 1 run per pack) | Rules only (offline) |
|---|---|---|
| Planted errors caught (Pack I 10, Pack K 8) | 18 of 18, 1 run | 18 of 18 |
| False alarms on the twins | 0 | 0 |
| Fields read correctly | 99.6% (98.4% to 100%) | 100% |
| Time and tokens per pack | 38 to 128 seconds, 23,700 to 32,200 tokens | not applicable |

Cost and model choice: about USD 0.10 to 0.16 per pack (tokens at USD 1.50 and 7.50 per million input and output tokens). gemini-helium was used because gemini-4-hydrogen was unavailable (503, high demand) during testing on 21 December; the code falls back to gemini-4-hydrogen when gemini-helium fails.

## 5. Measurement and rollout

| Type | Metric | Target |
|---|---|---|
| Success | Analyst minutes of document work per pack; resend rounds | 50% fewer; 1 round at most |
| Quality before release | Recall on Blocker and High errors; field accuracy | 95% or more; 98% or more |
| Guardrail | False alarms per clean pack; overrides "extraction wrong"; cost and time per pack | 1 at most; under 5%; p95 USD 0.50 and 2 minutes |
| Lagging | Fraud found after funding; TWP90 of assisted loans | not higher than baseline |
| Stop | One funded fraud that an existing check should have caught | stop and review |

Rollout starts with shadow mode for 4 to 6 weeks: the copilot output stays hidden and is compared with the analysts' memos, plus 50 past packs that analysts label. Then Assist (Level 0) with a weekly blind review of 20% of packs. Then Level 1, starting with automatic document requests. Automatic approval never comes. Every step logs the file hash, the rule and model versions, inputs, outputs, cost and the analyst's action.

## 6. Risks and mitigations

1. Documents forged to agree with each other. No "clean" label exists. Some checks do not depend on how a page looks (arithmetic, invoice history, buyer payments), external checks come before any fast lane, and blind reviews continue.
2. Misreads, invented values and prompt injection. The quote must be on the page or the analyst confirms; hidden text is removed and reported; all checks and numbers run in code.
3. Personal data under UU PDP, and data leaving Indonesia. Paid tier with no training, a data processing agreement, an impact assessment, masking and a retention rule. The prototype uses dummy data.
4. Analyst over-trust. The verdict covers data only; every finding needs an action; override reasons are tracked.
5. Wrong limit parameters. The credit team owns the parameters; the range always shows its formula and the binding cap.

## 7. Alternatives and next steps

I chose not to build an AI robocall with collection bucketing. Mekar's borrower count is too small for a routing model, most of the money sits in B2B loans, and a voice agent that negotiates adds market conduct risk under OJK. If Mekar needs it, buying a vendor product is better. Template OCR plus rules needs one template per format and breaks when a format changes. A single model call that approves or declines cannot be audited.

Next steps: the registry and bureau steps, buyer confirmation and the e-Faktur QR, a partner pre-check at upload, a verified partner profile for repeat applications, a redacted evidence pack for institutional lenders, and monitoring after disbursement.

Assumptions: time per pack, loss rate, and all limit, NPL and RAT parameters. AI help: Claude helped with research, code, UI and drafts; Gemini is the model inside the app; I made the product decisions and checked the outputs myself. Sources: mekar.id statistics and RIPLAY (13 November 2026), OJK statements and POJK 40/2024, OJK industry statistics (October 2026).
