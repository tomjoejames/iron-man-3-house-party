#!/usr/bin/env python3
"""Copies the game's data file without what it can never open on a phone like this.   slim_data.py <in.apk> <out.obb>

Left out: the half-size pictures and shapes (only for a few tablets of 2012), the screens and letters drawn for iPads, old
iPhones and other screen shapes, and every language but English with the fonts only those need (wqyzh.ttf stays: some English lines are drawn with it).
Changed: the maps a run starts in get the same free ways as those made by make_maps.py, and make_skin.py repaints the menus."""
import io, re, sys, zipfile, shutil
from make_maps import make_way
from make_skin import repaint

GONE = re.compile(r'''(textures_low|meshes_low|armor_textures_low|NApng_low)\.pak
  |gfx(Ipad|Iphone4|Android160|Android170)(_low)?\.pak|gfxIphone5_low\.pak
  |(Ipad|Iphone4|Android160|Android170)_\w+\.xxx
  |config_(ip|new|win)\w*\.xml
  |(NanumGothic|RodinNTLGPro-DB|PalatinoSansArabic-Regular)\.ttf''', re.X)


def english(data):
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as a, zipfile.ZipFile(out, 'w') as b:
        for i in a.infolist():
            if i.filename == 'text.EN.lang':
                z = zipfile.ZipInfo(i.filename, i.date_time); z.compress_type = i.compress_type
                b.writestr(z, a.read(i))
        assert b.namelist() == ['text.EN.lang']
    return out.getvalue()


def levels(data):
    out = io.BytesIO(); done = 0
    with zipfile.ZipFile(io.BytesIO(data)) as a, zipfile.ZipFile(out, 'w') as b:
        for i in a.infolist():
            z = zipfile.ZipInfo(i.filename, i.date_time); z.compress_type = i.compress_type; z.external_attr = i.external_attr; z.create_system = i.create_system
            d = bytearray(a.read(i)); m = re.fullmatch(r'aerial_level_(\w+)\.lvc', i.filename)
            if m: make_way(m[1], d); done += 1
            b.writestr(z, bytes(d))
    assert done == 6
    return out.getvalue()


src, dst = sys.argv[1:]
with zipfile.ZipFile(src) as apk, zipfile.ZipFile(apk.open('assets/obb/main.obb')) as a, zipfile.ZipFile(dst, 'w') as b:
    left = kept = 0
    for i in a.infolist():
        if GONE.fullmatch(i.filename):
            left += i.file_size
            continue
        z = zipfile.ZipInfo(i.filename, i.date_time); z.external_attr = i.external_attr; z.create_system = i.create_system
        z.file_size = i.file_size
        if i.filename == 'text.pak':
            b.writestr(z, english(a.read(i)))
        elif i.filename == 'gfxIphone5.pak':
            b.writestr(z, repaint(a.read(i)))
        elif i.filename == 'levels.pak':
            b.writestr(z, levels(a.read(i)))
        else:
            with a.open(i) as r, b.open(z, 'w') as w:
                shutil.copyfileobj(r, w, 1 << 22)
        kept += i.file_size
    print(f'data file: {kept / 1e6:.0f} MB kept, {left / 1e6:.0f} MB left out')
