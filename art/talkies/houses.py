# The old town houses round the square and the picture house itself.
import math, random
from kit import *

ARC = 8


def arc(x0, x1, z, rise, n=ARC):
    """Points of an arch from the right springing to the left."""
    c, r = (x0 + x1) / 2, (x1 - x0) / 2
    return [(c + r * math.cos(math.pi * i / n), z + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]


def cell(p, layer, X0, X1, Z0, Z1, o, depth=.28, rise=0, reveal=None):
    """A piece of wall with one opening o=(x0,x1,z0,z1)."""
    x0, x1, z0, z1 = o; rl = reveal or layer
    p.wall(layer, X0, Z0, x0, Z1, join=True); p.wall(layer, x1, Z0, X1, Z1, join=True); p.wall(layer, x0, Z0, x1, z0, join=True)
    if rise > 0:
        a = arc(x0, x1, z1, rise)
        for (ax, az), (bx, bz) in zip(a, a[1:]):
            p.poly(layer, ((bx, 0, bz), (ax, 0, az), (ax, 0, Z1), (bx, 0, Z1)), join=True)
            p.poly(rl, ((ax, 0, az), (bx, 0, bz), (bx, depth, bz), (ax, depth, az)))
    else:
        p.wall(layer, x0, z1, x1, Z1, join=True); p.poly(rl, ((x1, 0, z1), (x0, 0, z1), (x0, depth, z1), (x1, depth, z1)))
    p.poly(rl, ((x0, 0, z0), (x0, depth, z0), (x0, depth, z1), (x0, 0, z1))); p.poly(rl, ((x1, 0, z0), (x1, 0, z1), (x1, depth, z1), (x1, depth, z0)))
    p.poly(rl, ((x0, 0, z0), (x1, 0, z0), (x1, depth, z0), (x0, depth, z0)))


def leaf(p, layer, w, h, t=.045):
    """One louvred shutter, hinge at x=0."""
    f = .07
    p.box(layer, 0, 0, 0, f, t, h, turn=True); p.box(layer, w - f, 0, 0, w, t, h, turn=True)
    for z in (0, h * .48, h - f): p.box(layer, f, 0, z, w - f, t, z + f, skip='lr')
    for z0, z1 in ((f, h * .48), (h * .48 + f, h - f)):
        n = max(3, int((z1 - z0) / .085)); s = (z1 - z0) / n
        for i in range(n):
            z = z0 + i * s; p.quad(layer, (f, .002, z), (w - f, .002, z), (w - f, t * .8, z + s), (f, t * .8, z + s), tile=.8, back=True)


def pane(p, x0, x1, z0, z1, y, frame, rng, lit=0, rise=0, broken=False):
    """Window frame with glass; lit windows glow."""
    layer = 'glow' if lit else 'dark'
    if lit:
        k = rng.randrange(4); u0, v0 = (k % 2) * .5 + .02, (k // 2) * .5 + .02
        p.poly(layer, ((x0, y + .06, z0), (x1, y + .06, z0), (x1, y + .06, z1 + rise), (x0, y + .06, z1 + rise)), uv=[(u0, v0), (u0 + .46, v0), (u0 + .46, v0 + .46), (u0, v0 + .46)], wear=lit)
    else: p.wall('glass' if not broken else 'dark', x0, z0, x1, z1 + rise, y=y + .06)
    f = .06; c = (x0 + x1) / 2
    p.box(frame, x0, y, z0, x0 + f, y + .06, z1, skip='b', turn=True); p.box(frame, x1 - f, y, z0, x1, y + .06, z1, skip='b', turn=True); p.box(frame, c - f / 2, y, z0, c + f / 2, y + .06, z1 + rise * .95, skip='b', turn=True)
    n = 3 if z1 - z0 > 1.4 else 2
    for i in range(n + 1): z = z0 + (z1 - z0 - f) * i / n; p.box(frame, x0 + f, y, z, x1 - f, y + .05, z + f * .8, skip='blr')


def window(p, layer, X0, X1, Z0, Z1, w, z0, h, st, rng, rise=0, kind='w'):
    c = (X0 + X1) / 2; x0, x1, z1 = c - w / 2, c + w / 2, Z0 + z0 + h; z0 += Z0
    cell(p, layer, X0, X1, Z0, Z1, (x0, x1, z0, z1), rise=rise)
    trim, sh = st['trim'], st['shutter']; r = rng.random()
    # sill and hood
    p.box(trim, x0 - .12, -.12, z0 - .1, x1 + .12, .02, z0, skip='b')
    if rise == 0: p.extrude(trim, [(0, z1 + .02), (-.06, z1 + .04), (-.08, z1 + .16), (-.16, z1 + .2), (-.16, z1 + .27), (0, z1 + .3)], x0 - .16, x1 + .16)
    else:
        a, b = arc(x0 - .13, x1 + .13, z1, rise + .13), arc(x0, x1, z1, rise)
        for (a0, a1), (b0, b1) in zip(zip(a, a[1:]), zip(b, b[1:])):
            p.poly(trim, ((b1[0], -.06, b1[1]), (b0[0], -.06, b0[1]), (a0[0], -.06, a0[1]), (a1[0], -.06, a1[1]))); p.poly(trim, ((a1[0], -.06, a1[1]), (a0[0], -.06, a0[1]), (a0[0], 0, a0[1]), (a1[0], 0, a1[1])))
        p.box(trim, c - .1, -.12, z1 + rise - .02, c + .1, 0, z1 + rise + .26, skip='b')
    if kind == 'x':
        pane(p, x0, x1, z0, z1, .2, st['frame'], rng, rise=rise, broken=True)
        for k in range(2): p.beam('planks', (x0 - .1, -.03 - k * .01, z0 + h * rng.uniform(.2, .8)), (x1 + .1, -.03 - k * .01, z0 + h * rng.uniform(.2, .8)), .025, .16)
        return
    lit = rng.uniform(.5, 1.) if r > st.get('dark', .8) else 0
    pane(p, x0, x1, z0, z1, .2, st['frame'], rng, lit=lit, rise=rise)
    hw = w / 2 - .01
    for side in (0, 1):
        q = rng.random(); ang = 0 if q < st.get('shut', .4) and not lit else rng.uniform(1.75, 2.85) if q < .92 else None
        if ang is None: continue
        m = Pen(p.s, p.m @ Matrix.Translation((x0 if side == 0 else x1, .03, z0 + .01)) @ (Matrix.Identity(4) if side == 0 else Matrix.Scale(-1, 4, (1, 0, 0))) @ Matrix.Rotation(-ang, 4, 'Z') @ Matrix.Rotation(rng.uniform(-.04, .04) if ang else 0, 4, 'Y'), p.wear)
        leaf(m, sh, hw, h - .02)


def rail(p, x0, x1, y, z, h=.95, layer='metal', step=.13):
    """Cast iron balcony railing with rings and scrolls."""
    p.box(layer, x0, y - .02, z + h - .04, x1, y + .025, z + h, turn=True); p.box(layer, x0, y - .012, z + .08, x1, y + .012, z + .105, skip='', turn=True); p.box(layer, x0, y - .01, z + h * .7, x1, y + .01, z + h * .7 + .02)
    n = max(2, round((x1 - x0) / step))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n; p.box(layer, x - .008, y - .008, z, x + .008, y + .008, z + h - .04, skip='tu')
        if i < n:
            cx = x + (x1 - x0) / n / 2; r = (x1 - x0) / n * .36; ring = [(cx + r * math.cos(TAU * k / 6), y, z + h * .84 + r * math.sin(TAU * k / 6)) for k in range(7)]
            for a, b in zip(ring, ring[1:]): p.beam(layer, a, b, .012, .012, skip='fb')


def balcony(p, x0, x1, z, st, d=.95):
    t = st['trim']
    p.extrude(t, [(0, z - .22), (-d * .55, z - .2), (-d + .06, z - .1), (-d, z - .08), (-d, z), (0, z)], x0, x1)
    for x in [x0 + .25, x1 - .25] + ([(x0 + x1) / 2] if x1 - x0 > 3 else []):
        p.extrude(t, [(0, z - .75), (-.09, z - .72), (-.12, z - .5), (-.3, z - .36), (-d * .8, z - .3), (-d * .82, z - .2), (0, z - .2)], x - .07, x + .07)
    rail(p, x0 + .03, x1 - .03, -d + .05, z); q = p.at(0, 0, 0)
    for x in (x0 + .03, x1 - .03): rail(Pen(p.s, p.m @ Matrix.Translation((x, 0, 0)) @ rot(-math.pi / 2), p.wear), 0.02, d - .06, 0, z)


def awning(p, x0, x1, z, d, layer, rng, sag=.0):
    p.sheet(layer, 8, 3, lambda u, v: (x0 + (x1 - x0) * u, -d * v, z - .55 * v - sag * math.sin(u * math.pi) * v + .02 * math.sin(u * 40)), back=True, uv=lambda u, v: (u * (x1 - x0) / 1.5, v * d / 1.5))
    for x in (x0 + .1, x1 - .1): p.tube('metal', [(x, -d + .05, z - .55), (x, 0, z - .75)], .016)


def shop(p, layer, X0, X1, Z0, Z1, st, rng, kind, sign=None):
    w = X1 - X0 - .5; x0, x1 = X0 + .25, X1 - .25; z1 = Z0 + min(2.75, Z1 - Z0 - .75)
    rise = .45 if kind == 'D' else 0
    if kind == 'D': w = min(w, 2.6); c = (X0 + X1) / 2; x0, x1 = c - w / 2, c + w / 2; z1 = Z0 + 2.6
    cell(p, layer, X0, X1, Z0, Z1, (x0, x1, Z0, z1), depth=.35, rise=rise)
    if kind == 's':
        up = rng.choice([0, 0, 0, .9]); p.wall('roller', x0, Z0 + up, x1, z1, y=.22, tile=1.6); p.box('metal', x0, .16, Z0 + up, x1, .26, Z0 + up + .07)
        if up: p.wall('dark', x0, Z0, x1, Z0 + up + .1, y=.9); p.poly('concrete', ((x0, .2, Z0 + .01), (x1, .2, Z0 + .01), (x1, .9, Z0 + .01), (x0, .9, Z0 + .01)))
    elif kind == 'p':
        n = 6; q = w / n
        for i in range(n):
            y = .16 + (i % 2) * .05; X = x0 + i * q; p.box('peel', X, y, Z0 + .04, X + q, y + .05, z1 - .02, skip='bu', turn=True)
            for z in (.35, 1.45): p.box('peel', X + .09, y - .02, Z0 + z, X + q - .09, y, Z0 + z + .9, skip='b', turn=True)
    elif kind == 'o':
        # an open front: counter, shelves, a lamp
        D = 2.4; I = Pen(p.s, p.m, .2)
        I.poly('planks', ((x0, .35, Z0 + .02), (x1, .35, Z0 + .02), (x1, D, Z0 + .02), (x0, D, Z0 + .02))); I.wall('blue', x0, Z0, x1, z1, y=D); I.poly('blue', ((x0, .35, Z0), (x0, .35, z1), (x0, D, z1), (x0, D, Z0))[::-1]); I.poly('blue', ((x1, .35, Z0), (x1, D, Z0), (x1, D, z1), (x1, .35, z1))[::-1]); I.poly('planks', ((x0, .35, z1), (x0, D, z1), (x1, D, z1), (x1, .35, z1)))
        I.box('peel', x0 + .15, .75, Z0, x1 - .7, 1.25, Z0 + .92, turn=True); I.box('planks', x0 + .1, .7, Z0 + .92, x1 - .65, 1.3, Z0 + .97)
        for z in (.5, 1.05, 1.6, 2.1):
            I.box('planks', x0 + .05, D - .35, Z0 + z, x1 - .05, D - .02, Z0 + z + .03)
            x = x0 + .12
            while x < x1 - .3:
                b = rng.uniform(.08, .2); hh = rng.uniform(.12, .36)
                if rng.random() < .72: I.box(rng.choice(['tin', 'sack', 'peel', 'red', 'yellow', 'metal']), x, D - .3, Z0 + z + .03, x + b, D - .1, Z0 + z + .03 + hh, skip='bu')
                x += b + rng.uniform(.02, .1)
    elif kind == 'D':
        I = Pen(p.s, p.m, .2)
        for k in (0, 1):
            a = x0 if k == 0 else (x0 + x1) / 2; b = (x0 + x1) / 2 if k == 0 else x1
            I.box('shutter', a + .02, .22, Z0, b - .01, .3, z1, skip='bu', turn=True)
            for z, hh in ((.25, .75), (1.15, 1.2)): I.box('shutter', a + .16, .18, Z0 + z, b - .15, .22, Z0 + z + hh, skip='b', turn=True)
        a = arc(x0, x1, z1, rise)
        for (ax, az), (bx, bz) in zip(a, a[1:]): I.poly('glow', (((x0 + x1) / 2, .26, z1), (ax, .26, az), (bx, .26, bz)), uv=[(.25, .1), (.4, .4), (.1, .4)], wear=.8)
        for i in range(1, 6): t = math.pi * i / 6; I.beam('metal', ((x0 + x1) / 2, .22, z1), ((x0 + x1) / 2 + w / 2 * math.cos(t), .22, z1 + rise * math.sin(t)), .03, .03)
        I.box('concrete', x0 - .3, -.5, Z0 - .12, x1 + .3, .3, Z0 + .02, skip='b'); p.extrude(st['trim'], [(0, z1 + rise + .12), (-.18, z1 + rise + .2), (-.3, z1 + rise + .34), (-.34, z1 + rise + .42), (0, z1 + rise + .5)], x0 - .35, x1 + .35)
        for x in (x0 - .28, x1 + .06): p.box(st['trim'], x, -.14, Z0, x + .22, 0, z1 + rise + .12, skip='b')
    if sign is not None and kind != 'D':
        z = z1 + .08; hh = min(.62, Z1 - z - .06); u0, v0, u1, v1 = sign
        q = p.at(0, 0, 0, rx=0); q.box('planks', x0 - .1, -.1, z, x1 + .1, -.02, z + hh, skip='bf')
        p.poly('signs', ((x0 - .1, -.1, z), (x1 + .1, -.1, z), (x1 + .1, -.13, z + hh), (x0 - .1, -.13, z + hh)), uv=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)])


