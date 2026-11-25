"""Build slides/transfer_network.pptx from the figures in figures/.

Run from the repo root:  .venv/bin/python slides/build_slides.py
Every number on the slides comes from the notebooks (see data/processed/headline_numbers.csv
and the RQ result CSVs). Speaker notes carry the script, timed to ~10 minutes in total.
"""
from __future__ import annotations

from pathlib import Path

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
OUT = ROOT / "slides" / "transfer_network.pptx"

# Palette: deep pitch green for the dark "bread" slides, white content slides,
# orange accent = the Big-5 colour used in the figures, blue = the figures' data colour.
DARK = RGBColor(0x12, 0x26, 0x1C)
DARK_2 = RGBColor(0x1E, 0x3A, 0x2C)
ACCENT = RGBColor(0xEB, 0x68, 0x34)
BLUE = RGBColor(0x2A, 0x78, 0xD6)
CARD = RGBColor(0xEE, 0xF3, 0xEF)
INK = RGBColor(0x1A, 0x1A, 0x1A)
MUTED = RGBColor(0x55, 0x57, 0x5A)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SOFT_WHITE = RGBColor(0xC9, 0xD6, 0xCE)
HEAD = "Cambria"
BODY = "Calibri"

W, H = 13.333, 7.5
MX = 0.6                      # side margin
CW = W - 2 * MX               # content width

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
BLANK = prs.slide_layouts[6]


# ------------------------------------------------------------------ helpers
def slide(bg=WHITE):
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = bg
    return s


def _bullet(p, on: bool, level_indent=0.28):
    pPr = p._p.get_or_add_pPr()
    for tag in ("a:buNone", "a:buChar", "a:buAutoNum"):
        for el in pPr.findall(qn(tag)):
            pPr.remove(el)
    if on:
        pPr.set("marL", str(int(Inches(level_indent))))
        pPr.set("indent", str(-int(Inches(level_indent))))
        bu = etree.SubElement(pPr, qn("a:buChar"))
        bu.set("char", "•")
    else:
        etree.SubElement(pPr, qn("a:buNone"))


