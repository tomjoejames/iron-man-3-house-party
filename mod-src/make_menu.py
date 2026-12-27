#!/usr/bin/env python3
"""Lays the game's menus out for a wide phone.   make_menu.py <main.obb> <output folder>

The menus are Flash movies drawn for a 1136 x 640 screen and stretched to the phone's shape, which made every button and
letter a quarter too wide. This makes the stage as wide as the phone and moves the parts to where they belong."""
import struct, sys, zipfile, zlib

OLD, HIGH = 1136, 640
WIDE = 1422                       # 20:9
E = (WIDE - OLD) / 2              # room gained on each side
K = WIDE / OLD
L, R, C = ('move', -E, 0), ('move', E, 0), ('move', 0, 0)
FULL = ('wide',)                  # backgrounds and touch areas fill the whole screen

M = 23                            # pages keep the same distance to the left and right edge of the screen
EVERYWHERE = {'black': FULL, 'Mask': FULL, 'hitzone': FULL, 'btnBack': ('move', M - E, -12)}
# home: a column of tiles on the right (EXTRAS and MODE come from GameButtons.java), 12 between all of them, 28 to the edges
MENU_PAGES = {
    'MainMenu': {'btnArmorShop': L, 'btnLocation': ('move', -E, -2), 'btnLeaderboard': L, 'btnOption': ('move', -E - 3, 0), 'btnMissions': ('move', -E - 13, 0),
                 'xo': L, 'btnPlay': ('move', E - 21, 0), 'highscore': ('move', E - 18, -2), 'btnCheat': R, 'btnCrossPromo': R,
                 'btnDailyBonus': ('move', E - 21, -2), 'btnTrophy': ('move', 623.5 + 75.1, 140.5 - 253)},      # it covered the suit: now under DAILY BONUS
    'SelectArmor': {'Armor_Name': ('move', -E + 26, 0), 'builtProps': ('move', -E + 18, 0), 'notBuiltProps': ('move', 0, 0), 'txtSlots': ('move', -E + 26, -12),
                    'xo': L, 'ArmorScore_Name': ('move', E - 18, 0), 'ArmorIcon': ('move', E - 34, 0),
                    'btnSkip': ('move', E - M, -12), 'btnUnlockAll': ('move', E - M, 0), 'btnPlay': ('move', E - M, -12)},
    'TopBar': {'Level': ('move', -E + 9, 0), 'btnShop': ('move', -37, 0), 'IOS': ('move', 92, 0), 'Credits': ('move', 205, 0), 'btnGameloft': R},
    'Trophy': {'btnGG': R}, 'Option': {'xo': L}, 'ScoreNum': {'btninvite': L, 'btnGG': L}, 'Iap': {'btnGet_free': R},
}
# parts of parts, by the number of the sprite they are in: how far each moves; None: away
INNER = {
    1035: {'Option_Bar1': (230.6, 0), 'BtBar': (-230, 252)},                 # Options: one panel in the middle, INFO under it
    1002: {964: None},                                                       # and no empty frame around INFO
    2098: {**{n: (-60, 0) for n in ('Armor_Name', 'ArmorScore_Name', 'Title', 'Showcase_txt', 'Showcase_icon', 'Showcase_icon_1', 'Showcase_icon_2',
                                    'Showcase_icon_3', 'Showcase_icon_4')}, 'Armor_Name_txt1': (55, 0)},     # a finished armor: its numbers beside it, not on it
    894: {'Armor_Hp': (0, -14), 'Armor_Weapons': (0, -9), 'Armor_SW': (0, -4)},     # the armor's numbers: clear of the back button
}
# another picture behind a button: glass instead of gold where it is not the main action (NO, INFO)
INSTEAD = {2217: {1249: 1128}}
FLIGHT_INSTEAD = {1533: {1200: 1541}}
FILLS = {1095: '16455c', 1735: '16455ccc'}        # title bars: shape -> colour
FLIGHT_FILLS = {945: '16455ccc'}
FLIGHT_PARTS = {1432: {1412: (114, 60)}}          # level up: REWARD in one row with the reward
FADE = 1566                       # a dead logo; make_skin.py paints a dark fade there, which goes behind the armor's numbers
BACKGROUNDS = {1091, 1269}        # pictures without a name that fill the screen

