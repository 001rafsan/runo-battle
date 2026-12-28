# Small modelling kit for the square: everything is collected per section and
# material layer, with world-scale texture coordinates, and written to meshes
# at the end. Local frame of a facade: x to the right as seen from outside,
# y into the building, z up.
import math, random
import numpy as np
from mathutils import Vector, Matrix

TAU = math.tau
LAYERS = ['ground', 'pave', 'moss', 'pink', 'brick', 'yellow', 'blue', 'red', 'rawbrick', 'green', 'peel', 'planks', 'tin', 'roller', 'debris', 'sack', 'concrete', 'shutter', 'metal', 'dark', 'cloth', 'glow', 'glass']
TILE = dict(ground=2.0, pave=1.6, moss=2.4, pink=2.4, brick=1.7, yellow=2.2, blue=2.2, red=2.2, rawbrick=1.5, green=1.5, peel=1.4, planks=1.7, tin=1.5, roller=1.5, debris=1.6, sack=.55, concrete=2.2, shutter=1.2, metal=1.0, dark=1.0, cloth=1.5, glass=1.0)


# Small, moving or see-through things take their light at the corners; large
# faces get a place in the light map. A chart is a plane of one drawing pen.
CORNER = {'glass', 'glow', 'cloth', 'tin', 'metal', 'dark', 'neon', 'signs', 'green', 'sack'}


class Pack:
    def __init__(self):
        self.part, self.chart = {}, {}

    def key(self, *k):
        return self.chart.setdefault(k, len(self.chart))

    def buf(self, section, layer):
        return self.part.setdefault((section, layer), dict(v=[], n=[], uv=[], f=[], w=[], c=[]))


P = Pack()


