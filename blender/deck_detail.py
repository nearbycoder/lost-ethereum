"""Construction detail for the deck props: worn painted steel, rivets, bolts, welds, cables, vents, decals, corrugation.

Everything here builds on lib.Part. The trick used throughout is to remember how many faces a Part had before a call
(`n0 = len(p.bm.faces)`) and then repaint only the new faces, so a primitive can get chipped edges, rust or soot in its
vertex colours without lib.py knowing anything about it.
"""
import math, random
import bmesh
from mathutils import Vector, Matrix, Euler, noise
from lib import col, mixc, hexc

# one set of bevel widths for the whole deck, so every prop reads as made of the same stuff
B_XS, B_S, B_M, B_L, B_XL = .004, .008, .015, .03, .05

BARE = '9ea3a8'      # steel showing through chipped paint
RUSTC = '8a4a2a'     # rust bloom
RUSTD = '5e3220'     # old dark rust
SOOT = '2a2422'


def M(pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
    m = Matrix.Translation(Vector(pos)) @ Euler([math.radians(a) for a in rot], 'YXZ').to_matrix().to_4x4()
    if scale:
        m = m @ Matrix.Diagonal((*scale, 1))
    return m


def facing(pos, nrm, spin=0):
    """A matrix at pos whose local +Y points along nrm (lib's cylinders and lathes run along Y)."""
    n = Vector(nrm).normalized()
    q = Vector((0, 1, 0)).rotation_difference(n).to_matrix().to_4x4()
    return Matrix.Translation(Vector(pos)) @ q @ Matrix.Rotation(math.radians(spin), 4, 'Y')


def onto(pos, nrm, up=(0, 1, 0)):
    """A matrix at pos whose local +Z points along nrm and +Y as close to up as it can (for flat decals)."""
    z = Vector(nrm).normalized()
    u = Vector(up)
    if abs(z.dot(u.normalized())) > .98:
        u = Vector((0, 0, -1)) if z.y > 0 else Vector((0, 0, 1))
    x = u.cross(z).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = Vector(pos)
    return m


def _ccol(c):
    return col(c)


# ------------------------------------------------------------------ repainting new faces
def faces_since(p, n0):
    p.bm.faces.ensure_lookup_table()
    return p.bm.faces[n0:]


def repaint(p, n0, fn):
    """fn(face, loop, rgb) -> rgb, for every face added since n0."""
    for f in faces_since(p, n0):
        for l in f.loops:
            c = l[p.col]
            r = fn(f, l, (c[0], c[1], c[2]))
            l[p.col] = (*r, c[3])


def wear(p, n0, bevel, chip=.4, bare=BARE, rust=0.0, mottle=.05, edge=1.12, seed=0, freq=5.0, grime=0.0, floor=0.0):
    """Paint worn back to bare steel on the bevel strips (chip = share of edges chipped), slightly lighter elsewhere
    on the edges, a soft mottle across the flats, and optional grime creeping up from `floor`."""
    if not bevel:
        bevel = .0001
    bare_c = _ccol(bare)
    rust_c = _ccol(RUSTC)
    off = Vector((seed * 13.7, seed * 3.1, seed * 7.9))
    for f in faces_since(p, n0):
        per = f.calc_perimeter()
        w = 2 * f.calc_area() / max(per, 1e-9)
        is_edge = w < bevel * 1.25 and per > bevel * 2.2
        ctr = f.calc_center_median()
        if is_edge:
            n = noise.noise(ctr * freq + off) * .5 + .5
            n += noise.noise(ctr * freq * 3.1 + off) * .18
            chipped = n > 1 - chip
            if chipped:
                r = noise.noise(ctr * 1.7 + off * 2) * .5 + .5
                bc = mixc(bare_c, rust_c, min(1, rust * 1.4 * r)) if rust else bare_c
                f.material_index = p._mat('Metal')
        for l in f.loops:
            c = l[p.col]
            rgb = (c[0], c[1], c[2])
            if is_edge:
                rgb = bc if chipped else tuple(min(1, v * edge + .02) for v in rgb)
            elif mottle:
                k = 1 + mottle * noise.noise(l.vert.co * 1.6 + off)
                rgb = tuple(min(1, v * k) for v in rgb)
            if grime:
                h = l.vert.co.y - floor
                if h < .5:
                    rgb = mixc(rgb, (rgb[0] * .55, rgb[1] * .5, rgb[2] * .45), grime * (1 - max(0, h) / .5))
            l[p.col] = (*rgb, c[3])


def heat(p, n0, at, radius, soot=.75, temper=.35):
    """Soot and heat-tempered steel (straw to blue) around a hot spot."""
    at = Vector(at)
    sc = _ccol(SOOT)
    blue, straw = hexc('4a4a78'), hexc('b08a4a')
    def fn(f, l, rgb):
        d = (l.vert.co - at).length / radius
        if d >= 1:
            return rgb
        k = (1 - d) ** 1.5
        t = mixc(straw, blue, min(1, d * 1.4))
        rgb = mixc(rgb, t, temper * k * (1 - k))
        return mixc(rgb, sc, soot * k)
    repaint(p, n0, fn)


def gradient(p, n0, fn_y):
    """Repaint by height: fn_y(y, rgb) -> rgb."""
    repaint(p, n0, lambda f, l, rgb: fn_y(l.vert.co.y, rgb))


# ------------------------------------------------------------------ primitives with worn paint
def wbox(p, size, color, mat='Metal', pos=(0, 0, 0), rot=(0, 0, 0), bevel=B_M, cell=.35, chip=.35, rust=0.0,
         mottle=.05, bare=BARE, matrix=None, taper=None, grime=0.0, floor=0.0, seed=None, seg=1, **kw):
    """A bevelled box with edge loops every `cell` metres so chips and mottling have somewhere to live."""
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1)
    for v in b.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        if taper and v.co.y > 0:
            v.co.x *= taper[0] if isinstance(taper, tuple) else taper
            v.co.z *= taper[1] if isinstance(taper, tuple) else taper
    if cell:
        for ax in range(3):
            n = min(12, int(size[ax] / cell))
            for k in range(1, n):
                co = Vector((0, 0, 0))
                co[ax] = -size[ax] / 2 + size[ax] * k / n
                no = Vector((0, 0, 0))
                no[ax] = 1
                bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=co, plane_no=no)
    if bevel:
        bv = min(bevel, min(size) * .45)
        es = [e for e in b.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .6]
        bmesh.ops.bevel(b, geom=es, offset=bv, segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
    n0 = len(p.bm.faces)
    Mx = matrix if matrix is not None else M(pos, rot)
    p.add(b, color, mat, matrix=Mx, smooth=kw.pop('smooth', False), **kw)
    wear(p, n0, (bevel / seg if bevel else 0) * 1.05, chip=chip, rust=rust, bare=bare, mottle=mottle, grime=grime, floor=floor,
         seed=seed if seed is not None else len(p.bm.faces) % 97)
    return n0


def wcyl(p, r, h, color, mat='Metal', bevel=B_M, chip=.35, rust=0.0, mottle=.04, bare=BARE, **kw):
    n0 = len(p.bm.faces)
    p.cyl(r, h, color, mat, bevel=bevel, **kw)
    wear(p, n0, bevel * .6 if bevel else 0, chip=chip, rust=rust, mottle=mottle, bare=bare, seed=n0 % 89)
    return n0


# ------------------------------------------------------------------ fixings
def rivet(p, pos, nrm, r=.018, color='6a6e74'):
    """A domed rivet head."""
    h = r * .6
    p.lathe([(0, h), (r, 0), (r * .95, -.004)], color, 'Metal', seg=6, exact=True, matrix=facing(pos, nrm, 30), vary=.08)


def rivets(p, a, b, n, nrm, r=.018, color='6a6e74', ends=True):
    a, b = Vector(a), Vector(b)
    for i in range(n):
        t = i / (n - 1) if n > 1 else .5
        if not ends:
            t = (i + .5) / n
        rivet(p, a.lerp(b, t), nrm, r, color)


def bolt(p, pos, nrm, r=.022, color='5a5e64', washer=True):
    """Hex bolt head on a washer."""
    if washer:
        p.cyl(r * 1.45, .006, color, 'Metal', seg=8, matrix=facing(Vector(pos) + Vector(nrm).normalized() * .003, nrm))
    p.cyl(r, r * .7, color, 'Metal', seg=6, matrix=facing(Vector(pos) + Vector(nrm).normalized() * (r * .35 + .006), nrm, 15), vary=.1)


def bolts_rect(p, w, h, Mx, r=.02, nx=2, ny=2, inset=.06, color='5a5e64', kind=bolt):
    """Bolts round the edge of a w*h plate whose face looks along Mx's +Z."""
    pts = set()
    for i in range(nx):
        x = -w / 2 + inset + (w - 2 * inset) * (i / max(1, nx - 1))
        pts.add((round(x, 4), -h / 2 + inset))
        pts.add((round(x, 4), h / 2 - inset))
    for j in range(ny):
        y = -h / 2 + inset + (h - 2 * inset) * (j / max(1, ny - 1))
        pts.add((-w / 2 + inset, round(y, 4)))
        pts.add((w / 2 - inset, round(y, 4)))
    nrm = (Mx.to_3x3() @ Vector((0, 0, 1))).normalized()
    for x, y in sorted(pts):
        kind(p, Mx @ Vector((x, y, 0)), nrm, r, color)


def weld(p, pts, r=.012, color='6d6660', seed=0):
    """A lumpy weld bead along a polyline."""
    rr = random.Random(seed)
    P = [Vector(q) for q in pts]
    out = []
    for a, b in zip(P, P[1:]):
        n = max(2, int((b - a).length / (r * 1.6)))
        for i in range(n):
            out.append(a.lerp(b, i / n))
    out.append(P[-1])
    rs = [r * rr.uniform(.75, 1.15) for _ in out]
    p.tube(out, rs, color, 'Metal', seg=5, exact=True, flat=.6, vary=.06)


def seam(p, a, b, nrm, w=.03, h=.008, color='4a4f57'):
    """A raised strap/seam between two points, lying on a surface facing nrm."""
    a, b = Vector(a), Vector(b)
    d = b - a
    z = Vector(nrm).normalized()
    x = d.normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = (a + b) / 2 + z * h / 2
    p.box((d.length, w, h), color, 'Metal', matrix=m, bevel=min(B_XS, h * .4))


# ------------------------------------------------------------------ cables, pipes and conduit
def cable(p, a, b, sag=.15, r=.012, color='26252a', mat='Rubber', n=8, via=None):
    """A drooping cable from a to b (optionally through via points)."""
    pts = [Vector(a)] + [Vector(v) for v in (via or [])] + [Vector(b)]
    out = []
    for q0, q1 in zip(pts, pts[1:]):
        for i in range(n):
            t = i / n
            q = q0.lerp(q1, t)
            q.y -= sag * 4 * t * (1 - t)
            out.append(q)
    out.append(pts[-1])
    p.tube(out, r, color, mat, seg=6, exact=True, curve=2, vary=.04)


def pipe(p, pts, r, color, clamps=(), clamp_c='3a3d44', mat='Metal', flanges=(), curve=3, **kw):
    """A pipe through points with clamp bands at the given points (pos, axis) and flanged joints."""
    p.tube(pts, r, color, mat, curve=curve, seg=kw.pop('seg', 12), exact=True, **kw)
    for q, ax in clamps:
        p.cyl(r * 1.22, r * .9, clamp_c, 'Metal', matrix=facing(q, ax), seg=8, bevel=r * .1)
    for q, ax in flanges:
        p.cyl(r * 1.55, r * .5, color, 'Metal', matrix=facing(q, ax), seg=8, bevel=r * .12)
        for k in range(6):
            a_ = math.radians(30 + k * 60)
            m = facing(q, ax) @ Matrix.Translation((math.cos(a_) * r * 1.3, 0, math.sin(a_) * r * 1.3))
            p.cyl(r * .14, r * .62, '5a5e64', 'Metal', matrix=m, seg=5, caps=False)


def conduit(p, pts, r=.02, color='7a7f86', every=.6, sharp=True):
    """Electrical conduit: straight runs, round elbows, saddle clips."""
    p.tube(pts, r, color, 'Metal', curve=0 if sharp else 2, seg=8, exact=True)
    P = [Vector(q) for q in pts]
    for a, b in zip(P, P[1:]):
        d = b - a
        n = int(d.length / every)
        for i in range(1, n + 1):
            q = a.lerp(b, i / (n + 1))
            p.cyl(r * 1.3, r * 1.4, '4a4f57', 'Metal', matrix=facing(q, d), seg=8)
    for q in P[1:-1]:
        bulb(p, q, r * 1.15, color, (0, 1, 0), mat='Metal', seg=8)


def junction(p, Mx, w=.18, h=.22, d=.08, color='7a7f86'):
    """A small electrical box on a wall (face +Z of Mx)."""
    wbox(p, (w, h, d), color, 'Metal', matrix=Mx @ Matrix.Translation((0, 0, d / 2)), bevel=B_S, cell=0, chip=.3)
    p.box((w * .82, h * .82, .006), mixc(col(color), (1, 1, 1), .12), 'Metal', matrix=Mx @ Matrix.Translation((0, 0, d + .002)), bevel=.002)
    for x in (-1, 1):
        for y in (-1, 1):
            p.cyl(.008, .006, '3a3d44', 'Metal', seg=6, matrix=Mx @ Matrix.Translation((x * w * .36, y * h * .36, d + .006)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))


# ------------------------------------------------------------------ panels and sheet metal
def vent(p, w, h, Mx, n=5, color='4a4f57', slat='3a3d44', depth=.04):
    """A louvred vent: a frame and angled slats over a dark recess (face +Z)."""
    p.box((w, h, .01), '15151a', 'Metal', matrix=Mx @ Matrix.Translation((0, 0, .001)), bevel=0, vary=0)
    for y, hh, ww in ((h / 2, .03, w + .03), (-h / 2, .03, w + .03)):
        p.box((ww, hh, depth), color, 'Metal', matrix=Mx @ Matrix.Translation((0, y, depth / 2)), bevel=B_XS)
    for x in (-w / 2, w / 2):
        p.box((.03, h, depth), color, 'Metal', matrix=Mx @ Matrix.Translation((x, 0, depth / 2)), bevel=B_XS)
    for i in range(n):
        y = -h / 2 + (i + .5) * h / n
        p.box((w - .01, h / n * 1.1, .006), slat, 'Metal', matrix=Mx @ Matrix.Translation((0, y, depth * .55)) @ Matrix.Rotation(math.radians(-40), 4, 'X'), bevel=0)


def grille(p, w, h, Mx, n=6, r=.006, color='3a3d44'):
    """Round-bar grille (face +Z)."""
    for i in range(n):
        x = -w / 2 + (i + .5) * w / n
        p.cyl(r, h, color, 'Metal', seg=6, matrix=Mx @ Matrix.Translation((x, 0, r)))


def corrugated(p, w, h, Mx, color, pitch=.12, amp=.025, th=.008, mat='Metal', rows=1, vary=.04, colorfn=None, rib_h=False, trap=False):
    """A corrugated sheet w wide (x) and h tall (y), waves along x, front facing +Z, both sides solid. trap: box-section."""
    nx = max(2, int(round(w / pitch * (4 if trap else 6))))
    ny = max(1, rows)
    vs, fs = [], []
    def z_at(x):
        if trap:
            t = round((x / pitch) * 4) % 4
            return amp if t in (2, 3) else 0
        return amp * .5 * (1 - math.cos(2 * math.pi * x / pitch))
    for side, dz in ((0, 0), (1, -th)):
        for j in range(ny + 1):
            y = -h / 2 + h * j / ny
            for i in range(nx + 1):
                x = -w / 2 + w * i / nx
                vs.append((x, y, z_at(x + w / 2) + dz - amp / 2))
    row = nx + 1
    per = row * (ny + 1)
    for side in (0, 1):
        o = side * per
        for j in range(ny):
            for i in range(nx):
                q = [o + j * row + i, o + j * row + i + 1, o + (j + 1) * row + i + 1, o + (j + 1) * row + i]
                fs.append(q if side == 0 else q[::-1])
    for j in (0, ny):  # top and bottom edges
        for i in range(nx):
            a, b = j * row + i, j * row + i + 1
            q = [a, b, per + b, per + a]
            fs.append(q[::-1] if j == 0 else q)
    for i in (0, nx):
        for j in range(ny):
            a, b = j * row + i, (j + 1) * row + i
            q = [a, b, per + b, per + a]
            fs.append(q if i == 0 else q[::-1])
    n0 = len(p.bm.faces)
    p.poly(vs, fs, color, mat, matrix=Mx, recalc=False, vary=vary, smooth=not trap, colorfn=colorfn)
    return n0


def chips(p, Mx, w, h, n, color=BARE, size=(.03, .09), seed=0, mat='Metal'):
    """Flakes of bare metal on a flat painted face (face +Z of Mx, w*h area)."""
    r = random.Random(seed)
    for _ in range(n):
        cx, cy = r.uniform(-w / 2, w / 2), r.uniform(-h / 2, h / 2)
        s = r.uniform(*size)
        k = r.randint(5, 7)
        pts = []
        for i in range(k):
            a = 2 * math.pi * i / k + r.uniform(-.3, .3)
            rr = s * r.uniform(.45, 1)
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr * r.uniform(.5, 1), .0025))
        pts = [(max(-w / 2, min(w / 2, x)), max(-h / 2, min(h / 2, y)), z) for x, y, z in pts]
        p.poly(pts, [tuple(range(k))], color, mat, matrix=Mx, recalc=False, vary=.08, smooth=False)


