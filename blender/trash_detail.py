"""Detail helpers for the scrap pieces (trash.py): small hardware, stickers, dents and weathering.

Everything here works on lib.Model / lib.Part in Unity space, like the rest of the toolkit.
Model-level passes (dent, crumple, weather, recentre) act on the finished geometry of a piece,
so call them after all its parts are built.
"""
import math, random, os
import bpy, bmesh
from mathutils import Vector, noise
from lib import *

# standard bevel widths, so every piece catches the light the same way
BV_XS, BV_S, BV_M, BV_L, BV_XL = .002, .004, .008, .014, .024

DUST = hexc('cdbf9f')
RUST_D, RUST_L = hexc('6e3a22'), hexc('b0602f')

# which way a cylinder (built along +Y) should turn to face a direction
FACE = {'+y': (0, 0, 0), '-y': (180, 0, 0), '+z': (90, 0, 0), '-z': (-90, 0, 0), '+x': (0, 0, -90), '-x': (0, 0, 90)}


def ss(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def parts(m):
    return m.parts


def all_verts(m):
    for p in m.parts:
        yield from p.bm.verts


def bounds(m):
    vs = [v.co for v in all_verts(m)]
    return Vector(map(min, *vs)), Vector(map(max, *vs))


# ----------------------------------------------------------------------------- small hardware
def screw(p, pos, face='+z', r=.006, color='a7adb3', slot=True, cross=False):
    """Pan-head screw: a low hex dome plus a dark slot."""
    rot = FACE[face] if isinstance(face, str) else face
    p.lathe([(r, 0), (r * .95, r * .3), (r * .6, r * .55), (0, r * .6)], color, 'Metal', pos=pos, rot=rot, seg=6, smooth=True)
    if slot and r >= .005:
        M = Euler([math.radians(a) for a in rot], 'YXZ').to_matrix()
        c = Vector(pos) + M @ Vector((0, r * .6, 0))
        p.box((r * 1.5, r * .25, r * .3), '2b2a2e', 'Metal', matrix=Matrix.Translation(c) @ M.to_4x4(), bevel=0, vary=0)
        if cross:
            p.box((r * .3, r * .25, r * 1.5), '2b2a2e', 'Metal', matrix=Matrix.Translation(c) @ M.to_4x4(), bevel=0, vary=0)
    return p


def rivet(p, pos, face='+z', r=.006, color='8a9098', mat='Metal'):
    rot = FACE[face] if isinstance(face, str) else face
    return p.lathe([(r, 0), (r * .85, r * .35), (r * .5, r * .6), (0, r * .68)], color, mat, pos=pos, rot=rot, seg=6, smooth=True, vary=.08)


def bolt(p, pos, face='+y', r=.012, color='6d7278', h=None):
    """Hex bolt head with a washer."""
    rot = FACE[face] if isinstance(face, str) else face
    h = h or r * .7
    M = Euler([math.radians(a) for a in rot], 'YXZ').to_matrix()
    p.cyl(r * 1.35, r * .15, color, 'Metal', pos=pos, rot=rot, seg=8, smooth=True, caps=True)
    c = Vector(pos) + M @ Vector((0, r * .15 + h / 2, 0))
    return p.lathe([(r, -h / 2), (r, h / 2 - r * .15), (r * .8, h / 2), (0, h / 2)], color, 'Metal', pos=tuple(c), rot=rot, seg=6, smooth=False)


def label(p, size, color, pos, rot=(0, 0, 0), mat='Paper', bevel=0.0, **kw):
    """A flat sticker / printed patch (size = w, h, thickness)."""
    return p.box(size, color, mat, pos=pos, rot=rot, bevel=bevel, vary=kw.pop('vary', .03), **kw)


def strip(p, a, b, w, color, mat='Paint', t=.002, up=(0, 1, 0)):
    """A thin flat strip from a to b, lying on a surface whose normal is `up`."""
    a, b, up = Vector(a), Vector(b), Vector(up).normalized()
    d = b - a
    x = d.normalized()
    z = x.cross(up).normalized()
    y = z.cross(x)
    R = Matrix((x, y, z)).transposed().to_4x4()
    return p.box((d.length, t, w), color, mat, matrix=Matrix.Translation((a + b) / 2) @ R, bevel=0, vary=.02)


def frustum(p, size, top, color, mat='Plastic', pos=(0, 0, 0), rot=(0, 0, 0), bottom=False, colorfn=None, **kw):
    """A cheap tapered block (keycaps, tread lugs): 10 tris without the bottom."""
    w, h, d = size
    tw, td = (top, top) if not isinstance(top, tuple) else top
    vs = [(-w / 2, -h / 2, -d / 2), (w / 2, -h / 2, -d / 2), (w / 2, -h / 2, d / 2), (-w / 2, -h / 2, d / 2),
          (-w * tw / 2, h / 2, -d * td / 2), (w * tw / 2, h / 2, -d * td / 2), (w * tw / 2, h / 2, d * td / 2), (-w * tw / 2, h / 2, d * td / 2)]
    fs = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    if bottom:
        fs.append((3, 2, 1, 0))
    return p.poly(vs, fs, color, mat, pos=pos, rot=rot, smooth=False, colorfn=colorfn, **kw)


def vents(p, n, size, pitch, pos, axis=(0, 1, 0), color='2b2a2e', mat='Plastic', rot=(0, 0, 0)):
    """A row of dark slots (thin raised bars) stepping along axis."""
    ax = Vector(axis)
    for i in range(n):
        c = Vector(pos) + ax * (i - (n - 1) / 2) * pitch
        p.box(size, color, mat, pos=tuple(c), rot=rot, bevel=0, vary=0)
    return p


def ring_of(n, r, fn, a0=0.0):
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        fn(i, a, r * math.cos(a), r * math.sin(a))


# ----------------------------------------------------------------------------- shape passes
def deform(m, fn, select=None):
    for v in all_verts(m):
        if select is None or select(v.co):
            v.co = Vector(fn(v.co.copy()))


def dent(m, centre, radius, depth, direction=None, select=None):
    """Push a soft round dent into the surface near centre (direction defaults to towards the bounds centre)."""
    c = Vector(centre)
    if direction is None:
        mn, mx = bounds(m)
        direction = ((mn + mx) / 2 - c).normalized()
    d = Vector(direction).normalized()
    for v in all_verts(m):
        if select and not select(v.co):
            continue
        k = (v.co - c).length / radius
        if k < 1:
            v.co += d * depth * (1 - k * k) ** 2


def crumple(m, amp, freq=18.0, seed=0, select=None):
    off = Vector((seed * 3.7, seed * 1.3, seed * 5.1))
    for v in all_verts(m):
        if select and not select(v.co):
            continue
        q = v.co * freq + off
        v.co += Vector((noise.noise(q), noise.noise(q + Vector((19.1, 0, 0))), noise.noise(q + Vector((0, 31.7, 0))))) * amp


def recentre(m):
    """Centre the piece on its own bounds (the convention every scrap piece follows)."""
    mn, mx = bounds(m)
    c = (mn + mx) / 2
    for v in all_verts(m):
        v.co -= c


# ----------------------------------------------------------------------------- colour passes
def weather(m, grime=.28, bleach=.12, dust=.18, rust=0.0, rustscale=7.0, seed=0, rustmats=('Metal',), rustlow=.35,
            skip=('Emit', 'Screen'), stain=0.0, staincol='5a4630', stainscale=5.0, edge=0.0):
    """Story in vertex colour: grime pooled low, sun-bleach up top, dust on upward faces, rust and stain blotches."""
    mn, mx = bounds(m)
    span = max(mx.y - mn.y, 1e-4)
    o1 = Vector((seed * 7.3 + 1.1, seed * 2.9, seed * 5.7))
    o2 = Vector((seed * 1.7, seed * 9.1 + 3.3, seed * 4.1))
    sc = col(staincol)
    for p in m.parts:
        p.bm.normal_update()
        for f in p.bm.faces:
            mat = p.mats[f.material_index]
            if mat in skip:
                continue
            up = f.normal.y
            for l in f.loops:
                r_, g_, b_, a_ = l[p.col]
                c = Vector((r_, g_, b_))
                v = l.vert.co
                h = (v.y - mn.y) / span
                n1 = noise.noise(v * rustscale + o1) * .7 + noise.noise(v * rustscale * 2.9 + o2) * .3
                # grime pools low and in hollows
                c *= 1 - grime * (1 - ss(0, .5, h)) * (.75 + .25 * n1)
                # sun-bleached, slightly chalky tops
                b = bleach * ss(.45, 1, h) * (.55 + .45 * max(0, up))
                lum = c.x * .3 + c.y * .5 + c.z * .2
                c = c.lerp(Vector((lum, lum, lum)), b) * (1 + b * .5)
                # dust settles on anything facing up
                if up > .35 and mat != 'Glass':
                    c = c.lerp(Vector(DUST), dust * ss(.35, 1, up) * (.55 + .45 * n1))
                elif mat == 'Glass':
                    c = c.lerp(Vector(DUST), dust * .5 * ss(.2, 1, up))
                if stain:
                    n2 = noise.noise(v * stainscale + o2 * 1.3)
                    c = c.lerp(Vector(sc), stain * ss(.15, .45, n2))
                if rust and mat in rustmats:
                    th = .18 + rustlow * h
                    t = ss(th, th + .22, n1) * rust
                    rc = Vector(RUST_D).lerp(Vector(RUST_L), ss(-.4, .5, noise.noise(v * rustscale * 4.1 + o1)))
                    c = c.lerp(rc, t)
                l[p.col] = (min(1, max(0, c.x)), min(1, max(0, c.y)), min(1, max(0, c.z)), a_)


def tint(m, fn, mats=None):
    """Recolour loops: fn(position, colour Vector, material) -> colour."""
    for p in m.parts:
        for f in p.bm.faces:
            mat = p.mats[f.material_index]
            if mats and mat not in mats:
                continue
            for l in f.loops:
                r_, g_, b_, a_ = l[p.col]
                c = fn(l.vert.co, Vector((r_, g_, b_)), mat)
                l[p.col] = (*[min(1, max(0, x)) for x in c], a_)


def tris(m):
    return sum(len(f.verts) - 2 for p in m.parts for f in p.bm.faces)


def decal(p, txt, size, color, pos=(0, 0, 0), rot=(0, 0, 0), mat='Paint', res=1, font='Fredoka-SemiBold.ttf', lift=.0015, matrix=None):
    """Flat printed lettering (a decal floating just off the surface): far cheaper than extruded text.
    Reads from -Z like lib.text (rotate 180 about Y to face +Z)."""
    cu = bpy.data.curves.new('t', 'FONT')
    cu.body, cu.size, cu.align_x, cu.align_y, cu.extrude, cu.resolution_u = txt, size, 'CENTER', 'CENTER', 0, res
    cu.font = bpy.data.fonts.load(os.path.join(ROOT, 'game', 'Assets', 'Fonts', font), check_existing=True)
    ob = bpy.data.objects.new('t', cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    b = bmesh.new()
    b.from_mesh(me)
    bpy.data.objects.remove(ob)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
    for v in b.verts:
        v.co.z = -lift
    for f in b.faces:
        if f.normal.z > 0:
            f.normal_flip()
    b.normal_update()
    return p.add(b, color, mat, rot, pos, smooth=False, vary=0, matrix=matrix)


def band(p, r, y0, y1, color, a0=0.0, a1=2 * math.pi, seg=24, rows=1, rag=0.0, mat='Paper', colorfn=None, pos=(0, 0, 0), rot=(0, 0, 0),
         rfn=None, seed=0, **kw):
    """A wrapped label / sleeve: a strip of cylinder (around Y) from angle a0 to a1 (0 = +X, pi/2 = +Z, the front).
    rag tears the top and bottom edges; rfn(a, y) can vary the radius."""
    full = abs(a1 - a0 - 2 * math.pi) < 1e-6
    n = seg if full else seg + 1
    rng = random.Random(seed * 131 + seg)
    b = bmesh.new()
    rows_v = []
    for j in range(rows + 1):
        y = y0 + (y1 - y0) * j / rows
        ring = []
        for i in range(n):
            a = a0 + (a1 - a0) * i / seg
            yy = y + (rag * rng.uniform(-1, 1) if j in (0, rows) else 0)
            rr = rfn(a, yy) if rfn else r
            ring.append(b.verts.new((rr * math.cos(a), yy, rr * math.sin(a))))
        rows_v.append(ring)
    for j in range(rows):
        A, B = rows_v[j], rows_v[j + 1]
        for i in range(seg):
            i2 = (i + 1) % n
            b.faces.new((B[i], B[i2], A[i2], A[i]))
    return p.add(b, color, mat, rot, pos, colorfn=colorfn, **kw)


def slab(p, hinge, along, across, length, width, thick, color, mat='Paper', bevel=BV_S, **kw):
    """A flat panel hanging off a hinge line: runs `length` along `along`, `width` along `across` (flaps, lids, doors)."""
    z = Vector(along).normalized()
    x = Vector(across).normalized()
    y = z.cross(x).normalized()
    x = y.cross(z)
    R = Matrix((x, y, z)).transposed().to_4x4()
    c = Vector(hinge) + z * length / 2
    return p.box((width, thick, length), color, mat, matrix=Matrix.Translation(c) @ R, bevel=bevel, **kw)


def gear(n, r1, r2, k=.5):
    """Outline of a knurled / toothed disc (for prism)."""
    out = []
    for i in range(n * 2):
        a = math.pi * i / n
        r = r1 if i % 2 == 0 else r2
        out.append((r * math.cos(a), r * math.sin(a)))
    return out


def circle(n, r, sx=1.0, sy=1.0, a0=0.0):
    return [(r * sx * math.cos(a0 + 2 * math.pi * i / n), r * sy * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]


def helix(a, b, r, turns, n_per=8, axis_up=None):
    """Points of a coil spring wound from a to b."""
    a, b = Vector(a), Vector(b)
    d = (b - a)
    t = d.normalized()
    u = (Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))).cross(t).normalized()
    v = t.cross(u)
    N = int(turns * n_per)
    return [a + d * (i / N) + (u * math.cos(2 * math.pi * turns * i / N) + v * math.sin(2 * math.pi * turns * i / N)) * r for i in range(N + 1)]


def orb(p, r, color, mat='Plastic', pos=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), seg=8, rings=4, **kw):
    """A cheap low-poly sphere (eyes, drips, knobs) - a fraction of an icosphere's triangles."""
    prof = [(r * math.sin(math.pi * i / rings), -r * math.cos(math.pi * i / rings)) for i in range(rings + 1)]
    prof[0], prof[-1] = (0, -r), (0, r)
    return p.lathe(prof, color, mat, pos=pos, rot=rot, scale=scale, seg=seg, exact=True, **kw)


