import os
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root; script lives in code/
SRC = os.path.join(ROOT, 'input', 'input-map.jpg')
OUT = os.path.join(ROOT, 'output', 'output-map.jpg')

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

# All table content lives in tables/tables.json (single source). Edit that file, then re-run.
import json
DATA = json.load(open(os.path.join(ROOT, 'tables', 'tables.json'), encoding='utf-8'))['tables']
_TOP_ALL = [(t['title'], t['source'], [tuple(r) for r in t['rows']]) for t in DATA if t['band'] == 'top']
# Cards with fewer than 20 rows go last, so they sit in the top-right corner
TOP = [c for c in _TOP_ALL if len(c[2]) >= 20] + [c for c in _TOP_ALL if len(c[2]) < 20]
_BOTTOM_ALL = [(t['title'], t['source'], [tuple(r) for r in t['rows']]) for t in DATA if t['band'] == 'bottom']
# Cards with fewer than 20 rows go last, so they sit in the bottom-right corner
BOTTOM = [c for c in _BOTTOM_ALL if len(c[2]) >= 20] + [c for c in _BOTTOM_ALL if len(c[2]) < 20]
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


OVERFLOWS = []   # texts that did not fit at full size, reported at the end of the run


def fit_font(text, path, index, size, max_w, where, min_ratio=0.7):
    """Font and text that fit max_w. Shrinks the font first; trims with an ellipsis only
    when even the smallest allowed size is too wide."""
    font = ImageFont.truetype(path, size, index=index)
    if font.getlength(text) <= max_w:
        return font, text
    smallest = round(size * min_ratio)
    for sz in range(size - 1, smallest - 1, -1):
        font = ImageFont.truetype(path, sz, index=index)
        if font.getlength(text) <= max_w:
            OVERFLOWS.append((where, f'shrunk to {sz}/{size}'))
            return font, text
    font = ImageFont.truetype(path, smallest, index=index)
    OVERFLOWS.append((where, f'trimmed: {text}'))
    while text and font.getlength(text + '…') > max_w:
        text = text[:-1]
    return font, text.rstrip() + '…'


def draw_card(img, x0, y0, title, source, rows, s):
    n = len(rows)
    pw = N_PW * s
    h = card_height(n, s)
    shadow(img, x0, y0, pw, h, s)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, y0, x0 + pw, y0 + h], radius=N_RAD * s, fill=BG)
    f_r = ImageFont.truetype(PT, round(N_FONT_ROW * s), index=PT_REG)
    f_i = ImageFont.truetype(PT, round(N_FONT_ROW * s), index=PT_ITAL)
    # widths available inside the card
    title_w = pw - 2 * N_TITLE_X * s
    name_left = N_NAME_X * s
    value_right = N_VAL_RIGHT * s
    gap = 24 * s
    f_t, title = fit_font(title, PT, PT_BOLD, round(N_FONT_TITLE * s), title_w, f'title: {title}')
    d.text((x0 + N_TITLE_X * s, y0 + N_TITLE_BASE * s), title, font=f_t, fill=TITLE, anchor='ls')
    for j, (name, val) in enumerate(rows):
        cy = y0 + (N_RY + j * N_ROW) * s
        if j % 2 == 1:
            d.rounded_rectangle([x0 + N_STRIPE_INSET * s, cy - N_STRIPE_H / 2 * s,
                                 x0 + pw - N_STRIPE_INSET * s, cy + N_STRIPE_H / 2 * s],
                                radius=N_STRIPE_R * s, fill=STRIPE)
        val_w = f_i.getlength(val)
        name_max = pw - value_right - val_w - gap - name_left
        f_n, name = fit_font(name, PT, PT_REG, round(N_FONT_ROW * s), name_max, f'{title}: {name}')
        d.text((x0 + N_RANK_X * s, cy), f'{j + 1}', font=f_r, fill=INK, anchor='lm')
        d.text((x0 + name_left, cy), name, font=f_n, fill=INK, anchor='lm')
        d.text((x0 + pw - value_right, cy), val, font=f_i, fill=INK, anchor='rm')
    f_s, source = fit_font(source, PT, PT_REG, round(N_FONT_ROW * s), pw - 2 * name_left, f'{title} (source): {source}')
    d.text((x0 + name_left, y0 + (N_RY + (n - 1) * N_ROW + N_FOOT) * s), source,
           font=f_s, fill=INK, anchor='ls')

