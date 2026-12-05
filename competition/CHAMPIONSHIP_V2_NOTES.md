# Championship deck V2: "Signal vs Reality"

| File | What it is |
|---|---|
| `IntegrationRescue_Championship_V2.pptx` | 15 slides; native editable text, shapes and connectors. Only real screenshots and demo frames are images. |
| `IntegrationRescue_Championship_V2.pdf` | PowerPoint PDF export |
| `championship_v2_preview/slide01–15.png`, `contact_sheet.png` | 1920×1080 renders |

Rebuild:
```powershell
python scripts/build_championship_deck_v2.py
powershell -NoProfile -File scripts/render_championship_deck.ps1 -Name IntegrationRescue_Championship_V2 -Out competition/championship_v2_preview
```

The previous decks (`IntegrationRescue_Championship_Final_15_Slides.pptx` and the original competition deck) are unchanged.

## Critique of V1 (why it was replaced)
The problem was not any one slide; it was that every slide was built the same way:
- the same navy background on all 15 slides;
- the same small cyan eyebrow, 34 pt title and bordered cards;
- tables, so the deck read as a report.

Slide by slide:
- **1:** a title and a card, with no drama.
- **4:** a comparison table.
- **5:** product screens shrunk into insets.
- **6:** an eight-box pipeline plus two text panels.
- **8:** an architecture made of eleven equal boxes.
- **9:** six identical metric cards, with no hierarchy.
- **11–14:** the same card-row template repeated.
- **15:** a well-mannered but forgettable close.

## What V2 changes
- **Concept: apparent success vs verified reality.**
  - Oversized technical "SUCCESS" signals hide the failure.
  - Red marks a hidden failure or mismatch, green appears only for independently verified outcomes, and cobalt marks
    the AI's investigation.
- **Light/dark editorial rhythm.**
  - Paper slides (2, 3, 5, 8, 10, 12, 14) alternate with ink slides (1, 4, 6, 7, 9, 11, 13, 15).
  - Palette: #F7F7F2 / #101820 / #202830 / #E84B4B / #20B981 / #4F5DFA.
- **Type system.**
  - Segoe UI Black for statements, Segoe UI for text, Sitka for editorial asides.
  - Bahnschrift Condensed for numbers, Cascadia Mono for system signals.
  - All ship with Windows.
- **A different composition on every slide:**

  | Slide | Composition |
  |---|---|
  | 1 | massive word |
  | 2 | signal path |
  | 3 | escalation line |
  | 4 | depth axis |
  | 5 | bleed screenshot with numbered regions |
  | 6 | control track |
  | 7 | film grid |
  | 8 | engineering illustration |
  | 9 | data story with one hero number |
  | 10 | statement plus separation-of-duties diagram |
  | 11 | two tracks |
  | 12 | equation |
  | 13 | concentric beachhead |
  | 14 | maturity bar |
  | 15 | closing frame |

- **Fewer cards.** Cards remain only where a boundary carries meaning (slide 8).

## Evidence
Same figures and sources as `CHAMPIONSHIP_DECK_NOTES.md` (claim → evidence map). In addition:
- Slide 9 keeps every denominator.
- It keeps the run dates (31 Oct – 1 Nov 2026) and the exclusion of the 5 runs lost to model-service errors.
- It keeps the "not production performance" caveat.
- It gives the 0/5 code-repair failure its own full-width red band.

## Checks
- Three critique rounds were run on the rendered PNGs (creative, judge, production). Defects fixed:
  - text crossing the escalation line (slide 3);
  - wrapped stop labels (slide 4);
  - callout markers covering UI text (slide 5);
  - colliding frame labels (slide 7);
  - an overlapping node label and the "patch" tag on the zone edge (slide 8);
  - the hero number touching its label (slide 9);
  - a wrapped step (slide 11);
  - the URL wrapping (slide 15);
  - two-line footers;
  - empty space on slide 12;
  - a misplaced ring label (slide 13).
- The QR code decodes from the rendered slide 15 at 100 %, 50 % and 30 %.
- All 15 slides carry MAIN IDEA / SAY / EVIDENCE / TRANSITION / JUDGE QUESTIONS / SIX-MINUTE PITCH notes.
- No placeholders, no founder photo or email.
- Teleprompter compatibility: `python scripts/build_pitch_recording_deck.py --deck competition/IntegrationRescue_Championship_V2.pptx`
  builds the 12-slide recording deck with the same slide mapping. Use `--out` to write somewhere else.
  The default source is still the V1 championship deck until V2 is approved.
