"""Detail helpers for the actors and the hand tools: screws, grips, treads, hoses, decals.

Everything is in Unity space, like lib.py. Helpers take a Part and add geometry to it.
"""
import math
from mathutils import Vector, Matrix, noise
from lib import col, mixc, spline

INK, STEEL, STEELD, HAZ, CREAM = '2b2a2e', '8a9098', '4a4f57', 'e9b93a', 'e8dcc0'
AMBER, ETHL, ETHM, ETHD = 'ffb840', '9284ff', '6f63d9', '5546c9'
CHROME, BRASS, COPPER, RUBBER = 'c9ced4', 'c9a04a', 'c06d3a', '35343a'


def frame(pos, z, y=(0, 1, 0)):
    """Matrix placing local Z along z (a decal's normal) with local Y as close to y as possible."""
    z = Vector(z).normalized()
    y = Vector(y)
    x = y.cross(z)
    if x.length < 1e-6:
        x = Vector((1, 0, 0)).cross(z) if abs(z.x) < .9 else Vector((0, 1, 0)).cross(z)
    x.normalize()
    y = z.cross(x).normalized()
    M = Matrix((x, y, z)).transposed().to_4x4()
    M.translation = Vector(pos)
    return M


def along(pos, d, roll=None):
    """Matrix placing local Y along d (a cylinder's axis)."""
    d = Vector(d).normalized()
    q = Vector((0, 1, 0)).rotation_difference(d).to_matrix().to_4x4()
    if roll:
        q = q @ Matrix.Rotation(math.radians(roll), 4, 'Y')
    return Matrix.Translation(Vector(pos)) @ q


def ccyl(p, r, h, color, mat='Metal', M=None, seg=16, b=0, r2=None, **kw):
    """Cylinder along local Y of M (centred), with exactly seg sides and an optional chamfer b."""
    r2 = r if r2 is None else r2
    y0, y1 = -h / 2, h / 2
    prof = [(0, y0), (r - b, y0), (r, y0 + b), (r2, y1 - b), (r2 - b, y1), (0, y1)] if b else [(0, y0), (r, y0), (r2, y1), (0, y1)]
    p.lathe(prof, color, mat, matrix=M if M is not None else Matrix(), seg=seg, exact=True, **kw)


def lball(p, r, color, mat='Paint', pos=(0, 0, 0), M=None, seg=16, rings=8, scale=(1, 1, 1), half=False, **kw):
    """A UV sphere with exact resolution (half=True: only the +Y dome)."""
    a0 = 0 if half else -math.pi / 2
    prof = [(r * math.cos(a0 + (math.pi / 2 - a0) * i / rings), r * math.sin(a0 + (math.pi / 2 - a0) * i / rings)) for i in range(rings + 1)]
    prof[-1] = (0, r)
    if half:
        prof = [(0, 0)] + prof
    else:
        prof[0] = (0, -r)
    T = M if M is not None else Matrix.Translation(Vector(pos))
    p.lathe(prof, color, mat, matrix=T @ Matrix.Diagonal((*scale, 1)), seg=seg, exact=True, **kw)


def ring(p, R, r, color, mat='Metal', M=None, seg=24, rs=6, arc=1.0, **kw):
    """A torus round local Y of M with exact resolution."""
    pts = [Vector((R * math.cos(2 * math.pi * arc * i / seg), 0, R * math.sin(2 * math.pi * arc * i / seg))) for i in range(seg + (0 if arc == 1 else 1))]
    if M is not None:
        pts = [M @ q for q in pts]
    p.tube(pts, r, color, mat, seg=rs, closed=arc == 1, exact=True, **kw)


def screw(p, pos, n, r=.0055, color=CHROME, slot=True, mat='Metal'):
    """A domed screw head sitting on a surface with normal n."""
    n = Vector(n).normalized()
    pos = Vector(pos)
    p.lathe([(r, 0), (r * .85, r * .5), (r * .45, r * .72), (0, r * .76)], color, mat, matrix=along(pos, n), seg=7, exact=True, vary=.08)
    if slot:
        a = (hash(tuple(round(c, 3) for c in pos)) % 180)
        p.box((r * 1.6, r * .3, r * .36), INK, 'Metal', matrix=along(pos + n * r * .62, n, a), bevel=0, vary=0)


def bolt(p, pos, n, r=.008, color=STEEL, h=None):
    """A hex bolt head."""
    n = Vector(n).normalized()
    h = h or r * .7
    p.lathe([(0, 0), (r, 0), (r, h * .7), (r * .8, h), (0, h)], color, 'Metal', matrix=along(Vector(pos), n), seg=6, exact=True, smooth=False, vary=.08)


