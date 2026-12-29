import os
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root; script lives in code/
SRC = os.path.join(ROOT, 'input-map.jpg')
OUT = os.path.join(ROOT, 'output-map.jpg')

# Colours copied from the original map's stat cards
BG = (238, 232, 218)      # card and background are the same cream
STRIPE = (224, 221, 206)  # alternate-row band
TITLE = (110, 62, 0)      # title brown
INK = (20, 20, 20)
FONT = '/System/Library/Fonts/Supplemental/GillSans.ttc'


def face(style):
    for i in range(12):
        try:
            f = ImageFont.truetype(FONT, 20, index=i)
        except OSError:
            break
        if f.getname()[1] == style:
            return i
    raise SystemExit('face not found: ' + style)


I_REG = face('Regular')
I_BOLD = face('Bold')
I_ITAL = face('Italic')

# All table content lives in tables.json (single source). Edit that file, then re-run.
import json
DATA = json.load(open(os.path.join(ROOT, 'tables.json'), encoding='utf-8'))['tables']
TOP = [(t['title'], t['source'], [tuple(r) for r in t['rows']]) for t in DATA if t['band'] == 'top']
BOTTOM = [(t['title'], t['source'], [tuple(r) for r in t['rows']]) for t in DATA if t['band'] == 'bottom']
POP_T = next(t for t in DATA if t['band'] == 'source-map')
POP_TITLE, POP_SRC = POP_T['title'], POP_T['source']
POP = [tuple(r) for r in POP_T['rows']]

src = Image.open(SRC).convert('RGB')
W, H0 = src.size
H = round(W / 1.5)
pad = (H - H0) // 2

# Font: PT Sans is the closest installed match to the original humanist face
PT = '/System/Library/Fonts/Supplemental/PTSans.ttc'
PT_REG, PT_ITAL, PT_BOLD = 0, 1, 7

# Native measurements taken from the original cards at 1:1 pixels
N_PW = 1119
N_RAD = 60
N_TITLE_X = 123
N_TITLE_BASE = 84      # title baseline from card top
N_RY = 152             # first row centre from card top
N_ROW = 58.7           # row pitch
N_STRIPE_INSET = 73
N_STRIPE_H = 56
N_STRIPE_R = 12
N_NAME_X = 136
N_VAL_RIGHT = 135      # value right edge from card right
N_RANK_X = 60
N_FOOT = 109           # footer baseline below last row centre
N_BOTTOM = 68          # card bottom below footer baseline
N_FONT_TITLE = 67
N_FONT_ROW = 50

S_BAND = 0.86          # uniform scale so 20 rows fit the 1303 px bezel



def shadow(img, x0, y0, w, h, s):
    m_pad = int(80 * s)
    bx, by = int(x0) - m_pad, int(y0) - m_pad
    m = Image.new('L', (int(w) + 2 * m_pad, int(h) + 2 * m_pad), 0)
    ImageDraw.Draw(m).rounded_rectangle(
        [x0 - bx + 6 * s, y0 - by + 10 * s, x0 - bx + w + 6 * s, y0 - by + h + 10 * s],
        radius=N_RAD * s, fill=80)
    m = m.filter(ImageFilter.GaussianBlur(24 * s))
    img.paste(Image.new('RGB', m.size, (120, 110, 90)), (bx, by), m)


def card_height(n, s):
    return (N_RY + (n - 1) * N_ROW + N_FOOT + N_BOTTOM) * s


