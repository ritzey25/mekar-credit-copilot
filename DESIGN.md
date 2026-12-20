# DESIGN.md: MEKAR Credit Copilot (prototype)

Direction source: live mekar.id, read on 20 Dec 2026 (see the design analysis in the planning folder). This is an internal tool for Mekar credit analysts, so the mode is Operate: dense, calm, familiar, with Mekar's brand cues and nothing decorative.

## Identity
* Feels like a Mekar back-office tool: Montserrat, Mekar red-orange for action and risk, warm off-white surfaces, real document pages as the main visual.
* Personality: careful, plain-spoken, evidence first. Every finding shows the page it came from.
* Not the Mekar logo (this is a hiring prototype, not an official product). Text wordmark only, with a visible "Prototype, data dummy" label.

## Tokens
* Font: Montserrat 400, 500, 600, 700 (Mekar's site font). Tabular numerals for money and counts.
* Type scale (rem, ratio about 1.2): 0.75, 0.8125, 0.875, 1, 1.125, 1.375, 1.75.
* Text #212529, muted #5C636A (4.5:1 on white and on #F6F4F2), brand #D34528 (buttons, active tab, focus), brand dark #A8331B (hover; text on tint), tint #FFEAE5.
* Surfaces: page #F6F4F2 (warm, like paper next to the white document pages), panel #FFFFFF, line #E3DFDB.
* Severity: Blocker #8E1B10 on #FBE3DF; High #A8331B on #FFEAE5; Medium #7A4D00 on #FFF1CC; Info #3F5566 on #E8EEF2; Pass #1F6B3A on #E3F3E8.
* Shape: buttons are pills (Mekar's buttons); panels 12px; chips 6px; inputs 8px. Shadows only on the open document viewer.
* Motion: 160 to 200 ms state changes only; off under prefers-reduced-motion.

## Rules
* One accent. Severity colors only on severity.
* Money in Rupiah via Intl (id-ID). Dates via Intl.
* Every control is a real button or link with a visible focus ring. Every data view has loading, empty and error states.
* No invented numbers: every figure in the UI comes from a run file or the answer key.
