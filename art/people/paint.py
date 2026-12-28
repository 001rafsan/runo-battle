# Dresses the people for Nilgonj: plain dark cloth, covered faces, no badge of any real country.
import os, numpy as np, cv2
import os; HOME = os.path.expanduser('~').replace('\\', '/')
R = os.environ.get('RBX', HOME + '/.runo/ref/bt/rbx/'); TO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../public/np/p/'); os.makedirs(TO, exist_ok=True)
from PIL import Image
op = lambda f, s: np.asarray(Image.open(R + f).convert('RGB').resize(s, Image.LANCZOS)).astype(np.float32)
rng = np.random.default_rng(4)


def noise(h, w, k, o=4):
    r = np.zeros((h, w), np.float32)
    for i in range(o): n = max(2, k << i); r += cv2.resize(rng.random((n, n * w // h or 1)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) * .5 ** (i + 1)
    return r / (1 - .5 ** o)


def cloth(img, col, med=9, gain=.8, base=None):
    """The folds and seams of the old picture in a new colour."""
    g = cv2.cvtColor(img.astype(np.uint8), cv2.COLOR_RGB2GRAY); s = cv2.medianBlur(g, med).astype(np.float32) if med else g.astype(np.float32); on = g > 6; m = base or np.median(s[on]); d = (g - s) * .35 + s; k = np.clip((d / m), .15, 2.2) ** gain; h, w = g.shape; dirt = .78 + .44 * noise(h, w, 5)[..., None]
    return np.clip(k[..., None] * np.array(col, np.float32) * dirt, 0, 255)


def rect(a, x0, y0, x1, y1): h, w = a.shape[:2]; return slice(int(y0 * h), int(y1 * h)), slice(int(x0 * w), int(x1 * w))


def soft(h, w, x0, y0, x1, y1, f=.012):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); x /= w; y /= h; e = lambda t: np.clip(t / f + .5, 0, 1); return (e(x - x0) * e(x1 - x) * e(y - y0) * e(y1 - y))[..., None]


def hood(img, col, eyes, keep=()):
    """A knitted hood: only a strip round the eyes stays bare."""
    h, w = img.shape[:2]; y, x = np.mgrid[0:h, 0:w].astype(np.float32); knit = (.84 + .16 * np.sin(x * 1.9) * np.sin(y * 1.1 + (np.floor(x / 3.3) % 2) * 1.6)) * (.7 + .6 * noise(h, w, 6)); g = cv2.GaussianBlur(cv2.cvtColor(img.astype(np.uint8), cv2.COLOR_RGB2GRAY), (0, 0), 16).astype(np.float32); on = g > 12; sh = np.clip(g / max(1, np.median(g[on])), .6, 1.15); c = np.array(col, np.float32) * (knit * sh)[..., None]
    x0, y0, x1, y1 = eyes; cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2; r = ((x / w - cx) / rx) ** 4 + ((y / h - cy) / ry) ** 4; m = np.clip((1.05 - r) * 5, 0, 1)[..., None]
    skin = img * m; med = np.median(img[(m[..., 0] > .9)], axis=0); tone = np.array((150, 104, 76), np.float32); s = np.clip(img / np.maximum(med, 8) * tone, 0, 255); s *= (.55 + .45 * np.clip((1 - r) * 2, 0, 1))[..., None]; out = c * (1 - m) + s * m
    for a in keep: k = soft(h, w, *a); out = out * (1 - k) + img * k
    return out


W, H = 2048, 1024; SLOT = dict(body=(0, 0, 1024, 1024), head=(1024, 0, 512, 512), helmet=(1536, 0, 512, 512), equipment=(1024, 512, 512, 512), extra=(1536, 512, 512, 512))


def page(name, parts):
    C, N = np.zeros((H, W, 3), np.float32), np.full((H, W, 3), (128, 128, 190), np.float32)
    for slot, (img, nrm, spec, rough) in parts.items():
        x, y, w, h = SLOT[slot]; C[y:y + h, x:x + w] = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA); n = op(nrm, (w, h)); s = op(spec, (w, h)).mean(-1); N[y:y + h, x:x + w, 0] = n[..., 0]; N[y:y + h, x:x + w, 1] = n[..., 1]; N[y:y + h, x:x + w, 2] = np.clip(rough - s * .75, 40, 250)
    save(name, C, N, (W, H))


def save(name, C, N, size):
    a, b = Image.fromarray(np.clip(C, 0, 255).astype(np.uint8)), Image.fromarray(np.clip(N, 0, 255).astype(np.uint8)); w, h = size
    a.save(TO + name + 'd.avif', quality=66, speed=4); b.save(TO + name + 'n.avif', quality=72, subsampling='4:4:4', speed=4); a.resize((w // 2, h // 2), Image.LANCZOS).save(TO + name + 'd_s.avif', quality=62, speed=4); b.resize((w // 4, h // 4), Image.LANCZOS).save(TO + name + 'n_s.avif', quality=70, subsampling='4:4:4', speed=4); print(name, os.path.getsize(TO + name + 'd.avif') >> 10, os.path.getsize(TO + name + 'n.avif') >> 10, 'KB'); a.save(os.environ.get('PPL', HOME + '/.runo/lab/bt/ppl/') + name + '.png')


def band(a, col, y0=.455, y1=.505):
    """A cloth band on both upper arms."""
    for x0, x1 in ((.0, .30), (.70, 1.)): m = soft(*a.shape[:2], x0, y0, x1, y1, .006); k = cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32); k = np.clip(k / max(8, np.median(k[k > 6])), .5, 1.5)[..., None]; a[:] = a * (1 - m) + np.array(col, np.float32) * k * m


S2 = (2048, 2048)
def military(name, d, p, uni, vest, scarf, face, goggles):
    b = op(f'{d}/{p}_body_color_acu.tga', S2); h, w = b.shape[:2]
    for x0, y0, x1, y1 in ((.10, .50, .25, .66), (.77, .50, .92, .66)): r = rect(b, x0, y0, x1, y1); b[r] = cv2.GaussianBlur(b[r], (0, 0), 38) # badges go
    body = cloth(b, uni, 17); v = cloth(b, vest, 7, .9); m = np.clip(soft(h, w, .30, .12, .70, .70, .02), 0, 1); body = body * (1 - m) + v * m; m = np.maximum(soft(h, w, .0, .84, .30, 1.01), soft(h, w, .70, .84, 1.01, 1.01)); body = body * (1 - m) + cloth(b, (36, 29, 24), 5) * m; m = soft(h, w, .24, .70, .76, 1.01, .02) * (1 - soft(h, w, .33, .70, .67, .93, .01)); body = body * (1 - m) + cloth(b, (34, 26, 20), 5) * m; band(body, (166, 122, 28), .565, .615)
    hd = op(f'{d}/{p}_head_color.tga', S2); keep = [(0, .60, .19, 1.01), (0, .70, .25, 1.01), (.17, .83, .365, 1.01)] + ([(.15, .66, 1.01, 1.01), (.8, .5, 1.01, .7)] if goggles else []); hd = hood(hd, scarf, face, keep); he = cloth(op(f'{d}/{p}_helmet_color_acu.tga', S2), tuple(c * .92 for c in uni), 13, .7); eq = cloth(op(f'{d}/{p}_equipment_color_acu.tga', (1024, 1024)), vest, 7, .8)
    parts = dict(body=(body, f'{d}/{p}_body_normal.tga', f'{d}/{p}_body_specular.tga', 232), head=(hd, f'{d}/{p}_head_normal.tga', f'{d}/{p}_head_specular.tga', 225), helmet=(he, f'{d}/{p}_helmet_normal.tga', f'{d}/{p}_helmet_specular.tga', 190), equipment=(eq, f'{d}/{p}_equipment_normal.tga', f'{d}/{p}_equipment_specular.tga', 215))
    if name == 'gunner': parts['extra'] = (op(f'{d}/{p}_combat_knife_color.tga', (512, 512)), f'{d}/{p}_combat_knife_normal.tga', f'{d}/{p}_combat_knife_specular.tga', 170)
    page(name, parts)


def main():
    military('rifle', 'Military_Male_04', 'sm005', (58, 55, 45), (40, 36, 29), (43, 40, 38), (.385, .25, .625, .325), False); military('gunner', 'Military_Male_01', 'sm002', (50, 45, 43), (66, 35, 28), (38, 34, 34), (.375, .225, .625, .30), True)
    d, p = 'Police_Male_01', 'm220'; b = op(f'{d}/{p}_body_color.tga', S2); h, w = b.shape[:2]
    for x0, y0, x1, y1 in ((.08, .48, .20, .57), (.79, .48, .92, .57), (.37, .355, .63, .40)): r = rect(b, x0, y0, x1, y1); b[r] = np.median(b[r].reshape(-1, 3), axis=0) * (.9 + .2 * noise(r[0].stop - r[0].start, r[1].stop - r[1].start, 4)[..., None])
    body = cloth(b, (40, 41, 47), 0, .95); m = np.maximum(soft(h, w, .0, .82, .30, 1.01), soft(h, w, .70, .82, 1.01, 1.01)); body = body * (1 - m) + cloth(b, (30, 24, 21), 5) * m; band(body, (160, 30, 26)); hd = op(f'{d}/{p}_head_color.tga', S2); r = (.12, .56, 1.01, 1.01); cap = cloth(hd, (38, 38, 43), 0, .8, base=110); hd = hood(hd, (78, 24, 21), (.375, .245, .625, .325), [(0, .60, .19, 1.01), (0, .70, .25, 1.01), (.17, .83, .365, 1.01)]); m = soft(h, w, .105, .565, 1.01, 1.01) * (1 - soft(h, w, .0, .60, .105, 1.01)) * (1 - soft(h, w, .0, .75, .19, 1.01)) * (1 - soft(h, w, .18, .84, .33, 1.01)); hd = hd * (1 - m) + cap * m
    page('chief', dict(body=(body, f'{d}/{p}_body_normal.tga', f'{d}/{p}_body_specular.tga', 220), head=(hd, f'{d}/{p}_head_normal.tga', f'{d}/{p}_head_specular.tga', 225), equipment=(op(f'{d}/{p}_equipment_color.tga', (512, 512)), f'{d}/{p}_equipment_normal.tga', f'{d}/{p}_equipment_specular.tga', 190), extra=(op(f'{d}/{p}_pistol_color.tga', (512, 512)), f'{d}/{p}_pistol_normal.tga', f'{d}/{p}_pistol_specular.tga', 130)))
    d, p = 'Male_Adult_18', 'm023'; b = op(f'{d}/{p}_body_color.tga', S2); body = cloth(b, (78, 58, 44), 0, 1.0, base=140); tr = cloth(b, (44, 42, 40), 0, .9, base=38); m = np.maximum(soft(h, w, -.01, -.01, .30, .43), soft(h, w, .70, -.01, 1.01, .43)); body = body * (1 - m) + tr * m; m = np.maximum(soft(h, w, -.01, .835, .245, 1.01), soft(h, w, .755, .835, 1.01, 1.01)); body = body * (1 - m) + cloth(b, (33, 27, 24), 5) * m; m = np.maximum(soft(h, w, .235, .73, .40, 1.01), soft(h, w, .60, .73, .765, 1.01)); body = body * (1 - m) + cloth(b, (40, 33, 28), 3, base=60) * m; band(body, (166, 122, 28)); hd = hood(op(f'{d}/{p}_head_color.tga', S2), (74, 27, 23), (.375, .245, .635, .32), [(0, .60, .19, 1.01), (0, .70, .25, 1.01), (.17, .83, .365, 1.01)])
    page('rusher', dict(body=(body, f'{d}/{p}_body_normal.tga', f'{d}/{p}_body_specular.tga', 235), head=(hd, f'{d}/{p}_head_normal.tga', f'{d}/{p}_head_specular.tga', 225)))
    # the player's own arms: both sleeves and hands from the coat, a gamcha wound round the left wrist
    d, p = 'Male_Adult_07', 'm013'; b, n, s = (op(f'{d}/{p}_body_{k}.tga', S2) for k in ('color', 'normal', 'specular')); C, N = np.zeros((1024, 1024, 3), np.float32), np.zeros((1024, 1024, 3), np.float32)
    for i, x0 in enumerate((0, 2048 - 564)):
        c = b[860:2048, x0:x0 + 564].copy(); q = n[860:2048, x0:x0 + 564]; sp = s[860:2048, x0:x0 + 564].mean(-1); hh, ww = c.shape[:2]; y, x = np.mgrid[0:hh, 0:ww].astype(np.float32); hand = np.clip((y - (815 - 0)) / 6, 0, 1)[..., None] # everything below the cuff
        slv = cloth(c, (86, 84, 62), 0, 1.1, base=62); skin = np.clip(c * np.array((.62, .55, .50), np.float32) * (.72 + .56 * noise(hh, ww, 7)[..., None]), 0, 255); cc = slv * (1 - hand) + skin * hand
        if i == 0: # which strip is the left arm is settled by the model; both are given the cloth, one in red, one plain
            pass
        t0, t1 = 505, 812; m = (np.clip((y - t0 - 14 * np.sin(x * .021)) / 5, 0, 1) * np.clip((t1 - y) / 5, 0, 1))[..., None]; u, v = x + y * .22, y - x * .10; chk = lambda t, k, w0: (np.abs(((t / k) % 1) - .5) < w0).astype(np.float32); red = np.array((150, 26, 24), np.float32); wh = np.array((205, 192, 168), np.float32); gr = np.array((26, 74, 48), np.float32); a = chk(u, 46, .17)[..., None]; e = chk(v, 46, .17)[..., None]; g1 = chk(u + 23, 46, .05)[..., None]; g2 = chk(v + 23, 46, .05)[..., None]; k = red * (1 - a * .5 - e * .5) + wh * (a * .5 + e * .5); k = k * (1 - g1 * .8) + gr * g1 * .8; k = k * (1 - g2 * .8) + gr * g2 * .8; weave = .86 + .14 * np.sin(x * 1.7) * np.sin(y * 1.7); wrap = .55 + .45 * np.clip(np.abs(((v + 20 * np.sin(x * .013)) / 78 % 1) - .02) * 6, 0, 1); f = np.clip(cv2.cvtColor(c.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32) / 62, .6, 1.3); k = k * (weave * wrap * f * (.7 + .5 * noise(hh, ww, 5)))[..., None]
        if i == 1: cc = cc * (1 - m) + k * m
        C[:, i * 512:i * 512 + 512] = cv2.resize(cc, (512, 1024), interpolation=cv2.INTER_AREA); nn = np.stack([q[..., 0], q[..., 1], np.clip(228 - sp * .6 - hand[..., 0] * 55, 60, 250)], -1); N[:, i * 512:i * 512 + 512] = cv2.resize(nn, (512, 1024), interpolation=cv2.INTER_AREA)
    save('arms', C, N, (1024, 1024))


main()
