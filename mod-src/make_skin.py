#!/usr/bin/env python3
"""Repaints the game's menu artwork in one style: dark glass with thin arc reactor blue lines, gold for the main action, red for danger.
usage: make_skin.py main.obb [out.pak]     (needs Pillow, numpy and scipy; out.pak takes the place of gfxIphone5.pak, which slim_data.py
does by itself; also makes shaders/a8300_ui_bg.and, the backdrop of the home page)
Points are given on sheets of 1500 x 1500; the whole picture that covers a point is repainted, within its own outline."""
import io, sys, zipfile
import numpy as np
from PIL import Image
from scipy import ndimage as nd

LINE, GLASS = (112, 226, 250), ((20, 52, 72), (7, 20, 31))
GOLD, GOLD_LINE = ((246, 176, 46), (190, 98, 10)), (255, 232, 178)
STEEL = ((52, 66, 76), (28, 38, 46))


class Sheet:
    def __init__(self, raw):
        self.head = raw[:52]
        self.p = np.frombuffer(raw[52:52 + 2048 * 2048 * 4], np.uint8).reshape(2048, 2048, 4)[:, :, [2, 1, 0, 3]].astype(np.float32)
        self.old = self.p.copy()

    def bytes(self):
        return self.head + np.clip(self.p, 0, 255).astype(np.uint8)[:, :, [2, 1, 0, 3]].tobytes()

    def at(self, x, y, box=None, least=40):
        """slices and outline of the picture at a point; box (x0, y0, x1, y1) keeps neighbours out that touch it"""
        k = 2048 / 1500
        x, y = round(x * k), round(y * k)
        x0, y0, x1, y1 = [round(v * k) for v in box] if box else (max(0, x - 1000), max(0, y - 800), min(2048, x + 1000), min(2048, y + 800))
        a = self.old[y0:y1, x0:x1, 3] > least
        lab, _ = nd.label(a)
        n = lab[y - y0, x - x0]
        assert n, ('nothing here', x, y)
        s = nd.find_objects(lab)[n - 1]
        ys, xs = slice(y0 + s[0].start, y0 + s[0].stop), slice(x0 + s[1].start, x0 + s[1].stop)
        m = lab[s] == n
        return (ys, xs), m

    def shade(self, s, fill):
        h = s[0].stop - s[0].start
        t = np.linspace(0, 1, h)[:, None, None]
        return np.array(fill[0], np.float32) * (1 - t) + np.array(fill[1], np.float32) * t

    def button(self, x, y, fill=GLASS, line=LINE, alpha=.9, box=None, least=40):
        """a glossy button: what is white in it becomes the line, its colour becomes the filling, icons in it stay visible"""
        s, m = self.at(x, y, box, least)
        o = self.old[s]
        w = np.clip(o[:, :, :3].min(2, keepdims=True) / 255, 0, 1) ** 1.1
        rim = nd.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1][:, :, None]
        w = np.where(rim > 9, w * .5, w)
        new = self.shade(s, fill) * np.ones_like(o[:, :, :3]) * (1 - w) + np.array(line, np.float32) * w
        h = o.shape[0]; top = np.clip(1 - np.arange(h)[:, None, None] / (h * .5), 0, 1) * 16
        new = new + np.where(rim > 6, top, 0)
        a = o[:, :, 3:] * np.where(rim > 9, alpha, 1)
        self.p[s] = np.where(m[:, :, None], np.concatenate([new, a], 2), self.p[s])

    def panel(self, x, y, fill=GLASS, line=LINE, alpha=.86, box=None, edge=2.2, glow=10, keep=.0, cut=''):
        """a plate: its outline stays, it gets a filling of glass and a thin line along the edge; keep: how much of its old drawing shows;
        cut: the sides (l, r, t, b) where the picture is only a piece of a larger plate, so no line belongs there"""
        s, m = self.at(x, y, box, 60)
        o = self.old[s]
        far = np.zeros((m.shape[0] + 80, m.shape[1] + 80), bool); far[40:-40, 40:-40] = m
        if 'l' in cut: far[:, :40] = far[:, 40:41]
        if 'r' in cut: far[:, -40:] = far[:, -41:-40]
        if 't' in cut: far[:40] = far[40:41]
        if 'b' in cut: far[-40:] = far[-41:-40]
        far[1:-1, 1:-1] = nd.binary_fill_holes(np.pad(far, 1, constant_values=False))[2:-2, 2:-2]
        if 'l' in cut or 'r' in cut:                   # a piece that fades out at its foot
            for row in far:
                on = np.flatnonzero(row)
                if len(on): row[on[0] if 'r' in cut else 0:on[-1] + 1 if 'l' in cut else None] = True
        m = far[40:-40, 40:-40]
        d = nd.distance_transform_edt(far)[40:-40, 40:-40][:, :, None]
        lineness = np.clip(1.4 - np.abs(d - edge) / 1.3, 0, 1)
        inner = np.clip(1 - (d - edge) / glow, 0, 1) * (d > edge) * .30
        lum = o[:, :, :3].mean(2, keepdims=True); lum = lum - nd.uniform_filter(lum, (25, 25, 0))
        w = np.clip(lineness + inner + np.clip(lum / 60, 0, 1) * keep, 0, 1)
        new = self.shade(s, fill) * (1 - w) + np.array(line, np.float32) * w
        a = np.clip(d / 1.0, 0, 1) * 255 * np.maximum(alpha, lineness)
        self.p[s] = np.where(m[:, :, None], np.concatenate([new * np.ones_like(o[:, :, :3]), a * np.ones_like(d)], 2), self.p[s])

    def tint(self, x0, y0, x1, y1, how):
        k = 2048 / 1500
        s = (slice(round(y0 * k), round(y1 * k)), slice(round(x0 * k), round(x1 * k)))
        self.p[s] = how(self.old[s])


