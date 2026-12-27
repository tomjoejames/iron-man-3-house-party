#!/usr/bin/env python3
"""Makes shaders/a9005_2x16missilesmoke002.and: the trail of enemy rockets as light, thin smoke. The game's own is dark grey and
hardly see-through, so a rocket that passed close by left what looked like a hole in the ground. It has to stay in the game's
format, two compressed pictures (colour, and how solid it is) in an archive.   make_smoke.py <main.obb>   (needs numpy)"""
import io, sys, zipfile
import numpy as np

NAME = 'a9005_2x16missilesmoke002.and'
STEPS = np.array(((2, 8), (5, 17), (9, 29), (13, 42), (18, 60), (24, 80), (33, 106), (47, 183)))
LADDER = np.concatenate([STEPS, -STEPS], 1)                      # what the four codes of a pixel add to the block's grey


def blocks_of(data):
    """the grey value of every pixel: (blocks, column, row)"""
    raw = np.frombuffer(data, '>u8').astype(np.uint64)
    bit = lambda at, n: ((raw >> np.uint64(at)) & np.uint64((1 << n) - 1)).astype(int)
    five, step = bit(59, 5), bit(56, 3); step = np.where(step > 3, step - 8, step)
    differs, flip = bit(33, 1), bit(32, 1)
    one = np.where(differs, five * 255 // 31, bit(60, 4) * 17)
    two = np.where(differs, (five + step) * 255 // 31, bit(56, 4) * 17)
    out = np.zeros((len(raw), 4, 4), int)
    for x in range(4):
        for y in range(4):
            second = np.where(flip, y > 1, x > 1).astype(bool)
            code = bit(16 + x * 4 + y, 1) * 2 + bit(x * 4 + y, 1)
            table = np.where(second, bit(34, 3), bit(37, 3))
            out[:, x, y] = np.clip(np.where(second, two, one) + LADDER[table, code], 0, 255)
    return out


def pack(grey):
    """the nearest block the format can hold: two halves of 2 x 4 pixels, each with one of 16 greys and one of 8 ladders"""
    word = np.zeros(len(grey), np.uint64)
    look = np.clip(np.arange(16)[:, None, None] * 17 + LADDER[None], 0, 255).reshape(128, 4)      # grey * 8 + ladder, code
    for half in (0, 1):
        want = grey[:, half * 2:half * 2 + 2, :].reshape(len(grey), 8)
        for at in range(0, len(grey), 2048):
            w = want[at:at + 2048]
            off = np.abs(w[:, None, :, None] - look[None, :, None, :]); code = off.argmin(3)
            best = (off.min(3) ** 2).sum(2).argmin(1); code = code[np.arange(len(w)), best]
            g, t = (best // 8).astype(np.uint64), (best % 8).astype(np.uint64); add = np.zeros(len(w), np.uint64)
            for shift in (60, 52, 44): add |= g << np.uint64(shift - 4 * half)
            add |= t << np.uint64(37 - 3 * half)
            for i in range(8):
                x, y = half * 2 + i // 4, i % 4; c = code[:, i].astype(np.uint64)
                add |= (c >> np.uint64(1)) << np.uint64(16 + x * 4 + y) | (c & np.uint64(1)) << np.uint64(x * 4 + y)
            word[at:at + 2048] |= add
    return word.astype('>u8').tobytes()


old = zipfile.ZipFile(io.BytesIO(zipfile.ZipFile(io.BytesIO(zipfile.ZipFile(sys.argv[1]).read('textures.pak'))).read(NAME)))
with zipfile.ZipFile(f'shaders/{NAME}', 'w') as new:
    for i in old.infolist():
        data = old.read(i)
        if i.filename.endswith('.pvr'):
            v = blocks_of(data[52:])      # 52: the heading; then the picture in all its sizes
            v = 170 + v * .4 if i.filename.startswith('rgb') else np.minimum(v * .4, 85)
            data = data[:52] + pack(v.clip(0, 255))
        new.writestr(zipfile.ZipInfo(i.filename, i.date_time), data)
