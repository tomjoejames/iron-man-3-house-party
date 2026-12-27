"""Makes suits/<file>.png (artwork to paint on) and suits/<file>_a.png (which spots glow) from the game's data.
usage: make_suits.py main.obb"""
import io, os, struct, sys, zipfile
from PIL import Image
from etc1 import etc1
obb = zipfile.ZipFile(sys.argv[1])
files = {}
for pak in ('armor_textures.pak', 'textures.pak'):
    z = zipfile.ZipFile(io.BytesIO(obb.read(pak)))
    files.update({n.lower(): (z, n) for n in z.namelist() if n.lower() not in files})
os.makedirs('suits', exist_ok=True)
for name in [l.split('=')[0] for l in open('suits.txt').read().split('\n') if l]:
    z, n = files[name + '.and']; b = z.read(n)
    if b[:2] == b'PK':        # Iron Patriot comes as two ETC1 pictures: colours, and which spots glow
        im, a = (Image.frombytes('RGB', (w, h), etc1(p[52:], w, h)) for p in [zipfile.ZipFile(io.BytesIO(b)).read(k) for k in ('rgb.pvr', 'alpha.pvr')] for h, w in [struct.unpack('<2I', p[4:12])])
        im.save(f'suits/{name}.png', optimize=True); a.getchannel('R').save(f'suits/{name}_a.png', optimize=True); continue
    skip = 18 + b[0]; w, h = struct.unpack('<HH', b[12:16]); bpp = b[16]
    assert b[2] == 2 and bpp in (24, 32), name
    im = Image.frombytes('RGBA' if bpp == 32 else 'RGB', (w, h), b[skip:skip + w*h*bpp//8], 'raw', 'BGRA' if bpp == 32 else 'BGR')
    if not b[17] & 0x20: im = im.transpose(Image.FLIP_TOP_BOTTOM)
    if name.endswith('_tu'): im.save(f'suits/{name}.png', optimize=True); continue       # markings: see-through sheet
    im.convert('RGB').save(f'suits/{name}.png', optimize=True)
    if bpp == 32: im.getchannel('A').save(f'suits/{name}_a.png', optimize=True)
# a see-through grid with a name in every square: put it on a suit and the game shows which square is where
from PIL import ImageDraw, ImageFont
import colorsys
g = Image.new('RGBA', (1024, 1024)); d = ImageDraw.Draw(g); f = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 60)
for r in range(8):
    for c in range(8):
        k = tuple(int(v*255) for v in colorsys.hsv_to_rgb((c*5 + r*3) % 16/16, .75, .95 if (r + c) % 2 else .7))
        d.rectangle((c*128, r*128, c*128+127, r*128+127), fill=k + (215,), outline=(255, 255, 255, 255), width=2)
        d.text((c*128+64, r*128+64), 'ABCDEFGH'[c] + str(r+1), font=f, fill=(255, 255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0, 255), anchor='mm')
g.save('suits/grid.png', optimize=True)
