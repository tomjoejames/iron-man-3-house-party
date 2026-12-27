"""Makes ui/*: buttons and panels put together from the game's own artwork, so that everything added looks like the game.
usage: make_ui.py main.obb     (needs Pillow)"""
import io, os, sys, zipfile
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
pak = zipfile.ZipFile(io.BytesIO(zipfile.ZipFile(sys.argv[1]).read('gfxAndroid170.pak')))
def sheet(name):
    im = Image.frombytes('RGBA', (2048, 2048), pak.read(f'Android170_{name}.and')[52:52 + 2048 * 2048 * 4])
    b, g, r, a = im.split()
    return Image.merge('RGBA', (r, g, b, a))
bgr = sheet
hud0, hud1, hud2, menu0 = (bgr(n) for n in ('HUD_atlas0', 'HUD_atlas1', 'HUD_atlas2', 'MainMenu_atlas0'))
os.makedirs('ui', exist_ok=True)
def cut(s, x, y, w, h): return s.crop((x, y, x + w, y + h))
def save(im, name): im.save(f'ui/{name}.png', optimize=True)

# ---- round buttons, built like the special weapon's: grey ring, glowing arc, white ring, glass, symbol
K, SIZE = 3, 192                                    # drawn three times as large, on a square of 192
def put(on, part, cx, cy, scale=1.0, flip=False, alpha=1.0):
    """places a part so that its own point (cx, cy) is in the middle"""
    if flip: part, cx = part.transpose(Image.FLIP_LEFT_RIGHT), part.width - cx
    k = K * scale
    part = part.resize((round(part.width * k), round(part.height * k)), Image.LANCZOS)
    if alpha < 1: part.putalpha(part.getchannel('A').point(lambda v: int(v * alpha)))
    layer = Image.new('RGBA', on.size); layer.paste(part, (round(SIZE * K / 2 - cx * k), round(SIZE * K / 2 - cy * k)))
    on.alpha_composite(layer)
base, thin = cut(hud1, 1336, 620, 168, 178), cut(hud1, 1682, 618, 172, 180)
arcs = {'yellow': cut(hud1, 1689, 447, 166, 171), 'cyan': cut(hud1, 1860, 447, 169, 172)}
lens = cut(hud2, 542, 928, 76, 77)
def sign(plus):
    im = Image.new('RGBA', (69 * 8, 69 * 8)); d = ImageDraw.Draw(im)
    for grow, colour in ((4, 'white'), (0, (255, 140, 0))):
        for w, h in ((23, 5), (5, 23)) if plus else ((23, 5),):
            d.rectangle([8 * v for v in (34.5 - w - grow, 34.5 - h - grow, 34.5 + w + grow, 34.5 + h + grow)], fill=colour)
    return im.resize((69, 69), Image.LANCZOS)
def figure():
    f = cut(hud1, 925, 1458, 154, 149); a = f.getchannel('A').point(lambda v: 255 if v > 110 else v)
    im = Image.new('RGBA', f.size, (255, 255, 255, 0)); im.putalpha(a)
    return im.resize((round(154 * .46), round(149 * .46)), Image.LANCZOS)