def text(s, x, y, w, h, paras, size=16, color=INK, font=BODY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, bullets=False, space_after=6, line=1.0, name=None):
    """paras: list of str, or list of lists of (text, {bold, color, size, italic}) runs."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, para in enumerate(paras if isinstance(paras, list) else [paras]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        p.line_spacing = line
        _bullet(p, bullets)
        runs = para if isinstance(para, list) else [(para, {})]
        for t, o in runs:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = o.get("font", font)
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.italic = o.get("italic", False)
            f.color.rgb = o.get("color", color)
    return tb


def box(s, x, y, w, h, fill=CARD, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08, name=None):
    sh = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    sh.line.fill.background()
    sh.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = radius
    if name:
        sh.name = name
    return sh


def picture(s, path, x, y, w, h, align="center"):
    """Fit an image inside the (x, y, w, h) box, keeping its aspect ratio."""
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    px = x + (w - pw) / 2 if align == "center" else x
    py = y + (h - ph) / 2
    pic = s.shapes.add_picture(str(path), Inches(px), Inches(py), Inches(pw), Inches(ph))
    pic.name = Path(path).stem
    return pic


def tag(s, label, x=MX, y=0.42, dark=False):
    """Small pill naming the section (the deck's recurring motif)."""
    w = 0.098 * len(label) + 0.5
    b = box(s, x, y, w, 0.34, fill=ACCENT if not dark else ACCENT, radius=0.5, name="section tag")
    tf = b.text_frame
    tf.margin_left = tf.margin_right = Inches(0.1)
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.name, r.font.size, r.font.bold, r.font.color.rgb = BODY, Pt(11), True, WHITE


def title(s, t, label=None, color=INK):
    if label:
        tag(s, label)
    text(s, MX, 0.88, CW, 0.75, [t], size=30, font=HEAD, bold=True, color=color,
         anchor=MSO_ANCHOR.TOP, name="title")


def stat(s, x, y, w, value, label, vcolor=ACCENT, lcolor=MUTED, vsize=36, lsize=13):
    text(s, x, y, w, 0.62, [value], size=vsize, font=HEAD, bold=True, color=vcolor)
    text(s, x, y + 0.12 + vsize / 72 * 1.2, w, 0.7, [label], size=lsize, color=lcolor, line=0.95)


def notes(s, t):
    s.notes_slide.notes_text_frame.text = t.strip()


def footer(s, n, dark=False):
    text(s, W - MX - 0.6, H - 0.42, 0.6, 0.25, [str(n)], size=10, color=SOFT_WHITE if dark else MUTED,
         align=PP_ALIGN.RIGHT)


B = lambda *runs: list(runs)          # one paragraph of runs
b = lambda t: (t, {"bold": True})
n = lambda t: (t, {})


# ================================================================== 1. title
s = slide(DARK)
tag(s, "SOCIAL AND TECHNOLOGICAL NETWORKS · COURSE PROJECT", y=1.55)
text(s, MX, 2.15, 11.5, 1.2, ["Follow the money"], size=60, font=HEAD, bold=True, color=WHITE)
text(s, MX, 3.35, CW, 1.0, ["The global football transfer market as a directed, fee-weighted network", "2015/16 – 2025/26"],
     size=24, color=SOFT_WHITE)
text(s, MX, 4.45, CW, 0.45, ["Khaled Elsissi"], size=20, bold=True, color=WHITE, name="presenter")
for i, (v, l) in enumerate([("56,128", "player moves"), ("10,709", "paid transfers"), ("€69.4bn", "in transfer fees"),
                            ("11", "seasons")]):
    stat(s, MX + i * 2.9, 5.25, 2.7, v, l, vcolor=ACCENT, lcolor=SOFT_WHITE, vsize=32, lsize=14)
notes(s, """
[0:00 – 0:20]
Hello. My project treats the football transfer market as a network. Every paid transfer moves money between two clubs; eleven seasons of transfers give a directed, weighted network of about two thousand clubs and seventy billion euros.
I use the course tools to ask how this network changed, which roles clubs play, and what makes two clubs trade.
""")

# ================================================================== 2. objectives
s = slide()
title(s, "Three questions about a €69bn network", "OBJECTIVES")
cards = [
    ("RQ1", "How has the market's structure changed?", "Growth, concentration, small-world structure and communities, season by season since 2015/16."),
    ("RQ2", "Which roles do clubs play?", "Buyers, sellers, traders and brokers: found from network position, then compared with league tiers."),
    ("RQ3", "What drives a transfer?", "Homophily, prestige, past ties or network proximity: tested against null models and by edge prediction."),
]
cw, gap = (CW - 2 * 0.4) / 3, 0.4
for i, (rq, head, body) in enumerate(cards):
    x = MX + i * (cw + gap)
    box(s, x, 1.95, cw, 3.3, name=f"{rq} card")
    text(s, x + 0.35, 2.25, cw - 0.7, 0.6, [rq], size=34, font=HEAD, bold=True, color=ACCENT)
    text(s, x + 0.35, 2.95, cw - 0.7, 0.9, [head], size=20, font=HEAD, bold=True)
    text(s, x + 0.35, 3.9, cw - 0.7, 1.3, [body], size=15, color=MUTED)
text(s, MX, 5.65, CW, 1.2, [B(b("Why a network view? "),
     n("A transfer is a relation between two clubs. Market power, brokerage and choice of partners are properties of a club's "
       "position among other clubs, not of the club alone, so graph measures can see what club-level tables cannot."))],
     size=16, color=INK)
footer(s, 2)
notes(s, """
[0:20 – 1:00]
I have three research questions.
RQ1, structural change: the market grew a lot, but did it also become more concentrated, and how does it compare with random graphs?
RQ2, club roles: from network position alone, can we find types of clubs, such as buyers, sellers and brokers, and do they match league tiers?
RQ3, drivers: do clubs trade because they are similar, close in the network, more prestigious, or because they traded before?
I use a network because all three questions are about relations: who trades with whom, and who sits between whom.
""")

# ================================================================== 3. data
s = slide()
title(s, "Data: eleven seasons of Transfermarkt transfers", "DATA")
for i, (v, l) in enumerate([("56,128", "player moves after cleaning"), ("10,709", "paid transfers (fee > 0): the main network"),
                            ("€69.4bn", "in paid fees"), ("91%", "of fees kept by the coverage filter")]):
    r, c = divmod(i, 2)
    stat(s, MX + c * 2.95, 1.95 + r * 1.75, 2.7, v, l)
text(s, 6.9, 1.95, 5.85, 4.9, [
    B(b("Source: "), n("dcaribou “Football Data from Transfermarkt” (Kaggle), seasons 2015/16 – 2025/26.")),
    B(b("Coverage bias fixed: "), n("17 leagues only enter the data in 2024/25. A transfer is kept only if at least one club "
                                     "plays in one of the 14 leagues covered in every season.")),
    B(b("Clubs cleaned: "), n("youth and reserve teams merged into the parent club (Barça B → Barcelona); "
                              "pseudo-clubs removed (Retired, Without Club …).")),
    B(b("Labels per season: "), n("each club's league and tier (Big-5, other core Europe, lower tiers, outside core) "
                                  "come from the matches it played that season.")),
    B(b("Fees "), n("are also normalised by the season total, so seasons of different size can be compared.")),
], size=15, bullets=True, space_after=10)
footer(s, 3)
notes(s, """
[1:00 – 1:45]
The data is the public Transfermarkt dataset on Kaggle: about fifty-six thousand moves after cleaning, of which eleven thousand paid transfers carry sixty-nine billion euros.
The key cleaning decision is coverage. Seventeen leagues were only added to the data in 2024, which would make the network seem to explode in the last two seasons. So I keep a transfer only if at least one club is in one of the fourteen leagues covered in every season. That keeps ninety-one percent of the money and makes seasons comparable.
I also merged youth and reserve teams into their parent club and removed pseudo-clubs like "Retired".
""")

# ================================================================== 4. network construction
s = slide()
title(s, "The market as a directed, fee-weighted graph", "NETWORK CONSTRUCTION")
picture(s, FIG / "06_league_network_map.png", MX, 1.75, 6.9, 5.2)
text(s, 7.85, 1.95, 4.9, 4.9, [
    B(b("Node "), n("= a club (rolled up to leagues for this overview).")),
    B(b("Edge u → v "), n("= a player moved from u to v. Weight = total fee, plus the number of transfers.")),
    B(b("Money flows against the edge: "), n("in-strength = € spent, out-strength = € received.")),
    B(b("Snapshots: "), n("one graph per season and per era (pre-COVID, COVID, recent), plus the pooled period.")),
    B(b("Main network: "), n("paid transfers only. Robustness network: all moves incl. loans, unweighted.")),
], size=15, bullets=True, space_after=10)
footer(s, 4)
notes(s, """
[1:45 – 2:30]
A node is a club. An edge from u to v means a player moved from u to v, so money flows the other way: in-strength is money spent, out-strength is money received.
Several transfers between the same pair become one edge, with the summed fee as weight and the number of transfers as a count. I build one graph per season and one per era: before COVID, during COVID and recent.
The picture shows the recent era rolled up to leagues: the Premier League in the middle receives the thick arrows from every other big league.
The main network uses paid transfers only, because a fee is a real economic decision; loans form a separate robustness network.
""")

# ================================================================== 5. theory
s = slide()
title(s, "Theoretical background", "THEORY")
concepts = [
    ("Random-graph baseline", "Erdős–Rényi G(n, m) with the same size is the baseline for path length L and clustering C (Watts–Strogatz).", "RQ1"),
    ("Heavy tails & power laws", "Strength distributions fitted by maximum likelihood; power law tested against log-normal (Clauset et al.).", "RQ1"),
    ("Communities", "Louvain modularity Q, compared with a configuration-model null that keeps every club's degree.", "RQ1"),
    ("Ranking & centrality", "PageRank (prestige), HITS hubs (suppliers of strong buyers), betweenness and participation (brokers).", "RQ2"),
    ("Homophily & weak ties", "Newman assortativity r on the mixing matrix; brokers as bridges between communities (Granovetter).", "RQ2 · RQ3"),
    ("Edge prediction", "Common neighbours and Adamic–Adar (triadic closure), preferential attachment (rich-get-richer).", "RQ3"),
]
cw, ch, gx, gy = (CW - 2 * 0.3) / 3, 2.3, 0.3, 0.3
for i, (head, body, rq) in enumerate(concepts):
    r, c = divmod(i, 3)
    x, y = MX + c * (cw + gx), 1.85 + r * (ch + gy)
    box(s, x, y, cw, ch, name=f"concept {i + 1}")
    text(s, x + 0.3, y + 0.25, cw - 0.6, 0.35, [rq], size=12, bold=True, color=ACCENT)
    text(s, x + 0.3, y + 0.6, cw - 0.6, 0.45, [head], size=18, font=HEAD, bold=True)
    text(s, x + 0.3, y + 1.1, cw - 0.6, 1.1, [body], size=14, color=MUTED)
footer(s, 5)
notes(s, """
[2:30 – 3:15]
These are the course concepts I use.
For RQ1: Erdős–Rényi graphs of the same size are the baseline for the small-world test; power laws are fitted with the Clauset–Shalizi–Newman method and compared with a log-normal; Louvain communities are compared with a configuration model, a random graph that keeps every club's degree.
For RQ2: PageRank for prestige, HITS hubs for clubs that supply strong buyers, and betweenness and participation for brokers, which links to Granovetter's weak ties.
For RQ3: Newman's assortativity for homophily, and edge prediction with common neighbours and Adamic–Adar, which express triadic closure, and preferential attachment, which expresses rich-get-richer.
""")

# ================================================================== 6. methodology
s = slide()
title(s, "Method: every pattern is tested against a null model", "METHODOLOGY")
steps = [
    ("1", "Build", "Clean transfers → club and league graphs per season and per era."),
    ("2", "RQ1 · Structure", "Per-season metrics vs Erdős–Rényi and configuration-model nulls; Kendall's τ trends."),
    ("3", "RQ2 · Roles", "Six position features per club and era → k-means (k = 4 by silhouette); stability by ARI."),
    ("4", "RQ3 · Drivers", "Homophily vs a buyer-shuffle null; edge prediction with logistic regression and random forest."),
]
sw, sg = (CW - 3 * 0.35) / 4, 0.35
for i, (num, head, body) in enumerate(steps):
    x = MX + i * (sw + sg)
    box(s, x, 1.9, sw, 2.7, name=f"step {num}")
    text(s, x + 0.3, 2.1, 0.6, 0.6, [num], size=30, font=HEAD, bold=True, color=ACCENT)
    text(s, x + 0.3, 2.75, sw - 0.6, 0.4, [head], size=17, font=HEAD, bold=True)
    text(s, x + 0.3, 3.2, sw - 0.6, 1.3, [body], size=13.5, color=MUTED)
    if i < 3:
        a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + sw + 0.07), Inches(3.12), Inches(0.21), Inches(0.26))
        a.fill.solid(); a.fill.fore_color.rgb = ACCENT; a.line.fill.background()
