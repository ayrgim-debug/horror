"""Builds GTA_VI_Leonida_Deck_RU_v2.pdf: a 10-slide, 16:9 Russian deck in the
editorial style of GTA-VI_Leonida_Deck_RU.pdf (black/pearl, serif display,
pink and gold accents), with English micro-captions as requested.

Run:  python3 build_leonida_deck_pdf.py      (needs PyMuPDF and Pillow)
Assets: ./assets (photos), ./fonts (Playfair Display + Inter, OFL, Cyrillic).

Page size 1200 x 675 pt (16:9), same as the reference PDF. All coordinates
below are in points. Text is drawn as real text (selectable, searchable).
"""
import os
import tempfile

import pymupdf
from PIL import Image, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
FONTS_DIR = os.path.join(HERE, "fonts")
OUT = os.path.join(HERE, "GTA_VI_Leonida_Deck_RU_v2.pdf")
TMP = tempfile.mkdtemp(prefix="deck_img_")

W, H = 1200.0, 675.0
ML, MR = 72.0, 1128.0  # left / right margins
TOTAL = 10


# ----------------------------------------------------------------- palette
def hx(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def mix(a, b, t):
    """Blend colour a towards b by t (0..1). Used for muted text tones."""
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))


BLACK = hx("0A0A0A")
ASPHALT = hx("1A1A1A")
PEARL = hx("F5F2EC")
PEARL_TXT = hx("F0EDE8")
GRAPHITE = hx("2D2D2D")
PINK = hx("E91E8C")
GOLD = hx("C9A96E")
GOLD_DARK = hx("8F7244")  # gold tone for small text on pearl (contrast)
CORAL = hx("D9776B")

# text tones on dark / light backgrounds
D_TXT = PEARL_TXT
D_MUTED = mix(PEARL_TXT, BLACK, 0.45)
D_FAINT = mix(PEARL_TXT, BLACK, 0.7)
L_TXT = GRAPHITE
L_MUTED = mix(GRAPHITE, PEARL, 0.42)

# ------------------------------------------------------------------- fonts
# key -> (cyrillic file, latin file)
FONT_FILES = {
    "serif": ("playfair-display-cyrillic-400-normal.ttf", "playfair-display-latin-400-normal.ttf"),
    "serif-i": ("playfair-display-cyrillic-400-italic.ttf", "playfair-display-latin-400-italic.ttf"),
    "sans-l": ("inter-cyrillic-300-normal.ttf", "inter-latin-300-normal.ttf"),
    "sans-li": ("inter-cyrillic-300-italic.ttf", "inter-latin-300-italic.ttf"),
    "sans": ("inter-cyrillic-400-normal.ttf", "inter-latin-400-normal.ttf"),
    "sans-i": ("inter-cyrillic-400-italic.ttf", "inter-latin-400-italic.ttf"),
}
FONT_OBJ = {}
for key, (cyr, lat) in FONT_FILES.items():
    FONT_OBJ[key + "_c"] = pymupdf.Font(fontfile=os.path.join(FONTS_DIR, cyr))
    FONT_OBJ[key + "_l"] = pymupdf.Font(fontfile=os.path.join(FONTS_DIR, lat))


def pick(key, ch):
    """Cyrillic -> Cyrillic subset; Latin -> Latin subset (falls back to the
    Cyrillic file for any glyph the Latin subset lacks)."""
    cp = ord(ch)
    if 0x0400 <= cp <= 0x04FF:
        return key + "_c"
    if FONT_OBJ[key + "_l"].has_glyph(cp):
        return key + "_l"
    return key + "_c"


def runs_split(text, key):
    """Group consecutive characters that share one font file."""
    out = []
    for ch in text:
        fk = pick(key, ch)
        if out and out[-1][0] == fk:
            out[-1][1] += ch
        else:
            out.append([fk, ch])
    return out