def streak(p, Mx, length, width, top, base, n=4, seed=0):
    """A rust/grime run down a vertical face: tapered, fading from `top` to `base` (face +Z of Mx, runs down -Y)."""
    r = random.Random(seed)
    tc, bc = col(top), col(base)
    vs, fs = [], []
    for i in range(n + 1):
        t = i / n
        ww = width * (1 - .75 * t) * r.uniform(.85, 1.1)
        x0 = r.uniform(-.01, .01) * t
        vs += [(x0 - ww / 2, -length * t, .003), (x0 + ww / 2, -length * t, .003)]
    for i in range(n):
        fs.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    def cf(c, fc):
        t = min(1, -c.y / length)
        return mixc(tc, bc, t ** .7)
    p.poly(vs, fs, top, 'Paint', matrix=Mx, recalc=False, vary=0, colorfn=cf, smooth=False)


def stripes(p, w, h, Mx, n=6, th=.02, mat='Paint', ink='2b2a2e', haz='e9b93a', worn=0.0, seed=0, bevel=.004):
    """Hazard stripes on a plate facing +Z. worn knocks some yellow back towards the ink."""
    r = random.Random(seed)
    p.box((w, h, th), ink, mat, matrix=Mx, bevel=bevel)
    sw = w / n
    hz = col(haz)
    for i in range(n):
        x = -w / 2 + (i + .5) * sw
        k = 1 - worn * r.random() * .35
        c = tuple(v * k for v in hz)
        z = th / 2 + .001
        p.poly([(x - sw * .25 - h * .3, -h / 2, z), (x + sw * .25 - h * .3, -h / 2, z),
                (x + sw * .25 + h * .3, h / 2, z), (x - sw * .25 + h * .3, h / 2, z)],
               [(0, 1, 2, 3)], c, mat, matrix=Mx, recalc=False, vary=0)
    # clip the parallelograms that overhang the ends with ink end caps
    for s in (-1, 1):
        p.box((h * .65, h, th + .004), ink, mat, matrix=Mx @ Matrix.Translation((s * (w / 2 - h * .3), 0, 0)), bevel=bevel)