text(s, MX, 4.95, CW, 0.4, ["Three safeguards"], size=18, font=HEAD, bold=True)
guards = [
    ("Null models", "Separate real structure from what size and degree alone would produce."),
    ("Size control", "Seasons have 360 → 661 clubs; subsampling removes size artefacts before comparing them."),
    ("No leakage", "Edge prediction: features from past seasons only. Train 2015–19 → 2019–22, test 2015–22 → 2022–26."),
]
gw = (CW - 2 * 0.35) / 3
for i, (h_, b_) in enumerate(guards):
    x = MX + i * (gw + 0.35)
    text(s, x, 5.45, gw, 1.4, [B(b(h_ + ". "), n(b_))], size=15, color=INK)
footer(s, 6)
notes(s, """
[3:15 – 3:55]
Four steps: build the graphs, then one analysis block per research question.
The common thread is that every pattern is compared with a null model: random graphs for small-world and communities, and for homophily a null where I shuffle who buys from whom within each season but keep every club's activity.
Two more safeguards. Size control: the network almost doubles, and some measures change with size alone, so I compare seasons on equal-size subsamples. And no leakage: edge-prediction features come from past seasons only, and the model predicts the next era.
""")

# ================================================================== 7. RQ1a
s = slide()
title(s, "The market quadrupled and spread out, mostly to English clubs", "RQ1 · STRUCTURAL CHANGE")
picture(s, FIG / "03_concentration_trends.png", MX, 1.75, 7.6, 5.25, align="left")
rx = 8.65
for i, (v, l) in enumerate([("€2.7bn → €10.9bn", "paid volume per season; clubs 360 → 661, mean degree 2.6 → 4.5"),
                            ("40% → 27%", "share of all spending by the top-10 clubs"),
                            ("7 → 20", "Premier League clubs spending > €50m in a season; PL share stays ≈ 35%"),
                            ("85% → 72%", "Big-5 share of spending; outside-core buyers (Saudi Arabia) ≈ 10–13% since 2023")]):
    stat(s, rx, 1.85 + i * 1.28, 4.1, v, l, vsize=24, lsize=13)
