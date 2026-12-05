"""Build championship deck V2, "Signal vs Reality" (editable PowerPoint: native text, shapes and connectors).

    python scripts/build_championship_deck_v2.py

Output: competition/IntegrationRescue_Championship_V2.pptx (the previous decks are not touched).
Inputs: real product screenshots (competition/screenshots, live Gemini run inc_2376f4f829), frames cut from the
recorded submission demo (competition/assets/demo_frames, live Gemini run inc_c2128855e6) and the QR code
(competition/assets/qr_demo.png, generated and decoded locally). Every number comes from
competition/TECHNICAL_EVIDENCE.md, docs/LIMITATIONS.md or the demo's events.json; the speaker notes name the source.

Visual language: APPARENT SUCCESS vs VERIFIED REALITY. Warm paper and deep ink alternate; red marks a hidden failure or
mismatch, green is reserved for independently verified outcomes, cobalt marks the AI's investigation and evidence.
Type: Segoe UI Black (statements), Segoe UI (text), Sitka (editorial accents), Bahnschrift Condensed (numbers),
Cascadia Mono (system signals). All ship with Windows.
"""

from __future__ import annotations

from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE as DASH
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
COMP = ROOT / "competition"
SHOTS = COMP / "screenshots"
FRAMES = COMP / "assets" / "demo_frames"
QR = COMP / "assets" / "qr_demo.png"
OUT = COMP / "IntegrationRescue_Championship_V2.pptx"
URL = "integrationrescue-demo.onrender.com"
TOTAL = 15
SW, SH = 13.333, 7.5

# ---- palette: red = failure / mismatch, green = independently verified, cobalt = AI investigation / evidence
PAPER, INK, GRAPH = 0xF7F7F2, 0x101820, 0x202830
RED, GREEN, COBALT = 0xE84B4B, 0x20B981, 0x4F5DFA
MUTED, HAIR, HAIR2 = 0x5E6670, 0xDCDCD3, 0xC4C4BA          # on paper
WHITE, DMUTED, DDIM, DHAIR = 0xF7F7F2, 0xA3ACB6, 0x707A85, 0x313C47   # on ink
RED_T, GREEN_T, COBALT_T = 0xFBE4E2, 0xDDF4EB, 0xE6E8FE
RED_D, GREEN_D, COBALT_D = 0x34191D, 0x0E2C24, 0x1A2050
DISPLAY, HEAD, BODY, LIGHT = "Segoe UI Black", "Segoe UI Semibold", "Segoe UI", "Segoe UI Light"
SERIF, NUM, LABEL, MONO = "Sitka Display", "Bahnschrift SemiBold Condensed", "Bahnschrift SemiBold", "Cascadia Mono"


# ============================================================================================== drawing helpers
def rgb(c: int) -> RGBColor:
    return RGBColor((c >> 16) & 255, (c >> 8) & 255, c & 255)


def rect(s, x, y, w, h, fill=None, line=None, lw=1.0, r=None, dash=None, shape=None):
    kind = shape or (MSO_SHAPE.ROUNDED_RECTANGLE if r else MSO_SHAPE.RECTANGLE)
    sp = s.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if r and kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        sp.adjustments[0] = min(0.5, r / min(w, h))
    if fill is None:
        sp.fill.background()
    else:
        sp.fill.solid()
        sp.fill.fore_color.rgb = rgb(fill)
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = rgb(line)
        sp.line.width = Pt(lw)
        if dash:
            sp.line.dash_style = dash
    sp.shadow.inherit = False
    return sp


