"""Assemble the final submission folder: copies of the approved deliverables plus PDF exports (originals untouched).

    python scripts/build_submission_folder.py [--out competition/submission_final]

What goes in (copies; nothing is moved or re-encoded):
  01 pitch deck V2 (.pptx + .pdf) · 02 six-minute pitch video + captions · 03 two-minute demo video + captions ·
  04 Business Model Canvas (.pdf) · 05 Agent Card (.pdf) · 06 judge access sheet (.pdf, no access code) ·
  07 technical documentation (.pdf: overview + workflow, architecture, security model, limitations)
plus SHA-256 checksums. PDFs are printed from the Markdown with Microsoft Edge (headless), offline.

Never copied: the access code, .env files, raw recordings, synthetic-voice previews. A placeholder left in a source
document stops the build unless --allow-placeholders is given, in which case the line holding it is dropped from
the PDF and the gap is reported (the source document keeps it).
"""

from __future__ import annotations

import argparse
import hashlib
import html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
C = ROOT / "competition"
REPO = "https://github.com/Ahmad-Joker/integrationrescue-ai/blob/main/"
EDGE = Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
PITCH = C / "video" / "pitch_2026-12-05T17-49-54"
DEMO = C / "video" / "take_2026-12-05T00-49-52"
COPIES = [  # (source, name in the folder)
    (C / "SUBMISSION_PACKAGE.md", "00_READ_FIRST_portal_entries.md"),
    (C / "IntegrationRescue_Championship_V2.pptx", "01_IntegrationRescue_Pitch_Deck.pptx"),
    (C / "IntegrationRescue_Championship_V2.pdf", "01_IntegrationRescue_Pitch_Deck.pdf"),
    (PITCH / "pitch_final.mp4", "02_IntegrationRescue_Pitch_6min.mp4"),
    (PITCH / "pitch_captions.srt", "02_IntegrationRescue_Pitch_6min.en.srt"),
    (DEMO / "final.mp4", "03_IntegrationRescue_Demo_2min.mp4"),
    (DEMO / "narration_final.srt", "03_IntegrationRescue_Demo_2min.en.srt"),
]
PDFS = [  # (markdown, pdf name, landscape, cut the document at this heading)
    (C / "BUSINESS_MODEL_CANVAS.md", "04_Business_Model_Canvas.pdf", True, None),
    (C / "AGENT_CARD.md", "05_Agent_Card.pdf", False, None),
    (ROOT / "docs" / "JUDGE_ACCESS.md", "06_Judge_Access.pdf", False, "## Running it yourself instead"),
    ([C / "TECHNICAL_OVERVIEW.md", ROOT / "docs" / "ARCHITECTURE.md", ROOT / "docs" / "SECURITY_MODEL.md",
      ROOT / "docs" / "LIMITATIONS.md"], "07_Technical_Documentation.pdf", False, None),
]
PLACEHOLDER = re.compile(r"\[PLACEHOLDER:[^\]]*\]")
CSS = """body{font:10.5pt/1.45 'Segoe UI',sans-serif;color:#101820;margin:0}h1{font-size:20pt;margin:0 0 8pt}
h2{font-size:13pt;margin:14pt 0 4pt;color:#202830}table{border-collapse:collapse;width:100%;margin:6pt 0}
td,th{border:1px solid #c9ced4;padding:4pt 6pt;vertical-align:top;text-align:left}th{background:#eef0f2}
code{font:9pt Consolas,monospace;background:#f1f2f4;padding:0 2pt}a{color:#3b48d8;text-decoration:none}
p{margin:4pt 0}ul,ol{margin:4pt 0 4pt 16pt;padding:0}.foot{margin-top:14pt;font-size:8.5pt;color:#6b7684}"""


def inline(t: str) -> str:
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*([^*]+)\*(?![\w*])", r"<i>\1</i>", t)

    def link(m: re.Match) -> str:
        url = m.group(2)
        if not re.match(r"https?://", url):
            url = REPO + re.sub(r"^(\.\./)+", "", url) if not url.startswith("#") else ""
        return f'<a href="{url}">{m.group(1)}</a>' if url else m.group(1)

    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, t)
    return re.sub(r"&lt;(https?://[^&]+)&gt;", r'<a href="\1">\1</a>', t)