footer(s, 7)
notes(s, """
[3:55 – 4:45]
The market quadrupled, from 2.7 to almost 11 billion euros a season, with a clear COVID dip, and it became denser.
Is it more concentrated? Not at club level: the top-ten clubs' share of spending fell from forty to twenty-seven percent.
But look at which clubs. The Premier League keeps about thirty-five percent of all spending, while the number of English clubs spending over fifty million went from seven to all twenty. Concentration moved from a few clubs to one league.
The other change is new buyers outside Europe's core, mostly Saudi Arabia from 2023, which pushed the Big-5 share from eighty-five to seventy-two percent.
""")

# ================================================================== 8. RQ1b
s = slide()
title(s, "Heavy-tailed, weakly clustered, money crosses communities", "RQ1 · STRUCTURE")
picture(s, FIG / "03_strength_ccdf.png", MX, 1.7, 7.4, 2.75, align="left")
picture(s, FIG / "03_modularity_vs_null.png", MX, 4.5, 7.4, 2.6, align="left")
text(s, 8.4, 1.85, 4.35, 5.1, [
    B(b("Heavy tails, not scale-free: "), n("log-normal beats a power law (likelihood ratio), as multiplicative growth would produce.")),
    B(b("Weak small world: "), n("path length ≈ random (L/L_rand 0.9–0.98), clustering 1.5–5× random but tiny (C ≈ 0.02). Paid reciprocity only 2–5%.")),
    B(b("Weak communities: "), n("Q barely above the configuration model; ≈ 40% aligned with country.")),
    B(b("Fees cross communities: "), n("weighted Q is below its null, so big money flows between groups.")),
    B(b("Lesson: "), n("a falling Q and rising Gini were size artefacts, removed by subsampling.")),
], size=14, bullets=True, space_after=9)
footer(s, 8)
notes(s, """
[4:45 – 5:35]
Three structural properties.
Spending per club is heavy-tailed, but a log-normal fits better than a power law, so the network is not scale-free; log-normal is what multiplicative growth produces.
The small-world test is weak: paths are as short as random, and clustering is several times random but still tiny. Paid reciprocity is only two to five percent: money rarely flows both ways.
Communities are barely stronger than in a configuration model, and with fees as weights modularity is below the null: big money runs between communities.
Lesson: falling modularity and rising Gini over time were size effects that vanished on equal-size samples.
""")