def draw_card(img, x0, y0, title, source, rows, s):
    n = len(rows)
    pw = N_PW * s
    h = card_height(n, s)
    shadow(img, x0, y0, pw, h, s)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, y0, x0 + pw, y0 + h], radius=N_RAD * s, fill=BG)
    f_t = ImageFont.truetype(PT, round(N_FONT_TITLE * s), index=PT_BOLD)
    f_r = ImageFont.truetype(PT, round(N_FONT_ROW * s), index=PT_REG)
    f_i = ImageFont.truetype(PT, round(N_FONT_ROW * s), index=PT_ITAL)
    d.text((x0 + N_TITLE_X * s, y0 + N_TITLE_BASE * s), title, font=f_t, fill=TITLE, anchor='ls')
    for j, (name, val) in enumerate(rows):
        cy = y0 + (N_RY + j * N_ROW) * s
        if j % 2 == 1:
            d.rounded_rectangle([x0 + N_STRIPE_INSET * s, cy - N_STRIPE_H / 2 * s,
                                 x0 + pw - N_STRIPE_INSET * s, cy + N_STRIPE_H / 2 * s],
                                radius=N_STRIPE_R * s, fill=STRIPE)
        d.text((x0 + N_RANK_X * s, cy), f'{j + 1}', font=f_r, fill=INK, anchor='lm')
        d.text((x0 + N_NAME_X * s, cy), name, font=f_r, fill=INK, anchor='lm')
        d.text((x0 + pw - N_VAL_RIGHT * s, cy), val, font=f_i, fill=INK, anchor='rm')
    d.text((x0 + N_NAME_X * s, y0 + (N_RY + (n - 1) * N_ROW + N_FOOT) * s), source,
           font=f_r, fill=INK, anchor='ls')


# Tectonic plate boundaries (PB2002, Bird 2003; data/PB2002_boundaries.json),
# drawn semi-transparent over the map. Equal Earth projection at the same scale
# as the map, centred on the map's measured bounding box (420,360)-(18800,9860).
PLATE_BBOX = (420, 360, 18800, 9860)
PLATE_RGBA = (200, 20, 20, 80)   # red at ~30% opacity
PLATE_W = 9                       # line width in source pixels


def eq_earth(lon, lat):
    M = math.sqrt(3) / 2
    A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796
    l, p = math.radians(lon), math.radians(lat)
    t = math.asin(M * math.sin(p)); t2 = t * t
    x = l * math.cos(t) / (M * (A1 + 3*A2*t2 + t2**3 * (7*A3 + 9*A4*t2)))
    y = t * (A1 + A2*t2 + t2**3 * (A3 + A4*t2))
    return x, y


PLATE_XM = eq_earth(180, 0)[0]
PLATE_S = (PLATE_BBOX[2] - PLATE_BBOX[0]) / 2 / PLATE_XM
PLATE_CX = (PLATE_BBOX[0] + PLATE_BBOX[2]) / 2
PLATE_CY = (PLATE_BBOX[1] + PLATE_BBOX[3]) / 2


def to_px(lon, lat):
    x, y = eq_earth(lon, lat)
    return (PLATE_CX + x * PLATE_S, PLATE_CY - y * PLATE_S)


plates = Image.new('RGBA', src.size, (0, 0, 0, 0))
pd = ImageDraw.Draw(plates)
for feat in json.load(open(os.path.join(ROOT, 'data', 'PB2002_boundaries.json'), encoding='utf-8'))['features']:
    run, prev = [], None
    for lon, lat in feat['geometry']['coordinates']:
        if prev is not None and abs(lon - prev) > 180:   # break at the antimeridian
            if len(run) > 1:
                pd.line(run, fill=PLATE_RGBA, width=PLATE_W, joint='curve')
            run = []
        run.append(to_px(lon, lat)); prev = lon
    if len(run) > 1:
        pd.line(run, fill=PLATE_RGBA, width=PLATE_W, joint='curve')
src = Image.alpha_composite(src.convert('RGBA'), plates).convert('RGB')
del plates, pd


# Replace the original "Most Populous Countries" card (bottom right of the source map)
# with the current figures, at its original 1:1 size and position.
ORIG_X, ORIG_Y = 17680, 8288
ImageDraw.Draw(src).rectangle([17560, 8180, 18960, 10000], fill=BG)
draw_card(src, ORIG_X, ORIG_Y, POP_TITLE, POP_SRC, POP, 1.0)

canvas = Image.new('RGB', (W, H), BG)
canvas.paste(src, (0, pad))


def render_band(cards, band_top, band_h, s):
    n = len(cards)
    pw = N_PW * s
    gap = (W - n * pw) / (n + 1)
    for i, (title, source, rows) in enumerate(cards):
        h = card_height(len(rows), s)
        assert h <= band_h - 30, (title, h, band_h)
        x0 = gap + i * (pw + gap)
        y0 = band_top + (band_h - h) / 2
        draw_card(canvas, x0, y0, title, source, rows, s)


