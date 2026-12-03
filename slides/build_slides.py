"""Build slides/transfer_network.pptx: "The Football Ladder".

One picture carries the whole talk: a ladder of leagues. Players climb it (towards England),
the money falls back down, and the question is who catches it. The deck opens and closes on that ladder.

Style: cinematic football editorial. One motion-blurred match picture behind every slide
(slides/make_background.py), crisp italic Georgia headlines, muted olive / charcoal / stone / ivory.
Each slide reveals its content click by click (fade-in animations), so a slide plays like 3–5 small ones.

Run from the repo root:
    .venv/bin/python slides/build_slides.py            -> slides/transfer_network.pptx
    .venv/bin/python slides/build_slides.py --states   -> one static slide per click state (for checking)

Every number comes from the notebooks (03–06) and data/processed/headline_numbers.csv.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "slides" / "assets"
STATES = "--states" in sys.argv
OUT = ROOT / "slides" / ("transfer_network_states.pptx" if STATES else "transfer_network.pptx")

# ------------------------------------------------------------------ palette and type
CHAR = RGBColor(0x1C, 0x1D, 0x1A)
CHAR_2 = RGBColor(0x2B, 0x2C, 0x27)      # panels on the dark background
OLIVE = RGBColor(0x9A, 0xA0, 0x5E)       # accent: "earns", the real network, the answer
OLIVE_DEEP = RGBColor(0x5E, 0x63, 0x38)
STONE = RGBColor(0xB8, 0xAE, 0x96)       # secondary text, "pays"
STONE_DIM = RGBColor(0x6E, 0x6A, 0x5E)   # random baselines, rules, faded things
IVORY = RGBColor(0xF2, 0xEB, 0xDD)       # primary text
HEAD = "Georgia"                         # always italic: the crisp editorial voice
BODY = "Arial"

W, H = 13.333, 7.5
MX = 0.75

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
BLANK = prs.slide_layouts[6]


# ------------------------------------------------------------------ slide context: tracks the click each shape appears on
class Ctx:
    """Tracks, for every shape, the click on which it appears ("show") and the click on which it fades out ("hide").

    A slide is a chapter made of scenes. Inside a scene, c.click() reveals the next piece.
    c.scene() starts the next scene: on that click everything from the previous scene fades out
    and the new scene's first pieces fade in, so one slide plays like several.
    """

    def __init__(self, slide, cutoff=None):
        self.s = slide
        self.step = 0
        self.cutoff = cutoff
        self.persist = False
        self.absorb = False
        self.items: list[dict] = []
        self.notes: list[str] = []

    def click(self):
        """Everything added after this appears on the next mouse click."""
        if self.absorb:            # a new scene's first piece comes in together with its headline
            self.absorb = False
            return
        self.step += 1

    def scene(self):
        """Next click: fade out the current scene, fade in the next one."""
        live = [it for it in self.items if not it["persist"] and it["hide"] is None]
        if not live:
            return
        self.step += 1
        for it in live:
            it["hide"] = self.step
        self.absorb = True

    def reg(self, shape):
        self.items.append({"sh": shape, "show": self.step, "hide": None, "persist": self.persist})
        return shape


def _alpha(fill_parent, alpha: float):
    """Make a solid fill partly transparent (alpha 0..1)."""
    clr = fill_parent.find(".//" + qn("a:srgbClr"))
    a = etree.SubElement(clr, qn("a:alpha"))
    a.set("val", str(int(alpha * 100000)))


def rect(c, x, y, w, h, fill=CHAR_2, alpha=None, shape=MSO_SHAPE.RECTANGLE, line=None, lw=1.0):
    sh = c.s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.shadow.inherit = False
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
        if alpha is not None:
            _alpha(sh.fill._xPr, alpha)
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(lw)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = 0.5
    sh.text_frame.text = ""
    return c.reg(sh)


def text(c, x, y, w, h, paras, size=16, color=IVORY, font=BODY, italic=False, bold=False,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=None, line=1.0, after=0, rotation=0):
    """paras: str, or list of paragraphs; each paragraph is a str or a list of (text, options) runs."""
    tb = c.s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, para in enumerate(paras if isinstance(paras, list) else [paras]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line
        p.space_after = Pt(after)
        for t, o in (para if isinstance(para, list) else [(para, {})]):
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = o.get("font", font)
            f.size = Pt(o.get("size", size))
            f.italic = o.get("italic", italic)
            f.bold = o.get("bold", bold)
            f.color.rgb = o.get("color", color)
            sp = o.get("spacing", spacing)
            if sp:
                f._rPr.set("spc", str(int(sp * 100)))
    if rotation:
        tb.rotation = rotation
    return c.reg(tb)


def line(c, x1, y1, x2, y2, color=STONE_DIM, width=1.25, arrow=False, dash=None):
    ln_ = c.s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    ln_.line.color.rgb = color
    ln_.line.width = Pt(width)
    if dash:
        ln_.line.dash_style = dash
    if arrow:
        tail = etree.SubElement(ln_.line._get_or_add_ln(), qn("a:tailEnd"))
        tail.set("type", "triangle")
        tail.set("w", "med")
        tail.set("len", "med")
    return c.reg(ln_)


def polyline(c, pts, color=OLIVE, width=3.0):
    """pts in inches. A crisp native line (used for the line chart)."""
    scale = 914400  # EMU per inch
    fb = c.s.shapes.build_freeform(int(pts[0][0] * scale), int(pts[0][1] * scale), scale=1.0)
    fb.add_line_segments([(int(x * scale), int(y * scale)) for x, y in pts[1:]], close=False)
    sh = fb.convert_to_shape()
    sh.fill.background()
    sh.line.color.rgb = color
    sh.line.width = Pt(width)
    sh.shadow.inherit = False
    return c.reg(sh)


def dot(c, x, y, d, fill=OLIVE, line_color=None):
    return rect(c, x - d / 2, y - d / 2, d, d, fill=fill, shape=MSO_SHAPE.OVAL, line=line_color)


def picture(c, path, x, y, w, h):
    return c.reg(c.s.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h)))


# ------------------------------------------------------------------ recurring pieces
def new_slide(cover=False, cutoff=None):
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = CHAR
    c = Ctx(s, cutoff)
    c.persist = True
    picture(c, ASSETS / ("bg_cover.jpg" if cover else "bg_dim.jpg"), 0, 0, W, H)
    c.persist = False
    return c


def kicker(c, t, y=0.5):
    """Small spaced capitals above the headline, led by a short olive speed line."""
    line(c, MX, y + 0.11, MX + 0.45, y + 0.11, color=OLIVE, width=2)
    text(c, MX + 0.6, y, 9, 0.3, t.upper(), size=11, color=STONE, spacing=2.5)


def headline(c, t, y=0.82, size=36, w=W - 2 * MX):
    text(c, MX, y, w, 0.9, t, size=size, font=HEAD, italic=True, color=IVORY)


def number(c, slide_no):
    c.persist = True
    text(c, W - MX - 0.6, H - 0.45, 0.6, 0.25, f"{slide_no:02d}", size=10, color=STONE_DIM,
         align=PP_ALIGN.RIGHT, spacing=1.5)
    c.persist = False


def footnote(c, t, y=6.95):
    text(c, MX, y, W - 2 * MX - 1, 0.3, t, size=11, color=STONE_DIM)


def big_stat(c, x, y, w, value, label, vcolor=OLIVE, vsize=40, lsize=15, lcolor=STONE, gap=None):
    text(c, x, y, w, 0.8, value, size=vsize, font=HEAD, italic=True, color=vcolor)
    text(c, x, y + (gap if gap is not None else vsize / 72 * 1.35), w, 0.9, label, size=lsize, color=lcolor, line=1.05)


def notes(c, t):
    c.notes.append(t.strip())


# ------------------------------------------------------------------ the ladder (the deck's one picture)
L_X1, L_X2 = 3.75, 5.05              # rails
L_TOP, L_BOT = 1.95, 6.15
RUNG_Y = [2.3, 3.5, 4.7, 5.85]
LAB_X = 5.85                         # rung labels
VAL_X = 10.05                        # values / roles column
RUNGS = [("England", "Premier League and below"),
         ("Germany · France · Spain · Italy", "the rest of the Big-5"),
         ("Portugal · Netherlands · Belgium", "and Austria, Denmark: the stepping stones"),
         ("Brazil · Argentina", "South America")]
SAUDI_Y = 2.9


def ladder(c, dim_labels=False, arrows=True, labels=True):
    for x in (L_X1, L_X2):
        line(c, x, L_TOP, x, L_BOT + 0.25, color=STONE, width=2.5)
    for i, y in enumerate(RUNG_Y):
        line(c, L_X1, y, L_X2, y, color=IVORY if i != 2 else OLIVE, width=4)
    if labels:
        for (name, sub), y in zip(RUNGS, RUNG_Y):
            text(c, LAB_X, y - 0.3, 4.2, 0.4, name, size=19, font=HEAD, italic=True,
                 color=STONE if dim_labels else IVORY)
            text(c, LAB_X, y + 0.08, 4.2, 0.3, sub, size=11.5, color=STONE_DIM if dim_labels else STONE)
    if arrows:
        ladder_arrows(c)


def ladder_arrows(c, players=True, money=True):
    if players:
        line(c, L_X1 - 0.35, L_BOT + 0.2, L_X1 - 0.35, L_TOP - 0.05, color=IVORY, width=3.5, arrow=True)
        text(c, L_X1 - 1.75, L_BOT + 0.35, 1.5, 0.3, "players climb", size=13, font=HEAD, italic=True,
             color=IVORY, align=PP_ALIGN.RIGHT)
    if money:
        line(c, L_X2 + 0.35, L_TOP - 0.05, L_X2 + 0.35, L_BOT + 0.2, color=OLIVE, width=3.5, arrow=True)
        text(c, L_X2 + 0.6, L_BOT + 0.35, 1.6, 0.3, "money falls", size=13, font=HEAD, italic=True, color=OLIVE)


def saudi_branch(c, value=True):
    """Players leave the ladder sideways and never come back."""
    line(c, L_X1 - 0.35, SAUDI_Y, 2.75, SAUDI_Y, color=STONE, width=2.5, arrow=True)
    line(c, 2.6, SAUDI_Y - 0.32, 2.6, SAUDI_Y + 0.32, color=STONE, width=4)         # the dead end
    text(c, MX, SAUDI_Y - 0.5, 1.8, 0.4, "Saudi Arabia", size=19, font=HEAD, italic=True, color=IVORY)
    text(c, MX, SAUDI_Y - 0.05, 1.8, 0.6, ["a dead end:", "players go in,", "nothing comes out"] if value is not None else "",
         size=11.5, color=STONE, line=1.0)


def rung_value(c, i, value, label, earn=True, big=False):
    y = RUNG_Y[i]
    text(c, VAL_X, y - (0.42 if big else 0.32), 2.6, 0.6, value, size=30 if big else 24, font=HEAD, italic=True,
         color=OLIVE if earn else STONE, bold=big)
    text(c, VAL_X, y + 0.12, 2.6, 0.3, label, size=11.5, color=STONE)


# ------------------------------------------------------------------ simple native bar helpers
def hbars(c, x, y, w_label, w_bar, rows, vmax, bar_h=0.34, gap=0.2, fmt=lambda v: f"{v}", colors=None,
          label_size=14, value_size=14):
    """rows: list of (label, value). Bars grow from x + w_label. Returns the y below the last bar."""
    for i, (lab, v) in enumerate(rows):
        yy = y + i * (bar_h + gap)
        col = colors[i] if colors else OLIVE
        text(c, x, yy, w_label - 0.15, bar_h, lab, size=label_size, color=IVORY, align=PP_ALIGN.RIGHT,
             anchor=MSO_ANCHOR.MIDDLE)
        bw = max(w_bar * v / vmax, 0.04)
        rect(c, x + w_label, yy, bw, bar_h, fill=col)
        text(c, x + w_label + bw + 0.12, yy, 1.6, bar_h, fmt(v), size=value_size, font=HEAD, italic=True,
             color=IVORY, anchor=MSO_ANCHOR.MIDDLE)
    return y + len(rows) * (bar_h + gap)


def pair_bars(c, x, y, w, real, rnd, fmt, h=1.6, real_label="real market", rnd_label="random network"):
    """Two vertical bars: the real network (olive) next to its random twin (stone)."""
    vmax = max(real, rnd) * 1.1
    bw = w * 0.32
    for j, (v, col, lab) in enumerate([(real, OLIVE, real_label), (rnd, STONE_DIM, rnd_label)]):
        bx = x + j * (bw + w * 0.18) + w * 0.09
        bh = h * v / vmax
        rect(c, bx, y + h - bh, bw, bh, fill=col)
        text(c, bx - 0.3, y + h - bh - 0.42, bw + 0.6, 0.4, fmt(v), size=18, font=HEAD, italic=True,
             color=IVORY, align=PP_ALIGN.CENTER)
        text(c, bx - 0.4, y + h + 0.08, bw + 0.8, 0.3, lab, size=11, color=STONE, align=PP_ALIGN.CENTER)


# ------------------------------------------------------------------ animations: fade in, one group per click
def _effect(nid, sid, kind, node, delay=0):
    """One fade: kind 'in' (entrance, grpId 0) or 'out' (exit, grpId 1)."""
    if kind == "in":
        return f"""