# ================================================================== 9. RQ2a
s = slide()
title(s, "Four club roles emerge from network position alone", "RQ2 · CLUB ROLES")
picture(s, FIG / "04_role_map.png", MX, 1.65, CW, 3.55)
roles = [
    ("Core hub", "High volume and PageRank; buys and sells big. 74% Big-5; 96% of active PL clubs (recent era)."),
    ("Mid-market trader", "Medium volume, net sellers who also buy: River Plate, Gent, Freiburg."),
    ("Talent exporter", "Low PageRank, almost pure sellers; 49% outside core: Fluminense, Corinthians."),
    ("Pure buyer", "Spend without selling on: investment projects (Como, Paris FC) and Saudi clubs."),
]
rw = (CW - 3 * 0.3) / 4
for i, (h_, b_) in enumerate(roles):
    x = MX + i * (rw + 0.3)
    box(s, x, 5.3, rw, 1.55, name=f"role {h_}")
    text(s, x + 0.2, 5.42, rw - 0.4, 0.35, [h_], size=15, font=HEAD, bold=True)
    text(s, x + 0.2, 5.8, rw - 0.4, 1.0, [b_], size=12.5, color=MUTED)
text(s, MX, 6.95, CW, 0.3, ["k-means on 6 standardised features (volume, balance, PageRank, HITS hub, betweenness, participation); "
                            "k = 4 by silhouette (0.28); stable: ARI 0.94 across seeds, 0.92 on 80% subsamples."],
     size=11, color=MUTED)
