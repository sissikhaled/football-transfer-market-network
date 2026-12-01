"""Build slides/transfer_network.pptx: "The Transfer Ladder".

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
def s01_cover(c):
    kicker(c, "Social and Technological Networks · course project", y=2.0)
    text(c, MX, 2.45, 11.5, 1.4, "The Transfer Ladder", size=72, font=HEAD, italic=True)
    text(c, MX, 3.85, 6.6, 1.0, "Who profits from football’s €69bn transfer network?", size=24, font=HEAD,
         italic=True, color=STONE)
    line(c, MX, 5.05, MX + 0.45, 5.05, color=OLIVE, width=2)
    text(c, MX, 5.2, 6, 0.4, "Khaled Elsissi", size=16, color=IVORY, spacing=1)
    text(c, MX, 5.55, 6, 0.4, "Transfermarkt data · 2015/16 – 2025/26", size=13, color=STONE)
    notes(c, """
[0:00 – 0:12]
Hello. My project is about the football transfer market, seen as a network.
And I want to show you that this network has a shape. It is a ladder.
""")


def s02_picture(c):
    kicker(c, "The idea")
    headline(c, "Players climb. Money falls.")
    ladder(c, arrows=False)
    c.click()
    ladder_arrows(c, money=False)
    c.click()
    ladder_arrows(c, players=False)
    c.click()
    text(c, MX, 3.3, 2.5, 2.2, ["Who catches", "the money on", "the way down?"], size=24, font=HEAD, italic=True,
         color=OLIVE, line=1.05)
    notes(c, """
[0:00 – 0:00]
This is the picture I will keep coming back to: the leagues form a ladder. England at the top, then the rest of the big five, then stepping-stone leagues like Portugal and the Netherlands, and South America at the bottom.
[click] Players climb this ladder.
[click] And the money goes the other way: it falls back down.
[click] So my main question: who catches the money on the way down?
""")


def s03_questions(c):
    kicker(c, "Three questions")
    headline(c, "Three questions about the ladder")
    qs = [("1", "Who profits, and is it getting more unequal?", "And did the new Saudi money change the ladder?"),
          ("2", "Who are the middlemen, and does it pay?", "Case study: Borussia Dortmund"),
          ("3", "What makes two clubs trade?", "And can we predict the next deal?")]
    for i, (n_, q, sub) in enumerate(qs):
        c.click()
        y = 2.2 + i * 1.45
        text(c, MX, y - 0.1, 0.9, 1.0, n_, size=54, font=HEAD, italic=True, color=OLIVE)
        text(c, MX + 1.0, y, 10.5, 0.6, q, size=28, font=HEAD, italic=True)
        text(c, MX + 1.0, y + 0.62, 10.5, 0.4, sub, size=15, color=STONE)
    notes(c, """
[0:47 – 1:13]
I ask three questions.
[click] One: who profits, and is it getting more unequal? Here I also look at the Saudi money since 2023.
[click] Two: who are the middlemen, the clubs that buy and sell on, and does it pay? I look at Dortmund as a case.
[click] Three: what makes two clubs trade at all, and can we predict the next deal?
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
    footnote(c, "Transfermarkt (dcaribou dataset) · 11 seasons, 2015/16 – 2025/26 · only transfers with a fee")
    notes(c, """
[0:00 – 0:00]
How do I make this a network?
[click] Each club is a dot. A transfer is an arrow from the seller to the buyer: it follows the player.
[click] The fee goes back the other way. So the network is directed, and weighted by the fee.
[click] Transfermarkt data: eleven seasons, almost eleven thousand paid transfers, fifteen hundred clubs, sixty-nine billion euros. Only transfers with a fee.
""")


def s05_theory(c):
    kicker(c, "Theory")
    headline(c, "Six network ideas, in plain words")
    ideas = [("Random network", "Erdős–Rényi", "Same clubs, same number of transfers, arrows placed at random. My yardstick for “no pattern”."),
             ("Small world", "Watts–Strogatz", "Only a few steps between any two clubs."),
             ("Communities", "Louvain", "Groups of clubs that mostly trade with each other."),
             ("Prestige", "PageRank", "A club matters if clubs that matter sell players to it, like Google ranking pages."),
             ("Middlemen", "Betweenness · Granovetter", "How often a club sits in between: buys from A, sells to C."),
             ("Birds of a feather", "Homophily", "Similar clubs trade with each other more than chance predicts.")]
    cw = (W - 2 * MX - 2 * 0.35) / 3
    for col in range(3):
        c.click()
        for row in range(2):
            name, tech, body = ideas[col * 2 + row]
            x, y = MX + col * (cw + 0.35), 2.05 + row * 2.4
            line(c, x, y, x + cw, y, color=STONE_DIM, width=1)
            text(c, x, y + 0.2, cw, 0.5, name, size=24, font=HEAD, italic=True)
            text(c, x, y + 0.78, cw, 0.3, tech.upper(), size=10.5, color=OLIVE, spacing=2)
            text(c, x, y + 1.15, cw, 1.1, body, size=14, color=STONE, line=1.1)
    notes(c, """
[0:00 – 0:00]
Six ideas from the course.
[click] The Erdős–Rényi random network is my yardstick for "no pattern". A small world means few steps between any two clubs.
[click] Louvain finds communities. PageRank measures prestige.
[click] Betweenness finds middlemen, Granovetter's bridges. And homophily: birds of a feather.
""")


