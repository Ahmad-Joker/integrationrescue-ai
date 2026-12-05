"""Make the deck you present from while recording the six-minute pitch (PowerPoint Record, teleprompter notes).

    python scripts/build_pitch_recording_deck.py [--deck competition/<deck>.pptx]

Input: the championship deck competition/IntegrationRescue_Championship_Final_15_Slides.pptx (built by
build_championship_deck.py) when it exists, otherwise the original competition/IntegrationRescue_Competition_Deck.pptx
(build_deck.py); --deck picks another. Both use the same 15-slide order. Narration: competition/PITCH_SCRIPT_6_MIN.md.
Output: competition/IntegrationRescue_Pitch_Recording.pptx.

The slides are the deck's own slides, untouched, in pitch order: the title (1), the demo slide (7, the demo
video is joined in front of the recording instead) and the architecture backup (8) are left out. Only the speaker
notes change: each slide's notes hold exactly what to say on it, so PowerPoint's Record view works as a teleprompter.
Lines that still depend on founder evidence carry their fallback sentence, as PITCH_SCRIPT_6_MIN.md instructs.
Re-run after build_deck.py whenever the deck changes (for example once the photo, email and QR code are added).
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
COMP = ROOT / "competition"
CHAMPIONSHIP_DECK = COMP / "IntegrationRescue_Championship_Final_15_Slides.pptx"
ORIGINAL_DECK = COMP / "IntegrationRescue_Competition_Deck.pptx"
DECK = CHAMPIONSHIP_DECK if CHAMPIONSHIP_DECK.exists() else ORIGINAL_DECK
SCRIPT = COMP / "PITCH_SCRIPT_6_MIN.md"
OUT = COMP / "IntegrationRescue_Pitch_Recording.pptx"
LEFT_OUT = {1, 7, 8}  # title, demo (joined as video), architecture (Q&A backup)
SPLIT_5_6 = "Then a separate verifier"  # slide 5 = what it is, slide 6 = how it works and why it is an agent


def say(text: str) -> str:
    """Narration as spoken today: ⚠ lines use their fallback until founder evidence replaces it."""
    text = re.sub(r"⚠ \[Fallback: ([^\]]+)\]", r"\1", text)
    return text.replace("🔗 ", "").strip()


def narration_by_slide() -> dict[int, list[tuple[str, str]]]:
    rows: dict[int, list[tuple[str, str]]] = {}
    pattern = r"^\| (\d+:\d\d–\d+:\d\d) \| (\d+)(?:–(\d+))? [^|]+ \| (.+) \|$"
    for cue, first, last, cell in re.findall(pattern, SCRIPT.read_text("utf-8"), re.M):
        text = say(" ".join(re.findall(r'"([^"]+)"', cell)))
        if last:  # one narration over two slides
            i = text.index(SPLIT_5_6)
            rows.setdefault(int(first), []).append((cue, text[:i].strip()))
            rows.setdefault(int(last), []).append((cue, text[i:].strip()))
        else:
            rows.setdefault(int(first), []).append((cue, text))
    return rows


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--deck", type=Path, default=DECK, help=f"source deck (default: {DECK.name})")
    ap.add_argument("--out", type=Path, default=OUT, help=f"output deck (default: {OUT.name})")
    args = ap.parse_args()
    deck, out = args.deck.resolve(), args.out.resolve()
    prs = Presentation(str(deck))
    lines = narration_by_slide()
    ids = prs.slides._sldIdLst  # noqa: SLF001 (python-pptx has no public API for removing slides)
    for n, sld in reversed(list(enumerate(list(ids), 1))):
        if n in LEFT_OUT:
            prs.part.drop_rel(sld.rId)
            ids.remove(sld)
    kept = [n for n in range(1, len(lines) + len(LEFT_OUT) + 1) if n not in LEFT_OUT]
    if len(kept) != len(prs.slides) or set(lines) != set(kept):
        sys.exit(f"slide/narration mismatch: deck slides {kept}, narrated slides {sorted(lines)}")
    placeholders = []
    for n, slide in zip(kept, prs.slides, strict=True):
        notes = [f"SAY ({cue}):\n{text}" for cue, text in lines[n]]
        slide.notes_slide.notes_text_frame.text = "\n\n".join(notes)
        for shape in slide.shapes:
            if shape.has_text_frame and "[PLACEHOLDER" in shape.text_frame.text:
                placeholders.append(f"slide {n}: {shape.text_frame.text.strip()}")
    prs.save(str(out))
    words = sum(len(t.split()) for v in lines.values() for _, t in v)
    print(f"wrote {out} from {deck.name}: {len(prs.slides)} slides (deck slides {kept}), "
          f"{words} words of notes")
    for p in placeholders:
        print(f"WARNING: still a placeholder on {p}: fill it (USER_ACTIONS A7), rebuild the deck, then re-run this")


if __name__ == "__main__":
    main()