# buttons for things that no longer exist: sharing, Facebook, Google+, invitations, other Gameloft games, codes and languages
GONE = {'btnShare', 'btnShare_gg', 'Autoshareon', 'Autoshareoff', 'autoshare', 'btnLanguage', 'btnRedeem_Code', 'btnCrossPromo',
        'btnGG', 'btnGG_Login', 'btnFacebook_Login', 'btninvite', 'btnGameloft', 'btnLeaderboard', 'btnRestoreIAPPurchases',
        'Result_LB', 'shopAd', 'fakeLoading', 'no_internet'}            # results: the list of friends and what stood in for it


class Bits:
    def __init__(self, d, o):
        self.d, self.p = d, o * 8

    def u(self, n):
        v = 0
        for _ in range(n):
            v = v << 1 | (self.d[self.p >> 3] >> (7 - (self.p & 7)) & 1)
            self.p += 1
        return v

    def s(self, n):
        v = self.u(n)
        return v - (1 << n) if n and v >> (n - 1) else v

    def end(self):
        return (self.p + 7) // 8


def pack(fields):
    """(value, bits) pairs -> bytes"""
    v = n = 0
    for x, k in fields:
        v = v << k | x & ((1 << k) - 1)
        n += k
    pad = -n % 8
    return (v << pad).to_bytes((n + pad) // 8, 'big')


def width(*values):
    return max(v.bit_length() if v >= 0 else (-v - 1).bit_length() for v in values) + 1


def get_matrix(d, o):
    b = Bits(d, o)
    a = e = 65536
    c = f = 0
    if b.u(1):
        n = b.u(5); a = b.s(n); e = b.s(n)
    if b.u(1):
        n = b.u(5); c = b.s(n); f = b.s(n)
    n = b.u(5); x = b.s(n); y = b.s(n)
    return [a, c, f, e, x, y], b.end()


def put_matrix(m):
    a, c, f, e, x, y = m
    out = []
    if (a, e) != (65536, 65536):
        n = width(a, e); out += [(1, 1), (n, 5), (a, n), (e, n)]
    else:
        out.append((0, 1))
    if c or f:
        n = width(c, f); out += [(1, 1), (n, 5), (c, n), (f, n)]
    else:
        out.append((0, 1))
    n = width(x, y) if x or y else 0
    return pack(out + [(n, 5), (x, n), (y, n)])


def unpack(raw):
    return raw if raw[:1] == b'F' else b'F' + raw[1:8] + zlib.decompress(raw[8:])


def text(d, o):
    e = d.index(0, o)
    return d[o:e].decode('latin1'), e + 1


def tags(d, o, end):
    while o < end:
        h, = struct.unpack_from('<H', d, o)
        t, n, q = h >> 6, h & 63, o + 2
        long = n == 63
        if long:
            n, = struct.unpack_from('<I', d, q); q += 4
        yield t, d[q:q + n], long
        o = q + n


def tag(t, body, long):
    if long or len(body) >= 63:
        return struct.pack('<HI', t << 6 | 63, len(body)) + body
    return struct.pack('<H', t << 6 | len(body)) + body


def parts(t, b):
    """a place tag -> depth, picture or None, matrix or None and where it is, name or None"""
    f, o, g = b[0], 1, 0
    if t == 70:
        g = b[1]; o = 2
    depth, = struct.unpack_from('<H', b, o); o += 2
    if t == 70 and g & 8:
        o = text(b, o)[1]
    ident = m = name = None
    at = to = 0
    if f & 2:
        ident, = struct.unpack_from('<H', b, o); o += 2
    if f & 4:
        at = o; m, o = get_matrix(b, o); to = o
    if f & 8:
        x = Bits(b, o); add = x.u(1); mul = x.u(1); n = x.u(4); x.u((add + mul) * 4 * n); o = x.end()
    if f & 16:
        o += 2
    if f & 32:
        name, o = text(b, o)
    return depth, ident, m, at, to, name


def change(m, how, off):
    a, c, f, e, x, y = m
    if how[0] == 'wide':          # around the middle of the screen; off is where the page's own zero is
        return [round(a * K), c, round(f * K), e, round((x + off) * K - off + (how[1] * 20 if len(how) > 1 else 0)), y]
    return [a, c, f, e, x + round(how[1] * 20), y + round(how[2] * 20)]


# the cards are dark glass now (make_skin.py), so what was written on them in dark blue or black has to be light
INK = {b'000000': b'e6f7fc', b'002b58': b'e6f7fc', b'09427e': b'e6f7fc', b'174d7b': b'e6f7fc', b'004467': b'9adcef', b'003399': b'9adcef',
       b'006699': b'9adcef', b'ffff00': b'ffc44a', b'0e76ad': b'9adcef', b'0195c5': b'62cdec', b'00cc33': b'ffc44a', b'00cc00': b'ffc44a'}


def light(body):
    """a text field with its colour, and the colours named in its first text, made light"""
    b = Bits(body, 2); n = b.u(5); [b.s(n) for _ in range(4)]; q = b.end(); f1, f2 = body[q], body[q + 1]; q += 2
    if f1 & 1: q += 2
    if f2 & 0x80: q = text(body, q)[1]
    if f1 & 1 or f2 & 0x80: q += 2
    if f1 & 4:
        new = INK.get(body[q:q + 3].hex().encode())
        if new: body = body[:q] + bytes.fromhex(new.decode()) + body[q + 3:]
    for old, new in INK.items():
        body = body.replace(b'color="#' + old, b'color="#' + new)
    return body


def colours(b2, t):
    """a chosen or pressed button turned from blue to orange by adding red and taking blue away; on dark glass that is plain red.
    Gives it the gold of the other buttons instead."""
    f = b2[0]; o = 1 + (t == 70)
    if not f & 8: return b2
    o += 2
    if t == 70 and b2[1] & 8: o = text(b2, o)[1]
    if f & 2: o += 2
    if f & 4: _, o = get_matrix(b2, o)
    x = Bits(b2, o); add = x.u(1); mul = x.u(1); n = x.u(4)
    M = [x.s(n) for _ in range(4)] if mul else [256] * 4
    A = [x.s(n) for _ in range(4)] if add else [0] * 4
    end = x.end()
    if A[0] > 30 and A[2] < -30 and abs(A[0] + A[2]) < 140 and M[1] == 256:
        k = A[0] / 255; M, A = [256, 256, 256, M[3]], [round(175 * k), round(84 * k), round(-34 * k), A[3]]
    elif A[0] > 60 and abs(A[0] - A[1]) < 3 and A[2] == 0:
        A = [A[0], round(A[0] * .77), round(A[0] * .29), A[3]]
    else:
        return b2
    n = width(*M, *A)
    return b2[:o] + pack([(1, 1), (1, 1), (n, 4)] + [(v, n) for v in M + A]) + b2[end:]


def clean(d, inner={}, instead={}, fills={}):
    """Takes the dead buttons out. They stay in the file, because the menus' scripts still ask for them, but as a speck far
    outside the screen. What stood beside them moves to the middle."""
    b = Bits(d, 8); n = b.u(5); [b.s(n) for _ in range(4)]; o = b.end() + 4
    out, gone, moved = [], 0, 0
    for t, body, long in tags(d, o, len(d)):
        if t == 37: body = light(body)
        if t in (2, 22, 32) and struct.unpack_from('<H', body)[0] in fills:
            b = Bits(body, 2); n = b.u(5); [b.s(n) for _ in range(4)]; q = b.end() + 2; new = bytes.fromhex(fills[struct.unpack_from('<H', body)[0]])
            assert body[q - 2:q] == b'\1\0' and len(new) == (4 if t == 32 else 3), (t, body[:24].hex())
            body = body[:q] + new + body[q + len(new):]
        if t == 39:
            placed = [parts(t2, b2) for t2, b2, _ in tags(body, 4, len(body)) if t2 in (26, 70)]
            names = {p[5]: p for p in placed if p[5]}
            shift = {k: v and (round(v[0] * 20), round(v[1] * 20)) for k, v in inner.get(struct.unpack_from('<H', body)[0], {}).items()}
            if 'btnLanguage' in names:                                     # Options: INFO takes the place of LANGUAGE
                shift |= {'btnHelp': (0, names['btnLanguage'][2][5] - names['btnHelp'][2][5]), 966: None}      # 966: the frame around "auto share"
            if 'btnDefine2' in names and 'btnShare' in names:              # messages: the button beside SHARE
                a, c = names['btnDefine1'][2], names['btnDefine2'][2]
                shift = {'btnDefine2': (a[4] - c[4], a[5] - c[5])}
            if 'ResultBar' in names and 'Result_LB' in names:              # results: the score alone, in the middle of a narrower frame
                shift = {'ResultBar': (218 * 20, 0), 'bg': (4 * 20, 0, 0.525)}
            now, new = {}, [body[:4]]
            for t2, b2, l2 in tags(body, 4, len(body)):
                if t2 in (26, 70):
                    depth, ident, m, at, to, name = parts(t2, b2)
                    other = instead.get(struct.unpack_from('<H', body)[0], {}).get(ident)
                    b2 = colours(b2, t2)
                    if other and t2 == 26: b2 = b2[:3] + struct.pack('<H', other) + b2[5:]
                    if ident is not None:                                  # 2060: a new suit: a dark strip that ends before the edges
                        now[depth] = 'gone' if name in GONE or ident == 2060 else shift.get(name or ident, 0)
                    how = now.get(depth, 0)
                    if m and (how == 'gone' or how is None):
                        b2 = b2[:at] + put_matrix([64, 0, 0, 64, m[4] + 3000 * 20, m[5]]) + b2[to:]; gone += 1
                    elif m and how:
                        s = how[2] if len(how) > 2 else 1
                        b2 = b2[:at] + put_matrix([round(m[0] * s), m[1], round(m[2] * s), m[3], m[4] + how[0], m[5] + how[1]]) + b2[to:]; moved += 1
                new.append(tag(t2, b2, l2))
            body = b''.join(new)
        out.append(tag(t, body, long))
    body = d[8:o] + b''.join(out)
    print(gone, 'dead buttons taken out,', moved, 'moved to the middle')
    return d[:4] + struct.pack('<I', 8 + len(body)) + body


def convert(raw, pages):
    d = unpack(raw)
    b = Bits(d, 8); n = b.u(5); r = [b.s(n) for _ in range(4)]; o = b.end()
    assert r == [0, OLD * 20, 0, HIGH * 20], r
    stage = [0, WIDE * 20, 0, HIGH * 20]; n = width(*stage)
    head = pack([(n, 5)] + [(v, n) for v in stage]) + d[o:o + 4]
    all_tags = list(tags(d, o + 4, len(d)))
    page = {}                     # the sprites placed on the stage: number -> name, distance of their zero from the middle
    out = []
    for i, (t, body, long) in enumerate(all_tags):
        if t in (26, 70):
            depth, ident, m, at, to, name = parts(t, body)
            if m:
                if ident is not None:
                    page[ident] = (name, m[4] - OLD * 10, m[0] / 65536)
                body = body[:at] + put_matrix(change(m, ('move', E, 0), 0)) + body[to:]
                all_tags[i] = (t, body, long)
    moved = 0
    for t, body, long in all_tags:
        if t == 39 and struct.unpack_from('<H', body)[0] in page:
            name, off, scale = page[struct.unpack_from('<H', body)[0]]
            rules = {**EVERYWHERE, **pages.get(name, {})}
            now, new = {}, [body[:4]]
            for t2, b2, l2 in tags(body, 4, len(body)):
                if t2 in (26, 70):
                    depth, ident, m, at, to, child = parts(t2, b2)
                    if ident is not None:
                        now[depth] = rules.get(child, FULL if ident in BACKGROUNDS else C)
                    if m and now.get(depth, C) != C:
                        how = now[depth]
                        if how[0] == 'move':
                            how = ('move', how[1] / scale, how[2] / scale)
                        b2 = b2[:at] + put_matrix(change(m, how, off / scale)) + b2[to:]
                        moved += 1
                new.append(tag(t2, b2, l2))
            body = b''.join(new)
        out.append(tag(t, body, long))
    body = head + b''.join(out)
    print(len(page), 'pages,', moved, 'positions changed')
    size = struct.pack('<I', 8 + len(body))
    return d[:4] + size + body if raw[:1] == b'F' else b'C' + d[1:4] + size + zlib.compress(body, 9)


# ---- in flight, pause, results: all their pages lie in the two parts Active and Inactive
WHOLE = {294, 749, 762, 765, 803, 836, 837, 1124, 1192, 1280, 1382, 1576, 951, 759}      # shades and backgrounds of these pages
T = 14                            # the display in flight keeps this distance to the edges (round corners)
FLIGHT_PAGES = {
    'HUD': {'HP': ('move', -E + T, 4), 'distance': ('move', -E + T, 4), 'EnergyBarSW': L, 'Combo_Num': ('move', -E + T + 125, -41), 'combo_p': ('move', -E + T + 125, -41),     # beside the cards of the House Party
           
            'Ammunition_Ani': ('move', E - T, 4), 'energy': ('move', E - T, 4), 'Timing': ('move', E - T, 4), 'Energytmp': ('move', E - T, 0), 'White': FULL},
    'SkipMovie': {'btnSkip': ('move', E - T, 0)}, 'Armor_Name': {'Armor_Name_Ain': L},
    'TopBar': MENU_PAGES['TopBar'], 'Result': {'no_internet': C}, 'Iap': {'btnGet_free': R},
}
FLIGHT_INNER = {1120: {'btnPlay': ('move', E - M + 5, -16), 'btnBack': ('move', -E + M - 5, -16)}}      # results


def convert_flight(raw):
    d = unpack(raw)
    b = Bits(d, 8); n = b.u(5); r = [b.s(n) for _ in range(4)]; o = b.end()
    assert r == [0, OLD * 20, 0, HIGH * 20], r
    stage = [0, WIDE * 20, 0, HIGH * 20]; n = width(*stage)
    head = pack([(n, 5)] + [(v, n) for v in stage]) + d[o:o + 4]
    all_tags = list(tags(d, o + 4, len(d)))
    both, page, moved = set(), {}, 0
    def moves(body, rules, off, scale):
        nonlocal moved
        now, new = {}, [body[:4]]
        for t2, b2, l2 in tags(body, 4, len(body)):
            if t2 in (26, 70):
                depth, ident, m, at, to, child = parts(t2, b2)
                if ident is not None:
                    now[depth] = rules.get(child, FULL if ident in WHOLE else C)
                how = now.get(depth, C)
                if m and how != C:
                    if how[0] == 'move':
                        how = ('move', how[1] / scale, how[2] / scale)
                    b2 = b2[:at] + put_matrix(change(m, how, off / scale)) + b2[to:]; moved += 1
            new.append(tag(t2, b2, l2))
        return b''.join(new)
    for i, (t, body, long) in enumerate(all_tags):         # the stage
        if t in (26, 70):
            depth, ident, m, at, to, name = parts(t, body)
            if name in ('Active', 'Inactive'):
                both.add(ident)
            elif m:
                all_tags[i] = (t, body[:at] + put_matrix(change(m, ('move', E, 0), 0)) + body[to:], long)
    for i, (t, body, long) in enumerate(all_tags):         # what lies in the two parts
        if t == 39 and struct.unpack_from('<H', body)[0] in both:
            for t2, b2, _ in tags(body, 4, len(body)):
                if t2 in (26, 70):
                    depth, ident, m, at, to, name = parts(t2, b2)
                    if ident is not None and m:
                        page[ident] = (name, m[4] - OLD * 10, m[0] / 65536)
            all_tags[i] = (t, moves(body, dict.fromkeys((p[0] for p in page.values()), ('move', E, 0)) | {'bg': ('wide', E)}, -OLD * 10, 1), long)
    out = []
    for t, body, long in all_tags:
        if t == 39:
            i, = struct.unpack_from('<H', body)
            if i in page:
                name, off, scale = page[i]
                body = moves(body, {**EVERYWHERE, **FLIGHT_PAGES.get(name, {})}, off, scale)
            elif i in FLIGHT_INNER:
                body = moves(body, FLIGHT_INNER[i], 0, 1)
        out.append(tag(t, body, long))
    print('flight:', len(page), 'pages,', moved, 'positions changed')
    body = head + b''.join(out)
    return d[:4] + struct.pack('<I', 8 + len(body)) + body


def behind(d):
    """puts the dark fade behind the numbers on the armor page"""
    b = Bits(d, 8); n = b.u(5); [b.s(n) for _ in range(4)]; o = b.end() + 4
    out = []
    for t, body, long in tags(d, o, len(d)):
        if t == 39 and any(t2 in (26, 70) and parts(t2, b2)[5] == 'builtProps' for t2, b2, _ in tags(body, 4, len(body))):
            place = struct.pack('<BHH', 6, 36, FADE) + put_matrix([round(65536 * 480 / 72), 0, 0, round(65536 * 560 / 84), round(-471 * 20), 40 * 20])
            body = body[:4] + tag(26, place, False) + body[4:]
        out.append(tag(t, body, long))
    body = d[8:o] + b''.join(out)
    return d[:4] + struct.pack('<I', 8 + len(body)) + body


if __name__ == '__main__':
    obb, folder = sys.argv[1:]
    with zipfile.ZipFile(obb) as z:
        menu, flight = (unpack(z.read(f'Iphone5_{n}.xxx')) for n in ('MainMenu', 'HUD'))
        open(f'{folder}/MainWide', 'wb').write(clean(behind(convert(menu, MENU_PAGES)), INNER, INSTEAD, FILLS))
        open(f'{folder}/MainWideOld', 'wb').write(clean(menu, INNER, INSTEAD, FILLS))
        open(f'{folder}/HU2', 'wb').write(clean(convert_flight(flight), FLIGHT_PARTS, FLIGHT_INSTEAD, FLIGHT_FILLS))
        open(f'{folder}/HU2Old', 'wb').write(clean(flight, FLIGHT_PARTS, FLIGHT_INSTEAD, FLIGHT_FILLS))