def measure(text, key, size, tracking=0.0):
    w = 0.0
    for fk, chunk in runs_split(text, key):
        w += FONT_OBJ[fk].text_length(chunk, fontsize=size) + tracking * len(chunk)
    return w


def wrap(text, key, size, width, tracking=0.0):
    words = text.split(" ")
    lines, cur = [], ""
    for w_ in words:
        trial = (cur + " " + w_).strip()
        if measure(trial, key, size, tracking) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


class Page:
    """Thin wrapper: owns one pymupdf page and registers fonts on it."""

    def __init__(self, doc):
        self.p = doc.new_page(width=W, height=H)
        self.bg = None
        for key, (cyr, lat) in FONT_FILES.items():
            self.p.insert_font(fontname=key + "_c", fontfile=os.path.join(FONTS_DIR, cyr))
            self.p.insert_font(fontname=key + "_l", fontfile=os.path.join(FONTS_DIR, lat))

    def background(self, color):
        self.bg = color
        self.p.draw_rect(pymupdf.Rect(0, 0, W, H), color=None, fill=color, width=0)

    def rect(self, x0, y0, x1, y1, color, opacity=1.0):
        self.p.draw_rect(pymupdf.Rect(x0, y0, x1, y1), color=None, fill=color,
                         fill_opacity=opacity, width=0)

    def hline(self, x0, x1, y, color, width=0.6):
        self.p.draw_line((x0, y), (x1, y), color=color, width=width)

    def vline(self, x, y0, y1, color, width=0.6):
        self.p.draw_line((x, y0), (x, y1), color=color, width=width)

    def draw(self, x, y, runs, align="l", w=None):
        """runs: list of (text, key, size, colour, tracking). y = baseline."""
        total = sum(measure(t, k, s, tr) for (t, k, s, _, tr) in runs)
        if align == "c":
            x = x + ((w or 0) - total) / 2
        elif align == "r":
            x = x + (w or 0) - total
        cx = x
        for text, key, size, color, tr in runs:
            for fk, chunk in runs_split(text, key):
                self.p.insert_text((cx, y), chunk, fontname=fk, fontsize=size, color=color)
                cx += FONT_OBJ[fk].text_length(chunk, fontsize=size) + tr * len(chunk)
        return cx

    def para(self, x, y, width, text, key, size, color, lead=None, tracking=0.0, align="l"):
        lead = lead or size * 1.3
        lines = wrap(text, key, size, width, tracking)
        last = y
        for i, line in enumerate(lines):
            last = y + i * lead
            self.draw(x, last, [(line, key, size, color, tracking)], align=align, w=width)
        return last

    def image(self, path, x, y, w, h):
        self.p.insert_image(pymupdf.Rect(x, y, x + w, y + h), filename=path, keep_proportion=False)


