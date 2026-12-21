"""Builds GTA_VI_Presentation.pptx (16:9, 10 slides) from the assets in ./assets.

Palette: #0A0A0A, #1A1A1A, #F5F2EC, #E91E8C, #00C9B7, #C9A96E, #D9776B.
Fonts: Didot (headings), Helvetica Neue Light (body).
Animations: fade slide transitions + staggered fade-in entrances (no fly-ins).
"""
import os

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn
from pptx.util import Emu, Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
OUT = os.path.join(HERE, "GTA_VI_Presentation.pptx")

BLACK = "0A0A0A"
ASPHALT = "1A1A1A"
PEARL = "F5F2EC"
PEARL_TXT = "F0EDE8"
GRAPHITE = "2D2D2D"
PINK = "E91E8C"
GOLD = "C9A96E"

SERIF = "Didot"
SANS = "Helvetica Neue Light"
SANS_REG = "Helvetica Neue"
SW, SH = 13.333, 7.5
TOTAL = 10

prs = Presentation()
prs.slide_width = Inches(SW)
prs.slide_height = Inches(SH)
BLANK = prs.slide_layouts[6]


def rgb(h):
    return RGBColor.from_string(h)


def new_slide(bg):
    s = prs.slides.add_slide(BLANK)
    f = s.background.fill
    f.solid()
    f.fore_color.rgb = rgb(bg)
    return s


def text(s, x, y, w, h, content, font=SANS, size=12, color=PEARL_TXT,
         italic=False, spc=0, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, ls=None):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, line in enumerate(content.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if ls:
            p.line_spacing = ls
        r = p.add_run()
        r.text = line
        fo = r.font
        fo.name = font
        fo.size = Pt(size)
        fo.italic = italic
        fo.color.rgb = rgb(color)
        if spc:
            r._r.get_or_add_rPr().set("spc", str(spc))
    return tb


def rule(s, x, y, w, color=GOLD, weight=0.75):
    sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Pt(weight))
    sh.fill.solid()
    sh.fill.fore_color.rgb = rgb(color)
    sh.line.fill.background()
    return sh


def alpha_rect(s, x, y, w, h, color, alpha_pct):
    sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = rgb(color)
    sh.line.fill.background()
    clr = sh._element.spPr.find(qn("a:solidFill"))[0]
    etree.SubElement(clr, qn("a:alpha")).set("val", str(alpha_pct * 1000))
    return sh


def picture_cover(s, path, x, y, w, h):
    """Insert an image filling the box (x, y, w, h) with a centred crop."""
    iw, ih = Image.open(path).size
    box_ar = w / h
    img_ar = iw / ih
    pic = s.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))
    if img_ar > box_ar:
        c = (1 - box_ar / img_ar) / 2
        pic.crop_left = c
        pic.crop_right = c
    elif img_ar < box_ar:
        c = (1 - img_ar / box_ar) / 2
        pic.crop_top = c
        pic.crop_bottom = c
    return pic


def slide_no(s, n, color):
    text(s, 11.2, 6.95, 1.6, 0.3, f"{n:02d} / {TOTAL:02d}", size=9, color=color,
         spc=200, align=PP_ALIGN.RIGHT)


def label(s, content, color=GOLD, x=0.8, y=0.7):
    text(s, x, y, 6, 0.3, content, font=SANS_REG, size=10, color=color, spc=500)


def _timing_xml(items):
    """items: list of (shape, delay_ms, duration_ms). All fade-in entrances."""
    counter = [4]

    def nid():
        counter[0] += 1
        return counter[0]

    effects = ""
    for i, (shape, delay, dur) in enumerate(items):
        sid = shape.shape_id
        a, b, c = nid(), nid(), nid()
        node = "afterEffect" if i == 0 else "withEffect"
        effects += (
            f'<p:par><p:cTn id="{a}" presetID="10" presetClass="entr" presetSubtype="0" '
            f'fill="hold" grpId="0" nodeType="{node}"><p:stCondLst><p:cond delay="{delay}"/>'
            f'</p:stCondLst><p:childTnLst>'
            f'<p:set><p:cBhvr><p:cTn id="{b}" dur="1" fill="hold"><p:stCondLst>'
            f'<p:cond delay="0"/></p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="{sid}"/>'
            f'</p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName>'
            f'</p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>'
            f'<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{c}" dur="{dur}"/>'
            f'<p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl></p:cBhvr></p:animEffect>'
            f'</p:childTnLst></p:cTn></p:par>'
        )
    return (
        f'<p:timing {nsdecls("p")}><p:tnLst><p:par><p:cTn id="1" dur="indefinite" '
        f'restart="never" nodeType="tmRoot"><p:childTnLst><p:seq concurrent="1" nextAc="seek">'
        f'<p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
        f'<p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/>'
        f'<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst>'
        f'<p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst>'
        f'<p:childTnLst>{effects}</p:childTnLst></p:cTn></p:par>'
        f'</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn>'
        f'<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond>'
        f'</p:prevCondLst><p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl>'
        f'<p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq></p:childTnLst></p:cTn>'
        f'</p:par></p:tnLst></p:timing>'
    )