# Replace the original "Most Populous Countries" card (bottom right of the source map)
# with the current figures, at its original 1:1 size and position.
ORIG_X, ORIG_Y = 17680, 8288
ImageDraw.Draw(src).rectangle([17560, 8180, 18960, 10000], fill=BG)   # card removed; corner left empty

# Replace the original "Largest Countries by Area" card (bottom left of the source map)
# with the same card style, at its original position (x 447, y 8297).
AREA_T = next(t for t in DATA if t['band'] == 'source-map-area')
AREA = [tuple(r) for r in AREA_T['rows']]
ImageDraw.Draw(src).rectangle([425, 8215, 1625, 9915], fill=BG)   # card removed; corner left empty

def _CORNER_ALL(band):
    return [(t['title'], t['source'], [tuple(r) for r in t['rows']]) for t in DATA if t['band'] == band]


# Short tables move into the empty cream corners beside the map (source coordinates)
CORNER_S = 0.6
def corner_stack(cards, x0, y0):
    y = y0
    for title, source, rows in cards:
        draw_card(src, x0, y, title, source, rows, CORNER_S)
        y += card_height(len(rows), CORNER_S) + 50
CORNER_LEFT = [c for c in _CORNER_ALL('corner-left')]
CORNER_RIGHT = [c for c in _CORNER_ALL('corner-right')]
corner_stack(CORNER_LEFT, 60, 8400)
corner_stack(CORNER_RIGHT, 16400, 8950)


canvas = Image.new('RGB', (W, H), BG)
canvas.paste(src, (0, pad))


def render_band(cards, band_top, band_h, s, x_start=0, width=None):
    n = len(cards)
    pw = N_PW * s
    width = W if width is None else width
    gap = (width - n * pw) / (n + 1)
    for i, (title, source, rows) in enumerate(cards):
        h = card_height(len(rows), s)
        assert h <= band_h - 30, (title, h, band_h)
        x0 = x_start + gap + i * (pw + gap)
        y0 = band_top + (band_h - h) / 2
        draw_card(canvas, x0, y0, title, source, rows, s)


band_h = H - (pad + H0)
AREA_X_TOP_LIMIT = W - 4100 - 60   # the top band stops before the area card (4100 px wide)
render_band(TOP, 0, pad, S_BAND, x_start=0, width=AREA_X_TOP_LIMIT)
# Bottom band: the 20-row cards on the left, and one multi-column population card on the right
POP_ALL = next(t for t in DATA if t['band'] == 'population')
POP_ROWS = [tuple(r) for r in POP_ALL['rows']]
POP_W, POP_COLS, POP_MARGIN = 4100, 8, 60
POP_H = band_h - 60
POP_PER = math.ceil(len(POP_ROWS) / POP_COLS)
render_band(BOTTOM, pad + H0, band_h, S_BAND, x_start=0, width=W - POP_W - 2 * POP_MARGIN)


def draw_grid_card(img, x0, y0, w, h, title, source, rows, cols, per, fsize=24):
    """One card with several columns of numbered rows, for long lists."""
    shadow(img, x0, y0, w, h, 1.0)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=N_RAD, fill=BG)
    f_t, title = fit_font(title, PT, PT_BOLD, 52, w - 120, f'grid title: {title}')
    d.text((x0 + 60, y0 + 100), title, font=f_t, fill=TITLE, anchor='ls')
    col_w = (w - 120) / cols
    top = y0 + 170
    pitch = (h - 170 - 110) / per
    f_r = ImageFont.truetype(PT, fsize, index=PT_REG)
    f_i = ImageFont.truetype(PT, fsize, index=PT_ITAL)
    for k, (name, val) in enumerate(rows):
        c, r = divmod(k, per)
        cx = x0 + 60 + c * col_w
        cy = top + r * pitch + pitch / 2
        if r % 2 == 1:
            d.rounded_rectangle([cx - 8, cy - pitch * 0.42, cx + col_w - 30, cy + pitch * 0.42],
                                radius=8, fill=STRIPE)
        d.text((cx, cy), f'{k + 1}', font=f_r, fill=INK, anchor='lm')
        val_w = f_i.getlength(val)
        name_max = col_w - 30 - val_w - 60 - 16
        f_n, name = fit_font(name, PT, PT_REG, fsize, name_max, f'grid: {name}')
        d.text((cx + 52, cy), name, font=f_n, fill=INK, anchor='lm')
        d.text((cx + col_w - 30, cy), val, font=f_i, fill=INK, anchor='rm')
    f_s, source = fit_font(source, PT, PT_REG, 28, w - 120, f'grid source: {source}')
    d.text((x0 + 60, y0 + h - 50), source, font=f_s, fill=INK, anchor='ls')


