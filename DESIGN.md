# DESIGN.md: MEKAR Credit Copilot

Design read: an internal tool for Mekar credit analysts, in Mekar's own brand language (mekar.id, checked 20 Dec 2026). Dial: ENERGY 1, RHYTHM 1, MOTION 1. An analyst reads 10 or more packs a day, so the screen must be calm and every color must mean something.

## Brand

- Logo: the MEKAR logo from mekar.id, at 30 px in the header and 22 px in the footer. Dicky asked for it so the tool feels familiar to Mekar's team.
- Prototype label: a thin grey bar above the header says "Prototype oleh Dicky Haarits Zairul untuk Mekar Product Test. Bukan layanan resmi MEKAR. Semua data dummy." mekar.id warns about scams that use its name, so the tool must never read as an official MEKAR service. The page also has `noindex`.
- Font: Montserrat, Mekar's brand font. Self-hosted, so the page works offline.

## Color (reason for each)

| Token | Value | Use |
|---|---|---|
| Brand red | #D34528 | Primary button fill, active tab line, focus ring. Mekar's accent. |
| Brand red text | #B83A20 | Links and nav text. #D34528 is only 4.5:1 on white, so text uses a darker step (5.7:1). |
| Ink | #212529 | All body text. |
| Muted | #5C636A | Labels and secondary text (6.1:1 on white). |
| Page | #F6F6F6 | Page background, as on mekar.id. |
| Tint | #FDF1EE | Only two places: the selected finding, and a blocking warning. |
| Severity dots | Blocker #7A1A0E, High #D34528, Medium #C98A12, Info #8A9299, Pass #2E7D4F | 8 px dots next to the text label. The text stays dark, so color is never the only signal. |

## Layout and components (reason for each)

- White cards with a 12 px radius and a soft shadow on a light grey page, as on mekar.id. Cards group one job each: pack header, checklist, findings, memo.
- Pill buttons, as on mekar.id ("Masuk / Daftar"). Only buttons are pills. Inputs use an 8 px radius, cards 12 px.
- Nav and tabs: red text links; the active one is dark with a red underline, as on mekar.id.
- The focal point of a pack is the copilot recommendation: one large line with a status dot, then its reasons. No colored box.
- Findings, counts and checklist states are a dot plus text, never colored chips or blocks.
- The limit range is set in large type, the way mekar.id sets its statistics.
- Footer: the logo centered on a hairline, the same motif as the mekar.id footer.
- Motion: only the loading skeleton. It stops under reduced motion.

## States

Every data view has loading (skeleton), empty (plain sentence) and error (tinted notice with a link back) states. Buttons that need a server are disabled with the reason written under them.