<p:par><p:cTn id="{next(nid)}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" grpId="0" nodeType="{node}">
 <p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst>
  <p:set><p:cBhvr><p:cTn id="{next(nid)}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>
   <p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>
  </p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>
  <p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{next(nid)}" dur="450"/>
   <p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl></p:cBhvr></p:animEffect>
 </p:childTnLst></p:cTn></p:par>"""
    return f"""
<p:par><p:cTn id="{next(nid)}" presetID="10" presetClass="exit" presetSubtype="0" fill="hold" grpId="1" nodeType="{node}">
 <p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst>
  <p:animEffect transition="out" filter="fade"><p:cBhvr><p:cTn id="{next(nid)}" dur="350"/>
   <p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl></p:cBhvr></p:animEffect>
  <p:set><p:cBhvr><p:cTn id="{next(nid)}" dur="1" fill="hold"><p:stCondLst><p:cond delay="349"/></p:stCondLst></p:cTn>
   <p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>
  </p:cBhvr><p:to><p:strVal val="hidden"/></p:to></p:set>
 </p:childTnLst></p:cTn></p:par>"""


def _timing(c):
    steps = sorted({it["show"] for it in c.items if it["show"] > 0} | {it["hide"] for it in c.items if it["hide"]})
    if not steps:
        return
    P = "http://schemas.openxmlformats.org/presentationml/2006/main"
    nid = iter(range(3, 100_000))
    clicks = []
    for step in steps:
        outs = [it["sh"].shape_id for it in c.items if it["hide"] == step]
        ins = [it["sh"].shape_id for it in c.items if it["show"] == step]
        effects = []
        for sid in outs:
            effects.append(_effect(nid, sid, "out", "clickEffect" if not effects else "withEffect"))
        for sid in ins:      # when a scene changes, the new content fades in just after the old one fades out
            effects.append(_effect(nid, sid, "in", "clickEffect" if not effects else "withEffect",
                                   delay=300 if outs else 0))
        clicks.append(f"""
<p:par><p:cTn id="{next(nid)}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst><p:childTnLst>
 <p:par><p:cTn id="{next(nid)}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>
 {''.join(effects)}
 </p:childTnLst></p:cTn></p:par>
