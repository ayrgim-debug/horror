"""Builds GTA_VI_Presentation_RU.pptx (16:9, 10 slides, Russian with English accents).

Run:  python3 build_pptx.py      (needs python-pptx, Pillow, lxml)
Assets are read from ./assets.

Palette: #0A0A0A, #1A1A1A, #F5F2EC, #E91E8C, #00C9B7, #C9A96E, #D9776B.
Type: Times New Roman (display, has full Cyrillic), Helvetica Neue Light (text).
Motion: fade slide transitions and fade-in entrances only (no fly-ins).
Every animated shape gets a matching <p:bldLst> entry so PowerPoint keeps it.
"""
import os
import re

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn
from pptx.util import Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
OUT = os.path.join(HERE, "GTA_VI_Presentation_RU.pptx")

BLACK = "0A0A0A"
ASPHALT = "1A1A1A"
PEARL = "F5F2EC"
PEARL_TXT = "F0EDE8"
GRAPHITE = "2D2D2D"
PINK = "E91E8C"
GOLD = "C9A96E"

SERIF = "Times New Roman"
SANS = "Helvetica Neue Light"
SANS_REG = "Helvetica Neue"
SW, SH = 13.333, 7.5
TOTAL = 10
CENTER = PP_ALIGN.CENTER
LEFT = PP_ALIGN.LEFT
RIGHT = PP_ALIGN.RIGHT

prs = Presentation()
prs.slide_width = Inches(SW)
prs.slide_height = Inches(SH)
BLANK = prs.slide_layouts[6]


def rgb(h):
    return RGBColor.from_string(h)


def _cyr(s):
    return any("\u0400" <= c <= "\u04ff" for c in s)


def new_slide(bg):
    s = prs.slides.add_slide(BLANK)
    f = s.background.fill
    f.solid()
    f.fore_color.rgb = rgb(bg)
    return s