def finish(s, items=()):
    """Attach a fade slide transition and (optionally) fade-in entrance timings."""
    sld = s._element
    anchor = sld.find(qn("p:clrMapOvr"))
    idx = list(sld).index(anchor) + 1 if anchor is not None else len(sld)
    transition = parse_xml(f'<p:transition {nsdecls("p")} spd="slow"><p:fade/></p:transition>')
    sld.insert(idx, transition)
    if items:
        sld.insert(idx + 1, parse_xml(_timing_xml(list(items))))


# ---------------------------------------------------------------- 01 Title
s = new_slide(BLACK)
t1 = text(s, 0, 2.75, SW, 1.0, "GRAND THEFT AUTO VI", font=SERIF, size=54,
          color=PEARL_TXT, spc=1400, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.BOTTOM)
r1 = rule(s, (SW - 1.6) / 2, 4.0, 1.6, color=PINK)
t2 = text(s, 0, 4.25, SW, 0.5, "Leonida / Vice City", font=SERIF, size=22, color=GOLD,
          italic=True, align=PP_ALIGN.CENTER)
slide_no(s, 1, GOLD)
finish(s, [(t1, 0, 1800), (r1, 900, 1400), (t2, 1300, 1400)])

# ---------------------------------------------------------- 02 Manifesto
s = new_slide(BLACK)
q = text(s, (SW - 10) / 2, 2.5, 10, 2.4,
         "\u201cThe darkest side of the sunniest place in America.\u201d",
         font=SERIF, size=40, color=PEARL_TXT, italic=True, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE, ls=1.2)
slide_no(s, 2, GOLD)
finish(s, [(q, 0, 2200)])

# ------------------------------------------------------------ 03 World
s = new_slide(BLACK)
bg = picture_cover(s, os.path.join(ASSETS, "leonida.jpg"), 0, 0, SW, SH)
label(s, "LEONIDA", color=PEARL_TXT)
band = alpha_rect(s, 0, 6.15, SW, 1.35, BLACK, 60)
line = rule(s, 0.8, 6.35, 11.73, color=GOLD)
regions = text(s, 0.8, 6.55, 11.7, 0.4,
               "VICE CITY    \u00b7    LEONIDA KEYS    \u00b7    GRASSRIVERS    \u00b7    "
               "PORT GELLHORN    \u00b7    AMBROSIA    \u00b7    MOUNT KALAGA",
               size=11, color=PEARL_TXT, spc=300)
slide_no(s, 3, PEARL_TXT)
finish(s, [(bg, 0, 2500), (band, 300, 1000), (line, 700, 900), (regions, 1100, 1200)])

# ------------------------------------------------------ 04 Characters
s = new_slide(ASPHALT)
label(s, "THE CHARACTERS")
pj = picture_cover(s, os.path.join(ASSETS, "jason.jpg"), 1.2, 1.5, 3.9, 4.4)
pl = picture_cover(s, os.path.join(ASSETS, "lucia.jpg"), 8.2, 1.5, 3.9, 4.4)
cj1 = text(s, 1.2, 6.1, 3.9, 0.4, "Jason Duval", font=SERIF, size=20, color=PEARL_TXT)
cj2 = text(s, 1.2, 6.45, 3.9, 0.3, "Former military \u00b7 pulled into the trade",
           size=10, color=GOLD, spc=100)
cl1 = text(s, 8.2, 6.1, 3.9, 0.4, "Lucia Caminos", font=SERIF, size=20, color=PEARL_TXT)
cl2 = text(s, 8.2, 6.45, 3.9, 0.3, "First playable heroine since GTA III",
           size=10, color=GOLD, spc=100)
slide_no(s, 4, GOLD)
finish(s, [(pj, 0, 1600), (cj1, 700, 1000), (cj2, 1000, 1000),
           (pl, 400, 1600), (cl1, 1100, 1000), (cl2, 1400, 1000)])

# ------------------------------------------------------- 05 Story
s = new_slide(PEARL)
label(s, "THE STORY", color=GRAPHITE)
l1 = text(s, 0.8, 2.2, 11.8, 1.5, "An easy score", font=SERIF, size=96, color=GRAPHITE)
l2 = text(s, 0.8, 3.7, 11.8, 1.5, "goes wrong.", font=SERIF, size=96, color=GRAPHITE)
slide_no(s, 5, GRAPHITE)
finish(s, [(l1, 0, 1400), (l2, 900, 1400)])

# ---------------------------------------------------- 06 World details
s = new_slide(BLACK)
label(s, "WORLD DETAILS")
details = [("neon.jpg", "01", "Neon District"),
           ("iguana.jpg", "02", "Wildlife"),
           ("asphalt.jpg", "03", "After the Storm")]
