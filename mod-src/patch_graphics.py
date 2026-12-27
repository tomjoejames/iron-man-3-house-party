"""Turns off the heaviest screen effects that the port forces on, so phones keep a steady frame rate.
usage: patch_graphics.py lib_Android.so      (edited in place; the settings are text inside the library)"""
import sys
CHANGES = {
    'Shader_UseBokeh': ('1', '0'),            # depth of field blur
    'Shader_UseBokehRange': ('1', '0'),
    'Shader_UseGodRay': ('1', '0'),
    'Shader_UseDistorsion': ('1', '0'),
    'Shader_ParticleDistorsion': ('1', '0'),
    'Scene_useReflection': ('1', '0'),        # draws the scene a second time
    # Scene_useRefraction stays on: without it the river in China is drawn black
    'Scene_scaleSize': ('0', '2'),            # 3D at 75% size, unless "Full sharpness" is on in the mod menu
}
d = bytearray(open(sys.argv[1], 'rb').read())
for name, (old, new) in CHANGES.items():
    text = f'<string name="{name}" value="{old}"/>'.encode()
    assert d.count(text) == 1, name
    i = d.index(text)
    d[i:i+len(text)] = text.replace(f'"{old}"/'.encode(), f'"{new}"/'.encode())
# the shop said FREE in Italian
old, new = b'"display_price":"GRATIS"', b'"display_price":"FREE"  '
assert d.count(old) >= 1 and len(old) == len(new)
d = d.replace(old, new)
open(sys.argv[1], 'wb').write(d)
