# Loose things of the square: made here, or taken from Poly Haven (CC0).
import math, random
from kit import *


def bag(p, L, W, H, rng):
    s = rng.random() * 9
    def f(u, v):
        a = TAU * u; b = math.pi * (v - .5); c = math.copysign(abs(math.cos(b)) ** .55, math.cos(b)); q = lambda t, e=.6: math.copysign(abs(t) ** e, t)
        x = q(math.cos(a), .5) * c * L / 2; y = q(math.sin(a), .62) * c * W / 2; z = q(math.sin(b), .75) * H / 2
        k = 1 + .09 * (fbm(u * 5 + s, v * 4 + s) - .5); return (x * k, y * k, z * k - .05 * H * (x / (L / 2)) ** 2)
    p.sheet('sack', 12, 6, f, uv=lambda u, v: (u * 1.6 + s, v * .62))


def bagwall(p, L, rows, rng, thick=2):
    """A breastwork of filled sacks along local x, centred."""
    for r in range(rows):
        n = max(1, round((L - r * .16) / .54)); off = .27 if r % 2 else 0
        for t in range(thick if r < rows - 1 else 1):
            for i in range(n):
                x = (i - (n - 1) / 2) * .54 + off * (1 if t else -1) * .5
                bag(p.at(x + rng.uniform(-.02, .02), (t - (thick - 1) / 2) * .33 + rng.uniform(-.02, .02), .1 + r * .175, rz=rng.uniform(-.09, .09), ry=rng.uniform(-.05, .05)), .6, .38, .22, rng)


def bricks(p, nx, ny, nz, rng, loose=.12):
    """A neat stack that has lost some of its top."""
    a, b, c = .24, .115, .072
    for k in range(nz):
        for j in range(ny):
            for i in range(nx):
                if k > nz - 3 and rng.random() < .3 + .3 * (k - nz + 2): continue
                if 0 < i < nx - 1 and 0 < j < ny - 1 and k < nz - 3: continue
                q = p.at((i - (nx - 1) / 2) * (a + .004), (j - (ny - 1) / 2) * (b + .004), k * (c + .003), rz=rng.uniform(-.02, .02)); u = rng.random() * 5
                q.box('rawbrick', -a / 2, -b / 2, 0, a / 2, b / 2, c, skip='u', shift=(u, u * 1.7), tile=2.4)


def scatter_bricks(p, n, R, rng, z=lambda x, y: 0):
    for _ in range(n):
        r, t = R * math.sqrt(rng.random()), rng.random() * TAU; x, y = r * math.cos(t), r * math.sin(t); u = rng.random() * 5
        p.at(x, y, z(x, y) + .01, rz=rng.random() * TAU, rx=rng.uniform(-.35, .35), ry=rng.uniform(-.3, .3)).box('rawbrick', -.12, -.058, -.02, .12, .058, .055, shift=(u, u * 1.7), tile=2.4)


def wheel(p, R, hub=.05, spokes=20, rim=.022, wide=.03, layer='metal'):
    """Axle along local y."""
    ring = lambda r: [(r * math.cos(TAU * i / 20), 0, r * math.sin(TAU * i / 20)) for i in range(21)]
    p.tube('dark', ring(R), rim, seg=6); p.tube(layer, ring(R - rim * 1.3), rim * .5, seg=4)
    for i in range(spokes): a = TAU * i / spokes; p.beam(layer, (0, wide * (1 if i % 2 else -1), 0), (math.cos(a) * (R - rim), 0, math.sin(a) * (R - rim)), .006, .006, skip='fb')
    p.at(0, 0, 0, rx=math.pi / 2).lathe(layer, [(.02, -.07), (hub, -.05), (hub, .05), (.02, .07)], seg=8)