def calm(o, lift=1):
    """the backgrounds: deep and quiet, so that what stands on them is easy to read"""
    c = o[:, :, :3]; g = c.mean(2, keepdims=True)
    h, w = o.shape[:2]
    y, x = np.mgrid[0:h, 0:w]; r = np.hypot((x / w - .5) * 1.25, y / h - .48)[:, :, None]
    base = np.array((6, 17, 27)) * lift + np.array((14, 44, 62)) * lift * np.clip(1 - r * 1.6, 0, 1)
    detail = np.clip(g - nd.gaussian_filter(g, (60, 60, 0)), -8, 70)
    return np.concatenate([base + detail * np.array((.45, .8, .95)), o[:, :, 3:]], 2)


def circuit(o):
    """pale plates with a circuit pattern: dark, with the pattern in blue"""
    g = o[:, :, :3].mean(2, keepdims=True); on = o[:, :, 3:] > 30; g = np.where(on, g, np.median(g[on]))
    d = np.clip((g - nd.uniform_filter(g, (31, 31, 0), mode='nearest')) / 40, 0, 1) * nd.binary_erosion(on[:, :, 0], iterations=5)[:, :, None]
    return np.concatenate([np.array((16, 52, 74)) * (1 - d) + np.array(LINE) * d, np.clip(o[:, :, 3:] * 1.5, 0, 235)], 2)


def bar(o):
    """the flat colour behind page titles"""
    near = np.abs(o[:, :, :3] - np.array((46, 158, 184))).max(2, keepdims=True) < 14
    return np.concatenate([np.where(near, np.array((22, 69, 92)), o[:, :, :3]), o[:, :, 3:]], 2)


def lined(o):
    """white lines get the colour of all other lines"""
    w = (o[:, :, :3].min(2, keepdims=True) / 255) ** 1.5
    return np.concatenate([o[:, :, :3] * (1 - w) + np.array(LINE) * w, o[:, :, 3:]], 2)


def blue(o):
    """green bars and marks become arc reactor blue"""
    c = o[:, :, :3]; g = c.max(2, keepdims=True); green = (c[:, :, 1:2] > c[:, :, 2:3] + 40) & (c[:, :, 1:2] >= c[:, :, 0:1])
    white = c.min(2, keepdims=True) / 255
    new = np.array((40, 190, 235)) * (g / 255) * (1 - white) + 255 * white
    return np.concatenate([np.where(green, new, c), o[:, :, 3:]], 2)


def menu0(s):
    s.tint(0, 0, 750.5, 562.5, calm)
    s.button(1104, 1335)
    s.panel(240, 1040, box=(4, 900, 477, 1175), keep=.9)
    s.panel(640, 1100, box=(541.5, 822, 751, 1412), alpha=.9, cut='l')
    s.panel(1121, 960, box=(1086, 822, 1158, 1114))
    s.panel(1430, 960, line=GOLD_LINE, box=(1384, 778, 1477, 1144))
    s.panel(1300, 1440, box=(1192, 1381, 1408, 1497))
    s.panel(960, 538)
    s.panel(1025, 1398, box=(966, 1384, 1084, 1411), glow=5)
    s.tint(148, 1484, 294, 1500, blue)
    w, h = 72, 84                                      # the dead logo: a dark fade (make_menu.py puts it behind the armor's numbers)
    y, x = np.mgrid[0:h, 0:w]; soft = lambda v: v * v * (3 - 2 * v)
    a = soft(np.clip((w - 1 - x) / (w * .62), 0, 1)) * soft(np.clip(np.minimum(y, h - 1 - y) / (h * .16), 0, 1))
    s.p[1656:1740, 659:731] = np.dstack([np.full((h, w), 4.), np.full((h, w), 13.), np.full((h, w), 21.), a * 235])


