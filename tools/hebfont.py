"""Build Hebrew glyphs (Tahoma 11px, no AA) in Gen4 2bpp style, into free Japanese slots."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont
import font
HEB = 'אבגדהוזחטיכךלמםנןסעפףצץקרשת'
FIRST_CODE = 0x0002            # hiragana slots 0x0002.. (glyph idx = code-1)
HEB_MAP = {ch: FIRST_CODE + i for i, ch in enumerate(HEB)}
BASELINE = 11                  # row of the bottom of latin letters

def render(ch, fn='C:/Windows/Fonts/tahoma.ttf', sz=11):
    f = ImageFont.truetype(fn, sz)
    im = Image.new('1', (24, 24), 0)
    d = ImageDraw.Draw(im); d.fontmode = '1'
    d.text((4, 2), ch, font=f, fill=1)
    # baseline offset of 'א' (no descender) to align
    return im

def glyph(ch):
    return glyph_pix(ch)


def glyph_ttf(ch):
    ref = render('ש').getbbox()          # top/bottom of a normal letter
    im = render(ch)
    x0, y0, x1, y1 = im.getbbox()
    dy = BASELINE - (ref[3] - 1)
    px = [[0] * 16 for _ in range(16)]
    w = x1 - x0
    for y in range(24):
        for x in range(x0, x1):
            if im.getpixel((x, y)):
                yy = y + dy; xx = x - x0
                if 0 <= yy < 15: px[yy][xx] = 1
    # shadow: right, below, diagonal
    sh = [[0] * 16 for _ in range(16)]
    for y in range(15):
        for x in range(15):
            if px[y][x] == 1:
                for ax, ay in ((1, 0), (0, 1), (1, 1)):
                    if px[y + ay][x + ax] == 0: sh[y + ay][x + ax] = 1
    width = w + 2
    for y in range(16):
        for x in range(16):
            if px[y][x] == 1: continue
            if sh[y][x]: px[y][x] = 2
            elif x < width and 3 <= y <= 14: px[y][x] = 3
            else: px[y][x] = 0
    return px, width

def patch_font(data):
    for ch, code in HEB_MAP.items():
        px, w = glyph(ch)
        font.set_glyph(data, code - 1, px, w)
    return data


def glyph_pix(ch):
    from hebpix import bitmap
    top, rows = bitmap(ch)
    px = [[0] * 16 for _ in range(16)]
    w = max(len(r) for r in rows)
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c == '#':
                px[top + y][x] = 1
    sh = [[0] * 16 for _ in range(16)]
    for y in range(15):
        for x in range(15):
            if px[y][x] == 1:
                for ax, ay in ((1, 0), (0, 1), (1, 1)):
                    if px[y + ay][x + ax] == 0: sh[y + ay][x + ax] = 1
    width = w + 1
    for y in range(16):
        for x in range(16):
            if px[y][x] == 1: continue
            if sh[y][x]: px[y][x] = 2
            elif x < width and 3 <= y <= 14: px[y][x] = 3
            else: px[y][x] = 0
    return px, width