band_h = H - (pad + H0)
render_band(TOP, 0, pad, S_BAND)
render_band(BOTTOM, pad + H0, band_h, S_BAND)

canvas.save(OUT, quality=97, subsampling=0, dpi=(350, 350))
print('saved', OUT, canvas.size, 'top', len(TOP), 'bottom', len(BOTTOM))
for t, _, rows in TOP + BOTTOM:
    if len(rows) != 20:
        print('short:', t, len(rows))

def write_tables_md(path):
    lines = ['# Tables on the Equal Earth map', '',
             'Generated from `tables.json` by `stats_panels.py`. Edit `tables.json`, then re-run the script.', '',
             '**Key:** † = value not verified on the page, or missing from it. "from memory" in a source line = no source found yet.', '']
    groups = [('Top band', [t for t in DATA if t['band'] == 'top']),
              ('Bottom band', [t for t in DATA if t['band'] == 'bottom']),
              ('Source map (bottom right card)', [t for t in DATA if t['band'] == 'source-map'])]
    for heading, items in groups:
        lines += [f'## {heading}', '']
        for t in items:
            lines += [f"### {t['title']}", '', f"_{t['source']}_", '',
                      '| # | Name | Value |', '|---|---|---|']
            for i, (name, val) in enumerate(t['rows'], 1):
                lines.append(f'| {i} | {name} | {val} |')
            lines.append('')
    open(path, 'w', encoding='utf-8').write('\n'.join(lines))


write_tables_md(os.path.join(ROOT, 'TABLES.md'))


def write_cards_html(path):
    import html
    esc = html.escape
    cards = []
    for t in DATA:
        rows = ''.join(
            f'<tr><td class="rk">{i}</td><td class="nm">{esc(str(name))}</td>'
            f'<td class="vl">{esc(str(val))}</td></tr>'
            for i, (name, val) in enumerate(t['rows'], 1))
        cards.append(
            f'<section class="card" data-band="{esc(t["band"])}">'
            f'<h2>{esc(t["title"])}</h2><table>{rows}</table>'
            f'<p class="src">{esc(t["source"])}</p></section>')
    doc = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Equal Earth – Stat Cards</title>
<style>
:root {{
  --bg: rgb(238,232,218); --stripe: rgb(224,221,206); --title: rgb(110,62,0);
  --ink: rgb(20,20,20); --shadow: rgba(120,110,90,.35);
}}
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{ --bg: rgb(44,41,36); --stripe: rgb(56,52,46); --title: rgb(226,166,90); --ink: rgb(235,232,225); --shadow: rgba(0,0,0,.5); }}
}}
:root[data-theme="dark"] {{ --bg: rgb(44,41,36); --stripe: rgb(56,52,46); --title: rgb(226,166,90); --ink: rgb(235,232,225); --shadow: rgba(0,0,0,.5); }}
body {{ margin: 0; background: var(--bg); color: var(--ink);
  font-family: 'Gill Sans', 'Myriad Pro', 'PT Sans', system-ui, sans-serif; }}
header {{ padding: 32px 16px 8px; text-align: center; }}
header h1 {{ margin: 0; color: var(--title); font-size: 2rem; }}
main {{ display: grid; gap: 24px; padding: 16px; max-width: 1400px; margin: 0 auto;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); }}
.card {{ background: var(--bg); border-radius: 18px; padding: 18px 18px 12px;
  box-shadow: 0 8px 24px var(--shadow); }}
.card h2 {{ margin: 0 0 10px; color: var(--title); font-size: 1.15rem; font-weight: 700; }}
table {{ width: 100%; border-collapse: collapse; font-size: .9rem; }}
tr:nth-child(even) td {{ background: var(--stripe); }}
td {{ padding: 4px 6px; }}
td.rk {{ width: 2em; text-align: right; opacity: .7; }}
td.vl {{ text-align: right; font-style: italic; white-space: nowrap; }}
.src {{ margin: 10px 0 0; font-size: .75rem; opacity: .75; }}
</style>
</head>
<body>
<header><h1>Equal Earth • Countries of the World – Stat Cards</h1></header>
<main>
{chr(10).join(cards)}
</main>
</body>
</html>
'''
    open(path, 'w', encoding='utf-8').write(doc)


write_cards_html(os.path.join(ROOT, 'cards.html'))
