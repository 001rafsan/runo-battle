# The solver's frames laid out as a book, fire 8 by 8, blast 6 by 6, puffs 4 by 4:  python -X utf8 book.py fire|blast|puff
import sys, numpy as np
from scipy import ndimage as ND
from PIL import Image
import os; HOME = os.path.expanduser('~').replace('\\', '/')
K = sys.argv[1]; W = HOME + '/.runo/lab/bt/'; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../public/np/')
def cell(a, h, w):  # a: H W C -> h w C, antialiased
    H, Wd = a.shape[:2]; s = max(H / h, Wd / w); b = ND.gaussian_filter(a, (max(0, (H / h - 1) * .45), max(0, (Wd / w - 1) * .45), 0)); y = (np.arange(h) + .5) * H / h - .5; x = (np.arange(w) + .5) * Wd / w - .5; yy, xx = np.meshgrid(y, x, indexing='ij'); return np.stack([ND.map_coordinates(b[..., c], [yy, xx], order=1, mode='nearest') for c in range(a.shape[2])], -1)
def save(sheet, name, q, qs):
    im = Image.fromarray((np.clip(sheet, 0, 1) * 255 + .5).astype('u1')); im.save(OUT + name + '.avif', quality=q); im.resize((im.width // 2, im.height // 2), Image.LANCZOS).save(OUT + name + '_s.avif', quality=qs)
    import os; print(name, im.size, [os.path.getsize(OUT + name + s + '.avif') // 1024 for s in ('', '_s')], 'KB'); im.save(W + name + '_book.png')
if K == 'fire':
    a = np.load(W + 'fire.npy')[40:, :, 14:86]; n = 64; f = 24  # the last frames melt into the first: it burns for ever
    out = a[f:f + n].copy()
    for i in range(f): t = (i + 1) / (f + 1); out[n - f + i] = a[n + i] * np.sqrt(1 - t) + a[i] * np.sqrt(t)
    fl, de = out[..., 0], out[..., 1]; fl = fl / np.percentile(fl[fl > .004], 90); fl = np.clip(1.12 * (1 - np.exp(-fl * 1.15)), 0, 1) ** .85; de = 1 - np.exp(-de / np.percentile(de[de > .001], 90) * .9); H = fl.shape[1]; top = np.clip((np.arange(H) + 1) / (H * .20), 0, 1)[None, :, None]; fl = fl * top ** .8; de = de * top; print('flame', fl.mean(), 'smoke', de.mean(), out.shape); im = np.stack([fl, de * .8, fl * 0], -1)
elif K == 'blast':
    a = np.load(W + 'blast.npy'); I = np.linspace(1, 31, 36); a = np.stack([a[int(v)] * (1 - v % 1) + a[int(v) + 1] * (v % 1) for v in I])  # the first second is the good part; the picture itself goes on growing after that
    fl, de, dz = a[..., 0], a[..., 1], a[..., 2]; fl = np.clip(fl / np.percentile(fl[fl > .003], 97), 0, 1.1) ** .7 * .92; k = 1 / np.percentile(de[de > .002], 45); al = 1 - np.exp(-de * k * 1.6)
    # light from the upper right and from behind: thickness towards the lamp, and the front of the cloud nearer or farther
    L = np.zeros_like(al); acc = np.zeros_like(al[0]); H = al.shape[1]
    for i in range(len(al)): d = de[i] * k; s = np.zeros_like(d); g = ND.gaussian_filter(d, 1.2); [np.add(s, ND.shift(g, (j * 2.2, -j * 1.4), order=1), out=s) for j in range(1, 14)]; L[i] = np.exp(-s * .17)
    z = np.where(de > 1e-4, dz / np.maximum(de, 1e-4), .5); z = np.stack([ND.gaussian_filter(q, 1) for q in z]); gx = np.gradient(z, axis=2) * z.shape[2]; gy = np.gradient(z, axis=1) * z.shape[1]; rel = np.clip(.5 + .22 * gx - .22 * gy, 0, 1); im = np.stack([fl, al, np.clip(L * .75 + rel * .45, 0, 1)], -1)
if K in ('fire', 'blast'):
    G, C = (8, 160) if K == 'fire' else (6, 170); s = np.zeros((C * G, C * G, 3))
    for i in range(G * G): s[i // G * C:(i // G + 1) * C, i % G * C:(i % G + 1) * C] = cell(im[i], C, C)
    save(s, K, 62, 50)
else:  # sixteen puffs of real smoke, cut from the later frames of the blast, with soft edges
    a = np.load(W + 'blast.npy'); rng = np.random.default_rng(4); s = np.zeros((1024, 1024, 3)); H, Wd = a.shape[1:3]; m = 256; N = 0; fr = list(range(len(a) // 4, len(a) - 1)); yy, xx = np.mgrid[0:m, 0:m] / (m - 1) * 2 - 1; r = np.hypot(xx, yy); best = []
    for t in range(900):
        i = int(rng.choice(fr)); w = int(rng.uniform(.26, .5) * Wd); y = int(rng.integers(0, H - w)); x = int(rng.integers(0, Wd - w)); d = a[i, y:y + w, x:x + w, 1]; mu = d.mean()
        if mu < a[..., 1].max() * .03: continue
        c = d[w // 4:-w // 4, w // 4:-w // 4].mean(); e = np.concatenate([d[0], d[-1], d[:, 0], d[:, -1]]).mean(); best.append((c / (e + mu * .3) * (d.std() / mu) ** .5, i, y, x, w))
    best.sort(reverse=True); used = []
    for b in best:
        if N == 16: break
        _, i, y, x, w = b
        if any(abs(i - u[0]) < 6 and abs(y - u[1]) < w * .35 and abs(x - u[2]) < w * .35 for u in used): continue
        used.append((i, y, x)); q = cell(a[i, y:y + w, x:x + w], m, m); d = q[..., 1]; d = d / np.percentile(d, 92); n = sum(ND.zoom(rng.random((k, k)), m / k, order=3, mode='grid-wrap')[:m, :m] * g for k, g in ((7, .5), (15, .3), (31, .2))); al = np.clip((1 - np.exp(-d * 1.5)) * (.55 + .8 * n), 0, 1) * np.clip((1.0 - r) / .42 + (n - .5) * .55, 0, 1) ** 1.25; g = ND.gaussian_filter(al, 3); L = np.zeros_like(al)
        for j in range(1, 15): L += ND.shift(g, (j * 5, -j * 3), order=1)
        L = np.exp(-L * .20); s[N // 4 * m:(N // 4 + 1) * m, N % 4 * m:(N % 4 + 1) * m] = np.stack([al * .95, np.clip(L * 1.05, 0, 1), np.clip(1 - al, 0, 1) * (al > .02)], -1); N += 1
    print('puffs', N, len(best)); save(s, 'puff', 60, 50)