</p:childTnLst></p:cTn></p:par>""")
    bld = ""
    for it in c.items:
        if it["sh"]._element.tag != qn("p:sp"):
            continue
        if it["show"] > 0:
            bld += f'<p:bldP spid="{it["sh"].shape_id}" grpId="0" animBg="1"/>'
        if it["hide"]:
            bld += f'<p:bldP spid="{it["sh"].shape_id}" grpId="1" animBg="1"/>'
    xml = f"""<p:timing xmlns:p="{P}"><p:tnLst><p:par>
<p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>
<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>
{''.join(clicks)}
</p:childTnLst></p:cTn>
<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>
<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>
</p:seq></p:childTnLst></p:cTn></p:par></p:tnLst>
{'<p:bldLst>' + bld + '</p:bldLst>' if bld else ''}</p:timing>"""
    c.s._element.append(etree.fromstring(xml))


def _transition(c):
    P = "http://schemas.openxmlformats.org/presentationml/2006/main"
    tr = etree.fromstring(f'<p:transition xmlns:p="{P}" spd="slow"><p:fade/></p:transition>')
    c.s._element.append(tr)


def finish(c):
    """Write the speaker notes. States mode: keep only what is visible at the cutoff click.
    Normal mode: write the click animations."""
    c.s.notes_slide.notes_text_frame.text = "\n\n".join(c.notes)
    if c.cutoff is not None:
        for it in c.items:
            if it["show"] > c.cutoff or (it["hide"] is not None and it["hide"] <= c.cutoff):
                it["sh"]._element.getparent().remove(it["sh"]._element)
        return
    _transition(c)
    _timing(c)


# ==================================================================================== the slides
GENERIC_RUNGS = [("The top", "highest prestige: where careers end up"),
                 ("The big leagues", "strong clubs that buy, and sometimes sell on"),
                 ("The stepping stones", "where players pass through on the way up"),
                 ("Where talent starts", "academies and smaller leagues")]


def rung_label(c, i, name=None, sub=None, dim=False):
    n, s = RUNGS[i] if name is None else (name, sub)
    y = RUNG_Y[i]
    text(c, LAB_X, y - 0.3, 4.2, 0.4, n, size=19, font=HEAD, italic=True, color=STONE if dim else IVORY)
    text(c, LAB_X, y + 0.08, 4.2, 0.3, s, size=11.5, color=STONE_DIM if dim else STONE)


def tagline(c, label, body, x, y, w, h=0.9, size=15):
    """'RQ1  The middle rungs profit.' : a small olive label followed by an italic sentence."""
    text(c, x, y, w, h, [[(label + "  ", {"color": OLIVE, "font": BODY, "size": 11, "italic": False, "spacing": 2}),
                          (body, {})]], size=size, font=HEAD, italic=True, line=1.05)


def s01_cover(c):
    kicker(c, "Social and Technological Networks", y=2.0)
    text(c, MX, 2.45, 11.5, 1.4, "The Football Ladder", size=72, font=HEAD, italic=True)
    text(c, MX, 3.85, 7.6, 1.0, "Who profits from the €69bn transfer market around Europe’s top leagues?", size=24,
         font=HEAD, italic=True, color=STONE)
    line(c, MX, 5.05, MX + 0.45, 5.05, color=OLIVE, width=2)
    text(c, MX, 5.2, 6, 0.4, "Khaled Elsissi", size=16, color=IVORY, spacing=1)
    text(c, MX, 5.55, 6, 0.4, "Transfermarkt data · 2015/16 – 2025/26", size=13, color=STONE)
    notes(c, """
[0:00 – 0:00]
Hello. My project looks at the transfer market around Europe's top leagues as a network.
""")


def s02_picture(c):
    kicker(c, "The idea")
    headline(c, "Players climb. Money falls.")
    ladder(c, arrows=False, labels=False)
    for i, (n, s) in enumerate(GENERIC_RUNGS):
        rung_label(c, i, n, s)
    c.click()
    ladder_arrows(c, money=False)
    c.click()
    ladder_arrows(c, players=False)
    c.click()
    text(c, MX, 3.0, 2.6, 2.6, ["Who sits where?", "", "And who catches", "the money on", "the way down?"],
         size=22, font=HEAD, italic=True, color=OLIVE, line=1.05)
    notes(c, """
[0:00 – 0:00]
Picture the transfer market as a ladder. At the top, the clubs where careers end up. Then the big leagues. Then the stepping stones, where players pass through. And at the bottom, where talent starts. I won't say yet who is where.
[click] Players climb this ladder.
[click] And with every step up, the money falls back down.
[click] So: who sits where, and who catches the money?
""")


def s03_questions(c):
    kicker(c, "Three questions")
    headline(c, "Three questions about the ladder")
    qs = [("1", "Who sits where on the ladder, and who profits?", "Why can the top pay, and is it getting more unequal?"),
          ("2", "Is there a business behind the passion?", "Who are the middlemen, and what changed after COVID?"),
          ("3", "What makes two clubs trade?", "Which patterns repeat, and can we predict the next deal?")]
    for i, (n_, q, sub) in enumerate(qs):
        c.click()
        y = 2.2 + i * 1.45
        text(c, MX, y - 0.1, 0.9, 1.0, n_, size=54, font=HEAD, italic=True, color=OLIVE)
        text(c, MX + 1.0, y, 10.5, 0.6, q, size=28, font=HEAD, italic=True)
        text(c, MX + 1.0, y + 0.62, 10.8, 0.4, sub, size=15, color=STONE)
    notes(c, """
[0:00 – 0:00]
Three questions.
[click] Who sits where on the ladder, and who profits?
[click] Is there a business behind the passion?
[click] And what makes two clubs trade?
""")


def s04_network(c):
    kicker(c, "From data to network")
    headline(c, "Clubs are dots. Transfers are arrows.")
    c.click()
    # schematic: seller -> buyer, money back
    ax, bx, yy = 2.3, 7.3, 3.15
    for x, lab in [(ax, "selling club"), (bx, "buying club")]:
        dot(c, x, yy, 0.9, fill=CHAR_2, line_color=IVORY)
        text(c, x - 1.2, yy + 0.6, 2.4, 0.3, lab, size=14, font=HEAD, italic=True, align=PP_ALIGN.CENTER)
    line(c, ax + 0.55, yy - 0.12, bx - 0.55, yy - 0.12, color=IVORY, width=3, arrow=True)
    text(c, ax + 0.6, yy - 0.55, bx - ax - 1.2, 0.3, "the player", size=14, color=IVORY, align=PP_ALIGN.CENTER)
    c.click()
    line(c, bx - 0.55, yy + 0.14, ax + 0.55, yy + 0.14, color=OLIVE, width=3, arrow=True)
    text(c, ax + 0.6, yy + 0.25, bx - ax - 1.2, 0.3, "the fee goes back", size=14, color=OLIVE, align=PP_ALIGN.CENTER)
    text(c, 8.6, 2.55, 4.0, 1.4, ["Directed: the arrow has a direction.", "Weighted: the bigger the fee,",
                                  "the heavier the arrow."], size=15, color=STONE, line=1.15)
    c.click()
    for i, (v, l) in enumerate([("10,709", "paid transfers"), ("1,476", "clubs"), ("€69.4bn", "in fees"),
                                ("4×", "bigger market: €2.7bn → €10.9bn a season")]):
        big_stat(c, MX + i * 3.0, 4.85, 2.8, v, l, vsize=36, lsize=14)
    footnote(c, "Transfermarkt (dcaribou dataset) · 14 top-flight European leagues and every club they trade with · "
                "11 seasons, 2015/16 – 2025/26 · only transfers with a fee")
    notes(c, """