def warning(p, Mx, s=.22, color='e9b93a', ink='2b2a2e', glyph='!'):
    """A triangular warning decal (face +Z)."""
    h = s * math.sqrt(3) / 2
    tri = [(-s / 2, -h / 3), (s / 2, -h / 3), (0, h * 2 / 3)]
    p.prism(tri, .008, ink, 'Paint', matrix=Mx @ Matrix.Translation((0, 0, .004)), bevel=.003)
    t2 = [(x * .8, y * .8 - .002) for x, y in tri]
    p.prism(t2, .004, color, 'Paint', matrix=Mx @ Matrix.Translation((0, 0, .009)))
    label(p, glyph, s * .5, ink, Mx @ Matrix.Translation((0, -h * .07, .0115)), depth=.003)


def _text_bm(p, txt, size, depth, font='Fredoka-SemiBold.ttf'):
    """lib.Part.text builds and merges in one go; this returns the bmesh so it can be placed with a matrix."""
    import bpy, os
    from lib import ROOT
    cu = bpy.data.curves.new('t', 'FONT')
    cu.body, cu.size, cu.align_x, cu.align_y, cu.extrude, cu.resolution_u = txt, size, 'CENTER', 'CENTER', depth / 2, 1 if size < .2 else 2
    cu.font = bpy.data.fonts.load(os.path.join(ROOT, 'game', 'Assets', 'Fonts', font), check_existing=True)
    ob = bpy.data.objects.new('t', cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    b = bmesh.new()
    b.from_mesh(me)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return b


def label(p, txt, size, color, Mx, depth=.006, mat='Paint', font='Fredoka-SemiBold.ttf'):
    """Raised lettering reading on the +Z face of Mx."""
    p.add(_text_bm(p, txt, size, depth, font), color, mat, matrix=Mx @ Matrix.Translation((0, 0, depth / 2)) @ Matrix.Rotation(math.pi, 4, 'Y'),
          vary=0, smooth=False)


def lightbox(p, w, h, d, Mx, text, tsize, tcol='ffcf6a', face='2b2a2e', frame='2b2a2e', font='Fredoka-SemiBold.ttf', glow_face=None, bulbs=0, bulb_c='ffd890'):
    """A sign box: a steel frame, a face, raised glowing letters, optional marquee bulbs round the edge (face +Z)."""
    wbox(p, (w, h, d), frame, 'Metal', matrix=Mx, bevel=B_M, cell=.4, chip=.3)
    if glow_face:
        p.box((w - .08, h - .08, .01), glow_face, 'Emit', matrix=Mx @ Matrix.Translation((0, 0, d / 2 + .002)), bevel=0, vary=0)
    else:
        p.box((w - .08, h - .08, .01), face, 'Paint', matrix=Mx @ Matrix.Translation((0, 0, d / 2 + .002)), bevel=0, vary=0)
    # a lip round the face
    for y in (-1, 1):
        p.box((w, .035, .03), frame, 'Metal', matrix=Mx @ Matrix.Translation((0, y * (h / 2 - .0175), d / 2 + .012)), bevel=B_XS)
    for x in (-1, 1):
        p.box((.035, h, .03), frame, 'Metal', matrix=Mx @ Matrix.Translation((x * (w / 2 - .0175), 0, d / 2 + .012)), bevel=B_XS)
    if text:
        label(p, text, tsize, tcol, Mx @ Matrix.Translation((0, 0, d / 2 + .007)), depth=.025, mat='Emit', font=font)
    if bulbs:
        per = 2 * (w + h)
        k = 0
        for i in range(bulbs):
            t = i / bulbs * per
            if t < w:
                x, y = -w / 2 + t, h / 2 + .045
            elif t < w + h:
                x, y = w / 2 + .045, h / 2 - (t - w)
            elif t < 2 * w + h:
                x, y = w / 2 - (t - w - h), -h / 2 - .045
            else:
                x, y = -w / 2 - .045, -h / 2 + (t - 2 * w - h)
            bulb(p, Mx @ Vector((x, y, d * .2)), .024, bulb_c if k % 3 else 'fff4d8', Mx.to_3x3() @ Vector((0, 0, 1)))
            k += 1


def sticker(p, Mx, w, h, color, mat='Paper', rot=0):
    p.box((w, h, .003), color, mat, matrix=Mx @ Matrix.Rotation(math.radians(rot), 4, 'Z') @ Matrix.Translation((0, 0, .0015)), bevel=0, vary=.04)


def handle(p, a, b, nrm, r=.016, off=.06, color='3a3d44'):
    """A U-shaped grab handle standing off a face."""
    a, b, n = Vector(a), Vector(b), Vector(nrm).normalized()
    p.tube([a, a + n * off, b + n * off, b], r, color, 'Metal', seg=8, exact=True, curve=0)
    for q in (a, b):
        p.cyl(r * 1.8, .01, color, 'Metal', seg=8, matrix=facing(q + n * .005, n))


def hinge(p, a, axis, length, r=.025, color='3a3d44', knuckles=3):
    axis = Vector(axis).normalized()
    a = Vector(a)
    for i in range(knuckles):
        t = (i + .5) / knuckles
        p.cyl(r, length / knuckles * .92, color, 'Metal', seg=8, bevel=r * .2, matrix=facing(a + axis * (t - .5) * length, axis))


def ground_grime(model, floor=0.0, height=.45, k=.35, dust=.06):
    """Darken everything near the floor and dust the up-facing faces a little (applied to a whole model)."""
    dc = hexc('c8b9a0')
    for p in model.parts:
        skip = {i for i, n in enumerate(p.mats) if n in ('Emit', 'Glass', 'Screen')}
        for f in p.bm.faces:
            if f.material_index in skip:
                continue
            up = f.normal.y
            for l in f.loops:
                c = l[p.col]
                rgb = (c[0], c[1], c[2])
                y = l.vert.co.y - floor
                if 0 <= y < height or (y < 0 and y > -.05):
                    t = (1 - max(0, y) / height) ** 1.6
                    rgb = mixc(rgb, (rgb[0] * .62, rgb[1] * .56, rgb[2] * .5), k * t)
                if up > .7 and dust:
                    rgb = mixc(rgb, dc, dust * up)
                l[p.col] = (*rgb, c[3])


def slab(p, outline, depth, color, mat='Metal', matrix=None, pos=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, **kw):
    """Extrude a (possibly concave) XY outline along Z, centred, caps triangulated so any importer gets them right."""
    b = bmesh.new()
    f = b.faces.new([b.verts.new((x, y, -depth / 2)) for x, y in outline])
    ex = bmesh.ops.extrude_face_region(b, geom=[f])
    bmesh.ops.translate(b, verts=[v for v in ex['geom'] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, depth))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if bevel:
        es = [e for e in b.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .5]
        bmesh.ops.bevel(b, geom=es, offset=bevel, segments=1, profile=.5, affect='EDGES', clamp_overlap=True)
    bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4], quad_method='BEAUTY', ngon_method='EAR_CLIP')
    n0 = len(p.bm.faces)
    p.add(b, color, mat, rot, pos, matrix=matrix, smooth=kw.pop('smooth', False), **kw)
    return n0