def gear_outline(n, r0, r1, tooth=.45):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        w = math.pi / n * tooth
        for aa, rr in ((a - w * 1.4, r0), (a - w * .7, r1), (a + w * .7, r1), (a + w * 1.4, r0)):
            pts.append((math.cos(aa) * rr, math.sin(aa) * rr))
    return pts


def round_rect(w, h, r, k=4):
    """Outline of a rounded rectangle centred on the origin."""
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(k + 1):
            a = math.radians(a0 + 90 * i / k)
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def stadium(c, R, L, n=48):
    """Closed path of a tank track in the YZ plane: centre c=(y,z), end radius R, straight length L."""
    y0, z0 = c
    per = 2 * L + 2 * math.pi * R
    pts = []
    for i in range(n):
        s = per * i / n
        if s < L:
            pts.append((y0 + R, z0 + L / 2 - s))
        elif s < L + math.pi * R:
            a = (s - L) / R
            pts.append((y0 + math.cos(a) * R, z0 - L / 2 - math.sin(a) * R))
        elif s < 2 * L + math.pi * R:
            pts.append((y0 - R, z0 - L / 2 + (s - L - math.pi * R)))
        else:
            a = (s - 2 * L - math.pi * R) / R
            pts.append((y0 - math.cos(a) * R, z0 + L / 2 + math.sin(a) * R))
    return pts


def track(p, x, c, R, L, w, t, color=RUBBER, cleat=None, n=48, every=2):
    """A rubber tank track round a stadium path in the YZ plane at x, with cleats sticking out."""
    path = stadium(c, R, L, n)
    N = len(path)
    vs, fs = [], []
    for i, (y, z) in enumerate(path):
        a, b = path[i - 1], path[(i + 1) % N]
        tg = Vector((0, b[0] - a[0], b[1] - a[1])).normalized()
        out = Vector((0, y - c[0], z - c[1]))
        nrm = Vector((0, -tg.z, tg.y))
        if nrm.dot(out) < 0:
            nrm = -nrm
        P = Vector((x, y, z))
        for sx, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            vs.append(P + Vector((sx * w / 2, 0, 0)) + nrm * sn * t / 2)
    for i in range(N):
        j = (i + 1) % N
        for k in range(4):
            fs.append((i * 4 + k, i * 4 + (k + 1) % 4, j * 4 + (k + 1) % 4, j * 4 + k))
    p.poly(vs, fs, color, 'Rubber', smooth=True)
    for i in range(0, N, every):
        y, z = path[i]
        a, b = path[i - 1], path[(i + 1) % N]
        tg = Vector((0, b[0] - a[0], b[1] - a[1])).normalized()
        out = Vector((0, y - c[0], z - c[1]))
        nrm = Vector((0, -tg.z, tg.y))
        if nrm.dot(out) < 0:
            nrm = -nrm
        M = frame(Vector((x, y, z)) + nrm * t * .75, tg, nrm)
        p.box((w * 1.02, t * .7, t * 1.1), cleat or color, 'Rubber', matrix=M, bevel=0, vary=.04)


def hose(p, pts, r, color='4a4c52', ribs=14, depth=.12, k=6, seg=10, mat='Rubber', band=None):
    """A corrugated hose through pts: radius ripples ribs times along the length."""
    P, R = spline(pts, [r] * len(pts), k)
    L = [0]
    for a, b in zip(P, P[1:]):
        L.append(L[-1] + (b - a).length)
    tot = L[-1]
    n = max(ribs * 4, len(P))
    Q, RS = [], []
    for i in range(n + 1):
        s = tot * i / n
        j = min(range(len(L) - 1), key=lambda q: abs((L[q] + L[q + 1]) / 2 - s))
        a, b = P[j], P[j + 1]
        f = (s - L[j]) / max(1e-6, L[j + 1] - L[j])
        Q.append(a.lerp(b, max(0, min(1, f))))
        RS.append(r * (1 + depth * math.cos(i / n * ribs * 2 * math.pi)))
    p.tube(Q, RS, color, mat, seg=seg, exact=True, vary=.03)
    if band:
        for q, d in ((Q[0], Q[1] - Q[0]), (Q[-1], Q[-1] - Q[-2])):
            ccyl(p, r * 1.25, r * 1.1, band, 'Metal', along(q, d), seg=seg + 2, b=r * .15)