def T(s, x, y, w, h, content, size=14, color=INK, font=BODY, align="l", anchor="t", spc=None, ls=None, after=0,
      italic=False):
    """Text box. content: str (\\n = new paragraph) or list of paragraphs; a paragraph is a str or a list of runs;
    a run is a str or (str, {"color", "font", "size", "spc", "italic"})."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
    paras = content.split("\n") if isinstance(content, str) else content
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
        if ls:
            p.line_spacing = ls
        p.space_after = Pt(after)
        for run in ([para] if isinstance(para, str) else para):
            text, st = (run, {}) if isinstance(run, str) else run
            r = p.add_run()
            r.text = text
            f = r.font
            f.name = st.get("font", font)
            f.size = Pt(st.get("size", size))
            f.bold = False
            f.italic = st.get("italic", italic)
            f.color.rgb = rgb(st.get("color", color))
            sp_ = st.get("spc", spc)
            if sp_:
                r._r.get_or_add_rPr().set("spc", str(int(sp_ * 100)))
    return tb


def ln(s, x1, y1, x2, y2, color=INK, w=1.25, dash=None, arrow=False):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color)
    c.line.width = Pt(w)
    if dash:
        c.line.dash_style = dash
    if arrow:
        tail = etree.SubElement(c.line._get_or_add_ln(), qn("a:tailEnd"))
        tail.set("type", "triangle")
        tail.set("w", "med")
        tail.set("len", "med")
    return c


def pic(s, path, x, y, w=None, h=None, crop=(0, 0, 0, 0), border=None, bw=1.0):
    from PIL import Image

    iw, ih = Image.open(path).size
    cl, ct, cr, cb = crop
    aspect = (iw * (1 - cl - cr)) / (ih * (1 - ct - cb))
    if w is None:
        w = h * aspect
    if h is None:
        h = w / aspect
    p = s.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    p.crop_left, p.crop_top, p.crop_right, p.crop_bottom = cl, ct, cr, cb
    if border is not None:
        rect(s, x, y, w, h, line=border, lw=bw)
    return p, w, h


def px_crop(x1, y1, x2, y2, iw=1600, ih=900):
    """Crop fractions from a pixel box of an iw x ih image."""
    return (x1 / iw, y1 / ih, 1 - x2 / iw, 1 - y2 / ih)


def mark(s, x, y, d, color, glyph="✓", filled=False, on=INK, size=None):
    rect(s, x, y, d, d, fill=color if filled else None, line=color, lw=1.5, shape=MSO_SHAPE.OVAL)
    T(s, x, y - d * 0.04, d, d, glyph, size=size or d * 34, color=on if filled else color, font=HEAD, align="c",
      anchor="m")


def tag(s, x, y, label, color, filled=False, size=11, h=0.34, on=INK, dash=None):
    w = 0.32 + len(label) * size * 0.0098
    rect(s, x, y, w, h, fill=color if filled else None, line=color, lw=1.1, r=h / 2, dash=dash)
    T(s, x, y, w, h, label, size=size, color=on if filled else color, font=LABEL, align="c", anchor="m", spc=1.0)
    return x + w


def slide(prs, dark):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    rect(s, 0, 0, SW, SH, fill=INK if dark else PAPER)
    return s


def eyebrow(s, text, color, x=0.75, y=0.55):
    T(s, x, y, 9, 0.3, text, size=11, color=color, font=LABEL, spc=3)


def chrome(s, n, dark, note="Working prototype · simulated systems · fictional data"):
    base, dim = (WHITE, DDIM) if dark else (INK, MUTED)
    T(s, 0.75, 7.02, 3, 0.26, [[("Integration", {"color": base}), ("Rescue", {"color": GREEN})]], size=10, font=HEAD)
    T(s, 2.75, 7.03, 7.85, 0.26, note, size=9.5, color=dim, align="c", font=BODY)
    T(s, 11.6, 7.02, 1.0, 0.26, f"{n:02d}", size=10, color=dim, align="r", font=LABEL, spc=1)


def notes(s, main, say, evidence, transition, qa, pitch):
    s.notes_slide.notes_text_frame.text = (
        f"MAIN IDEA: {main}\n\nSAY: {say}\n\nEVIDENCE: {evidence}\n\nTRANSITION: {transition}\n\n"
        f"JUDGE QUESTIONS / LIMITS: {qa}\n\nSIX-MINUTE PITCH: {pitch}")


# ======================================================================================================== slides
def s01(prs):
    s = slide(prs, dark=True)
    eyebrow(s, "DUBAI CREATE AI AGENTS CHAMPIONSHIP  ·  2026–27", DDIM)
    T(s, 0.78, 1.45, 12, 0.4, [[("billing ", {"color": DDIM}), ("charge.succeeded", {}), ("      webhook ",
                                {"color": DDIM}), ("202 Accepted", {}), ("      sync ", {"color": DDIM}),
                               ("no error", {})]], size=17, color=WHITE, font=MONO)
    T(s, 0.6, 1.75, 12.2, 2.4, "SUCCESS.", size=150, color=WHITE, font=DISPLAY)
    ln(s, 0.8, 4.35, 12.58, 4.35, color=RED, w=2)
    T(s, 0.78, 4.55, 11.8, 0.8, "The customer is still locked out.", size=42, color=RED, font=HEAD)
    T(s, 0.78, 5.85, 7, 0.5, [[("Integration", {"color": WHITE}), ("Rescue", {"color": GREEN})]], size=26,
      font=HEAD)
    T(s, 0.78, 6.4, 7.5, 0.4, "The AI agent that finds what really happened — and proves it.", size=16,
      color=DMUTED)
    mark(s, 12.0, 5.88, 0.58, GREEN, filled=True, size=22)
    T(s, 8.0, 6.52, 4.58, 0.3, "Ahmad Essam Abdelaziz · founder · based in Egypt", size=11, color=DDIM, align="r")
    T(s, 8.0, 6.04, 3.85, 0.3, "verified, not assumed", size=13, color=GREEN, align="r", font=LABEL, spc=1)
    notes(s, "Open on the contradiction the company is built around: the system says SUCCESS, the customer is locked "
             "out.",
          "Every system in this company just reported success. And the customer is still locked out. IntegrationRescue "
          "is the AI agent that finds what really happened — and proves it.",
          "Working prototype at https://integrationrescue-demo.onrender.com (docs/JUDGE_ACCESS.md). Founder facts: "
          "competition/deck_data.json.",
          "Let me show you exactly what that looks like.",
          "Prototype on simulated systems with fictional data; no real customer integrations yet.",
          "Standalone deck only: the recorded pitch opens with the 1:52 demo instead of this slide.")


def s02(prs):
    s = slide(prs, dark=False)
    eyebrow(s, "THE INCIDENT", MUTED)
    T(s, 0.75, 0.9, 12, 0.8, "Every system reports success.", size=40, font=HEAD)
    T(s, 0.75, 1.62, 12, 0.8, "The customer is still on Free.", size=40, font=HEAD, color=RED)
    y = 4.35
    ln(s, 1.0, y, 10.3, y, color=INK, w=1.5)
    ln(s, 10.3, y, 10.75, y, color=RED, w=2.5)
    nodes = [(1.35, "BILLING", "charge.succeeded", "Pro plan paid"),
             (4.25, "WEBHOOK", "202 Accepted", "delivery acknowledged"),
             (7.15, "SYNC SERVICE", "no error logged", "nothing thrown")]
    for cx, label, status, sub in nodes:
        T(s, cx - 0.25, 3.45, 3, 0.3, label, size=12, color=MUTED, font=LABEL, spc=2.5)
        rect(s, cx - 0.25, y - 0.25, 0.5, 0.5, fill=PAPER, line=INK, lw=1.5, shape=MSO_SHAPE.OVAL)
        T(s, cx - 0.25, y - 0.27, 0.5, 0.5, "✓", size=17, color=INK, font=HEAD, align="c", anchor="m")
        T(s, cx - 0.25, 4.9, 2.8, 0.4, status, size=19, font=MONO)
        T(s, cx - 0.25, 5.35, 2.8, 0.3, sub, size=13, color=MUTED)
    cx = 11.35
    T(s, cx - 1.5, 3.2, 3, 0.3, "CUSTOMER ACCESS", size=12, color=RED, font=LABEL, spc=2.5, align="c")
    mark(s, cx - 0.55, y - 0.55, 1.1, RED, glyph="✕", filled=True, on=WHITE, size=34)
    T(s, cx - 1.6, 4.95, 3.2, 1.0, "FREE", size=62, color=RED, font=DISPLAY, align="c")
    T(s, cx - 1.6, 5.98, 3.2, 0.3, "paid for Pro", size=14, color=RED, align="c")
    chrome(s, 2, False, "Simulated incident family payment_entitlement · the state in recorded run inc_c2128855e6 · "
                        "fictional data")
    notes(s, "The failure is invisible because every technical signal is green.",
          "What you just saw is a failure no dashboard catches. The customer paid, every system said success, and the "
          "customer still couldn't use what they paid for.",
          "Scenario family payment_entitlement (backend/integrationrescue/scenarios); the demo run inc_c2128855e6 "
          "starts "
          "in exactly this state.",
          "And that one failure doesn't stay in one place.",
          "All systems are simulated; the data is fictional. This family is one of five in the evaluation.",
          "Recording slide 1 (deck slide 2), 1:52–2:13.")


def s03(prs):
    s = slide(prs, dark=False)
    eyebrow(s, "THE CONSEQUENCE", MUTED)
    T(s, 0.75, 0.9, 8.4, 1.4, "One hidden failure travels through the company.", size=36, font=HEAD, ls=0.95)
    T(s, 0.75, 2.35, 7.5, 0.5, "Every team sees a different symptom. Nobody sees the cause.", size=20, color=MUTED,
      font=SERIF, italic=True)
    tag(s, 9.75, 0.95, "HYPOTHESIS", COBALT, size=11)
    T(s, 9.75, 1.38, 2.85, 0.6, "Pain pattern not yet validated by customer interviews.", size=11.5, color=MUTED,
      ls=1.05)
    pts = [(0.95, 5.55), (4.0, 4.7), (7.05, 3.85), (10.1, 3.0)]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:], strict=False):
        ln(s, x1, y1, x2, y2, color=RED, w=2)
    items = [("Customer", "Paid for Pro. Locked out.", RED),
             ("Support", "Hears it first. No dashboard shows a fault.", INK),
             ("Engineering", "Hours tracing billing, webhooks, code and access data.", INK),
             ("Finance", "Refunds, reconciliation, churn risk.", INK)]
    for i, ((x, y), (title, desc, c)) in enumerate(zip(pts, items, strict=True)):
        d = 0.34 if i == 0 else 0.26
        rect(s, x - d / 2, y - d / 2, d, d, fill=RED if i == 0 else PAPER, line=RED, lw=2, shape=MSO_SHAPE.OVAL)
        T(s, x + 0.3, y + 0.1, 2.6, 0.5, title, size=24, color=c, font=HEAD)
        T(s, x + 0.3, y + 0.6, 2.55, 0.7, desc, size=13.5, color=MUTED, ls=1.05)
    chrome(s, 3, False)
    notes(s, "The cost of one silent failure spreads across support, engineering and finance.",
          "This can hit any software company whose billing controls product access, especially small teams with no "
          "billing specialist. Support feels it first, then engineering, then finance through refunds. We're now "
          "interviewing SaaS teams to measure how often this happens and what it costs.",
          "Pain pattern is a hypothesis (competition/MARKET_ANALYSIS.md). No interviews, customers, quotes or loss "
          "figures are claimed.",
          "So why don't today's tools catch it?",
          "If asked for frequency or cost: not measured yet; that is what the interviews are for.",
          "Recording slide 2 (deck slide 3), 2:13–2:33.")


def s04(prs):
    s = slide(prs, dark=True)
    rect(s, 0, 0, SW, SH, fill=GRAPH)
    eyebrow(s, "THE MISSING LAYER", DDIM)
    T(s, 0.75, 0.9, 11, 0.7, "Most tools stop at the signal.", size=36, color=WHITE, font=HEAD)
    T(s, 0.75, 1.55, 11, 0.7, "The customer lives in the reality.", size=36, color=GREEN, font=HEAD)
    T(s, 3.4, 2.75, 3, 0.3, "SIGNAL", size=11, color=DDIM, font=LABEL, spc=3)
    T(s, 9.6, 2.75, 3, 0.3, "BUSINESS REALITY", size=11, color=DDIM, font=LABEL, spc=3, align="r")
    gap_x = 9.05
    ln(s, gap_x, 3.15, gap_x, 6.45, color=RED, w=2, dash=DASH.DASH)
    T(s, gap_x - 1.5, 6.5, 3.0, 0.3, "THE MISSING LAYER", size=11, color=RED, font=LABEL, spc=2.5, align="c")
    rows = [("API & synthetic monitoring", 5.1, "“202 Accepted”"), ("AI SRE tools", 6.35, "no alert fires"),
            ("Coding agents", 7.5, "tests pass")]
    for i, (name, stop, label) in enumerate(rows):
        y = 3.5 + i * 0.75
        T(s, 0.75, y - 0.2, 2.6, 0.4, name, size=16, color=DMUTED, font=HEAD, anchor="m")
        ln(s, 3.4, y, stop, y, color=DMUTED, w=2)
        rect(s, stop - 0.09, y - 0.09, 0.18, 0.18, fill=GRAPH, line=DMUTED, lw=2, shape=MSO_SHAPE.OVAL)
        T(s, stop + 0.22, y - 0.2, 2.6, 0.4, label, size=14, color=DMUTED, font=MONO, anchor="m")
    y = 5.75
    T(s, 0.75, y - 0.22, 2.6, 0.45, "IntegrationRescue", size=18, color=WHITE, font=HEAD, anchor="m")
    ln(s, 3.4, y, gap_x, y, color=COBALT, w=3.5)
    ln(s, gap_x, y, 11.55, y, color=GREEN, w=3.5)
    mark(s, 11.55, y - 0.27, 0.54, GREEN, filled=True, size=19)
    T(s, 9.3, y + 0.32, 3.3, 0.3, "business state VERIFIED", size=14, color=GREEN, font=LABEL, spc=0.5, align="r")
    T(s, 3.55, y + 0.32, 4, 0.3, "from a customer-visible symptom", size=12, color=DMUTED)
    chrome(s, 4, True, "Categories, not products (vendors' public descriptions, 31 Oct 2026) · no head-to-head "
                       "benchmark has been run")
    notes(s, "Existing categories stop at a technical signal; IntegrationRescue continues to the business state.",
          "Today's tools stop early. Monitoring sees a 202 and is happy. AI SRE tools start from an alert, and here "
          "none fires. Coding assistants can write a patch, but they judge success by tests passing, not by whether "
          "the "
          "customer actually got access.",
          "competition/COMPETITIVE_POSITIONING.md (category research 2026-10-31).",
          "So here is what we built.",
          "Given the right context, other tools may reach the same fix. This compares where categories typically stop, "
          "not the best possible configuration of any product.",
          "Recording slide 3 (deck slide 4), 2:33–2:53.")


def s05(prs):
    s = slide(prs, dark=False)
    eyebrow(s, "THE PRODUCT", COBALT)
    T(s, 0.75, 0.9, 3.1, 1.6, "Meet\nIntegration\nRescue.", size=36, font=HEAD, ls=0.92)
    # big screenshot bleeding off the right edge; sidebar cropped, banner kept (it states the demo is simulated)
    X0, Y0, W = 3.95, 0.95, SW - 3.95
    cl, cb = 0.153, 0.15
    _, _, H = pic(s, SHOTS / "04_incident_overview.png", X0, Y0, w=W, crop=(cl, 0, 0, cb))

    def at(ox, oy):  # screenshot pixel (2880x1800) -> slide inches
        return X0 + (ox / 2880 - cl) / (1 - cl) * W, Y0 + (oy / 1800) / (1 - cb) * H

    regions = [(1, (520, 950, 1850, 1800), COBALT), (2, (1895, 1035, 2830, 1800), RED),
               (3, (490, 360, 1565, 418), COBALT), (4, (2595, 122, 2830, 172), GREEN)]
    for n, (x1, y1, x2, y2), c in regions:
        ax, ay = at(x1, y1)
        bx, by = at(x2, min(y2, 1800 * (1 - cb)))
        rect(s, ax, ay, bx - ax, by - ay, line=c, lw=2.25, r=0.06)
        d = 0.4
        mx, my = {1: (ax + 1.55, ay - d / 2), 2: (ax - d / 2, ay - d / 2), 3: (bx + 0.1, (ay + by) / 2 - d / 2),
                  4: (ax - d - 0.08, (ay + by) / 2 - d / 2)}[n]
        mark(s, mx, my, d, c, glyph=str(n), filled=True, on=WHITE, size=13)
    legend = [(1, "Live AI investigation", "13 tool calls, each chosen by the model", COBALT),
              (2, "Root cause, reproduced", "re-created in a cloned world: FAIL before any fix", RED),
              (3, "Eight-phase pipeline", "only the verifier can end in VERIFIED", COBALT),
              (4, "Human gate", "awaiting approval: nothing ships without a person", GREEN)]
    for i, (n, t1, t2, c) in enumerate(legend):
        y = 3.0 + i * 0.9
        mark(s, 0.75, y + 0.02, 0.34, c, glyph=str(n), filled=True, on=WHITE, size=11)
        T(s, 1.25, y - 0.02, 2.55, 0.35, t1, size=15, font=HEAD)
        T(s, 1.25, y + 0.33, 2.55, 0.5, t2, size=11.5, color=MUTED, ls=1.0)
    chrome(s, 5, False, "Real screenshot · live Gemini run inc_2376f4f829 (13 model calls, later VERIFIED) · "
                        "simulated systems")
    notes(s, "A real product: the live agent investigating, reproducing and waiting for a human.",
          "IntegrationRescue is an AI agent that works like a careful engineer. It forms hypotheses, checks each "
          "system, "
          "reproduces the failure in a copy and proposes the smallest fix. It tests it, and asks a human to approve.",
          "Screenshot of live run inc_2376f4f829, gemini-3.1-flash-lite, 13 model calls, VERIFIED after approval "
          "(docs/TEST_HISTORY.md, docs/VERIFICATION_REPORT.md).",
          "Under the hood, there is a clear split between what the model decides and what code controls.",
          "The banner in the screenshot says it plainly: simulated services, fictional data, a human approves every "
          "repair.",
          "Recording slide 4 (deck slide 5), first half of 2:53–3:31.")


def s06(prs):
    s = slide(prs, dark=True)
    eyebrow(s, "HOW THE AGENT THINKS AND ACTS", DDIM)
    T(s, 0.75, 0.9, 12, 0.7, "The model decides. Code and a human control.", size=36, color=WHITE, font=HEAD)
    rect(s, 0.75, 1.88, 0.3, 0.14, fill=COBALT)
    T(s, 1.15, 1.78, 3, 0.35, "the model decides", size=13, color=DMUTED, anchor="m")
    rect(s, 3.35, 1.88, 0.3, 0.14, fill=WHITE)
    T(s, 3.75, 1.78, 4, 0.35, "deterministic code or a human controls", size=13, color=DMUTED, anchor="m")
    steps = [("Observe", "Chooses which system to query next: billing, webhooks, code, entitlements", COBALT),
             ("Reason", "Forms hypotheses and keeps the one the evidence supports", COBALT),
             ("Test", "Re-creates the failure in a cloned world; it must FAIL before any fix", WHITE),
             ("Repair", "Proposes the smallest patch: only tenants/*.json or sync/*.py", COBALT),
             ("Approve", "A person reviews the diff, the policy result and the tests", WHITE),
             ("Verify", "A read-only verifier derives the expected state from the billing ledger", WHITE)]
    cw, gap = 1.88, 0.11
    for i, (word, detail, c) in enumerate(steps):
        x = 0.75 + i * (cw + gap)
        T(s, x, 2.45, cw, 0.3, f"0{i + 1}", size=12, color=DDIM, font=MONO)
        T(s, x, 2.75, cw, 0.6, word, size=27, color=WHITE if c == WHITE else 0x9EA6FF, font=HEAD)
        rect(s, x, 3.5, cw, 0.12, fill=c)
        T(s, x, 3.8, cw - 0.1, 1.3, detail, size=12.5, color=DMUTED, ls=1.08)
    T(s, 0.75, 5.3, 4, 0.3, "FOUR HONEST ENDINGS", size=11, color=DDIM, font=LABEL, spc=3)
    x = tag(s, 0.75, 5.7, "VERIFIED", GREEN, filled=True, size=12, h=0.38)
    x = tag(s, x + 0.15, 5.7, "NO ACTION NEEDED", GREEN, size=12, h=0.38)
    x = tag(s, x + 0.15, 5.7, "DIAGNOSED", WHITE, size=12, h=0.38)
    x = tag(s, x + 0.15, 5.7, "INDETERMINATE", DMUTED, size=12, h=0.38, dash=DASH.DASH)
    T(s, x + 0.35, 5.7, 12.6 - x - 0.35, 0.38, "“Nothing to fix” and “cannot tell” are valid answers.", size=13,
      color=DMUTED, anchor="m", font=SERIF, italic=True)
    T(s, 0.75, 6.35, 11.85, 0.4, [[("Why an agent, not a script:  ", {"color": 0x9EA6FF, "font": HEAD}),
                                   ("8 to 23 model calls per incident in the live evaluation runs — the path is chosen "
                                    "by the model, not scripted.", {})]], size=13, color=DMUTED)
    chrome(s, 6, True)
    notes(s, "Six steps; the model owns observe / reason / repair, code and a human own test / approve / verify.",
          "Then a separate verifier, which the AI cannot influence, checks the business result: right plan, one "
          "charge, "
          "one grant. That's why it's an agent, not a script: it decides what to check next.",
          "Pipeline: Intake, Investigate, Reproduce, Patch & test, Approval, Promote, Verify "
          "(backend/integrationrescue/agent). Allow-list: security/policy.py. 8–23 model calls: TECHNICAL_EVIDENCE.md "
          "cost table (run 3 min 8, run 1 max 23).",
          "And here is one full run, recorded.",
          "NO ACTION NEEDED counts only if the verifier agrees. The rule-based baseline is not an LLM and is reported "
          "separately.",
          "Recording slide 5 (deck slide 6), second half of 2:53–3:31.")


def s07(prs):
    s = slide(prs, dark=True)
    eyebrow(s, "THE REAL DEMONSTRATION", DDIM)
    T(s, 0.75, 0.82, 12, 0.6, "One real run, from symptom to VERIFIED.", size=32, color=WHITE, font=HEAD)
    T(s, 0.75, 1.38, 12, 0.35, "Recorded 5 December 2026 on the public demo · live Gemini · 13 model calls · "
                              "incident inc_c2128855e6", size=13, color=DMUTED, font=MONO)
    frames = [("reproduced.png", px_crop(990, 380, 1470, 565), "01  PROBLEM", "root cause found and reproduced: FAIL",
               RED),
              ("reproduced.png", px_crop(250, 295, 960, 568), "02  AI INVESTIGATION", "the model chose 13 tool calls",
               COBALT),
              ("approval.png", px_crop(248, 290, 1000, 579), "03  HUMAN APPROVAL", "approved by the founder",
               WHITE),
              ("verification.png", px_crop(248, 290, 1472, 605), "04  VERIFIED",
               "five business-state checks pass", GREEN)]
    x0, w_row1, y1, h1 = 0.75, (11.85 - 0.25) / 2, 2.25, None
    for i, (f, crop, label, cap, c) in enumerate(frames[:2]):
        x = x0 + i * (w_row1 + 0.25)
        T(s, x, y1 - 0.42, w_row1, 0.3, [[(label, {"color": c, "font": LABEL, "spc": 2}),
                                          ("   " + cap, {"color": DMUTED})]], size=12)
        _, _, h1 = pic(s, FRAMES / f, x, y1, w=w_row1, crop=crop, border=c, bw=1.75)
    y2 = y1 + h1 + 0.62
    h2 = (11.85 - 0.25) / (752 / 289 + 1224 / 315)
    x = x0
    for f, crop, label, cap, c in frames[2:]:
        lw_ = h2 * (752 / 289 if c == WHITE else 1224 / 315)
        T(s, x, y2 - 0.42, lw_, 0.3, [[(label, {"color": c, "font": LABEL, "spc": 2}),
                                       ("   " + cap, {"color": DMUTED})]], size=12)
        _, w, _ = pic(s, FRAMES / f, x, y2, h=h2, crop=crop, border=c, bw=1.75 if c != GREEN else 2.5)
        x += w + 0.25
    chrome(s, 7, True, "▶  The full 1:52 recording is supplied separately · waits sped up 2×, cuts captioned · "
                       "fictional data")
    notes(s, "Real frames from the recorded live run: problem, investigation, human approval, VERIFIED.",
          "In the recorded pitch the demo plays first, so this slide is for the standalone deck: this is the run you "
          "saw, frame by frame.",
          "Frames cut from competition/video/take_2026-12-05T00-49-52/raw.webm; events.json records model_calls 13 and "
          "the founder's manual approval; edit.json records the 2× speed-up of waits.",
          "What makes this safe is the architecture.",
          "Not rerun for the deck. The video is supplied with the submission; the live demo can be tried by judges.",
          "Not in the recording: the demo video itself plays 0:00–1:52.")


def s08(prs):
    s = slide(prs, dark=False)
    eyebrow(s, "THE TECHNICAL ENGINE", MUTED)
    T(s, 0.75, 0.9, 12, 0.7, "The AI proposes. Code, a human and a verifier decide.", size=32, font=HEAD)
    # untrusted inputs
    T(s, 0.75, 2.1, 2.3, 0.3, "UNTRUSTED INPUT", size=11, color=RED, font=LABEL, spc=2.5)
    for i, t in enumerate(["Incident ticket", "Logs & API responses", "Repository files"]):
        y = 2.6 + i * 0.75
        rect(s, 0.75, y, 2.25, 0.55, line=HAIR2, lw=1.25, r=0.08, dash=DASH.DASH)
        T(s, 0.75, y, 2.25, 0.55, t, size=13.5, color=INK, align="c", anchor="m")
    ln(s, 3.05, 3.42, 3.45, 3.42, color=MUTED, w=1.5, arrow=True)
    # agent zone
    rect(s, 3.5, 1.95, 4.0, 3.2, fill=COBALT_T, line=COBALT, lw=1.25, r=0.12)
    T(s, 3.75, 2.1, 3.5, 0.3, "AGENT ZONE · the model decides", size=11, color=COBALT, font=LABEL, spc=1.5)
    agent = [("Live Gemini model", "hypotheses, next tool, patch idea"), ("Agent orchestrator",
                                                                         "state machine · phases · audit log"),
             ("Typed tools", "read-only · phase-gated")]
    for i, (a, b) in enumerate(agent):
        y = 2.5 + i * 0.85
        rect(s, 3.75, y, 3.5, 0.7, fill=WHITE, line=None, r=0.08)
        T(s, 3.95, y + 0.07, 3.2, 0.35, a, size=15, font=HEAD)
        T(s, 3.95, y + 0.39, 3.2, 0.3, b, size=11.5, color=MUTED)
    # trust boundary
    bx = 8.05
    ln(s, bx, 1.75, bx, 5.3, color=RED, w=2.5, dash=DASH.DASH)
    T(s, bx - 1.5, 5.35, 3.0, 0.3, "TRUST BOUNDARY", size=11, color=RED, font=LABEL, spc=2.5, align="c")
    ln(s, 7.25, 3.2, 8.6, 3.2, color=COBALT, w=2, arrow=True)
    T(s, 7.53, 2.88, 0.55, 0.3, "patch", size=11, color=COBALT, font=LABEL)
    # deterministic control column
    T(s, 8.6, 1.6, 4.0, 0.3, "DETERMINISTIC CONTROL", size=11, color=INK, font=LABEL, spc=2.5)
    ctl = [("Policy layer", "allow-list · schema · redaction", INK), ("Patch sandbox", "cloned world · tests · replay",
                                                                       INK),
           ("Approval gate", "a human, every time", INK), ("Independent verifier", "read-only · ledger-derived", GREEN)]
    for i, (a, b, c) in enumerate(ctl):
        y = 1.95 + i * 0.86
        rect(s, 8.6, y, 4.0, 0.68, fill=GREEN_T if c == GREEN else WHITE, line=c, lw=1.5 if c == GREEN else 1.0,
             r=0.08)
        T(s, 8.8, y + 0.05, 2.15, 0.6, a, size=15, color=0x0B7A55 if c == GREEN else INK, font=HEAD, anchor="m")
        T(s, 10.95, y + 0.05, 1.6, 0.6, b, size=11.5, color=MUTED, anchor="m")
        if i < 3:
            ln(s, 9.4, y + 0.68, 9.4, y + 0.86, color=INK, w=1.25, arrow=True)
    # simulated world
    rect(s, 3.5, 5.85, 9.1, 0.65, fill=INK, r=0.1)
    T(s, 3.75, 5.85, 8.7, 0.65, [[("SIMULATED WORLD   ", {"color": DMUTED, "font": LABEL, "spc": 2, "size": 11}),
                                  ("billing · webhooks · entitlements · logs", {"color": WHITE}),
                                  ("   SQLite · fictional data", {"color": DMUTED, "size": 11})]], size=15,
      anchor="m")
    ln(s, 5.5, 5.15, 5.5, 5.85, color=COBALT, w=1.75, arrow=True)
    T(s, 5.62, 5.4, 1.6, 0.3, "read-only", size=11, color=COBALT, font=LABEL)
    ln(s, 11.6, 5.2, 11.6, 5.85, color=0x0B7A55, w=1.75, arrow=True)
    T(s, 9.9, 5.4, 1.6, 0.3, "reads, never writes", size=11, color=0x0B7A55, font=LABEL, align="r")
    chrome(s, 8, False, "One container · FastAPI + React · Gemini today, model-agnostic adapter · real connectors "
                        "planned")
    notes(s, "Trust boundary: the model sits inside; policy, sandbox, human approval and the verifier sit outside.",
          "The model can investigate and propose. It cannot write to the world, skip the policy check, approve its "
          "own patch or mark its own work verified.",
          "docs/ARCHITECTURE.md, docs/SECURITY_MODEL.md, backend/integrationrescue/security/policy.py, "
          "backend/integrationrescue/verification.",
          "So does it actually work? Here are the numbers.",
          "Simulated systems only; real read-only connectors are planned. Sandbox is a cloned SQLite world, not "
          "hardened per-run isolation yet.",
          "Not in the recording (Q&A backup).")


def s09(prs):
    s = slide(prs, dark=True)
    eyebrow(s, "THE PROOF  ·  LIVE GEMINI EVALUATION", 0x9EA6FF)
    T(s, 0.6, 0.95, 6.6, 2.7, "31/31", size=178, color=WHITE, font=NUM)
    T(s, 0.75, 3.95, 6, 0.5, "correct diagnoses", size=26, color=WHITE, font=HEAD)
    T(s, 0.75, 4.5, 6.3, 0.7, "every scored live incident · 3 runs\n5 runs lost to model-service errors excluded",
      size=14, color=DMUTED, ls=1.1)
    # before / after bars
    rx = 7.35
    T(s, rx, 1.0, 5.3, 0.3, "EXPECTED OUTCOME · ONE TOOL-SCHEMA FIX", size=11, color=DDIM, font=LABEL, spc=2)
    for i, (lab, frac, val, c) in enumerate([("before", 4 / 14, "4/14", DDIM), ("after", 16 / 17, "16/17", WHITE)]):
        y = 1.48 + i * 0.55
        T(s, rx, y - 0.04, 0.8, 0.35, lab, size=12, color=DMUTED, font=MONO, anchor="m")
        rect(s, rx + 0.85, y + 0.04, 3.0, 0.22, fill=DHAIR)
        rect(s, rx + 0.85, y + 0.04, 3.0 * frac, 0.22, fill=c)
        T(s, rx + 4.0, y - 0.12, 1.3, 0.5, val, size=28, color=c if c == WHITE else DMUTED, font=NUM, anchor="m")
    ln(s, rx, 2.8, 12.6, 2.8, color=DHAIR, w=1)
    T(s, rx, 2.9, 1.8, 1.0, "11/11", size=60, color=GREEN, font=NUM)
    T(s, rx + 1.95, 3.08, 3.3, 0.7, "configuration & trust repairs VERIFIED", size=16, color=WHITE, font=HEAD,
      ls=1.0)
    T(s, rx + 1.95, 3.7, 3.3, 0.3, "runs 2–3, after the fix", size=12, color=DMUTED)
    ln(s, rx, 4.25, 12.6, 4.25, color=DHAIR, w=1)
    for j, label in enumerate(["false success\nclaims", "duplicate\ncharges"]):
        x = rx + j * 2.7
        T(s, x, 4.3, 0.6, 1.0, "0", size=60, color=WHITE, font=NUM)
        T(s, x + 0.65, 4.52, 2.0, 0.7, label, size=15, color=WHITE, font=HEAD, ls=1.0)
    T(s, rx, 5.25, 5.3, 0.3, "across all 72 recorded runs (36 live · 36 rule-based baseline)", size=11.5,
      color=DMUTED)
    # the limitation, given the same weight as a headline number
    rect(s, 0.75, 5.75, 11.85, 0.95, fill=RED_D, r=0.06)
    rect(s, 0.75, 5.75, 0.08, 0.95, fill=RED)
    T(s, 1.1, 5.72, 1.5, 1.0, "0/5", size=50, color=RED, font=NUM, anchor="m")
    T(s, 2.6, 5.85, 9.8, 0.4, "code repairs succeeded — not reliable yet.", size=19, color=WHITE, font=HEAD)
    T(s, 2.6, 6.27, 9.8, 0.35, "Live code repair (schema drift): 0/5 scored across runs 1–2. Disclosed, not hidden.",
      size=12.5, color=DMUTED)
    chrome(s, 9, True, "gemini-3.1-flash-lite, free tier · 31 Oct – 1 Nov 2026 · synthetic incidents, small samples · "
                       "not production performance")
    notes(s, "Measured results, with the failure shown as prominently as the wins.",
          "We measure this. In live tests with Google Gemini, the agent diagnosed all 31 scored incidents correctly. "
          "After one fix to our tools, it reached the right outcome in 16 of 17, and all 11 configuration and trust "
          "repairs were verified. Zero false success claims, zero double charges. Code repairs are not reliable yet: "
          "zero of five. We publish that too.",
          "competition/TECHNICAL_EVIDENCE.md (live table: run 1 4/14, runs 2+3 16/17, all live 31/31); "
          "docs/LIMITATIONS.md (11/11 = 8 mapping + 3 signing-key; 0 and 0 across 72 runs); evidence/eval/*.json. "
          "One standalone code-repair run reached VERIFIED (inc_f30a3b491b) but is not counted.",
          "Safety is not a prompt; it is enforced in code.",
          "Small samples on synthetic incidents; 5 live runs lost to 429/503 model-service errors were excluded and "
          "are "
          "reported as infrastructure errors. Not production performance.",
          "Recording slide 6 (deck slide 9), 3:31–3:59.")


def s10(prs):
    s = slide(prs, dark=False)
    eyebrow(s, "WHY IT CAN BE TRUSTED", MUTED)
    T(s, 0.75, 0.9, 5.6, 3.0, [[("The AI cannot approve its own ", {}), ("success.", {"color": RED})]], size=46,
      font=DISPLAY, ls=0.95)
    parties = [("AI", "Agent", "proposes a patch", COBALT), ("HUMAN", "Human", "approves or rejects", INK),
               ("✓", "Verifier", "proves the business state", GREEN)]
    for i, (glyph, name, role, c) in enumerate(parties):
        cx = 7.4 + i * 2.15
        rect(s, cx - 0.62, 1.15, 1.24, 1.24, fill=PAPER, line=c, lw=2.5, shape=MSO_SHAPE.OVAL)
        T(s, cx - 0.62, 1.15, 1.24, 1.24, glyph, size=24 if glyph == "✓" else 15, color=c, font=HEAD, align="c",
          anchor="m", spc=1 if glyph != "✓" else None)
        T(s, cx - 1.0, 2.55, 2.0, 0.4, name, size=19, color=c if c != INK else INK, font=HEAD, align="c")
        T(s, cx - 1.0, 2.95, 2.0, 0.5, role, size=12, color=MUTED, align="c")
        if i < 2:
            bx = cx + 1.075
            ln(s, bx, 1.0, bx, 3.4, color=RED, w=1.75, dash=DASH.DASH)
            ln(s, cx + 0.7, 1.77, cx + 1.45, 1.77, color=MUTED, w=1.5, arrow=True)
    T(s, 6.6, 3.6, 6.0, 0.4, "Three separate parties. No path lets the model mark its own work VERIFIED.", size=13,
      color=MUTED, align="c")
    ln(s, 0.75, 4.3, 12.6, 4.3, color=HAIR, w=1)
    rect(s, 0.75, 4.6, 0.07, 1.95, fill=RED)
    T(s, 1.05, 4.55, 6.5, 0.3, "LESSON FROM A LIVE TEST", size=11, color=RED, font=LABEL, spc=2.5)
    T(s, 1.05, 4.9, 6.6, 0.9, "The model trusted a webhook signing key that billing had never announced.", size=20,
      font=HEAD, ls=1.0)
    T(s, 1.05, 5.65, 6.6, 0.6, "We didn't patch the prompt. A deterministic check now rejects that change, whatever "
                              "the model says, and a regression test keeps it that way.", size=13, color=MUTED, ls=1.05)
    T(s, 1.05, 6.28, 6.6, 0.3, "tests/integration/test_delivery_families.py", size=11.5, color=COBALT, font=MONO)
    T(s, 8.4, 4.55, 4.2, 0.3, "ALSO CHECKED ON EVERY CI BUILD", size=11, color=INK, font=LABEL, spc=2)
    for i, t in enumerate(["Prompt injection in tickets", "Path traversal in patches", "Edits to tests rejected",
                           "Model outage never VERIFIED"]):
        y = 4.98 + i * 0.4
        T(s, 8.4, y, 0.3, 0.32, "✓", size=14, color=GREEN, font=HEAD, anchor="m")
        T(s, 8.75, y, 3.9, 0.32, t, size=14, anchor="m")
    chrome(s, 10, False, "Source: docs/SECURITY_MODEL.md · TECHNICAL_EVIDENCE.md · prototype controls, not production "
                         "security")
    notes(s, "Separation of duties: the agent proposes, a human approves, an independent verifier proves.",
          "Safety lives in code, not in the prompt. In one test, the AI trusted a security key it should have checked. "
          "We didn't just change the prompt. We made the system refuse that change, whatever the model says. Every "
          "repair needs human approval, and only the independent check can say verified.",
          "TECHNICAL_EVIDENCE.md safety table: forged signing key rejected "
          "(tests/integration/test_delivery_families.py, "
          "added after live run 3 showed the model skipping the check); prompt injection "
          "(tests/adversarial/test_trust_boundaries.py); model outage never VERIFIED (test_provider_failures.py).",
          "So what is actually different about this approach?",
          "Prototype controls on a simulated environment; not a security certification.",
          "Recording slide 7 (deck slide 10), 3:59–4:22.")


def s11(prs):
    s = slide(prs, dark=True)
    eyebrow(s, "THE DIFFERENCE", DDIM)
    T(s, 0.75, 0.9, 12, 0.7, "Tests passing is a signal.", size=36, color=WHITE, font=HEAD)
    T(s, 0.75, 1.55, 12, 0.7, "A verified customer is the outcome.", size=36, color=GREEN, font=HEAD)

    def track(y, label, words, lc, wc):
        T(s, 0.75, y - 0.62, 6, 0.3, label, size=11, color=lc, font=LABEL, spc=3)
        x = 0.75
        for i, (word, w) in enumerate(words):
            T(s, x, y - 0.3, w, 0.6, word, size=26, color=wc, font=HEAD, anchor="m")
            x += w
            if i < len(words) - 1:
                ln(s, x + 0.1, y, x + 0.6, y, color=wc, w=1.5, arrow=True)
                x += 0.8
        return x

    x = track(3.55, "A TYPICAL FIX WORKFLOW", [("Patch", 1.05), ("Tests pass", 1.75), ("Done.", 1.05)], DDIM, DMUTED)
    ln(s, x + 0.15, 3.55, 8.55, 3.55, color=DDIM, w=1.5, dash=DASH.DASH)
    mark(s, 8.65, 3.27, 0.56, RED, glyph="?", size=19)
    T(s, 9.4, 3.25, 3.2, 0.6, "Is the customer on Pro?", size=17, color=RED, font=HEAD, anchor="m")
    x = track(5.25, "INTEGRATIONRESCUE", [("Patch", 1.05), ("Tests pass", 1.75), ("Human approval", 2.95)], GREEN,
              WHITE)
    rect(s, 9.05, 4.88, 3.55, 0.74, fill=GREEN, r=0.37)
    ln(s, x + 0.1, 5.25, 8.95, 5.25, color=WHITE, w=1.5, arrow=True)
    T(s, 9.05, 4.88, 3.55, 0.74, "✓  Business state VERIFIED", size=18, color=INK, font=HEAD, align="c", anchor="m")
    T(s, 0.75, 6.25, 11.85, 0.4, "A comparison of workflows, not products. Any team can add these checks; "
                                "IntegrationRescue makes them the default and the only route to VERIFIED.", size=12,
      color=DMUTED)
    chrome(s, 11, True)
    notes(s, "The finish line moves from tests passing to a verified business state.",
          "Our advantage is verified outcomes. Every incident becomes a test case with hidden ground truth, so we can "
          "prove reliability, and that library could grow with every pilot. And we're model-agnostic.",
          "Exists today: cross-system business-state checks, independent verifier + policy layer, 5 incident families "
          "with hidden ground truth, a fails-before / passes-after regression test per repair "
          "(COMPETITIVE_POSITIONING.md). The compounding data advantage is a HYPOTHESIS.",
          "How could this become a business?",
          "We do not claim other tools cannot do this; we claim it is our default and the only path to VERIFIED.",
          "Recording slide 8 (deck slide 11), 4:22–4:36.")


def s12(prs):
    s = slide(prs, dark=False)
    eyebrow(s, "HOW IT COULD BECOME A BUSINESS", MUTED)
    tag(s, 9.95, 0.5, "HYPOTHESIS · UNTESTED", COBALT, size=11)
    T(s, 0.75, 0.9, 12, 0.7, "Pay for proven outcomes, not AI guesses.", size=36, font=HEAD)
    T(s, 0.75, 2.05, 4.7, 0.9, "Platform access", size=44, font=HEAD)
    T(s, 0.75, 2.98, 4.6, 0.4, "monthly, per connected integration", size=15, color=MUTED)
    T(s, 5.35, 1.95, 0.9, 1.0, "+", size=60, color=HAIR2, font=LIGHT, align="c")
    mark(s, 6.4, 2.22, 0.62, GREEN, filled=True, on=WHITE, size=19)
    T(s, 7.15, 2.05, 5.6, 0.9, "Fee per verified fix", size=44, color=0x0B7A55, font=HEAD)
    T(s, 7.15, 2.98, 5.5, 0.4, "charged only when the independent verifier passes", size=15, color=MUTED)
    T(s, 0.75, 3.75, 11.8, 0.5, [[("Nothing for a guess: ", {"font": HEAD}),
                                 ("no fee for DIAGNOSED or INDETERMINATE outcomes.", {})]], size=19)
    rect(s, 0.75, 4.85, 11.85, 1.65, fill=WHITE, line=HAIR, lw=1, r=0.08)
    T(s, 1.05, 5.0, 8, 0.3, "MEASURED COST INPUT · LIVE GEMINI RUN 2", size=11, color=COBALT, font=LABEL, spc=2)
    cost = [("14.2", "model calls per\ninvestigation (mean)"), ("~47k / ~0.9k", "input / output\ntokens"),
            ("$0", "free tier · paid-tier\ncost not yet measured")]
    for i, (num, lab) in enumerate(cost):
        x = 1.05 + i * 3.95
        T(s, x, 5.3, 2.4, 1.0, num, size=44, color=INK, font=NUM, anchor="m")
        T(s, x + (1.45 if i != 1 else 2.6), 5.42, 2.2, 0.8, lab, size=12, color=MUTED, ls=1.05, anchor="m")
    chrome(s, 12, False, "No customers, pilots or revenue · willingness to pay untested · source: "
                         "PRICING_AND_UNIT_ECONOMICS.md")
    notes(s, "A business model aligned with the product's promise: revenue tied to verified outcomes. Hypothesis.",
          "We plan to charge for outcomes: a platform fee, plus a fee per verified fix, and nothing for a guess. That "
          "pricing is a hypothesis we'll test with design partners.",
          "PRICING_AND_UNIT_ECONOMICS.md; cost inputs from TECHNICAL_EVIDENCE.md live run 2 cost table (14.2 model "
          "calls, 46,805 / 883 tokens per incident, $0 free tier; paid-tier cost not measured).",
          "And where do we start selling?",
          "No prices are quoted because none are validated. Enterprise licensing (verifier in the customer's cloud) is "
          "a later option.",
          "Recording slide 9 (deck slide 12), 4:36–4:51.")


def s13(prs):
    s = slide(prs, dark=True)
    cx, cy = 2.45, 4.35
    for r, line_c, fill in ((3.75, DHAIR, None), (2.55, DDIM, None), (1.35, COBALT, COBALT_D)):
        rect(s, cx - r, cy - r, 2 * r, 2 * r, fill=fill, line=line_c, lw=1.5, shape=MSO_SHAPE.OVAL)
    T(s, cx - 1.2, cy - 0.45, 2.4, 0.5, "EGYPT + UK", size=20, color=WHITE, font=HEAD, align="c")
    T(s, cx - 1.2, cy + 0.05, 2.4, 0.3, "founder access · first", size=11.5, color=0x9EA6FF, align="c")
    T(s, cx - 1.2, cy - 2.25, 2.4, 0.4, "UAE", size=18, color=WHITE, font=HEAD, align="c")
    T(s, cx - 1.4, cy - 1.85, 2.8, 0.3, "championship ecosystem · next", size=11, color=DMUTED, align="c")
    T(s, cx - 1.2, cy - 3.45, 2.4, 0.4, "GLOBAL", size=16, color=DMUTED, font=HEAD, align="c")
    T(s, cx - 1.5, cy - 3.08, 3.0, 0.3, "connectors follow platforms", size=11, color=DDIM, align="c")
    eyebrow(s, "CUSTOMER ENTRY", DDIM, x=6.7)
    T(s, 6.7, 0.9, 5.9, 1.3, "Start where we have access. Expand on evidence.", size=32, color=WHITE, font=HEAD,
      ls=0.95)
    steps = [("Interview", "SaaS teams with paid-plan access"),
             ("Design partner", "real workflow, test-mode data"),
             ("Controlled pilot", "read-only connectors, human approval"),
             ("Evidence", "verified fixes, time saved, measured"),
             ("Commercial rollout", "only after the evidence")]
    y0 = 2.65
    ln(s, 6.88, y0 + 0.2, 6.88, y0 + 4 * 0.75 + 0.2, color=DHAIR, w=1.5)
    for i, (a, b) in enumerate(steps):
        y = y0 + i * 0.75
        first = i == 0
        rect(s, 6.76, y + 0.08, 0.24, 0.24, fill=COBALT if first else INK, line=COBALT if first else DDIM, lw=1.5,
             shape=MSO_SHAPE.OVAL)
        T(s, 7.2, y - 0.03, 2.6, 0.45, a, size=19, color=WHITE if first else DMUTED, font=HEAD, anchor="m")
        T(s, 9.75, y - 0.03, 2.9, 0.45, b, size=12, color=DMUTED if first else DDIM, anchor="m")
    T(s, 7.2, 6.3, 5.4, 0.5, "All steps are planned; none has started. Based in Egypt. No UAE presence, customers or "
                            "market size are claimed.", size=11.5, color=DMUTED, ls=1.05)
    chrome(s, 13, True, "Source: GO_TO_MARKET.md · MARKET_ANALYSIS.md")
    notes(s, "Beachhead where the founder has access (Egypt, UK), UAE as the championship-enabled expansion, product "
             "global by nature.",
          "I'm based in Egypt, so we start interviews and pilots there and in the UK, through my own network. This "
          "championship opens the UAE ecosystem as an expansion market. The product itself is global: connectors "
          "follow billing platforms, not borders.",
          "GO_TO_MARKET.md, MARKET_ANALYSIS.md. No market-size figures are used anywhere in the deck.",
          "Here is where the product stands today.",
          "Nothing in this sequence has started; the interview script and target profile exist "
          "(CUSTOMER_INTERVIEW_SCRIPT.md, INTERVIEW_TARGET_PROFILE.md).",
          "Recording slide 10 (deck slide 13), 4:51–5:09.")


def s14(prs):
    s = slide(prs, dark=False)
    eyebrow(s, "WHAT WE HAVE BUILT, AND WHAT COMES NEXT", MUTED)
    T(s, 0.75, 0.9, 12, 0.7, "Built and running today. Then the hard parts.", size=36, font=HEAD)
    segs = [(0.75, 6.55, "BUILT", "demonstrated · public repo and demo", 0x0B7A55, "solid"),
            (6.8, 9.6, "NEXT", "planned", COBALT, "line"), (9.85, 12.6, "FUTURE", "planned, later", MUTED, "dash")]
    y = 2.6
    for x1, x2, lab, sub, c, style in segs:
        T(s, x1, y - 0.62, x2 - x1, 0.35, [[(lab, {"font": LABEL, "spc": 3, "color": c, "size": 14}),
                                            ("   " + sub, {"color": MUTED, "size": 11.5})]], size=12)
        if style == "solid":
            rect(s, x1, y, x2 - x1, 0.18, fill=INK)
        else:
            rect(s, x1, y, x2 - x1, 0.18, line=c, lw=1.5, dash=DASH.DASH if style == "dash" else None)
    built = ["Working live Gemini prototype", "Public demo, judge access", "Safety gates: policy, sandbox, human "
             "approval", "Independent business-state verifier", "CI and evaluation suite, results published"]
    nxt = ["Customer discovery", "Stronger code repairs", "Read-only billing connectors"]
    fut = ["Hardened production isolation", "Broader integrations", "Multimodal investigation"]
    for i, t in enumerate(built):
        yy = 3.15 + i * 0.6
        mark(s, 0.75, yy, 0.36, GREEN, filled=True, on=WHITE, size=12)
        T(s, 1.3, yy - 0.04, 5.2, 0.44, t, size=17, anchor="m")
    for items, x, c, dash in ((nxt, 6.8, COBALT, None), (fut, 9.85, MUTED, DASH.DASH)):
        for i, t in enumerate(items):
            yy = 3.15 + i * 0.6
            rect(s, x, yy + 0.06, 0.24, 0.24, line=c, lw=1.5, shape=MSO_SHAPE.OVAL, dash=dash)
            T(s, x + 0.4, yy - 0.04, 2.4, 0.44, t, size=15, color=INK if c == COBALT else MUTED, anchor="m")
    T(s, 0.75, 6.3, 11.8, 0.35, "No dates: milestones follow design-partner evidence, not a calendar.", size=13,
      color=MUTED, font=SERIF, italic=True)
    chrome(s, 14, False, "Source: docs/NEXT_ACTIONS.md · docs/LIMITATIONS.md")
    notes(s, "Maturity at a glance: solid = built and demonstrated, outlined = next, dashed = later.",
          "Today it's a working prototype on simulated systems with fictional data. Next come real read-only "
          "connectors, design-partner pilots, and stronger isolation for customer code.",
          "Built items are in the public repo and demo (docs/PROJECT_STATUS.md, CI on GitHub). Next/future: "
          "docs/NEXT_ACTIONS.md, docs/LIMITATIONS.md.",
          "Let me close with why this matters.",
          "Code repair is in NEXT because it is not reliable yet (0/5). No timeline is promised.",
          "Recording slide 11 (deck slide 14), 5:09–5:20.")


def s15(prs):
    s = slide(prs, dark=True)
    T(s, 0.7, 0.55, 12.2, 2.9, "GREEN DOESN'T\nMEAN DONE.", size=86, color=WHITE, font=DISPLAY, ls=0.88)
    T(s, 0.75, 3.5, 9, 0.9, "PROVE THE OUTCOME.", size=50, color=GREEN, font=DISPLAY)
    ln(s, 0.78, 4.65, 9.6, 4.65, color=DHAIR, w=1)
    T(s, 0.78, 4.9, 8.6, 0.8, "We're looking for B2B SaaS design partners to test the workflow on fictional or "
                              "test-mode data.", size=18, color=WHITE, ls=1.1)
    T(s, 0.78, 5.85, 6, 0.5, [[("Integration", {"color": WHITE}), ("Rescue", {"color": GREEN})]], size=24,
      font=HEAD)
    T(s, 0.78, 6.38, 8.6, 0.35, "Ahmad Essam Abdelaziz · founder · AI student, AAST · AI-agent developer · Egypt",
      size=12, color=DMUTED)
    rect(s, 10.35, 4.25, 2.25, 2.25, fill=WHITE, r=0.12)
    pic(s, QR, 10.47, 4.37, w=2.01, h=2.01)
    T(s, 8.4, 6.6, 4.2, 0.3, URL, size=12, color=WHITE, font=MONO, align="r")
    T(s, 10.35, 3.85, 2.25, 0.3, "TRY THE LIVE DEMO", size=11, color=GREEN, font=LABEL, spc=2.5, align="c")
    chrome(s, 15, True, "Simulated systems · fictional data · judge access code supplied with the submission")
    notes(s, "The closing frame: green signals are not the outcome; prove it.",
          "I'm Ahmad Essam Abdelaziz, an artificial-intelligence student at AAST and an AI-agent developer. I built "
          "this because agents are only useful when their results can be trusted. We're looking for design partners: "
          "SaaS engineering teams willing to test the workflow on fictional or test-mode data. Judges can try the live "
          "demo at the link on screen. When software breaks between systems, IntegrationRescue fixes it, and proves "
          "it. Thank you.",
          "QR code decodes to https://integrationrescue-demo.onrender.com (checked from the rendered slide). No photo "
          "or "
          "email is shown because none has been supplied; the slide is complete without them.",
          "End.",
          "Open the live demo on the day of recording so the 'try the live demo' line is true.",
          "Recording slide 12 (deck slide 15), 5:20–5:52.")


def main() -> None:
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(SW), Inches(SH)
    for build in (s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13, s14, s15):
        build(prs)
    assert len(prs.slides) == TOTAL
    prs.save(str(OUT))
    print(f"wrote {OUT.relative_to(ROOT)} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