def arriving():
    """the figure inside two turning arrows: another suit"""
    n = 69 * 8; im = Image.new('RGBA', (n, n)); d = ImageDraw.Draw(im)
    for turn in (0, 180):
        d.arc((16, 16, n - 16, n - 16), turn - 60, turn + 62, fill=(255, 140, 0), width=44)
        layer = Image.new('RGBA', (n, n)); ImageDraw.Draw(layer).polygon([(n - 108, n / 2), (n + 24, n / 2), (n - 42, n / 2 + 96)], fill=(255, 140, 0))
        im.alpha_composite(layer.rotate(-turn - 50, resample=Image.BICUBIC, center=(n / 2, n / 2)))
    im = im.resize((69, 69), Image.LANCZOS); f = figure(); f = f.resize((round(f.width * .56), round(f.height * .56)), Image.LANCZOS)
    im.alpha_composite(f, ((69 - f.width) // 2, (69 - f.height) // 2))
    return im
def together():
    """five of them"""
    im = Image.new('RGBA', (92, 69)); f = figure()
    for x, y, k in ((20, 20, .46), (72, 20, .46), (12, 46, .46), (80, 46, .46), (46, 36, .74)):
        g = f.resize((round(f.width * k), round(f.height * k)), Image.LANCZOS)
        if k < .7: g = Image.merge('RGBA', (*Image.new('RGB', g.size, (255, 160, 40)).split(), g.getchannel('A')))
        im.alpha_composite(g, (max(0, min(92 - g.width, round(x - g.width / 2))), max(0, min(69 - g.height, round(y - g.height / 2)))))
    return im
ICONS = {'party': together(), 'call': arriving(), 'plus': sign(True), 'minus': sign(False), 'suit': figure(), 'rockets': cut(hud2, 224, 1186, 69, 69), 'unibeam': cut(hud2, 306, 1194, 54, 55),
         'freeze': cut(hud2, 181, 1055, 74, 69), 'shield': cut(hud2, 651, 1185, 67, 67)}
def dial(name, icon, arc, strength, bright, lights=None):
    im = Image.new('RGBA', (SIZE * K, SIZE * K))
    d = ImageDraw.Draw(im); m, r = SIZE * K / 2, 74 * K
    shade = Image.new('RGBA', im.size); ImageDraw.Draw(shade).ellipse((m - r, m - r, m + r, m + r), fill=(4, 18, 32, 90))
    im.alpha_composite(shade.filter(ImageFilter.GaussianBlur(4 * K)))
    put(im, base, 84, 87, flip=True)
    put(im, arcs[arc], 80 if arc != 'cyan' else 82, 86, flip=True, alpha=strength)
    glass = lens if bright else ImageEnhance.Brightness(ImageEnhance.Color(lens).enhance(.55)).enhance(.62)
    put(im, glass, 38, 38.5)
    put(im, thin, 85, 90, .53, flip=True)
    i = ICONS[icon]; put(im, i, i.width / 2, i.height / 2 + (9 if lights is not None else 0), (60 if lights is None else 40) / max(i.size))
    for n in range(4) if lights is not None else ():        # how fast: up to four lights
        x, y = m + (n - 1.5) * 12 * K, m + 20 * K
        ImageDraw.Draw(im).ellipse((x - 4 * K, y - 4 * K, x + 4 * K, y + 4 * K), fill=(255, 170, 30, 255) if n < lights else (10, 40, 60, 210), outline=(255, 255, 255, 200), width=K)
    save(im.resize((288, 288), Image.LANCZOS), 'dial_' + name)
for n in range(5): dial(f'faster_{n}', 'plus', 'yellow' if n else 'cyan', 1 if n else .45, n > 0, n)
dial('slower_off', 'minus', 'cyan', .45, False)
dial('slower_on', 'minus', 'yellow', 1, True)
dial('suit', 'suit', 'cyan', .45, False)
dial('call', 'call', 'cyan', .45, False)
dial('party', 'party', 'cyan', 1, True)
dial('party_on', 'party', 'yellow', 1, True)
dial('party_off', 'party', 'cyan', .3, False)
for n in ('rockets', 'unibeam', 'freeze', 'shield'): dial(n, n, 'yellow', 1, True)

# ---- menus: the same dark glass, lines and gold as make_skin.py gives the game's own pages
from make_skin import LINE, GLASS, GOLD, GOLD_LINE
import numpy as np
def tile(name, w, h, fill=GLASS, line=LINE, alpha=235, cut=0, radius=5, gloss=16):
    """a plate drawn four times as large; cut: a slanted lower right corner"""
    k = 4; W, H = w * k, h * k
    t = np.linspace(0, 1, H)[:, None, None]
    c = np.array(fill[0]) * (1 - t) + np.array(fill[1]) * t + np.clip(1 - t * 2, 0, 1) * gloss
    im = Image.fromarray(np.clip(c * np.ones((H, W, 1)), 0, 255).astype(np.uint8), 'RGB').convert('RGBA')
    def shape(grow):
        m = Image.new('L', (W, H)); d = ImageDraw.Draw(m); a, b = 3 * k - grow, 3 * k - grow
        d.rounded_rectangle((a, b, W - 1 - a, H - 1 - b), radius * k, fill=255)
        if cut: d.polygon([(W - a - cut * k, H), (W, H - b - cut * k), (W, H)], fill=0)
        return m
    whole, inside = shape(0), shape(-int(1.5 * k))
    edge = Image.fromarray(np.asarray(whole) - np.asarray(inside))
    glow = np.asarray(edge.filter(ImageFilter.GaussianBlur(3.2 * k))).astype(float)
    plate = np.asarray(im).astype(float); e = np.asarray(edge)[:, :, None] / 255; g = np.clip(glow * 1.5, 0, 150)[:, :, None] / 255
    rgb = plate[:, :, :3] * (1 - g) + np.array(line) * g; rgb = rgb * (1 - e) + np.array(line) * e
    a = np.maximum(np.asarray(inside) / 255 * alpha, np.maximum(np.asarray(edge), np.clip(glow * .8, 0, 90)))
    save(Image.fromarray(np.dstack([rgb, a]).clip(0, 255).astype(np.uint8), 'RGBA').resize((w, h), Image.LANCZOS), name)
tile('button', 200, 120, ((36, 92, 122), (14, 44, 62)))           # chosen
tile('button_dark', 200, 120)
tile('button_orange', 200, 120, GOLD, GOLD_LINE, 255)
tile('row', 928, 98, cut=14)
tile('caption', 200, 80, alpha=175, gloss=6)
def mark(name, on):
    n = 77 * 4; im = Image.new('RGBA', (n, n)); d = ImageDraw.Draw(im)
    d.ellipse((24, 24, n - 24, n - 24), fill=GLASS[0] + (235,) if on else GLASS[1] + (200,), outline=LINE + (255,) if on else (90, 130, 148, 255), width=12)
    if on: d.line([(92, 160), (138, 206), (218, 108)], fill=(255, 196, 74, 255), width=30, joint='curve')
    save(im.resize((77, 77), Image.LANCZOS), name)
mark('on', True); mark('off', False)
def cross():
    n = 72 * 4; im = Image.new('RGBA', (n, n)); d = ImageDraw.Draw(im)
    d.ellipse((16, 16, n - 16, n - 16), fill=GLASS[0] + (235,), outline=LINE + (255,), width=11)
    for a, b in ((92, 196), (196, 92)): d.line([(92, a), (196, b)], fill=(255, 255, 255, 255), width=22)
    save(im.resize((72, 72), Image.LANCZOS), 'close')
cross()
save(ICONS['suit'], 'suit')
back = cut(menu0, 2, 2, 1020, 764); n = np.asarray(back).astype(np.float32)
from make_skin import calm
Image.fromarray(np.clip(calm(n)[:, :, :3], 0, 255).astype(np.uint8)).save('ui/back.jpg', quality=90)
