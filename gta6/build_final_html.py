"""Builds GTA_VI_Leonida_Deck_RU_final.html: the final Russian HTML deck in the
same design as GTA_VI_Leonida_Deck_RU_v2.pdf (same coordinates, copy and palette),
with motion added on top: slide dissolves, staggered blur-fades, line draws,
slow photo drift, count-up numbers, grain and vignette.

Everything is self-contained: photos and fonts (Playfair Display + Inter,
Cyrillic + Latin subsets, woff2) are embedded, so one file opens offline.

Stage: 1200 x 675 px, scaled to fit the window. Positions are the PDF's points.
Run:  python3 build_final_html.py      (needs PyMuPDF, Pillow, fonttools, brotli)
"""
import base64
import html as htmllib
import io
import os

import pymupdf
from fontTools.ttLib import TTFont
from PIL import Image, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
FONTS_DIR = os.path.join(HERE, "fonts")
OUT = os.path.join(HERE, "GTA_VI_Leonida_Deck_RU_final.html")

W, H = 1200.0, 675.0
ML, MR = 72.0, 1128.0
TOTAL = 10


# ----------------------------------------------------------------- palette
def hx(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))


def css(c):
    return "#%02X%02X%02X" % tuple(round(v * 255) for v in c)


BLACK = hx("0A0A0A")
ASPHALT = hx("1A1A1A")
PEARL = hx("F5F2EC")
PEARL_TXT = hx("F0EDE8")
GRAPHITE = hx("2D2D2D")
PINK = hx("E91E8C")
GOLD = hx("C9A96E")
GOLD_DARK = hx("8F7244")
CORAL = hx("D9776B")
D_TXT = PEARL_TXT
D_MUTED = mix(PEARL_TXT, BLACK, 0.45)
D_FAINT = mix(PEARL_TXT, BLACK, 0.7)
L_TXT = GRAPHITE
L_MUTED = mix(GRAPHITE, PEARL, 0.42)

# ------------------------------------------------------------------- fonts
# key -> (css family, weight, style, cyrillic file, latin file)
FONT_SPEC = {
    "serif": ("Playfair Display", 400, "normal", "playfair-display-cyrillic-400-normal.ttf",
              "playfair-display-latin-400-normal.ttf"),
    "serif-i": ("Playfair Display", 400, "italic", "playfair-display-cyrillic-400-italic.ttf",
                "playfair-display-latin-400-italic.ttf"),
    "sans-l": ("Inter", 300, "normal", "inter-cyrillic-300-normal.ttf", "inter-latin-300-normal.ttf"),
    "sans-li": ("Inter", 300, "italic", "inter-cyrillic-300-italic.ttf", "inter-latin-300-italic.ttf"),
    "sans": ("Inter", 400, "normal", "inter-cyrillic-400-normal.ttf", "inter-latin-400-normal.ttf"),
    "sans-i": ("Inter", 400, "italic", "inter-cyrillic-400-italic.ttf", "inter-latin-400-italic.ttf"),
}
CYR_RANGE = "U+0301,U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116"
LAT_RANGE = ("U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,"
             "U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD")

MEASURE = {}  # key -> (cyr pymupdf.Font, latin pymupdf.Font)


def woff2_b64(path):
    f = TTFont(path)
    f.flavor = "woff2"
    buf = io.BytesIO()
    f.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


FONT_FACES = []
for key, (fam, wt, st, cyr, lat) in FONT_SPEC.items():
    cyr_p = os.path.join(FONTS_DIR, cyr)
    lat_p = os.path.join(FONTS_DIR, lat)
    MEASURE[key] = (pymupdf.Font(fontfile=cyr_p), pymupdf.Font(fontfile=lat_p))
    for path, rng in ((cyr_p, CYR_RANGE), (lat_p, LAT_RANGE)):
        FONT_FACES.append(
            "@font-face{font-family:'%s';font-weight:%d;font-style:%s;font-display:block;"
            "src:url(data:font/woff2;base64,%s) format('woff2');unicode-range:%s}"
            % (fam, wt, st, woff2_b64(path), rng))


