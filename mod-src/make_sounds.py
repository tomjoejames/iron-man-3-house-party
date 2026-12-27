# The sounds of a suit exchange, put together from the game's own sounds and a few drawn ones.
# usage: make_sounds.py folder-with-the-game's-sounds     writes voice/suitup.m4a, launch.m4a, swoop.m4a, fall.m4a, party.m4a, fireworks.m4a
# The times are those of the scene in companion.c: plates come together (0.35-0.85 s), lock on from boots to helmet (0.85-2.05), light up (2.0), flash (2.35).
import subprocess, sys
import numpy as np
R = 44100; SOUNDS = sys.argv[1]; rng = np.random.default_rng(42)

def game(name, speed=1.0):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{SOUNDS}/{name}.wav', '-ac', '1', '-af', f'asetrate={int(R * speed)},aresample={R}', '-ar', str(R), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, 'f4').astype('f8')
def t(seconds): return np.arange(int(R * seconds)) / R
def band(x, low, high):
    f = np.fft.rfft(x); q = np.fft.rfftfreq(len(x), 1 / R)
    return np.fft.irfft(f * (1 / (1 + (low / np.maximum(q, 1)) ** 4)) * (1 / (1 + (q / high) ** 4)), len(x))
def noise(seconds, low, high):
    x = band(rng.standard_normal(int(R * seconds)), low, high); return x / np.abs(x).max()
def bell(seconds, middle, width): return np.exp(-((t(seconds) - middle) / width) ** 2)

def clank(pitch, weight):
    """a plate snapping into place: a short click, a few metal tones that do not fit together, and some weight below"""
    x = t(.32); out = noise(.32, 1800, 9000) * np.exp(-x * 190) * .8
    for k, part in enumerate((1, 1.51, 2.27, 2.94, 4.13, 5.4)):
        out += np.sin(2 * np.pi * pitch * part * x + k) * np.exp(-x * (26 + 9 * k)) * .34 / (1 + .45 * k)
    return out + np.sin(2 * np.pi * (62 + 70 * np.exp(-x * 38)) * x) * np.exp(-x * 24) * weight

class Track:
    def __init__(self, seconds): self.x = np.zeros((int(R * seconds), 2))
    def add(self, at, sound, loud=1.0, side=0.0):
        a = int(R * at); n = min(len(sound), len(self.x) - a)
        if n > 0:
            self.x[a:a + n, 0] += sound[:n] * loud * min(1, 1 - side); self.x[a:a + n, 1] += sound[:n] * loud * min(1, 1 + side)
    def save(self, name, loudness, fade):
        x = self.x / np.abs(self.x).max() * .9; n = int(R * fade); x[-n:] *= np.linspace(1, 0, n)[:, None] ** 1.5
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(R), '-ac', '2', '-i', '-', '-af', f'alimiter=limit=0.85:attack=1:release=60:level=false,loudnorm=I={loudness}:TP=-1.5:LRA=14,aresample={R}',
                        '-ac', '2', '-c:a', 'aac', '-b:a', '160k', f'voice/{name}.m4a'], input=x.astype('f4').tobytes(), check=True)

whoosh, build, equip, fly = game('sfx_menu_gameplay_transition_whoosh'), game('sfx_menu_build_suit'), game('sfx_menu_equip'), game('sfx_fly_start')

s = Track(3.4)
x = t(.95); s.add(0, np.sin(2 * np.pi * np.cumsum(150 * np.exp(-x * 2.1) + 34) / R) * np.minimum(1, x / .05) * np.exp(-x * 2.4), .75)      # time slows down
s.add(0, noise(.95, 250, 2600) * bell(.95, .62, .24), .55)                                                                                # the plates rush in
s.add(.62, build, 1.1, -.2); s.add(1.1, game('sfx_menu_build_suit', 1.18), .9, .25)                                                       # motors
at = .87
for k in range(9):                                                                                                                       # boots to helmet, faster and higher
    s.add(at, clank(300 * 1.09 ** k, .75 - .04 * k), .62 + .035 * k, (-.45, .45)[k % 2] * (1 - k / 9)); at += .17 - .0085 * k
s.add(1.98, equip, 1.0); s.add(2.0, clank(520, 1.1), .95)                                                                                # the helmet closes
x = t(.5); s.add(1.92, (np.sin(2 * np.pi * np.cumsum(170 + 1150 * (x / .5) ** 2.2) / R) + .5 * np.sin(2 * np.pi * np.cumsum(255 + 1725 * (x / .5) ** 2.2) / R)) * (x / .5) ** 1.3, .32)     # power
x = t(1.0); s.add(2.35, np.sin(2 * np.pi * np.cumsum(46 + 95 * np.exp(-x * 16)) / R) * np.exp(-x * 4.6), 1.15)                            # flash
s.add(2.35, noise(1.0, 500, 7000) * np.exp(-t(1.0) * 6.5), .5); s.add(2.3, whoosh[int(R * .6):], .55, .3)
s.save('suitup', -13, .5)