footer(s, 9)
notes(s, """
[5:35 – 6:25]
For RQ2 I describe each club in each era by six network features: money volume, buyer-versus-seller balance, PageRank, HITS hub score, betweenness and participation. K-means with silhouette gives four clusters, stable across seeds and subsamples.
Each panel shows one role in blue against all clubs in grey.
Core hubs are big, prestigious clubs that buy and sell large amounts, like Chelsea, City and Benfica. Mid-market traders, like River Plate or Freiburg, are net sellers that also buy. Talent exporters, like Fluminense, almost only sell; half are outside Europe's core. Pure buyers spend without selling on: projects like Como and Paris FC, and smaller Saudi clubs.
""")

# ================================================================== 10. RQ2b
s = slide()
title(s, "Roles follow league tiers, and pure buyers rarely stay buyers", "RQ2 · ROLES AND TIERS")
picture(s, FIG / "04_role_by_tier.png", MX, 1.75, 7.3, 3.1, align="left")
for i, (v, l) in enumerate([("V = 0.37", "Cramér's V, role × tier (χ² p < 0.001): strong, not deterministic"),
                            ("0.84", "chance a Core hub is still a Core hub in the next era"),
                            ("33 of 46", "pure buyers become traders or hubs next era: invest first, then trade")]):
    stat(s, 8.4, 1.85 + i * 1.6, 4.35, v, l, vsize=30, lsize=13)
box(s, MX, 5.25, 7.3, 1.6, name="brokers")
text(s, MX + 0.3, 5.4, 6.7, 1.4, [B(b("Brokers are not the richest clubs. "),
     n("The highest betweenness and participation belong to non-Big-5 developers such as Benfica, Feyenoord and Shakhtar: "
       "they buy from one region and sell to another, bridging communities like Granovetter's weak ties "
       "(top-10% betweenness clubs have higher participation than other active clubs, Mann–Whitney p < 0.001)."))], size=14)
footer(s, 10)
notes(s, """
[6:25 – 7:05]
Do roles just repeat league tiers? Partly. Cramér's V is 0.37: three quarters of core hubs are Big-5 clubs and half of talent exporters are outside the core, but a fifth of core hubs come from other European leagues.
Top roles persist: a core hub stays a core hub eighty-four percent of the time. Pure buyers don't: thirty-three of forty-six become traders or hubs. They invest first, then start selling.
And the brokers between communities are not the richest clubs but developers like Benfica, Feyenoord and Shakhtar: the weak-tie bridge position.
""")

# ================================================================== 11. RQ3a
s = slide()
title(s, "Clubs trade at home far more than chance predicts", "RQ3 · HOMOPHILY")
picture(s, FIG / "05_homophily.png", MX, 1.65, CW, 3.95)
facts = [("4.8×", "same-country transfers vs the buyer-shuffle null: 35% observed vs 7% expected (r = 0.30, z ≈ 96)"),
         ("3.5×", "when weighted by fee: big money crosses borders more than ordinary transfers"),
         ("0.33 → 0.23", "country assortativity is falling (Kendall τ = −0.67, p = 0.003) but stays far above 0")]
fw = (CW - 2 * 0.4) / 3
for i, (v, l) in enumerate(facts):
    stat(s, MX + i * (fw + 0.4), 5.8, fw, v, l, vsize=24, lsize=13)
