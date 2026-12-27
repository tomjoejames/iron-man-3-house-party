#!/bin/bash
# Makes wrapper.dex: the revival's start-up code (classes2.dex) without its logo on the home page, its name on the first
# "Preparing game files" screen and its update notice, whose downloads do not fit this version.  Needs apktool.
# Also makes english.arsc: the Android messages (Play services, installer) in English only.
set -euo pipefail
cd "$(dirname "$0")"; OUT=$PWD/wrapper.dex; IN=$PWD/../IronMan3Revived-Mod.apk; W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
cd "$W"; unzip -qo "$IN" classes2.dex AndroidManifest.xml; mv classes2.dex classes.dex; zip -q x.apk classes.dex AndroidManifest.xml
apktool d -q -f -r x.apk -o d
python3 - d/smali/com/redmemories/im3 <<'P'
import re, sys
def edit(name, old, new, count=1):
    p = f'{sys.argv[1]}/{name}.smali'; t = open(p).read(); t, n = re.subn(old, new, t, flags=re.S); assert n == count, (name, old, n); open(p, 'w').write(t)
EMPTY = r'\1\n    .registers 4\n\n    return-void\n.end method'
edit('Signature', r'(\.method protected onDraw\(Landroid/graphics/Canvas;\)V).*?\.end method', EMPTY)
edit('UpdateCheck', r'(\.method static show\(Landroid/app/Activity;\)V).*?\.end method', EMPTY)
edit('SetupActivity', 'IRON MAN 3 REVIVED', 'IRON MAN 3')
edit('SetupActivity', '"by RedMemories"', '""')
P
apktool b -q d -o y.apk; unzip -qo y.apk classes.dex; cp classes.dex "$OUT"; ls -l "$OUT"
cd "$(dirname "$OUT")"; AAPT=${ANDROID_SDK_ROOT:-$HOME/Library/Android/sdk}/build-tools/36.0.0/aapt2
python3 - "$IN" "$W/small.apk" <<'P'
import sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as a, zipfile.ZipFile(sys.argv[2], 'w') as b:
    for i in a.infolist():
        if not i.filename.startswith(('assets/', 'lib/')): b.writestr(i, a.read(i))
P
"$AAPT" optimize -c en,en-rGB,en-rIN -o "$W/english.apk" "$W/small.apk"; unzip -p "$W/english.apk" resources.arsc > english.arsc; ls -l english.arsc
