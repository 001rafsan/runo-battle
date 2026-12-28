# People, movements and weapons in one file for the web:  python pack.py
import os, json, gzip, numpy as np
from PIL import Image
import os; HOME = os.path.expanduser('~').replace('\\', '/')
IN = os.environ.get('PPL', HOME + '/.runo/lab/bt/ppl/'); TO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../public/np/'); M = HOME + '/.runo/ref/bt/m/'
B = ['Pelvis', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head'] + [f'{s} {n}' for s in 'LR' for n in ('Clavicle', 'UpperArm', 'Forearm', 'Hand', 'Thigh', 'Calf', 'Foot', 'Toe0')]; FING = [f'{s} Finger{i}{j}' for s in 'LR' for i in range(5) for j in ('', '1', '2')]; ALL = B + FING
W, H = 2048, 1024; SLOT = dict(body=(0, 0, 1024, 1024), head=(1024, 0, 512, 512), helmet=(1536, 0, 512, 512), equipment=(1024, 512, 512, 512), extra=(1536, 512, 512, 512)); blob, head = [], dict(bones=B, part={}, clip={}, who={}); size = 0
yup = lambda a: np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1)


def put(a):
    """Append an array; returns [type, offset, count]."""
    global size
    pad = -size % 4; blob.append(b'\0' * pad); size += pad; at = size; b = a.tobytes(); blob.append(b); size += len(b); return [a.dtype.str[1:], at, a.size]


def rot(axis, ang):
    x, y, z = axis; c, s = np.cos(ang), np.sin(ang); K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) * c + s * K + (1 - c) * np.outer(axis, axis)


unit = lambda v: v / (np.linalg.norm(v) + 1e-9)
def grip(b, curl):
    """Matrices (rotation, offset) that close the fingers; curl per finger as three angles."""
    J = {n: b[ALL.index(n)] for n in ALL}; out = {}
    for s in 'LR':
        d = unit(J[f'{s} Finger2'] - J[f'{s} Hand']); sp = unit(J[f'{s} Finger4'] - J[f'{s} Finger1']); n = unit(np.cross(d, sp)) * (1 if s == 'R' else -1)
        for i in range(5):
            R, T = np.eye(3), np.zeros(3); ch = [f'{s} Finger{i}{j}' for j in ('', '1', '2')]
            for k, c in enumerate(ch):
                f = unit((J[ch[k + 1]] if k < 2 else J[c] * 2 - J[ch[1]]) - J[c]); ax = unit(np.cross(f, n)) if i else unit(np.cross(f, unit(n * .5 + sp * .9 * (1))))
                q = rot(ax, np.radians(curl[s][i][k])); p = J[c]; T = R @ (p - q @ p) + T; R = R @ q; out[c] = (R, T)
    return out


CURL = dict(R=[(18, 22, 25), (22, 38, 25), (52, 62, 38), (58, 64, 38), (60, 62, 38)], L=[(10, 15, 10), (34, 40, 24), (36, 42, 26), (38, 42, 26), (40, 40, 26)])
def mesh(v, n, uv, w, f, bones):
    top = np.argsort(-w, 1)[:, :4]; ww = np.take_along_axis(w, top, 1); ww /= ww.sum(1, keepdims=True) + 1e-9; q = np.round(ww * 255).astype(int); q[:, 0] += 255 - q.sum(1); return dict(p=put(np.round(np.concatenate([yup(v), np.zeros((len(v), 1))], 1) * 8192).astype(np.int16)), n=put(np.round(np.concatenate([yup(n), np.zeros((len(n), 1))], 1) * 127).astype(np.int8)), u=put(np.round(np.clip(uv, 0, 1) * 65535).astype(np.uint16)), bi=put(top.astype(np.uint8)), bw=put(q.astype(np.uint8)), i=put(f.astype(np.uint16).ravel()), nv=len(v))


for who in ('rifle', 'gunner', 'chief', 'rusher'):
    z = np.load(IN + who + '.npz'); mats = json.load(open(IN + who + '.json')); b = z['bones']; g = grip(b, CURL); r = dict(rest=np.round(yup(b[:len(B)]), 4).tolist(), parent=z['parent'][:len(B)].tolist(), lod=[])
    for L in (0, 1):
        v, n, u, m, w, f = (z[f'{k}{L}'].copy() for k in 'vnumwf'); keep = np.ones(len(v), bool)
        v2, n2 = v * 0, n * 0; rest = w[:, :len(B)].sum(1); v2 += v * rest[:, None]; n2 += n * rest[:, None]
        for k, c in enumerate(FING): R, T = g[c]; a = w[:, len(B) + k][:, None]; v2 += (v @ R.T + T) * a; n2 += (n @ R.T) * a
        n2 /= np.linalg.norm(n2, axis=1, keepdims=True) + 1e-9; wb = w[:, :len(B)].copy()
        for k, c in enumerate(FING): wb[:, B.index(c[0] + ' Hand')] += w[:, len(B) + k]
        uv = u.copy()
        for i, mt in enumerate(mats):
            s = next((q for q in ('body', 'head', 'helmet', 'equipment') if q in mt), 'extra'); x, y, ww, hh = SLOT[s]; q = m == i; uv[q, 0] = (x + np.clip(u[q, 0], 0, 1) * ww) / W; uv[q, 1] = 1 - (y + (1 - np.clip(u[q, 1], 0, 1)) * hh) / H
        r['lod'].append(mesh(v2, n2, uv, wb, f, B))
    head['who'][who] = r