[0:00 – 0:00]
How do I make it a network?
[click] Each club is a dot, each transfer an arrow from seller to buyer, following the player.
[click] The fee goes the other way: a directed network, weighted by money.
[click] Eleven seasons of Transfermarkt data for Europe's top leagues: almost eleven thousand paid transfers, fifteen hundred clubs, sixty-nine billion euros.
""")


def s04b_whole(c):
    kicker(c, "The whole network")
    headline(c, "Every paid transfer, all at once")
    c.click()
    picture(c, ASSETS / "network_full.png", 4.75, 1.45, 8.3, 5.93)
    text(c, MX, 2.0, 4.1, 1.6, [[("●  ", {"color": IVORY, "size": 20}), ("a club: the bigger the dot, the more money it moved", {})],
                                [("—  ", {"color": IVORY, "size": 20}), ("a link: the thicker and brighter, the bigger the fees", {})]],
         size=15, color=STONE, line=1.1, after=10)
    c.click()
    groups = [("England", IVORY), ("Germany · France · Spain · Italy", STONE),
              ("Portugal · Netherlands · Belgium · Austria · Denmark", OLIVE),
              ("Brazil · Argentina and South America", RGBColor(0xC9, 0xA8, 0x6A)), ("everyone else", STONE_DIM)]
    y = 3.55
    for lab, col in groups:
        dot(c, MX + 0.1, y + 0.11, 0.17, fill=col)
        text(c, MX + 0.35, y, 3.6, 0.5, lab, size=12.5, color=IVORY, line=1.0)
        y += 0.56 if len(lab) > 40 else 0.34
    c.click()
    text(c, MX, 5.45, 3.9, 1.3, "The market around Europe's top leagues: 14 leagues in the data, plus every club they "
         "trade with, from 32 countries.", size=16, font=HEAD, italic=True, color=OLIVE, line=1.1)
    footnote(c, "Paid transfers 2015/16 – 2025/26 · 1,476 clubs · 9,221 links · €69.4bn · layout: spring (force-directed)")
    notes(c, """
Here is the whole network.
[click] Every dot is a club, bigger when it moved more money. Every line is a link, thicker when the fees were bigger.
[click] The colours are country groups.
[click] This is the market around Europe's top leagues: the fourteen leagues in my data, and every club they trade with. The heavy links knot together in the centre; talent comes in from the edges.
""")


def s06_routes(c):
    kicker(c, "RQ1 · Who is at the top?")
    headline(c, "All six biggest routes lead to England")
    c.click()
    rows = [("Bundesliga → Premier League", 2.84), ("Ligue 1 → Premier League", 2.65), ("Serie A → Premier League", 2.11),
            ("LaLiga → Premier League", 2.09), ("Liga Portugal → Premier League", 1.23),
            ("Eredivisie → Premier League", 1.02), ("LaLiga → Serie A", 0.93)]
    hbars(c, MX, 2.05, 3.55, 3.1, rows, 2.84, bar_h=0.4, gap=0.22, fmt=lambda v: f"€{v:.1f}bn",
          colors=[OLIVE] * 6 + [STONE_DIM], label_size=14)
    footnote(c, "All fees paid along each route between leagues, 2015/16 – 2025/26 · PageRank on the 2022–26 network")
    c.click()
    text(c, 9.0, 2.0, 3.8, 0.3, "USING PAGERANK", size=10.5, color=OLIVE, spacing=2.5)
    big_stat(c, 9.0, 2.35, 3.8, "6 of 10", "most prestigious clubs are English (13 of the top 20)", vsize=48)
    c.click()
    text(c, 9.0, 4.55, 3.8, 1.4, "England is the top of the ladder.", size=26, font=HEAD, italic=True, color=IVORY, line=1.05)
    notes(c, """
Who is at the top? I followed the money along the links between leagues.
[click] All six biggest routes end in the Premier League.
[click] Then I used PageRank, which ranks a club high when important clubs sell to it. Six of the ten most prestigious clubs are English.
[click] So England is the top of the ladder.
""")


def s07_structure(c):
    kicker(c, "RQ1 · Is it really a ladder?")
    headline(c, "Using PageRank: the market runs one way, up")
    cw = (W - 2 * MX - 0.8) / 2
    xs = [MX, MX + cw + 0.8]
    c.click()
    text(c, xs[0], 1.95, cw, 0.5, "One way: up", size=28, font=HEAD, italic=True, color=OLIVE)
    text(c, xs[0], 2.55, cw, 0.6, "Players move to a club with more prestige, and almost never come back.",
         size=14, color=STONE, line=1.1)
    big_stat(c, xs[0], 3.45, cw, "55%", "of transfers go up to a club with higher PageRank, carrying 63% of the money",
             vsize=54, lsize=14)
    big_stat(c, xs[0], 5.1, cw, "2–5%", "of transfers ever go back the other way", vsize=54, lsize=14)
    c.click()
    text(c, xs[1], 1.95, cw, 0.5, "One market", size=28, font=HEAD, italic=True, color=OLIVE)
    text(c, xs[1], 2.55, cw, 0.6, "How many transfers apart are two clubs, on average? Compared with a random network.",
         size=14, color=STONE, line=1.1)
    pair_bars(c, xs[1], 3.55, 2.7, 4.34, 4.46, lambda v: f"{v:.1f} steps", h=1.9,
              rnd_label="random network")
    text(c, xs[1] + 2.95, 3.5, cw - 2.95, 2.4,
         [[("The random network (Erdős–Rényi): ", {"color": IVORY}),
           ("the same 661 clubs and 1,497 links, but every link drawn by chance. It is the yardstick: what the real "
            "market shares with it is nothing special.", {})]], size=12.5, color=STONE, line=1.1)
    c.click()
    text(c, xs[1], 6.25, cw, 0.6, "As close as chance: one connected market, not separate regional ones.",
         size=17, font=HEAD, italic=True, color=OLIVE, line=1.05)
    footnote(c, "2025/26 · average shortest path between clubs, real network vs Erdős–Rényi network of the same size")
    notes(c, """
Is it really a ladder? I used PageRank again.
[click] Fifty-five percent of transfers go up to a club with higher PageRank, and almost none come back.
[click] Is it one ladder or several separate markets? I compared it with a random network, called Erdős–Rényi: the same number of clubs and links, but every link drawn by chance. Any two real clubs are 4.3 transfers apart; in the random network, 4.5.
[click] So the real market is as connected as pure chance: one ladder, not separate regional markets.
""")


def s08_who_profits(c):
    kicker(c, "RQ1 · Who sits where?")
    headline(c, "Now the names, and the money on each rung")
    ladder(c, labels=False)
    text(c, VAL_X, 1.6, 3.0, 0.3, "MONEY IN − OUT, 2022–26", size=10, color=STONE_DIM, spacing=1.5)
    for i, (v, lab, earn, big) in enumerate([("−€5.0bn", "pays the most, by far", False, False),
                                             ("+€1.4bn", "earns a little", True, False),
                                             ("+€3.3bn", "earns the most", True, True),
                                             ("+€1.0bn", "earns", True, False)]):
        c.click()
        rung_label(c, i)
        rung_value(c, i, v, lab, earn=earn, big=big)
    c.click()
    saudi_branch(c)
    text(c, MX, SAUDI_Y + 0.75, 1.9, 0.5, "−€1.8bn", size=24, font=HEAD, italic=True, color=STONE)
    notes(c, """