def hazard(p, M, w, h, n=6, c1=HAZ, c2=INK, mat='Paint', depth=.002, skew=.6):
    """A hazard-stripe decal plate on the local XY plane of M (facing +Z)."""
    p.box((w, h, depth), c2, mat, matrix=M @ Matrix.Translation((0, 0, -depth / 2)), bevel=0, vary=0)
    sw = w / n
    for i in range(-1, n + 1):
        x0 = -w / 2 + i * sw
        quad = []
        for xx, yy in ((x0, -h / 2), (x0 + sw / 2, -h / 2), (x0 + sw / 2 + h * skew, h / 2), (x0 + h * skew, h / 2)):
            quad.append((xx, yy))
        # clip the parallelogram to the plate
        cl = clip(quad, -w / 2, w / 2)
        if len(cl) >= 3:
            vs = [M @ Vector((a, b, .0004)) for a, b in cl]
            p.poly(vs, [tuple(range(len(vs)))], c1, mat, recalc=False, vary=0, smooth=False) if facing(vs, M) else \
                p.poly(vs[::-1], [tuple(range(len(vs)))], c1, mat, recalc=False, vary=0, smooth=False)


def facing(vs, M):
    n = (vs[1] - vs[0]).cross(vs[2] - vs[0])
    return n.dot(M.to_3x3() @ Vector((0, 0, 1))) > 0


def clip(poly, lo, hi):
    def cut(pts, x, keep):
        out = []
        for i in range(len(pts)):
            a, b = pts[i - 1], pts[i]
            ia, ib = keep(a[0]), keep(b[0])
            if ib:
                if not ia:
                    t = (x - a[0]) / (b[0] - a[0])
                    out.append((x, a[1] + (b[1] - a[1]) * t))
                out.append(b)
            elif ia:
                t = (x - a[0]) / (b[0] - a[0])
                out.append((x, a[1] + (b[1] - a[1]) * t))
        return out
    pts = cut(poly, lo, lambda v: v >= lo)
    return cut(pts, hi, lambda v: v <= hi) if pts else []


def stripe_ring(p, r, y0, y1, n, c1=HAZ, c2=INK, M=None, mat='Paint', skew=.5, seg=4):
    """Hazard stripes wrapped round a cylinder of radius r along local Y (from y0 to y1)."""
    M = M or Matrix()
    h = y1 - y0
    for i in range(n * 2):
        cc = c1 if i % 2 else c2
        vs = []
        for j in range(seg + 1):
            a = 2 * math.pi * (i + j / seg) / (n * 2)
            vs.append(M @ Vector((math.cos(a) * r, y0, math.sin(a) * r)))
        for j in range(seg, -1, -1):
            a = 2 * math.pi * (i + j / seg) / (n * 2) + skew * h / r
            vs.append(M @ Vector((math.cos(a) * r, y1, math.sin(a) * r)))
        fs = [(j, j + 1, 2 * seg + 1 - j - 1, 2 * seg + 1 - j) for j in range(seg)]
        p.poly(vs, fs, cc, mat, vary=0, smooth=True)


def eth_logo(p, M, s, c1=ETHL, c2=ETHD, mat='Emit', depth=.0015):
    """The ethereum diamond as a raised decal, on the local XY plane of M."""
    T = M @ Matrix.Translation((0, 0, depth / 2))
    for pts, c in (([(0, 1), (-.6, .12), (0, -.22), (.6, .12)], c1), ([(-.6, -.04), (0, -1), (0, -.36)], c2), ([(0, -.36), (0, -1), (.6, -.04)], c2)):
        p.prism([(x * s, y * s) for x, y in pts], depth, c, mat, matrix=T, vary=0)


