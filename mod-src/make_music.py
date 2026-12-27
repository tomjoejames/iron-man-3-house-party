# The player's own music for ../sound: every flight opens with a song from "start with", the others follow.
# Writes music/list.txt (file, opener or not, start and end in ms without the silence, volume 0..1, title) and links the songs.
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
SOUND = os.path.abspath('../sound'); LEVEL = -17.0      # LUFS that every song is brought down to, so that shots can be heard

def songs():
    for folder, first in (('start with', 1), ('', 0)):
        d = os.path.join(SOUND, folder)
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if f.lower().endswith(('.mp3', '.m4a', '.ogg', '.flac', '.wav')) and not f.startswith('.'): yield os.path.join(d, f), first

def title(path):
    t = os.path.splitext(os.path.basename(path))[0]
    t = re.sub(r'^\d+\.\s*', '', t)                                                  # track number
    t = re.sub(r'\s*\[[^\]]*\]', '', t)                                              # [OFFICIAL]
    t = re.sub(r'\s*\([^)]*(score|soundtrack|titles)[^)]*\)', '', t, flags=re.I)     # where it is from
    return re.sub(r'^.*? - ', '', t).strip()

def measure(song):
    path, first = song
    out = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-vn', '-af', 'silencedetect=n=-45dB:d=0.4,loudnorm=print_format=json', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    length = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path], capture_output=True, text=True, check=True).stdout)
    a = [float(x) for x in re.findall(r'silence_start: (-?[\d.]+)', out)]; b = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', out)]
    start = b[0] if a and b and a[0] < 0.1 else 0
    end = a[-1] if a and (len(b) < len(a) or b[-1] > length - 0.3) and a[-1] > start + 5 else length
    loud = float(json.loads(out[out.rindex('{'):out.rindex('}') + 1])['input_i'])
    return path, first, int(start * 1000), int(end * 1000), min(1, 10 ** ((LEVEL - loud) / 20)), title(path)

os.makedirs('music', exist_ok=True)
for f in os.listdir('music'): os.remove(os.path.join('music', f))
with ThreadPoolExecutor(4) as pool: found = list(pool.map(measure, songs()))
if not found: sys.exit('no songs in ' + SOUND)
with open('music/list.txt', 'w') as out:
    for i, (path, first, start, end, gain, name) in enumerate(found):
        f = f'{i:02}{os.path.splitext(path)[1].lower()}'
        os.symlink(path, os.path.join('music', f))
        print(f, first, start, end, f'{gain:.3f}', name, sep='\t', file=out)
print(open('music/list.txt').read())