def house(p, W, st, plan, heights, rng, signs=None, parapet=True, broken=None, depth=9, sides='lr'):
    """plan[floor] is a string with one letter for each bay."""
    n = len(plan[0]); b = W / n; Z = 0; L = st['wall']; T = st['trim']; k = 0
    for f, row in enumerate(plan):
        H = heights[f]; Z1 = Z + H; lay = st.get('base', L) if f == 0 else L; b = W / len(row)
        for i, c in enumerate(row):
            X0, X1 = i * b, (i + 1) * b
            if broken and broken(X0 + b / 2, Z + H / 2): continue
            if c == '.': p.wall(lay, X0, Z, X1, Z1)
            elif c in 'spoD':
                s = None
                if signs: s = signs[k % len(signs)]; k += 1
                shop(p, lay, X0, X1, Z, Z1, st, rng, c, s)
                if c in 'spo' and rng.random() < .55: awning(p, X0 + .15, X1 - .15, Z + min(2.75, H - .75) + (.02 if s is None else .0), rng.uniform(1.1, 1.6), rng.choice(['tin', 'cloth', 'cloth']), rng, sag=.05)
            elif c == 'v': pass
            else:
                w = min(1.15, b * .5); hh = min(1.95, H - 1.35)
                if c == 'd':
                    w = min(1.2, b * .55); window(p, lay, X0, X1, Z, Z1, w, .02, min(2.35, H - .9), st, rng, rise=.32 if st.get('arch') else 0)
                    if rng.random() > .1: balcony(p, X0 + b * .5 - w / 2 - .5, X0 + b * .5 + w / 2 + .5, Z + .02, st)
                else: window(p, lay, X0, X1, Z, Z1, w, .85, hh - (.3 if st.get('arch') else 0), st, rng, rise=w * .42 if st.get('arch') else 0, kind=c)
        if st.get('pil') and f > 0:
            for i in range(len(row) + 1):
                x = min(max(i * b, .16), W - .16)
                if broken and broken(x, Z + H / 2): continue
                p.box(T, x - .16, -.09, Z, x + .16, 0, Z1 - .1, skip='btu', turn=True); p.box(T, x - .2, -.13, Z1 - .3, x + .2, 0, Z1 - .12, skip='b'); p.box(T, x - .2, -.13, Z, x + .2, 0, Z + .16, skip='b')
        Z = Z1
        x1 = W
        if broken:
            while x1 > 0 and broken(x1 - .2, Z): x1 -= .25
        if f < len(plan) - 1: p.extrude(T, [(0, Z - .14), (-.08, Z - .12), (-.1, Z - .02), (-.2, Z + .03), (-.2, Z + .1), (0, Z + .14)], 0, x1)
    x1 = W
    if broken:
        while x1 > 0 and broken(x1 - .2, Z): x1 -= .25
    p.extrude(T, [(0, Z - .3), (-.1, Z - .26), (-.14, Z - .1), (-.34, Z + .0), (-.42, Z + .1), (-.42, Z + .2), (0, Z + .24)], 0, x1)
    if parapet:
        x = 0
        while x < x1 - .1:
            e = min(x + 2.2, x1); p.box(T, x, 0, Z + .2, min(x + .34, e), .34, Z + 1.25, turn=True); p.box(T, x - .04, -.04, Z + 1.25, min(x + .38, e), .38, Z + 1.34)
            if rng.random() > .16: p.box(L, x + .34, .08, Z + .2, e, .24, Z + .95, skip='lr'); p.box(T, x + .34, .02, Z + .95, e, .3, Z + 1.05, skip='lr')
            x = e
    p.poly('concrete', ((0, 0, Z + .2), (x1, 0, Z + .2), (W if broken else x1, depth, Z + .2), (0, depth, Z + .2)), back=bool(broken))
    if 'l' in sides: p.poly(L, ((0, 0, 0), (0, 0, Z + .2), (0, depth, Z + .2), (0, depth, 0)))
    if 'r' in sides: p.poly(L, ((W, 0, 0), (W, depth, 0), (W, depth, Z if not broken else 3.6), (W, 0, Z if not broken else 3.6)))
    if broken: ruin(p, W, st, heights, rng, broken, Z)
    return Z