def rickshaw(p, rng):
    """A three wheeled cycle rickshaw with a painted hood; x is forward."""
    for y in (-.46, .46): wheel(p.at(-.55, y, .34), .34)
    wheel(p.at(1.12, 0, .34), .34)
    p.tube('metal', [(-.55, -.5, .34), (-.55, .5, .34)], .018)
    p.tube('metal', [(.95, 0, 1.0), (1.0, 0, .85), (1.12, -.05, .34)], .018); p.tube('metal', [(1.0, 0, .85), (1.12, .05, .34)], .018); p.tube('metal', [(.98, 0, .82), (.35, 0, .3), (-.5, 0, .36)], .02); p.tube('metal', [(.98, 0, .9), (.28, 0, .86), (.35, 0, .3)], .018)
    p.tube('metal', [(.72, -.27, 1.02), (.92, -.2, 1.08), (.95, 0, 1.04), (.92, .2, 1.08), (.72, .27, 1.02)], .014); p.box('dark', .1, -.08, .92, .38, .08, .98); p.tube('metal', [(.28, 0, .86), (.25, 0, .93)], .014)
    B = 'red'
    p.box('peel', -.95, -.42, .52, -.12, .42, .6); p.box('red', -.92, -.4, .6, -.3, .4, .82); p.box('blue', -.9, -.39, .82, -.32, .39, .93); p.box(B, -.98, -.44, .6, -.9, .44, 1.32); p.box('blue', -.9, -.38, .95, -.84, .38, 1.3)
    for s in (-1, 1): p.box('yellow', -.95, s * .42 - .02, .5, -.12, s * .42 + .02, 1.0, tile=.6); p.tube('metal', [(-.12, s * .43, 1.0), (-.5, s * .44, 1.05), (-.95, s * .44, 1.04)], .015)
    p.box('peel', -.12, -.36, .4, .22, .36, .44); p.box('yellow', -1.0, -.4, .3, -.98, .4, .62, tile=.7)
    # the folded hood: ribs with cloth between
    def hood(u, v):
        a = math.radians(8 + 118 * v); r = .92; w = math.sin(u * math.pi); sag = .035 * math.sin(v * math.pi * 4) ** 2
        return (-.9 + math.cos(a) * r * (.35 + .65 * w ** .5) * .95, -.47 + .94 * u, 1.02 + math.sin(a) * (r - sag) * (.12 + .88 * w ** .42) * .98)
    p.sheet('cloth', 12, 14, hood, back=True, uv=lambda u, v: (u * 1.2, v * 1.4))


def handcart(p, rng):
    """A flat two wheeled cart (thela)."""
    for s in (-1, 1): wheel(p.at(0, s * .62, .5), .5, hub=.09, spokes=12, rim=.035, wide=.04, layer='planks'); p.beam('planks', (-1.3, s * .45, .62), (1.5, s * .36, .62), .08, .08)
    for i in range(12): x = -1.25 + i * .2; p.box('planks', x, -.55, .66, x + .18, .55, .695, turn=True, shift=(rng.random(), 0))
    p.beam('planks', (1.5, -.42, .62), (1.5, .42, .62), .06, .06); p.tube('metal', [(0, -.66, .5), (0, .66, .5)], .025)


def stall(p, rng, sign=None):
    """A tea stall on legs under a tin roof; the front is -y."""
    for x in (-1.05, 1.05):
        for y in (-.6, .6): p.beam('planks', (x, y, 0), (x, y, 2.25 - (.25 if y < 0 else 0)), .08, .08)
    p.box('peel', -1.1, -.62, .75, 1.1, .62, .82); p.box('green', -1.08, -.6, .12, 1.08, -.55, .75, skip='tu', turn=True); p.box('green', -1.08, .55, .12, 1.08, .6, 2.1, turn=True)
    for s in (-1, 1): p.box('green', s * 1.08 - .025, -.55, .12, s * 1.08 + .025, .55, .75, turn=True)
    p.sheet('tin', 12, 2, lambda u, v: (-1.35 + 2.7 * u, -1.15 + 2.0 * v, 1.98 + .42 * v + .012 * math.sin(u * 90)), back=True)
    for z in (1.2, 1.6): p.box('planks', -1.05, .25, z, 1.05, .54, z + .03)
    for z in (.82, 1.23, 1.63):
        x = -1.0
        while x < .95:
            w = rng.uniform(.06, .13); r = rng.random()
            if r < .7: p.at(x + w / 2, .4 if z > 1 else rng.uniform(-.3, .1), z).lathe(rng.choice(['tin', 'metal', 'red', 'yellow', 'glass']), [(.001, 0), (w * .5, 0), (w * .5, w * 1.5), (w * .3, w * 1.9), (.001, w * 1.9)], seg=8)
            x += w + rng.uniform(.03, .16)
    p.at(.6, -.2, .82).lathe('metal', [(.001, 0), (.12, 0), (.15, .08), (.13, .2), (.05, .24), (.001, .27)], seg=12); p.tube('metal', [(.72, -.2, .9), (.84, -.2, .98), (.86, -.2, 1.05)], .016)
    if sign: u0, v0, u1, v1 = sign; p.poly('signs', ((-1.1, -1.17, 1.72), (1.1, -1.17, 1.72), (1.1, -1.19, 2.02), (-1.1, -1.19, 2.02)), uv=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)])