Who sits where? I added up the weights on each club's arrows: money in minus money out, for the last four seasons.
[click] At the top, England: minus five billion.
[click] Germany, France, Spain and Italy earn a little.
[click] The stepping stones, Portugal, the Netherlands, Belgium, earn the most: 3.3 billion.
[click] South America, one billion.
[click] And on the side, Saudi Arabia: a big new buyer since 2023, but a dead end. Players go in and don't come out.
""")


def s09b_england(c):
    kicker(c, "RQ1 · Why can England pay?")
    headline(c, "England invests in talent from everywhere")
    c.click()
    big_stat(c, MX, 2.0, 3.6, "€13.4bn", "spent by English clubs on 694 players in 2022–26", vsize=48)
    c.click()
    big_stat(c, MX + 4.0, 2.0, 3.6, "27", "countries English clubs bought from: 464 players from abroad", vsize=48)
    c.click()
    big_stat(c, MX + 8.0, 2.0, 3.6, "20 of 20", "Premier League clubs spent over €50m in 2025/26 (7 in 2015/16)", vsize=48)
    c.click()
    line(c, MX, 4.45, W - MX, 4.45, color=STONE_DIM, width=1)
    text(c, MX, 4.6, 6, 0.3, "OUTSIDE MY DATA", size=10.5, color=OLIVE, spacing=2.5)
    text(c, MX, 5.0, W - 2 * MX, 1.5, "The bill is paid by money this network cannot see: TV rights, sponsors, prize money. "
         "The spending brings in talent from everywhere, and that talent is what makes it the league the world watches.",
         size=21, font=HEAD, italic=True, line=1.12)
    notes(c, """
So why can England keep paying?
[click] 13.4 billion in four seasons,
[click] on players from 27 countries.
[click] Every Premier League club now spends over fifty million.
[click] They lose on transfers but earn it back from money my network cannot see: TV rights, sponsors, prizes. That talent is why it is the league everyone watches.
""")


def _season_axis(c, x0, x1, y1):
    px = lambda i: x0 + (x1 - x0) * i / 10
    line(c, x0, y1 + 0.05, x1, y1 + 0.05, color=STONE_DIM, width=1)
    for i, yr in [(0, "2015/16"), (5, "2020/21"), (10, "2025/26")]:
        text(c, px(i) - 0.6, y1 + 0.15, 1.2, 0.3, yr, size=11, color=STONE, align=PP_ALIGN.CENTER)
    return px


def s10_inequality(c):
    kicker(c, "RQ1 · More unequal?")
    headline(c, "No: the money spreads out")
    spend = [0.398, 0.337, 0.404, 0.331, 0.311, 0.308, 0.274, 0.314, 0.301, 0.245, 0.265]
    recv = [0.296, 0.238, 0.310, 0.233, 0.251, 0.239, 0.252, 0.222, 0.201, 0.194, 0.198]
    x0, x1, y0, y1, vmin, vmax = MX + 0.9, 7.5, 2.0, 5.45, 0.15, 0.45
    px = _season_axis(c, x0, x1, y1)
    py = lambda v: y1 - (y1 - y0) * (v - vmin) / (vmax - vmin)
    c.click()
    polyline(c, [(px(i), py(v)) for i, v in enumerate(spend)], color=OLIVE, width=3.5)
    text(c, px(0) - 0.85, py(spend[0]) - 0.22, 0.75, 0.4, "40%", size=20, font=HEAD, italic=True, color=OLIVE)
    text(c, px(10) + 0.12, py(spend[10]) - 0.2, 1.0, 0.4, "27%", size=20, font=HEAD, italic=True, color=OLIVE)
    text(c, px(2) + 0.1, py(0.43) - 0.1, 3.5, 0.3, "spent by the 10 biggest buyers", size=12.5, color=OLIVE)
    big_stat(c, 8.95, 1.85, 3.8, "40% → 27%", "of all spending came from the 10 biggest buyers", vsize=30, gap=0.6)
    c.click()
    polyline(c, [(px(i), py(v)) for i, v in enumerate(recv)], color=STONE, width=3.5)
    text(c, px(0) - 0.85, py(recv[0]) - 0.22, 0.75, 0.4, "30%", size=20, font=HEAD, italic=True, color=STONE)
    text(c, px(10) + 0.12, py(recv[10]) - 0.2, 1.0, 0.4, "20%", size=20, font=HEAD, italic=True, color=STONE)
    text(c, px(4) - 0.3, py(0.16) - 0.1, 3.5, 0.3, "earned by the 10 biggest sellers", size=12.5, color=STONE)
    big_stat(c, 8.95, 3.1, 3.8, "30% → 20%", "of all sales income went to the 10 biggest sellers", vsize=30, vcolor=STONE, gap=0.6)
    c.click()
    big_stat(c, 8.95, 4.35, 3.8, "1 in 3", "euros is spent by the Premier League, every season: stable, not growing",
             vsize=30, vcolor=IVORY, gap=0.6)
    c.click()
    line(c, MX, 6.05, W - MX, 6.05, color=STONE_DIM, width=1)
    text(c, MX, 6.15, W - 2 * MX, 0.8, "Big money did not make the market more unequal. Saudi Arabia spent €1.9bn, but nothing "
         "flows back out, so the network barely changed. The money spread out instead of piling up in a few clubs.",
         size=16, font=HEAD, italic=True, color=OLIVE, line=1.05)
    footnote(c, "Share of each season's total transfer spending or income (weighted out- and in-degree) · "
                "Saudi clubs 2023–26: €1.9bn in, €0.08bn out", y=7.0)
    notes(c, """
Is it getting more unequal? I measured how much of the money sits on the arrows of the biggest clubs.
[click] The ten biggest buyers paid forty percent of all fees in 2015. Now twenty-seven.
[click] The ten biggest sellers went from thirty to twenty percent.
[click] And the Premier League pays one euro in three, every season, not more.
[click] So big money did not make the market more unequal. Saudi Arabia spent 1.9 billion, but nothing flows back out, so the network barely changed. The money spread out instead of piling up in a few clubs.
""")


def s13_middlemen(c):
    kicker(c, "RQ2 · Using betweenness")
    headline(c, "The middlemen: buy from one club, sell to the next")
    text(c, MX, 1.6, 11.8, 0.4, "Betweenness = how often a club sits on the paths between other clubs.", size=14, color=STONE)
    clubs = [("Benfica", 261), ("Feyenoord", 150), ("Shakhtar", 60), ("Krasnodar", 9), ("Vit. Guimarães", 64),
             ("Midtjylland", 38), ("Copenhagen", 55), ("Gent", 63), ("Hellas Verona", 107), ("Ajax", 253)]
    c.click()
    text(c, MX, 2.2, 4.2, 0.3, "TODAY'S TOP 10 · MONEY IN − OUT (€M)", size=10.5, color=OLIVE, spacing=2)
    for j, (cl, v) in enumerate(clubs):
        y = 2.6 + j * 0.36
        text(c, MX, y, 0.35, 0.32, f"{j + 1}", size=12, color=STONE_DIM)
        text(c, MX + 0.35, y - 0.03, 2.3, 0.34, cl, size=16, font=HEAD, italic=True)
        text(c, MX + 2.45, y - 0.02, 1.1, 0.34, f"+{v}", size=15, font=HEAD, italic=True, color=OLIVE, align=PP_ALIGN.RIGHT)
    c.click()
    big_stat(c, 5.3, 2.2, 3.4, "+€54m", "typical earnings of a middleman today…", vsize=54, gap=0.95)
    big_stat(c, 5.3, 4.1, 3.4, "+€11m", "…and of all other clubs", vsize=54, vcolor=STONE, gap=0.95)
    c.click()
    big_stat(c, 9.3, 2.2, 3.4, "74%", "of the middlemen earn more than they spend", vsize=44)
    big_stat(c, 9.3, 4.1, 3.4, "29%", "play in the Big-5 leagues: most are stepping stones, like Benfica, Feyenoord and Ajax",
             vsize=44, vcolor=IVORY)
    footnote(c, "2022–26 · middlemen = the 10% of clubs with the highest betweenness · typical = median")
    notes(c, """