def fill(p, loops, y):
    """Letter faces: outlines with holes, filled by Blender."""
    import bpy
    from mathutils.geometry import tessellate_polygon
    outer = [l['p'] for l in loops if not l['hole']]; holes = [l['p'] for l in loops if l['hole']]
    def inside(q, poly):
        x, z = q; c = False
        for (x0, z0), (x1, z1) in zip(poly, poly[1:] + poly[:1]):
            if (z0 > z) != (z1 > z) and x < (x1 - x0) * (z - z0) / (z1 - z0) + x0: c = not c
        return c
    for o in outer:
        own = [h for h in holes if inside(h[0], o)]; flat = [q for l in [o] + own for q in l]
        for t in tessellate_polygon([[Vector((x, z, 0)) for x, z in l] for l in [o] + own]):
            a, b, c = (flat[i] for i in t)
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) < 0: b, c = c, b
            p.poly('dark', [(q[0], y, q[1]) for q in (a, b, c)])


def ruin(p, W, st, heights, rng, broken, top):
    """What a fallen front shows: floors, the rooms' back walls, torn edges."""
    q = Pen(p.s, p.m, .9); z = 0; D = 4.6; cols = ['pink', 'yellow', 'blue']
    for f, H in enumerate(heights):
        x0 = 0
        while x0 < W and not broken(x0, z + H * .5): x0 += .25
        if x0 < W and f:
            # floor slab with a ragged lip, laid on joists
            n = 9; lip = [rng.uniform(.2, 1.7) * (1 if i > 1 else .2) for i in range(n + 1)]
            for i in range(n):
                a, b = x0 - .3 + (W - x0 + .3) * i / n, x0 - .3 + (W - x0 + .3) * (i + 1) / n
                q.poly('planks', ((a, lip[i], z), (b, lip[i + 1], z), (b, D, z), (a, D, z))); q.poly('rawbrick', ((a, lip[i], z - .24), (b, lip[i + 1], z - .24), (b, lip[i + 1], z), (a, lip[i], z))); q.poly('yellow', ((a, lip[i], z - .24), (a, D, z - .24), (b, D, z - .24), (b, lip[i + 1], z - .24)))
                q.beam('planks', ((a + b) / 2, lip[i] - rng.uniform(.1, .9), z - .33), ((a + b) / 2, D, z - .33), .1, .16)
        if x0 < W:
            c = cols[f % 3]; houses_cell = cell(q.at(0, D, 0), c, x0 - 1.6, W, z, z + H, ((x0 + W) / 2 - .5, (x0 + W) / 2 + .5, z, z + 2.2), depth=.2); q.wall('dark', (x0 + W) / 2 - .5, z, (x0 + W) / 2 + .5, z + 2.2, y=D + .21)
            q.poly(c, ((x0 - 1.6, .28, z), (x0 - 1.6, D, z), (x0 - 1.6, D, z + H), (x0 - 1.6, .28, z + H)))
        z += H
    # torn edges of the front: a slanting remnant with bare bricks along it
    z = 0; n = 6; b = W / n
    for f, H in enumerate(heights):
        gone = [i for i in range(n) if broken(i * b + b / 2, z + H / 2)]
        if gone:
            xe = gone[0] * b; hh = H * rng.uniform(.45, .7); ww = min(1.7, W - xe); L = st['wall']
            q.poly(L, ((xe, 0, z), (xe + ww, 0, z), (xe + ww * .55, 0, z + hh * .3), (xe + ww * .3, 0, z + hh * .75), (xe, 0, z + hh)))
            q.poly(L, ((xe, 0, z + H), (xe, 0, z + H * .8), (xe + ww * .3, 0, z + H * .9), (xe + ww * .5, 0, z + H)))
            k = 0
            while k * .088 < H:
                t = k * .088; edge = max(0, ww * (1 - t / hh) * (.75 if t > hh * .3 else 1)) if t < hh else max(0, (t - H * .8) / (H * .2) * ww * .5)
                for d in range(3): u = rng.random() * 4; q.box('rawbrick', xe + edge - rng.uniform(.2, .4), .012 + d * .1, z + t, xe + edge + rng.uniform(-.06, .16), .1 + d * .1, z + t + .083, shift=(u, u), tile=2.4)
                k += 1
        z += H
    for x, h in ((W - .15, top - 1.4), (W - .15, 0)):
        if h: q.box('rawbrick', x - .14, .0, 3.6, W, D, h * .82, skip='u'); q.box('rawbrick', x - .14, 1.6, h * .82, W, D, h, skip='u')