def fountain(p, rng):
    """A water lily in stone, dry since the fire began."""
    p.lathe('concrete', [(1.75, 0), (1.8, .08), (1.72, .14), (1.7, .46), (1.82, .52), (1.82, .62), (1.5, .62), (1.46, .5), (1.44, .3)], seg=28); p.lathe('glass', [(1.45, .36), (.01, .36)], seg=28)
    p.lathe('concrete', [(.42, .3), (.36, .5), (.24, .62), (.2, 1.05), (.3, 1.2), (.75, 1.34), (.82, 1.42), (.7, 1.42), (.2, 1.36), (.001, 1.36)], seg=20)
    for ring, (n, r, h, t) in enumerate(((9, .52, .34, .95), (8, .36, .46, .6), (6, .2, .5, .25))):
        for i in range(n):
            a = TAU * (i + ring * .5) / n
            p.at(0, 0, 1.4, rz=a).sheet('moss' if ring else 'pink', 4, 5, lambda u, v, r=r, h=h, t=t: ((.08 + r * v * t ** .3 + .05 * math.sin(v * 3)) * 1.0, (u - .5) * .3 * math.sin(math.pi * (v * .86 + .1)), h * v ** 1.2 + .1 * (2 * u - 1) ** 2), back=True)


def bonfire(p, rng):
    for i in range(11):
        a = TAU * i / 11 + rng.uniform(-.2, .2); r = rng.uniform(.55, .85)
        p.beam('planks', (math.cos(a) * r, math.sin(a) * r, .02), (math.cos(a + 2.6) * .16, math.sin(a + 2.6) * .16, rng.uniform(.5, .85)), .09, .07)
    for i in range(6): a = rng.random() * TAU; p.beam('peel', (math.cos(a) * .9, math.sin(a) * .9, .05), (math.cos(a + 2) * .8, math.sin(a + 2) * .8, .1), .11, .05)


def flags(p, a, b, n, rng, sag=.9, lamps=None):
    """A line with paper flags or bulbs from a to b."""
    a, b = Vector(a), Vector(b); f = lambda t: a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t)))
    p.tube('dark', [f(i / 14) for i in range(15)], .008, seg=3); d = (b - a).normalized()
    for i in range(1, n):
        q = f(i / n)
        if lamps is not None:
            lamps.append(tuple(q - Vector((0, 0, .09)))); p.at(q.x, q.y, q.z - .09).lathe('glow', [(.001, -.05), (.035, -.03), (.04, .01), (.02, .05)], seg=6, wear=2.6)
        elif rng.random() > .18:
            w = d * .14; t = rng.uniform(-.1, .1); c = rng.choice(['red', 'yellow', 'green', 'blue', 'cloth'])
            for s in (1, -1): p.poly(c, [tuple(v) for v in ((q - w, q + Vector((t * .5, t, -.36)), q + w) if s > 0 else (q + w, q + Vector((t * .5, t, -.36)), q - w))], wear=.1)


def wire(p, a, b, sag, r=.011):
    a, b = Vector(a), Vector(b); p.tube('dark', [a.lerp(b, i / 12) - Vector((0, 0, sag * 4 * (i / 12) * (1 - i / 12))) for i in range(13)], r, seg=3)