def menu1(s):
    s.tint(1440, 290, 1500, 345, bar)
    s.tint(0, 0, 833, 87.6, calm)
    s.panel(1060, 40, box=(835, 0, 1285, 79))
    s.button(1270, 950, GOLD, GOLD_LINE, 1)
    s.panel(930, 850, box=(592, 819, 1267, 887))
    s.panel(640, 1150, box=(592, 893, 684, 1396), alpha=.9, cut='r')
    s.panel(900, 700, box=(696, 622, 1101, 768.5), alpha=.92, keep=.5, cut='b')
    s.panel(900, 786, box=(698, 771, 1098, 805), alpha=.95, glow=6)
    s.panel(1270, 675, box=(1103, 633, 1447, 717), keep=.3)
    s.panel(780, 1220, box=(697, 1112, 868, 1332), alpha=.88)
    s.panel(775, 1371, box=(686, 1350, 864, 1392), fill=STEEL, line=(120, 150, 165), glow=5, cut='b')
    s.panel(990, 1200, box=(880, 1109, 1107, 1276), alpha=.92)
    s.panel(265, 1375, box=(8, 1335, 526, 1410), line=(150, 238, 255), fill=((26, 74, 100), (20, 52, 72)), alpha=.95, cut='b')
    s.panel(200, 1465, box=(0, 1416, 403, 1500), alpha=.92, keep=.5, cut='b')
    s.panel(790, 1480, box=(596, 1460, 990, 1497), alpha=.92)
    s.panel(487, 1460, box=(438, 1424, 540, 1485))
    s.tint(549, 1323, 590, 1420, blue)


def menu2(s):
    s.panel(80, 80, box=(0, 0, 146, 157), alpha=.9)
    s.button(500, 35, GOLD, GOLD_LINE, 1, box=(168, 0, 602, 72), least=2)
    s.panel(806, 28, box=(607, 0, 1005, 56), keep=.4, cut='t')
    s.panel(560, 298, box=(420, 264, 701, 332))
    s.button(825, 293, GOLD, GOLD_LINE, 1, box=(704, 266, 952, 322))
    s.button(1030, 355, box=(977, 333, 1082.5, 380))
    s.button(1190, 408, box=(1127, 383, 1253, 436))
    s.button(725, 402, GOLD, GOLD_LINE, 1, box=(627, 382, 822, 425))
    s.button(508, 590); s.button(680, 590, STEEL, (150, 165, 175)); s.button(852, 590, GOLD, GOLD_LINE, 1)
    s.button(1000, 590); s.button(1160, 590)
    s.panel(300, 752, box=(240, 692, 363, 814)); s.panel(430, 752, box=(364, 690, 494, 816))
    s.panel(570, 786, box=(497, 768, 648, 806), glow=6)
    s.panel(1310, 710, box=(1214, 688, 1410, 732), glow=6)
    s.panel(1350, 970, box=(1239, 951, 1470, 990), glow=6)
    s.panel(1265, 1010, box=(1238, 990.5, 1438, 1034), glow=6)
    s.panel(1368, 615, box=(1285, 600, 1454, 629), glow=5)
    s.panel(48, 1120, box=(0, 1063, 95, 1176)); s.panel(143, 1120, box=(97, 1063, 190, 1176)); s.panel(238, 1115, GOLD, GOLD_LINE, .9, box=(191, 1063, 285, 1168))
    s.tint(1088, 470, 1244, 501, blue); s.tint(1326, 441, 1480, 465, blue)


def reactor(o):
    """the red light behind LEVEL UP and the other rewards becomes the arc reactor's"""
    return np.concatenate([np.array((40, 175, 225)) * (o[:, :, :3].max(2, keepdims=True) / 255), o[:, :, 3:]], 2)


def hud0(s):
    s.tint(0, 0, 750.5, 562.5, calm)
    s.panel(914, 180, box=(757, 10, 1071, 341), alpha=.92, keep=.5)
    s.panel(1435, 740, box=(1381, 556, 1492, 929), alpha=.9, cut='r')
    s.panel(1435, 1110, box=(1381, 943, 1492, 1288), alpha=.9, cut='r')
    s.panel(730, 1210, box=(693, 1040, 772, 1396), line=GOLD_LINE)
    s.panel(400, 1390, box=(286, 1300, 514, 1470), alpha=.92)
    s.button(1335, 1355, GOLD, GOLD_LINE, 1, box=(1192, 1303, 1486, 1405))
    s.tint(1328, 1459, 1476, 1472, blue)