footer(s, 11)
notes(s, """
[7:05 – 7:50]
RQ3, first homophily. Thirty-five percent of paid transfers are domestic. In the null model, which shuffles buyers but keeps every club's activity, it would be seven percent. So domestic trade is almost five times more common than chance; assortativity is 0.30, about ninety-six standard deviations above the null.
Weighted by fee the ratio drops to 3.5: expensive transfers are the international ones, matching RQ1.
And homophily is slowly declining, from 0.33 to 0.23, but it stays far from random.
""")

# ================================================================== 12. RQ3b
s = slide()
title(s, "Who trades next is predictable: proximity, size and similarity", "RQ3 · EDGE PREDICTION")
for i, (v, l) in enumerate([("AUC 0.91", "predicting 2022–26 links from the 2015–22 network"),
                            ("27×", "better than random: average precision 0.10 vs base rate 0.37%"),
                            ("1 in 4", "of the 1,000 top-ranked pairs really traded"),
                            ("82%", "of real links were new pairs (AUC 0.89 on them alone)")]):
    stat(s, MX, 1.8 + i * 1.28, 3.6, v, l, vsize=26, lsize=13)
picture(s, FIG / "05_driver_ablation.png", 4.55, 1.75, 8.2, 2.75)
text(s, 4.55, 4.75, 8.2, 2.2, [
    B(b("Homophily is irreplaceable: "), n("removing it costs 20% of performance, the most of any group.")),
    B(b("Proximity and size predict most on their own: "), n("shared partners (Adamic–Adar, triadic closure) and preferential attachment. They overlap: big clubs have many partners.")),
    B(b("Prestige gap adds nothing, "), n("although 63% of fees flow to a club with higher PageRank.")),
], size=14, bullets=True, space_after=8)
footer(s, 12)
notes(s, """
[7:50 – 8:50]
Second, edge prediction. For every pair of clubs I compute features from the past network: same country or tier, past ties, shared partners, preferential attachment and the PageRank gap, and predict which pairs trade in the next era.
AUC is 0.91. Because only 0.37% of pairs trade, I also report average precision: twenty-seven times better than random, and one in four of the top thousand pairs really traded. Eighty-two percent are new pairs, so the model is not just repeating old deals.
Removing one feature group at a time: homophily hurts most, nothing replaces it. Proximity and size are strongest alone but overlap. Prestige adds nothing, even though money flows upward.
""")

# ================================================================== 13. limitations
s = slide()
title(s, "Limitations and future work", "DISCUSSION")
cols = [
    ("Limitations", [
        "Transfermarkt fees are reported estimates; add-ons and undisclosed fees are missing.",
        "Coverage: clubs outside the 14 core leagues are only seen when they trade with them.",
        "Paid-only network leaves out loans (reciprocity ≈ 50% when loans are included).",
        "k-means assumes compact clusters; the four roles are a simplification of a continuum.",
        "Edge prediction shows association, not causation.",
    ]),
    ("Future work", [
        "Node embeddings (node2vec) and spectral clustering as alternative role detection.",
        "Cascades: does a record sale trigger a chain of purchases (“domino” transfers)?",
        "Agents as a hidden layer: a bipartite club–agent network behind network proximity.",
        "Link fees to club finances to test the multiplicative-growth explanation of the log-normal tail.",
    ]),
]
for i, (h_, items) in enumerate(cols):
    x = MX + i * (CW / 2 + 0.2)
    box(s, x, 1.85, CW / 2 - 0.2, 4.55, name=h_)
    text(s, x + 0.35, 2.1, CW / 2 - 0.9, 0.45, [h_], size=20, font=HEAD, bold=True, color=ACCENT if i else INK)
    text(s, x + 0.35, 2.7, CW / 2 - 0.9, 4.0, items, size=15, bullets=True, space_after=10)
footer(s, 13)
notes(s, """
[8:50 – 9:15]
Limitations: fees are reported estimates, clubs outside the core are only seen when they trade with it, loans are left out, the four roles simplify a continuum, and prediction shows association, not causation.
Future work fits the course topics I did not use: embeddings or spectral methods for roles, and cascade models for chains of transfers.
""")