def bvh(m):
    from mathutils.bvhtree import BVHTree
    vs, fs, base = [], [], 0
    for p in m.parts:
        p.bm.verts.index_update()
        vs += [v.co.copy() for v in p.bm.verts]
        fs += [[v.index + base for v in f.verts] for f in p.bm.faces]
        base += len(p.bm.verts)
    return BVHTree.FromPolygons(vs, fs)


def hit(m, origin, direction, tree=None, far=2.0):
    """Where a ray from origin along direction first meets the piece (or None)."""
    tree = tree or bvh(m)
    d = Vector(direction).normalized()
    loc, n, _, _ = tree.ray_cast(Vector(origin) - d * far * .5, d, far)
    return (loc, n) if loc is not None else (None, None)


def wrap(m, origin, u, v, nu, nv, color, toward, mat='Paint', lift=.0015, shape=None, colorfn=None, tree=None):
    """A sticker / printed panel shrink-wrapped onto curved geometry. The grid origin + u*s + v*t (s,t in 0..1)
    is ray-cast along `toward` onto the piece; shape(s, t) -> False leaves a cell out."""
    tree = tree or bvh(m)
    o, u, v, d = Vector(origin), Vector(u), Vector(v), Vector(toward).normalized()
    grid = {}
    for i in range(nu + 1):
        for j in range(nv + 1):
            q = o + u * (i / nu) + v * (j / nv)
            loc, n, _, _ = tree.ray_cast(q - d * .5, d, 1.0)
            grid[i, j] = (loc + n * lift) if loc is not None else None
    vs, idx, fs = [], {}, []
    flip = u.cross(v).dot(d) > 0
    for i in range(nu):
        for j in range(nv):
            if shape and not shape((i + .5) / nu, (j + .5) / nv):
                continue
            ks = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if any(grid[k] is None for k in ks):
                continue
            for k in ks:
                if k not in idx:
                    idx[k] = len(vs)
                    vs.append(tuple(grid[k]))
            f = [idx[k] for k in ks]
            fs.append(f[::-1] if flip else f)
    if fs:
        m.poly(vs, fs, color, mat, recalc=False, smooth=True, colorfn=colorfn, vary=0)
    return m