# the player's own arms keep their fingers
z = np.load(IN + 'hero.npz'); b = z['bones']; AB = [f'{s} {n}' for s in 'LR' for n in ('UpperArm', 'Forearm', 'Hand', *(f'Finger{i}{j}' for i in range(5) for j in ('', '1', '2')))]; idx = [ALL.index(n) for n in AB]; w = z['aw'][:, idx]; w /= w.sum(1, keepdims=True) + 1e-9; u = z['au'].copy(); lf = z['av'][:, 0] > 0; px = np.where(lf, u[:, 0] * 2048 - (2048 - 564), u[:, 0] * 2048); uv = np.stack([np.clip(px, 3, 561) / 564 * .5 + np.where(lf, .5, 0), 1 - np.clip(((1 - u[:, 1]) * 2048 - 860) / 1188, .004, .996)], 1); fl = lf[z['af'][:, 0]]
par = [AB.index(ALL[p]) if p >= 0 and ALL[p] in AB else -1 for p in z['parent'][idx]]; head['arms'] = dict(bones=AB, parent=par, rest=np.round(yup(b[idx]), 4).tolist(), mesh=mesh(z['av'], z['an'], uv, w, np.concatenate([z['af'][fl], z['af'][~fl]]), AB), left=int(fl.sum() * 3))
c = np.load(IN + 'clips.npz')
for k in ('idle', 'look', 'walk', 'stroll', 'run', 'sprint', 'limp', 'crouch'):
    q, p, dt = c[k + '_q'], c[k + '_p'], float(c[k + '_dt']); q = np.concatenate([q[..., :1], yup(q[..., 1:])], -1)
    for t in range(1, len(q)): s = np.sign((q[t] * q[t - 1]).sum(-1, keepdims=True)); q[t] *= np.where(s == 0, 1, s)
    p = yup(p); n = len(p) - 1; v = (p[-1] - p[0]) / (n * dt); sp = float(np.hypot(v[0], v[2])) if abs(v[2]) > .3 else 0.; p = p - np.outer(np.arange(n + 1) * dt, (v[0], 0, v[2])); p[:, [0, 2]] -= p[:, [0, 2]].mean(0); head['clip'][k] = dict(n=n, dt=dt, speed=round(sp, 3), q=put(np.round(q[:n] * 32767).astype(np.int16)), p=put(np.round(p[:n] * 8192).astype(np.int16)))