def pick(key, ch):
    cyr, lat = MEASURE[key]
    cp = ord(ch)
    if 0x0400 <= cp <= 0x04FF:
        return cyr
    if lat.has_glyph(cp):
        return lat
    return cyr


def runs_split(text, key):
    out = []
    for ch in text:
        f = pick(key, ch)
        if out and out[-1][0] is f:
            out[-1][1] += ch
        else:
            out.append([f, ch])
    return out


def measure(text, key, size, tracking=0.0):
    return sum(f.text_length(chunk, fontsize=size) + tracking * len(chunk)
               for f, chunk in runs_split(text, key))


def wrap(text, key, size, width, tracking=0.0):
    lines, cur = [], ""
    for word in text.split(" "):
        trial = (cur + " " + word).strip()
        if measure(trial, key, size, tracking) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------ photos
def cover(src, w, h, grade=None, scale=1.6):
    im = Image.open(os.path.join(ASSETS, src)).convert("RGB")
    ar = w / h
    iw, ih = im.size
    if iw / ih > ar:
        nw = int(ih * ar)
        im = im.crop(((iw - nw) // 2, 0, (iw - nw) // 2 + nw, ih))
    else:
        nh = int(iw / ar)
        im = im.crop((0, (ih - nh) // 2, iw, (ih - nh) // 2 + nh))
    im = im.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    if grade is not None:
        im = ImageEnhance.Color(im).enhance(grade)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=84, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


# ------------------------------------------------------------------ slides
SECTIONS = [
    "I. Обложка", "II. Манифест", "III. Мир", "IV. Персонажи", "V. Сюжет",
    "VI. Детали", "VII. Звук и технологии", "VIII. Регионы", "IX. Критика", "X. Контакты",
]


class Slide:
    def __init__(self, bg, light=False):
        self.bg = bg
        self.light = light
        self.parts = []

    # text line: baseline y, runs = [(text, key, size, colour, tracking)]
    def draw(self, x, base, runs, align="l", w=None, d=0.0, count=None):
        total = sum(measure(t, k, s, tr) for (t, k, s, _, tr) in runs)
        if align == "c":
            x = x + ((w or 0) - total) / 2
        elif align == "r":
            x = x + (w or 0) - total
        size = runs[0][2]
        lh = size * 1.3
        asc, desc = MEASURE[runs[0][1]][1].ascender, MEASURE[runs[0][1]][1].descender
        offset = (lh - (asc - desc) * size) / 2 + asc * size
        top = base - offset
        spans = []
        for text, key, sz, col, tr in runs:
            cls = "f-" + key
            inner = htmllib.escape(text)
            if count and text == count[0]:
                inner = '<span data-count="%s">0</span>' % count[1]
            spans.append('<span class="%s" style="font-size:%spx;color:%s;letter-spacing:%.2fpx">%s</span>'
                         % (cls, sz, css(col), tr, inner))
        self.parts.append(
            '<div class="t" data-reveal style="left:%.2fpx;top:%.2fpx;line-height:%.2fpx;--d:%.2fs">%s</div>'
            % (x, top, lh, d, "".join(spans)))

    def para(self, x, base, width, text, key, size, col, lead=None, tracking=0.0, align="l", d=0.0):
        lead = lead or size * 1.3
        for i, line in enumerate(wrap(text, key, size, width, tracking)):
            self.draw(x, base + i * lead, [(line, key, size, col, tracking)], align=align, w=width, d=d)
        return base + (len(wrap(text, key, size, width, tracking)) - 1) * lead

    def hline(self, x0, x1, y, col, d=0.0, px=1.0):
        self.parts.append('<div class="hl" style="left:%.2fpx;top:%.2fpx;width:%.2fpx;height:%.2fpx;'
                          'background:%s;--d:%.2fs"></div>' % (x0, y, x1 - x0, px, css(col), d))

    def vline(self, x, y0, y1, col, d=0.0):
        self.parts.append('<div class="vl" style="left:%.2fpx;top:%.2fpx;height:%.2fpx;background:%s;'
                          '--d:%.2fs"></div>' % (x, y0, y1 - y0, css(col), d))

    def photo(self, src_uri, x, y, w, h, d=0.0, cls="ph", extra=""):
        self.parts.append('<div class="%s" data-reveal style="left:%.2fpx;top:%.2fpx;width:%.2fpx;'
                          'height:%.2fpx;--d:%.2fs;%s"><img src="%s" alt=""></div>'
                          % (cls, x, y, w, h, d, extra, src_uri))

    def raw(self, html_fragment):
        self.parts.append(html_fragment)

    def chrome(self, n, d=0.1):
        dark = not self.light
        muted = D_MUTED if dark else L_MUTED
        accent = GOLD if dark else GOLD_DARK
        txt = D_TXT if dark else L_TXT
        self.draw(ML, 40, [("GRAND THEFT AUTO VI", "sans", 7.5, muted, 2.2)], d=d)
        self.draw(0, 40, [("ЛЕОНИДА / ВАЙС-СИТИ", "sans", 7.5, muted, 2.2)], align="r", w=MR, d=d)
        self.hline(ML, MR, 54, mix(txt, self.bg, 0.82), d=0.0, px=0.5)
        self.draw(ML, 640, [(SECTIONS[n - 1].upper(), "sans", 7.5, accent, 2.2)], d=d + 0.1)
        self.draw(0, 640, [("%02d / %02d" % (n, TOTAL), "sans-l", 7.5, muted, 2.2)],
                  align="r", w=MR, d=d + 0.1)


def build_slides():
    S = []

    # 01 · Cover
    s = Slide(BLACK)
    s.chrome(1)
    s.draw(ML, 302, [("GRAND THEFT", "serif", 92, D_TXT, 3)], d=0.3)
    s.draw(ML, 398, [("AUTO ", "serif", 92, D_TXT, 3), ("VI", "serif-i", 92, PINK, 3)], d=0.6)
    s.hline(ML, ML + 180, 436, PINK, d=1.0, px=1.0)
    s.draw(ML, 468, [("ЛЕОНИДА / ВАЙС-СИТИ", "sans", 11, GOLD, 3.2)], d=1.2)
    s.draw(ML, 596, [("Брифинг для прессы и инвесторов", "sans-l", 10, D_MUTED, 0.8)], d=1.4)
    s.draw(ML, 612, [("Press & investor briefing · Vol. I — 2026", "sans-li", 9, D_FAINT, 0.6)], d=1.5)
    S.append(s)

    # 02 · Manifesto
    s = Slide(BLACK)
    s.chrome(2)
    s.draw(0, 250, [("МАНИФЕСТ", "sans", 8, GOLD, 3.2)], align="c", w=W, d=0.2)
    last = s.para(190, 326, 820, "Тёмная сторона самого солнечного места в Америке.",
                  "serif-i", 42, GOLD, lead=56, align="c", d=0.5)
    s.hline(W / 2 - 30, W / 2 + 30, last + 52, GOLD, d=1.0)
    s.draw(0, last + 96, [("The darkest side of the sunniest place in America.", "sans-li", 12, D_MUTED, 0.4)],
           align="c", w=W, d=1.3)
    S.append(s)

    # 03 · World
    s = Slide(BLACK)
    s.photo(cover("leonida.jpg", 1200, 675, grade=0.82, scale=1.3), 0, 0, W, H, d=0.0,
            cls="ph full")
    s.raw('<div class="fade-bottom" data-reveal style="--d:0.2s"></div>')
    s.draw(ML, 506, [("МИР · THE WORLD", "sans", 8, GOLD, 3.0)], d=0.6)
    s.draw(ML, 556, [("Леонида", "serif", 50, D_TXT, 1.0)], d=0.8)
    s.draw(ML, 592, [("Вайс-Сити · Леонида-Кис · Грассриверс · Порт-Гелльхорн · Амброзия · Маунт-Калага",
                      "sans-l", 9.5, D_TXT, 1.1)], d=1.0)
    s.draw(0, 64, [("Штат вечного солнца", "sans-li", 10, D_TXT, 0.8)], align="r", w=MR, d=0.4)
    s.draw(ML, 640, [("III. МИР", "sans", 7.5, GOLD, 2.2)], d=0.3)
    s.draw(0, 640, [("03 / 10", "sans-l", 7.5, D_TXT, 2.2)], align="r", w=MR, d=0.3)
    S.append(s)

    # 04 · Characters
    s = Slide(ASPHALT)
    s.chrome(4)
    s.draw(ML, 98, [("ПЕРСОНАЖИ · THE CHARACTERS", "sans", 8, GOLD, 3.0)], d=0.2)
    PW, PH, py = 300, 380, 124
    s.photo(cover("jason.jpg", PW, PH, grade=0.6), 170, py, PW, PH, d=0.4)
    s.photo(cover("lucia.jpg", PW, PH, grade=0.6), 730, py, PW, PH, d=0.6)
    s.vline(W / 2, py, py + PH, mix(GOLD, ASPHALT, 0.55), d=0.8)
    s.draw(W / 2 - 14, py + PH / 2 + 10, [("&", "serif-i", 26, GOLD, 0)], align="c", w=28, d=1.0)
    for x, en, ru, desc, d in [
        (170, "JASON DUVAL", "Джейсон Дюваль", "Бывший военный. Слишком глубоко увяз с не теми людьми.", 0.9),
        (730, "LUCIA CAMINOS", "Люсия Каминос",
         "Первая полностью играбельная героиня со времён GTA III. План есть у неё.", 1.1),
    ]:
        s.draw(x, 530, [(en, "sans", 7.5, GOLD, 2.4)], d=d)
        s.draw(x, 558, [(ru, "serif", 24, D_TXT, 0.4)], d=d + 0.1)
        s.para(x, 582, PW, desc, "sans-l", 10.5, D_MUTED, lead=15, d=d + 0.2)
    S.append(s)

    # 05 · Story
    s = Slide(PEARL, light=True)
    s.chrome(5)
    s.draw(ML, 98, [("СЮЖЕТ · THE STORY", "sans", 8, GOLD_DARK, 3.0)], d=0.2)
    s.draw(ML, 300, [("Лёгкий куш", "serif", 96, L_TXT, 0.5)], d=0.4)
    s.draw(ML, 402, [("идёт прахом.", "serif-i", 96, CORAL, 0.5)], d=0.9)
    s.draw(ML, 452, [("An easy score goes wrong.", "sans-li", 14, L_MUTED, 0.4)], d=1.4)
    s.hline(ML, ML + 240, 486, GOLD_DARK, d=1.7)
    S.append(s)

    # 06 · World details
    s = Slide(PEARL, light=True)
    s.chrome(6)
    s.draw(ML, 98, [("ДЕТАЛИ · WORLD DETAILS", "sans", 8, GOLD_DARK, 3.0)], d=0.2)
    s.draw(ML, 158, [("Одержимость живёт в мелочах.", "serif", 34, L_TXT, 0.2)], d=0.4)
    DW, DH, dy = 300, 250, 214
    for i, (src, idx, en, ru) in enumerate([
        ("neon.jpg", "01", "NEON DISTRICT", "Вывеска всё ещё гудит."),
        ("iguana.jpg", "02", "WILDLIFE", "Игуана держит позу."),
        ("asphalt.jpg", "03", "AFTER THE STORM", "Гроза уходит, оставив свет."),
    ]):
        x = ML + i * (DW + 78)
        d = 0.6 + i * 0.25
        s.photo(cover(src, DW, DH), x, dy, DW, DH, d=d)
        s.draw(x, dy + DH + 26, [("%s  ·  %s" % (idx, en), "sans", 7.5, GOLD_DARK, 2.0)], d=d + 0.3)
        s.draw(x, dy + DH + 52, [(ru, "serif-i", 17, L_TXT, 0)], d=d + 0.5)
    S.append(s)

    # 07 · Sound & technology
    s = Slide(BLACK)
    s.chrome(7)
    s.draw(ML - 6, 468, [("34", "serif", 300, D_TXT, -4)], d=0.4, count=("34", "34"))
    s.hline(536, 596, 330, GOLD, d=1.0)
    s.draw(536, 372, [("оригинальных трека", "serif", 30, D_TXT, 0)], d=1.1)
    s.draw(536, 406, [("в официальном саундтреке", "serif", 30, D_TXT, 0)], d=1.2)
    s.draw(536, 438, [("34 original tracks on the official soundtrack album", "sans-li", 10.5, D_MUTED, 0.3)],
           d=1.4)
    s.hline(ML, MR, 566, mix(GOLD, BLACK, 0.4), d=1.5, px=0.5)
    s.draw(ML, 594, [("Движок RAGE · PS5 · Xbox Series X|S", "sans", 9, GOLD, 2.4)], d=1.7)
    S.append(s)

    # 08 · Regions
    s = Slide(PEARL, light=True)
    s.chrome(8)
    s.draw(ML, 98, [("РЕГИОНЫ · THE REGIONS", "sans", 8, GOLD_DARK, 3.0)], d=0.2)
    s.draw(ML, 162, [("Шесть способов ", "serif", 36, L_TXT, 0.2), ("исчезнуть.", "serif-i", 36, CORAL, 0.2)],
           d=0.4)
    s.draw(0, 158, [("Один штат. Шесть состояний ума.", "sans-l", 10.5, L_MUTED, 0.4)],
           align="r", w=MR, d=0.6)
    COLW = (MR - ML) / 6
    regions = [
        ("ВАЙС-СИТИ", "VICE CITY", "Мечта в свете софитов."),
        ("ЛЕОНИДА КИС", "LEONIDA KEYS", "Рай кончается у дамбы."),
        ("ГРАССРИВЕРС", "GRASSRIVERS", "Затопленная глушь."),
        ("ПОРТ ГЕЛЛХОРН", "PORT GELLHORN", "Порт с собственной бухгалтерией."),
        ("АМБРОЗИЯ", "AMBROSIA", "Пыль и старые деньги."),
        ("МАУНТ КАЛАГА", "MOUNT KALAGA", "Последний чистый горизонт."),
    ]
    for i, (ru, en, desc) in enumerate(regions):
        x = ML + i * COLW
        d = 0.5 + i * 0.12
        if i:
            s.vline(x, 246, 520, mix(GOLD_DARK, PEARL, 0.45), d=d)
        tx = x + (18 if i else 0)
        s.draw(tx, 252, [("0%d" % (i + 1), "sans", 7.5, GOLD_DARK, 2.0)], d=d)
        s.draw(tx, 290, [(ru, "sans", 10.5, L_TXT, 1.0)], d=d + 0.1)
        s.draw(tx, 308, [(en, "sans-li", 8, L_MUTED, 0.6)], d=d + 0.15)
        s.para(tx, 344, COLW - 36, desc, "serif-i", 14, L_TXT, lead=20, d=d + 0.25)
    S.append(s)

    # 09 · Critical reception
    s = Slide(BLACK)
    s.chrome(9)
    s.draw(ML - 6, 470, [("99", "serif", 300, D_TXT, -4)], d=0.3, count=("99", "99"))
    s.draw(440, 470, [("/100", "serif-i", 60, PINK, 0)], d=0.8)
    s.draw(700, 290, [("METACRITIC", "sans", 8, GOLD, 3.0)], d=0.6)
    s.para(700, 332, 380, "Высший балл в истории серии.", "serif", 30, D_TXT, lead=38, d=0.8)
    s.draw(700, 412, [("Metacritic · highest-rated game in the series", "sans-li", 10.5, D_MUTED, 0.3)], d=1.2)
    s.hline(700, 1000, 452, mix(GOLD, BLACK, 0.4), d=1.4, px=0.5)
    S.append(s)

    # 10 · Finale
    s = Slide(BLACK)
    s.chrome(10)
    s.draw(0, 226, [("ПРИГЛАШЕНИЕ · INVITATION", "sans", 8, GOLD, 3.0)], align="c", w=W, d=0.2)
    s.draw(0, 300, [("В Леониде ", "serif", 46, D_TXT, 0.2), ("не гаснет свет.", "serif-i", 46, GOLD, 0.2)],
           align="c", w=W, d=0.5)
    s.draw(0, 344, [("The lights never go out in Leonida.", "sans-li", 12, D_MUTED, 0.4)],
           align="c", w=W, d=0.9)
    s.hline(W / 2 - 60, W / 2 + 60, 384, GOLD, d=1.2)
    s.draw(0, 424, [("ЗАПРОСИТЬ БРИФИНГ · REQUEST A BRIEFING", "sans", 8.5, GOLD, 2.4)],
           align="c", w=W, d=1.4)
    s.draw(0, 452, [("Контакты пресс-службы и инвесторов — по запросу.", "sans-l", 10, D_MUTED, 0.4)],
           align="c", w=W, d=1.6)
    s.draw(0, 600, [("GRAND THEFT AUTO VI · 26.05.2026 · PS5 / Xbox Series X|S", "sans", 7.5, D_FAINT, 2.0)],
           align="c", w=W, d=1.8)
    S.append(s)
    return S


# ------------------------------------------------------------------ output
CSS = """
:root{--black:#0A0A0A;--pearl:#F5F2EC;--pink:#E91E8C;--gold:#C9A96E;--ease:cubic-bezier(.22,1,.36,1)}
*{margin:0;padding:0;box-sizing:border-box}
html,body{height:100%;background:#0A0A0A;overflow:hidden;-webkit-font-smoothing:antialiased}
#deck{position:absolute;left:50%;top:50%;width:1200px;height:675px;margin-left:-600px;margin-top:-337.5px;
  transform:scale(var(--s,1));transform-origin:50% 50%}
.slide{position:absolute;inset:0;width:1200px;height:675px;overflow:hidden;opacity:0;visibility:hidden;
  transition:opacity 1.3s cubic-bezier(.4,0,.2,1),visibility 0s linear 1.3s}
.slide.active{opacity:1;visibility:visible;transition:opacity 1.3s cubic-bezier(.4,0,.2,1),visibility 0s}
.t{position:absolute;white-space:pre;font-kerning:normal}
.f-serif{font-family:'Playfair Display',Georgia,'Times New Roman',serif;font-weight:400;font-style:normal}
.f-serif-i{font-family:'Playfair Display',Georgia,'Times New Roman',serif;font-weight:400;font-style:italic}
.f-sans-l{font-family:Inter,'Helvetica Neue',Helvetica,sans-serif;font-weight:300;font-style:normal}
.f-sans-li{font-family:Inter,'Helvetica Neue',Helvetica,sans-serif;font-weight:300;font-style:italic}
.f-sans{font-family:Inter,'Helvetica Neue',Helvetica,sans-serif;font-weight:400;font-style:normal}
.f-sans-i{font-family:Inter,'Helvetica Neue',Helvetica,sans-serif;font-weight:400;font-style:italic}
/* staggered dissolve: opacity and blur only, nothing flies in */
[data-reveal]{opacity:0;filter:blur(9px);transition:opacity 1.2s var(--ease) var(--d,0s),filter 1.2s var(--ease) var(--d,0s)}
.slide.active [data-reveal]{opacity:1;filter:blur(0)}
/* thin lines draw in */
.hl{position:absolute;transform:scaleX(0);transform-origin:left center;transition:transform 1.5s var(--ease) var(--d,0s)}
.vl{position:absolute;transform:scaleY(0);transform-origin:top center;transition:transform 1.5s var(--ease) var(--d,0s)}
.slide.active .hl,.slide.active .vl{transform:none}
/* photos: dissolve in, then a very slow drift */
.ph{position:absolute;overflow:hidden;background:#000}
.ph img{width:100%;height:100%;object-fit:cover;display:block;transform:scale(1.07);
  transition:transform 3s var(--ease)}
.slide.active .ph img{transform:scale(1);animation:drift 36s ease-in-out infinite alternate}
@keyframes drift{from{transform:scale(1) translate(0,0)}to{transform:scale(1.07) translate(-1.2%,-1%)}}
.ph.full{position:absolute}
.fade-bottom{position:absolute;left:0;top:300px;width:1200px;height:375px;
  background:linear-gradient(to bottom,rgba(10,10,10,0) 0%,rgba(10,10,10,.55) 45%,rgba(10,10,10,.92) 100%)}
/* grain and vignette over everything */
.vignette{position:fixed;inset:0;pointer-events:none;z-index:55;
  background:radial-gradient(ellipse at center,transparent 55%,rgba(0,0,0,.5) 100%)}
.grain{position:fixed;inset:-50%;width:200%;height:200%;pointer-events:none;z-index:56;opacity:.05;
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='260' height='260'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='260' height='260' filter='url(%23n)'/%3E%3C/svg%3E");
  animation:grain 6s steps(6) infinite}
@keyframes grain{0%,100%{transform:translate(0,0)}25%{transform:translate(-2%,2%)}50%{transform:translate(2%,-2%)}75%{transform:translate(-1%,1%)}}
/* navigation UI */
.progress{position:fixed;left:0;right:0;bottom:0;height:2px;background:rgba(240,237,232,.08);z-index:70}
.progress-fill{height:100%;width:10%;background:var(--pink);transition:width .9s var(--ease)}
.hud{position:fixed;left:0;right:0;bottom:14px;display:flex;justify-content:space-between;align-items:center;
  padding:0 28px;z-index:70;color:rgba(240,237,232,.65);font:300 11px Inter,Helvetica,sans-serif;letter-spacing:.2em;
  transition:color .8s var(--ease)}
.hud.dark{color:rgba(45,45,45,.7)}
.hud button{background:none;border:0;color:inherit;font:inherit;letter-spacing:inherit;cursor:pointer;padding:6px 8px;
  opacity:.8}
.hud button:hover{opacity:1}
.hud button.on{color:var(--gold)}
.hint{position:fixed;left:50%;bottom:46px;transform:translateX(-50%);font:300 11px Inter,Helvetica,sans-serif;
  letter-spacing:.2em;color:rgba(240,237,232,.45);z-index:70;transition:opacity 1s}
.hint.hide{opacity:0}
.nav{position:fixed;top:0;bottom:0;width:22%;z-index:60;cursor:pointer}
.nav.left{left:0}.nav.right{right:0}
@media (prefers-reduced-motion: reduce){
  *{transition:none!important;animation:none!important}
  [data-reveal]{opacity:1!important;filter:none!important}
  .hl,.vl{transform:none!important}
}
"""

JS = """
(function(){
  "use strict";
  var deck=document.getElementById('deck');
  var slides=[].slice.call(document.querySelectorAll('.slide'));
  var total=slides.length, cur=0;
  var curNum=document.getElementById('curNum'), bar=document.getElementById('progressFill');
  var hud=document.getElementById('hud'), hint=document.getElementById('hint');
  var autoBtn=document.getElementById('autoBtn'), fsBtn=document.getElementById('fsBtn');
  var autoTimer=null, AUTO_MS=7000;

  function pad(n){return (n<10?'0':'')+n;}
  function fit(){
    var s=Math.min(window.innerWidth/1200, window.innerHeight/675);
    deck.style.setProperty('--s', s);
  }
  window.addEventListener('resize', fit); fit();

  function countUp(el){
    var target=parseInt(el.getAttribute('data-count'),10), dur=1900, start=null;
    el.textContent='0';
    function step(ts){
      if(!start) start=ts;
      var p=Math.min((ts-start)/dur,1);
      el.textContent=Math.round(target*(1-Math.pow(1-p,3)));
      if(p<1) requestAnimationFrame(step);
    }
    setTimeout(function(){ requestAnimationFrame(step); }, 700);
  }
  function runCounters(s){
    [].forEach.call(s.querySelectorAll('[data-count]'), countUp);
  }

  function go(i){
    slides[cur].classList.remove('active');
    cur=((i%total)+total)%total;
    slides[cur].classList.add('active');
    curNum.textContent=pad(cur+1);
    bar.style.width=((cur+1)/total*100)+'%';
    hud.classList.toggle('dark', slides[cur].classList.contains('light'));
    runCounters(slides[cur]);
    hint.classList.add('hide');
    restartAuto();
  }
  function next(){ go(cur+1); }
  function prev(){ go(cur-1); }

  document.addEventListener('keydown', function(e){
    if(e.key==='ArrowRight'||e.key==='ArrowDown'||e.key===' '||e.key==='PageDown'){ e.preventDefault(); next(); }
    else if(e.key==='ArrowLeft'||e.key==='ArrowUp'||e.key==='PageUp'){ e.preventDefault(); prev(); }
    else if(e.key==='Home'){ go(0); }
    else if(e.key==='End'){ go(total-1); }
    else if(e.key==='f'||e.key==='F'){ toggleFs(); }
    else if(e.key==='a'||e.key==='A'){ toggleAuto(); }
  });
  document.getElementById('navLeft').addEventListener('click', prev);
  document.getElementById('navRight').addEventListener('click', next);

  var wheelLock=false;
  document.addEventListener('wheel', function(e){
    if(wheelLock||Math.abs(e.deltaY)<24) return;
    wheelLock=true; setTimeout(function(){ wheelLock=false; }, 1300);
    if(e.deltaY>0) next(); else prev();
  }, {passive:true});

  var tx=null, ty=null;
  document.addEventListener('touchstart', function(e){ tx=e.touches[0].clientX; ty=e.touches[0].clientY; }, {passive:true});
  document.addEventListener('touchend', function(e){
    if(tx===null) return;
    var dx=e.changedTouches[0].clientX-tx, dy=e.changedTouches[0].clientY-ty;
    if(Math.abs(dx)>48 && Math.abs(dx)>Math.abs(dy)){ if(dx<0) next(); else prev(); }
    tx=ty=null;
  }, {passive:true});

  function restartAuto(){ if(autoTimer){ clearInterval(autoTimer); autoTimer=setInterval(next, AUTO_MS); } }
  function toggleAuto(){
    if(autoTimer){ clearInterval(autoTimer); autoTimer=null; autoBtn.classList.remove('on'); autoBtn.textContent='▶ Автопоказ'; }
    else { autoTimer=setInterval(next, AUTO_MS); autoBtn.classList.add('on'); autoBtn.textContent='❚❚ Автопоказ'; }
  }
  autoBtn.addEventListener('click', function(e){ e.stopPropagation(); toggleAuto(); });
  function toggleFs(){
    if(document.fullscreenElement){ document.exitFullscreen(); }
    else if(document.documentElement.requestFullscreen){ document.documentElement.requestFullscreen(); }
  }
  fsBtn.addEventListener('click', function(e){ e.stopPropagation(); toggleFs(); });

  runCounters(slides[0]);
})();
"""


def main():
    slides = build_slides()
    sections_html = []
    for i, s in enumerate(slides):
        cls = "slide" + (" light" if s.light else "") + (" active" if i == 0 else "")
        sections_html.append('<section class="%s" style="background:%s">\n%s\n</section>'
                             % (cls, css(s.bg), "\n".join(s.parts)))
    doc = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Grand Theft Auto VI — Леонида · брифинг</title>
<style>
%s
%s
</style>
</head>
<body>
<div id="deck">
%s
</div>
<div class="vignette"></div>
<div class="grain"></div>
<div class="nav left" id="navLeft"></div>
<div class="nav right" id="navRight"></div>
<div class="hint" id="hint">← → для навигации</div>
<div class="hud" id="hud">
  <div><button id="autoBtn" title="Автопоказ (A)">▶ Автопоказ</button><button id="fsBtn" title="Полный экран (F)">Полный экран</button></div>
  <div><span id="curNum">01</span> / %02d</div>
</div>
<div class="progress"><div class="progress-fill" id="progressFill"></div></div>
<script>%s</script>
</body>
</html>
""" % ("\n".join(FONT_FACES), CSS, "\n".join(sections_html), TOTAL, JS)
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(doc)
    print("saved", OUT, "KB", round(len(doc.encode()) / 1024), "slides", len(slides))


if __name__ == "__main__":
    main()