def cover(src, w, h, name, grade=None):
    """Centre-crop a photo to w:h, scale for print (about 2.4x of pt), save as JPEG."""
    im = Image.open(os.path.join(ASSETS, src)).convert("RGB")
    ar = w / h
    iw, ih = im.size
    if iw / ih > ar:
        nw = int(ih * ar)
        im = im.crop(((iw - nw) // 2, 0, (iw - nw) // 2 + nw, ih))
    else:
        nh = int(iw / ar)
        im = im.crop((0, (ih - nh) // 2, iw, (ih - nh) // 2 + nh))
    im = im.resize((int(w * 2.4), int(h * 2.4)), Image.LANCZOS)
    if grade is not None:
        im = ImageEnhance.Color(im).enhance(grade)
    path = os.path.join(TMP, name + ".jpg")
    im.save(path, quality=88)
    return path


# ------------------------------------------------------------ slide chrome
SECTIONS = [
    "I. Обложка", "II. Манифест", "III. Мир", "IV. Персонажи", "V. Сюжет",
    "VI. Детали", "VII. Звук и технологии", "VIII. Регионы", "IX. Критика", "X. Контакты",
]


def chrome(pg, n, dark=True, top=True):
    txt = D_TXT if dark else L_TXT
    muted = D_MUTED if dark else L_MUTED
    accent = GOLD if dark else GOLD_DARK
    if top:
        pg.draw(ML, 40, [("GRAND THEFT AUTO VI", "sans", 7.5, muted, 2.2)])
        pg.draw(0, 40, [("ЛЕОНИДА / ВАЙС-СИТИ", "sans", 7.5, muted, 2.2)], align="r", w=MR)
        pg.hline(ML, MR, 54, mix(txt, pg.bg, 0.82), width=0.5)
    pg.draw(ML, 640, [(SECTIONS[n - 1].upper(), "sans", 7.5, accent, 2.2)])
    pg.draw(0, 640, [(f"{n:02d} / {TOTAL:02d}", "sans-l", 7.5, muted, 2.2)], align="r", w=MR)


# ------------------------------------------------------------------ slides
doc = pymupdf.open()

# 01 · Cover
pg = Page(doc)
pg.background(BLACK)
chrome(pg, 1)
pg.draw(ML, 302, [("GRAND THEFT", "serif", 92, D_TXT, 3)])
pg.draw(ML, 398, [("AUTO ", "serif", 92, D_TXT, 3), ("VI", "serif-i", 92, PINK, 3)])
pg.hline(ML, ML + 180, 436, PINK, width=0.8)
pg.draw(ML, 468, [("ЛЕОНИДА / ВАЙС-СИТИ", "sans", 11, GOLD, 3.2)])
pg.draw(ML, 596, [("Брифинг для прессы и инвесторов", "sans-l", 10, D_MUTED, 0.8)])
pg.draw(ML, 612, [("Press & investor briefing · Vol. I — 2026", "sans-li", 9, D_FAINT, 0.6)])

# 02 · Manifesto (one centred phrase)
pg = Page(doc)
pg.background(BLACK)
chrome(pg, 2)
pg.draw(0, 250, [("МАНИФЕСТ", "sans", 8, GOLD, 3.2)], align="c", w=W)
last = pg.para(190, 326, 820, "Тёмная сторона самого солнечного места в Америке.",
               "serif-i", 42, GOLD, lead=56, align="c")
pg.hline(W / 2 - 30, W / 2 + 30, last + 52, GOLD, width=0.6)
pg.draw(0, last + 96, [("The darkest side of the sunniest place in America.", "sans-li", 12, D_MUTED, 0.4)],
        align="c", w=W)

# 03 · World: full-bleed Leonida, regions in one thin line
pg = Page(doc)
pg.background(BLACK)
pg.image(cover("leonida.jpg", W, H, "leonida_full", grade=0.82), 0, 0, W, H)
for i in range(30):  # bottom gradient built from stacked translucent bands
    t = i / 29
    y0 = 300 + (H - 300) * t
    pg.rect(0, y0, W, y0 + (H - 300) / 29 + 1, BLACK, opacity=0.9 * (t ** 1.7))
pg.draw(ML, 506, [("МИР · THE WORLD", "sans", 8, GOLD, 3.0)])
pg.draw(ML, 556, [("Леонида", "serif", 50, D_TXT, 1.0)])
pg.draw(ML, 592, [("Вайс-Сити · Леонида-Кис · Грассриверс · Порт-Гелльхорн · Амброзия · Маунт-Калага",
                   "sans-l", 9.5, D_TXT, 1.1)])
pg.draw(0, 64, [("Штат вечного солнца", "sans-li", 10, D_TXT, 0.8)], align="r", w=MR)
pg.draw(ML, 640, [("III. МИР", "sans", 7.5, GOLD, 2.2)])
pg.draw(0, 640, [("03 / 10", "sans-l", 7.5, D_TXT, 2.2)], align="r", w=MR)

# 04 · Characters: two portraits, thin divider, captions
pg = Page(doc)
pg.background(ASPHALT)
chrome(pg, 4)
pg.draw(ML, 98, [("ПЕРСОНАЖИ · THE CHARACTERS", "sans", 8, GOLD, 3.0)])
PW, PH = 300, 380
x1, x2, py = 170, 730, 124
pg.image(cover("jason.jpg", PW, PH, "jason_card", grade=0.6), x1, py, PW, PH)
pg.image(cover("lucia.jpg", PW, PH, "lucia_card", grade=0.6), x2, py, PW, PH)
pg.vline(W / 2, py, py + PH, mix(GOLD, ASPHALT, 0.55))
pg.draw(W / 2 - 14, py + PH / 2 + 10, [("&", "serif-i", 26, GOLD, 0)], align="c", w=28)
for x, en, ru, desc in [
    (x1, "JASON DUVAL", "Джейсон Дюваль", "Бывший военный. Слишком глубоко увяз с не теми людьми."),
    (x2, "LUCIA CAMINOS", "Люсия Каминос",
     "Первая полностью играбельная героиня со времён GTA III. План есть у неё."),
]:
    pg.draw(x, 530, [(en, "sans", 7.5, GOLD, 2.4)])
    pg.draw(x, 558, [(ru, "serif", 24, D_TXT, 0.4)])
    pg.para(x, 582, PW, desc, "sans-l", 10.5, D_MUTED, lead=15)

# 05 · Story: one huge line on pearl
pg = Page(doc)
pg.background(PEARL)
chrome(pg, 5, dark=False)
pg.draw(ML, 98, [("СЮЖЕТ · THE STORY", "sans", 8, GOLD_DARK, 3.0)])
pg.draw(ML, 300, [("Лёгкий куш", "serif", 96, L_TXT, 0.5)])
pg.draw(ML, 402, [("идёт прахом.", "serif-i", 96, CORAL, 0.5)])
pg.draw(ML, 452, [("An easy score goes wrong.", "sans-li", 14, L_MUTED, 0.4)])
pg.hline(ML, ML + 240, 486, GOLD_DARK, width=0.6)

# 06 · World details: three fragments, thin corner captions
pg = Page(doc)
pg.background(PEARL)
chrome(pg, 6, dark=False)
pg.draw(ML, 98, [("ДЕТАЛИ · WORLD DETAILS", "sans", 8, GOLD_DARK, 3.0)])
pg.draw(ML, 158, [("Одержимость живёт в мелочах.", "serif", 34, L_TXT, 0.2)])
DW, DH, dy = 300, 250, 214
details = [
    ("neon.jpg", "neon_card", "01", "NEON DISTRICT", "Вывеска всё ещё гудит."),
    ("iguana.jpg", "iguana_card", "02", "WILDLIFE", "Игуана держит позу."),
    ("asphalt.jpg", "asphalt_card", "03", "AFTER THE STORM", "Гроза уходит, оставив свет."),
]
for i, (src, name, idx, en, ru) in enumerate(details):
    x = ML + i * (DW + 78)
    pg.image(cover(src, DW, DH, name), x, dy, DW, DH)
    pg.draw(x, dy + DH + 26, [(f"{idx}  ·  {en}", "sans", 7.5, GOLD_DARK, 2.0)])
    pg.draw(x, dy + DH + 52, [(ru, "serif-i", 17, L_TXT, 0)])

# 07 · Sound & technology: one huge number
pg = Page(doc)
pg.background(BLACK)
chrome(pg, 7)
pg.draw(ML - 6, 468, [("34", "serif", 300, D_TXT, -4)])
pg.hline(536, 596, 330, GOLD, width=0.6)
pg.draw(536, 372, [("оригинальных трека", "serif", 30, D_TXT, 0)])
pg.draw(536, 406, [("в официальном саундтреке", "serif", 30, D_TXT, 0)])
pg.draw(536, 438, [("34 original tracks on the official soundtrack album", "sans-li", 10.5, D_MUTED, 0.3)])
pg.hline(ML, MR, 566, mix(GOLD, BLACK, 0.4), width=0.5)
pg.draw(ML, 594, [("Движок RAGE · PS5 · Xbox Series X|S", "sans", 9, GOLD, 2.4)])

# 08 · Regions: six narrow columns, one-line characteristics
pg = Page(doc)
pg.background(PEARL)
chrome(pg, 8, dark=False)
pg.draw(ML, 98, [("РЕГИОНЫ · THE REGIONS", "sans", 8, GOLD_DARK, 3.0)])
pg.draw(ML, 162, [("Шесть способов ", "serif", 36, L_TXT, 0.2),
                  ("исчезнуть.", "serif-i", 36, CORAL, 0.2)])
pg.draw(0, 158, [("Один штат. Шесть состояний ума.", "sans-l", 10.5, L_MUTED, 0.4)], align="r", w=MR)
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
    if i:
        pg.vline(x, 246, 520, mix(GOLD_DARK, PEARL, 0.45))
    tx = x + (18 if i else 0)
    pg.draw(tx, 252, [(f"0{i + 1}", "sans", 7.5, GOLD_DARK, 2.0)])
    pg.draw(tx, 290, [(ru, "sans", 10.5, L_TXT, 1.0)])
    pg.draw(tx, 308, [(en, "sans-li", 8, L_MUTED, 0.6)])
    pg.para(tx, 344, COLW - 36, desc, "serif-i", 14, L_TXT, lead=20)

# 09 · Critical reception: 99 / 100
pg = Page(doc)
pg.background(BLACK)
chrome(pg, 9)
pg.draw(ML - 6, 470, [("99", "serif", 300, D_TXT, -4)])
pg.draw(440, 470, [("/100", "serif-i", 60, PINK, 0)])
pg.draw(700, 290, [("METACRITIC", "sans", 8, GOLD, 3.0)])
pg.para(700, 332, 380, "Высший балл в истории серии.", "serif", 30, D_TXT, lead=38)
pg.draw(700, 412, [("Metacritic · highest-rated game in the series", "sans-li", 10.5, D_MUTED, 0.3)])
pg.hline(700, 1000, 452, mix(GOLD, BLACK, 0.4), width=0.5)

# 10 · Finale: small contact block with a gold line
pg = Page(doc)
pg.background(BLACK)
chrome(pg, 10)
pg.draw(0, 226, [("ПРИГЛАШЕНИЕ · INVITATION", "sans", 8, GOLD, 3.0)], align="c", w=W)
pg.draw(0, 300, [("В Леониде ", "serif", 46, D_TXT, 0.2), ("не гаснет свет.", "serif-i", 46, GOLD, 0.2)],
        align="c", w=W)
pg.draw(0, 344, [("The lights never go out in Leonida.", "sans-li", 12, D_MUTED, 0.4)], align="c", w=W)
pg.hline(W / 2 - 60, W / 2 + 60, 384, GOLD, width=0.6)
pg.draw(0, 424, [("ЗАПРОСИТЬ БРИФИНГ · REQUEST A BRIEFING", "sans", 8.5, GOLD, 2.4)], align="c", w=W)
pg.draw(0, 452, [("Контакты пресс-службы и инвесторов — по запросу.", "sans-l", 10, D_MUTED, 0.4)],
        align="c", w=W)
pg.draw(0, 600, [("GRAND THEFT AUTO VI · 26.05.2026 · PS5 / Xbox Series X|S", "sans", 7.5, D_FAINT, 2.0)],
        align="c", w=W)

doc.set_metadata({
    "title": "Grand Theft Auto VI — Леонида (брифинг, RU)",
    "subject": "Presentation deck, Russian with English captions",
    "creator": "build_leonida_deck_pdf.py",
})
doc.save(OUT, garbage=3, deflate=True)
print("saved", OUT, "pages", doc.page_count)