z = np.load(IN + 'arms.npz'); SL = dict(machete=0, pistol=1, grenade=2, ammo=3, med=4)
for k in ('gun', 'bolta', 'boltb', 'trig', 'round', 'npcgun', 'machete', 'pistol', 'grenade', 'ammo', 'med'):
    v, n, u, f = (z[f'{k}_{q}'] for q in 'vnuf'); u = u.copy()
    if k == 'boltb': q = (v[:, 0] < v[:, 0].min() + .008) & (n[:, 0] < -.3); u[q] = (.905, .115) # a plain knob, without its maker's sign
    if k in SL: i = SL[k]; u = u % 1.00001; u = np.stack([(i % 4 * 512 + 2 + np.clip(u[:, 0], 0, 1) * 508) / 2048, 1 - (i // 4 * 512 + 2 + (1 - np.clip(u[:, 1], 0, 1)) * 508) / 1024], 1)
    head['part'][k] = dict(p=put(np.round(np.concatenate([yup(v), np.zeros((len(v), 1))], 1) * 16384).astype(np.int16)), n=put(np.round(np.concatenate([yup(n), np.zeros((len(n), 1))], 1) * 127).astype(np.int8)), u=put(np.round(np.clip(u, 0, 1) * 65535).astype(np.uint16)), i=put(f.astype(np.uint16).ravel()), nv=len(v), o=np.round(yup(z[k + '_o']), 4).tolist())
h = json.dumps(head, separators=(',', ':')).encode(); h += b' ' * (-(len(h) + 4) % 4); raw = len(h).to_bytes(4, 'little') + h + b''.join(blob); open(TO + 'people.bin', 'wb').write(gzip.compress(raw, 9)); print('people.bin', len(raw) >> 10, os.path.getsize(TO + 'people.bin') >> 10, 'KB')
# weapon pictures
import glob
def tex(f, s):
    g = lambda *k: next(p for q in k for p in sorted(glob.glob(M + f'{f}/textures/*{q}*'))); op = lambda p: np.asarray(Image.open(p).convert('RGB').resize((s, s), Image.LANCZOS)).astype(np.float32); return op(g('_diff')), op(g('_nor_gl')), op(g('_arm', '_rough')), sorted(os.path.basename(x) for x in glob.glob(M + f'{f}/textures/*'))
def save(n, C, N, half=2):
    a, b = Image.fromarray(C.clip(0, 255).astype(np.uint8)), Image.fromarray(N.clip(0, 255).astype(np.uint8)); a.save(TO + f'p/{n}d.avif', quality=70, speed=4); b.save(TO + f'p/{n}n.avif', quality=74, subsampling='4:4:4', speed=4); a.resize((a.width // half, a.height // half), Image.LANCZOS).save(TO + f'p/{n}d_s.avif', quality=66, speed=4); b.resize((a.width // half, a.height // half), Image.LANCZOS).save(TO + f'p/{n}n_s.avif', quality=70, subsampling='4:4:4', speed=4); print(n, os.path.getsize(TO + f'p/{n}d.avif') >> 10, os.path.getsize(TO + f'p/{n}n.avif') >> 10)
G = 'bolt_action_rifle_7_62'; f = sorted(os.path.basename(x) for x in glob.glob(M + G + '/textures/*')); print(f); E = lambda q: next(M + G + '/textures/' + x for x in f if q in x and 'acces' not in x); op = lambda p, s=2048: np.asarray(Image.open(p).convert('RGB').resize((s, s), Image.LANCZOS)).astype(np.float32)
D, N = op(E('_diff')), op(E('_nor_gl')); rgh = [x for x in f if 'acces' not in x and ('rough' in x or 'arm' in x or 'metal' in x)]; print(rgh); A = op(M + G + '/textures/' + rgh[0]); import cv2
q = np.zeros((2048, 2048), np.uint8); q[1370:1530, 1630:1850] = 255; g = D.mean(-1); dark = (g < cv2.GaussianBlur(g, (0, 0), 22) - 16).astype(np.uint8) * 255; dark = cv2.dilate(cv2.bitwise_and(dark, q), np.ones((7, 7), np.uint8)); D = cv2.inpaint(D.astype(np.uint8), dark, 7, cv2.INPAINT_TELEA).astype(np.float32) # initials burnt into the stock go
# stamped words, numbers and signs are ground away: the rifle belongs to nobody
for x0, y0, x1, y1 in ((1150, 488, 1240, 527), (1105, 925, 1270, 1040), (270, 912, 368, 942), (325, 998, 388, 1040), (135, 1064, 200, 1124), (85, 1098, 150, 1132), (759, 1025, 795, 1064), (1078, 90, 1132, 110), (1012, 1134, 1078, 1152), (166, 768, 204, 806), (338, 688, 364, 716), (500, 1046, 522, 1066), (1300, 1236, 1344, 1284), (1278, 144, 1300, 162)):
    x0, y0, x1, y1 = (round(v * 2048 / 1400) for v in (x0, y0, x1, y1)); w = np.zeros((2048, 2048), np.float32); w[y0 + 4:y1 - 4, x0 + 4:x1 - 4] = 1; w = cv2.GaussianBlur(w, (0, 0), 2.5)[..., None]; N[..., :2] = N[..., :2] * (1 - w) + 128 * w
rm = lambda r, m: np.where(m > 110, 128 + r * .498, r * .498); N[..., 2] = rm(A[..., 1], A[..., 2]); save('gun', D, N)
if os.path.exists(TO + 'p/gunm.avif'): os.remove(TO + 'p/gunm.avif')
C, N = np.zeros((1024, 2048, 3), np.float32), np.full((1024, 2048, 3), (128, 128, 170), np.float32)
for n, i in (('machete', 0), ('service_pistol', 1), ('stick_grenade', 2), ('ammo_box', 3), ('medical_box', 4)):
    a, b, r, nm = tex(n, 512); y, x = i // 4 * 512, i % 4 * 512
    if n == 'medical_box': red = (a[..., 0] > 1.35 * a[..., 1]) & (a[..., 0] > 70); a[red] = a[red][:, [2, 0, 1]] * (.55, .75, .6) # the red cross is a protected sign: a green one instead
    if n == 'service_pistol': blue = a[..., 2] > 1.4 * a[..., 0]; a[blue] = a[blue].mean(-1, keepdims=True) * .55
    C[y:y + 512, x:x + 512] = a; b = b.copy(); b[..., 2] = np.where(r[..., 2] > 110, 128 + r[..., 1] * .498, r[..., 1] * .498); N[y:y + 512, x:x + 512] = b
save('bits', C, N); Image.fromarray(C.astype(np.uint8)).save(IN + 'bits.png')
