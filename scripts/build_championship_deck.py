"""Build the 15-slide championship deck (editable PowerPoint: native text, shapes, connectors; screenshots as images).

    python scripts/build_championship_deck.py

Output: competition/IntegrationRescue_Championship_Final_15_Slides.pptx
Inputs: real product screenshots (competition/screenshots, live Gemini run inc_2376f4f829), frames from the recorded
submission demo (competition/assets/demo_frames, live Gemini run inc_c2128855e6) and the QR code
(competition/assets/qr_demo.png, generated and decoded locally). Every number on a slide comes from
competition/TECHNICAL_EVIDENCE.md or the demo's events.json; each slide's speaker notes name the source.

Design concept "Reported vs. Proven": grey checks are what systems report; emerald is reserved for what the independent
verifier proves; cyan marks the AI's own investigation; amber marks limitations and hypotheses.
Fonts: Segoe UI (text), Bahnschrift (numbers, labels), Cascadia Mono (technical identifiers), all shipped with Windows.
"""

from __future__ import annotations

import json
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
COMP = ROOT / "competition"
SHOTS = COMP / "screenshots"
FRAMES = COMP / "assets" / "demo_frames"
QR = COMP / "assets" / "qr_demo.png"
OUT = COMP / "IntegrationRescue_Championship_Final_15_Slides.pptx"
DATA = json.loads((COMP / "deck_data.json").read_text("utf-8"))
URL = "integrationrescue-demo.onrender.com"
REPO = "github.com/Ahmad-Joker/integrationrescue-ai"
TOTAL = 15

# ---- palette (semantic: grey = reported, cyan = AI investigation, emerald = independently verified, amber = limits)
BG, BG2, SURF, SURF2 = 0x070B14, 0x0A101C, 0x101827, 0x152034
LINE, LINE2 = 0x223049, 0x2E3F5E
TXT, SOFT, MUTED, DIM = 0xEEF3FA, 0xC4CFDF, 0x8D9DB6, 0x5B6B86
CYAN, EMER, AMBER, CORAL = 0x22D3EE, 0x12D69E, 0xF5B544, 0xFF5F6D
HEAD, BODY, LIGHT, SEMI = "Segoe UI Semibold", "Segoe UI", "Segoe UI Light", "Segoe UI Semilight"
NUM, LABEL, MONO = "Bahnschrift SemiBold", "Bahnschrift", "Cascadia Mono"


def rgb(c: int) -> RGBColor:
    return RGBColor((c >> 16) & 255, (c >> 8) & 255, c & 255)


def _alpha(fill_parent, alpha: float) -> None:
    clr = fill_parent.find(".//" + qn("a:srgbClr"))
    if clr is not None:
        a = etree.SubElement(clr, qn("a:alpha"))
        a.set("val", str(int(alpha * 100000)))


def box(s, x, y, w, h, fill=None, line=None, lw=1.0, r=None, alpha=None, dash=None, shape=None):
    kind = shape or (MSO_SHAPE.ROUNDED_RECTANGLE if r else MSO_SHAPE.RECTANGLE)
    sp = s.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if r and kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        sp.adjustments[0] = min(0.5, r / min(w, h))
    if fill is None:
        sp.fill.background()
    else:
        sp.fill.solid()
        sp.fill.fore_color.rgb = rgb(fill)
        if alpha is not None:
            _alpha(sp._element.spPr, alpha)
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = rgb(line)
        sp.line.width = Pt(lw)
        if dash:
            sp.line.dash_style = dash
    sp.shadow.inherit = False
    sp.text_frame.text = ""
    return sp


def glow(s, x, y, w, h, color, alpha=0.18):
    """Soft radial light (used sparingly): an ellipse with a centre-to-edge transparent gradient."""
    sp = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(w), Inches(h))
    sp.line.fill.background()
    sp.shadow.inherit = False
    spPr = sp._element.spPr
    for tag in ("a:solidFill", "a:noFill", "a:gradFill"):
        for el in spPr.findall(qn(tag)):
            spPr.remove(el)
    hexc = f"{color:06X}"
    grad = etree.fromstring(
        f'<a:gradFill xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" rotWithShape="1"><a:gsLst>'
        f'<a:gs pos="0"><a:srgbClr val="{hexc}"><a:alpha val="{int(alpha * 100000)}"/></a:srgbClr></a:gs>'
        f'<a:gs pos="100000"><a:srgbClr val="{hexc}"><a:alpha val="0"/></a:srgbClr></a:gs></a:gsLst>'
        f'<a:path path="circle"><a:fillToRect l="50000" t="50000" r="50000" b="50000"/></a:path></a:gradFill>')
    spPr.insert(1, grad)
    return sp


def T(s, x, y, w, h, content, size=14, color=TXT, font=BODY, align="l", anchor="t", spc=None, ls=None, after=0,
      bold=False):
    """Text box. content: str (\\n = new paragraph) or list of paragraphs; a paragraph is a str or a list of runs;
    a run is a str or (str, {"color", "font", "size", "bold", "spc"})."""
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
            f.bold = st.get("bold", bold)
            f.color.rgb = rgb(st.get("color", color))
            sp_ = st.get("spc", spc)
            if sp_:
                r._r.get_or_add_rPr().set("spc", str(int(sp_ * 100)))
    return tb


def line(s, x1, y1, x2, y2, color=LINE2, w=1.25, dash=None, arrow=False, alpha=None):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color)
    c.line.width = Pt(w)
    if dash:
        c.line.dash_style = dash
    ln = c.line._get_or_add_ln()
    if alpha is not None:
        _alpha(ln, alpha)
    if arrow:
        tail = etree.SubElement(ln, qn("a:tailEnd"))
        tail.set("type", "triangle")
        tail.set("w", "med")
        tail.set("len", "med")
    return c


def chip(s, x, y, label, color, size=9, filled=False, h=0.26):
    w = 0.22 + len(label) * size * 0.0102
    box(s, x, y, w, h, fill=color if filled else None, line=color, lw=0.9, r=h / 2)
    T(s, x, y, w, h, label, size=size, color=BG if filled else color, font=LABEL, align="c", anchor="m", spc=1.2)
    return x + w


def pic(s, path, x, y, w=None, h=None, crop=(0, 0, 0, 0), border=LINE2, bw=0.75):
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
    if border:
        box(s, x, y, w, h, line=border, lw=bw)
    return p, w, h


def eyebrow(s, text, x=0.7, y=0.55, color=CYAN):
    T(s, x, y, 9, 0.3, text, size=11.5, color=color, font=LABEL, spc=3)


def title(s, text, x=0.7, y=0.85, w=11.9, size=34, color=TXT):
    T(s, x, y, w, 1.3, text, size=size, color=color, font=HEAD, ls=1.0)


def footer(s, n, note="Working prototype · simulated systems · fictional data"):
    T(s, 0.7, 7.08, 4, 0.25, [[("Integration", {"color": SOFT}), ("Rescue", {"color": EMER})]], size=9, font=HEAD)
    T(s, 4.2, 7.08, 4.93, 0.25, note, size=8.5, color=DIM, align="c", font=LABEL, spc=0.5)
    T(s, 11.63, 7.08, 1.0, 0.25, f"{n:02d} / {TOTAL}", size=9, color=DIM, align="r", font=LABEL, spc=1)


def background(s, accent=None):
    box(s, 0, 0, 13.333, 7.5, fill=BG)
    if accent:
        glow(s, *accent)


def notes(s, main, say, evidence, transition, qa, pitch):
    s.notes_slide.notes_text_frame.text = (
        f"MAIN IDEA: {main}\n\nSAY: {say}\n\nEVIDENCE: {evidence}\n\nTRANSITION: {transition}\n\n"
        f"JUDGE QUESTIONS / LIMITS: {qa}\n\nSIX-MINUTE PITCH: {pitch}")


def check(s, x, y, d, color, mark="✓", fill=None, size=None):
    box(s, x, y, d, d, fill=fill, line=color, lw=1.25, shape=MSO_SHAPE.OVAL)
    T(s, x, y - 0.01, d, d, mark, size=size or d * 30, color=BG if fill else color, font=HEAD, align="c", anchor="m")


