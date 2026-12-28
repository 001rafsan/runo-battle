# The picture behind the menu: the guard (hero.py) set into the game's own view of the burning square.
#   python -X utf8 still.py square.jpg guard.png
import sys, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as G
OUT = '../../public/np/'; bg = np.asarray(Image.open(sys.argv[1]).convert('RGB').resize((1920, 1080)), np.float32) / 255; g = np.asarray(Image.open(sys.argv[2]).convert('RGBA').resize((1920, 1080), Image.LANCZOS), np.float32) / 255; a = g[..., 3:]; f = g[..., :3]
lin = lambda x: np.clip(x, 0, 1) ** 2.2; b, f = lin(bg), lin(f)
b = np.dstack([G(b[..., c], .9) for c in range(3)])                                   # he is near, the square a little soft
f = f * np.array([1.22, 1.08, 1.02]) * 1.25 + np.array([.010, .007, .007])            # the haze and the warmth between us and him
wrap = np.dstack([G(b[..., c] * (1 - a[..., 0]), 16) for c in range(3)]); edge = np.clip(1 - G(a[..., 0], 7), 0, 1)[..., None] * a; f = f + wrap * edge * 1.1   # light creeping round his edges
x = b * (1 - a) + f * a; y, xx = np.mgrid[0:1080, 0:1920]; sh = np.exp(-(((xx - 1450) / 260) ** 2 + ((y - 1090) / 120) ** 2))[..., None]; x *= 1 - .35 * sh * (1 - a)
rng = np.random.default_rng(3); x = np.clip(x, 0, 1) ** (1 / 2.2) + rng.normal(0, .010, (1080, 1920, 1)); im = Image.fromarray((np.clip(x, 0, 1) * 255).astype('u1'))
import os; HOME = os.path.expanduser('~').replace('\\', '/')
im.save(OUT + 'hero.avif', quality=58); im.resize((1280, 720), Image.LANCZOS).save(OUT + 'hero_s.avif', quality=52); im.save(HOME + '/.runo/lab/s/hero.png')