def gauge(p, Mx, r=.13, face='e8dcc0', rim='c9a24a', needle='a4483c', ang=-30):
    """A pressure gauge facing +Z: brass bezel, cream dial with ticks, red needle, glass."""
    p.lathe([(r * 1.08, 0), (r * 1.08, r * .4), (r * .95, r * .45)], '3a3d44', 'Metal', matrix=Mx @ Matrix.Rotation(math.pi / 2, 4, 'X'), seg=16, exact=True)
    p.torus(r, r * .14, rim, 'Metal', matrix=Mx @ Matrix.Translation((0, 0, r * .46)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), seg=16, rs=5, exact=True)
    p.cyl(r * .93, .004, face, 'Paint', matrix=Mx @ Matrix.Translation((0, 0, r * .45)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), seg=16, vary=0)
    for k in range(7):
        a = math.radians(225 - k * 45)
        q = Vector((math.cos(a) * r * .72, math.sin(a) * r * .72, r * .45 + .003))
        m = Mx @ Matrix.Translation(q) @ Matrix.Rotation(a - math.pi / 2, 4, 'Z')
        p.box((.006, r * (.18 if k % 2 == 0 else .1), .003), '2b2a2e' if k < 5 else 'c43a2a', 'Paint', matrix=m, bevel=0, vary=0)
    a = math.radians(ang)
    p.box((.008, r * .78, .004), needle, 'Paint', matrix=Mx @ Matrix.Translation((0, 0, r * .45 + .006)) @ Matrix.Rotation(-a, 4, 'Z') @ Matrix.Translation((0, r * .3, 0)), bevel=0, vary=0)
    p.cyl(r * .08, .01, '2b2a2e', 'Metal', matrix=Mx @ Matrix.Translation((0, 0, r * .45 + .006)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), seg=8)
    p.lathe([(0, r * .1), (r * .9, .0)], 'cfe3e8', 'Glass', matrix=Mx @ Matrix.Translation((0, 0, r * .48)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), seg=16, exact=True, vary=0)