Is there a business behind the passion? I used betweenness: it finds the clubs that sit in between, buying from one club and selling to the next.
[click] Today's top middlemen: Benfica, Feyenoord, Ajax. All ten earn money.
[click] A typical middleman earns fifty-four million, against eleven for everyone else.
[click] Three in four earn, and most are not in the big five: they are the stepping stones.
""")


def s12b_business(c):
    kicker(c, "RQ2 · Following the money")
    headline(c, "Behind the passion: a resale business")
    c.click()
    big_stat(c, MX, 1.95, 5.2, "+€9.5bn", "3,698 players were bought and later sold on by the same club: €25.7bn paid, "
             "€35.3bn received. Typically kept 2 years and sold for a third more.", vsize=60, gap=1.05, lsize=14)
    rows = [("Stepping stones", 2.16, "65%"), ("Elsewhere", 1.51, "64%"),
            ("Rest of the Big-5", 1.36, "56%"), ("England", 1.10, "50%")]
    text(c, 6.9, 1.95, 5.8, 0.6, ["MONEY BACK FOR EVERY €1 PAID"], size=10, color=STONE_DIM, spacing=1.5)
    for k, (lab, v, more) in enumerate(rows):
        c.click()
        y = 2.45 + k * 0.72
        text(c, 6.9, y, 2.0, 0.45, lab, size=14, color=IVORY, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
        rect(c, 9.05, y + 0.05, 1.2 * v, 0.36, fill=OLIVE if k == 0 else (STONE if k == 3 else STONE_DIM))
        text(c, 9.05 + 1.2 * v + 0.1, y - 0.05, 1.0, 0.55, f"€{v:.2f}", size=18, font=HEAD, italic=True,
             anchor=MSO_ANCHOR.MIDDLE)
    c.click()
    text(c, MX, 5.6, W - 2 * MX, 0.9, "Find talent, buy cheap, develop, sell up the ladder: the stepping stones double "
         "their money. The top barely makes any.", size=21, font=HEAD, italic=True, color=OLIVE, line=1.1)
    footnote(c, "Fees only: wages, training and agent costs are not in the data, so this is not profit · "
                "academy players not counted")
    notes(c, """
So I followed the players through those clubs.
[click] 3,698 players were bought and later sold on by the same club, for nine and a half billion more than they cost.
[click] The stepping stones get 2.16 euros back for every euro.
[click] Elsewhere, 1.51.
[click] Germany, France, Spain and Italy, 1.36.
[click] England, 1.10.
[click] Find talent, buy cheap, develop, sell up: the stepping stones double their money.
""")


def s14_dortmund(c):
    kicker(c, "RQ2 · An example")
    headline(c, "Dortmund: buy young, sell high")
    rows = [("Dembélé", 35, 148), ("Bellingham", 30.2, 127), ("Sancho", 20.6, 85), ("Pulisic", 0, 64),
            ("Aubameyang", 13, 63.8), ("Haaland", 20, 60), ("Gittens", 0, 56), ("Mkhitaryan", 27.5, 42),
            ("Hummels", 4.2, 35), ("Füllkrug", 17.2, 27), ("Gündoğan", 5.5, 27), ("Malen", 30, 25)]
    x0, xs, y0, rh, vmax = MX + 1.7, 5.3, 2.3, 0.37, 150
    px = lambda v: x0 + xs * v / vmax
    line(c, x0, y0 - 0.25, x0, y0 + len(rows) * rh - 0.15, color=STONE_DIM, width=1)
    text(c, x0 - 0.1, 1.75, 2.5, 0.3, "● paid", size=12, color=STONE)
    text(c, x0 + 1.1, 1.75, 2.5, 0.3, "● sold for (€m)", size=12, color=OLIVE)
    for i, (name, paid, sold) in enumerate(rows):
        if i in (0, 6):
            c.click()
        y = y0 + i * rh
        text(c, MX, y - 0.16, 1.55, 0.32, name, size=14, font=HEAD, italic=True, align=PP_ALIGN.RIGHT,
             anchor=MSO_ANCHOR.MIDDLE)
        line(c, px(paid), y, px(sold), y, color=STONE_DIM, width=3)
        dot(c, px(paid), y, 0.17, fill=STONE)
        dot(c, px(sold), y, 0.21, fill=OLIVE)
        text(c, px(max(paid, sold)) + 0.18, y - 0.16, 1.6, 0.32,
             f"{sold:.0f}" + ("  (paid 30: a loss)" if sold < paid else ""), size=12.5, font=HEAD, italic=True,
             color=IVORY, anchor=MSO_ANCHOR.MIDDLE)
        if paid == 0:
            text(c, px(paid) + 0.18, y - 0.16, 1.3, 0.32, "academy", size=10, color=STONE, anchor=MSO_ANCHOR.MIDDLE)
    c.click()
    big_stat(c, 8.9, 2.0, 3.9, "+€587m", "61 players sold for €1.06bn. Dortmund had paid €0.47bn for them.", vsize=46)
    c.click()
    big_stat(c, 8.9, 4.05, 3.9, "€849m", "of its sales went to England (€515m) and Spain (€334m): up the ladder", vsize=40,
             vcolor=IVORY)
    footnote(c, "Paid = Dortmund's last fee for the player before the sale · 2015/16 – 2025/26")
    notes(c, """
One club shows the business well: Dortmund.
[click] Dembélé: 35 million in, 148 out. Bellingham: 30 in, 127 out.
[click] Some came from the academy, and only Malen was sold at a loss.
[click] In total: 1.06 billion in sales, for players that cost 0.47 billion.
[click] And the buyers sit higher on the ladder: England and Spain.
""")


def s14a_covid_dip(c):
    kicker(c, "RQ2 · Something strange happened")
    headline(c, "Then COVID hit, and clubs stopped spending")
    # spending per season by buyer group, €bn (notebook 06)
    eng = [1.07, 1.33, 1.97, 1.50, 1.76, 1.52, 1.66, 3.25, 3.07, 2.99, 4.12]
    big = [1.24, 1.78, 2.60, 2.97, 4.33, 2.14, 2.21, 2.81, 3.70, 3.70, 3.79]
    tot = [2.67, 3.55, 5.19, 5.21, 7.14, 4.41, 4.82, 7.33, 9.30, 8.93, 10.85]
    x0, yb, bw, gap, k = MX + 0.2, 6.25, 0.5, 0.17, 0.36
    bx = lambda i: x0 + i * (bw + gap)
    text(c, MX, 1.6, 8, 0.3, [[("■ ", {"color": IVORY}), ("England    ", {}), ("■ ", {"color": STONE}),
                              ("Germany · France · Spain · Italy    ", {}), ("■ ", {"color": STONE_DIM}), ("everyone else", {})]],
         size=12, color=STONE)
    text(c, MX, 1.95, 6, 0.3, "SPENDING PER SEASON, €BN", size=10, color=STONE_DIM, spacing=1.5)
    line(c, x0 - 0.1, yb, bx(10) + bw + 0.1, yb, color=STONE_DIM, width=1)
    for i in range(11):
        text(c, bx(i) - 0.15, yb + 0.08, bw + 0.3, 0.3, f"{15 + i}/{16 + i}", size=10.5, color=STONE, align=PP_ALIGN.CENTER)

    def bars(rng):
        for i in rng:
            y = yb
            for v, col in [(eng[i], IVORY), (big[i], STONE), (tot[i] - eng[i] - big[i], STONE_DIM)]:
                rect(c, bx(i), y - v * k, bw, v * k - 0.02, fill=col)
                y -= v * k
            if i in (4, 5, 10):
                text(c, bx(i) - 0.3, y - 0.36, bw + 0.6, 0.3, {4: "€7.1bn", 5: "€4.4bn", 10: "€10.9bn"}[i], size=13, font=HEAD, italic=True,
                     color=IVORY, align=PP_ALIGN.CENTER)
    c.click()
    bars(range(5))
    big_stat(c, 9.0, 1.95, 3.8, "€2.7bn → €7.1bn", "the market grew every season until 2019/20", vsize=30, vcolor=IVORY, gap=0.6)
    c.click()
    rect(c, bx(5) - 0.08, 2.3, 2 * bw + gap + 0.16, yb - 2.3, fill=OLIVE, alpha=0.12)
    text(c, bx(5) - 0.08, 2.3, 2 * bw + gap + 0.16, 0.3, "COVID", size=10, color=OLIVE, spacing=2, align=PP_ALIGN.CENTER)
    bars(range(5, 7))
    big_stat(c, 9.0, 3.3, 3.8, "Halved", "Germany, France, Spain and Italy: €4.3bn → €2.1bn in one season. "
             "England: €1.8bn → €1.5bn.", vsize=30, gap=0.6)
    c.click()
    bars(range(7, 11))
    big_stat(c, 9.0, 4.95, 3.8, "€10.9bn", "a record by 2025/26. England led the way back: 44% of all spending in 2022/23.",
             vsize=30, vcolor=IVORY, gap=0.6)
    footnote(c, "Paid transfer fees by the buying club's country, per season")
    notes(c, """
