#!/bin/bash
# Builds ../IronMan3Revived-Mod2.apk from ../IronMan3Revived-Mod.apk.  PYTHON must have pyelftools.
set -euo pipefail
cd "$(dirname "$0")"
SDK=${ANDROID_SDK_ROOT:-$HOME/Library/Android/sdk}; BT=$SDK/build-tools/36.0.0
export JAVA_HOME=${JAVA_HOME:-/Applications/Android Studio.app/Contents/jbr/Contents/Home}
export PATH="$JAVA_HOME/bin:$PATH"
IN=../IronMan3Revived-Mod.apk; OUT=../IronMan3Revived-Mod2.apk; W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
LIB=lib/arm64-v8a/libIM3arm32.so; PORT=lib/arm64-v8a/lib_Android.so
unzip -qo "$IN" $LIB $PORT AndroidManifest.xml -d "$W"
python3 slim_data.py "$IN" "$W/main.obb" & SLIM=$!
python3 - "$W/AndroidManifest.xml" <<'P'
import sys
old, new = 'com.gameloft.android.ANMP.GloftIMHM.KeyProvider', 'com.redmemories.im3.KeysAndButtonsAfterARestart'
d = open(sys.argv[1], 'rb').read(); assert len(old) == len(new) and d.count(old.encode('utf-16le')) == 1
open(sys.argv[1], 'wb').write(d.replace(old.encode('utf-16le'), new.encode('utf-16le')))
P
mv "$W/$LIB" "$W/old.so"; "${PYTHON:-python3}" patch_lib.py "$W/old.so" "$W/$LIB"
python3 patch_graphics.py "$W/$PORT"
mkdir -p "$W/stub/com/redmemories/im3" "$W/classes" "$W/dex"
echo 'package com.redmemories.im3; final class Revived { }' > "$W/stub/com/redmemories/im3/Revived.java"
mkdir -p "$W/stub/com/gameloft/android/ANMP/GloftIMHM"; KEYS=com/gameloft/android/ANMP/GloftIMHM/KeyProvider
cat > "$W/stub/$KEYS.java" <<'J'
package com.gameloft.android.ANMP.GloftIMHM;
public class KeyProvider extends android.content.ContentProvider {
    public boolean onCreate() { return true; }
    public String getType(android.net.Uri u) { return null; }
    public android.net.Uri insert(android.net.Uri u, android.content.ContentValues v) { return null; }
    public int delete(android.net.Uri u, String s, String[] a) { return 0; }
    public int update(android.net.Uri u, android.content.ContentValues v, String s, String[] a) { return 0; }
    public android.database.Cursor query(android.net.Uri u, String[] p, String s, String[] a, String o) { return null; }
}
J
javac -nowarn -source 8 -target 8 -cp "$SDK/platforms/android-36/android.jar" -d "$W/classes" ModMenu.java Extras.java GameButtons.java MySuits.java Jukebox.java SuitCalls.java Voices.java Commentary.java WaveCounter.java HouseParty.java KeysAndButtonsAfterARestart.java "$W/stub/com/redmemories/im3/Revived.java" "$W/stub/$KEYS.java" 2>&1 | grep -v -i warning || true
rm "$W/classes/com/redmemories/im3/Revived.class"; mkdir "$W/game"; mv "$W/classes/com/gameloft" "$W/game/"
"$BT/d8" --release --min-api 21 --lib "$SDK/platforms/android-36/android.jar" --classpath "$W/game" --output "$W/dex" "$W"/classes/com/redmemories/im3/*.class
wait $SLIM
python3 - "$IN" "$W/un.apk" "$W/$LIB" "$W/dex/classes.dex" "$W/$PORT" "$W/AndroidManifest.xml" "$W/main.obb" <<'P'
import os, sys, zipfile, shutil
src, dst, lib, dex, port, manifest, data = sys.argv[1:]
new = {'lib/arm64-v8a/libIM3arm32.so': lib, 'classes3.dex': dex, 'lib/arm64-v8a/lib_Android.so': port, 'AndroidManifest.xml': manifest,
       'assets/obb/main.obb': data, 'classes2.dex': 'wrapper.dex', 'resources.arsc': 'english.arsc'}    # both made by make_wrapper.sh
with zipfile.ZipFile(src) as a, zipfile.ZipFile(dst, 'w') as b:
    for i in a.infolist():
        if i.filename.startswith('META-INF/') and i.filename.endswith(('.SF', '.RSA', '.MF')): continue
        z = zipfile.ZipInfo(i.filename, i.date_time); z.compress_type = i.compress_type; z.external_attr = i.external_attr
        z.file_size = os.path.getsize(new[i.filename]) if i.filename in new else i.file_size
        with (open(new[i.filename], 'rb') if i.filename in new else a.open(i)) as r, b.open(z, 'w', force_zip64=False) as w:
            shutil.copyfileobj(r, w, 1 << 22)
    for f in sorted(os.listdir('shaders')): b.write(f'shaders/{f}', f'assets/shaders/{f}', zipfile.ZIP_DEFLATED)    # made by make_shader.py, make_clouds.py and make_smoke.py
    b.write('fonts/hud.ttf', 'assets/fonts/hud.ttf', zipfile.ZIP_DEFLATED)    # the game's ZEKTON RG.TTF
    for f in sorted(os.listdir('ui')): b.write(f'ui/{f}', f'assets/ui/{f}')    # made by make_ui.py
    for f in sorted(os.listdir('menu')): b.write(f'menu/{f}', f'assets/menu/{f}', zipfile.ZIP_DEFLATED)    # made by make_menu.py from the game's .obb
    b.write('suits.txt', 'assets/suits/suits.txt')
    for f in sorted(os.listdir('suits')): b.write(f'suits/{f}', f'assets/suits/{f}')    # made by make_suits.py
    b.write('armors.txt', 'assets/suits/armors.txt')
    for f in sorted(os.listdir('voice')): b.write(f'voice/{f}', f'assets/voice/{f}')    # made by make_voice.py
    for f in sorted(os.listdir('music')): b.write(f'music/{f}', f'assets/music/{f}')    # made by make_music.py from ../sound
    for k in range(6): b.write(f'maps/map{k}.lvc', f'assets/maps/map{k}.lvc', zipfile.ZIP_DEFLATED)    # made by make_maps.py
P
"$BT/zipalign" -P 16 -f 4 "$W/un.apk" "$W/al.apk"
"$BT/apksigner" sign --ks ../ironman-test.keystore --ks-pass pass:android --out "$OUT" "$W/al.apk"
rm -f "$OUT.idsig"
"$BT/apksigner" verify --print-certs "$OUT" | head -3; ls -l "$OUT"