def hud1(s):
    s.tint(715, 756, 1420, 816, circuit); s.tint(596, 846, 1290, 908, circuit); s.tint(0, 848, 326, 1191, lined)
    s.tint(699, 355, 835, 491, reactor); s.tint(677, 1400, 762, 1489, reactor)
    s.panel(100, 300, box=(1, 14, 200, 583), alpha=.9, cut='l')
    s.panel(1140, 70, box=(905, 0, 1371, 135), keep=.9, cut='t')
    s.panel(1424, 171, box=(1371, 147, 1479, 196), glow=6)
    s.panel(640, 300, box=(438, 206, 838, 354), alpha=.92, keep=.5, cut='b')
    s.panel(1396, 296, box=(1300, 275, 1494, 318), glow=6)
    s.panel(907, 472, box=(844, 410, 969, 535)); s.panel(1040, 390, box=(976, 327, 1105, 454))
    s.panel(1000, 632, box=(724, 597, 1402, 667))
    s.panel(990, 718, box=(728, 678, 1252, 754), line=(150, 238, 255), fill=((26, 74, 100), (20, 52, 72)), alpha=.95, cut='b')
    s.panel(1340, 712, box=(1262, 672, 1427, 750))
    s.panel(1399, 960, box=(1366, 820, 1432, 1110))
    s.panel(796, 962, box=(596, 914, 996, 995), alpha=.92)
    s.panel(1100, 985, box=(1026, 910, 1168, 1064), alpha=.9)
    s.button(247, 1146, box=(163, 1111, 331, 1182)); s.button(420, 1146, GOLD, GOLD_LINE, 1, box=(335, 1111, 503, 1182)); s.button(590, 1146, box=(506, 1111, 675, 1182))
    s.panel(100, 1300, box=(12, 1196, 186, 1412), alpha=.88)
    s.panel(1250, 1170, box=(1139, 1112, 1357, 1230)); s.button(1424, 1289, box=(1364, 1253, 1483, 1327))
    s.button(900, 1332, GOLD, GOLD_LINE, 1, box=(580, 1295, 1012, 1366), least=2)
    s.panel(400, 1398, box=(198, 1383, 598, 1415), alpha=.95, glow=6)
    s.button(514, 1447, GOLD, GOLD_LINE, 1, box=(390, 1420, 640, 1476))


def hud2(s):
    s.button(1330, 377, GOLD, GOLD_LINE, 1, box=(1230, 355, 1427, 397))
    s.panel(42, 503, GOLD, GOLD_LINE, .9, box=(0, 470, 92, 560)); s.tint(1000, 570, 1160, 602, blue)


SHEETS = {'MainMenu_atlas0': menu0, 'MainMenu_atlas1': menu1, 'MainMenu_atlas2': menu2, 'HUD_atlas0': hud0, 'HUD_atlas1': hud1, 'HUD_atlas2': hud2}


def repaint(data):
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as a, zipfile.ZipFile(out, 'w') as b:
        for i in a.infolist():
            raw = a.read(i); name = i.filename.replace('Iphone5_', '').replace('.and', '')
            if name in SHEETS:
                s = Sheet(raw); SHEETS[name](s); raw = s.bytes()
            z = zipfile.ZipInfo(i.filename, i.date_time); z.compress_type = i.compress_type; z.external_attr = i.external_attr; z.create_system = i.create_system
            b.writestr(z, raw)
    return out.getvalue()


def backdrop(raw):
    """what hangs behind the suit on the home page: the same quiet background, with a large faint reactor ring; returns a TGA"""
    o = np.frombuffer(raw[52:52 + 1024 * 1024 * 3], np.uint8).reshape(1024, 1024, 3).astype(np.float32)
    o = calm(np.concatenate([o, np.full((1024, 1024, 1), 255, np.float32)], 2), 2.1)[:, :, :3]
    n = 512
    im = np.asarray(Image.fromarray(np.clip(o, 0, 255).astype(np.uint8)).resize((n, n), Image.LANCZOS)).astype(np.uint8)
    head = bytes([0, 0, 2]) + bytes(9) + bytes([n & 255, n >> 8, n & 255, n >> 8, 24, 0x20])
    return head + im[:, :, ::-1].tobytes() + bytes(8) + b'TRUEVISION-XFILE.\0'


if __name__ == '__main__':
    with zipfile.ZipFile(sys.argv[1]) as z:
        open('shaders/a8300_ui_bg.and', 'wb').write(backdrop(zipfile.ZipFile(io.BytesIO(z.read('textures.pak'))).read('a8300_ui_bg.and')))
    if len(sys.argv) < 3: sys.exit()
    with zipfile.ZipFile(sys.argv[1]) as z: data = z.read('gfxIphone5.pak')
    open(sys.argv[2], 'wb').write(repaint(data))