def tbox(s, x, y, w, h, paras, align=LEFT, anchor=MSO_ANCHOR.TOP, ls=None):
    """paras: list of paragraphs; each paragraph is a list of (text, opts) runs.
    Language is set per run: Cyrillic -> ru-RU, otherwise en-US."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, runs in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if ls:
            p.line_spacing = ls
        for txt, o in runs:
            r = p.add_run()
            r.text = txt
            fo = r.font
            fo.name = o.get("font", SANS)
            fo.size = Pt(o.get("size", 12))
            fo.italic = o.get("italic", False)
            fo.color.rgb = rgb(o.get("color", PEARL_TXT))
            rPr = r._r.get_or_add_rPr()
            rPr.set("lang", "ru-RU" if _cyr(txt) else "en-US")
            if o.get("spc"):
                rPr.set("spc", str(o["spc"]))
    return tb


def text(s, x, y, w, h, content, font=SANS, size=12, color=PEARL_TXT, italic=False,
         spc=0, align=LEFT, anchor=MSO_ANCHOR.TOP, ls=None):
    o = dict(font=font, size=size, color=color, italic=italic, spc=spc)
    paras = [[(ln, o)] for ln in content.split("\n")]
    return tbox(s, x, y, w, h, paras, align, anchor, ls)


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
    """Insert an image that fills the box (x, y, w, h) with a centred crop."""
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
    return text(s, 11.2, 6.95, 1.6, 0.3, f"{n:02d} / {TOTAL:02d}", size=9, color=color,
                spc=200, align=RIGHT)


def label(s, content, color=GOLD, x=0.8, y=0.7, align=LEFT, w=8):
    return text(s, x, y, w, 0.3, content, font=SANS_REG, size=10, color=color, spc=400,
                align=align)


# ------------------------------------------------------------ animation XML
def _timing_xml(items):
    """items: list of (shape, delay_ms, duration_ms). Fade-in entrances only.
    The first effect starts automatically when the slide appears; the rest
    run 'With Previous' with their own delays, so the slide plays itself."""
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

    # Build list: one entry per animated shape. Text boxes and plain shapes need
    # bldP; pictures do not.
    bld = []
    seen = set()
    for shape, _, _ in items:
        sid = shape.shape_id
        if sid in seen:
            continue
        seen.add(sid)
        el = shape._element
        if el.tag == qn("p:sp"):
            if el.nvSpPr.cNvSpPr.get("txBox") == "1":
                bld.append(f'<p:bldP spid="{sid}" grpId="0"/>')
            else:
                bld.append(f'<p:bldP spid="{sid}" grpId="0" animBg="1"/>')
    bld_xml = f"<p:bldLst>{''.join(bld)}</p:bldLst>" if bld else ""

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
        f'</p:par></p:tnLst>{bld_xml}</p:timing>'
    )


def finish(s, items=()):
    """Add a fade slide transition and fade-in entrances. The slide number is
    animated automatically, arriving last."""
    items = list(items)
    for sh in s.shapes:
        if sh.has_text_frame and re.search(r"\d\d / \d\d$", sh.text_frame.text):
            items.append((sh, 1200, 900))
    sld = s._element
    anchor = sld.find(qn("p:clrMapOvr"))
    idx = list(sld).index(anchor) + 1 if anchor is not None else len(sld)
    sld.insert(idx, parse_xml(f'<p:transition {nsdecls("p")} spd="slow"><p:fade/></p:transition>'))
    if items:
        sld.insert(idx + 1, parse_xml(_timing_xml(items)))


# ---------------------------------------------------------------- 01 Титул
s = new_slide(BLACK)
lab = label(s, "ПРЕЗЕНТАЦИЯ · PRESENTATION", x=0, w=SW, align=CENTER, y=1.35)
t1 = text(s, 0, 2.0, SW, 1.1, "GRAND THEFT", font=SERIF, size=60, color=PEARL_TXT,
          spc=1200, align=CENTER, anchor=MSO_ANCHOR.BOTTOM)
t2 = text(s, 0, 3.1, SW, 1.1, "AUTO VI", font=SERIF, size=60, color=PEARL_TXT,
          spc=1200, align=CENTER, anchor=MSO_ANCHOR.TOP)
r1 = rule(s, (SW - 1.6) / 2, 4.5, 1.6, color=PINK)
t3 = text(s, 0, 4.75, SW, 0.5, "Leonida / Vice City", font=SERIF, size=22, color=GOLD,
          italic=True, align=CENTER)
finish(s, [(lab, 0, 1000), (t1, 300, 1600), (t2, 800, 1600), (r1, 1400, 1200),
           (t3, 1800, 1400)])

# ------------------------------------------------------------ 02 Манифест
s = new_slide(BLACK)
q = text(s, 1.5, 2.1, 10.33, 2.2,
         "«Самая тёмная сторона самого солнечного места в Америке.»",
         font=SERIF, size=34, color=PEARL_TXT, italic=True, align=CENTER,
         anchor=MSO_ANCHOR.MIDDLE, ls=1.2)
r = rule(s, (SW - 1.0) / 2, 4.5, 1.0, color=GOLD)
en = text(s, 1.5, 4.75, 10.33, 0.5, "The darkest side of the sunniest place in America.",
          font=SANS, size=13, color=GOLD, italic=True, spc=100, align=CENTER)
lab = label(s, "МАНИФЕСТ · MANIFESTO", x=0, w=SW, align=CENTER, y=1.4)
finish(s, [(lab, 0, 900), (q, 300, 2200), (r, 1300, 900), (en, 1700, 1400)])

# ---------------------------------------------------------------- 03 Мир
s = new_slide(BLACK)
bg = picture_cover(s, os.path.join(ASSETS, "leonida.jpg"), 0, 0, SW, SH)
lab = label(s, "ЛЕОНИДА · LEONIDA", color=PEARL_TXT)
band = alpha_rect(s, 0, 5.95, SW, 1.55, BLACK, 65)
cap = text(s, 0.8, 6.1, 11.7, 0.35, "Шесть регионов одного штата — один маршрут",
           font=SERIF, size=14, color=GOLD, italic=True)
line = rule(s, 0.8, 6.5, 11.73, color=GOLD)
regions = text(s, 0.8, 6.65, 11.7, 0.3,
               "VICE CITY  ·  LEONIDA KEYS  ·  GRASSRIVERS  ·  PORT GELLHORN  ·  AMBROSIA  ·  MOUNT KALAGA",
               size=11, color=PEARL_TXT, spc=200)
finish(s, [(bg, 0, 2500), (lab, 200, 1000), (band, 400, 1000), (cap, 900, 1000),
           (line, 1200, 900), (regions, 1500, 1200)])

# ---------------------------------------------------------- 04 Персонажи
s = new_slide(ASPHALT)
lab = label(s, "ГЕРОИ · THE CHARACTERS")
pj = picture_cover(s, os.path.join(ASSETS, "jason.jpg"), 1.2, 1.5, 3.9, 4.2)
pl = picture_cover(s, os.path.join(ASSETS, "lucia.jpg"), 8.2, 1.5, 3.9, 4.2)
nj = tbox(s, 1.2, 5.92, 3.9, 0.9, [
    [("Джейсон Дюваль", dict(font=SERIF, size=20, color=PEARL_TXT)),
     ("   Jason Duval", dict(font=SANS, size=10, color=GOLD, italic=True, spc=100))],
    [("Бывший военный, втянутый в торговлю", dict(font=SANS, size=10, color=PEARL_TXT))],
])
nl = tbox(s, 8.2, 5.92, 3.9, 0.9, [
    [("Люсия Каминос", dict(font=SERIF, size=20, color=PEARL_TXT)),
     ("   Lucia Caminos", dict(font=SANS, size=10, color=GOLD, italic=True, spc=100))],
    [("Первая играбельная героиня со времён GTA III", dict(font=SANS, size=10, color=PEARL_TXT))],
])
finish(s, [(lab, 0, 900), (pj, 300, 1600), (pl, 600, 1600), (nj, 1000, 1100),
           (nl, 1400, 1100)])

# ---------------------------------------------------------- 05 Сюжет
s = new_slide(PEARL)
lab = label(s, "СЮЖЕТ · THE STORY", color=GRAPHITE)
l1 = text(s, 0.8, 1.9, 11.8, 1.5, "Лёгкий куш", font=SERIF, size=96, color=GRAPHITE)
l2 = text(s, 0.8, 3.45, 11.8, 1.5, "пошёл не так.", font=SERIF, size=96, color=GRAPHITE)
r = rule(s, 0.8, 5.25, 2.2, color=PINK)
en = text(s, 0.8, 5.5, 11.8, 0.5, "An easy score goes wrong.", font=SANS, size=18,
          color=GRAPHITE, italic=True)
finish(s, [(lab, 0, 900), (l1, 300, 1400), (l2, 1100, 1400), (r, 1800, 900),
           (en, 2100, 1200)])

# ---------------------------------------------------- 06 Детали мира
s = new_slide(BLACK)
lab = label(s, "ДЕТАЛИ МИРА · WORLD DETAILS")
details = [("neon.jpg", "01", "Неоновый район", "NEON DISTRICT"),
           ("iguana.jpg", "02", "Дикая природа", "WILDLIFE"),
           ("asphalt.jpg", "03", "После шторма", "AFTER THE STORM")]
items = [(lab, 0, 900)]
for i, (fname, num, ru, en_txt) in enumerate(details):
    x = 0.8 + i * 4.25
    d = 300 + i * 500
    pic = picture_cover(s, os.path.join(ASSETS, fname), x, 2.2, 3.2, 2.6)
    frame = rule(s, x, 4.95, 3.2, color=GOLD)
    num_ru = tbox(s, x, 5.1, 3.2, 0.4, [[(f"{num}   ", dict(font=SANS_REG, size=10, color=GOLD, spc=200)),
                                         (ru, dict(font=SERIF, size=16, color=PEARL_TXT))]])
    num_en = text(s, x, 5.55, 3.2, 0.3, en_txt, size=9, color=PEARL_TXT, spc=300)
    items += [(pic, d, 1400), (frame, d + 500, 900), (num_ru, d + 700, 1000),
              (num_en, d + 900, 1000)]
finish(s, items)

# ------------------------------------------------ 07 Звук и технологии
s = new_slide(ASPHALT)
lab = label(s, "ЗВУК И ТЕХНОЛОГИИ · SOUND & TECHNOLOGY")
big = text(s, 0.8, 1.45, 7, 4.2, "34", font=SERIF, size=260, color=PEARL_TXT)
desc = tbox(s, 7.9, 3.25, 4.6, 1.9, [
    [("оригинальных трека", dict(font=SERIF, size=26, color=PEARL_TXT))],
    [("в официальном саундтреке", dict(font=SERIF, size=26, color=PEARL_TXT))],
    [("Original tracks on the official soundtrack album",
      dict(font=SANS, size=11, color=GOLD, italic=True))],
], ls=1.1)
line = rule(s, 0.8, 6.1, 11.73, color=GOLD)
plat = text(s, 0.8, 6.3, 11.7, 0.4, "RAGE Engine  ·  PS5  ·  Xbox Series X|S",
            size=12, color=GOLD, spc=300)
finish(s, [(lab, 0, 900), (big, 300, 1800), (desc, 900, 1300), (line, 1300, 900),
           (plat, 1500, 1000)])

# ------------------------------------------------------ 08 Регионы
s = new_slide(BLACK)
lab = label(s, "РЕГИОНЫ · THE REGIONS")
regions = [
    ("Vice City", "Неон, деньги и плохие решения. Столица Леониды."),
    ("Leonida Keys", "Островные цепочки, маршруты контрабанды, открытая вода."),
    ("Grassrivers", "Болота, аэроботы и существа, которые живут под поверхностью."),
    ("Port Gellhorn", "Портовый рабочий город с долгой памятью."),
    ("Ambrosia", "Сахарные поля и секреты маленьких городков."),
    ("Mount Kalaga", "Самая высокая точка штата. Смотреть не на что — официально."),
]
colw, gap, x0 = 1.85, 0.13, 0.8
items = [(lab, 0, 900)]
for i, (name, desc_txt) in enumerate(regions):
    x = x0 + i * (colw + gap)
    base = 300 + i * 220
    r = rule(s, x, 2.4, colw, color=GOLD)
    n = text(s, x, 2.6, colw, 0.3, f"0{i + 1}", size=10, color=GOLD, spc=200)
    nm = text(s, x, 2.95, colw, 1.0, name, font=SERIF, size=20, color=PEARL_TXT, ls=1.0)
    ds = text(s, x, 4.2, colw, 2.0, desc_txt, size=11, color=PEARL_TXT, ls=1.3)
    items += [(r, base, 900), (n, base + 150, 900), (nm, base + 300, 1000),
              (ds, base + 450, 1100)]
finish(s, items)

# ----------------------------------------------------- 09 Критика
s = new_slide(PEARL)
lab = label(s, "КРИТИКА · CRITICAL RECEPTION", color=GRAPHITE)
score = s.shapes.add_textbox(Inches(0.8), Inches(1.4), Inches(9), Inches(4.2))
tf = score.text_frame
tf.word_wrap = True
tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
p = tf.paragraphs[0]
for txt, size in (("99", 260), (" /100", 60)):
    rr = p.add_run()
    rr.text = txt
    rr.font.name = SERIF
    rr.font.size = Pt(size)
    rr.font.color.rgb = rgb(GRAPHITE)
    rr._r.get_or_add_rPr().set("lang", "en-US")
line = rule(s, 0.8, 5.75, 4.0, color=GOLD)
cap = tbox(s, 0.8, 5.95, 9, 0.8, [
    [("Metacritic — самая высокооценённая игра серии", dict(font=SANS, size=16, color=GRAPHITE))],
    [("Metacritic — highest-rated game in the series",
      dict(font=SANS, size=11, color=GRAPHITE, italic=True))],
])
finish(s, [(lab, 0, 900), (score, 300, 1600), (line, 1000, 900), (cap, 1300, 1200)])

# ------------------------------------------------------ 10 Финал
s = new_slide(BLACK)
line = rule(s, (SW - 2.4) / 2, 3.4, 2.4, color=GOLD)
fin_ru = text(s, 0, 2.0, SW, 1.2, "До встречи в Леониде.", font=SERIF, size=40,
              color=PEARL_TXT, italic=True, align=CENTER, anchor=MSO_ANCHOR.BOTTOM)
fin_en = text(s, 0, 3.6, SW, 0.4, "See you in Leonida.", font=SANS, size=14, color=GOLD,
              italic=True, align=CENTER)
c1 = text(s, 0, 4.4, SW, 0.3, "GRAND THEFT AUTO VI  ·  26.05.2026", font=SANS_REG, size=12,
          color=GOLD, spc=300, align=CENTER)
c2 = text(s, 0, 4.75, SW, 0.3, "PS5  /  Xbox Series X|S", size=11, color=PEARL_TXT,
          spc=200, align=CENTER)
c3 = text(s, 0, 6.4, SW, 0.3,
          "Контакты для прессы и инвесторов — по запросу  ·  Press & investor contacts on request",
          size=10, color=PEARL_TXT, spc=100, align=CENTER)
finish(s, [(line, 0, 1200), (fin_ru, 400, 1400), (fin_en, 900, 1200), (c1, 1300, 1000),
           (c2, 1600, 1000), (c3, 2000, 1200)])

prs.save(OUT)
print("saved", OUT, "slides:", len(prs.slides))