def s06_routes(c):
    kicker(c, "The top of the ladder")
    headline(c, "All six biggest routes lead to England")
    c.click()
    rows = [("Bundesliga → Premier League", 2.84), ("Ligue 1 → Premier League", 2.65), ("Serie A → Premier League", 2.11),
            ("LaLiga → Premier League", 2.09), ("Liga Portugal → Premier League", 1.23),
            ("Eredivisie → Premier League", 1.02), ("LaLiga → Serie A", 0.93)]
    hbars(c, MX, 2.05, 3.55, 3.1, rows, 2.84, bar_h=0.4, gap=0.22, fmt=lambda v: f"€{v:.1f}bn",
          colors=[OLIVE] * 6 + [STONE_DIM], label_size=14)
    footnote(c, "All fees paid along each route between leagues, 2015/16 – 2025/26")
    for i, (v, l) in enumerate([("€222m", "the record: Neymar, Barcelona → PSG, 2017"),
                                ("127", "trading partners: Benfica, the best-connected club"),
                                ("11 players", "Salzburg → Leipzig, €193m. Both owned by Red Bull.")]):
        c.click()
        big_stat(c, 9.0, 2.0 + i * 1.55, 3.7, v, l, vsize=36, lsize=14)
    notes(c, """
[0:00 – 0:00]
Some facts first.
[click] The six biggest routes between leagues all end in England. German clubs alone sold to England for 2.8 billion.
[click] The record is Neymar, 222 million.
[click] The best-connected club is Benfica, with 127 partners.
[click] And Salzburg sold eleven players to Leipzig: both owned by Red Bull.
""")


def s07_structure(c):
    kicker(c, "RQ1 · Is it really a ladder?")
    headline(c, "One ladder, not separate markets")
    gap = 0.45
    cw = (W - 2 * MX - 3 * gap) / 4
    xs = [MX + i * (cw + gap) for i in range(4)]
    panels = [
        ("Close", "Any two clubs are about 4 transfers apart, as in a random network: a small world.",
         (4.34, 4.46, lambda v: f"{v:.1f}")),
        ("Some triangles", "My partners also trade with each other: more often than at random, but still rare.",
         (2.6, 0.7, lambda v: f"{v:.1f}")),
        ("One-way", "Players move up to a club with more prestige (PageRank). Few come back.", None),
        ("No closed blocks", "Groups found by Louvain are barely more closed than at random.",
         (0.50, 0.48, lambda v: f"{v:.2f}")),
    ]
    for x, (head, body, bars) in zip(xs, panels):
        c.click()
        text(c, x, 1.95, cw, 0.5, head, size=24, font=HEAD, italic=True, color=OLIVE)
        text(c, x, 2.5, cw, 0.9, body, size=12.5, color=STONE, line=1.1)
        if bars:
            pair_bars(c, x, 3.95, cw, bars[0], bars[1], bars[2], h=2.0, rnd_label="random")
        else:
            big_stat(c, x, 3.55, cw, "55%", "of transfers go up to a club with more prestige (63% of the money)",
                     vsize=40, lsize=12.5)
            big_stat(c, x, 5.05, cw, "2–5%", "of transfers ever go back the other way", vsize=40, lsize=12.5)
    footnote(c, "2025/26 · random = Erdős–Rényi network, same clubs and transfers · triangles per 100 possible · "
                "groups: modularity, 0 to 1")
    notes(c, """
[0:00 – 0:00]
Is the ladder picture right? I compare with a random network of the same size.
[click] It is close: about four steps between any two clubs, a small world.
[click] Triangles are more common than random, but rare,
[click] because it is one-way: 55 percent of transfers go up to a club with higher PageRank. Only two to five percent ever go back.
[click] And Louvain's groups are barely more closed than random: one connected ladder.
""")


def s08_who_profits(c):
    kicker(c, "RQ1 · Who profits?")
    headline(c, "The money lands on the middle rungs")
    ladder(c)
    text(c, VAL_X, 1.6, 3.0, 0.3, "MONEY IN − OUT, 2022–26", size=10, color=STONE_DIM, spacing=1.5)
    c.click()
    rung_value(c, 0, "−€5.0bn", "pays the most, by far", earn=False)
    c.click()
    rung_value(c, 1, "+€1.4bn", "earns a little")
    c.click()
    rung_value(c, 2, "+€3.3bn", "earns the most", big=True)
    c.click()
    rung_value(c, 3, "+€1.0bn", "earns")
    c.click()
    saudi_branch(c)
    text(c, MX, SAUDI_Y + 0.75, 1.9, 0.5, "−€1.8bn", size=24, font=HEAD, italic=True, color=STONE)
    notes(c, """
[0:00 – 0:00]
So, who profits? For each country: money received minus money spent, over the last four seasons.
[click] England pays five billion more than it earns.
[click] The rest of the big five earns 1.4 billion.
[click] The middle rungs earn the most: 3.3 billion.
[click] South America earns about one billion.
[click] And Saudi Arabia, a new side branch, paid 1.8 billion.
""")