s = Track(2.7)                                                                                                                           # the hangar: jets warm up, then it shoots past (GO in companion.c)
x = t(1.25); s.add(0, noise(1.25, 40, 420) * (1 + .35 * np.sin(2 * np.pi * 17 * x)) * np.minimum(1, x / .12) * np.minimum(1, (1.25 - x) / .3), .5)
s.add(.84, clank(210, 1), .5); s.add(.85, fly, 1.0); s.add(.85, noise(1.2, 200, 3000) * bell(1.2, .35, .3), .6)
s.save('launch', -14, .8)

s = Track(1.6)                                                                                                                           # it races past the camera
x = t(1.5); s.add(0, noise(1.5, 160, 1500) * bell(1.5, .42, .2), .9); s.add(0, noise(1.5, 1200, 6500) * bell(1.5, .38, .11), .5)
s.add(0, np.sin(2 * np.pi * np.cumsum(118 - 46 / (1 + np.exp(-(x - .42) * 14))) / R) * bell(1.5, .45, .3), .5); s.add(.12, fly, .5)
s.save('swoop', -16, .6)

def boom(seconds, deep=1.0):
    x = t(seconds); return np.sin(2 * np.pi * np.cumsum(38 + 120 * np.exp(-x * 13)) / R) * np.exp(-x * 3.6 / deep) * 1.2 + noise(seconds, 90, 3800) * np.exp(-x * 5.5 / deep) * .9
def debris(track, at, n=11):
    for k in range(n): track.add(at + .05 + .062 * k + .03 * rng.random(), clank(260 + 520 * rng.random(), .25), .5 * .88 ** k, rng.uniform(-.7, .7))

s = Track(3.1)                                                                                                                           # an armor falls: its engines die, 1.25 s later it is gone (party.c)
x = t(1.35); tone = np.cumsum(620 * np.exp(-x * 1.5) + 14 * np.sin(2 * np.pi * 11 * x)) / R
s.add(0, clank(180, .9), .8); s.add(0, noise(.5, 300, 5000) * np.exp(-t(.5) * 9), .7)
s.add(0, (np.sin(2 * np.pi * tone) + .6 * np.sign(np.sin(2 * np.pi * tone * .5))) * np.minimum(1, (1.35 - x) / .2) * (.6 + .4 * np.sign(np.sin(2 * np.pi * 9 * x * (1 + x)))), .2)
s.add(.1, noise(1.2, 60, 700) * (1 + .6 * np.sin(2 * np.pi * 23 * t(1.2))), .4)
s.add(1.25, boom(1.8, 1.2), 1.1); debris(s, 1.25)
s.save('fall', -14, .8)

s = Track(6.9)                                                                                                                           # the House Party begins: scene() in party.c, 0.15 s late
x = t(1.9); s.add(0, np.sin(2 * np.pi * 41 * x) * np.minimum(1, x / .4) * np.minimum(1, (1.9 - x) / .5), .4)
s.add(0, noise(1.9, 40, 380) * (1 + .3 * np.sin(2 * np.pi * 15 * x)) * np.minimum(1, x / 1.2) * np.minimum(1, (1.9 - x) / .3), .45)
for i in range(5):                                                                                                                       # one after the other wakes up, one after the other leaves
    y = t(.3); s.add(.34 + .19 * i, np.sin(2 * np.pi * np.cumsum(330 + 90 * i + 500 * y) / R) * np.minimum(1, y / .02) * np.exp(-y * 9), .28, -.5 + .25 * i); s.add(.34 + .19 * i, clank(240 + 30 * i, .4), .4, -.5 + .25 * i)
    s.add(1.62 + .21 * i, fly, .7, .5 - .25 * i); s.add(1.6 + .21 * i, noise(1.1, 180, 3000) * bell(1.1, .34, .24), .5, .5 - .25 * i)
s.add(3.1, noise(3.2, 120, 1500) * np.minimum(1, t(3.2) / .5) * np.minimum(1, (3.2 - t(3.2)) / 1.4), .35)
for i in range(5): s.add(3.15 + .3 * i, noise(1.3, 200, 5200) * bell(1.3, .4, .15), .55, (-.7, .7)[i % 2])                                # they form up around him
s.save('party', -14, 1.0)

s = Track(6.0)                                                                                                                           # and ends with fireworks: farewell() in party.c, 0.1 s late
s.add(0, fly, .8); s.add(0, noise(1.5, 200, 4200) * bell(1.5, .4, .28), .7)
x = t(1.5); s.add(.1, np.sin(2 * np.pi * np.cumsum(260 + 700 * (x / 1.5) ** 2) / R) * np.minimum(1, x / .3) * np.minimum(1, (1.5 - x) / .5), .12)
for i in range(5):
    at = 1.6 + .42 * i; s.add(at, boom(1.9, 1.35), .85, (-.35, .35, -.55, .55, 0)[i]); y = t(1.3)
    s.add(at + .16, noise(1.3, 3500, 12000) * (rng.random(len(y)) > .985) * np.exp(-y * 2.4), 1.6, (.4, -.4, .6, -.6, 0)[i])               # crackling
s.save('fireworks', -14, 1.2)