Then something strange happened.
[click] The market grew every single season, from 2.7 to 7.1 billion.
[click] Then COVID hit, and clubs stopped spending. Germany, France, Spain and Italy halved their spending in one season. England barely slowed down.
[click] When the money came back, it came back bigger than ever, and England led the way.
""")


def s14c_covid_what(c):
    kicker(c, "RQ2 · What changed after COVID?")
    headline(c, "After COVID, the ladder got a new shape")
    eras = ["2015–19", "2019–22", "2022–26"]
    cw, gapc = 3.6, 0.5
    xs = [MX + j * (cw + gapc) for j in range(3)]
    yb, hmax = 5.3, 2.3

    def vbars(x, vals, vmax, fmt, cols):
        bw = 0.75
        for j, (v, col) in enumerate(zip(vals, cols)):
            bxx = x + 0.2 + j * (bw + 0.35)
            hh = hmax * v / vmax
            rect(c, bxx, yb - hh, bw, hh, fill=col)
            text(c, bxx - 0.3, yb - hh - 0.38, bw + 0.6, 0.35, fmt(v), size=16, font=HEAD, italic=True, color=IVORY,
                 align=PP_ALIGN.CENTER)
            text(c, bxx - 0.3, yb + 0.08, bw + 0.6, 0.3, eras[j], size=10.5, color=STONE, align=PP_ALIGN.CENTER)
        line(c, x + 0.1, yb, x + 3.45, yb, color=STONE_DIM, width=1)

    c.click()
    text(c, xs[0], 1.75, cw, 0.6, "Germany, France, Spain and Italy's share of all spending", size=14, color=IVORY, line=1.05)
    vbars(xs[0], [52, 53, 39], 60, lambda v: f"{v}%", [STONE, STONE, OLIVE])
    c.click()
    text(c, xs[1], 1.75, cw, 0.6, "Net transfer balance, €bn: from payers to earners", size=14, color=IVORY, line=1.05)
    zx, kk = xs[1] + 1.55, 2.6
    line(c, zx, 2.7, zx, 5.4, color=STONE_DIM, width=1)
    for j, (lab, v, col) in enumerate([("Germany 2015–19", -0.08, STONE), ("Germany 2022–26", 0.57, OLIVE),
                                       ("Spain 2015–19", -0.15, STONE), ("Spain 2022–26", 0.39, OLIVE)]):
        y = 2.85 + j * 0.62 + (0.15 if j >= 2 else 0)
        w = abs(v) * kk
        rect(c, zx if v > 0 else zx - w, y, w, 0.36, fill=col)
        text(c, xs[1] - 0.1, y - 0.33, 1.6, 0.3, lab, size=10.5, color=STONE)
        text(c, zx + (w if v > 0 else 0) + 0.1, y - 0.02, 1.0, 0.4, f"{v:+.2f}".replace("-", "−"), size=15,
             font=HEAD, italic=True, color=IVORY, anchor=MSO_ANCHOR.MIDDLE)
    c.click()
    text(c, xs[2], 1.75, cw, 0.6, "Share of South America's sales that go straight to England", size=14, color=IVORY, line=1.05)
    vbars(xs[2], [11, 11, 32], 40, lambda v: f"{v}%", [STONE, STONE, OLIVE])
    c.click()
    text(c, MX, 5.95, W - 2 * MX, 0.6, [[("Middlemen (betweenness): ", {"color": STONE, "font": BODY, "italic": False, "size": 14}),
                                         ("No. 1 went from Juventus, a rich club, to Benfica, a selling club.", {})]],
         size=20, font=HEAD, italic=True, color=OLIVE)
    footnote(c, "Shares of all paid transfer fees in each period · middlemen = top 10% by betweenness")
    notes(c, """
And when the money came back, it flowed differently.
[click] Germany, France, Spain and Italy went from half of all spending to 39 percent.
[click] Germany and Spain turned from payers into earners.
[click] England now buys straight from South America: a third of its sales, up from a tenth.
[click] And with betweenness, the top middleman went from Juventus, a rich club, to Benfica, a selling club.
""")


def s14d_covid_why(c):
    kicker(c, "RQ2 · What changed after COVID?")
    headline(c, "Why? My reading of it")
    reasons = [("1", "COVID emptied the stadiums.", "Clubs without England's TV money had to sell to survive. Barcelona is the famous case."),
               ("2", "England kept spending, under new rules.", "Since 2021 (Brexit), English clubs need work-permit points for "
                "foreign signings and cannot sign EU players under 18."),
               ("3", "So England skips rungs.", "It buys directly from the stepping stones and even South America. "
                "The rich middlemen lost their in-between role; the selling clubs took it over.")]
    for k, (n_, h_, b_) in enumerate(reasons):
        c.click()
        y = 1.95 + k * 1.45
        text(c, MX, y - 0.1, 0.8, 1.0, n_, size=48, font=HEAD, italic=True, color=OLIVE)
        text(c, MX + 0.9, y, 11, 0.5, h_, size=25, font=HEAD, italic=True)
        text(c, MX + 0.9, y + 0.55, 11, 0.7, b_, size=14.5, color=STONE, line=1.1)
    footnote(c, "The data shows when the network changed, not why: these reasons are my interpretation, using football context outside the data")
    notes(c, """
Why? The data shows when, not why, so this is my reading.
[click] COVID emptied the stadiums: clubs without England's TV money had to sell.
[click] England kept spending, under new Brexit rules for foreign signings.
[click] So England skips rungs, and the selling clubs became the middlemen.
""")


def s15_homophily(c):
    kicker(c, "RQ3 · Using homophily")
    headline(c, "Birds of a feather: clubs trade at home")
    groups = [("Same country", "counting transfers", 0.347, 0.073), ("Same country", "counting euros", 0.314, 0.090)]
    lx, bx, bw, vmax = MX, MX + 2.3, 4.6, 0.36
    text(c, bx, 1.75, 6, 0.3, [[("■ ", {"color": OLIVE}), ("real market    ", {}), ("■ ", {"color": STONE_DIM}),
                               ("if partners were random (200 shuffles)", {})]], size=12, color=STONE)
    for g, (h_, sub, real, rnd) in enumerate(groups):
        c.click()
        y = 2.35 + g * 1.6
        text(c, lx, y, 2.15, 0.4, h_, size=17, font=HEAD, italic=True, align=PP_ALIGN.RIGHT)
        text(c, lx, y + 0.38, 2.15, 0.3, sub, size=11.5, color=STONE, align=PP_ALIGN.RIGHT)
        for j, (v, col) in enumerate([(real, OLIVE), (rnd, STONE_DIM)]):
            yy = y + j * 0.48
            rect(c, bx, yy, bw * v / vmax, 0.4, fill=col)
            text(c, bx + bw * v / vmax + 0.12, yy - 0.04, 1.0, 0.48, f"{v:.0%}", size=20 if j == 0 else 16,
                 font=HEAD, italic=True, color=IVORY if j == 0 else STONE, anchor=MSO_ANCHOR.MIDDLE)
    c.click()
    big_stat(c, 9.5, 2.1, 3.3, "5×", "more same-country deals than chance (counting transfers)", vsize=72, gap=1.25)
    c.click()
    big_stat(c, 9.5, 4.2, 3.3, "Slowly falling", "country assortativity 0.33 (2015) → 0.23 (2025): still far from "
             "random, which would be 0", vsize=26, vcolor=IVORY, gap=0.55)
    notes(c, """