def bus(p, rng):
    """A burnt-out town bus; x is forward, centred, on the ground."""
    L, W, z0, zw, zt = 7.4, 2.25, .55, 1.45, 2.65; a, b = -L / 2, L / 2 - .9
    for s in (-1, 1):

        y0, y1 = (-W / 2, -W / 2 + .05) if s < 0 else (W / 2 - .05, W / 2); n = 7; w = (b - a) / n
        p.box('red', a, y0, z0, b, y1, zw - .28, skip='u'); p.box('yellow', a, y0 - .004 * (s < 0), zw - .28, b, y1 + .004 * (s > 0), zw, skip='u'); p.box('tin', a, y0, zt - .22, b, y1, zt)
        for i in range(n + 1): x = a + w * i; p.box('dark', max(a, x - .05), y0, zw, min(b, x + .05), y1, zt - .22, skip='tu')
        for i in range(n):
            if rng.random() < .35: h = rng.uniform(.15, .5); p.box('tin', a + w * i + .05, y0 + .01, zt - .22 - h, a + w * (i + 1) - .05, y1 - .01, zt - .22)
        p.box('dark', a, y0 - .02 * (s < 0), z0 - .08, b, y1 + .02 * (s > 0), z0 + .02)
        for x in (a + 1.35, b + .05): wheel(p.at(x, s * (W / 2 - .16), .4, ry=rng.random()), .4, hub=.16, spokes=6, rim=.06, wide=.05); p.at(x, s * (W / 2 - .06), .42, rx=math.pi / 2).lathe('dark', [(.5, -.05), (.54, 0), (.5, .05)], seg=14)
    p.sheet('tin', 10, 14, lambda u, v: (a + (b - a) * v, W / 2 - W * u, zt + .2 * math.sin(math.pi * u) ** .6 - .22 * math.exp(-((v - .62) * 5) ** 2 - ((u - .4) * 3) ** 2)), back=True)
    p.box('dark', a, -W / 2, z0, b, W / 2, z0 + .05); p.box('red', a, -W / 2, z0, a + .05, W / 2, zw, skip='u'); p.box('tin', a, -W / 2, zt - .3, a + .05, W / 2, zt + .05)
    for y in (-W / 2 + .04, 0, W / 2 - .04): p.box('dark', a, y - .04, zw, a + .05, y + .04, zt - .3)
    # front: windscreen posts, bonnet, bent bumper
    p.box('yellow', b - .05, -W / 2, z0, b, W / 2, zw - .1); p.box('tin', b - .05, -W / 2, zt - .3, b, W / 2, zt + .06)
    for y in (-W / 2 + .05, .03, W / 2 - .05): p.box('dark', b - .05, y - .045, zw - .1, b, y + .045, zt - .3)
    p.sheet('red', 8, 4, lambda u, v: (b + .98 * v, (-.78 + 1.56 * u) * (1 - .14 * v), .62 + (.62 - .1 * v) * math.sin(math.pi * u) ** .35), back=True)
    p.box('dark', b, -.62, .5, b + .94, .62, .98); p.beam('metal', (b + 1.05, -1.0, .52), (b + 1.12, .95, .6), .06, .16)
    for s in (-1, 1): p.sheet('red', 7, 3, lambda u, v: (b - .5 + 1.15 * u, s * (.72 + .42 * v), .5 + .5 * math.sin(math.pi * (.08 + .84 * u)) ** .7), back=True); p.at(b + .98, s * .56, .82, ry=math.pi / 2).lathe('metal', [(.04, -.05), (.12, -.02), (.13, .04), (.11, .05), (.001, .02)], seg=10)
    # what is left of the seats
    for i in range(6):
        x = a + .5 + i * .95
        for y in (-.68, .68):
            if rng.random() < .8: p.at(x, y, z0 + .05, ry=rng.uniform(-.15, .15)).box('dark', -.03, -.42, .3, .02, .42, 1.0); p.box('dark', x, y - .42, z0 + .3, x + .42, y + .42, z0 + .36)


def deadtree(p, rng, H=7.0):
    """A scorched tree: only trunk and branches."""
    def limb(a, d, L, r, k):
        pts, q, v = [a], Vector(a), Vector(d).normalized(); n = 5 if k < 2 else 3
        for i in range(n): v = (v + Vector((rng.uniform(-.25, .25), rng.uniform(-.25, .25), rng.uniform(-.06, .16)))).normalized(); q = q + v * L / n; pts.append(tuple(q))
        for i in range(n): p.tube('planks' if k < 2 else 'dark', [pts[i], pts[i + 1]], r * (1 - .5 * i / n), seg=8 if k == 0 else 5 if k == 1 else 3)
        if k < 3:
            for j in range((6, 5, 4)[k]):
                t = rng.uniform(.42 if k == 0 else .3, 1.0); i = min(n - 1, int(t * n)); b = Vector(pts[i]).lerp(Vector(pts[i + 1]), t * n - i); an = rng.random() * TAU; s = Vector((math.cos(an), math.sin(an), rng.uniform(.25, .9)))
                limb(tuple(b), v * .5 + s, L * rng.uniform(.42, .62), r * (.5 - .12 * (k > 0)), k + 1)
    limb((0, 0, -.1), (.05, .02, 1), H * .62, .19, 0)
