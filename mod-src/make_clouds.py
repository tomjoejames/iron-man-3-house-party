"""Makes shaders/a8654_distort.and: a seamless 256x256 picture of clouds (red: large billows, green: other billows,
blue: fine streaks) that the final-picture shader flies through. It takes the place of a small texture that only an
effect uses which is switched off.   usage: make_clouds.py     (needs numpy)"""
import numpy as np
N = 256
rng = np.random.default_rng(3)
f = np.fft.fftfreq(N) * N
r = np.hypot(*np.meshgrid(f, f)); r[0, 0] = 1
def field(power, low, high):
    """random waves that fit the square a whole number of times, so the picture repeats without a seam"""
    a = r ** -power * (r >= low) * (r <= high); a[0, 0] = 0
    p = np.fft.ifft2(a * np.exp(2j * np.pi * rng.random((N, N)))).real
    return p / p.std()
def level(p, lo=2, hi=98):
    a, b = np.percentile(p, (lo, hi)); return np.clip((p - a) / (b - a), 0, 1)
def billows():
    lumps = 1 - np.abs(field(1.6, 2, 90)) / 2.2      # folded waves look like the round edges of cumulus
    return level(field(1.9, 1.5, 60) * .75 + lumps * .9 + field(1.3, 12, 110) * .12)
red, green, blue = billows(), billows(), level(field(.35, 8, 100), 50, 99.5)
pix = (np.dstack([blue, green, red, np.ones((N, N))]) * 255).astype(np.uint8)
head = bytes([0, 0, 2]) + bytes(9) + bytes([N & 255, N >> 8, N & 255, N >> 8, 32, 8])
open('shaders/a8654_distort.and', 'wb').write(head + pix.tobytes() + bytes(8) + b'TRUEVISION-XFILE.\0')
if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1:
        from PIL import Image
        Image.fromarray(np.tile(pix[:, :, [2, 1, 0]], (2, 2, 1))).save(sys.argv[1])