What makes two clubs trade? I used homophily: do similar clubs trade with each other?
[click] Thirty-five percent of transfers stay in one country. If partners were random, it would be seven.
[click] Counting euros, 31 against 9: big money crosses borders more.
[click] That is five times more than chance.
[click] Slowly falling, but still far from random.
""")


def s16_prediction(c):
    kicker(c, "RQ3 · Can we predict the next deal?")
    headline(c, "Who trades next? 71× better than guessing")
    text(c, MX, 1.85, 11.5, 0.4, "Learn from 2015–22, then guess which pairs of clubs trade in 2022–26, "
         "using network clues: shared partners, club size, same country, past trades.", size=14, color=STONE)
    c.click()
    hbars(c, MX, 2.6, 3.3, 3.0, [("model's top 1,000 pairs", 261)], 261, bar_h=0.62, fmt=lambda v: f"{v} traded",
          label_size=15, value_size=20)
    c.click()
    hbars(c, MX, 3.45, 3.3, 3.0, [("1,000 random pairs", 3.7)], 261, bar_h=0.62, fmt=lambda v: "about 4",
          colors=[STONE_DIM], label_size=15, value_size=20)
    c.click()
    big_stat(c, 9.6, 2.3, 3.2, "71×", "better than guessing (261 vs 3.7)", vsize=72, gap=1.25)
    c.click()
    big_stat(c, MX, 4.75, 5.5, "82%", "of the real deals were between clubs that had never traded before: "
             "the model is not just repeating the past", vsize=40, lsize=13.5)
    big_stat(c, 6.9, 4.75, 5.5, "Same country", "(or league) is the clue it cannot do without: hide it and the model loses 20% of "
             "its quality. Homophily again.", vsize=40, lsize=13.5, vcolor=IVORY)
    footnote(c, "Logistic regression · quality = average precision on 2022–26")
    notes(c, """
If clubs trade with their own kind, can I predict the next deal? I trained a model on the network up to 2022.
[click] Of its thousand most likely pairs, 261 really traded.
[click] At random: about four.
[click] Seventy-one times better than guessing.
[click] Mostly brand-new pairs, and the clue it cannot do without is same country: homophily again.
""")


def s17_close(c):
    kicker(c, "What I found")
    headline(c, "Three network ideas, three answers")
    rows = [("PAGERANK", "England is the top of the ladder and pays €5.0bn. The stepping stones catch €3.3bn. "
             "And it is not getting more unequal."),
            ("BETWEENNESS", "Behind the passion, a resale business worth €9.5bn, run by selling clubs in the middle. "
             "COVID pushed the middlemen further down the ladder."),
            ("HOMOPHILY", "Clubs trade with their own kind, 5× more than chance, so the next deal is predictable: "
             "71× better than guessing.")]
    for k, (lab, body) in enumerate(rows):
        c.click()
        y = 2.05 + k * 1.5
        line(c, MX, y, W - MX, y, color=STONE_DIM, width=1)
        text(c, MX, y + 0.3, 2.6, 0.4, lab, size=13, color=OLIVE, spacing=2.5)
        text(c, MX + 2.8, y + 0.2, W - 2 * MX - 2.8, 1.2, body, size=22, font=HEAD, italic=True, line=1.08)
    notes(c, """
So, what did I find?
[click] With PageRank: England is the top of the ladder and pays, the stepping stones catch the money, and it is not getting more unequal.
[click] With betweenness: behind the passion there is a resale business, run by the selling clubs in the middle, and COVID pushed it further down the ladder.
[click] With homophily: clubs trade with their own kind, so the next deal is predictable.
""")


def s18_end(c):
    c.absorb = False      # keep the punchline on its own click
    picture(c, ASSETS / "bg_cover.jpg", 0, 0, W, H)      # the full picture returns, as on the cover
    text(c, MX, 1.05, 8, 1.3, "Players climb.", size=64, font=HEAD, italic=True)
    text(c, MX, 2.1, 8, 1.3, "Money falls.", size=64, font=HEAD, italic=True, color=STONE)
    c.click()
    text(c, MX, 3.15, 8, 0.8, "The middle rungs catch it.", size=34, font=HEAD, italic=True, color=OLIVE)
    c.click()
    line(c, MX, 5.0, MX + 0.45, 5.0, color=OLIVE, width=2)
    text(c, MX, 5.15, 6, 0.4, "Thank you. Questions?", size=20, color=IVORY, spacing=1)
    notes(c, """
Players climb. Money falls.
[click] And the middle rungs catch it.
[click] Thank you, I'm happy to take questions.
""")


# one slide per chapter; each chapter plays its scenes in order
CHAPTERS = [
    ("cover", True, [s01_cover]),
    ("the idea", False, [s02_picture, s03_questions]),
    ("the network", False, [s04_network, s04b_whole]),
    ("RQ1 who sits where", False, [s06_routes, s07_structure, s08_who_profits, s09b_england, s10_inequality]),
    ("RQ2 the business", False, [s13_middlemen, s12b_business, s14_dortmund]),
    ("RQ2 after COVID", False, [s14a_covid_dip, s14c_covid_what, s14d_covid_why]),
    ("RQ3", False, [s15_homophily, s16_prediction]),
    ("close", False, [s17_close, s18_end]),
]


def chapter(c, scenes, slide_no):
    if slide_no > 1:
        number(c, slide_no)
    for k, fn in enumerate(scenes):
        c.scene()
        if k == 0:          # a chapter opens with its first piece already shown, except the two ladder reveals
            c.absorb = fn is not s02_picture
        absorbed = c.absorb
        n_before = len(c.notes)
        fn(c)
        c.absorb = False
        if len(c.notes) > n_before:
            body = re.sub(r"^\[\d+:\d\d – \d+:\d\d\]\n", "", c.notes[-1])
            body = body.replace("[click] ", "", 1) if absorbed else body
            c.notes[-1] = ("[CLICK: next part]\n" if k > 0 else "") + _stamp(body) + body


SPOKEN = [0.0]       # running talk time in seconds, at 140 words a minute


def _stamp(body):
    words = len(re.sub(r"\[[^\]]*\]", "", body).split())
    start = SPOKEN[0]
    SPOKEN[0] += words / 140 * 60
    f = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"
    return f"[{f(start)} – {f(SPOKEN[0])}]\n"


for no, (name, cover, scenes) in enumerate(CHAPTERS, 1):
    clock = SPOKEN[0]
    if STATES:
        probe = Ctx(prs.slides.add_slide(BLANK))       # count the clicks, then remove the probe slide
        chapter(probe, scenes, no)
        SPOKEN[0] = clock
        n_clicks = probe.step
        sld_id = prs.slides._sldIdLst[-1]
        prs.part.drop_rel(sld_id.rId)
        prs.slides._sldIdLst.remove(sld_id)
        for cut in range(n_clicks + 1):
            SPOKEN[0] = clock
            c = new_slide(cover, cutoff=cut)
            chapter(c, scenes, no)
            finish(c)
    else:
        c = new_slide(cover)
        chapter(c, scenes, no)
        finish(c)

prs.save(OUT)
print(f"wrote {OUT} ({len(prs.slides)} slides)")