draw_grid_card(canvas, W - POP_W - POP_MARGIN, pad + H0 + (band_h - POP_H) / 2, POP_W, POP_H,
               POP_ALL['title'], POP_ALL['source'], POP_ROWS, POP_COLS, POP_PER)

# Area card in the top-right corner, where the Equal Earth description text was (that text is not drawn)
AREA_ALL = next(t for t in DATA if t['band'] == 'area-map')
AREA_ROWS = [tuple(r) for r in AREA_ALL['rows']]
AREA_COLS = 7
AREA_PER = math.ceil(len(AREA_ROWS) / AREA_COLS)
AREA_W = 4100
AREA_H = round(card_height(20, S_BAND))              # same height as the 20-row band cards
AREA_X, AREA_Y = W - AREA_W - 60, round((pad - AREA_H) / 2)   # top-right, centred on the top band
# erase the Equal Earth description text (on cream background outside the map)
ImageDraw.Draw(canvas).rectangle([16900, pad + 600, 18700, pad + 1330], fill=BG)
draw_grid_card(canvas, AREA_X, AREA_Y, AREA_W, AREA_H, AREA_ALL['title'], AREA_ALL['source'],
               AREA_ROWS, AREA_COLS, AREA_PER, fsize=22)

canvas.save(OUT, quality=97, subsampling=0, dpi=(350, 350))
# Small preview for the README, next to the full-size map
SMALL = os.path.join(os.path.dirname(OUT), 'output-map-small.jpg')
canvas.resize((2000, round(2000 * canvas.height / canvas.width)), Image.LANCZOS).save(SMALL, quality=92)
print('saved', OUT, canvas.size, 'top', len(TOP), 'bottom', len(BOTTOM))
for t, _, rows in TOP + BOTTOM:
    if len(rows) != 20:
        print('short:', t, len(rows))

def write_tables_md(path):
    lines = ['# Tables on the Equal Earth map', '',
             'Generated from `tables/tables.json` by `stats_panels.py`. Edit `tables/tables.json`, then re-run the script.', '',
             '**Key:** † = value not verified on the page, or missing from it.', '']
    groups = [('Top band', [t for t in DATA if t['band'] == 'top']),
              ('Population card (bottom right)', [t for t in DATA if t['band'] == 'population']),
              ('Area card (top right)', [t for t in DATA if t['band'] == 'area-map']),
              ('Bottom band', [t for t in DATA if t['band'] == 'bottom']),
              ('Source map (bottom right card)', [t for t in DATA if t['band'] == 'source-map']),
              ('Source map (bottom left card)', [t for t in DATA if t['band'] == 'source-map-area'])]
    for heading, items in groups:
        lines += [f'## {heading}', '']
        for t in items:
            lines += [f"### {t['title']}", '', f"_{t['source']}_", '',
                      '| # | Name | Value |', '|---|---|---|']
            for i, (name, val) in enumerate(t['rows'], 1):
                lines.append(f'| {i} | {name} | {val} |')
            lines.append('')
    open(path, 'w', encoding='utf-8').write('\n'.join(lines))


write_tables_md(os.path.join(ROOT, 'tables', 'TABLES.md'))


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
.card h2 {{ margin: 0 0 10px; color: var(--title); font-size: 1.15rem; font-weight: 700;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
table {{ width: 100%; border-collapse: collapse; font-size: .9rem; table-layout: fixed; }}
tr:nth-child(even) td {{ background: var(--stripe); }}
td {{ padding: 4px 6px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
td.rk {{ width: 2.2em; text-align: right; opacity: .7; }}
td.vl {{ text-align: right; font-style: italic; white-space: nowrap; }}
.src {{ margin: 10px 0 0; font-size: .75rem; opacity: .75;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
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


write_cards_html(os.path.join(ROOT, 'tables', 'cards.html'))

print('fitted texts:', len(OVERFLOWS))
for where, text in OVERFLOWS:
    print('  ', where)
