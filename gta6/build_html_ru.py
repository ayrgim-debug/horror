"""Builds GTA_VI_Presentation_RU.html: the Russian self-contained version of the
HTML deck, with the same copy, fonts and slide order as GTA_VI_Presentation_RU.pptx.

Source: index.html (English). Every replacement must match exactly the number of
times it is declared, so a wording change in index.html fails loudly here.
Photos are embedded as data URIs, so the output is a single file.
"""
import base64
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "index.html")
OUT = os.path.join(HERE, "GTA_VI_Presentation_RU.html")

html = open(SRC, encoding="utf-8").read()


def R(old, new, count=1):
    global html
    n = html.count(old)
    assert n == count, f"expected {count} match(es), found {n}: {old[:70]!r}"
    html = html.replace(old, new)


# ---- document, fonts, language
R('<html lang="en">', '<html lang="ru">')
R("<title>Grand Theft Auto VI — Leonida</title>", "<title>Grand Theft Auto VI — Леонида</title>")
R("family=Bodoni+Moda:ital,opsz,wght@0,6..96,400..700;1,6..96,400..700&", "")
R("'Bodoni Moda',Didot,serif", "'Times New Roman',Times,serif", count=html.count("'Bodoni Moda',Didot,serif"))
R("'Bodoni Moda',serif", "'Times New Roman',Times,serif", count=html.count("'Bodoni Moda',serif"))
R("font-family:'Inter',Helvetica,Arial,sans-serif;", "font-family:'Inter','Helvetica Neue',Helvetica,sans-serif;")

# extra styles for bilingual lines (Russian primary, English accent)
R("</style>", """  .en{font-family:'Inter','Helvetica Neue',Helvetica,sans-serif;font-size:10px;font-weight:300;
    letter-spacing:.22em;text-transform:uppercase;color:var(--gold);margin-left:.7em;vertical-align:middle}
  .en-b{display:block;margin:12px 0 0;margin-left:0;font-size:11px;letter-spacing:.3em}
  .en-line{font-family:'Inter','Helvetica Neue',Helvetica,sans-serif;font-style:italic;font-size:13px;
    letter-spacing:.2em;color:var(--muted);margin-top:26px}
  .world-ru{font-family:'Times New Roman',Times,serif;font-style:italic;font-size:17px;color:var(--gold);margin-top:14px}
</style>""")

# ---- 01 title
R('>Rockstar Games</div>', '>ПРЕЗЕНТАЦИЯ · PRESENTATION</div>')

# ---- 02 manifesto
R('>Manifesto</div>', '>МАНИФЕСТ · Manifesto</div>')
R("“The darkest side of the sunniest place in America<span class=\"dot\">.</span>”</p>",
  "«Самая тёмная сторона самого солнечного места в Америке<span class=\"dot\">.</span>»</p>\n"
  "    <p class=\"en-line\" data-reveal style=\"--d:1.1s\">The darkest side of the sunniest place in America.</p>")

# ---- 03 world
R('>The World</div>', '>МИР · The World</div>')
R('<div class="world-regions" data-reveal style="--d:.85s">',
  '<div class="world-ru" data-reveal style="--d:.85s">Шесть регионов одного штата — один маршрут</div>\n'
  '      <div class="world-regions" data-reveal style="--d:1.05s">')

# ---- 04 characters
R('>The Characters</div>', '>ГЕРОИ · The Characters</div>')
R('<div class="name">Jason Duval</div>',
  '<div class="name">Джейсон Дюваль <span class="en">Jason Duval</span></div>')
R('<div class="desc">Former military · pulled into the trade</div>',
  '<div class="desc">Бывший военный, втянутый в торговлю</div>')
R('<div class="name">Lucia Caminos</div>',
  '<div class="name">Люсия Каминос <span class="en">Lucia Caminos</span></div>')
R('<div class="desc">First playable heroine since GTA III</div>',
  '<div class="desc">Первая играбельная героиня со времён GTA III</div>')

# ---- 05 story
R('>The Story</div>', '>СЮЖЕТ · The Story</div>')
R('An easy score<br>goes <em>wrong</em><span class="dot">.</span></p>',
  'Лёгкий куш<br><em>пошёл не так</em><span class="dot">.</span></p>\n'
  '      <p class="en-line" data-reveal style="--d:.85s">An easy score goes wrong.</p>')