def md_to_html(md: str, title: str, landscape: bool) -> str:
    """Enough Markdown for these documents: headings, tables, lists, quotes, code fences, paragraphs."""
    out, lines, i = [], md.splitlines(), 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            out.append("<pre><code>" + html.escape("\n".join(lines[i + 1:j])) + "</code></pre>")
            i = j + 1
        elif ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells if c):
                    rows.append(cells)
                i += 1
            head, body = rows[0], rows[1:]
            th = "" if not any(head) else "<tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr>"
            if not any(head):
                body = rows[1:]
            out.append("<table>" + th + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>"
                                                for r in body) + "</table>")
        elif m := re.match(r"(#{1,3}) (.*)", ln):
            n = len(m.group(1))
            out.append(f"<h{n}>{inline(m.group(2))}</h{n}>")
            i += 1
        elif re.match(r"\s*(- |\d+\. )", ln):
            tag = "ol" if re.match(r"\s*\d+\. ", ln) else "ul"
            items = []
            while i < len(lines) and re.match(r"\s*(- |\d+\. )", lines[i]):
                item = re.sub(r"^\s*(- |\d+\. )", "", lines[i])
                i += 1
                while i < len(lines) and lines[i].startswith("  ") and lines[i].strip() \
                        and not re.match(r"\s*(- |\d+\. )", lines[i]):
                    item += " " + lines[i].strip()
                    i += 1
                items.append(f"<li>{inline(item)}</li>")
            out.append(f"<{tag}>" + "".join(items) + f"</{tag}>")
        elif ln.strip():
            para = [ln.lstrip("> ").strip()]
            i += 1
            while i < len(lines) and lines[i].strip() and not re.match(r"(#|\||```|\s*- |\s*\d+\. )", lines[i]):
                para.append(lines[i].lstrip("> ").strip())
                i += 1
            out.append(f"<p>{inline(' '.join(para))}</p>")
        else:
            i += 1
    page = "A4 landscape" if landscape else "A4"
    return (f"<!doctype html><html><head><meta charset='utf-8'><title>{html.escape(title)}</title><style>"
            f"@page{{size:{page};margin:{'10mm' if landscape else '14mm'}}}{CSS}"
            f"{'body{font-size:8.6pt;line-height:1.32}h1{font-size:16pt}' if landscape else ''}"
            "h1~h1{break-before:page}pre{font:8.4pt/1.25 'Cascadia Mono',Consolas,monospace;"
            "background:#f6f7f8;padding:6pt;white-space:pre;break-inside:avoid}"
            "pre code{background:none;padding:0;font:inherit}"
            f"</style></head><body>{''.join(out)}"
            "<div class='foot'>IntegrationRescue · competition prototype · simulated systems, fictional data · "
            "github.com/Ahmad-Joker/integrationrescue-ai</div></body></html>")


def repo_links(md: str, src: Path) -> str:
    """Make relative links relative to the repository root, so documents from different folders can be joined."""
    def fix(m: re.Match) -> str:
        url = m.group(2)
        if re.match(r"https?://|#", url):
            return m.group(0)
        return f"[{m.group(1)}]({(src.parent / url).resolve().relative_to(ROOT).as_posix()})"
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", fix, md)


def to_pdf(src: Path | list[Path], pdf: Path, landscape: bool, cut: str | None, allow: bool, gaps: list[str]) -> None:
    parts = src if isinstance(src, list) else [src]
    md_path = parts[0]
    md = "\n\n".join(repo_links(p.read_text("utf-8"), p) for p in parts)
    if cut and cut in md:
        md = md[:md.index(cut)]
    kept = []
    for ln in md.splitlines():
        if PLACEHOLDER.search(ln):
            if not allow:
                sys.exit(f"refused: {md_path.name} still has {PLACEHOLDER.search(ln).group(0)} "
                         "(fill it, or pass --allow-placeholders to leave it out of the PDF)")
            gaps.append(f"{pdf.name}: left out '{PLACEHOLDER.search(ln).group(0)}' from {md_path.name}")
            ln = PLACEHOLDER.sub("", ln).replace(" ·  · ", " · ")
            if re.fullmatch(r"\|[^|]*\|\s*\|", ln.strip()):  # a table row that held only the placeholder
                continue
        kept.append(ln)
    title = next((ln[2:] for ln in kept if ln.startswith("# ")), md_path.stem)
    with tempfile.TemporaryDirectory() as td:
        page = Path(td) / "doc.html"
        page.write_text(md_to_html("\n".join(kept), title, landscape), encoding="utf-8")
        subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        f"--user-data-dir={Path(td) / 'profile'}", f"--print-to-pdf={pdf}", page.as_uri()],
                       check=True, capture_output=True, timeout=120)
    if not pdf.exists() or pdf.stat().st_size < 1000:
        sys.exit(f"PDF export failed for {md_path.name}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=C / "submission_final")
    ap.add_argument("--allow-placeholders", action="store_true")
    a = ap.parse_args()
    out = a.out.resolve()
    missing = [str(s) for s, _ in COPIES if not s.exists()]
    if missing:
        sys.exit("missing source files:\n  " + "\n  ".join(missing))
    out.mkdir(parents=True, exist_ok=True)
    for src, name in COPIES:
        shutil.copy2(src, out / name)
    gaps: list[str] = []
    for md, name, landscape, cut in PDFS:
        to_pdf(md, out / name, landscape, cut, a.allow_placeholders, gaps)
    files = sorted(p for p in out.iterdir() if p.is_file() and p.name != "SHA256SUMS.txt")
    sums = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}" for p in files]
    (out / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="utf-8")
    for p in files:
        print(f"{p.stat().st_size / 1e6:8.2f} MB  {p.name}")
    for g in gaps:
        print("GAP:", g)


if __name__ == "__main__":
    main()