def handwheel(p, Mx, r=.12, color='a4483c', spokes=4):
    """A valve handwheel facing +Z on a stem."""
    p.cyl(.018, r * .8, '5a5e64', 'Metal', matrix=Mx @ Matrix.Translation((0, 0, r * .4)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), seg=8)
    p.torus(r, r * .13, color, 'Paint', matrix=Mx @ Matrix.Translation((0, 0, r * .8)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), seg=20, rs=6, exact=True)
    for k in range(spokes):
        a = math.pi * k / spokes
        p.box((r * 2, r * .12, r * .1), color, 'Paint', matrix=Mx @ Matrix.Translation((0, 0, r * .8)) @ Matrix.Rotation(a, 4, 'Z'), bevel=0)
    p.cyl(r * .22, r * .3, color, 'Paint', matrix=Mx @ Matrix.Translation((0, 0, r * .8)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), seg=10)


def cagelamp(p, pos, r=.07, glow='ffcf7a', cage='3a3d44', up=(0, 1, 0)):
    """A bulkhead lamp: a base, a glowing bulb, a wire cage."""
    m = facing(pos, up)
    p.cyl(r * 1.2, r * .5, cage, 'Metal', matrix=m @ Matrix.Translation((0, r * .25, 0)), seg=8, bevel=r * .1)
    p.lathe([(0, r * 1.15), (r * .55, r * 1.0), (r * .82, r * .6), (r * .85, r * .2), (r * .6, 0)], glow, 'Emit', matrix=m @ Matrix.Translation((0, r * .45, 0)), seg=8, exact=True, vary=0)
    for k in range(2):
        a = math.pi * k / 2
        p.torus(r * 1.02, r * .07, cage, 'Metal', matrix=m @ Matrix.Translation((0, r * .55, 0)) @ Matrix.Rotation(a, 4, "Y") @ Matrix.Rotation(-math.pi / 2, 4, "X"),
                seg=8, rs=4, arc=.5, exact=True)
    p.torus(r * 1.02, r * .08, cage, 'Metal', matrix=m @ Matrix.Translation((0, r * 1.1, 0)), seg=14, rs=4, exact=True)


def bulb(p, pos, r, color, up=(0, 1, 0), mat='Emit', seg=6):
    """A cheap round bulb (a lathe, not an icosphere)."""
    p.lathe([(0, r), (r * .9, r * .35), (r * .8, -r * .45), (r * .4, -r * .8)], color, mat, matrix=facing(pos, up), seg=seg, exact=True, vary=0)