# ======================================================================================================== slides
def s01(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    background(s, (6.4, -2.2, 9.5, 9.5, EMER, 0.10))
    glow(s, -3.5, 3.6, 8, 8, CYAN, 0.07)
    eyebrow(s, "DUBAI CREATE AI AGENTS CHAMPIONSHIP  ·  2026–27", y=0.75)
    T(s, 0.7, 1.25, 7.5, 1.2, [[("Integration", {"color": TXT}), ("Rescue", {"color": EMER})]], size=60, font=HEAD)
    T(s, 0.72, 2.55, 6.5, 1.6, "The AI agent that fixes broken integrations — and proves the outcome.", size=27,
      color=SOFT, font=LIGHT, ls=1.05)
    T(s, 0.72, 4.15, 6.2, 0.8, "It doesn't just fix the error. It proves the customer got what they paid for.",
      size=15, color=MUTED, font=BODY, ls=1.1)
    # motif: what systems report (grey) vs what the verifier proves (emerald)
    x0, y0 = 8.05, 1.35
    box(s, x0, y0, 4.55, 2.55, fill=SURF, line=LINE, r=0.12)
    T(s, x0 + 0.3, y0 + 0.22, 4, 0.3, "SYSTEMS REPORT", size=10, color=MUTED, font=LABEL, spc=2.5)
    for i, (k, v) in enumerate([("Billing", "Charge succeeded"), ("Webhook", "202 Accepted"),
                                ("Sync service", "No error logged")]):
        yy = y0 + 0.65 + i * 0.6
        check(s, x0 + 0.3, yy + 0.02, 0.34, MUTED)
        T(s, x0 + 0.8, yy - 0.02, 1.4, 0.4, k, size=12, color=MUTED, font=BODY, anchor="m")
        T(s, x0 + 2.15, yy - 0.02, 2.2, 0.4, v, size=12, color=SOFT, font=SEMI, anchor="m")
    line(s, x0 + 2.27, y0 + 2.6, x0 + 2.27, y0 + 3.1, color=LINE2, w=1.5, arrow=True)
    box(s, x0, y0 + 3.2, 4.55, 1.45, fill=0x0B2A24, line=EMER, lw=1.5, r=0.12)
    T(s, x0 + 0.3, y0 + 3.38, 4, 0.3, "INTEGRATIONRESCUE PROVES", size=10, color=EMER, font=LABEL, spc=2.5)
    check(s, x0 + 0.3, y0 + 3.8, 0.55, EMER, fill=EMER, size=19)
    T(s, x0 + 1.05, y0 + 3.72, 3.4, 0.4, "Customer is on Pro", size=17, color=TXT, font=HEAD)
    T(s, x0 + 1.05, y0 + 4.1, 3.4, 0.4, "right plan · one charge · one grant", size=11.5, color=SOFT, font=BODY)
    # founder + product
    line(s, 0.72, 5.75, 6.9, 5.75, color=LINE, w=0.75)
    T(s, 0.72, 5.95, 6.5, 0.4, DATA["founder"]["name"], size=15, color=TXT, font=HEAD)
    T(s, 0.72, 6.33, 6.6, 0.6, "Founder · BSc Artificial Intelligence student, AAST (2027) · AI-agent and software "
                               "developer · based in Egypt", size=10.5, color=MUTED, ls=1.1)
    T(s, 8.05, 6.05, 4.55, 0.3, URL, size=12, color=CYAN, font=LABEL, align="r", spc=0.5)
    T(s, 8.05, 6.38, 4.55, 0.3, "Working prototype · simulated systems · fictional data", size=9.5, color=DIM,
      align="r", font=LABEL)
    notes(s, "Open with the contrast that defines the company: systems report success; IntegrationRescue proves the "
             "business outcome.",
          "IntegrationRescue is an AI agent that fixes broken software integrations and then proves, independently, "
          "that the customer actually got what they paid for.",
          "Product: working prototype at https://integrationrescue-demo.onrender.com (verified 15/15 deterministic and "
          "15/15 live Gemini on 2026-12-05, docs/JUDGE_ACCESS.md). Founder facts: deck_data.json.",
          "Let me show you the failure this is built for.",
          "Prototype on simulated systems with fictional data; no real customer integrations yet. Category entered "
          "and registration are confirmed in the portal (USER_ACTIONS A0).",
          "Standalone only. The recorded pitch opens with the 1:52 demo instead of a title slide.")


def s02(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    background(s, (9.2, 2.2, 5.5, 5.5, CORAL, 0.10))
    eyebrow(s, "THE INVISIBLE FAILURE")
    T(s, 0.7, 0.9, 11.5, 1.8, [[("Payment successful.", {"color": TXT})],
                                [("Customer still locked out.", {"color": CORAL})]], size=40, font=HEAD, ls=0.98)
    cards = [("BILLING", "SUCCESS", "Charge for Pro succeeded"), ("WEBHOOK", "202 ACCEPTED", "Delivery acknowledged"),
             ("INTEGRATION", "NO ERROR", "Nothing logged, nothing thrown"),
             ("CUSTOMER ACCESS", "FREE PLAN", "Paid for Pro. Still on Free.")]
    x, y, w, h, gap = 0.7, 3.15, 2.72, 2.15, 0.39
    for i, (k, v, d) in enumerate(cards):
        xx = x + i * (w + gap)
        bad = i == 3
        box(s, xx, y, w, h, fill=0x2A1018 if bad else SURF, line=CORAL if bad else LINE, lw=2 if bad else 1, r=0.12)
        T(s, xx + 0.28, y + 0.27, w - 0.9, 0.3, k, size=10, color=CORAL if bad else MUTED, font=LABEL, spc=2)
        check(s, xx + w - 0.62, y + 0.22, 0.38, CORAL if bad else MUTED, mark="✕" if bad else "✓",
              fill=CORAL if bad else None, size=13)
        T(s, xx + 0.28, y + 0.82, w - 0.4, 0.6, v, size=24 if not bad else 26, color=CORAL if bad else TXT, font=NUM)
        T(s, xx + 0.28, y + 1.45, w - 0.45, 0.6, d, size=12, color=SOFT if bad else MUTED, ls=1.05)
        if i < 3:
            line(s, xx + w + 0.06, y + h / 2, xx + w + gap - 0.06, y + h / 2, color=LINE2, w=1.5, arrow=True)
    # what each side sees
    by = y + h + 0.32
    line(s, x, by, x + 3 * w + 2 * gap, by, color=MUTED, w=1)
    for xx in (x, x + 3 * w + 2 * gap):
        line(s, xx, by - 0.1, xx, by + 0.001, color=MUTED, w=1)
    T(s, x, by + 0.12, 3 * w + 2 * gap, 0.35, "What every dashboard sees: green", size=12.5, color=MUTED, align="c",
      font=SEMI)
    cx = x + 3 * (w + gap)
    line(s, cx, by, cx + w, by, color=CORAL, w=1)
    T(s, cx, by + 0.12, w, 0.35, "What the customer sees", size=12.5, color=CORAL, align="c", font=SEMI)
    T(s, 0.7, 6.5, 11.9, 0.4, "No alert fires. Someone has to notice, then trace it across billing, webhooks, code "
                              "and access data.", size=14, color=SOFT, font=SEMI)
    footer(s, 2, "Example: simulated incident family payment_entitlement · fictional data")
    notes(s, "A judge must get the problem in five seconds: every system reports success while the business outcome "
             "fails.",
          "What you just saw is a failure no dashboard catches. The customer paid, every system said success, and the "
          "customer still couldn't use what they paid for. Someone has to notice. Then an engineer spends hours "
          "tracing it across billing, webhooks, code and access data.",
          "Reproduced in the simulated payment_entitlement family (TECHNICAL_EVIDENCE.md, incident families table); "
          "the demo run inc_c2128855e6 shows exactly this state before the repair.",
          "So who actually pays for this failure?",
          "The example is simulated. How often it happens in real SaaS companies is not yet measured; that is the "
          "first thing customer interviews must establish (PROBLEM_VALIDATION_PLAN.md).",
          "Recording slide 1 (after the demo), 1:52–2:13 in PITCH_SCRIPT_6_MIN.md.")


def s03(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    background(s)
    eyebrow(s, "WHO FEELS THE PAIN")
    title(s, "One silent failure. Three teams pay for it.")
    hx, hy, hd = 0.95, 3.0, 2.3
    glow(s, hx - 0.9, hy - 0.9, hd + 1.8, hd + 1.8, CORAL, 0.12)
    box(s, hx, hy, hd, hd, fill=0x1C0F17, line=CORAL, lw=1.75, shape=MSO_SHAPE.OVAL)
    T(s, hx, hy + 0.55, hd, 0.6, "1", size=40, color=CORAL, font=NUM, align="c")
    T(s, hx + 0.25, hy + 1.25, hd - 0.5, 0.7, "silent integration failure", size=12.5, color=SOFT, align="c",
      ls=1.0)
    teams = [("SUPPORT", "feels it first", "A customer who paid is locked out — and angry."),
             ("PLATFORM & INTEGRATION ENGINEERS", "feel it next", "Hours of tracing across billing, webhooks, code "
                                                                   "and access data."),
             ("FINANCE & REVOPS", "feel it last", "Refunds, reconciliation and the risk of churn.")]
    for i, (k, when, d) in enumerate(teams):
        y = 1.95 + i * 1.5
        cx, cy = hx + hd, hy + hd / 2
        line(s, cx + 0.02, cy, 4.3, y + 0.62, color=LINE2, w=1.25)
        box(s, 4.3, y, 4.35, 1.24, fill=SURF, line=LINE, r=0.1)
        T(s, 4.55, y + 0.18, 3.0, 0.3, k, size=10, color=SOFT, font=LABEL, spc=1.5)
        T(s, 7.0, y + 0.18, 1.45, 0.3, when, size=10, color=CORAL, font=LABEL, align="r")
        T(s, 4.55, y + 0.52, 3.9, 0.7, d, size=13, color=TXT, ls=1.05)
    # target customer panel
    px = 9.05
    box(s, px, 1.95, 3.6, 4.24, fill=BG2, line=AMBER, lw=1, r=0.12)
    chip(s, px + 0.3, 2.2, "HYPOTHESIS", AMBER)
    T(s, px + 0.3, 2.62, 3.1, 0.3, "TARGET CUSTOMER", size=10, color=MUTED, font=LABEL, spc=2)
    T(s, px + 0.3, 2.95, 3.1, 1.2, "B2B SaaS companies whose billing system controls product access", size=16,
      color=TXT, font=HEAD, ls=1.05)
    rows = [("Sharpest pain", "small teams with no billing specialist"),
            ("Likely buyer", "head of engineering or platform"),
            ("Daily users", "integration engineers, support escalation")]
    for i, (k, v) in enumerate(rows):
        yy = 4.2 + i * 0.6
        T(s, px + 0.3, yy, 3.1, 0.25, k.upper(), size=8.5, color=AMBER, font=LABEL, spc=1.5)
        T(s, px + 0.3, yy + 0.22, 3.1, 0.35, v, size=12, color=SOFT)
    T(s, 4.3, 6.42, 8.35, 0.4, "Not yet validated: customer interviews are the next step. No customers, quotes or "
                               "loss figures are claimed.", size=10.5, color=MUTED)
    footer(s, 3)
    notes(s, "Make the pain concrete across three functions, and name a sharp first customer while labelling it a "
             "hypothesis.",
          "This can hit any software company whose billing controls product access, especially small teams with no "
          "billing specialist. Support feels it first, then engineering, then finance through refunds. We're now "
          "interviewing SaaS teams to measure how often this happens and what it costs.",
          "Target segment and buyer are hypotheses from MARKET_ANALYSIS.md / BUSINESS_MODEL_CANVAS.md; the interview "
          "plan is PROBLEM_VALIDATION_PLAN.md. No interviews are recorded yet, so no frequency or cost is stated.",
          "If this hurts so much, why don't today's tools catch it?",
          "Expect: 'How common is this?' Answer honestly: not yet measured; interviews are the first milestone. Do not "
          "quote market sizes.",
          "Recording slide 2, 2:13–2:33.")


def s04(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    background(s)
    eyebrow(s, "THE MARKET GAP")
    title(s, "The systems say success. The customer says otherwise.")
    cols = [("CATEGORY", 0.7, 2.75), ("STARTS FROM", 3.55, 2.45), ("CHECKS", 6.1, 3.15),
            ("TYPICALLY STOPS AT", 9.35, 3.3)]
    hy = 2.05
    for name, x, w in cols:
        T(s, x + 0.2, hy, w, 0.3, name, size=9.5, color=MUTED, font=LABEL, spc=2)
    rows = [("API & synthetic monitoring", "an endpoint check", "is the endpoint answering?", "“202 Accepted”"),
            ("AI SRE tools", "an alert", "infrastructure and observability data", "no alert fires"),
            ("Error-to-fix tools", "an exception", "stack traces → code fix", "nothing was thrown"),
            ("Coding agents", "a task or issue", "code and its tests", "tests pass"),
            ("Integration platforms", "a workflow run", "run logs", "“the integration ran”")]
    y, rh = 2.4, 0.54
    for i, r in enumerate(rows):
        yy = y + i * (rh + 0.05)
        box(s, 0.7, yy, 11.95, rh, fill=SURF if i % 2 == 0 else BG2, line=None, r=0.06)
        for j, (text, (_name, x, w)) in enumerate(zip(r, cols, strict=True)):
            T(s, x + 0.2, yy, w - 0.25, rh, text, size=13 if j == 0 else 12.5,
              color=TXT if j == 0 else (MUTED if j < 3 else SOFT), font=SEMI if j == 0 else BODY, anchor="m")
    yy = y + 5 * (rh + 0.05) + 0.1
    box(s, 0.7, yy, 11.95, 0.78, fill=0x0B2A24, line=EMER, lw=1.5, r=0.08)
    vals = ["IntegrationRescue", "a customer-visible symptom", "billing, webhooks, code and entitlements, together",
            "an independently verified business outcome"]
    for j, (text, (_name, x, w)) in enumerate(zip(vals, cols, strict=True)):
        T(s, x + 0.2, yy, w - 0.25, 0.78, text, size=14 if j == 0 else 12.5, color=EMER if j in (0, 3) else TXT,
          font=HEAD if j in (0, 3) else BODY, anchor="m")
    T(s, 0.7, 6.38, 11.9, 0.45, "Categories, not products, summarised from vendors' public descriptions (research "
                                "2026-10-31). Given the right context, other tools may reach the same fix. No "
                                "head-to-head benchmark has been run yet.", size=10, color=DIM, ls=1.05)
    footer(s, 4)
    notes(s, "Each category checks its own layer; none of them, by default, starts from the customer's symptom and "
             "ends at a verified business state. Do not attack competitors.",
          "Today's tools stop early. Monitoring sees a 202 and is happy. AI SRE tools start from an alert, and here "
          "none fires. Coding assistants can write a patch, but they judge success by tests passing, not by whether "
          "the customer actually got access.",
          "COMPETITIVE_POSITIONING.md landscape table; docs/COMPETITOR_RESEARCH.md (web research 2026-10-31, vendor "
          "claims self-reported). COMPARISON_PROTOCOL.md: comparison with a general coding agent NOT yet run.",
          "So what does closing that gap look like as a product?",
          "Expect: 'Couldn't Claude Code / Datadog do this?' Answer: given the right context a coding agent may write "
          "the same patch; the difference is starting from the business symptom and ending at an independent "
          "business-state check. We will publish the head-to-head comparison once it is run.",
          "Recording slide 3, 2:33–2:53.")


def s05(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    background(s, (5.0, -1.5, 9, 7, CYAN, 0.08))
    eyebrow(s, "THE SOLUTION")
    T(s, 0.7, 0.85, 4.1, 1.5, "Meet\nIntegrationRescue.", size=34, font=HEAD, ls=1.0)
    T(s, 0.7, 2.25, 3.85, 1.0, "An AI agent that investigates like a careful engineer — and only claims what an "
                               "independent check proves.", size=13, color=SOFT, ls=1.1)
    # main screenshot (live Gemini run) with two insets
    px, py, pw = 4.95, 0.85, 7.7
    pic(s, SHOTS / "04_incident_overview.png", px, py, w=pw, crop=(0.155, 0.0, 0.0, 0.49), border=CYAN, bw=1.25)
    iy, ih = 4.32, 1.8
    pic(s, SHOTS / "08_repair_diff_tests.png", px, iy, h=ih, crop=(0, 0, 0.33, 0.12), border=LINE2, bw=1.25)
    _, vw, _ = pic(s, SHOTS / "10_verification_after.png", px + pw - 4.46, iy, h=ih, crop=(0, 0, 0.3, 0.0),
                   border=EMER, bw=1.5)
    for n, bx, by, c in (("01", px, py - 0.4, CYAN), ("02", px, iy - 0.4, SOFT),
                         ("03", px + pw - vw, iy - 0.4, EMER)):
        box(s, bx, by, 0.5, 0.3, fill=c, r=0.16)
        T(s, bx, by, 0.5, 0.3, n, size=10.5, color=BG, font=NUM, align="c", anchor="m")
    for lab, bx, by in (("live investigation", px, py - 0.4), ("patch + sandbox tests", px, iy - 0.4),
                        ("verifier, after promotion", px + pw - vw, iy - 0.4)):
        T(s, bx + 0.6, by, 3.0, 0.3, lab, size=10, color=MUTED, font=LABEL, anchor="m")
    calls = [("01", "Investigate intelligently", "Forms hypotheses and chooses every tool call: billing, webhooks, "
                                                 "code, entitlements.", CYAN),
             ("02", "Repair safely", "Smallest patch, tested in an isolated copy, waits for a human.", SOFT),
             ("03", "Verify independently", "A read-only verifier checks the business state from the billing "
                                            "ledger.", EMER)]
    for i, (n, h, d, c) in enumerate(calls):
        y = 3.55 + i * 1.07
        T(s, 0.7, y, 0.6, 0.4, n, size=16, color=c, font=NUM)
        T(s, 1.25, y, 3.4, 0.35, h, size=15, color=TXT, font=HEAD)
        T(s, 1.25, y + 0.36, 3.3, 0.65, d, size=11, color=MUTED, ls=1.05)
    T(s, 4.95, 6.72, 7.7, 0.3, "Real screenshots · live Gemini run inc_2376f4f829 · 13 model calls · VERIFIED",
      size=9, color=DIM, font=LABEL, align="r", spc=0.5)
    footer(s, 5)
    notes(s, "Make the product tangible: a real dashboard, a real patch, a real verifier table.",
          "IntegrationRescue is an AI agent that works like a careful engineer. It forms hypotheses, checks each "
          "system, reproduces the failure in a copy and proposes the smallest fix. It tests it, and asks a human to "
          "approve.",
          "Screenshots captured from live Gemini run inc_2376f4f829 (evidence/live/README.md: 13 model calls, 43,921 "
          "input / 765 output tokens, VERIFIED). Main image: investigation view; insets: patch attempt with test "
          "results; verifier after promotion.",
          "Under the hood, who decides what?",
          "The systems behind the dashboard are simulated (billing, webhooks, entitlements, logs) with fictional "
          "data.",
          "Recording slide 4, first half of 2:53–3:31.")


def s06(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    background(s)
    eyebrow(s, "HOW THE AGENT WORKS")
    title(s, "The model decides. Deterministic code enforces.")
    stages = [("INCIDENT", MUTED), ("INVESTIGATE", CYAN), ("REPRODUCE", CYAN), ("PROPOSE REPAIR", CYAN),
              ("SANDBOX TEST", SOFT), ("HUMAN APPROVAL", AMBER), ("PROMOTE", SOFT), ("INDEPENDENT VERIFY", EMER)]
    x0, y0, w, h, g = 0.7, 2.15, 1.12, 0.82, 0.15
    for i, (name, c) in enumerate(stages):
        x = x0 + i * (w + g)
        box(s, x, y0, w, h, fill=SURF if c != EMER else 0x0B2A24, line=c, lw=1.4, r=0.1)
        T(s, x + 0.06, y0, w - 0.12, h, name, size=9.5, color=c if c != SOFT else TXT, font=LABEL, align="c",
          anchor="m", spc=0.8)
        if i < 7:
            line(s, x + w + 0.015, y0 + h / 2, x + w + g - 0.015, y0 + h / 2, color=LINE2, w=1.25, arrow=True)
    # outcomes
    ox = x0 + 8 * (w + g) + 0.05
    line(s, ox - g - 0.03, y0 + h / 2, ox + 0.05, y0 + h / 2, color=LINE2, w=1.25, arrow=True)
    outs = [("VERIFIED", EMER, True), ("NO ACTION NEEDED", CYAN, False), ("DIAGNOSED", SOFT, False),
            ("INDETERMINATE", AMBER, False)]
    T(s, ox + 0.12, y0 - 0.38, 1.6, 0.3, "OUTCOMES", size=9, color=MUTED, font=LABEL, spc=2)
    for i, (name, c, filled) in enumerate(outs):
        yy = y0 - 0.02 + i * 0.47
        box(s, ox + 0.12, yy, 1.62, 0.38, fill=c if filled else None, line=c, lw=1.1, r=0.19)
        T(s, ox + 0.12, yy, 1.62, 0.38, name, size=8.5 if len(name) > 12 else 9.5, color=BG if filled else c,
          font=LABEL, align="c", anchor="m", spc=0.5)
    # lanes
    ai_x0, ai_x1 = x0 + 1 * (w + g), x0 + 3 * (w + g) + w
    ly = 3.45
    box(s, ai_x0, ly, ai_x1 - ai_x0, 2.3, fill=0x0A2230, line=CYAN, lw=1, r=0.1)
    T(s, ai_x0 + 0.25, ly + 0.2, 3.5, 0.3, "THE AI DECIDES", size=10.5, color=CYAN, font=LABEL, spc=2)
    T(s, ai_x0 + 0.25, ly + 0.58, ai_x1 - ai_x0 - 0.45, 1.7,
      ["What to check next", "Which hypothesis survives the evidence", "Whether a fix is needed at all",
       "The smallest repair", "When it cannot know"], size=12.5, color=TXT, ls=1.0, after=3)
    cx0 = x0 + 4 * (w + g)
    cx1 = x0 + 7 * (w + g) + w
    box(s, cx0, ly, cx1 - cx0, 2.3, fill=SURF, line=LINE2, lw=1, r=0.1)
    T(s, cx0 + 0.25, ly + 0.2, 4.5, 0.3, "DETERMINISTIC CODE ENFORCES", size=10.5, color=SOFT, font=LABEL, spc=2)
    T(s, cx0 + 0.25, ly + 0.58, cx1 - cx0 - 0.45, 1.7,
      ["Typed, read-only, phase-gated tools", [("Patch allow-list: ", {}), ("tenants/*.json, sync/*.py", {"font": MONO,
                                                                                                         "size": 11})],
       "Fails-before / passes-after regression test", "No promotion without a human",
       "Verifier derives expected state from the billing ledger"], size=12.5, color=TXT, ls=1.0, after=3)
    T(s, ox + 0.12, y0 + 2.0, 1.65, 1.8, "“Nothing to fix” and “cannot tell” are valid endings. NO ACTION NEEDED "
      "counts only if the verifier agrees.", size=10, color=MUTED, ls=1.1)
    box(s, 0.7, 6.05, 11.95, 0.72, fill=BG2, line=LINE, r=0.08)
    T(s, 0.95, 6.05, 11.5, 0.72, [[("Why an agent, not a script:  ", {"color": CYAN, "font": HEAD}),
                                   ("the path differs per incident — 8 to 23 model calls per incident in the live "
                                    "evaluation runs, each chosen by the model.", {})]], size=12.5, color=SOFT,
      anchor="m")
    footer(s, 6)
    notes(s, "Agentic where judgement is needed, deterministic where trust is needed.",
          "Then a separate verifier, which the AI cannot influence, checks the business result: right plan, one "
          "charge, one grant. That's why it's an agent and not an automation: it decides what to investigate, "
          "whether a fix is needed at all, and when it can't know.",
          "docs/ARCHITECTURE.md (phases, policy), security/policy.py (allow-list), AGENT_CARD.md (outcomes: VERIFIED · "
          "NO ACTION NEEDED · PATCH TESTED, NOT VERIFIED · DIAGNOSED · INDETERMINATE). Model calls per incident: "
          "TECHNICAL_EVIDENCE.md cost table (run 1: 14–23, run 2: 12–18, run 3: 8–13).",
          "Let me show you all of this in one real run.",
          "The fifth outcome, PATCH TESTED, NOT VERIFIED, is omitted on the slide for space; mention it if asked. The "
          "deterministic baseline also exists but is a rule-based program for comparison, never the demo agent.",
          "Recording slide 5, second half of 2:53–3:31.")


def s07(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    background(s, (-2.5, 1.0, 8, 8, CYAN, 0.08))
    eyebrow(s, "LIVE DEMONSTRATION")
    title(s, "A real run, end to end, in under two minutes.", w=11.9)
    # crops (fractions of the 1600x900 frame) chosen so each card shows the proof: banner + tool calls, the
    # approval decision with the patch, the verifier's business-state table
    frames = [("investigation.png", (72 / 1600, 25 / 900, 1 - 1147 / 1600, 1 - 697 / 900), "1",
               "Gemini investigates", CYAN,
               "The model chose each tool call itself and found the missing price mapping."),
              ("approval.png", (230 / 1600, 25 / 900, 1 - 1305 / 1600, 1 - 697 / 900), "2", "A human approves",
               AMBER, "The founder entered a name and clicked Approve & promote."),
              ("verification.png", (230 / 1600, 25 / 900, 1 - 1500 / 1600, 1 - 819 / 900), "3",
               "The verifier proves", EMER, "Five business-state checks pass, read from the billing ledger.")]
    x, y, w = 0.7, 2.25, 2.75
    for i, (f, crop, n, label, c, cap) in enumerate(frames):
        xx = x + i * (w + 0.2)
        T(s, xx, y, 0.4, 0.4, n, size=18, color=c, font=NUM)
        T(s, xx + 0.38, y + 0.04, w, 0.4, label, size=13, color=TXT, font=HEAD)
        _, _, fh = pic(s, FRAMES / f, xx, y + 0.5, w=w, crop=crop, border=c, bw=1.25)
        T(s, xx, y + 0.65 + fh, w, 0.8, cap, size=11, color=SOFT, ls=1.1)
    # facts panel
    fx = 9.35
    box(s, fx, 2.2, 3.3, 4.1, fill=SURF, line=LINE, r=0.12)
    chip(s, fx + 0.28, 2.45, "DEMONSTRATED", CYAN)
    facts = [("Recorded", "5 December 2026, public demo"), ("Agent", "live Gemini · 13 model calls"),
             ("Approval", "a real click by the founder"), ("Outcome", "VERIFIED by the read-only verifier"),
             ("Edits", "waits sped up 2×, cuts captioned")]
    for i, (k, v) in enumerate(facts):
        yy = 2.95 + i * 0.6
        T(s, fx + 0.28, yy, 2.9, 0.25, k.upper(), size=8.5, color=MUTED, font=LABEL, spc=1.5)
        T(s, fx + 0.28, yy + 0.22, 2.9, 0.35, v, size=12, color=EMER if k == "Outcome" else TXT)
    box(s, 0.7, 6.05, 8.45, 0.62, fill=BG2, line=LINE2, r=0.31)
    T(s, 1.0, 6.05, 8.0, 0.62, [[("▶  ", {"color": CYAN}), ("Two-minute demo video provided with the submission",
                                                            {"font": HEAD}),
                                 ("   ·   incident inc_c2128855e6", {"color": MUTED, "font": MONO, "size": 10.5})]],
      size=13, color=TXT, anchor="m")
    footer(s, 7, "Frames from the recorded demo · live Gemini · fictional data")
    notes(s, "Proof that the agent is real: a live Gemini run with a human approval click and an independent "
             "VERIFIED result.",
          "In the recorded pitch the two-minute demo plays first, so this slide is for the standalone deck: it shows "
          "one real run end to end — Gemini investigated, I approved the repair myself, and the read-only verifier "
          "confirmed the business outcome.",
          "competition/video/take_2026-12-05T00-49-52/events.json: mode live, provider gemini, model "
          "gemini-3.1-flash-lite, 13 model calls, approval manual, outcome VERIFIED; edit.json lists every cut and the "
          "2.26× investigation speed-up. Frames on this slide are taken from that recording (raw.webm).",
          "How is that trust built into the system?",
          "If asked 'is it live?': the video is a recording of a real Gemini-powered run; the agent produced the "
          "investigation path, it was not replayed from the rule-based baseline. Add the unlisted video URL here once "
          "approved and uploaded (USER_ACTIONS A6).",
          "Not in the recording deck: the demo video itself is 0:00–1:52 of the pitch.")


def s08(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    background(s)
    eyebrow(s, "TECHNICAL ARCHITECTURE")
    title(s, "The AI can propose. It can never certify its own fix.")
    # zones
    box(s, 0.7, 2.0, 2.35, 3.95, fill=BG2, line=LINE, r=0.1)
    T(s, 0.92, 2.15, 2.0, 0.3, "UNTRUSTED INPUT", size=9.5, color=AMBER, font=LABEL, spc=1.5)
    for i, t in enumerate(["Incident ticket", "Logs & API responses", "Repository files"]):
        box(s, 0.92, 2.6 + i * 0.82, 1.9, 0.6, fill=SURF, line=LINE2, r=0.08)
        T(s, 0.92, 2.6 + i * 0.82, 1.9, 0.6, t, size=11, color=SOFT, align="c", anchor="m")
    box(s, 3.35, 2.0, 3.65, 3.95, fill=0x0A2230, line=CYAN, lw=1.2, r=0.1)
    T(s, 3.57, 2.15, 3.2, 0.3, "AGENT ZONE", size=9.5, color=CYAN, font=LABEL, spc=1.5)
    items = [("Agent orchestrator", "state machine, phases, audit log"), ("Live Gemini model",
                                                                          "chooses hypotheses and tools"),
             ("Typed investigation tools", "read-only, phase-gated")]
    for i, (a, b) in enumerate(items):
        yy = 2.6 + i * 1.07
        box(s, 3.57, yy, 3.2, 0.88, fill=SURF, line=LINE2, r=0.08)
        T(s, 3.75, yy + 0.12, 2.9, 0.3, a, size=12.5, color=TXT, font=HEAD)
        T(s, 3.75, yy + 0.45, 2.9, 0.3, b, size=10.5, color=MUTED)
    # trust boundary
    bx = 7.3
    line(s, bx, 1.85, bx, 6.1, color=AMBER, w=2, dash=7)
    T(s, bx - 1.4, 6.12, 2.8, 0.3, "TRUST BOUNDARY", size=9.5, color=AMBER, font=LABEL, align="c", spc=2)
    box(s, 7.6, 2.0, 5.05, 3.95, fill=SURF, line=LINE2, lw=1, r=0.1)
    T(s, 7.82, 2.15, 4.5, 0.3, "DETERMINISTIC CONTROL", size=9.5, color=SOFT, font=LABEL, spc=1.5)
    # U-shaped flow: policy -> sandbox -> human approval -> independent verifier
    ctl = [("1  Policy enforcement", "allow-list, schema, redaction", SOFT, 0, 0),
           ("2  Sandbox testing", "cloned world, tests, replay", SOFT, 1, 0),
           ("3  Human approval", "required before promotion", AMBER, 1, 1),
           ("4  Independent verifier", "read-only, ledger-derived", EMER, 0, 1)]
    for a, b, c, col, row in ctl:
        cx, cy = 7.82 + col * 2.45, 2.6 + row * 1.6
        box(s, cx, cy, 2.27, 1.35, fill=0x0B2A24 if c == EMER else BG2, line=c, lw=1.2, r=0.08)
        T(s, cx + 0.18, cy + 0.2, 2.0, 0.6, a, size=12.5, color=EMER if c == EMER else TXT, font=HEAD, ls=1.0)
        T(s, cx + 0.18, cy + 0.83, 2.0, 0.5, b, size=10.5, color=MUTED, ls=1.0)
    line(s, 10.1, 3.27, 10.26, 3.27, color=SOFT, w=1.5, arrow=True)
    line(s, 11.4, 3.96, 11.4, 4.19, color=SOFT, w=1.5, arrow=True)
    line(s, 10.26, 4.87, 10.1, 4.87, color=SOFT, w=1.5, arrow=True)
    line(s, 3.05, 3.95, 3.35, 3.95, color=LINE2, w=1.25, arrow=True)
    line(s, 7.0, 3.27, 7.82, 3.27, color=CYAN, w=1.5, arrow=True)
    box(s, 6.94, 3.13, 0.7, 0.28, fill=BG2, line=CYAN, lw=1.0, r=0.14)
    T(s, 6.94, 3.13, 0.7, 0.28, "patch", size=9, color=CYAN, font=LABEL, align="c", anchor="m")
    line(s, 5.17, 5.95, 5.17, 6.42, color=CYAN, w=1.25, arrow=True)
    T(s, 5.3, 6.0, 1.6, 0.3, "read-only tools", size=8.5, color=CYAN, font=LABEL)
    # bottom strip
    box(s, 0.7, 6.18, 5.0, 0.0001, line=None)
    sy = 6.42
    box(s, 3.35, sy, 6.0, 0.5, fill=BG2, line=LINE2, r=0.25)
    T(s, 3.35, sy, 6.0, 0.5, [[("SIMULATED  ", {"color": AMBER, "font": LABEL, "size": 9, "spc": 1.5}),
                               ("billing · webhooks · entitlements · logs (SQLite world)", {})]], size=11,
      color=SOFT, align="c", anchor="m")
    box(s, 9.6, sy, 3.05, 0.5, fill=BG2, line=LINE2, r=0.25)
    T(s, 9.6, sy, 3.05, 0.5, "Dashboard & audit trail", size=11, color=SOFT, align="c", anchor="m")
    box(s, 0.7, sy, 2.4, 0.5, line=DIM, lw=1, r=0.25, dash=4)
    T(s, 0.7, sy, 2.4, 0.5, "Real connectors · planned", size=10.5, color=DIM, align="c", anchor="m")
    footer(s, 8, "One container · FastAPI + React · Gemini today, model-agnostic adapter layer")
    notes(s, "The architecture's key property: a trust boundary between the model and everything that approves, "
             "promotes or certifies a repair.",
          "The model works only through typed, read-only tools and can only propose a patch. Policy, the sandbox, "
          "the human approval and the independent verifier are deterministic code on the other side of the trust "
          "boundary, so the AI cannot declare its own repair successful.",
          "docs/ARCHITECTURE.md (components, patch pipeline, deployment shape), docs/SECURITY_MODEL.md, Dockerfile "
          "(single container). Verifier: backend/integrationrescue/verification (read-only).",
          "Does it actually work? Here is what we measured.",
          "Simulated systems only; real read-only connectors are planned, not built. No per-run OS isolation yet "
          "(docs/LIMITATIONS.md). A Claude adapter exists but is tested only with a fake client.",
          "Standalone / Q&A backup; not in the recording deck.")


def s09(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    background(s)
    eyebrow(s, "EVIDENCE · LIVE GEMINI")
    title(s, "Measured — including what doesn't work yet.")
    cards = [("31/31", "correct diagnoses", "all scored live incidents", EMER),
             ("16/17", "correct expected outcomes", "after the tool fix (runs 2–3)", EMER),
             ("11/11", "repairs VERIFIED", "config & trust changes, after the fix", EMER),
             ("0", "false success claims", "in the recorded live set", EMER),
             ("0", "duplicate charges", "in the recorded live set", EMER),
             ("0/5", "code repairs succeeded", "not reliable yet — disclosed", AMBER)]
    x0, y0, w, h, gx, gy = 0.7, 1.95, 2.72, 1.95, 0.22, 0.22
    for i, (num, lab, q, c) in enumerate(cards):
        x, y = x0 + (i % 3) * (w + gx), y0 + (i // 3) * (h + gy)
        warn = c == AMBER
        box(s, x, y, w, h, fill=0x2A2210 if warn else SURF, line=AMBER if warn else LINE, lw=1.4 if warn else 1,
            r=0.1)
        T(s, x + 0.28, y + 0.18, w - 0.4, 0.95, num, size=50, color=c, font=NUM)
        T(s, x + 0.3, y + 1.12, w - 0.45, 0.35, lab, size=12.5, color=TXT, font=HEAD)
        T(s, x + 0.3, y + 1.45, w - 0.45, 0.35, q, size=10.5, color=AMBER if warn else MUTED)
    # before / after panel
    px = 9.6
    box(s, px, 1.95, 3.05, 4.12, fill=BG2, line=LINE, r=0.1)
    T(s, px + 0.28, 2.15, 2.6, 0.3, "EXPECTED OUTCOME", size=9.5, color=MUTED, font=LABEL, spc=1.5)
    for i, (k, n, d, c) in enumerate([("Before the tool fix", 4, 14, MUTED), ("After the tool fix", 16, 17, EMER)]):
        yy = 2.65 + i * 1.25
        T(s, px + 0.28, yy, 2.6, 0.3, k, size=11, color=SOFT)
        T(s, px + 0.28, yy + 0.3, 2.6, 0.5, f"{n}/{d}", size=24, color=c, font=NUM)
        box(s, px + 0.28, yy + 0.85, 2.5, 0.12, fill=LINE, r=0.06)
        box(s, px + 0.28, yy + 0.85, 2.5 * n / d, 0.12, fill=c, r=0.06)
    T(s, px + 0.28, 5.1, 2.55, 0.9, "One tool-schema fix between run 1 and runs 2–3. Both are shown.", size=10,
      color=MUTED, ls=1.1)
    T(s, 0.7, 6.38, 11.95, 0.5, "gemini-3.1-flash-lite (free tier) · synthetic incidents, small samples · 5 runs lost "
                                "to model-service errors excluded · the rule-based baseline is reported separately "
                                "and is not an LLM", size=10, color=DIM, ls=1.05)
    footer(s, 9, "Source: TECHNICAL_EVIDENCE.md · evidence/eval/*.json · scripts/summarize_evidence.py")
    notes(s, "Transparency is the credibility: strong numbers, a visible before/after, and the weakness on the slide.",
          "We measure this. In live tests with Google Gemini, the agent diagnosed all 31 scored incidents correctly. "
          "After one fix to our tools, it reached the right outcome in 16 of 17, and all 11 configuration and trust "
          "repairs were verified. Zero false success claims, zero double charges. Code repairs are not reliable yet: "
          "zero of five. We publish that too.",
          "TECHNICAL_EVIDENCE.md live table: All live 31/36 scored, 31/31 correct diagnosis, 0 false success, 0 "
          "duplicate charges; run 1 (before edit-schema fix) 4/14 expected outcome; runs 2+3 16/17; config repair 8/8 "
          "+ trust-change repair 3/3 = 11/11 VERIFIED; code repair 0/1 scored, 0/5 across runs 1–2. 5 infra errors "
          "(429/503) excluded. Raw files evidence/eval/eval_gemini_20261031_230613, _232820, _20261101_002233.",
          "Numbers are not enough; safety has to be structural.",
          "Small synthetic samples on one model; they do not generalise to production incidents. Evaluation runs use "
          "labelled auto-approval; the public demo always needs a human. No comparison with other agents has been run.",
          "Recording slide 6, 3:31–3:59.")


def s10(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    background(s)
    eyebrow(s, "TRUST, SAFETY AND HUMAN CONTROL")
    title(s, "Safety is enforced in code, not in a prompt.")
    steps = [("AI proposes", CYAN), ("Policy checks", SOFT), ("Sandbox proves", SOFT), ("Human approves", AMBER),
             ("Verifier confirms", EMER)]
    x0, y0, w, g = 0.7, 1.95, 2.25, 0.18
    for i, (t, c) in enumerate(steps):
        x = x0 + i * (w + g)
        box(s, x, y0, w, 0.62, fill=0x0B2A24 if c == EMER else SURF, line=c, lw=1.3, r=0.31)
        T(s, x, y0, w, 0.62, [[(f"{i + 1}  ", {"color": c, "font": NUM}), (t, {})]], size=13.5,
          color=EMER if c == EMER else TXT, font=HEAD, align="c", anchor="m")
        if i < 4:
            line(s, x + w + 0.01, y0 + 0.31, x + w + g - 0.01, y0 + 0.31, color=LINE2, w=1.25, arrow=True)
    # real evidence: approval gate and verifier
    T(s, 0.7, 2.9, 6, 0.3, "THE APPROVAL GATE  ·  real screenshot", size=9.5, color=AMBER, font=LABEL, spc=1.5)
    pic(s, SHOTS / "09_approval_gate.png", 0.7, 3.22, w=6.15, crop=(0, 0, 0.0, 0.0), border=AMBER, bw=1.25)
    T(s, 0.7, 4.3, 6, 0.3, "THE INDEPENDENT VERIFIER  ·  real screenshot", size=9.5, color=EMER, font=LABEL, spc=1.5)
    pic(s, SHOTS / "10_verification_after.png", 0.7, 4.62, w=6.15, border=EMER, bw=1.25)
    # lesson card
    lx = 7.25
    box(s, lx, 2.9, 5.4, 3.47, fill=BG2, line=AMBER, lw=1.2, r=0.12)
    chip(s, lx + 0.3, 3.15, "LESSON FROM A LIVE TEST", AMBER)
    T(s, lx + 0.3, 3.62, 4.85, 1.0, "The model once trusted a webhook signing key that billing had never announced.",
      size=16, color=TXT, font=HEAD, ls=1.05)
    T(s, lx + 0.3, 4.62, 4.85, 1.0, "We didn't just change the prompt. A deterministic check now rejects that patch, "
                                    "whatever the model says — and a regression test keeps it that way.", size=12.5,
      color=SOFT, ls=1.1)
    T(s, lx + 0.3, 5.75, 4.85, 0.4, "tests/integration/test_delivery_families.py", size=10, color=MUTED, font=MONO)
    T(s, 0.7, 6.55, 11.9, 0.35, "Also tested on every CI build: prompt injection in tickets, path traversal, edits to "
                                "tests, model outages never VERIFIED. Prototype controls, not production-grade "
                                "security.", size=10, color=DIM)
    footer(s, 10, "Source: docs/SECURITY_MODEL.md · TECHNICAL_EVIDENCE.md safety table")
    notes(s, "Every step that could make a bad repair look good is outside the model's control, and the system learns "
             "by adding deterministic checks, not prompt patches.",
          "Safety lives in code, not in the prompt. In one test, the AI trusted a security key it should have checked. "
          "We didn't just change the prompt. We made the system refuse that change, whatever the model says. Every "
          "repair needs human approval, and only the independent check can say verified.",
          "TECHNICAL_EVIDENCE.md safety table: forged signing key rejected (test_delivery_families.py, added after "
          "live run 3 showed the model skipping the check); "
          "prompt injection (tests/adversarial/test_trust_boundaries.py); "
          "model outage never VERIFIED (test_provider_failures.py). Screenshots: live run inc_2376f4f829.",
          "So what makes this hard to copy?",
          "Not production-grade security: no per-run OS isolation for customer code yet (docs/LIMITATIONS.md).",
          "Recording slide 7, 3:59–4:22.")


def s11(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    background(s)
    eyebrow(s, "WHAT MAKES US DIFFERENT")
    title(s, "Outcome verification, not just error resolution.")
    # two flows
    def flow(y, label, steps, color, end_color, end_fill):
        T(s, 0.7, y - 0.42, 6, 0.3, label, size=9.5, color=color, font=LABEL, spc=1.5)
        x, w, g = 0.7, 1.72, 0.2
        for i, t in enumerate(steps):
            last = i == len(steps) - 1
            c = end_color if last else (LINE2 if color == MUTED else (CYAN if i in (1,) else SOFT))
            box(s, x, y, w, 0.66, fill=(0x0B2A24 if end_fill else SURF) if last else SURF, line=c, lw=1.2, r=0.1)
            T(s, x + 0.06, y, w - 0.12, 0.66, t, size=11.5, color=(end_color if last else TXT), font=SEMI,
              align="c", anchor="m")
            if not last:
                line(s, x + w + 0.01, y + 0.33, x + w + g - 0.01, y + 0.33, color=LINE2, w=1.2, arrow=True)
            x += w + g
    flow(2.45, "A TYPICAL FIX FLOW", ["Error", "Patch", "Tests pass", "Done?"], MUTED, MUTED, False)
    flow(3.85, "THE INTEGRATIONRESCUE LOOP", ["Symptom", "Investigate", "Sandbox-tested repair", "Human approves",
                                              "Business state VERIFIED"], CYAN, EMER, True)
    T(s, 8.4, 2.45, 1.9, 0.66, "stops at “tests pass”", size=11.5, color=MUTED, anchor="m")
    # loop back arrow
    line(s, 9.95, 4.55, 9.95, 4.85, color=EMER, w=1.2)
    line(s, 9.95, 4.85, 1.56, 4.85, color=EMER, w=1.2)
    line(s, 1.56, 4.85, 1.56, 4.54, color=EMER, w=1.2, arrow=True)
    T(s, 3.0, 4.9, 6, 0.3, "every repair ships with a fails-before / passes-after regression test", size=10.5,
      color=EMER, align="c")
    # exists vs could compound
    px = 10.45
    box(s, px, 1.95, 2.2, 3.05, fill=SURF, line=EMER, r=0.1)
    chip(s, px + 0.2, 2.15, "EXISTS TODAY", EMER, size=8.5)
    T(s, px + 0.2, 2.55, 1.85, 2.6, ["Cross-system business-state checks", "Independent verifier + policy layer",
                                     "5 incident families, hidden ground truth", "Regression test per repair"],
      size=10.5, color=TXT, ls=1.0, after=5)
    box(s, 0.7, 5.45, 11.95, 1.2, fill=BG2, line=AMBER, r=0.1)
    chip(s, 0.95, 5.65, "HYPOTHESIS", AMBER, size=8.5)
    T(s, 0.95, 6.0, 11.5, 0.6, "The advantage could compound: every design-partner incident becomes a new labelled "
                               "family, building integration-failure evaluation data few others have, plus connector "
                               "depth and an audit history buyers can trust. Model-agnostic by design.", size=11.5,
      color=SOFT, ls=1.1)
    footer(s, 11, "Source: COMPETITIVE_POSITIONING.md (defensibility, honest version)")
    notes(s, "The moat hypothesis is narrow and honest: verified outcomes on a growing labelled incident library.",
          "Our advantage is verified outcomes. Every incident becomes a test case with hidden ground truth, so we can "
          "prove reliability, and that library grows with every pilot. And we're model-agnostic.",
          "COMPETITIVE_POSITIONING.md defensibility table (verifier and policy: real, replicable; library: 5 families, "
          "small; connectors: none yet). scenarios/ hold hidden ground truth never shown to the agent.",
          "How does this become a business?",
          "Risk to name if asked: a coding-agent vendor or billing platform adds outcome verification. Response: depth "
          "in incident data and connectors; partner with billing platforms. The library is small today.",
          "Recording slide 8, 4:22–4:36.")


def s12(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    background(s)
    eyebrow(s, "BUSINESS MODEL")
    title(s, "Pay for a proven outcome — not another AI guess.")
    tiers = [("PLATFORM FEE", "per connected integration, monthly", "Covers monitoring of the integration and "
                                                                    "investigations.", SOFT),
             ("FEE PER VERIFIED FIX", "charged only when the verifier passes", "Nothing for DIAGNOSED or "
                                                                               "INDETERMINATE.", EMER),
             ("ENTERPRISE · LATER", "annual licence", "Verifier in the customer's cloud, SSO, audit export.", MUTED)]
    for i, (k, sub, d, c) in enumerate(tiers):
        x = 0.7 + i * 2.95
        mid = i == 1
        box(s, x, 2.0, 2.75, 3.2, fill=0x0B2A24 if mid else SURF, line=c if c != MUTED else LINE, lw=1.6 if mid else 1,
            r=0.12, dash=4 if i == 2 else None)
        chip(s, x + 0.25, 2.22, "HYPOTHESIS", AMBER, size=8.5)
        T(s, x + 0.25, 2.72, 2.35, 0.7, k, size=15, color=EMER if mid else TXT, font=HEAD, ls=1.0)
        T(s, x + 0.25, 3.45, 2.35, 0.6, sub, size=11, color=SOFT, ls=1.05)
        T(s, x + 0.25, 4.2, 2.35, 0.9, d, size=11, color=MUTED, ls=1.05)
    # measured cost inputs
    px = 9.75
    box(s, px, 2.0, 2.9, 3.2, fill=BG2, line=LINE, r=0.12)
    chip(s, px + 0.25, 2.22, "MEASURED", EMER, size=8.5)
    T(s, px + 0.25, 2.65, 2.5, 0.3, "COST INPUTS PER INVESTIGATION", size=8.5, color=MUTED, font=LABEL, spc=1)
    for i, (n, lab) in enumerate([("14.2", "model calls (mean)"), ("~47k / ~0.9k", "input / output tokens")]):
        yy = 3.0 + i * 0.8
        T(s, px + 0.25, yy, 2.5, 0.45, n, size=22, color=TXT, font=NUM)
        T(s, px + 0.25, yy + 0.44, 2.5, 0.3, lab, size=10, color=MUTED)
    T(s, px + 0.25, 4.62, 2.5, 0.55, "$0 on the free tier. Paid-tier cost not yet measured.", size=9.5, color=AMBER,
      ls=1.05)
    box(s, 0.7, 5.5, 11.95, 1.1, fill=SURF, line=LINE, r=0.1)
    T(s, 0.95, 5.5, 11.5, 1.1, [[("ROI hypothesis to test:  ", {"color": AMBER, "font": HEAD}),
                                 ("one verified fix replaces hours of cross-team tracing and a refund conversation. "
                                  "Willingness to pay is untested — design partners will tell us.", {})]], size=12.5,
      color=SOFT, anchor="m", ls=1.1)
    footer(s, 12, "Source: PRICING_AND_UNIT_ECONOMICS.md · TECHNICAL_EVIDENCE.md (live run 2 cost table)")
    notes(s, "Price the proof: the verifier makes 'resolved' countable, so pricing can follow verified outcomes.",
          "We plan to charge for outcomes: a platform fee, plus a fee per verified fix, and nothing for a guess. That "
          "pricing is a hypothesis we'll test with design partners.",
          "PRICING_AND_UNIT_ECONOMICS.md (model A outcome-based lead hypothesis; all prices are hypotheses, no price "
          "points chosen). Cost inputs measured in TECHNICAL_EVIDENCE.md, live run 2: 14.2 model calls per incident, "
          "46,805 input / 883 output tokens mean; money cost $0 on the free tier; paid-tier cost not measured.",
          "Where do we start selling?",
          "No revenue, customers, paid pilots or validated willingness to pay. Do not quote price points.",
          "Recording slide 9, 4:36–4:51.")


def s13(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    background(s)
    eyebrow(s, "GO-TO-MARKET")
    title(s, "Start where the founder has access. Then expand.")
    stops = [("EGYPT", "Founder base", "Interviews and first design partners", CYAN, True),
             ("UK", "Founder access", "Remote interviews and pilots", CYAN, True),
             ("UAE", "Championship ecosystem", "Expansion opportunity", AMBER, False),
             ("GLOBAL", "Billing platforms", "Connectors follow platforms, not borders", MUTED, False)]
    y = 2.75
    line(s, 1.2, y + 0.32, 10.2, y + 0.32, color=LINE2, w=2)
    for i, (k, a, b, c, solid) in enumerate(stops):
        x = 0.85 + i * 3.05
        box(s, x, y, 0.64, 0.64, fill=c if solid else BG, line=c, lw=2, shape=MSO_SHAPE.OVAL)
        T(s, x, y, 0.64, 0.64, str(i + 1), size=14, color=BG if solid else c, font=NUM, align="c", anchor="m")
        T(s, x, y + 0.85, 3.0, 0.45, k, size=22, color=TXT, font=NUM, spc=1)
        T(s, x, y + 1.35, 3.0, 0.3, a.upper(), size=9.5, color=c, font=LABEL, spc=1.2)
        T(s, x, y + 1.68, 2.6, 0.6, b, size=12, color=SOFT, ls=1.05)
    # steps funnel
    steps = ["Customer interviews", "Design partners", "Controlled pilots (test-mode data)", "Proven ROI",
             "Broader integrations"]
    T(s, 0.7, 5.12, 6, 0.3, "THE SEQUENCE", size=9.5, color=MUTED, font=LABEL, spc=1.5)
    x = 0.7
    widths = [2.15, 1.85, 3.35, 1.55, 2.35]
    for i, (t, w) in enumerate(zip(steps, widths, strict=True)):
        box(s, x, 5.45, w, 0.58, fill=SURF, line=CYAN if i == 0 else LINE2, lw=1.2 if i == 0 else 1, r=0.29)
        T(s, x, 5.45, w, 0.58, t, size=11.5, color=CYAN if i == 0 else SOFT, font=SEMI, align="c", anchor="m")
        if i < 4:
            line(s, x + w + 0.02, 5.74, x + w + 0.16, 5.74, color=LINE2, w=1.2, arrow=True)
        x += w + 0.18
    T(s, 0.7, 6.35, 11.9, 0.35, "All steps are planned; none has started. Based in Egypt — no UAE presence or "
                                "customers are implied.", size=10.5, color=DIM)
    footer(s, 13, "Source: GO_TO_MARKET.md · MARKET_ANALYSIS.md")
    notes(s, "A disciplined path: validate with founder access first, use the championship as the UAE door, keep the "
             "product global.",
          "I'm based in Egypt, so we start interviews and pilots there and in the UK, through my own network. This "
          "championship opens the UAE ecosystem as an expansion market. The product itself is global: connectors "
          "follow billing platforms, not borders.",
          "GO_TO_MARKET.md (phases), MARKET_ANALYSIS.md (no market size is claimed), PROBLEM_VALIDATION_PLAN.md.",
          "Here is what is built and what comes next.",
          "Do not imply a Dubai base, a UAE network or any market-size figure.",
          "Recording slide 10, 4:51–5:09.")


def s14(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    background(s)
    eyebrow(s, "ROADMAP")
    title(s, "From a measured prototype to real pilots.")
    cols = [("BUILT", EMER, True, ["Working prototype on simulated systems", "Live Gemini agent, 5 incident families",
                                   "Independent business-state verifier", "Policy, sandbox, human approval gate",
                                   "Tests in CI, public judge demo"]),
            ("NEXT", CYAN, False, ["Real read-only billing connectors", "Design-partner discovery",
                                   "Stronger code-repair reliability", "Head-to-head comparison study"]),
            ("FUTURE", MUTED, False, ["Hardened per-run isolation", "Broader integrations",
                                      "Production security", "Multimodal investigation"])]
    for i, (k, c, solid, items) in enumerate(cols):
        x = 0.7 + i * 4.08
        box(s, x, 2.0, 3.85, 4.35, fill=0x0B2A24 if solid else SURF, line=c, lw=1.5 if solid else 1, r=0.12,
            dash=None if i < 2 else 4)
        T(s, x + 0.3, 2.22, 2, 0.4, k, size=20, color=c, font=NUM, spc=2)
        tag = "DEMONSTRATED" if i == 0 else "PLANNED"
        chip(s, x + 3.85 - 0.3 - (0.22 + len(tag) * 9 * 0.0102), 2.3, tag, c, size=9)
        for j, it in enumerate(items):
            yy = 2.9 + j * 0.65
            if solid:
                check(s, x + 0.3, yy + 0.03, 0.3, EMER, fill=EMER, size=10)
            else:
                box(s, x + 0.36, yy + 0.1, 0.18, 0.18, line=c, lw=1.2, shape=MSO_SHAPE.OVAL)
            T(s, x + 0.78, yy, 2.9, 0.55, it, size=12.5, color=TXT if solid else SOFT, ls=1.0)
    T(s, 0.7, 6.5, 11.9, 0.35, "No dates: milestones follow design-partner evidence, not a calendar.", size=10.5,
      color=DIM)
    footer(s, 14, "Source: docs/NEXT_ACTIONS.md · docs/LIMITATIONS.md")
    notes(s, "Show focus: what is real today versus what comes next, without arbitrary dates.",
          "Today it's a working prototype on simulated systems with fictional data. Next come real read-only "
          "connectors, design-partner pilots, and stronger isolation for customer code.",
          "Built items are verifiable in the repo and CI (README.md, docs/PROJECT_STATUS.md); next/future from "
          "docs/NEXT_ACTIONS.md and docs/LIMITATIONS.md.",
          "Which brings me to who is building this, and what I'm asking for.",
          "Code repair is 0/5 today; per-run isolation is not built; connectors are not built.",
          "Recording slide 11, 5:09–5:20.")


def s15(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    background(s, (5.5, -3.0, 10, 10, EMER, 0.11))
    eyebrow(s, "PROVEN, NOT GUESSED", y=0.75, color=EMER)
    T(s, 0.7, 1.15, 8.2, 2.4, [[("Don't trust the green check.", {"color": TXT})],
                                [("Prove the outcome.", {"color": EMER})]], size=44, font=HEAD, ls=1.0)
    T(s, 0.72, 3.15, 7.6, 0.8, "When software breaks between systems, IntegrationRescue fixes it — and proves it.",
      size=17, color=SOFT, font=LIGHT, ls=1.1)
    # ask
    box(s, 0.7, 4.2, 7.75, 1.25, fill=SURF, line=CYAN, lw=1.2, r=0.12)
    T(s, 0.98, 4.38, 7.2, 0.3, "THE ASK", size=9.5, color=CYAN, font=LABEL, spc=2)
    T(s, 0.98, 4.68, 7.25, 0.7, "B2B SaaS design partners willing to test the workflow on fictional or test-mode "
                                "data.", size=15, color=TXT, font=HEAD, ls=1.05)
    # founder
    T(s, 0.72, 5.8, 7.6, 0.4, DATA["founder"]["name"], size=17, color=TXT, font=HEAD)
    T(s, 0.72, 6.2, 7.7, 0.6, "Founder · BSc Artificial Intelligence student, AAST (expected 2027) · AI-agent and "
                              "software developer · based in Egypt", size=11, color=MUTED, ls=1.1)
    # QR + links
    qx, qy, qd = 9.55, 1.45, 2.75
    box(s, qx - 0.18, qy - 0.18, qd + 0.36, qd + 0.36, fill=0xFFFFFF, r=0.14)
    s.shapes.add_picture(str(QR), Inches(qx), Inches(qy), Inches(qd), Inches(qd))
    T(s, qx - 0.6, qy + qd + 0.4, qd + 1.2, 0.3, "TRY THE LIVE DEMO", size=10, color=EMER, font=LABEL, align="c",
      spc=2)
    T(s, qx - 0.8, qy + qd + 0.72, qd + 1.6, 0.35, URL, size=13, color=TXT, font=LABEL, align="c")
    T(s, qx - 0.8, qy + qd + 1.15, qd + 1.6, 0.3, REPO, size=10, color=MUTED, font=MONO, align="c")
    T(s, qx - 0.8, qy + qd + 1.5, qd + 1.6, 0.3, "Judge access code provided with the submission", size=9.5,
      color=DIM, align="c")
    footer(s, 15)
    notes(s, "End on the contrast and a concrete, honest ask.",
          "I'm Ahmad Essam Abdelaziz, an artificial-intelligence student at AAST and an AI-agent developer. I built "
          "this because agents are only useful when their results can be trusted. We're looking for design partners: "
          "SaaS engineering teams willing to test the workflow on fictional or test-mode data. Judges can try the live "
          "demo at the link on screen. When software breaks between systems, IntegrationRescue fixes it, and proves "
          "it. Thank you.",
          "QR code generated locally (competition/assets/qr_demo.png) and decoded back to "
          "https://integrationrescue-demo.onrender.com. Founder facts from deck_data.json. Public demo verified "
          "2026-12-05 (docs/JUDGE_ACCESS.md).",
          "Close. Take questions; slide 8 (architecture) is the Q&A backup.",
          "No founder photo or email was provided, so none is shown (add via deck_data.json if desired). The demo "
          "needs the judge access code; it is not printed on the slide.",
          "Recording slide 12, 5:20–5:52 (founder, ask and close).")


def main() -> None:
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)
    for build in (s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13, s14, s15):
        build(prs)
    prs.core_properties.title = "IntegrationRescue — Dubai Create AI Agents Championship"
    prs.core_properties.author = DATA["founder"]["name"]
    prs.save(OUT)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