items = []
for i, (fname, num, cap) in enumerate(details):
    x = 0.8 + i * 4.25
    pic = picture_cover(s, os.path.join(ASSETS, fname), x, 2.2, 3.2, 2.6)
    frame = rule(s, x, 4.95, 3.2, color=GOLD)
    c = text(s, x, 5.1, 3.2, 0.3, f"{num}   {cap}", size=10, color=PEARL_TXT, spc=200)
    d = i * 500
    items += [(pic, d, 1400), (frame, d + 500, 900), (c, d + 700, 1000)]
slide_no(s, 6, GOLD)
finish(s, items)

# ------------------------------------------------ 07 Tech / music
s = new_slide(ASPHALT)
label(s, "SOUND & TECHNOLOGY")
big = text(s, 0.8, 1.45, 7, 4.2, "34", font=SERIF, size=260, color=PEARL_TXT)
desc = text(s, 7.9, 3.5, 4.6, 1.0, "Original tracks on the official soundtrack album",
            size=20, color=PEARL_TXT, ls=1.2)
line = rule(s, 0.8, 6.1, 11.73, color=GOLD)
plat = text(s, 0.8, 6.3, 11.7, 0.4, "RAGE Engine  \u00b7  PS5  \u00b7  Xbox Series X|S",
            size=12, color=GOLD, spc=300)
slide_no(s, 7, GOLD)
finish(s, [(big, 0, 1800), (desc, 600, 1200), (line, 1000, 900), (plat, 1200, 1000)])

# ------------------------------------------------------- 08 Regions
s = new_slide(BLACK)
label(s, "THE REGIONS")
regions = [
    ("Vice City", "Neon, money and bad decisions. The capital of Leonida."),
    ("Leonida Keys", "Island chains, smuggling routes, open water."),
    ("Grassrivers", "Swamps, airboats and things that live below the surface."),
    ("Port Gellhorn", "A working-class port town with a long memory."),
    ("Ambrosia", "Sugar fields and small-town secrets."),
    ("Mount Kalaga", "The highest point in the state. Nothing to see \u2014 officially."),
]
colw, gap, x0 = 1.85, 0.13, 0.8
items = []
for i, (name, desc_txt) in enumerate(regions):
    x = x0 + i * (colw + gap)
    base = i * 200
    r = rule(s, x, 2.4, colw, color=GOLD)
    n = text(s, x, 2.6, colw, 0.3, f"0{i + 1}", size=10, color=GOLD, spc=200)
    nm = text(s, x, 2.95, colw, 1.0, name, font=SERIF, size=22, color=PEARL_TXT, ls=1.0)
    ds = text(s, x, 4.2, colw, 2.0, desc_txt, size=11, color=PEARL_TXT, ls=1.3)
    items += [(r, base, 900), (n, base + 150, 900), (nm, base + 300, 1000), (ds, base + 450, 1100)]
slide_no(s, 8, GOLD)
finish(s, items)

# ------------------------------------------------- 09 Critical reception
s = new_slide(PEARL)
label(s, "CRITICAL RECEPTION", color=GRAPHITE)
score = s.shapes.add_textbox(Inches(0.8), Inches(1.4), Inches(9), Inches(4.2))
tf = score.text_frame
tf.word_wrap = True
tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
p = tf.paragraphs[0]
r_big = p.add_run()
r_big.text = "99"
r_big.font.name = SERIF
r_big.font.size = Pt(260)
r_big.font.color.rgb = rgb(GRAPHITE)
r_small = p.add_run()
r_small.text = " /100"
r_small.font.name = SERIF
r_small.font.size = Pt(60)
r_small.font.color.rgb = rgb(GRAPHITE)
line = rule(s, 0.8, 5.75, 4.0, color=GOLD)
cap = text(s, 0.8, 5.95, 8, 0.4, "Metacritic \u2014 highest-rated game in the series",
           size=16, color=GRAPHITE)
slide_no(s, 9, GRAPHITE)
finish(s, [(score, 0, 1600), (line, 900, 900), (cap, 1200, 1100)])

# -------------------------------------------------------- 10 Finale
s = new_slide(BLACK)
line = rule(s, (SW - 2.4) / 2, 3.55, 2.4, color=GOLD)
fin = text(s, 0, 2.3, SW, 1.0, "See you in Leonida.", font=SERIF, size=36, color=PEARL_TXT,
           italic=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.BOTTOM)
c1 = text(s, 0, 3.8, SW, 0.3, "GRAND THEFT AUTO VI  \u00b7  26.05.2026", size=12, color=GOLD,
          spc=300, align=PP_ALIGN.CENTER)
c2 = text(s, 0, 4.15, SW, 0.3, "PS5  /  Xbox Series X|S", size=11, color=PEARL_TXT,
          spc=200, align=PP_ALIGN.CENTER)
slide_no(s, 10, GOLD)
finish(s, [(line, 0, 1200), (fin, 500, 1400), (c1, 1100, 1000), (c2, 1400, 1000)])

prs.save(OUT)
print("saved", OUT, "slides:", len(prs.slides))