# ================================================================== 14. conclusions
s = slide(DARK)
tag(s, "CONCLUSIONS")
text(s, MX, 0.88, CW, 0.75, ["What the network shows"], size=30, font=HEAD, bold=True, color=WHITE)
concl = [
    ("RQ1", "Growth without club concentration, but concentration in one league",
     "Volume ×4 and spread over more clubs, yet the Premier League is the network's sink; new outside-core buyers since 2023."),
    ("RQ2", "Roles are structural and tied to tiers, but not fixed",
     "Core hubs, traders, exporters and buyers; brokers are developing clubs, and buyers turn into traders."),
    ("RQ3", "Transfers follow opportunity, filtered by similarity",
     "Shared partners and size predict who trades; same-country preference is irreplaceable; prestige alone is not a driver."),
]
for i, (rq, h_, b_) in enumerate(concl):
    y = 1.95 + i * 1.45
    box(s, MX, y, CW, 1.25, fill=DARK_2, name=f"conclusion {rq}")
    text(s, MX + 0.35, y + 0.22, 1.0, 0.6, [rq], size=26, font=HEAD, bold=True, color=ACCENT)
    text(s, MX + 1.55, y + 0.17, CW - 1.9, 0.45, [h_], size=19, font=HEAD, bold=True, color=WHITE)
    text(s, MX + 1.55, y + 0.62, CW - 1.9, 0.6, [b_], size=14.5, color=SOFT_WHITE)
text(s, MX, 6.5, CW, 0.5, ["Thank you. Questions?"], size=22, font=HEAD, bold=True, color=WHITE)
footer(s, 14, dark=True)
notes(s, """
[9:15 – 9:45]
To conclude.
RQ1: the market quadrupled and spread over more clubs, but concentration moved into one league, the Premier League, and new buyers appeared outside Europe.
RQ2: clubs fall into four structural roles that follow tiers but are not fixed.
RQ3: who trades follows opportunity, being close and being big, filtered by similarity; prestige alone does not explain it.
Thank you, I'm happy to take questions.
""")

# ================================================================== 15. references (backup)
s = slide()
title(s, "References", "BACKUP")
refs = [
    "Barabási, A.-L. & Albert, R. (1999). Emergence of scaling in random networks. Science 286.",
    "Blondel, V. et al. (2008). Fast unfolding of communities in large networks. J. Stat. Mech.",
    "Clauset, A., Shalizi, C. R. & Newman, M. E. J. (2009). Power-law distributions in empirical data. SIAM Review 51.",
    "Erdős, P. & Rényi, A. (1959). On random graphs I. Publicationes Mathematicae 6.",
    "Granovetter, M. (1973). The strength of weak ties. American Journal of Sociology 78.",
    "Guimerà, R. & Amaral, L. A. N. (2005). Functional cartography of complex metabolic networks. Nature 433.",
    "Guimerà, R., Sales-Pardo, M. & Amaral, L. A. N. (2004). Modularity from fluctuations in random graphs. Phys. Rev. E 70.",
    "Kleinberg, J. (1999). Authoritative sources in a hyperlinked environment. J. ACM 46.",
    "Liben-Nowell, D. & Kleinberg, J. (2007). The link-prediction problem for social networks. JASIST 58.",
    "McPherson, M., Smith-Lovin, L. & Cook, J. (2001). Birds of a feather: homophily in social networks. Annu. Rev. Sociol. 27.",
    "Newman, M. E. J. (2003). Mixing patterns in networks. Phys. Rev. E 67.",
    "Page, L., Brin, S., Motwani, R. & Winograd, T. (1999). The PageRank citation ranking. Stanford InfoLab.",
    "Watts, D. J. & Strogatz, S. H. (1998). Collective dynamics of ‘small-world’ networks. Nature 393.",
    "Data: dcaribou, “Football Data from Transfermarkt”, Kaggle (accessed 2026).",
]
text(s, MX, 1.8, CW, 5.2, refs, size=12.5, color=INK, space_after=4)
footer(s, 15)
notes(s, "Backup slide, not presented. Use it if asked where a method comes from.")

OUT.parent.mkdir(exist_ok=True)
prs.save(OUT)
print(f"wrote {OUT} ({len(prs.slides)} slides)")