def cinema(p, letters, signs, rng):
    """An art deco picture house of a small town: 18 m wide."""
    A, T, B = 'pink', 'concrete', 'red'; q = p
    # side wings with rounded outer corners
    for sgn in (-1, 1):
        m = Pen(p.s, p.m @ (Matrix.Identity(4) if sgn < 0 else Matrix.Scale(-1, 4, (1, 0, 0))), .5)
        R = 1.6; H = 8.6
        m.sheet(A, 8, 1, lambda u, v: (-9 + R - R * math.cos(u * math.pi / 2), R - R * math.sin(u * math.pi / 2), v * H), uv=lambda u, v: (u * R * 1.57 / 2.4, v * H / 2.4))
        m.wall(A, -9 + R, 0, -8.05, H) if R < .9 else None
        X0, X1 = -9 + R, -5.2
        # a poster case in the wall
        cell(m, A, X0, X1, 0, H, (X0 + .15, X1 - .15, 1.15, 3.55), depth=.14)
        m.box('shutter', X0 + .05, -.07, 1.05, X1 - .05, 0, 1.15, skip='b'); m.box('shutter', X0 + .05, -.07, 3.55, X1 - .05, 0, 3.65, skip='b')
        for x in (X0 + .05, X1 - .15): m.box('shutter', x, -.07, 1.15, x + .1, 0, 3.55, skip='btu', turn=True)
        u0, v0, u1, v1 = signs['poster0' if sgn < 0 else 'poster1']
        if sgn > 0: u0, u1 = u1, u0
        m.poly('signs', ((X0 + .15, .1, 1.15), (X1 - .15, .1, 1.15), (X1 - .15, .1, 3.55), (X0 + .15, .1, 3.55)), uv=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        # three speed lines wrap the corner
        for z in (4.3, 4.62, 4.94, 7.7):
            pr = lambda u, v, z=z: (-9 + R - (R + .1) * math.cos(u * math.pi / 2), R - (R + .1) * math.sin(u * math.pi / 2), z + v * .14)
            m.sheet(T, 8, 1, pr); m.box(T, -9 + R, -.1, z, -5.2, 0, z + .14, skip='bl'); m.sheet(T, 8, 1, lambda u, v, z=z: (-9 + R - (R + .1 * (1 - v)) * math.cos(u * math.pi / 2), R - (R + .1 * (1 - v)) * math.sin(u * math.pi / 2), z + .14))
        # portholes
        for x in (-7.05, -5.95):
            ring = [(x + .42 * math.cos(TAU * k / 14), -.02, 6.35 + .42 * math.sin(TAU * k / 14)) for k in range(15)]
            m.poly('glass', [(a, -.012, c) for a, _, c in ring[:-1]]); m.tube(T, ring, .07, seg=6); m.beam('metal', (x - .4, -.03, 6.35), (x + .4, -.03, 6.35), .03, .03); m.beam('metal', (x, -.03, 5.95), (x, -.03, 6.75), .03, .03)
        m.extrude(T, [(0, H - .1), (-.18, H), (-.18, H + .2), (0, H + .24)], X0, -5.2); m.sheet(T, 8, 1, lambda u, v: (-9 + R - (R + .18) * math.cos(u * math.pi / 2), R - (R + .18) * math.sin(u * math.pi / 2), H + v * .22))
        m.poly(T, ((-9, R, H + .1), (-9 + R, 0, H + .2), (-5.2, 0, H + .2), (-5.2, 14, H + .2), (-9, 14, H + .2)))
        m.poly(A, ((-9, R, 0), (-9, R, H), (-9, 15, H), (-9, 15, 0)))
        # skirting stone
        m.sheet('concrete', 8, 1, lambda u, v: (-9 + R - (R + .06) * math.cos(u * math.pi / 2), R - (R + .06) * math.sin(u * math.pi / 2), v * .7)); m.box('concrete', -9 + R, -.06, 0, -5.2, 0, .7, skip='bl')
        # fins that climb the tower
        for i, x in enumerate((-5.2, -4.75, -4.3)):
            m.box(T, x, -.55 + i * .1, 4.4, x + .2, .1, 11.4 + i * .55, skip='bu'); m.box(B, x + .2, -.12, 4.4, x + .45, .1, 11.1 + i * .55, skip='bu')
    # the tower wall behind the letters
    p.wall(B, -3.85, 4.4, 3.85, 11.9, y=-.05); p.box(T, -4.1, -.3, 11.9, 4.1, .5, 12.4); p.box(T, -2.6, -.24, 12.4, 2.6, .5, 12.85); p.box(T, -1.2, -.2, 12.85, 1.2, .5, 13.2)
    for z in (8.95, 9.35, 9.75): p.box(T, -3.85, -.13, z, 3.85, -.04, z + .12, skip='b')
    for x in (-2.1, -.7, .7, 2.1):
        p.box('concrete', x - .42, -.12, 10.1, x + .42, -.04, 11.6, skip='b'); p.wall('glow', x - .34, 10.18, x + .34, 11.52, y=-.125, wear=.35)
        for k in range(1, 5): p.box('metal', x - .34, -.15, 10.18 + k * .268 - .012, x + .34, -.125, 10.18 + k * .268 + .012, skip='b')
        p.box('metal', x - .012, -.15, 10.18, x + .012, -.125, 11.52, skip='b')
    for s in (-1, 1): p.poly(T, ((s * 5.2, -.0, 8.6), (s * 5.2, 5, 8.6), (s * 5.2, 5, 11.4), (s * 5.2, 0, 11.4))[::s]); 
    p.poly(T, ((-5.2, 0, 11.4), (5.2, 0, 11.4), (5.2, 5, 11.4), (-5.2, 5, 11.4)))
    # steps, foyer and doors
    for i in range(4): p.box('pave', -5.6 + i * .1, -3.3 + i * .36, i * .15 - .02, 5.6 - i * .1, 1.0, (i + 1) * .15, skip='bu')
    F = .6; D = 2.6
    p.wall(A, -5.2, F, -4.9, 4.4); p.wall(A, 4.9, F, 5.2, 4.4)
    I = Pen(p.s, p.m, .15); w = 9.8 / 5
    for i in range(5):
        x = -4.9 + i * w
        p.box(T, x - .12, -.06, F, x + .12, .2, 3.7, skip='bu') if i else None
        for k in (0, 1):
            a = x + .14 + k * (w - .28) / 2; e = a + (w - .28) / 2 - .01; op = 1.2 if (i, k) in ((2, 0), (2, 1), (3, 0)) else 0
            piv = a if k == 0 else e; mm = p.m @ Matrix.Translation((piv, .12, F)) @ Matrix.Rotation(op * (1 if k == 0 else -1), 4, 'Z') @ Matrix.Translation((-piv, 0, 0)); d = Pen(p.s, mm, .2)
            for x0, x1 in ((a, a + .1), (e - .1, e)): d.box('shutter', x0, 0, .02, x1, .06, 2.5, turn=True)
            for z0, z1 in ((.02, .32), (1.0, 1.1), (2.4, 2.5)): d.box('shutter', a + .1, 0, z0, e - .1, .06, z1, skip='lr')
            d.wall('glass', a + .1, .32, e - .1, 1.0, y=.03); d.wall('glass', a + .1, 1.1, e - .1, 2.4, y=.03); d.box('metal', (a if k else e - .1) + .03, -.07, .85, (a if k else e - .1) + .07, 0, 1.35)
        p.wall('glow', x + .14, F + 2.62, x + w - .14, F + 3.05, y=.1, wear=.9)
    p.box(T, -4.9, -.06, F + 2.5, 4.9, .2, F + 2.62, skip='b'); p.box(T, -4.9, -.06, F + 3.05, 4.9, .2, 4.4, skip='b')
    I.poly('pave', ((-4.9, 0, F), (4.9, 0, F), (4.9, 6, F), (-4.9, 6, F))); I.wall('red', -4.9, F, 4.9, 4.0, y=6); I.poly('red', ((-4.9, .2, F), (-4.9, .2, 4), (-4.9, 6, 4), (-4.9, 6, F))[::-1]); I.poly('red', ((4.9, .2, F), (4.9, 6, F), (4.9, 6, 4), (4.9, .2, 4))[::-1]); I.poly('yellow', ((-4.9, .2, 4), (-4.9, 6, 4), (4.9, 6, 4), (4.9, .2, 4)))
    # ticket booth and two inside doors, a glowing notice
    I.box('shutter', -1.5, 4.2, F, 1.5, 5.8, F + 1.1, skip='u', turn=True); I.box('shutter', -1.5, 4.2, F + 2.3, 1.5, 5.8, F + 2.7, turn=True); I.wall('glow', -1.35, F + 1.1, 1.35, F + 2.3, y=4.35, wear=1.0)
    for x in (-1.5, -.05, 1.4): I.box('shutter', x, 4.2, F + 1.1, x + .1, 4.3, F + 2.3, skip='u', turn=True)
    for x in (-3.6, 3.0): I.box('green', x - .5, 5.9, F, x + .9, 6, F + 2.3, turn=True); I.wall('glow', x - .2, F + 2.4, x + .6, F + 2.65, y=5.9, wear=1.2)
    # the canopy with its lamps
    z0, z1 = 3.75, 4.4; R = .9; X = 5.9; Y = -2.9
    out = [(-X, 0)] + [(-X + R - R * math.cos(a), Y + R - R * math.sin(a)) for a in [math.pi / 2 * i / 6 for i in range(7)]] + [(X - R + R * math.sin(a), Y + R - R * math.cos(a)) for a in [math.pi / 2 * i / 6 for i in range(7)]] + [(X, 0)]
    s = 0
    for a, b in zip(out, out[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        for h0, h1, o, lay in ((z0, z0 + .08, .06, 'metal'), (z0 + .08, z1 - .1, 0, 'cloth'), (z1 - .1, z1, .08, 'metal')):
            n = Vector((b[1] - a[1], a[0] - b[0], 0)).normalized() * o
            p.poly(lay, ((a[0] + n.x, a[1] + n.y, h0), (b[0] + n.x, b[1] + n.y, h0), (b[0] + n.x, b[1] + n.y, h1), (a[0] + n.x, a[1] + n.y, h1)), uv=[(s / 1.5, h0), (s / 1.5 + L / 1.5, h0), (s / 1.5 + L / 1.5, h1), (s / 1.5, h1)] if lay == 'cloth' else None)
        s += L
    p.poly('metal', [(x, y, z1) for x, y in out]); p.poly('yellow', [(x, y, z0) for x, y in out][::-1], wear=0)
    u0, v0, u1, v1 = signs['board']; p.box('metal', -4.2, Y - .1, z0 + .05, 4.2, Y, z1 + .28, skip='b'); p.poly('signs', ((-4.1, Y - .11, z0 + .1), (4.1, Y - .11, z0 + .1), (4.1, Y - .11, z1 + .22), (-4.1, Y - .11, z1 + .22)), uv=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)], wear=2)
    bulbs = []
    for i in range(24): bulbs.append((-4.1 + i * 8.2 / 23, Y - .14, z1 + .3)); bulbs.append((-4.1 + i * 8.2 / 23, Y - .14, z0 + .04))
    for i in range(9):
        for j in range(3): bulbs.append((-4.8 + i * 1.2, Y + .55 + j * .85, z0 - .03))
    for x, y, z in bulbs: p.at(x, y, z).lathe('glow', [(.0, -.045), (.032, -.032), (.045, 0), (.032, .032), (0, .045)], seg=6, wear=3.2)
    for x in (-3.2, 3.2): p.tube('metal', [(x, Y + .4, z1), (x, -.1, 7.2)], .02)
    # lantern boxes beside the doors
    for x in (-5.05, 5.05): p.box('glow', x - .1, -.2, 1.9, x + .1, -.02, 3.2, wear=2.4); p.box('metal', x - .13, -.23, 1.82, x + .13, 0, 1.9); p.box('metal', x - .13, -.23, 3.2, x + .13, 0, 3.28)
    # letters: channel boxes with tubes along the edge
    L = p.at(0, -1.9, 0); fill(L, letters["faces"], -.32)
    for a in letters["edges"]:
        for (x0, za), (x1, zb) in zip(a, a[1:]): L.poly("metal", ((x0, -.34, za), (x1, -.34, zb), (x1, -.06, zb), (x0, -.06, za)))
    for a in letters['tubes']: Pen("neon", L.m).tube('neon', [(x, -.37, z) for x, z in a], .032, seg=5)
    # the frame that holds the letters up
    for x in [-5 + i * 1.25 for i in range(9)]: L.beam('metal', (x, -.05, 4.4), (x, -.05, 6.3), .05, .05); L.beam('metal', (x, -.05, 6.1), (x, .9, 4.4), .035, .035)
    for z in (4.95, 5.7, 6.3): L.beam('metal', (-5.1, -.04, z), (5.1, -.04, z), .045, .045)
    # roof: rail, tank, flagpole, loudspeakers
    r = Pen(p.s, p.m); 
    for x0, x1 in ((-8.6, -5.4), (5.4, 8.6)): rail(r, x0, x1, .5, 8.8, h=1.0, step=.4)
    r.at(-7, 6, 8.8).lathe('tin', [(0.01, 0), (1.1, 0), (1.12, .05), (1.12, 1.5), (.5, 1.75), (.01, 1.8)], seg=18)
    r.tube('metal', [(3.4, 2, 11.4), (3.4, 2, 17)], .045)
    return bulbs
