"""Reads the compressed pictures of the game."""
import struct
from PIL import Image


def etc1(b, w, h):
    T = ((2, 8), (5, 17), (9, 29), (13, 42), (18, 60), (24, 80), (33, 106), (47, 183))
    out = bytearray(w*h*3); at = 0
    for y in range(0, h, 4):
        for x in range(0, w, 4):
            hi, lo = struct.unpack('>II', b[at:at+8]); at += 8
            if hi & 2:
                c = [hi >> 27 & 31, hi >> 19 & 31, hi >> 11 & 31]
                e = [v + ((hi >> s & 7) ^ 4) - 4 for v, s in zip(c, (24, 16, 8))]
                base = [[v << 3 | v >> 2 for v in q] for q in (c, e)]
            else:
                base = [[(hi >> s & 15)*17 for s in q] for q in ((28, 20, 12), (24, 16, 8))]
            table = (T[hi >> 5 & 7], T[hi >> 2 & 7])
            for i in range(16):
                px, py = i >> 2, i & 3
                half = (py if hi & 1 else px) >> 1
                m = table[half][lo >> i & 1]
                if lo >> (i + 16) & 1: m = -m
                o = ((y + py)*w + x + px)*3
                out[o:o+3] = bytes(max(0, min(255, v + m)) for v in base[half])
    return bytes(out)