def pistol(p, top, tilt=14, w=.046, h=.17, color=RUBBER, panel='45444b', trig=STEEL, guard=STEELD, ridges=7):
    """A moulded pistol grip hanging from `top` (Unity space), with finger grooves, ridged side panels,
    a base plate, a trigger and a trigger guard. Forward is +Z."""
    top = Vector(top)
    R = Matrix.Rotation(math.radians(tilt), 4, 'X')
    T = Matrix.Translation(top) @ R
    back = [(-.036, .004), (-.04, -.03), (-.043, -.07), (-.041, -.11), (-.037, -.15), (-.034, -h + .006), (-.028, -h)]
    front = [(.03, -h), (.035, -h + .008)]
    for i in range(4):
        y = -h + .03 + i * (h - .05) / 4
        front += [(.036, y + .006), (.028, y + .018)]
    front += [(.034, -.02), (.03, .004)]
    ol = back + front
    ol = ol[::-1]
    # outline (u=z, v=y) extruded along X
    rotx = Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1)))
    p.prism(ol, w, color, 'Rubber', matrix=T @ rotx, bevel=.007, vary=.03)
    # ridged grip panels on both sides
    for s in (-1, 1):
        pm = T @ Matrix.Translation((s * (w / 2 + .001), 0, 0))
        for i in range(ridges):
            y = -.035 - i * (h - .07) / ridges
            p.box((.004, .007, .05), panel, 'Rubber', matrix=pm @ Matrix.Translation((0, y, -.004)), bevel=.0018, vary=.03)
        p.box((.003, h - .055, .058), panel, 'Rubber', matrix=pm @ Matrix.Translation((-s * .0015, -h / 2 + .002, -.004)), bevel=.0015, vary=0)
        screw(p, (T @ Vector((s * (w / 2 + .003), -.02, -.026))), (s, 0, 0), r=.0042)
    # base plate
    p.box((w + .008, .012, .075), STEELD, 'Metal', matrix=T @ Matrix.Translation((0, -h - .002, .002)), bevel=.004, vary=.03)
    screw(p, T @ Vector((0, -h - .009, .02)), T.to_3x3() @ Vector((0, -1, 0)), r=.004)
    # trigger and guard in front of the grip
    tr = [(.0, .0), (.012, -.004), (.02, -.016), (.022, -.032), (.016, -.046), (.01, -.05), (.008, -.034), (.006, -.018), (-.002, -.01)]
    p.prism(tr, .014, trig, 'Metal', matrix=T @ Matrix.Translation((0, -.004, .045)) @ rotx, bevel=.002, smooth=False, vary=0)
    g = [T @ Vector((0, .0, .036)), T @ Vector((0, -.006, .085)), T @ Vector((0, -.045, .1)), T @ Vector((0, -.07, .07)), T @ Vector((0, -.068, .03))]
    p.tube(g, .006, guard, 'Metal', curve=4, seg=8, exact=True, scale=(1, 1, 1), flat=.6)


def knurl(p, M, r, h, n=24, color=STEELD, mat='Metal'):
    """A knurled ring (alternating ridges) round local Y."""
    ccyl(p, r * .96, h, color, mat, M, seg=n)
    for i in range(n):
        a = 2 * math.pi * i / n
        p.box((r * .12, h * .92, r * .12), color, mat, matrix=M @ Matrix.Translation((math.cos(a) * r * .96, 0, math.sin(a) * r * .96)) @
              Matrix.Rotation(-a, 4, 'Y'), bevel=0, vary=.06)


def dial(p, M, r, face='efe6cf', ring=CHROME, needle='d6403a', ang=30, emit=False):
    """A round gauge on the local XY plane of M (facing +Z): bezel, face, ticks, needle."""
    X = Matrix.Rotation(math.pi / 2, 4, 'X')
    ccyl(p, r, r * .35, ring, 'Metal', M @ X, seg=18, b=r * .12)
    ccyl(p, r * .8, r * .1, face, 'Emit' if emit else 'Paint', M @ Matrix.Translation((0, 0, r * .16)) @ X, seg=18, vary=0)
    for i in range(5):
        a = math.radians(-120 + i * 60)
        c = Vector((math.sin(a), math.cos(a), 0)) * r * .64
        p.box((r * .07, r * .2, r * .04), INK, 'Paint', matrix=M @ Matrix.Translation(c + Vector((0, 0, r * .23))) @ Matrix.Rotation(-a, 4, 'Z'), bevel=0, vary=0)
    a = math.radians(ang)
    p.box((r * .07, r * .6, r * .04), needle, 'Emit' if emit else 'Paint', matrix=M @ Matrix.Rotation(-a, 4, 'Z') @ Matrix.Translation((0, r * .25, r * .27)), bevel=0, vary=0)
    ccyl(p, r * .1, r * .1, INK, 'Metal', M @ Matrix.Translation((0, 0, r * .28)) @ X, seg=6)
    ccyl(p, r * .86, r * .04, 'dfe8ee', 'Glass', M @ Matrix.Translation((0, 0, r * .34)) @ X, seg=18, vary=0)


def vent(p, M, w, h, n, color=INK, slat=STEELD):
    """A recessed louvre vent on the local XY plane of M."""
    p.box((w, h, .004), color, 'Metal', matrix=M, bevel=.002, vary=0)
    for i in range(n):
        y = -h / 2 + (i + .5) * h / n
        p.box((w * .92, h / n * .55, .003), slat, 'Metal', matrix=M @ Matrix.Translation((0, y, .003)) @ Matrix.Rotation(math.radians(-25), 4, 'X'), bevel=0, vary=.03)


def led(p, pos, n, r, color, base=INK):
    """A small glowing lamp in a bezel."""
    n = Vector(n).normalized()
    ccyl(p, r * 1.45, r * .7, base, 'Metal', along(Vector(pos) + n * r * .35, n), seg=10)
    lball(p, r, color, 'Emit', M=along(Vector(pos) + n * r * .45, n), seg=10, rings=2, half=True, vary=0)
