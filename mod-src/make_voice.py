# Everything Tony ("Chris") and JARVIS ("Daniel") say, cut out of recordings made with ElevenLabs. The first two, voice_source/tony.mp3 and
# jarvis.mp3 with their words in tony.txt and jarvis.txt, are the suit calls. jarvis_down.mp3 and jarvis_send.mp3 name every
# suit in the order of armors.txt ("... is down, sir.", "Sending ..."). The others belong to dialogue.txt; where each line is: cuts.txt.
# usage: make_voice.py folder-with-the-game's-sounds     writes voice/*.m4a
# Another recording of the same script works too: one line after the other with a pause of about half a second between them.
import os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
SOUNDS = sys.argv[1]
suits = [l.split('\t')[0] for l in open('armors.txt') if l.strip()]                     # in the order of the script
TONY = [f'call{n}' for n in suits]
DOWN, SEND = [f'down{n}' for n in suits], [f'send{n}' for n in suits]      # for the House Party, in the same order
JARVIS = [f'in{n}' for n in suits] + ['done0', 'done1', 'done2', 'done3', 'space', 'back']
TWO = {'space', 'back'}           # lines of two sentences
# Close to the ear and above everything else: no rumble, no echo, an even loudness, clear consonants, and as loud as it can be
CLEAR = 'highpass=f=120:p=2,equalizer=f=260:t=q:w=1:g=-2.5,acompressor=threshold=-26dB:ratio=5:attack=3:release=70:makeup=2,equalizer=f=3000:t=q:w=0.9:g=4,equalizer=f=7500:t=q:w=1:g=2'
HELMET = 'highpass=f=200:p=2,lowpass=f=7500,acompressor=threshold=-26dB:ratio=5:attack=3:release=70:makeup=2,equalizer=f=2400:t=q:w=0.9:g=3'
LOUD = -11                        # LUFS; the game's own voices are at about -16
LIMIT = ',alimiter=limit=0.79:attack=2:release=40:level=false'

def ffmpeg(*a): return subprocess.run(['ffmpeg', '-hide_banner', *a], capture_output=True, text=True, check=True).stderr
def loudness(file, cut, filters):
    return float(re.findall(r'I:\s+(-?[0-9.]+) LUFS', ffmpeg(*cut, '-i', file, '-af', filters + ',apad=pad_dur=1,ebur128', '-f', 'null', '-'))[-1])

def pieces(file, names):
    """[name, from, to]: the longest pauses are those between two sentences"""
    out = ffmpeg('-i', file, '-af', 'silencedetect=n=-38dB:d=0.12', '-f', 'null', '-')
    quiet = [(float(a), float(b)) for a, b in re.findall(r'silence_start: ([0-9.]+).*?silence_end: ([0-9.]+)', out, re.S)]
    length = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file], capture_output=True, text=True).stdout)
    start = quiet[0][1] if quiet[0][0] < .05 else 0
    inner = [q for q in quiet if q[0] > .05 and q[1] < length - .05]
    n = len(names) + sum(x in TWO for x in names)
    gaps = sorted(sorted(inner, key=lambda q: q[0] - q[1])[:n - 1]); shorter = sorted(b - a for a, b in inner if (a, b) not in gaps)
    assert len(gaps) == n - 1 and (not shorter or shorter[-1] < min(b - a for a, b in gaps) - .08), f'{file}: the pauses do not fit the script'
    end = [q[0] for q in quiet if q[1] > length - .05]
    edges = [start] + [x for g in gaps for x in g] + [end[0] if end else length]
    said = list(zip(edges[::2], edges[1::2])); result = []
    for x in names:
        a, b = said.pop(0)
        if x in TWO: b = said.pop(0)[1]
        result.append((file, x, max(0, a - .03), min(length, b + .09)))
    return result

def make(item):
    file, name, a, b = item
    cut = ('-ss', f'{a:.3f}', '-t', f'{b - a:.3f}'); f = HELMET if name.startswith('call') else CLEAR
    f += f',afade=t=in:d=0.015,afade=t=out:st={b - a - .06:.3f}:d=0.06'
    for _ in range(2):            # the limiter takes a little away, so measure again
        f += f',volume={LOUD - loudness(file, cut, f + LIMIT):.2f}dB'
    ffmpeg('-v', 'error', '-y', *cut, '-i', file, '-af', f + LIMIT + ',aresample=44100', '-ac', '1', '-c:a', 'aac', '-b:a', '128k', f'voice/{name}.m4a')
    return name, round(b - a, 2)

def trimmed(file, name, a, b):
    """without the silence around it"""
    out = ffmpeg('-ss', f'{a:.3f}', '-t', f'{b - a:.3f}', '-i', file, '-af', 'silencedetect=n=-40dB:d=0.04', '-f', 'null', '-')
    quiet = [(float(x), float(y)) for x, y in re.findall(r'silence_start: ([0-9.-]+).*?silence_end: ([0-9.]+)', out, re.S)]
    first = next((y for x, y in quiet if x < .03), 0); last = next((x for x, y in quiet if y > b - a - .03), b - a)
    return file, name, max(0, a + first - .03), min(b, a + last + .09)

MARK = {'Three': 3, 'Thirty-Nine': 39}
def shown(text): return re.sub(r'Mark (Thirty-Nine|Three)', lambda m: f'Mark {MARK[m.group(1)]}', text)

os.makedirs('voice', exist_ok=True)
for f in os.listdir('voice'): os.remove('voice/' + f)
captions, cuts = {}, []
for file, names in (('tony', TONY), ('jarvis', JARVIS)):
    for name, words in zip(names, open(f'voice_source/{file}.txt').read().splitlines()): captions[name] = words
for l in open('armors.txt'):
    if l.strip():
        n, _, _, spoken = l.rstrip('\n').split('\t'); captions[f'down{n}'] = f'{spoken[0].upper()}{spoken[1:]} is down, sir.'; captions[f'send{n}'] = f'Sending {spoken}.'
for l in open('voice_source/cuts.txt'):
    if l[0] != '#':
        file, name, a, b, words = l.rstrip('\n').split('\t'); cuts.append((f'voice_source/{file}.mp3', name, float(a), float(b))); captions[name] = shown(words)
with ThreadPoolExecutor(8) as pool:
    print(*pool.map(make, pieces('voice_source/tony.mp3', TONY) + pieces('voice_source/jarvis.mp3', JARVIS) + pieces('voice_source/jarvis_down.mp3', DOWN) + pieces('voice_source/jarvis_send.mp3', SEND) + list(pool.map(lambda c: trimmed(*c), cuts))))
# for Voices.java: every clip with who says it and its caption, then the conversations: an occasion and its clips
said_by = {name: 'T' for name in TONY} | {name: 'J' for name in JARVIS + DOWN + SEND} | {name: 'T' if 'tony' in file else 'J' for file, name, _, _ in cuts}
clip = {(said_by[n], w): n for n, w in captions.items()}
with open('voice/captions.txt', 'w') as out:
    for name, words in captions.items(): out.write(f'{name}\t{said_by[name]}\t{words}\n')
with open('voice/dialogue.txt', 'w') as out:
    for l in open('dialogue.txt'):
        if l[0] != '#' and l.strip():
            occasion, talk = l.rstrip('\n').split('\t')
            out.write('\t'.join([occasion] + [clip[p[0], shown(p[3:])] for p in talk.split(' / ')]) + '\n')
subprocess.run([sys.executable, 'make_sounds.py', SOUNDS], check=True)
print(len(os.listdir('voice')), 'sounds')