class Pen:
    """Draws into one section with a transform."""

    def __init__(self, section, m=Matrix.Identity(4), wear=.35):
        self.s, self.m, self.wear = section, m, wear

    def at(self, x=0, y=0, z=0, rz=0, rx=0, ry=0):
        return Pen(self.s, self.m @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X'), self.wear)

    def poly(self, layer, pts, uv=None, wear=None, tile=None, turn=False, shift=(0, 0), join=False, back=False):
        """A flat polygon, counter-clockwise seen from its front."""
        q = [Vector(p) for p in pts]
        n = Vector((0, 0, 0))
        for i in range(len(q)):
            a, b = q[i], q[(i + 1) % len(q)]
            n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
        if n.length < 1e-9:
            return
        n.normalize()
        t = tile or TILE.get(layer, 1)
        if uv is None:
            ax = max(range(3), key=lambda i: abs(n[i]))
            if ax == 2: uv = [(p.x / t, p.y / t) for p in q]
            elif ax == 0: uv = [(p.y / t * (1 if n.x > 0 else -1), p.z / t) for p in q]
            else: uv = [(p.x / t * (1 if n.y < 0 else -1), p.z / t) for p in q]
            if turn: uv = [(b, a) for a, b in uv]
            uv = [(a + shift[0], b + shift[1]) for a, b in uv]
        b = P.buf(self.s, layer)
        i0 = len(b['v'])
        area = sum(((q[i] - q[0]).cross(q[i + 1] - q[0])).length for i in range(1, len(q) - 1)) / 2; ax = max(range(3), key=lambda i: abs(n[i])); i1, i2 = ((1, 2), (0, 2), (0, 1))[ax]
        ch = P.key(self.s, tuple(round(v, 3) for row in self.m for v in row), tuple(round(v, 2) for v in n), round(n.dot(q[0]), 2)) if (area > .22 or join) and layer not in CORNER else -1
        nn = (self.m.to_3x3() @ n).normalized()
        for p, t2 in zip(q, uv):
            b['v'].append(tuple(self.m @ p)); b['n'].append(tuple(nn)); b['uv'].append(t2); b['w'].append(self.wear if wear is None else wear); b['c'].append((ch, p[i1], p[i2]))
        flip = self.m.determinant() < 0
        for k in range(1, len(q) - 1):
            b['f'].append((i0, i0 + k + 1, i0 + k) if flip else (i0, i0 + k, i0 + k + 1))

        if back: self.poly(layer, [p - n * .004 for p in q][::-1], uv=uv[::-1], wear=wear)

    def quad(self, layer, a, b, c, d, **k):
        self.poly(layer, (a, b, c, d), **k)

    def wall(self, layer, x0, z0, x1, z1, y=0, **k):
        """Rectangle facing outward (-y)."""
        if x1 - x0 > 1e-4 and z1 - z0 > 1e-4:
            self.poly(layer, ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)), **k)

    def box(self, layer, x0, y0, z0, x1, y1, z1, skip='', turn=False, **k):
        c = dict(
            f=((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)), b=((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)),
            l=((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)), r=((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)),
            t=((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)), u=((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)))
        for key, q in c.items():
            if key not in skip: self.poly(layer, q, turn=turn, **k)

    def beam(self, layer, a, b, w, h, skip='', **k):
        """A bar from a to b, w across and h high."""
        a, b = Vector(a), Vector(b); d = b - a; L = d.length
        if L < 1e-4: return
        d /= L; up = Vector((0, 0, 1)) if abs(d.z) < .95 else Vector((0, 1, 0)); s = d.cross(up).normalized(); u = s.cross(d)
        m = Matrix((s, d, u)).transposed().to_4x4(); m.translation = a
        Pen(self.s, self.m @ m, self.wear).box(layer, -w / 2, 0, -h / 2, w / 2, L, h / 2, skip=skip, turn=True, **k)

    def extrude(self, layer, profile, x0, x1, ends=True, **k):
        """A moulding: profile points (y, z) from bottom to top, run along x."""
        t = TILE.get(layer, 1); s = 0
        for (y0, z0), (y1, z1) in zip(profile, profile[1:]):
            L = math.hypot(y1 - y0, z1 - z0)
            self.poly(layer, ((x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)), uv=[(x0 / t, s / t), (x1 / t, s / t), (x1 / t, (s + L) / t), (x0 / t, (s + L) / t)], **k); s += L
        if ends:
            self.poly(layer, [(x0, y, z) for y, z in profile], **k); self.poly(layer, [(x1, y, z) for y, z in reversed(profile)], **k)

    def lathe(self, layer, profile, seg=16, a0=0, a1=TAU, caps=True, smooth=True, tile=None, **k):
        """Turned shape around z: profile (radius, z) from bottom to top."""
        t = tile or TILE.get(layer, 1); b = P.buf(self.s, layer); full = abs(a1 - a0 - TAU) < 1e-6; s = 0; R3 = self.m.to_3x3(); flip = self.m.determinant() < 0
        rmax = max(r for r, _ in profile)
        for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
            L = math.hypot(r1 - r0, z1 - z0)
            if L < 1e-6: continue
            nr, nz = (z1 - z0) / L, (r0 - r1) / L; i0 = len(b['v'])
            for i in range(seg + 1):
                a = a0 + (a1 - a0) * i / seg; c, si = math.cos(a), math.sin(a)
                for r, z, q in ((r0, z0, s), (r1, z1, s + L)):
                    b['v'].append(tuple(self.m @ Vector((r * c, r * si, z)))); b['n'].append(tuple((R3 @ Vector((nr * c, nr * si, nz))).normalized()))
                    b['uv'].append(((a - a0) * rmax / t, q / t)); b['w'].append(k.get('wear', self.wear)); b['c'].append((-1, 0, 0))
            for i in range(seg):
                p, q, r, w = i0 + i * 2, i0 + i * 2 + 2, i0 + i * 2 + 3, i0 + i * 2 + 1
                for f in ((p, q, r), (p, r, w)): b['f'].append((f[0], f[2], f[1]) if flip else f)
            s += L

    def tube(self, layer, pts, r, seg=6, **k):
        """A round bar along points."""
        pts = [Vector(p) for p in pts]; b = P.buf(self.s, layer); t = TILE.get(layer, 1); i0 = len(b['v']); R3 = self.m.to_3x3(); run = 0; side = None
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            if side is None: side = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((0, 1, 0))).normalized()
            side = (side - d * side.dot(d)).normalized(); up = side.cross(d)
            if i: run += (p - pts[i - 1]).length
            for j in range(seg + 1):
                a = TAU * j / seg; n = side * math.cos(a) + up * math.sin(a)
                b['v'].append(tuple(self.m @ (p + n * r))); b['n'].append(tuple((R3 @ n).normalized())); b['uv'].append((j / seg * TAU * r / t, run / t)); b['w'].append(self.wear); b['c'].append((-1, 0, 0))
        for i in range(len(pts) - 1):
            for j in range(seg):
                p, q = i0 + i * (seg + 1) + j, i0 + (i + 1) * (seg + 1) + j
                b['f'] += [(p, q + 1, p + 1), (p, q, q + 1)] if self.m.determinant() > 0 else [(p, p + 1, q + 1), (p, q + 1, q)]

    def sheet(self, layer, nx, ny, fn, uv=None, wear=None, tile=None, back=False):
        """A curved surface: fn(u, v) -> point."""
        b = P.buf(self.s, layer); t = tile or TILE.get(layer, 1); i0 = len(b['v']); g = [[Vector(fn(i / nx, j / ny)) for i in range(nx + 1)] for j in range(ny + 1)]; R3 = self.m.to_3x3()
        lu = sum((g[0][i + 1] - g[0][i]).length for i in range(nx)); lv = sum((g[j + 1][0] - g[j][0]).length for j in range(ny))
        ch = P.key('sheet', len(P.chart), self.s) if lu * lv > 1.2 and not back and layer not in CORNER else -1
        for side in ((1, -1) if back else (1,)):
            i0 = len(b['v'])
            for j in range(ny + 1):
                for i in range(nx + 1):
                    du = g[j][min(i + 1, nx)] - g[j][max(i - 1, 0)]; dv = g[min(j + 1, ny)][i] - g[max(j - 1, 0)][i]; n = du.cross(dv)
                    n = (n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))) * side
                    b['v'].append(tuple(self.m @ (g[j][i] + n * (.004 if back else 0)))); b['n'].append(tuple((R3 @ n).normalized()))
                    b['uv'].append(uv(i / nx, j / ny) if uv else (i / nx * lu / t, j / ny * lv / t)); b['w'].append(wear(i / nx, j / ny) if callable(wear) else self.wear if wear is None else wear); b['c'].append((ch, i / nx * lu, j / ny * lv))
            for j in range(ny):
                for i in range(nx):
                    p = i0 + j * (nx + 1) + i; q = p + nx + 1
                    b['f'] += [(p, p + 1, q + 1), (p, q + 1, q)] if (side > 0) != (self.m.determinant() < 0) else [(p, q + 1, p + 1), (p, q, q + 1)]


def rot(z): return Matrix.Rotation(z, 4, 'Z')


def place(x, y, z=0, r=0): return Matrix.Translation((x, y, z)) @ rot(r)


# --- noise used for both shape and wear
def h2(x, y, s=0): v = math.sin(x * 127.1 + y * 311.7 + s * 74.7) * 43758.5453; return v - math.floor(v)


def noise(x, y, s=0):
    i, j = math.floor(x), math.floor(y); f, g = x - i, y - j; f = f * f * (3 - 2 * f); g = g * g * (3 - 2 * g)
    return (h2(i, j, s) * (1 - f) + h2(i + 1, j, s) * f) * (1 - g) + (h2(i, j + 1, s) * (1 - f) + h2(i + 1, j + 1, s) * f) * g


def fbm(x, y, s=0, o=4): return sum(noise(x * 2 ** k, y * 2 ** k, s + k) * .5 ** (k + 1) for k in range(o))