def s08b_countries(c):
    kicker(c, "RQ1 · Who profits?")
    headline(c, "Country by country")
    rows = [("Portugal", 0.96, 0.66), ("Netherlands", 0.82, 0.31), ("Belgium", 0.81, 0.16), ("France", 0.67, 0.34),
            ("Germany", 0.57, -0.08), ("Brazil", 0.55, 0.55), ("Argentina", 0.42, 0.30), ("Spain", 0.39, -0.15),
            ("Austria", 0.35, 0.15), ("Denmark", 0.35, 0.11), ("Italy", -0.19, -0.38), ("Türkiye", -0.36, 0.04),
            ("Saudi Arabia", -1.83, -0.05), ("England", -5.03, -2.96)]
    k, zx, y0, rh, bh = 1.05, MX + 2.2 + 5.1 * 1.05, 1.95, 0.33, 0.24
    text(c, MX, 1.6, 6, 0.3, "MONEY IN − MONEY OUT, €BN", size=10, color=STONE_DIM, spacing=1.5)
    line(c, zx, y0 - 0.1, zx, y0 + len(rows) * rh, color=STONE_DIM, width=1)
    for i, (name, _, _) in enumerate(rows):
        text(c, MX, y0 + i * rh, 2.0, bh, name, size=12.5, color=IVORY, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
    for sign in (1, -1):
        c.click()
        for i, (name, v, _) in enumerate(rows):
            if (v > 0) != (sign > 0):
                continue
            y = y0 + i * rh
            w = abs(v) * k
            rect(c, zx if v > 0 else zx - w, y, w, bh, fill=OLIVE if v > 0 else STONE)
            text(c, zx + w + 0.1 if v > 0 else zx + 0.1, y - 0.03, 1.0, bh + 0.06, f"{v:+.2f}".replace("-", "−"),
                 size=12, font=HEAD, italic=True, color=IVORY, anchor=MSO_ANCHOR.MIDDLE)
    c.click()
    for i, (name, _, pre) in enumerate(rows):
        x = zx + pre * k
        line(c, x, y0 + i * rh - 0.04, x, y0 + i * rh + bh + 0.04, color=IVORY, width=2.5)
    text(c, 10.45, 1.95, 2.4, 0.6, [[("│ ", {"color": IVORY, "bold": True}), ("= the same country before COVID, 2015–19", {})]],
         size=12, color=STONE, line=1.05)
    c.click()
    big_stat(c, 10.45, 2.9, 2.4, "Every period", "Portugal, the Netherlands, Belgium, France and Brazil earn in all three periods.",
             vsize=24, lsize=12.5, gap=0.5)
    big_stat(c, 10.45, 4.5, 2.4, "−3.0 → −5.0", "England pays more and more: €bn, before COVID → today.", vsize=24,
             lsize=12.5, gap=0.5, vcolor=STONE)
    footnote(c, "Bars: 2022/23 – 2025/26 · countries with at least €0.3bn net in one of the three periods")
    notes(c, """
[0:00 – 0:00]
Here are the countries behind those rungs.
[click] The earners: Portugal, the Netherlands, Belgium, France, Germany, Brazil.
[click] The payers: England by far, then the new Saudi money, Türkiye and Italy.
[click] The white ticks are the same countries before COVID.
[click] Portugal, the Netherlands, Belgium, France and Brazil earn in every period, and England pays more and more: from three to five billion.
""")


def s09_clubs(c):
    kicker(c, "RQ1 · Who profits?")
    headline(c, "The clubs that catch it, and the clubs that pay")
    text(c, MX, 1.6, 11.5, 0.4, "Earners develop players and sell them up the ladder. Payers sit at the top.",
         size=15, font=HEAD, italic=True, color=STONE)
    earners = [("Benfica", 629), ("Ajax", 523), ("Salzburg", 475), ("Lille", 388), ("Monaco", 388), ("Sporting", 349),
               ("Porto", 331), ("Lyon", 325), ("PSV", 266), ("Dinamo Zagreb", 262)]
    payers = [("Man United", 1448), ("Chelsea", 1396), ("PSG", 1150), ("Man City", 1135), ("Arsenal", 1100),
              ("Tottenham", 874), ("Liverpool", 675), ("Newcastle", 649), ("AC Milan", 609), ("Al-Hilal", 605)]
    c.click()
    text(c, MX, 2.15, 5.5, 0.4, "EARN THE MOST", size=11, color=OLIVE, spacing=2.5)
    hbars(c, MX, 2.55, 1.9, 2.9, earners, 1448, bar_h=0.3, gap=0.12, fmt=lambda v: f"+€{v:,}m", colors=[OLIVE] * 10,
          label_size=13, value_size=13)
    c.click()
    text(c, 7.0, 2.15, 5.5, 0.4, "PAY THE MOST", size=11, color=STONE, spacing=2.5)
    hbars(c, 7.0, 2.55, 1.7, 3.1, payers, 1448, bar_h=0.3, gap=0.12, fmt=lambda v: f"−€{v:,}m", colors=[STONE] * 10,
          label_size=13, value_size=13)
    footnote(c, "Money received minus money spent, all 11 seasons, € millions")
    notes(c, """
[0:00 – 0:00]
Now clubs, over all eleven seasons.
[click] The earners are Benfica, Ajax, Salzburg, Lille, Monaco, Sporting, Porto: clubs that develop players and sell them up the ladder.
[click] The payers are Manchester United, Chelsea, PSG, Manchester City, Arsenal: the top. And already Al-Hilal, at number ten.
""")


def _season_axis(c, x0, x1, y1):
    px = lambda i: x0 + (x1 - x0) * i / 10
    line(c, x0, y1 + 0.05, x1, y1 + 0.05, color=STONE_DIM, width=1)
    for i, yr in [(0, "2015/16"), (5, "2020/21"), (10, "2025/26")]:
        text(c, px(i) - 0.6, y1 + 0.15, 1.2, 0.3, yr, size=11, color=STONE, align=PP_ALIGN.CENTER)
    return px


def s10_inequality(c):
    kicker(c, "RQ1 · More unequal?")
    headline(c, "Among clubs: the money spreads out")
    spend = [0.398, 0.337, 0.404, 0.331, 0.311, 0.308, 0.274, 0.314, 0.301, 0.245, 0.265]
    recv = [0.296, 0.238, 0.310, 0.233, 0.251, 0.239, 0.252, 0.222, 0.201, 0.194, 0.198]
    x0, x1, y0, y1, vmin, vmax = MX + 0.9, 7.5, 2.2, 6.0, 0.15, 0.45
    px = _season_axis(c, x0, x1, y1)
    py = lambda v: y1 - (y1 - y0) * (v - vmin) / (vmax - vmin)
    c.click()
    polyline(c, [(px(i), py(v)) for i, v in enumerate(spend)], color=OLIVE, width=3.5)
    text(c, px(0) - 0.85, py(spend[0]) - 0.22, 0.75, 0.4, "40%", size=20, font=HEAD, italic=True, color=OLIVE)
    text(c, px(10) + 0.12, py(spend[10]) - 0.2, 1.0, 0.4, "27%", size=20, font=HEAD, italic=True, color=OLIVE)
    text(c, px(2) + 0.1, py(0.43) - 0.1, 3.5, 0.3, "spent by the 10 biggest buyers", size=12.5, color=OLIVE)
    big_stat(c, 8.95, 2.1, 3.8, "40% → 27%", "of all spending came from the 10 biggest buyers", vsize=40)
    c.click()
    polyline(c, [(px(i), py(v)) for i, v in enumerate(recv)], color=STONE, width=3.5)
    text(c, px(0) - 0.85, py(recv[0]) - 0.22, 0.75, 0.4, "30%", size=20, font=HEAD, italic=True, color=STONE)
    text(c, px(10) + 0.12, py(recv[10]) - 0.2, 1.0, 0.4, "20%", size=20, font=HEAD, italic=True, color=STONE)
    text(c, px(4) - 0.3, py(0.16) - 0.1, 3.5, 0.3, "earned by the 10 biggest sellers", size=12.5, color=STONE)
    big_stat(c, 8.95, 4.1, 3.8, "30% → 20%", "of all sales income went to the 10 biggest sellers", vsize=40, vcolor=STONE)
    footnote(c, "Share of each season's total transfer spending or income")
    notes(c, """
[0:00 – 0:00]
Is it getting more unequal? Among clubs, no.
[click] In 2015 the ten biggest buyers paid forty percent of all fees. Now twenty-seven.
[click] And the ten biggest sellers' share fell from thirty to twenty percent. The money spreads over more clubs.
""")


def s10b_leagues(c):
    kicker(c, "RQ1 · More unequal?")
    headline(c, "Between leagues: England's share is stable")
    pl = [0.395, 0.364, 0.369, 0.281, 0.243, 0.339, 0.342, 0.440, 0.325, 0.326, 0.376]
    ksa = [0.001, 0.0, 0.0, 0.010, 0.003, 0.002, 0.006, 0.001, 0.097, 0.052, 0.051]
    x0, x1, y0, y1, vmin, vmax = MX + 0.9, 7.5, 2.2, 6.0, 0.0, 0.5
    px = _season_axis(c, x0, x1, y1)
    py = lambda v: y1 - (y1 - y0) * (v - vmin) / (vmax - vmin)
    c.click()
    polyline(c, [(px(i), py(v)) for i, v in enumerate(pl)], color=IVORY, width=3.5)
    text(c, px(0) - 0.85, py(pl[0]) - 0.22, 0.75, 0.4, "40%", size=20, font=HEAD, italic=True, color=IVORY)
    text(c, px(10) + 0.12, py(pl[10]) - 0.2, 1.0, 0.4, "38%", size=20, font=HEAD, italic=True, color=IVORY)
    text(c, px(3) + 0.1, py(0.47) - 0.1, 3.5, 0.3, "spent by the Premier League", size=12.5, color=IVORY)
    big_stat(c, 8.95, 2.1, 3.8, "1 in 3", "euros is spent by the Premier League, every season. Stable, not growing.",
             vsize=44, vcolor=IVORY)
    c.click()
    polyline(c, [(px(i), py(v)) for i, v in enumerate(ksa)], color=OLIVE, width=3.5)
    text(c, px(8) - 1.3, py(ksa[8]) - 0.35, 1.3, 0.4, "10%", size=20, font=HEAD, italic=True, color=OLIVE,
         align=PP_ALIGN.RIGHT)
    text(c, px(4) - 0.6, py(0.04) - 0.05, 3.0, 0.3, "spent by Saudi clubs", size=12.5, color=OLIVE)
    c.click()
    big_stat(c, 8.95, 4.1, 3.8, "7 → 20", "Premier League clubs spending over €50m a season: now every single one",
             vsize=44)
    footnote(c, "Share of each season's total transfer spending")
    notes(c, """
[0:00 – 0:00]
Between leagues?
[click] The Premier League pays about one euro in three, every season. Stable, not growing.
[click] The new line at the bottom is Saudi Arabia.
[click] What changed is inside England: seven Premier League clubs spent over fifty million in 2015, now all twenty do. The ladder gets wider at the top, not steeper.
""")


def s11_saudi(c):
    kicker(c, "RQ1 · Saudi Arabia")
    headline(c, "Saudi money: a new branch, but a dead end")
    spent = [3.5, 0, 0, 51, 20.65, 8.45, 29.5, 7.89, 895.55, 456.39, 551.32]
    x0, y_base, h, bw, gap = MX + 0.1, 5.9, 3.3, 0.42, 0.18
    line(c, x0 - 0.1, y_base, x0 + 11 * (bw + gap), y_base, color=STONE_DIM, width=1)
    for i, yr in [(0, "2015"), (4, "2019"), (8, "2023"), (10, "2025")]:
        text(c, x0 + i * (bw + gap) - 0.3, y_base + 0.1, bw + 0.6, 0.3, yr, size=11, color=STONE, align=PP_ALIGN.CENTER)
    text(c, MX, 2.0, 6, 0.3, "SAUDI CLUBS' SPENDING PER SEASON", size=10, color=STONE_DIM, spacing=1.5)
    c.click()
    for i, v in enumerate(spent):
        bh = max(h * v / 900, 0.03)
        rect(c, x0 + i * (bw + gap), y_base - bh, bw, bh, fill=OLIVE if i >= 8 else STONE_DIM)
    text(c, x0 + 8 * (bw + gap) - 1.6, y_base - h - 0.1, 1.55, 0.6, ["€896m", "in one season"], size=13,
         color=IVORY, align=PP_ALIGN.RIGHT)
    for i, v in [(9, 456), (10, 551)]:
        text(c, x0 + i * (bw + gap) - 0.35, y_base - h * v / 900 - 0.32, bw + 0.7, 0.3, f"€{v}m", size=12,
             color=STONE, align=PP_ALIGN.CENTER)
    sx = 7.9
    for i, (v, l, col) in enumerate([
            ("1 in 10", "euros of the whole 2023/24 market (9.6%). Al-Hilal was the world's 3rd-biggest spender.", OLIVE),
            ("77%", "of it went to Big-5 clubs, €633m to the Premier League: money flowing into the top for once", OLIVE),
            ("€1.9bn in, €0.08bn out", "2023–26: players go in but do not come out.", IVORY)]):
        c.click()
        big_stat(c, sx, 1.95 + i * 1.55, 4.8, v, l, vsize=30 if i == 2 else 36, lsize=13.5, vcolor=col,
                 gap=0.55 if i == 2 else None)
    notes(c, """
[0:00 – 0:00]
Did the Saudi money change the ladder?
[click] Almost nothing until 2023, then nine hundred million in one season.
[click] One euro in ten of the whole market. Al-Hilal was the third-biggest spender in the world.
[click] Seventy-seven percent went to Big-5 clubs, mostly English.
[click] But 1.9 billion in, less than 0.1 out: players go in and do not come out.
""")


def s11b_saudi_dead_end(c):
    kicker(c, "RQ1 · Saudi Arabia")
    headline(c, "Where the money went, and why nothing changed")
    rows = [("Premier League", 633), ("Ligue 1", 344), ("Serie A", 226), ("Liga Portugal", 200), ("LaLiga", 132),
            ("Bundesliga", 130), ("Russian PL", 68), ("Belgian Pro League", 56)]
    text(c, MX, 1.75, 6, 0.3, "SAUDI MONEY BY SELLING LEAGUE, 2023–26", size=10, color=STONE_DIM, spacing=1.5)
    c.click()
    hbars(c, MX, 2.2, 2.2, 3.2, rows, 633, bar_h=0.34, gap=0.16, fmt=lambda v: f"€{v}m",
          colors=[OLIVE] * 6 + [STONE_DIM] * 2, label_size=13, value_size=13)
    c.click()
    text(c, 7.9, 1.75, 4.8, 0.3, "THE BIGGEST SAUDI BUYERS, 2023–26", size=10, color=STONE_DIM, spacing=1.5)
    for j, (cl, v) in enumerate([("Al-Hilal", 571), ("Al-Nassr", 358), ("Al-Ahli", 325), ("Al-Ittihad", 307)]):
        text(c, 7.9, 2.15 + j * 0.42, 2.6, 0.4, cl, size=18, font=HEAD, italic=True)
        text(c, 10.6, 2.15 + j * 0.42, 1.6, 0.4, f"€{v}m", size=18, font=HEAD, italic=True, color=OLIVE)
    c.click()
    big_stat(c, 7.9, 4.05, 4.8, "30.1% → 30.9%", "top-10 clubs' share of 2023/24 spending, with and without the Saudi "
             "clubs: the rest of the network barely changes", vsize=30, lsize=13, gap=0.55, vcolor=IVORY)
    big_stat(c, 7.9, 5.45, 4.8, "15%", "of England's 2023/24 sales income was paid by Saudi clubs (3% in 2025/26)",
             vsize=30, lsize=13, gap=0.55)
    notes(c, """
[0:00 – 0:00]
[click] Most of it went to the Premier League, then France and Italy.
[click] Four clubs spent most of it.
[click] And when I remove the Saudi clubs and recompute, the network barely changes. A big new buyer, but not a new structure.
""")


def s12_roles(c):
    kicker(c, "RQ2 · Club roles")
    headline(c, "Four roles: the algorithm found the ladder by itself")
    ladder(c, dim_labels=True, arrows=False)
    footnote(c, "k-means on four network numbers per club and period (money, buy/sell balance, PageRank, betweenness); "
                "858 club-periods · no league information was used")
    roles = [(0.5, "Core hubs", "289 · buy and sell big · 73% Big-5 · Chelsea, Benfica, Dortmund"),
             (2, "Mid-market traders", "323 · sell a bit more than they buy · 44% mid-size leagues · Basel, Watford"),
             (3, "Talent exporters", "159 · almost only sell · 58% outside the main leagues · Fluminense, Vélez")]
    for pos, name, body in roles:
        c.click()
        y = RUNG_Y[0] + (RUNG_Y[1] - RUNG_Y[0]) * pos if pos < 1 else RUNG_Y[int(pos)]
        text(c, VAL_X + 0.35, y - 0.38, 2.9, 0.4, name, size=19, font=HEAD, italic=True, color=OLIVE)
        text(c, VAL_X + 0.35, y + 0.04, 2.6, 0.7, body, size=11, color=STONE, line=1.05)
    c.click()
    line(c, L_X1 - 0.1, SAUDI_Y, 2.75, SAUDI_Y, color=STONE, width=2.5, arrow=True)
    line(c, 2.6, SAUDI_Y - 0.32, 2.6, SAUDI_Y + 0.32, color=STONE, width=4)
    text(c, MX, SAUDI_Y - 0.5, 1.8, 0.4, "Pure buyers", size=21, font=HEAD, italic=True, color=OLIVE)
    text(c, MX, SAUDI_Y - 0.05, 1.8, 1.5, ["87 · only buy:", "Al-Ittihad, Paris FC.", "32 of 43 start", "selling in the next", "period."],
         size=11, color=STONE, line=1.05)
    notes(c, """
[0:00 – 0:00]
RQ2: which roles do clubs play? k-means groups clubs by four network numbers: money, buy-or-sell balance, PageRank and betweenness. It never sees the league.
[click] Core hubs buy and sell big, mostly in the big five: the top.
[click] Mid-market traders, mostly in mid-size leagues: the middle.
[click] Talent exporters almost only sell: the bottom.
[click] And pure buyers, like the Saudi clubs. Most of them start selling in the next period.
""")


def s13_middlemen(c):
    kicker(c, "RQ2 · Middlemen")
    headline(c, "The middlemen moved down the ladder")
    text(c, MX, 1.6, 11.8, 0.4, "Middleman = high betweenness: the club sits on many paths, buying from one club and "
         "selling to another. Number = money in − money out (€m).", size=13, color=STONE)
    cols = [("Before COVID · 2015–19", [("Juventus", -147), ("Man City", -565), ("Lyon", 120), ("Benfica", 224),
                                        ("Valencia", -48), ("Inter", -199), ("Barcelona", -197), ("Sporting", 128),
                                        ("Monaco", 349), ("Roma", 84)], "typical: +€5m · 54% earn · 62% Big-5"),
            ("COVID · 2019–22", [("Juventus", -188), ("Club Brugge", -1), ("Ajax", 239), ("Inter", -14),
                                 ("Barcelona", -119), ("Monaco", -139), ("Benfica", 144), ("Lille", 193),
                                 ("Rennes", -47), ("Anderlecht", 53)], "typical: −€8m · 40% earn · 60% Big-5"),
            ("Today · 2022–26", [("Benfica", 261), ("Feyenoord", 150), ("Shakhtar", 60), ("Krasnodar", 9),
                                 ("Vit. Guimarães", 64), ("Midtjylland", 38), ("Copenhagen", 55), ("Gent", 63),
                                 ("Hellas Verona", 107), ("Ajax", 253)], "typical: +€54m · 74% earn · 29% Big-5")]
    cw = 3.65
    for k, (head, clubs, foot) in enumerate(cols):
        c.click()
        x = MX + k * (cw + 0.45)
        today = k == 2
        text(c, x, 2.2, cw, 0.3, head.upper(), size=10.5, color=OLIVE if today else STONE, spacing=2)
        for j, (cl, v) in enumerate(clubs):
            y = 2.6 + j * 0.34
            text(c, x, y, 0.35, 0.32, f"{j + 1}", size=12, color=STONE_DIM)
            text(c, x + 0.35, y - 0.03, 2.3, 0.34, cl, size=15, font=HEAD, italic=True, color=IVORY if today else STONE)
            text(c, x + 2.45, y - 0.02, 1.1, 0.34, f"{v:+,}".replace("-", "−"), size=14, font=HEAD, italic=True,
                 color=OLIVE if v > 0 else STONE, align=PP_ALIGN.RIGHT)
        line(c, x, 6.05, x + cw - 0.1, 6.05, color=STONE_DIM, width=1)
        text(c, x, 6.15, cw, 0.3, foot, size=12, color=OLIVE if today else STONE)
    footnote(c, "Top 10 clubs by betweenness in each period · typical = median of the top 10% middlemen")
    notes(c, """
[0:00 – 0:00]
Now the middlemen. Betweenness measures how often a club sits in between: it buys from one club and sells to another. That is Granovetter's idea of a bridge.
[click] Before COVID, the biggest middlemen were rich clubs at the top: Juventus, Manchester City. Many of them paid.
[click] During COVID, a mix.
[click] Today they are selling clubs on the middle rungs: Benfica, Feyenoord, Shakhtar, Ajax. Every one of the top ten earns money.
""")


def s13b_middlemen_pay(c):
    kicker(c, "RQ2 · Does it pay?")
    headline(c, "Being a middleman pays")
    c.click()
    big_stat(c, MX, 2.0, 4.2, "+€54m", "typical earnings of today's middlemen…", vsize=60, gap=1.05)
    big_stat(c, MX, 3.9, 4.2, "+€11m", "…and of all other clubs", vsize=60, vcolor=STONE, gap=1.05)
    c.click()
    big_stat(c, 5.6, 2.0, 3.3, "74%", "of today's middlemen earn more than they spend (54% before COVID)", vsize=44)
    big_stat(c, 5.6, 3.9, 3.3, "29%", "of them play in the Big-5 leagues (62% before COVID)", vsize=44, vcolor=IVORY)
    c.click()
    big_stat(c, 9.4, 2.0, 3.3, "Benfica", "No. 1 middleman today: buys in South America, sells to England. "
             "2022–26: bought for €408m, sold for €669m.", vsize=36, gap=0.65)
    footnote(c, "Middlemen = the 10% of clubs with the highest betweenness in each period · earnings = money in − money out")
    notes(c, """
[0:00 – 0:00]
[click] And it pays: today's typical middleman earns fifty-four million euros, against eleven for other clubs.
[click] Three in four earn money, up from about half before COVID. And only 29 percent are Big-5 clubs.
[click] Number one is Benfica: it buys in South America and sells to England.
""")


def s14_dortmund(c):
    kicker(c, "RQ2 · Case study")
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
        if i in (0, 3, 7):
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
    big_stat(c, 8.9, 2.0, 3.9, "+€587m", "61 players sold for €1,059m. Dortmund had paid €472m for them.", vsize=46)
    c.click()
    big_stat(c, 8.9, 4.05, 3.9, "€849m", "of its sales went to England (€515m) and Spain (€334m): up the ladder", vsize=40,
             vcolor=IVORY)
    footnote(c, "Paid = Dortmund's last fee for the player before the sale · Lewandowski left free in 2014, before the data · "
                "Adeyemi not sold yet")
    notes(c, """
[0:00 – 0:00]
Dortmund is famous for selling stars, and the data agrees.
[click] Dembélé: thirty-five million in, a hundred and forty-eight out. Bellingham: thirty to a hundred and twenty-seven.
[click] Pulisic and Gittens came from the academy.
[click] Only Malen was sold at a loss.
[click] In total: over a billion in sales, for players that cost 470 million.
[click] Mostly paid by England and Spain.
""")


def s14b_dortmund_eras(c):
    kicker(c, "RQ2 · Case study")
    headline(c, "But Dortmund is no longer a middleman")
    hdr = ["", "Role", "Spent", "Received", "Rank by money received", "Rank as middleman"]
    rows = [("2015–19", "Core hub", "€299m", "€511m", "2nd of 238", "17th"),
            ("2019–22", "Core hub", "€201m", "€185m", "16th of 249", "31st"),
            ("2022–26", "Core hub", "€347m", "€363m", "24th of 371", "152nd")]
    xs = [MX, 2.4, 4.4, 5.9, 7.6, 10.4]
    ws = [1.6, 1.9, 1.4, 1.6, 2.7, 2.4]
    for x, w, h_ in zip(xs, ws, hdr):
        text(c, x, 2.0, w, 0.3, h_.upper(), size=10, color=STONE_DIM, spacing=1.5)
    line(c, MX, 2.4, W - MX, 2.4, color=STONE_DIM, width=1)
    for i, row in enumerate(rows):
        c.click()
        y = 2.6 + i * 0.75
        for j, (x, w, v) in enumerate(zip(xs, ws, row)):
            last = j == 5
            text(c, x, y, w, 0.6, v, size=26 if last else 20, font=HEAD, italic=True,
                 color=(OLIVE if last else IVORY) if i == 2 else STONE)
    c.click()
    text(c, MX, 5.15, 11.8, 1.2, "It now buys mostly from other German clubs and sells to England: the last step before the top, "
         "not a bridge between regions like Benfica.", size=20, font=HEAD, italic=True, color=IVORY, line=1.1)
    footnote(c, "Rank among the active clubs of each period · middleman = betweenness")
    notes(c, """
[0:00 – 0:00]
[click] Before COVID, Dortmund was the second-biggest seller of all, and the seventeenth-biggest middleman.
[click] During COVID, thirty-first.
[click] Today, 152nd.
[click] It buys in Germany and sells to England: the last step before the top, not a bridge between regions like Benfica.
""")


def s15_homophily(c):
    kicker(c, "RQ3 · Why do two clubs trade?")
    headline(c, "Birds of a feather: clubs trade at home")
    groups = [("Same country", "counting transfers", 0.347, 0.073), ("Same country", "counting euros", 0.314, 0.090),
              ("Same league", "counting transfers", 0.273, 0.063)]
    lx, bx, bw, vmax = MX, MX + 2.3, 4.6, 0.36
    text(c, bx, 1.75, 6, 0.3, [[("■ ", {"color": OLIVE}), ("real market    ", {}), ("■ ", {"color": STONE_DIM}),
                               ("if partners were random (200 shuffles)", {})]], size=12, color=STONE)
    for g, (h_, sub, real, rnd) in enumerate(groups):
        c.click()
        y = 2.25 + g * 1.4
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
[0:00 – 0:00]
RQ3: what makes two clubs trade? First, homophily: birds of a feather.
[click] Thirty-five percent of paid transfers stay within one country. If I shuffle who bought each player two hundred times, only seven.
[click] Counted in euros it is 31 against 9: the expensive deals cross borders more often.
[click] The same holds for leagues.
[click] So five times more same-country deals than chance.
[click] The preference is slowly falling, but still far from random.
""")


def s16_prediction(c):
    kicker(c, "RQ3 · Prediction")
    headline(c, "Who trades next? 71× better than guessing")
    text(c, MX, 1.85, 11.5, 0.4, "Learn from 2015–22, then guess which pairs of clubs trade in 2022–26 (logistic regression).",
         size=14, color=STONE)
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
    big_stat(c, 6.9, 4.75, 5.5, "0.91", "ROC-AUC: pick a real pair and a non-pair, and the model ranks the real one "
             "higher 91% of the time", vsize=40, lsize=13.5, vcolor=IVORY)
    notes(c, """
[0:00 – 0:00]
Can we predict who trades next? A logistic regression learns from 2015 to 2022 and guesses the pairs that trade in the next four seasons.
[click] Of its top thousand pairs, 261 really traded.
[click] At random: about four.
[click] Seventy-one times better than guessing,
[click] and mostly new pairs, not repeats.
""")


def s16b_clues(c):
    kicker(c, "RQ3 · Which clue matters?")
    headline(c, "Which clue matters most?")
    alone = [("Shared trading partners", 0.65), ("Club size (money in and out)", 0.62), ("Traded before", 0.29),
             ("Same country or league", 0.28), ("Prestige gap (PageRank)", 0.05)]
    hide = {"Shared trading partners": 0.003, "Club size (money in and out)": 0.075, "Traded before": 0.03,
            "Same country or league": 0.20, "Prestige gap (PageRank)": 0.0}
    c.click()
    text(c, MX, 1.8, 5.5, 0.6, ["USING ONLY THIS CLUE", "% of the full model's quality"], size=10.5, color=OLIVE, spacing=1.5)
    hbars(c, MX, 2.55, 2.7, 2.4, alone, 0.65, bar_h=0.4, gap=0.3, fmt=lambda v: f"{v:.0%}", label_size=13,
          value_size=15)
    c.click()
    text(c, 6.95, 1.8, 5.5, 0.6, ["HIDING THIS CLUE", "% of quality lost"], size=10.5, color=STONE, spacing=1.5)
    hbars(c, 6.95, 2.55, 2.7, 2.4, [(k, hide[k]) for k, _ in alone], 0.20, bar_h=0.4, gap=0.3,
          fmt=lambda v: f"{v:.1%}" if 0 < v < 0.01 else f"{v:.0%}", colors=[STONE] * 5, label_size=13, value_size=15)
    c.click()
    text(c, MX, 6.15, 11.8, 0.6, [[("Shared partners and size are the best clues on their own. ", {"color": OLIVE}),
                                   ("Same country is the one nothing else can replace. ", {"color": IVORY}),
                                   ("Prestige adds nothing.", {"color": STONE})]], size=17, font=HEAD, italic=True)
    footnote(c, "Quality = average precision on 2022–26 · full model 0.099 · each clue group added alone, or removed from the full model")
    notes(c, """
[0:00 – 0:00]
Which clues matter?
[click] Used alone, shared partners and club size are the best: almost two thirds of the full model.
[click] But hide them and little is lost, because they overlap. Hide same country, and the model loses the most: twenty percent.
[click] So same country is the clue nothing else can replace. Prestige adds nothing.
""")


def s17_close(c):
    kicker(c, "What I found")
    headline(c, "Players climb. Money falls.")
    ladder(c)
    c.click()
    rung_value(c, 0, "−€5.0bn", "the top pays", earn=False)
    rung_value(c, 2, "+€3.3bn", "the middle catches it", big=True)
    text(c, MX, 4.1, 2.6, 1.4, [[("RQ1  ", {"color": OLIVE, "font": BODY, "size": 11, "italic": False, "spacing": 2}),
                                 ("The middle rungs profit. Not more unequal.", {})]],
         size=17, font=HEAD, italic=True, line=1.05)
    c.click()
    saudi_branch(c)
    c.click()
    text(c, VAL_X, RUNG_Y[2] + 0.45, 2.75, 0.7, [[("RQ2  ", {"color": OLIVE, "font": BODY, "size": 11, "italic": False, "spacing": 2}),
                                                 ("Middlemen live on the middle rungs, and it pays.", {})]],
         size=15, font=HEAD, italic=True, line=1.05)
    c.click()
    text(c, VAL_X, RUNG_Y[3] + 0.05, 2.75, 0.9, [[("RQ3  ", {"color": OLIVE, "font": BODY, "size": 11, "italic": False, "spacing": 2}),
                                                 ("Clubs trade at home, and the next deal is predictable.", {})]],
         size=15, font=HEAD, italic=True, line=1.05)
    notes(c, """
[0:00 – 0:00]
So, back to the ladder.
[click] Players climb, money falls, and the middle rungs catch it. England pays. And among clubs, it is not getting more unequal.
[click] Saudi money was a dead end on the side.
[click] The middlemen live on the middle rungs, and it pays.
[click] And the next deal is predictable: shared partners, size, and above all the same country.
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
[9:49 – 9:56]
Players climb. Money falls.
[click] And the middle rungs catch it.
[click] Thank you, I'm happy to take questions.
""")


# one slide per chapter; each chapter plays its scenes in order
CHAPTERS = [
    ("cover", True, [s01_cover]),
    ("the ladder", False, [s02_picture, s03_questions, s04_network, s05_theory]),
    ("RQ1 shape", False, [s06_routes, s07_structure]),
    ("RQ1 who profits", False, [s08_who_profits, s08b_countries, s09_clubs]),
    ("RQ1 unequal and Saudi", False, [s10_inequality, s10b_leagues, s11_saudi, s11b_saudi_dead_end]),
    ("RQ2 roles and middlemen", False, [s12_roles, s13_middlemen, s13b_middlemen_pay]),
    ("RQ2 Dortmund", False, [s14_dortmund, s14b_dortmund_eras]),
    ("RQ3", False, [s15_homophily, s16_prediction, s16b_clues]),
    ("close", False, [s17_close, s18_end]),
]


def chapter(c, scenes, slide_no):
    if slide_no > 1:
        number(c, slide_no)
    for k, fn in enumerate(scenes):
        c.scene()
        if k == 0:          # a chapter opens with its first piece already shown, except the two ladder reveals
            c.absorb = fn not in (s02_picture, s17_close)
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