# ---- 06 world details
R('>World Details</div>', '>ДЕТАЛИ МИРА · World Details</div>')
R('<span>Neon District</span>', '<span>Неоновый район <span class="en">Neon District</span></span>')
R('<span>Wildlife</span>', '<span>Дикая природа <span class="en">Wildlife</span></span>')
R('<span>After the Storm</span>', '<span>После шторма <span class="en">After the Storm</span></span>')

# ---- 07 tech & music
R('>Sound &amp; Technology</div>', '>ЗВУК И ТЕХНОЛОГИИ · Sound &amp; Technology</div>')
R('<p class="big-cap" data-reveal style="--d:.8s">Original tracks on the official soundtrack album</p>',
  '<p class="big-cap" data-reveal style="--d:.8s">оригинальных трека в официальном саундтреке'
  '<span class="en en-b">Original tracks on the official soundtrack album</span></p>')

# ---- 08 regions
R('>The Regions</div>', '>РЕГИОНЫ · The Regions</div>')
R('>Neon, money and bad decisions. The capital of Leonida.</div>',
  '>Неон, деньги и плохие решения. Столица Леониды.</div>')
R('>Island chains, smuggling routes, open water.</div>',
  '>Островные цепочки, маршруты контрабанды, открытая вода.</div>')
R('>Swamps, airboats and things that live below the surface.</div>',
  '>Болота, аэроботы и существа, которые живут под поверхностью.</div>')
R('>A working-class port town with a long memory.</div>',
  '>Портовый рабочий город с долгой памятью.</div>')
R('>Sugar fields and small-town secrets.</div>',
  '>Сахарные поля и секреты маленьких городков.</div>')
R('>The highest point in the state. Nothing to see — officially.</div>',
  '>Самая высокая точка штата. Смотреть не на что — официально.</div>')

# ---- 09 critical reception
R('>Critical Reception</div>', '>КРИТИКА · Critical Reception</div>')
R('<p class="crit-cap" data-reveal style="--d:.85s">Metacritic — highest-rated game in the series</p>',
  '<p class="crit-cap" data-reveal style="--d:.85s">Metacritic — самая высокооценённая игра серии'
  '<span class="en en-b">Metacritic — highest-rated game in the series</span></p>')

# ---- 10 finale
R('>Finale</div>', '>ФИНАЛ · Finale</div>')
R('See you in <em>Leonida</em>.</p>',
  'До встречи в <em>Леониде</em>.</p>\n'
  '    <p class="en-line" data-reveal style="--d:.8s">See you in Leonida.</p>')
R('<p class="finale-sub" data-reveal style="--d:1.4s">Leonida / Vice City</p>',
  '<p class="finale-sub" data-reveal style="--d:1.4s">Leonida / Vice City</p>\n'
  '    <p class="finale-sub" data-reveal style="--d:1.6s;margin-top:18px;font-size:10px;opacity:.7">'
  'Контакты для прессы и инвесторов — по запросу · Press &amp; investor contacts on request</p>')

# ---- navigation UI
R("to navigate", "для навигации")
R('title="Autoplay (A)">▶ Autoplay</button>', 'title="Автопоказ (A)">▶ Автопоказ</button>')
R('title="Fullscreen (F)">Fullscreen</button>', 'title="Полный экран (F)">Полный экран</button>')
R("▶ Autoplay", "▶ Автопоказ", count=html.count("▶ Autoplay"))
R("❚❚ Autoplay", "❚❚ Автопоказ", count=html.count("❚❚ Autoplay"))

# ---- embed photos so the file is self-contained
def embed(m):
    data = base64.b64encode(open(os.path.join(HERE, "assets", m.group(1)), "rb").read()).decode()
    return "data:image/jpeg;base64," + data

html, n_img = re.subn(r"assets/([a-z]+\.jpg)", embed, html)
assert n_img == 6, n_img

open(OUT, "w", encoding="utf-8").write(html)
print("saved", OUT, "KB", round(len(html.encode()) / 1024), "images", n_img)
