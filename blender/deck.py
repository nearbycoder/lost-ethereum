"""The work deck at the edge of the landfill, and everything standing on it.

blender -b -P blender/deck.py </dev/null
DECK_ONLY=Burner,Kiosk blender -b -P blender/deck.py </dev/null   (just those, no sheet; for iterating)

Unity finds these sub-parts by name, so keep them: Burner/Hatch, Terminal/Screen (Screen material, .62 x .46 glass
mapped by position), Kiosk/Sign, Lift/Cage, Wreck/Hatch. Turbine/Rotor and Billboard/Face are kept for animation.
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
import deck_detail as dd
from deck_detail import (M, facing, onto, wbox, wcyl, wear, heat, repaint, gradient, rivet, rivets, bolt, bolts_rect, weld, seam,
                         cable, pipe, conduit, junction, vent, grille, corrugated, chips, streak, warning, label, lightbox, sticker,
                         handle, hinge, ground_grime, slab, gauge, handwheel, cagelamp, B_XS, B_S, B_M, B_L, B_XL, BARE, RUSTC, RUSTD, SOOT)

reset()
R = random.Random(11)

CONC, CONCD, STEEL, STEELD, INK = 'a3a19b', '85837d', '8a9098', '4a4f57', '2b2a2e'
RUST, CREAM, TEAL, MUSTARD, BRICK, NAVY = 'b8643a', 'e8dcc0', '3f8f8a', 'd9a43a', 'a4483c', '34486b'
ETH, ETHD, PLUM, CORAL, MINT, WOOD, WOODD = '6f63d9', '4a4199', '5b3f6e', 'e77a5f', '8fc9a8', 'a8703c', '6b4527'
HAZ = 'e9b93a'
AMBER = 'ffc46a'   # sodium lamps
BRASS = 'c9a24a'
RIV = '5c6068'     # rivet heads on dark steel

ONLY = set(filter(None, os.environ.get('DECK_ONLY', '').split(',')))
BUILD = []


def model(name):
    def deco(fn):
        BUILD.append((name, fn))
        return fn
    return deco


def hz(p, w, h, at, rot=(0, 0, 0), n=6, th=.02, worn=.6, seed=0):
    """Hazard stripes on a plate facing +Z (rotated by rot)."""
    dd.stripes(p, w, h, M(at, rot), n=n, th=th, ink=INK, haz=HAZ, worn=worn, seed=seed)


def ring_rivets(p, c, R_, z, n, axis='z', r=.016, color=RIV, a0=0, arc=(0, 360)):
    """Rivets round a drum of radius R_ (axis z: drum along Z centred at c=(x,y))."""
    for k in range(n):
        a = math.radians(arc[0] + (arc[1] - arc[0]) * (k + .5) / n + a0)
        nrm = Vector((math.cos(a), math.sin(a), 0))
        q = Vector((c[0], c[1], z)) + nrm * R_
        rivet(p, q, nrm, r, color)


# ================================================================ the burner
@model('Burner')
def burner():
    m = Model('Burner', 'Deck', ao=.8, aodist=1.2)
    F = 1.22
    DRUM, DRUMD = '4f5b68', '3a414c'
    # --- brick plinth with a steel kerb round the top
    m.box((3.24, .64, 1.94), '4a3a34', 'Rock', pos=(0, .33, .25), bevel=0)  # mortar core
    m.box((3.3, .64, .06), '7c3a30', 'Rock', pos=(0, .33, -.73), bevel=.01, vary=.02)  # rendered back
    rows, bh = 4, .16
    faces = ((3.3, 'x', 1.25, 1), (2.0, 'z', 1.65, 1), (2.0, 'z', -1.65, -1))  # the back hides under the drum
    for j in range(rows):
        y = .02 + bh / 2 + j * bh
        for L, axis, fixed, sgn in faces:
            n = int(L / .54)
            bw = L / n
            off = (j % 2) * bw / 2
            for i in range(n + (j % 2)):
                a, b = -L / 2 + i * bw - off, -L / 2 + (i + 1) * bw - off
                a, b = max(a, -L / 2), min(b, L / 2)
                if b - a < .06:
                    continue
                c = (a + b) / 2
                tone = mixc(hexc(BRICK), hexc('7c3328'), R.random() * .7)
                if R.random() < .12:
                    tone = mixc(tone, hexc('c98a6a'), .35)
                d = fixed - sgn * .03
                if axis == 'x':
                    m.box((b - a - .014, bh - .016, .07), tone, 'Rock', pos=(c, y, d), bevel=.01, vary=.06)
                else:
                    m.box((.07, bh - .016, b - a - .014), tone, 'Rock', pos=(d, y, c + .25), bevel=.01, vary=.06)
    # steel angle kerb along the top edge
    for z, w in ((1.26, 3.34), (-.76, 3.34)):
        wbox(m, (w, .06, .05), STEELD, 'Metal', pos=(0, .69, z), bevel=B_S, chip=.5, rust=.4, cell=.4)
    for x in (-1.66, 1.66):
        wbox(m, (.05, .06, 2.04), STEELD, 'Metal', pos=(x, .69, .25), bevel=B_S, chip=.5, rust=.4, cell=.4)
    # a vent in the plinth front and a cleanout door at the back
    vent(m, .7, .26, M((0, .33, 1.257)), n=4, color=STEELD)
    wbox(m, (.5, .34, .04), DRUMD, 'Metal', pos=(.8, .36, -.8), bevel=B_S, chip=.4, cell=0)
    handle(m, (.68, .36, -.82), (.92, .36, -.82), (0, 0, -1), r=.012, off=.04)
    # --- saddles the drum sits in
    for z in (-1.05, .55):
        yt = lambda x: 1.95 - math.sqrt(1.25 ** 2 - x * x) + .015
        out = [(-1.1, .66), (1.1, .66), (1.1, yt(1.0))] + [(x / 10, yt(x / 10)) for x in range(10, -11, -2)] + [(-1.1, yt(1.0))]
        n0 = slab(m, out, .14, PLUM, 'Metal', pos=(0, 0, z), bevel=.01)
        wear(m, n0, .011, chip=.5, rust=.3)
        wbox(m, (2.3, .05, .34), PLUM, 'Metal', pos=(0, .725, z), bevel=B_S, chip=.4, cell=.4)
        for x in (-1, 1):
            for dz in (-.11, .11):
                bolt(m, (x, .75, z + dz), (0, 1, 0), .02, RIV)
        for s in (-1, 1):  # gussets
            slab(m, [(-.16, 0), (.16, 0), (0, .2)], .03, PLUM, 'Metal', matrix=M((s * .85, .75, z), (0, 90, 0)))
    # --- the boiler drum lying on its side, mouth facing +Z
    prof = [(1.235, -1.3)] + [(1.25, -1.3 + k * .2) for k in range(1, 13)] + [(1.25, 1.3)]
    n0 = len(m.bm.faces)
    m.lathe(prof, DRUM, 'Metal', pos=(0, 1.95, -.1), rot=(90, 0, 0), seg=36, exact=True)
    wear(m, n0, 0, mottle=.07, seed=3)
    def drum_tone(f, l, rgb):
        y = l.vert.co.y
        if y < 1.3:  # rust and grime gathering low on the drum
            k = (1.3 - y) / .6
            rgb = mixc(rgb, hexc('6b4a3a'), min(.55, k * .55) * (.6 + .4 * noise.noise(l.vert.co * 2.3)))
        if y > 2.9:  # soot from the stack
            rgb = mixc(rgb, hexc(SOOT), min(.45, (y - 2.9) * 1.4))
        return rgb
    repaint(m, n0, drum_tone)
    # back end: a shallow riveted dome with an inspection hatch
    m.lathe([(0, .1), (.5, .085), (.95, .045), (1.2, .008), (1.26, 0), (1.26, -.05)], DRUMD, 'Metal', pos=(0, 1.95, -1.4), rot=(-90, 0, 0), seg=36, exact=True)
    for i in range(20):
        a = 2 * math.pi * (i + .5) / 20
        rivet(m, (math.cos(a) * 1.2, 1.95 + math.sin(a) * 1.2, -1.41), (0, 0, -1), .016, RIV)
    mh = M((0, 1.95, -1.49), (0, 180, 0))
    m.cyl(.36, .06, DRUMD, 'Metal', matrix=mh @ Matrix.Rotation(math.pi / 2, 4, 'X'), bevel=.012, seg=8)
    for k in range(8):
        a = 2 * math.pi * k / 8
        rivet(m, mh @ Vector((math.cos(a) * .31, math.sin(a) * .31, .03)), (0, 0, -1), .02, RIV)
    handle(m, (-.12, 1.95, -1.52), (.12, 1.95, -1.52), (0, 0, -1), r=.014, off=.05)
    # riveted strap bands round the drum
    for z in (-1.2, -.4, .4, 1.13):
        m.lathe([(1.245, -.06), (1.28, -.05), (1.28, .05), (1.245, .06)], DRUMD, 'Metal', pos=(0, 1.95, z), rot=(90, 0, 0), seg=36, exact=True)
        if z < 1:
            ring_rivets(m, (0, 1.95), 1.282, z, 18, r=.017, a0=3)
    # longitudinal seam with a rivet row along the top-left of the drum
    a = math.radians(118)
    nrm = Vector((math.cos(a), math.sin(a), 0))
    for z0, z1 in ((-1.14, -.46), (-.34, .34), (.46, 1.07)):
        rivets(m, Vector((0, 1.95, z0)) + nrm * 1.252, Vector((0, 1.95, z1)) + nrm * 1.252, 7, nrm, .015, RIV)
    # a riveted patch plate on the right flank, and its rust bloom
    a = math.radians(-12)
    nrm = Vector((math.cos(a), math.sin(a), 0))
    pm = onto(Vector((0, 1.95, -.85)) + nrm * 1.255, nrm)
    wbox(m, (.42, .5, .02), '6a5a7a', 'Metal', matrix=pm, bevel=.006, cell=.2, chip=.5, rust=.6)
    for x in (-.17, .17):
        for y in (-.21, 0, .21):
            rivet(m, pm @ Vector((x, y, .012)), nrm, .013, RIV)
    streak(m, pm @ Matrix.Translation((.05, -.25, .012)), .45, .12, RUSTC, DRUM, seed=4)
    # --- front facade round the mouth
    FACE = '3a3f48'
    for size, pos in (((2.4, .5, .12), (0, 2.95, F)), ((2.4, .9, .12), (0, .95, F))):
        wbox(m, size, FACE, 'Metal', pos=pos, bevel=B_M, cell=.25, chip=.45, rust=.3)
    for s in (-1, 1):
        wbox(m, (.55, 1.3, .12), FACE, 'Metal', pos=(s * .93, 2.05, F), bevel=B_M, cell=.25, chip=.45, rust=.3)
    # bezel round the mouth
    for size, pos in (((1.5, .1, .1), (0, 2.75, F + .1)), ((.1, 1.5, .1), (-.7, 2.05, F + .1)), ((.1, 1.5, .1), (.7, 2.05, F + .1))):
        wbox(m, size, '5a5e66', 'Metal', pos=pos, bevel=B_S, cell=.2, chip=.6)
    for x, y in ((-.7, 2.75), (.7, 2.75), (-.7, 1.35), (.7, 1.35)):
        bolt(m, (x, y, F + .15), (0, 0, 1), .022, RIV)
    for s in (-1, 1):
        rivets(m, (s * .7, 1.55, F + .15), (s * .7, 2.55, F + .15), 5, (0, 0, 1), .014, RIV)
        rivets(m, (s * 1.12, .6, F + .06), (s * 1.12, 3.12, F + .06), 9, (0, 0, 1), .015, RIV)
    rivets(m, (-.95, 3.13, F + .06), (.95, 3.13, F + .06), 9, (0, 0, 1), .015, RIV)
    rivets(m, (-1.0, .58, F + .06), (1.0, .58, F + .06), 9, (0, 0, 1), .015, RIV)
    # soot licking up from the mouth
    n0f = 0
    # hazard bands above and below the mouth
    hz(m, 2.3, .2, (0, 2.95, F + .07), n=9, seed=1)
    hz(m, 2.3, .2, (0, 1.18, F + .07), n=9, seed=2)
    # kick plate: stencils and a warning
    label(m, 'HOT', .2, HAZ, M((-.55, .82, F + .06)), depth=.004, font='Bungee-Regular.ttf')
    warning(m, M((.55, .84, F + .062)), s=.26, color=HAZ, ink=INK, glyph='!')
    for s in (-1, 1):
        chips(m, M((s * .9, .8, F + .062)), .4, .4, 4, seed=7 + s)
        chips(m, M((s * .85, 3.05, F + .062)), .5, .2, 3, seed=9 + s)
    streak(m, M((-.98, 1.0, F + .062)), .45, .1, RUSTC, FACE, seed=1)
    streak(m, M((1.02, 2.45, F + .062)), .7, .09, RUSTC, FACE, seed=2)
    streak(m, M((.25, 3.08, F + .062)), .3, .08, RUSTD, FACE, seed=3)
    # big gauges either side of the mouth
    gauge(m, M((-.95, 2.3, F + .06)), r=.15, ang=-20)
    gauge(m, M((.95, 2.3, F + .06)), r=.15, ang=55)
    # the loading shelf under the mouth
    sh = M((0, 1.42, F + .15), (-12, 0, 0))
    wbox(m, (1.4, .1, .5), STEEL, 'Metal', matrix=sh, bevel=B_S, cell=.2, chip=.6)
    for s in (-1, 1):
        m.box((.05, .08, .5), STEELD, 'Metal', matrix=sh @ Matrix.Translation((s * .68, .08, 0)), bevel=B_XS)
        slab(m, [(0, 0), (0, -.3), (.32, 0)], .04, STEELD, 'Metal', matrix=M((s * .55, 1.36, F + .07), (0, -90, 0)))
    for i in range(6):  # tread bars
        m.box((1.2, .012, .03), '9aa0a6', 'Metal', matrix=sh @ Matrix.Translation((0, .056, -.18 + i * .075)), bevel=0)
    # --- the hot throat, lined with firebrick that glows hotter the deeper it goes
    def glow(t):
        return mixc(mixc(hexc('2a0a04'), hexc('9a2a0a'), min(1, t * 1.6)), hexc('ff8a2a'), max(0, t - .45) * 1.6)
    for size, pos in (((.03, 1.36, 1.62), (-.665, 2.05, F - .86)), ((.03, 1.36, 1.62), (.665, 2.05, F - .86)),
                      ((1.36, .03, 1.62), (0, 2.715, F - .86)), ((1.36, .03, 1.62), (0, 1.385, F - .86)), ((1.36, 1.36, .03), (0, 2.05, F - 1.66))):
        m.box(size, '1a0804', 'Emit', pos=pos, bevel=0, vary=0)  # the mortar behind the firebrick
    # walls: (axis along which bricks lie, fixed coord)
    for wall in ('L', 'R', 'T', 'B'):
        for j in range(4):
            for i in range(8):
                d0 = .04 + i * .2 + (j % 2) * .1
                if d0 + .19 > 1.6:
                    continue
                t = (d0 + .095) / 1.6
                c = glow(t)
                c = tuple(v * R.uniform(.8, 1.1) for v in c)
                z = F - .02 - d0 - .095
                u = -.65 + .1625 + j * .325
                if wall in 'LR':
                    x = -.645 if wall == 'L' else .645
                    m.box((.02, .305, .185), c, 'Emit', pos=(x, 2.05 + u, z), bevel=0, vary=0)
                elif wall == 'T':
                    m.box((.305, .02, .185), c, 'Emit', pos=(u, 2.695, z), bevel=0, vary=0)
    m.box((1.26, 1.26, .04), '3a0c04', 'Emit', pos=(0, 2.05, F - 1.6), bevel=0, vary=0)  # dark mortar between the back bricks
    for i in range(4):
        for j in range(5):
            # the back wall burns hottest by the coals and darkens to deep red above, so the flames read against it
            h = 1 - j / 4
            c = mixc(mixc(hexc('5a1206'), hexc('c8400e'), min(1, h * 1.5)), hexc('ff9a3a'), max(0, h - .6) * 2.2)
            c = tuple(v * R.uniform(.85, 1.08) for v in c)
            m.box((.29, .23, .02), c, 'Emit', pos=(-.47 + i * .31 + (j % 2) * .08 - .04, 1.54 + j * .25, F - 1.57), bevel=0, vary=0)
    # grate bars on the floor, coals between and on top
    for i in range(7):
        m.box((.05, .05, 1.5), '2a2220', 'Metal', pos=(-.54 + i * .18, 1.44, F - .82), bevel=0, vary=0)
    for i in range(16):
        t = R.uniform(.1, 1)
        c = mixc(hexc('ffb050'), hexc('a8300c'), R.random() * (1.1 - t))
        m.box((R.uniform(.1, .24), R.uniform(.06, .14), R.uniform(.1, .22)), c, 'Emit',
              pos=(R.uniform(-.52, .52), 1.49 + R.uniform(0, .07), F - .2 - t * 1.25), rot=(R.uniform(-25, 25), R.uniform(0, 90), R.uniform(-25, 25)), bevel=.02, vary=.1)
    for i in range(6):  # charred junk that hasn't caught yet
        m.box((R.uniform(.12, .26), R.uniform(.04, .1), R.uniform(.1, .2)), '2a2624', 'Rock',
              pos=(R.uniform(-.45, .45), 1.55 + R.uniform(0, .06), F - R.uniform(.35, 1.2)), rot=(R.uniform(-30, 30), R.uniform(0, 180), R.uniform(-30, 30)), bevel=.015, vary=.2)
    m.torus(.09, .025, '2a2624', 'Metal', pos=(.2, 1.56, F - .7), rot=(10, 0, 70), seg=10, rs=4, exact=True)
    # --- pipes: a mustard feed loop on the right, a teal blow-down on the left with a valve
    pr = [(.98, 1.2, -.6), (1.7, 1.2, -.6), (1.7, 2.9, -.6), (1.5, 3.25, -.6), (1.0, 3.25, -.6), (.8, 2.95, -.6)]
    n0 = len(m.bm.faces)
    pipe(m, pr, .1, MUSTARD, curve=2, clamps=[((1.7, 2.0, -.6), (0, 1, 0)), ((1.7, 2.7, -.6), (0, 1, 0))],
         flanges=[((1.35, 1.2, -.6), (1, 0, 0)), ((1.25, 3.25, -.6), (1, 0, 0))])
    wear(m, n0, 0, mottle=.08)
    for y in (2.0, 2.7):
        m.box((.42, .05, .05), STEELD, 'Metal', pos=(1.47, y, -.6), bevel=B_XS)
    pipe(m, [(-1.2, 1.1, 0), (-1.6, 1.1, 0), (-1.6, .3, .6)], .07, TEAL, flanges=[((-1.35, 1.1, 0), (1, 0, 0))])
    handwheel(m, M((-1.62, 1.1, .02), (0, -90, 0)) @ Matrix.Translation((0, 0, .03)), r=.13, color=BRICK)
    # relief valve and whistle on top of the drum
    m.cyl(.07, .2, BRASS, 'Metal', pos=(.55, 3.15, -.25), seg=12, bevel=.01)
    m.lathe([(0, .0), (.05, 0), (.05, .14), (.075, .16), (.075, .2), (0, .21)], BRASS, 'Metal', pos=(.55, 3.24, -.25), seg=12)
    m.beam((.55, 3.4, -.25), (.8, 3.42, -.25), .012, INK, 'Metal')
    dd.bulb(m, (.82, 3.42, -.25), .03, BRICK, mat='Paint')
    # --- the stack: flanged sections, a soot-black throat
    n0 = len(m.bm.faces)
    m.lathe([(.38, 3.06), (.5, 3.06), (.5, 3.22), (.42, 3.26), (.4, 3.3)], STEELD, 'Metal', pos=(0, 0, -.9), seg=24)
    for k in range(8):
        a = 2 * math.pi * (k + .5) / 8
        bolt(m, (math.cos(a) * .46, 3.24, -.9 + math.sin(a) * .46), (0, 1, 0), .018, RIV)
    m.lathe([(.38, 3.28), (.36, 4.4)], '626873', 'Metal', pos=(0, 0, -.9), seg=24, exact=True)
    m.lathe([(.34, 4.48), (.32, 5.6)], '5a606a', 'Metal', pos=(0, 0, -.9), seg=24, exact=True)
    m.lathe([(.31, 5.68), (.3, 6.72)], '535860', 'Metal', pos=(0, 0, -.9), seg=24, exact=True)
    for y, r in ((4.44, .4), (5.64, .37)):
        m.lathe([(r - .06, y - .04), (r, y - .04), (r + .005, y), (r, y + .04), (r - .06, y + .04)], STEELD, 'Metal', pos=(0, 0, -.9), seg=24, exact=True)
    def stack_r(y):
        return .38 - (y - 3.28) / 1.12 * .02 if y < 4.44 else .34 - (y - 4.48) / 1.12 * .02 if y < 5.64 else .31 - (y - 5.68) / 1.04 * .01
    # flared open top with a soot-black inside
    m.lathe([(.3, 6.7), (.36, 6.76), (.44, 6.86), (.44, 6.92), (.38, 6.94), (.26, 6.9), (.25, 6.6), (0, 6.6)], INK, 'Metal', pos=(0, 0, -.9), seg=24)
    def stack_soot(f, l, rgb):
        y = l.vert.co.y
        return mixc(rgb, hexc(SOOT), min(.85, max(0, (y - 5.6) / 1.2)))
    repaint(m, n0, stack_soot)
    # a ladder of rungs up the back of the stack
    for i in range(6):
        y = 3.6 + i * .5
        r = stack_r(y)
        m.tube([(-.12, y, -.9 - r + .005), (-.12, y, -.9 - r - .1), (.12, y, -.9 - r - .1), (.12, y, -.9 - r + .005)], .014, STEELD, 'Metal', seg=6, exact=True)
    # --- the BURN light box over the mouth, with marquee bulbs and two cage lamps
    sm = M((0, 3.55, F - .05))
    lightbox(m, 1.7, .5, .12, sm, 'BURN', .34, 'ffb35a', face='1d1b20', frame=INK, bulbs=18, bulb_c=AMBER)
    for s in (-1, 1):
        wbox(m, (.08, .2, .08), STEELD, 'Metal', pos=(s * .6, 3.22, F - .08), bevel=B_S, cell=0)
        bolt(m, (s * .6, 3.26, F - .03), (0, 0, 1), .015, RIV)
        cagelamp(m, (s * .72, 3.8, F - .05), r=.065, glow=AMBER)
    junction(m, M((-.45, 3.25, .2), (-90, 0, 0)), w=.2, h=.16, d=.08)
    conduit(m, [(-.45, 3.33, .2), (-.45, 3.33, .75), (-.45, 3.42, 1.05)], r=.018)
    # a stencilled ID on the right flank
    a = math.radians(5)
    nrm = Vector((math.cos(a), math.sin(a), 0))
    pl = onto(Vector((0, 2.15, .05)) + nrm * 1.252, nrm)
    m.box((.36, .16, .012), BRASS, 'Metal', matrix=pl, bevel=.004)
    for x in (-.15, .15):
        rivet(m, pl @ Vector((x, 0, .006)), nrm, .01, '8a6a2a')
    for k in range(3):
        m.box((.22 - k * .05, .014, .004), '6a4a1a', 'Metal', matrix=pl @ Matrix.Translation((0, .04 - k * .035, .007)), bevel=0)
    ground_grime(m, floor=0, height=.4, k=.3)
    # --- the hatch over the mouth (Unity swings it open on its hinge)
    hatch = m.part('Hatch', pivot=(0, 2.7, F + .1))
    wbox(hatch, (1.3, .06, .9), '7a8088', 'Metal', pos=(0, 2.7, F + .52), bevel=B_S, cell=.2, chip=.5, rust=.25)
    for x in (-.45, 0, .45):  # stiffener ribs on top
        hatch.box((.04, .05, .78), STEELD, 'Metal', pos=(x, 2.75, F + .5), bevel=B_XS)
    hatch.box((1.3, .06, .04), STEELD, 'Metal', pos=(0, 2.69, F + .97), bevel=B_XS)  # drip edge
    dd.stripes(hatch, 1.2, .16, M((0, 2.735, F + .86), (-90, 0, 0)), n=7, ink=INK, haz=HAZ, worn=.6, seed=5)
    handle(hatch, (-.18, 2.7, F + .97), (.18, 2.7, F + .97), (0, 0, 1), r=.014, off=.06)
    for x in (-.6, .6):
        for z in (.2, .7):
            rivet(hatch, (x, 2.733, F + z), (0, 1, 0), .013, RIV)
    for x in (-.36, .36):  # its own hinge knuckles
        hatch.cyl(.045, .26, STEELD, 'Metal', pos=(x, 2.7, F + .1), rot=(0, 0, 90), seg=8, bevel=.006)
    for x in (-.6, 0, .6):  # the frame's knuckles
        m.cyl(.042, .14 if x == 0 else .12, STEELD, 'Metal', pos=(x, 2.7, F + .1), rot=(0, 0, 90), seg=8, bevel=.006)
    m.cyl(.015, 1.36, BARE, 'Metal', pos=(0, 2.7, F + .1), rot=(0, 0, 90), seg=8)
    return m


# ================================================================ the stick reader terminal
@model('Terminal')
def terminal():
    m = Model('Terminal', 'Deck', ao=.75, aodist=.8)
    DESK, DESKD = '6f8478', '55665c'
    # --- steel desk: a drawer pedestal on the left, a tower on the right
    wbox(m, (2.2, .07, .95), DESK, 'Metal', pos=(0, .92, 0), bevel=B_M, cell=.3, chip=.5, rust=.3)
    m.box((2.22, .03, .97), DESKD, 'Metal', pos=(0, .875, 0), bevel=B_XS)  # edge band underneath
    for x in (-1.0, 1.0):
        for z in (-.4, .4):
            wbox(m, (.07, .86, .07), DESKD, 'Metal', pos=(x, .45, z), bevel=B_S, cell=.3, chip=.5, rust=.4)
            m.box((.16, .02, .16), STEELD, 'Metal', pos=(x, .01, z), bevel=B_XS)
            for dx in (-.055, .055):
                bolt(m, (x + dx, .02, z + .055), (0, 1, 0), .01, RIV, washer=False)
        wbox(m, (.06, .06, .8), DESKD, 'Metal', pos=(x, .16, 0), bevel=B_S, cell=0, chip=.5)
    wbox(m, (2.0, .06, .06), DESKD, 'Metal', pos=(0, .16, -.4), bevel=B_S, cell=0, chip=.5)
    for x in (-.97, .97):  # corner brackets under the top
        slab(m, [(0, 0), (.16, 0), (0, -.16)], .02, STEELD, 'Metal', matrix=M((x, .875, .4), (0, 90 if x > 0 else -90, 0)))
    # drawer pedestal
    wbox(m, (.55, .74, .82), DESKD, 'Metal', pos=(-.66, .5, -.01), bevel=B_S, cell=.3, chip=.5)
    for k, y in enumerate((.68, .34)):
        wbox(m, (.48, .3, .03), CORAL if k == 0 else 'd06a52', 'Metal', pos=(-.66, y, .415), bevel=B_S, cell=.2, chip=.6, rust=.4)
        handle(m, (-.76, y + .06, .43), (-.56, y + .06, .43), (0, 0, 1), r=.009, off=.03)
        m.box((.12, .05, .004), CREAM, 'Paper', pos=(-.66, y - .04, .432), bevel=0)
    # beige tower
    wbox(m, (.26, .52, .5), 'd8d0bb', 'Plastic', pos=(.55, .3, .05), bevel=B_M, cell=0, chip=0, mottle=.03)
    for y in (.45, .38):
        m.box((.2, .045, .01), 'c8bfa8', 'Plastic', pos=(.55, y, .305), bevel=.003)
        m.box((.1, .006, .004), INK, 'Plastic', pos=(.55, y, .311), bevel=0)
    dd.bulb(m, (.62, .26, .302), .014, MINT, (0, 0, 1))
    dd.bulb(m, (.62, .22, .302), .01, AMBER, (0, 0, 1))
    for i in range(5):
        m.box((.16, .008, .006), 'b8ae96', 'Plastic', pos=(.55, .1 + i * .025, .303), bevel=0)
    m.box((.27, .03, .52), 'a8a08c', 'Plastic', pos=(.55, .025, .05), bevel=.005)
    # --- the CRT: bezel, chin with power button, vents, tapered back
    m.box((.9, .75, .7), 'd8d0bb', 'Plastic', pos=(-.3, 1.35, -.08), bevel=.06, seg=2)
    m.box((.6, .5, .3), 'c8bfa8', 'Plastic', pos=(-.3, 1.32, -.42), bevel=.05, taper=(.9, .9))
    for i in range(6):
        m.box((.012, .3, .006), 'a8a08c', 'Plastic', pos=(-.3 - .24 + i * .06, 1.36, -.573), bevel=0)
    for s in (-1, 1):
        for i in range(5):
            m.box((.006, .03, .3), 'b8ae96', 'Plastic', pos=(-.3 + s * .453, 1.5 - i * .05, -.12), bevel=0)
    # bezel round the glass
    for size, pos in (((.74, .06, .04), (-.3, 1.63, .28)), ((.74, .06, .04), (-.3, 1.11, .28)),
                      ((.06, .58, .04), (-.64, 1.37, .28)), ((.06, .58, .04), (.04, 1.37, .28))):
        m.box(size, 'cfc6b0', 'Plastic', pos=pos, bevel=.012)
    m.box((.64, .48, .02), '15201a', 'Plastic', pos=(-.3, 1.37, .265), bevel=0)  # dark surround behind the glass
    m.box((.8, .1, .02), 'cfc6b0', 'Plastic', pos=(-.3, 1.04, .275), bevel=.008)
    m.cyl(.018, .012, 'b8ae96', 'Plastic', pos=(-.02, 1.04, .29), rot=(90, 0, 0), seg=12)
    dd.bulb(m, (.04, 1.04, .287), .009, MINT, (0, 0, 1))
    for i in range(3):
        m.cyl(.008, .01, 'a8a08c', 'Plastic', pos=(-.6 + i * .04, 1.04, .287), rot=(90, 0, 0), seg=8)
    label(m, 'LUMEN', .035, 'a8a08c', M((-.3, 1.04, .285)), depth=.002)
    # swivel foot
    m.lathe([(.22, 0), (.2, .03), (.12, .05), (.1, .1), (0, .1)], 'c8bfa8', 'Plastic', pos=(-.3, .955, -.08), seg=20)
    # keyboard with key rows, a mouse on a mat
    m.box((.64, .04, .22), 'cfc8b6', 'Plastic', pos=(-.3, .975, .32), rot=(4, 0, 0), bevel=.012)
    for r_ in range(4):
        for k in range(11):
            if r_ == 0 and 3 <= k <= 7:
                if k == 5:
                    m.box((.25, .014, .035), 'e4ddcb', 'Plastic', pos=(-.3, 1.0, .25), rot=(4, 0, 0), bevel=0)
                continue
            c = 'd9a43a' if (r_, k) == (1, 10) else 'c43a2a' if (r_, k) == (3, 0) else 'e4ddcb'
            m.box((.04, .014, .035), c, 'Plastic', pos=(-.3 - .25 + k * .05, 1.0 + r_ * .004, .25 + r_ * .045), rot=(4, 0, 0), bevel=0)
    m.box((.3, .006, .24), PLUM, 'Cloth', pos=(.15, .958, .3), bevel=.002)
    m.lathe([(0, .035), (.028, .03), (.035, .012), (.03, 0)], 'e4ddcb', 'Plastic', pos=(.15, .961, .3), scale=(1, 1, 1.45), seg=12, exact=True)
    cable(m, (.15, .99, .24), (.05, .99, -.3), sag=-.01, r=.005, color='d0c8b4', mat='Plastic')
    # mug
    m.lathe([(0, 0), (.05, 0), (.055, .11), (.048, .11), (.045, .02), (0, .02)], ETH, 'Plastic', pos=(.25, .955, -.2), seg=16, exact=True)
    m.torus(.03, .01, ETH, 'Plastic', pos=(.31, 1.01, -.2), rot=(90, 0, 0), seg=10, rs=4, exact=True)
    m.cyl(.045, .005, '3a2418', 'Plastic', pos=(.25, 1.055, -.2), seg=12)
    # --- the reader: four numbered bays, a sloped hazard-striped front, carry handles
    RD = '3a3d44'
    out = [(-.15, -.08), (.15, -.08), (.15, .06), (.05, .12), (-.15, .12)]
    n0 = slab(m, out, .9, RD, 'Metal', matrix=M((.55, 1.035, .0), (0, -90, 0)), bevel=.012)
    wear(m, n0, .013, chip=.55, rust=.3)
    for i in range(4):
        x = .25 + i * .2
        bay = M((x, 1.135, .1), (-31, 0, 0))
        m.box((.17, .13, .012), '5a5e66', 'Metal', matrix=bay, bevel=.004)
        m.box((.08, .022, .02), '0c0c0e', 'Metal', matrix=bay @ Matrix.Translation((0, .012, .006)), bevel=0)
        m.box((.09, .03, .01), 'a8acb2', 'Metal', matrix=bay @ Matrix.Translation((0, .012, .004)), bevel=.002)
        dd.bulb(m, bay @ Vector((.055, -.04, .01)), .009, MINT if i % 2 == 0 else AMBER, bay.to_3x3() @ Vector((0, 0, 1)))
        m.box((.07, .004, .06), CREAM, 'Paint', pos=(x, 1.157, .0), bevel=0)
        label(m, str(i + 1), .05, INK, M((x, 1.159, .0), (-90, 0, 0)), depth=.004)
    dd.stripes(m, .9, .06, M((.55, .985, .152)), n=7, ink=INK, haz=HAZ, worn=.5, th=.012)
    for s in (-1, 1):
        handle(m, (.55 + s * .45, 1.0, -.05), (.55 + s * .45, 1.0, .08), (s, 0, 0), r=.012, off=.05, color=CORAL)
    conduit(m, [(.95, 1.02, -.12), (1.0, 1.02, -.5), (1.0, 1.6, -.55)], r=.014)
    # cables from the CRT and reader looping behind the desk
    cable(m, (-.3, 1.2, -.56), (.3, .3, -.2), sag=.0, r=.014, via=[(-.2, .7, -.5)])
    cable(m, (.4, 1.0, -.12), (.55, .5, -.2), sag=.0, r=.012, via=[(.35, .8, -.4)])
    # --- shelter: wooden posts with knee braces, a corrugated teal roof, a cage lamp
    for x in (-1.15, 1.15):
        n0 = len(m.bm.faces)
        m.plank((.1, 2.8, .1), WOOD, pos=(x, 1.4, -.55), bevel=.015, vary=.05)
        m.box((.18, .03, .18), STEELD, 'Metal', pos=(x, .015, -.55), bevel=B_XS)
        for y in (.15, 2.6):
            m.box((.12, .14, .006), STEELD, 'Metal', pos=(x, y, -.497), bevel=0)
            bolt(m, (x, y, -.494), (0, 0, 1), .01, RIV, washer=False)
        m.beam((x, 2.25, -.55), (x * .7, 2.72, -.55), .03, WOODD, 'Wood', square=True)
    m.plank((2.5, .1, .1), WOODD, pos=(0, 2.78, -.55), bevel=.012)
    m.plank((2.5, .08, .08), WOODD, pos=(0, 2.95, .45), bevel=.012)
    for x in (-1.15, 1.15):
        m.beam((x, 2.8, -.55), (x, 2.97, .45), .035, WOODD, 'Wood', square=True)
    roof = M((0, 2.92, -.08), (-9.5, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
    n0 = corrugated(m, 2.66, 1.56, roof @ Matrix.Rotation(0, 4, 'Z'), TEAL, pitch=.14, amp=.03, rows=6)
    def roof_wear(f, l, rgb):
        n = noise.noise(l.vert.co * 3.1) * .5 + .5
        if n > .72:
            return mixc(rgb, hexc(RUSTC), (n - .72) * 2.5)
        return tuple(v * (1 + .08 * noise.noise(l.vert.co * 1.2)) for v in rgb)
    repaint(m, n0, roof_wear)
    for x in (-1.2, -.6, 0, .6, 1.2):
        for zz in (-.55, .45):
            rivet(m, (x + .07, 2.92 + .165 * (zz + .08) + .016, zz), (0, 1, 0), .012, RIV)
    cagelamp(m, (0, 2.89, -.15), r=.06, glow=AMBER, up=(0, -1, 0))
    cable(m, (0, 2.85, -.15), (-1.1, 2.72, -.5), sag=.05, r=.008)
    # --- the back board: a pin board, the sign, a little parts shelf
    wbox(m, (2.4, 2.1, .06), '5d4a5a', 'Metal', pos=(0, 1.75, -.6), bevel=B_S, cell=.35, chip=.4, rust=.3)
    for x in (-.6, .6):
        seam(m, (x, .72, -.57), (x, 2.78, -.57), (0, 0, 1), w=.04, h=.006, color='4d3d4a')
    for x in (-1.15, -.6, 0, .6, 1.15):
        for y in (.8, 2.7):
            rivet(m, (x, y, -.57), (0, 0, 1), .012, RIV)
    for y in (1.0, 2.4):  # bracing on the back
        wbox(m, (2.3, .08, .04), '4d3d4a', 'Metal', pos=(0, y, -.65), bevel=B_S, cell=.4, chip=.5)
    m.beam((-1.05, 1.04, -.65), (1.05, 2.36, -.65), .025, '4d3d4a', 'Metal', square=True)
    pb = M((.55, 1.95, -.565))
    m.box((1.0, .7, .03), '9a6e45', 'Wood', matrix=pb, bevel=.008)
    for size, at in (((1.06, .04, .045), (0, .37)), ((1.06, .04, .045), (0, -.37)), ((.04, .78, .045), (-.52, 0)), ((.04, .78, .045), (.52, 0))):
        m.box(size, WOODD, 'Wood', matrix=pb @ Matrix.Translation((at[0], at[1], .008)), bevel=.006)
    for (x, y, c, rr) in ((-.28, .14, CREAM, -6), (.06, .18, MINT, 4), (.3, -.08, HAZ, -3), (-.18, -.16, 'f2e6c8', 8), (.34, .2, CORAL, 10)):
        sticker(m, pb @ Matrix.Translation((x, y, .016)), .2, .16, c, rot=rr)
        dd.bulb(m, pb @ Vector((x, y + .06, .022)), .009, BRICK, (0, 0, 1), mat='Plastic')
    m.box((.14, .1, .003), 'f4f0e6', 'Paper', pos=(-.02, 1.82, -.546), rot=(0, 0, 3), bevel=0)
    sg = M((-.3, 2.5, -.565))
    wbox(m, (1.1, .24, .025), CREAM, 'Metal', matrix=sg, bevel=.008, cell=.25, chip=.5, rust=.4)
    label(m, 'STICK READER', .13, '3a2e3a', sg @ Matrix.Translation((0, 0, .0125)), depth=.006, font='ChakraPetch-Bold.ttf')
    for x in (-.5, .5):
        rivet(m, sg @ Vector((x, 0, .013)), (0, 0, 1), .01, RIV)
    # cable bundle clipped across the board
    for k, c in enumerate(('26252a', '3a2a2a', '2a3030')):
        cable(m, (-1.1, 2.25 - k * .03, -.55), (1.1, 2.3 - k * .03, -.55), sag=.12 + k * .02, r=.011, color=c)
    for x in (-.7, 0, .7):
        m.box((.04, .1, .03), PLUM, 'Plastic', pos=(x, 2.2 - (0.12 if x == 0 else .09), -.55), bevel=.004)
    ground_grime(m, floor=0, height=.35, k=.3)
    # --- the glass (Unity draws the reader UI into it; mapped by position over .62 x .46)
    screen = m.part('Screen', pivot=(-.3, 1.37, .28))
    vs, fs = [], []
    nx, ny = 8, 6
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx * 2 - 1, j / ny * 2 - 1
            vs.append((-.3 - .31 + .62 * i / nx, 1.37 - .23 + .46 * j / ny, .28 + .012 * (1 - u * u) * (1 - v * v)))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            fs.append((a, a + 1, a + nx + 2, a + nx + 1))
    screen.poly(vs, fs, '0d1a14', 'Screen', recalc=False, vary=0, smooth=True)
    return m


# ================================================================ the scrap exchange (upgrade shop)
def gear(p, Mx, r, color, teeth=8, th=.03, mat='Metal'):
    """A flat gear facing +Z of Mx."""
    out = []
    for k in range(teeth * 2):
        a0 = math.pi * k / teeth
        rr = r if k % 2 == 0 else r * .78
        for t in (-.3, .3):
            a = a0 + t * math.pi / teeth
            out.append((math.cos(a) * rr, math.sin(a) * rr))
    n0 = slab(p, out, th, color, mat, matrix=Mx, bevel=0)
    p.cyl(r * .32, th * 1.3, '2b2a2e', 'Metal', matrix=Mx @ Matrix.Rotation(math.pi / 2, 4, 'X'), seg=12)
    return n0


@model('Kiosk')
def kiosk():
    m = Model('Kiosk', 'Deck', ao=.75, aodist=1.0)
    TEAL2 = '2f6f6c'
    # --- counter: vertical boards, steel corner guards, a kick plate, the exchange emblem
    m.box((2.76, 1.0, 1.06), '3a3430', 'Wood', pos=(0, .53, .3), bevel=0)
    for i in range(10):
        x = -1.26 + i * .28
        c = mixc(hexc(TEAL), hexc(TEAL2), R.random() * .8)
        n0 = len(m.bm.faces)
        m.plank((.26, .86, .04), c, pos=(x, .6, .85), vary=.06, jit=.004)
        wear(m, n0, .012, chip=.45, bare='b8a98a', mottle=.08, seed=i)
        for y in (.3, .95):
            m.cyl(.008, .006, '4a4f57', 'Metal', pos=(x, y, .872), rot=(90, 0, 0), seg=6)
    for s in (-1, 1):  # side boards
        for i in range(4):
            c = mixc(hexc(TEAL), hexc(TEAL2), R.random() * .8)
            n0 = len(m.bm.faces)
            m.plank((.04, .86, .26), c, pos=(s * 1.39, .6, -.13 + i * .28), vary=.06)
            wear(m, n0, .012, chip=.45, bare='b8a98a', mottle=.08, seed=i + 20)
    for s in (-1, 1):  # bent steel corner guards
        wbox(m, (.06, 1.0, .02), STEEL, 'Metal', pos=(s * 1.39, .58, .875), bevel=B_XS, cell=.25, chip=.5, rust=.5)
        wbox(m, (.02, 1.0, .1), STEEL, 'Metal', pos=(s * 1.415, .58, .84), bevel=B_XS, cell=.25, chip=.5, rust=.5)
        rivets(m, (s * 1.39, .2, .886), (s * 1.39, .98, .886), 4, (0, 0, 1), .011, RIV)
    wbox(m, (2.84, .16, .05), STEELD, 'Metal', pos=(0, .08, .88), bevel=B_S, cell=.35, chip=.5, rust=.4)
    hz(m, 2.6, .1, (0, .09, .908), n=16, th=.008, seed=3)
    em = M((0, .62, .875))
    wbox(m, (.42, .3, .03), CORAL, 'Metal', matrix=em @ Matrix.Translation((0, 0, .015)), bevel=B_S, cell=0, chip=.5, rust=.4)
    gear(m, em @ Matrix.Translation((0, 0, .04)), .11, CREAM, teeth=8, th=.02)
    for s in (-1, 1):
        for k in range(3):
            m.box((.22 - k * .05, .03, .015), CREAM, 'Metal', matrix=em @ Matrix.Translation((s * (.34 - k * .025), .06 - k * .05, .02)), bevel=.004)
    for x in (-.18, .18):
        for y in (-.11, .11):
            rivet(m, em @ Vector((x, y, .031)), (0, 0, 1), .01, RIV)
    # counter top: planks with nail heads, a bell, a register, a tool cup, a rag
    for i in range(5):
        n0 = len(m.bm.faces)
        m.plank((3.0, .07, .255), mixc(hexc(WOOD), hexc('8a5a30'), R.random() * .6), pos=(0, 1.1, -.25 + i * .26), vary=.04)
        wear(m, n0, .012, chip=.3, bare='d8b888', mottle=.06, seed=i + 40)
        for x in (-1.4, 0, 1.4):
            m.cyl(.008, .004, '3a3d44', 'Metal', pos=(x, 1.137, -.25 + i * .26), seg=6)
    m.box((3.02, .05, .05), WOODD, 'Wood', pos=(0, 1.06, .9), bevel=.01)
    m.lathe([(0, 0), (.07, 0), (.07, .015), (.05, .05), (.012, .09), (0, .1)], MUSTARD, 'Metal', pos=(-.4, 1.135, .6), seg=14)
    m.cyl(.008, .02, '4a4f57', 'Metal', pos=(-.4, 1.245, .6), seg=6)
    # register
    rg = M((.85, 1.135, .45))
    wbox(m, (.46, .14, .38), 'b8b0a0', 'Metal', matrix=rg @ Matrix.Translation((0, .07, 0)), bevel=B_M, cell=0, chip=.4)
    out = [(-.19, 0), (.19, 0), (.19, .06), (-.1, .2), (-.19, .2)]
    n0 = slab(m, out, .42, 'c8c0b0', 'Metal', matrix=rg @ Matrix.Translation((0, .14, 0)) @ Matrix.Rotation(-math.pi / 2, 4, 'Y'), bevel=.012)
    wear(m, n0, .013, chip=.4)
    for i in range(3):
        for k in range(4):
            km = rg @ Matrix.Translation((-.12 + k * .08, .21 - i * .035, .02 + i * .06)) @ Matrix.Rotation(math.radians(-55), 4, 'X')
            m.cyl(.018, .02, CREAM if (i + k) % 4 else CORAL, 'Plastic', matrix=km @ Matrix.Rotation(math.pi / 2, 4, 'X'), seg=8)
    m.box((.3, .09, .06), INK, 'Metal', matrix=rg @ Matrix.Translation((0, .38, -.12)), bevel=.01)
    m.box((.24, .05, .01), '9be27a', 'Emit', matrix=rg @ Matrix.Translation((0, .385, -.088)), bevel=0)
    m.box((.4, .06, .02), 'a8a090', 'Metal', matrix=rg @ Matrix.Translation((0, .05, .195)), bevel=.004)
    handle(m, rg @ Vector((-.05, .05, .205)), rg @ Vector((.05, .05, .205)), (0, 0, 1), r=.006, off=.02)
    m.lathe([(0, 0), (.045, 0), (.05, .12), (.044, .12), (.04, .01), (0, .01)], STEELD, 'Metal', pos=(.4, 1.135, .3), seg=12, exact=True)
    for k, (dx, dz, a) in enumerate(((-.01, 0, 10), (.015, .01, -14))):
        m.box((.016, .2, .008), '9aa0a6', 'Metal', pos=(.4 + dx, 1.24, .3 + dz), rot=(0, 0, a), bevel=.002)
        m.torus(.022, .007, '9aa0a6', 'Metal', pos=(.4 + dx - math.sin(math.radians(a)) * .1, 1.34, .3 + dz), rot=(90, 0, 0), seg=8, rs=4, exact=True)
    rag = []
    for i in range(7):
        for j in range(5):
            x, z = i * .06, j * .07
            y = 1.14 + (-.04 * (x - .25) * 4 if x > .25 else 0) + .008 * math.sin(i * 1.7 + j)
            zz = .55 + z
            if x > .25:
                zz = .9 + (zz - .9) * .2 + .02
                y = 1.14 - (x - .25) * 2.2
            rag.append((-1.1 + min(x, .25) + .01, y, zz if x <= .25 else .92))
    vs, fs = rag, []
    for i in range(6):
        for j in range(4):
            a = i * 5 + j
            fs.append((a, a + 1, a + 6, a + 5))
    m.poly(vs, fs, BRICK, 'Cloth', recalc=True, smooth=True, vary=0)
    # --- posts, back wall of boards, shelves of upgrades
    for x in (-1.4, 1.4):
        n0 = len(m.bm.faces)
        m.plank((.12, 2.6, .12), WOODD, pos=(x, 1.3, -.3), vary=.04)
        wear(m, n0, .012, chip=.3, bare='a8784a', seed=int(x * 10))
        for y in (1.2, 2.4):
            wbox(m, (.15, .12, .15), STEELD, 'Metal', pos=(x, y, -.3), bevel=B_XS, cell=0, chip=.5)
            bolt(m, (x, y, -.225), (0, 0, 1), .012, RIV, washer=False)
    for i in range(10):
        x = -1.26 + i * .28
        n0 = len(m.bm.faces)
        m.plank((.27, 2.3, .05), mixc(hexc('3a7f7a'), hexc(TEAL2), R.random()), pos=(x, 1.35, -.4), vary=.04)
        wear(m, n0, .012, chip=.4, bare='b8a98a', mottle=.1, seed=i + 60)
    for y in (.55, 2.0):  # battens on the back
        n0 = len(m.bm.faces)
        m.plank((2.8, .12, .04), WOODD, pos=(0, y, -.445), vary=.04)
        for x in (-1.26, -.42, .42, 1.26):
            m.cyl(.01, .006, '3a3d44', 'Metal', pos=(x, y, -.468), rot=(90, 0, 0), seg=6)
    for x, ln in ((-.7, .8), (.84, .5), (.2, .6)):
        streak(m, M((x, 1.95, -.426), (0, 180, 0)), ln, .07, RUSTD, '2f6f6c', seed=int(x * 10))
    sticker(m, M((.6, 1.3, -.427), (0, 180, 0)), .36, .48, 'e8d8b0', rot=4)
    gear(m, M((.6, 1.38, -.432), (0, 180, 0)), .1, CORAL, teeth=8, th=.004, mat='Paper')
    for k in range(3):
        m.box((.24 - k * .05, .02, .003), INK, 'Paper', pos=(.6 + .01 * k, 1.18 - k * .05, -.431), rot=(0, 0, 4), bevel=0)
    for y in (1.6, 2.1):
        wbox(m, (2.6, .04, .3), WOODD, 'Wood', pos=(0, y, -.22), bevel=B_S, cell=.5, chip=.3, bare='a8784a')
        for x in (-1.0, 0, 1.0):
            slab(m, [(0, 0), (.24, 0), (0, -.18)], .025, STEELD, 'Metal', matrix=M((x, y - .02, -.37), (0, -90, 0)))
    # goods: canisters glowing ether-purple, gears, a turbo, springs, batteries
    def canister(x, y):
        m.cyl(.06, .02, BRASS, 'Metal', pos=(x, y + .01, -.2), seg=12)
        m.cyl(.05, .14, ETH, 'Emit', pos=(x, y + .09, -.2), seg=12)
        for yy in (.04, .14):
            m.torus(.052, .008, BRASS, 'Metal', pos=(x, y + yy, -.2), seg=12, rs=4, exact=True)
        m.cyl(.06, .02, BRASS, 'Metal', pos=(x, y + .17, -.2), seg=12)
    def turbo(x, y):
        m.lathe([(0, -.05), (.09, -.05), (.1, 0), (.09, .05), (0, .05)], 'c4c8cc', 'Metal', pos=(x, y + .1, -.2), rot=(90, 0, 0), seg=16)
        m.cyl(.05, .08, 'a8acb2', 'Metal', pos=(x + .1, y + .1, -.2), rot=(0, 0, 90), seg=12)
        for k in range(6):
            m.box((.006, .07, .02), '5a5e66', 'Metal', pos=(x, y + .1, -.15), rot=(0, 0, k * 30), bevel=0)
    def springs(x, y):
        for dx in (-.05, .05):
            pts = [(x + dx + .035 * math.cos(t * .7), y + .02 + t * .009, -.2 + .035 * math.sin(t * .7)) for t in range(18)]
            m.tube(pts, .008, MUSTARD, 'Metal', seg=5, exact=True)
            m.cyl(.04, .01, STEELD, 'Metal', pos=(x + dx, y + .01, -.2), seg=10)
    def battery(x, y):
        wbox(m, (.2, .12, .12), NAVY, 'Metal', pos=(x, y + .06, -.2), bevel=B_S, cell=0, chip=.4)
        for dx, c in ((-.05, BRICK), (.05, INK)):
            m.cyl(.015, .03, c, 'Metal', pos=(x + dx, y + .13, -.2), seg=8)
        m.box((.12, .04, .004), MINT, 'Emit', pos=(x, y + .07, -.138), bevel=0)
    def gears(x, y):
        gear(m, M((x - .04, y + .09, -.2), (0, 0, 0)), .08, 'b8b0a0', teeth=8, th=.025)
        gear(m, M((x + .06, y + .065, -.16), (0, 20, 15)), .06, BRASS, teeth=7, th=.02)
    def crate(x, y):
        wbox(m, (.24, .13, .18), MUSTARD, 'Metal', pos=(x, y + .065, -.2), bevel=B_S, cell=0, chip=.5)
        dd.stripes(m, .22, .05, M((x, y + .05, -.105)), n=4, th=.004, ink=INK, haz=HAZ)
    goods = [canister, turbo, springs, battery, gears, crate]
    for k, y in enumerate((1.62, 2.12)):
        for i in range(6):
            goods[(i + k * 3) % 6](-1.05 + i * .42, y)
        for i in range(6):  # price tags hanging off the shelf edge
            m.box((.07, .045, .004), CREAM, 'Paper', pos=(-1.05 + i * .42, y - .045, -.068), rot=(0, 0, R.uniform(-8, 8)), bevel=0)
    # chalk price board on the right
    pbm = M((1.0, 1.35, -.37))
    m.box((.36, .22, .02), '2a3330', 'Paint', matrix=pbm, bevel=.004)
    m.box((.4, .26, .015), WOODD, 'Wood', matrix=pbm @ Matrix.Translation((0, 0, -.006)), bevel=.004)
    for k in range(3):
        m.box((.22 - k * .04, .012, .004), 'd8d8d0', 'Paint', matrix=pbm @ Matrix.Translation((-.02, .06 - k * .05, .011)), bevel=0)
    # --- awning: striped cloth sagging between ribs, scalloped valance, a steel pipe frame, string lights
    AY, AZ0, AZ1 = 2.9, -.4, .9
    def ay(z):
        return AY - (z - AZ0) * .25
    for i in range(10):
        c = CORAL if i % 2 else CREAM
        x0, x1 = -1.6 + i * .32, -1.6 + (i + 1) * .32
        vs, fs = [], []
        for j in range(7):
            z = AZ0 + (AZ1 - AZ0) * j / 6
            sag = .025 * math.sin(math.pi * j / 6)
            for x in (x0, (x0 + x1) / 2, x1):
                vs.append((x, ay(z) - sag - (.012 if x not in (x0, x1) else 0), z))
        for j in range(6):
            for k in range(2):
                a = j * 3 + k
                fs.append((a, a + 1, a + 4, a + 3))
        n0 = len(m.bm.faces)
        m.poly(vs, fs, c, 'Cloth', recalc=True, smooth=True, vary=.03)
        m.poly([(x, y - .012, z) for x, y, z in vs], [f[::-1] for f in fs], mixc(hexc(c), hexc('3a2a2a'), .35), 'Cloth', recalc=False, smooth=True, vary=0)
        # scallop
        sc = [((x0 + x1) / 2 + .16 * math.cos(math.radians(a)), ay(AZ1) - .01 - .13 * math.sin(math.radians(a))) for a in range(0, 181, 30)]
        slab(m, sc, .012, c, 'Cloth', matrix=M((0, 0, AZ1 + .005)), smooth=False)
    for z in (AZ0, AZ1):
        m.cyl(.025, 3.25, STEELD, 'Metal', pos=(0, ay(z) + .02, z), rot=(0, 0, 90), seg=10)
    for x in (-1.6, 1.6):
        m.beam((x, ay(AZ0) + .02, AZ0), (x, ay(AZ1) + .02, AZ1), .025, STEELD, 'Metal', seg=10)
        m.beam((x * .9, ay(.5) + .02, .5), (x * .875, 2.4, -.3), .018, STEELD, 'Metal', seg=8)
    pts = []
    for i in range(16):
        t = i / 15
        x = -1.55 + 3.1 * t
        pts.append((x, ay(AZ1) - .18 - .06 * math.sin(math.pi * (t * 4 % 1)), AZ1 + .03))
    m.tube(pts, .006, INK, 'Rubber', seg=4, exact=True, curve=2)
    for i, (x, y, z) in enumerate(pts[1:-1]):
        dd.bulb(m, (x, y - .03, z), .022, AMBER if i % 3 else 'fff1c4', (0, -1, 0))
        m.cyl(.01, .02, INK, 'Plastic', pos=(x, y - .008, z), seg=6)
    # cage lamps on goosenecks either side, and a banner on the left
    for s in (-1, 1):
        m.tube([(s * 1.4, 2.45, -.24), (s * 1.4, 2.6, -.15), (s * 1.3, 2.66, .05), (s * 1.22, 2.62, .12)], .018, STEELD, 'Metal', seg=8, exact=True, curve=3)
        cagelamp(m, (s * 1.22, 2.6, .12), r=.055, glow=AMBER, up=(0, -1, 0))
    m.beam((-1.42, 2.4, -.22), (-1.95, 2.4, -.22), .018, STEELD, 'Metal', seg=8)
    m.ball(.03, BRASS, 'Metal', pos=(-1.96, 2.4, -.22), sub=1) if False else dd.bulb(m, (-1.96, 2.4, -.22), .03, BRASS, mat='Metal')
    vs, fs = [], []
    for j in range(7):
        for i in range(5):
            x = -1.48 - i * .11
            y = 2.39 - j * .14 - (.06 if j == 6 and i % 2 else 0)
            z = -.22 + .025 * math.sin(i * 1.3 + j * .8)
            vs.append((x, y, z))
    for j in range(6):
        for i in range(4):
            a = j * 5 + i
            fs.append((a, a + 1, a + 6, a + 5))
    m.poly(vs, fs, PLUM, 'Cloth', recalc=True, smooth=True, vary=0)
    m.poly([(x, y, z - .006) for x, y, z in vs], [f[::-1] for f in fs], PLUM, 'Cloth', recalc=False, smooth=True, vary=0)
    gear(m, M((-1.7, 1.95, -.2), (0, 0, 0)), .12, CREAM, teeth=8, th=.008, mat='Cloth')
    gear(m, M((-1.7, 1.95, -.24), (0, 180, 0)), .12, CREAM, teeth=8, th=.008, mat='Cloth')
    # sign hangers
    for x in (-1, 1):
        m.beam((x, 2.78, .3), (x, 3.08, .3), .03, STEELD, 'Metal')
        m.box((.12, .03, .12), STEELD, 'Metal', pos=(x, 2.78, .3), bevel=B_XS)
    ground_grime(m, floor=0, height=.35, k=.3)
    # --- the sign (Unity sways it)
    sign = m.part('Sign', pivot=(0, 3.4, .3))
    lightbox(sign, 2.4, .7, .14, M((0, 3.4, .3)), 'SCRAP EXCHANGE', .25, 'ffcf6a', face='1d1b20', frame=INK, bulbs=26, bulb_c=AMBER)
    for x in (-1, 1):
        sign.torus(.04, .012, STEELD, 'Metal', pos=(x, 3.06, .3), rot=(0, 90, 90), seg=10, rs=4, exact=True)
    return m


# ================================================================ the cat's house
@model('CatHouse')
def cathouse():
    m = Model('CatHouse', 'Deck', ao=.8, aodist=.6)
    WALL, WALLD = '9a6b42', '7d5434'
    m.box((.96, .66, .76), '231a14', 'Wood', pos=(0, .38, 0), bevel=0)  # the dark inside, seen through the door
    for x in (-.4, .4):  # skids
        m.plank((.08, .06, .9), WOODD, pos=(x, .03, 0), vary=.05)
    m.plank((1.02, .03, .84), WOODD, pos=(0, .075, 0), vary=.03)  # floor
    # clapboard walls; the front ones stop at the arched doorway
    DY, DR = .4, .19
    def door_half(y):
        if y < DY:
            return DR
        if y < DY + DR:
            return math.sqrt(DR * DR - (y - DY) ** 2)
        return 0
    for j in range(6):
        y0 = .09 + j * .1
        c = mixc(hexc(WALL), hexc(WALLD), R.random() * .7)
        for side, (fixed, axis, L) in enumerate(((.41, 'z', 1.0), (-.41, 'z', 1.0), (.51, 'x', .82), (-.51, 'x', .82))):
            segs = [(-L / 2, L / 2)]
            if side == 0:
                hw = max(door_half(y0), door_half(y0 + .1))
                if hw > 0:
                    segs = [(-L / 2, -hw - .005), (hw + .005, L / 2)]
            for a, b in segs:
                n0 = len(m.bm.faces)
                tilt = 6 if fixed > 0 else -6
                if axis == 'z':
                    m.plank((b - a, .105, .025), c, pos=((a + b) / 2, y0 + .05, fixed), rot=(tilt if fixed > 0 else tilt, 0, 0), vary=.06, bevel=.006)
                else:
                    m.plank((.025, .105, b - a), c, pos=(fixed, y0 + .05, (a + b) / 2), rot=(0, 0, -tilt if fixed > 0 else -tilt), vary=.06, bevel=.006)
                wear(m, n0, .007, chip=.3, bare='c49a6a', mottle=.08, seed=j * 4 + side)
    for x in (-.5, .5):  # corner boards
        for z in (-.4, .4):
            m.plank((.05, .64, .05), CREAM, pos=(x, .4, z), vary=.04, bevel=.008)
    # gables, with a round vent in the front one
    for z, f in ((.41, 1), (-.41, -1)):
        n0 = slab(m, [(-.53, .69), (.53, .69), (0, 1.1)], .03, WALLD, 'Wood', pos=(0, 0, z), bevel=.006)
        wear(m, n0, .007, chip=.2, mottle=.1)
    m.cyl(.07, .04, '231a14', 'Wood', pos=(0, .86, .42), rot=(90, 0, 0), seg=16)
    m.torus(.075, .012, CREAM, 'Wood', pos=(0, .86, .435), rot=(90, 0, 0), seg=16, rs=4, exact=True)
    for k in range(3):
        m.box((.13, .012, .01), CREAM, 'Wood', pos=(0, .83 + k * .03, .435), bevel=0)
    # door trim: an arch of cream boards
    arch = [(-DR - .02, .09, .43)] + [(-(DR + .02) * math.cos(math.radians(a)), DY + (DR + .02) * math.sin(math.radians(a)), .43) for a in range(0, 181, 15)] + [(DR + .02, .09, .43)]
    m.tube(arch, .022, CREAM, 'Wood', seg=6, exact=True, flat=.7)
    m.plank((.5, .04, .14), WOOD, pos=(0, .1, .5), vary=.05)  # step
    # shingle roof with a ridge cap
    for s in (-1, 1):
        Mr = M((s * .27, .86, 0), (0, 0, s * -38))
        m.box((.64, .04, .98), WOODD, 'Wood', matrix=Mr, bevel=.008)
        for r_ in range(4):
            for k in range(6):
                c = mixc(hexc(BRICK), hexc('7c3328'), R.random() * .8)
                if R.random() < .1:
                    c = mixc(c, hexc('c98a6a'), .4)
                y_ = .3 - r_ * .155 if False else .26 - r_ * .155
                sh = Mr @ Matrix.Translation((s * (-.26 + r_ * .155), .04, -.42 + k * .168 + (r_ % 2) * .05 - .025)) @ Matrix.Rotation(math.radians(s * 6), 4, 'Z')
                if abs((-.42 + k * .168 + (r_ % 2) * .05 - .025)) > .47:
                    continue
                m.box((.17, .025, .16), c, 'Wood', matrix=sh, bevel=.008, vary=.05)
    m.lathe([(.05, -.5), (.055, -.49), (.055, .49), (.05, .5)], '6a2e26', 'Wood', pos=(0, 1.07, 0), rot=(90, 0, 0), seg=8, exact=True, smooth=True)
    # name board
    nb = M((0, .66, .445), (0, 0, -3))
    m.plank((.42, .11, .02), CREAM, matrix=nb, vary=0, bevel=.008)
    label(m, 'NONCE', .075, INK, nb @ Matrix.Translation((0, 0, .01)), depth=.004)
    for x in (-.18, .18):
        m.cyl(.008, .01, '3a3d44', 'Metal', matrix=nb @ Matrix.Translation((x, 0, .012)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), seg=6)
    # fish sticker and a paw print scratched on the side
    fish = [(-.08, 0), (-.02, .035), (.05, .025), (.08, .0), (.05, -.025), (-.02, -.035), (-.08, 0), (-.11, .03), (-.11, -.03)]
    slab(m, [(-.06, 0), (-.01, .035), (.05, .022), (.07, 0), (.05, -.022), (-.01, -.035)], .004, MINT, 'Paper', pos=(.33, .3, .44))
    slab(m, [(-.06, 0), (-.1, .03), (-.1, -.03)], .004, MINT, 'Paper', pos=(.33, .3, .44))
    # a little lantern hanging from the eave
    m.beam((.52, .66, .32), (.62, .66, .32), .008, INK, 'Metal')
    m.tube([(.62, .66, .32), (.62, .6, .32)], .004, INK, 'Metal', seg=4, exact=True)
    m.cyl(.03, .015, INK, 'Metal', pos=(.62, .59, .32), seg=8)
    m.cyl(.022, .06, AMBER, 'Emit', pos=(.62, .55, .32), seg=8)
    m.cyl(.03, .012, INK, 'Metal', pos=(.62, .515, .32), seg=8)
    # food bowl heaped with kibble, a water bowl
    m.lathe([(0, 0), (.14, 0), (.16, .06), (.14, .065), (.12, .06), (.1, .02), (0, .02)], CORAL, 'Plastic', pos=(.72, 0, .32), seg=20)
    for i in range(14):
        a, rr = R.uniform(0, 6.28), R.uniform(0, .09)
        m.box((.025, .018, .025), mixc(hexc('8a5a30'), hexc('b07840'), R.random()), 'Rock', pos=(.72 + math.cos(a) * rr, .045 + (.09 - rr) * .25, .32 + math.sin(a) * rr),
              rot=(R.uniform(0, 90), R.uniform(0, 90), 0), bevel=.005, vary=0)
    m.lathe([(0, 0), (.11, 0), (.12, .045), (.105, .05), (.09, .015), (0, .015)], MINT, 'Plastic', pos=(.66, 0, .62), seg=18)
    m.cyl(.093, .004, '6fa5c4', 'Glass', pos=(.66, .035, .62), seg=18)
    # the cushion in front of the door
    m.box((.7, .05, .46), '7a3b55', 'Cloth', pos=(0, .03, .76), bevel=.022, seg=2)
    m.box((.6, .012, .36), '8f4a66', 'Cloth', pos=(0, .057, .76), bevel=.006)
    for i in range(9):
        for z in (.52, 1.0):
            m.box((.02, .01, .04), '6a3048', 'Cloth', pos=(-.32 + i * .08, .008, z), bevel=0)
    ground_grime(m, floor=0, height=.25, k=.25)
    return m


# ================================================================ yard furniture
def rusty(p, n0, amt=.5, freq=2.2, low=None, seed=0):
    """Blotches of rust over the faces added since n0, heavier below `low` if given."""
    off = Vector((seed * 1.7, seed * .3, seed * 2.9))
    def fn(f, l, rgb):
        q = l.vert.co
        n = noise.noise(q * freq + off) * .5 + .5 + noise.noise(q * freq * 3.3 + off) * .2
        k = max(0, n - (1 - amt)) * 2.2
        if low is not None and q.y < low:
            k += (low - q.y) / max(low, .01) * .4
        return mixc(rgb, hexc(RUSTC), min(.75, k))
    repaint(p, n0, fn)


@model('Container')
def container():
    m = Model('Container', 'Deck', ao=.8, aodist=2)
    L, H, W = 6.0, 2.6, 2.44
    BLUE, BLUED = '3f6f8f', '2f5670'
    m.box((L - .2, H - .2, W - .22), '1c2228', 'Metal', pos=(0, H / 2, 0), bevel=0)
    for s in (-1, 1):  # box-section side walls
        n0 = corrugated(m, L - .3, H - .32, M((0, H / 2, s * (W / 2 - .045)), (0, 0 if s > 0 else 180, 0)), BLUE, pitch=.28, amp=.04, th=.01, trap=True, rows=2)
        rusty(m, n0, .32, low=.5, seed=s)
    n0 = corrugated(m, W - .3, H - .32, M((-L / 2 + .045, H / 2, 0), (0, -90, 0)), BLUE, pitch=.28, amp=.04, th=.01, trap=True, rows=2)
    rusty(m, n0, .3, low=.5, seed=4)
    # roof panel with shallow dents
    n0 = corrugated(m, L - .3, W - .3, M((0, H - .04, 0), (-90, 0, 0)), BLUED, pitch=.5, amp=.02, th=.01, rows=2)
    # frame: corner posts, top and bottom rails, end headers
    for x in (-L / 2 + .08, L / 2 - .08):
        for z in (-W / 2 + .08, W / 2 - .08):
            wbox(m, (.16, H - .2, .16), BLUED, 'Metal', pos=(x, H / 2, z), bevel=B_M, cell=.5, chip=.5, rust=.6)
    for y in (.08, H - .08):
        for z in (-W / 2 + .07, W / 2 - .07):
            wbox(m, (L - .36, .14, .12), BLUED, 'Metal', pos=(0, y, z), bevel=B_M, cell=.5, chip=.5, rust=.6)
        for x in (-L / 2 + .06, L / 2 - .06):
            wbox(m, (.12, .16, W - .36), BLUED, 'Metal', pos=(x, y, 0), bevel=B_M, cell=.5, chip=.5, rust=.6)
    for x in (-L / 2, L / 2):  # corner castings with their oval holes
        for y in (.09, H - .09):
            for z in (-W / 2, W / 2):
                c = (x - math.copysign(.09, x), y, z - math.copysign(.09, z))
                wbox(m, (.18, .18, .18), STEELD, 'Metal', pos=c, bevel=B_S, cell=0, chip=.6, rust=.6)
                m.box((.1, .06, .01), '111418', 'Metal', pos=(c[0], c[1], c[2] + math.copysign(.091, z)), bevel=.004)
                m.box((.01, .06, .1), '111418', 'Metal', pos=(c[0] + math.copysign(.091, x), c[1], c[2]), bevel=.004)
    # doors at +X: two leaves, four lock bars with cams and handles, hinges, a data plate
    D = L / 2 - .03
    for s in (-1, 1):
        n0 = corrugated(m, W / 2 - .2, H - .34, M((D - .02, H / 2, s * (W / 4 - .05)), (0, 90, 0)), BLUE, pitch=.3, amp=.03, th=.01, trap=True, rows=2)
        rusty(m, n0, .35, low=.6, seed=s + 9)
        for zz in (s * .25, s * .95):
            m.cyl(.022, H - .4, '9aa0a6', 'Metal', pos=(D + .05, H / 2, zz), seg=8)
            for y in (.3, H - .3):
                m.box((.05, .08, .07), STEELD, 'Metal', pos=(D + .04, y, zz), bevel=.006)
            m.tube([(D + .05, 1.1, zz), (D + .12, 1.1, zz), (D + .12, 1.1, zz - s * .35)], .016, '9aa0a6', 'Metal', seg=6, exact=True)
        for y in (.5, 1.3, 2.1):
            hinge(m, (D + .02, y, s * (W / 2 - .12)), (0, 1, 0), .16, r=.03, color=BLUED, knuckles=2)
    m.box((.01, H - .3, .03), '1c2228', 'Metal', pos=(D + .02, H / 2, 0), bevel=0)
    pl = M((D + .05, 1.75, -.55), (0, 90, 0))
    m.box((.22, .14, .006), 'c4c8cc', 'Metal', matrix=pl, bevel=.002)
    for k in range(4):
        m.box((.16, .008, .003), '5a5e66', 'Metal', matrix=pl @ Matrix.Translation((0, .045 - k * .03, .004)), bevel=0)
    label(m, 'ETHU 420691', .11, CREAM, M((D + .04, 2.25, .62), (0, 90, 0)), depth=.004)
    # livery: the name and a big ether diamond, both sides
    for s in (-1, 1):
        rot = (0, 0 if s > 0 else 180, 0)
        z = s * (W / 2 + .005)
        Mx = M((0, 0, z), rot)
        label(m, 'ETHER LINES', .5, CREAM, Mx @ Matrix.Translation((.55, 1.6, 0)), depth=.025, font='Bungee-Regular.ttf')
        slab(m, [(0, .5), (.3, 0), (0, -.5), (-.3, 0)], .02, CREAM, 'Paint', matrix=Mx @ Matrix.Translation((-2.1, 1.35, .01)))
        slab(m, [(0, .38), (.2, 0), (0, -.38), (-.2, 0)], .02, BLUE, 'Paint', matrix=Mx @ Matrix.Translation((-2.1, 1.35, .02)))
        slab(m, [(0, .3), (.15, .0), (0, -.08), (-.15, 0)], .02, CREAM, 'Paint', matrix=Mx @ Matrix.Translation((-2.1, 1.35, .03)))
        for k, (x, ln) in enumerate(((-1.2, 1.2), (1.9, .9), (2.6, 1.5), (-2.6, .7))):
            streak(m, Mx @ Matrix.Translation((x, H - .2, .035)), ln, .1, 'a0603a', BLUE, seed=k + s)
    ground_grime(m, floor=0, height=.4, k=.3, dust=.1)
    return m


@model('Shed')
def shed():
    m = Model('Shed', 'Deck', ao=.8, aodist=2)
    RED, REDD = '8a5a4a', '6e4436'
    m.box((4.9, 2.9, 3.9), '2a2220', 'Metal', pos=(0, 1.45, 0), bevel=0)
    # corrugated cladding, rusting from the bottom
    for s in (-1, 1):
        n0 = corrugated(m, 5.0, 2.95, M((0, 1.5, s * 1.99), (0, 0 if s > 0 else 180, 0)), RED, pitch=.2, amp=.04, rows=2)
        rusty(m, n0, .35, low=.7, seed=s)
        n0 = corrugated(m, 4.0, 2.95, M((s * 2.49, 1.5, 0), (0, 90 * s, 0)), RED, pitch=.2, amp=.04, rows=2)
        rusty(m, n0, .35, low=.7, seed=s + 5)
    for x in (-2.5, 2.5):  # corner flashing
        for z in (-2.0, 2.0):
            wbox(m, (.1, 3.0, .1), REDD, 'Metal', pos=(x, 1.5, z), bevel=B_S, cell=.5, chip=.5, rust=.6)
    for z in (-2.0, 2.0):
        wbox(m, (5.1, .1, .1), REDD, 'Metal', pos=(0, .05, z), bevel=B_S, cell=.5, chip=.5, rust=.6)
    # pitched roof sheet on purlins, with a gutter and downpipe at the front
    roof = M((0, 3.16, 0), (-6, 0, 0)) @ Matrix.Rotation(-math.pi / 2, 4, 'X')
    n0 = corrugated(m, 5.4, 4.6, roof, STEELD, pitch=.25, amp=.045, rows=2)
    rusty(m, n0, .3, seed=11)
    for z in (-1.9, 0, 1.9):
        m.box((5.2, .1, .08), '3a3d44', 'Metal', pos=(0, 3.08 + z * .105, z), bevel=B_XS)
    # the open eave at the front is boarded up; the gables are closed with sheet
    wbox(m, (5.1, .5, .05), REDD, 'Metal', pos=(0, 3.18, 2.0), bevel=B_S, cell=.6, chip=.5, rust=.5)
    for x in (-2.5, 2.5):
        slab(m, [(-2.0, 2.97), (2.0, 2.97), (2.0, 3.37), (-2.0, 2.96)], .04, REDD, 'Metal', matrix=M((x, 0, 0), (0, -90, 0)))
    gut = [(-2.7, 2.84, -2.33), (2.7, 2.84, -2.33)]
    m.tube(gut, .065, '7a7f86', 'Metal', seg=8, exact=True, flat=.8)
    m.tube([(2.45, 2.81, -2.33), (2.45, 2.66, -2.2), (2.45, .15, -2.2), (2.45, .05, -2.35)], .04, '7a7f86', 'Metal', seg=8, exact=True, curve=2)
    for y in (.8, 1.8):
        m.box((.06, .04, .12), '3a3d44', 'Metal', pos=(2.45, y, -2.1), bevel=B_XS)
    # roller door with its box and guides
    DX = -1.1
    m.box((1.9, 2.3, .02), '15120f', 'Metal', pos=(DX, 1.15, 2.0), bevel=0)
    n0 = len(m.bm.faces)
    for i in range(14):
        m.box((1.76, .15, .03), '9a9488' if i % 5 else '8a847a', 'Metal', pos=(DX, .1 + i * .155, 2.04), rot=(-8, 0, 0), bevel=.006, vary=.02)
    rusty(m, n0, .25, low=.4, seed=3)
    for x in (DX - .93, DX + .93):
        wbox(m, (.08, 2.35, .08), STEELD, 'Metal', pos=(x, 1.17, 2.05), bevel=B_S, cell=.5, chip=.5)
    wbox(m, (2.0, .3, .3), STEELD, 'Metal', pos=(DX, 2.45, 2.12), bevel=B_M, cell=.5, chip=.5, rust=.5)
    handle(m, (DX - .15, .25, 2.06), (DX + .15, .25, 2.06), (0, 0, 1), r=.014, off=.05)
    hz(m, 1.76, .14, (DX, .2, 2.065), n=10, th=.01, seed=8)
    # a small window, a cage lamp, a stencil and a hazard sign
    wm = M((1.2, 1.7, 2.04))
    m.box((.8, .6, .02), '2a3540', 'Glass', matrix=wm, bevel=0)
    for size, at in (((.9, .07, .06), (0, .33)), ((.9, .07, .06), (0, -.33)), ((.07, .7, .06), (-.43, 0)), ((.07, .7, .06), (.43, 0)), ((.04, .6, .04), (0, 0))):
        m.box(size, CREAM, 'Metal', matrix=wm @ Matrix.Translation((at[0], at[1], .02)), bevel=B_XS)
    grille(m, .8, .6, wm @ Matrix.Translation((0, 0, .05)), n=5, r=.01, color=INK)
    cagelamp(m, (DX, 2.68, 2.3), r=.08, glow=AMBER, up=(0, 1, 0))
    m.box((.06, .12, .26), STEELD, 'Metal', pos=(DX, 2.68, 2.18), bevel=B_XS)
    label(m, 'STORE 2', .22, CREAM, M((1.2, 1.1, 2.04)), depth=.006, font='Bungee-Regular.ttf')
    warning(m, M((1.2, .65, 2.04)), s=.3, color=HAZ, ink=INK)
    # oil drums by the side
    for k, (x, z, c) in enumerate(((2.85, 1.2, NAVY), (2.85, .55, BRICK), (2.75, -.3, MUSTARD))):
        n0 = len(m.bm.faces)
        m.lathe([(0, 0), (.29, 0), (.3, .02), (.3, .3), (.31, .31), (.3, .32), (.3, .58), (.31, .59), (.3, .6), (.3, .86), (.29, .88), (0, .88)], c, 'Metal', pos=(x, 0, z), seg=20)
        rusty(m, n0, .3, low=.25, seed=k)
        m.cyl(.04, .02, INK, 'Metal', pos=(x + .12, .885, z + .08), seg=8)
    ground_grime(m, floor=0, height=.5, k=.3, dust=.08)
    return m


@model('Billboard')
def billboard():
    m = Model('Billboard', 'Deck', ao=.5, aodist=4)
    # lattice legs: twin I-beams with cross bracing
    for x in (-4, 4):
        for dz in (-.14, .14):
            wbox(m, (.36, 8.4, .04), STEELD, 'Metal', pos=(x, 4.2, dz), bevel=B_S, cell=1.0, chip=.4, rust=.5)
        wbox(m, (.04, 8.4, .28), STEELD, 'Metal', pos=(x, 4.2, 0), bevel=B_XS, cell=1.0, chip=.3, rust=.4)
        wbox(m, (.8, .12, .8), '7a776f', 'Rock', pos=(x, .06, 0), bevel=B_M, cell=0, chip=0)
        for dx in (-.3, .3):
            for dz in (-.3, .3):
                bolt(m, (x + dx, .12, dz), (0, 1, 0), .03, RIV)
        for k in range(4):
            y0 = .6 + k * 1.9
            for s in (-1, 1):
                m.beam((x - .16, y0, s * .17), (x + .16, y0 + 1.8, s * .17), .025, '3a3d44', 'Metal', square=True)
                m.beam((x + .16, y0, s * .17), (x - .16, y0 + 1.8, s * .17), .025, '3a3d44', 'Metal', square=True)
    # catwalk with a hand rail under the board
    wbox(m, (11.2, .06, .7), '3a3d44', 'Metal', pos=(0, 7.4, .55), bevel=B_XS, cell=1.0, chip=.3)
    for i in range(23):
        m.box((.02, .02, .66), '5a5e66', 'Metal', pos=(-5.5 + i * .5, 7.44, .55), bevel=0)
    for x in (-5.5, -2.75, 0, 2.75, 5.5):
        m.cyl(.025, 1.0, HAZ, 'Metal', pos=(x, 7.9, .88), seg=8)
        m.beam((x, 7.38, .25), (x, 7.0, -.05), .025, '3a3d44', 'Metal', square=True)
    for y in (7.9, 8.38):
        m.cyl(.025, 11.0, HAZ, 'Metal', pos=(0, y, .88), rot=(0, 0, 90), seg=8)
    # the board: a frame with a bolted trim, stringers behind, flood lamps on arms
    wbox(m, (12, 5, .3), INK, 'Metal', pos=(0, 10, 0), bevel=B_XL, cell=1.0, chip=.4, rust=.4)
    for y in (7.55, 12.45):
        wbox(m, (12.1, .14, .36), '3a3d44', 'Metal', pos=(0, y, 0), bevel=B_S, cell=1.0, chip=.5, rust=.5)
    for x in (-6.0, 6.0):
        wbox(m, (.14, 5.0, .36), '3a3d44', 'Metal', pos=(x, 10, 0), bevel=B_S, cell=1.0, chip=.5, rust=.5)
    for i in range(13):
        bolt(m, (-5.7 + i * .95, 12.45, .18), (0, 0, 1), .03, RIV, washer=False)
        bolt(m, (-5.7 + i * .95, 7.55, .18), (0, 0, 1), .03, RIV, washer=False)
    for y in (8.5, 11.5):
        wbox(m, (11.6, .2, .12), '3a3d44', 'Metal', pos=(0, y, -.2), bevel=B_S, cell=1.0, chip=.4, rust=.5)
    for i in range(4):
        x = -4.5 + i * 3
        m.cyl(.03, 1.3, STEELD, 'Metal', pos=(x, 7.6, 1.2), rot=(90, 0, 0), seg=8)
        lm = facing((x, 7.55, 1.85), (0, .55, -1))
        m.lathe([(.05, -.12), (.16, -.08), (.2, .08), (.2, .12)], INK, 'Metal', matrix=lm, seg=12, exact=True)
        m.cyl(.18, .01, 'fff1c4', 'Emit', matrix=lm @ Matrix.Translation((0, .115, 0)), seg=12)
    for k, (x, ln) in enumerate(((-5.2, 1.6), (-1.0, 1.0), (3.8, 1.8), (5.4, .8))):
        streak(m, M((x, 12.35, -.16), (0, 180, 0)), ln, .2, RUSTC, INK, seed=k)
    face = m.part('Face', pivot=(0, 10, .2))
    face.box((11.4, 4.4, .05), ETHD, 'Emit', pos=(0, 10, .17), bevel=0)
    for i in range(12):  # panel joins in the backlit vinyl
        face.box((.02, 4.4, .006), '3a3290', 'Emit', pos=(-5.7 + (i + .5) * .95, 10, .198), bevel=0, vary=0)
    face.prism([(0, 1.6), (1.0, 0), (0, -1.6), (-1.0, 0)], .06, 'c9c3ff', 'Emit', pos=(-3.8, 10, .23))
    face.prism([(0, 1.25), (.75, .05), (0, -.25), (-.75, .05)], .06, 'ffffff', 'Emit', pos=(-3.8, 10.1, .26))
    face.text('HODL', 1.5, 'ffffff', pos=(1.4, 10.3, .23), rot=(0, 180, 0), depth=.05, mat='Emit')
    face.text('to the moon & back', .5, 'c9c3ff', pos=(1.4, 8.8, .23), rot=(0, 180, 0), depth=.03, mat='Emit')
    return m


@model('DronePad')
def dronepad():
    m = Model('DronePad', 'Deck', ao=.5)
    n0 = len(m.bm.faces)
    m.lathe([(0, .15), (1.5, .15), (1.56, .14), (1.6, .1), (1.6, .02), (1.57, 0)], INK, 'Metal', seg=40)
    wear(m, n0, 0, mottle=.08)
    m.cyl(1.2, .004, '35343a', 'Metal', pos=(0, .152, 0), seg=40)
    m.torus(1.35, .05, HAZ, 'Paint', pos=(0, .16, 0), seg=40, rs=5, exact=True)
    for k in range(16):  # rim lights, mint and amber
        a = 2 * math.pi * (k + .5) / 16
        q = (math.cos(a) * 1.52, .15, math.sin(a) * 1.52)
        m.cyl(.035, .02, STEELD, 'Metal', pos=q, seg=8)
        m.lathe([(0, .03), (.025, .015), (.028, 0)], MINT if k % 2 else AMBER, 'Emit', pos=(q[0], .16, q[2]), seg=8, exact=True)
    for k in range(4):  # landing chevrons
        a = math.pi / 2 * k + math.pi / 4
        Mx = M((math.cos(a) * 1.05, .155, math.sin(a) * 1.05), (90, 0, 0)) @ Matrix.Rotation(-a - math.pi / 2, 4, 'Z')
        slab(m, [(-.16, .06), (0, -.06), (.16, .06), (.16, .12), (0, 0), (-.16, .12)], .006, HAZ, 'Paint', matrix=Mx)
    label(m, 'H', .9, HAZ, M((0, .152, 0), (-90, 0, 0)), depth=.02)
    for k in range(8):  # skirt bolts and drain slots
        a = 2 * math.pi * k / 8
        bolt(m, (math.cos(a) * 1.605, .06, math.sin(a) * 1.605), (math.cos(a), 0, math.sin(a)), .018, RIV, washer=False)
        a2 = a + math.pi / 8
        m.box((.12, .03, .01), '111114', 'Metal', pos=(math.cos(a2) * 1.6, .07, math.sin(a2) * 1.6), rot=(0, -math.degrees(a2) + 90, 0), bevel=0)
    chips(m, M((0, .154, 0), (-90, 0, 0)), 2.0, 2.0, 10, color='4a4a50', seed=3, size=(.03, .08))
    # a charging post at the rim with a cable to the pad
    m.cyl(.07, .7, STEELD, 'Metal', pos=(1.3, .5, -.75), seg=10, bevel=.01)
    m.box((.2, .26, .14), MUSTARD, 'Metal', pos=(1.3, .9, -.75), bevel=B_S)
    m.box((.12, .06, .01), MINT, 'Emit', pos=(1.3, .95, -.677), bevel=0)
    cable(m, (1.3, .8, -.68), (.9, .16, -.5), sag=.04, r=.015)
    return m


@model('Workbench')
def workbench():
    m = Model('Workbench', 'Deck', ao=.7, aodist=.6)
    # top: thick planks on a steel frame (Val stands in the middle, so the centre stays clear)
    for i in range(4):
        n0 = len(m.bm.faces)
        m.plank((2.4, .08, .245), mixc(hexc(WOOD), hexc('8a5a30'), R.random() * .6), pos=(0, .95, -.375 + i * .25), vary=.03)
        wear(m, n0, .012, chip=.35, bare='d8b888', mottle=.08, seed=i)
    for k in range(3):  # burn marks and an oil ring
        m.cyl(R.uniform(.05, .09), .003, '7a5030', 'Wood', pos=(R.uniform(-1, 1) * (.4 + k * .2), .991, R.uniform(-.3, .3)), seg=12, vary=.1)
    for x in (-1.1, 1.1):
        for z in (-.42, .42):
            wbox(m, (.08, .91, .08), STEELD, 'Metal', pos=(x, .455, z), bevel=B_S, cell=.3, chip=.5, rust=.4)
            m.box((.14, .02, .14), INK, 'Rubber', pos=(x, .01, z), bevel=B_XS)
        wbox(m, (.06, .06, .9), STEELD, 'Metal', pos=(x, .88, 0), bevel=B_XS, cell=0, chip=.5)
    for z in (-.42, .42):
        wbox(m, (2.2, .06, .06), STEELD, 'Metal', pos=(0, .88, z), bevel=B_XS, cell=.5, chip=.5)
    wbox(m, (2.2, .04, .8), STEELD, 'Metal', pos=(0, .3, 0), bevel=B_S, cell=.5, chip=.4, rust=.4)
    # shelf below: a toolbox, paint cans, a coil of hose
    wbox(m, (.55, .22, .28), BRICK, 'Metal', pos=(-.6, .43, .05), bevel=B_S, cell=0, chip=.5)
    m.box((.57, .03, .3), '8a3a30', 'Metal', pos=(-.6, .55, .05), bevel=B_XS)
    handle(m, (-.72, .565, .05), (-.48, .565, .05), (0, 1, 0), r=.01, off=.05)
    for x in (-.8, -.4):
        m.box((.04, .03, .015), '9aa0a6', 'Metal', pos=(x, .5, .2), bevel=0)
    for k, (x, c) in enumerate(((.3, MINT), (.5, CORAL), (.42, ETH))):
        m.lathe([(0, 0), (.08, 0), (.08, .16), (.075, .17), (0, .17)], c, 'Metal', pos=(x, .32, -.15 + k * .17), seg=14)
        m.cyl(.06, .008, 'c4c8cc', 'Metal', pos=(x, .49, -.15 + k * .17), seg=12)
    m.torus(.15, .03, '2a2a2e', 'Rubber', pos=(.85, .35, .1), seg=16, rs=6, exact=True)
    m.torus(.12, .03, '2a2a2e', 'Rubber', pos=(.85, .4, .1), seg=16, rs=6, exact=True)
    # pegboard with tools on hooks
    PB = M((0, 1.65, -.48))
    wbox(m, (2.4, 1.3, .05), '7a6046', 'Wood', matrix=PB, bevel=B_S, cell=.4, chip=.2, bare='a8845a')
    for i in range(12):
        for j in range(6):
            m.box((.012, .012, .002), '3a2c20', 'Wood', matrix=PB @ Matrix.Translation((-1.1 + i * .2, -.5 + j * .2, .026)), bevel=0, vary=0)
    for x in (-1.2, 1.2):
        m.box((.05, 1.35, .07), WOODD, 'Wood', pos=(x, 1.65, -.47), bevel=B_S)
    def wrench(x, y, ln, c='a8acb2'):
        Mx = PB @ Matrix.Translation((x, y, .035))
        m.box((.03, ln, .01), c, 'Metal', matrix=Mx, bevel=.003)
        for e in (-1, 1):
            m.torus(.03, .012, c, 'Metal', matrix=Mx @ Matrix.Translation((0, e * ln / 2, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), seg=10, rs=4, exact=True, arc=.8)
    for k, ln in enumerate((.32, .27, .22, .18)):
        wrench(-.95 + k * .1, .2 - (.32 - ln) / 2, ln)
    hm = PB @ Matrix.Translation((-.45, .12, .04))
    m.box((.035, .34, .03), WOOD, 'Wood', matrix=hm, bevel=.008)
    m.box((.16, .05, .04), STEELD, 'Metal', matrix=hm @ Matrix.Translation((0, .18, 0)), bevel=.008)
    for k, c in enumerate((CORAL, MINT, HAZ, CREAM)):
        sm = PB @ Matrix.Translation((-.9 + k * .25 + .9, .05, .035)) @ Matrix.Rotation(math.radians(R.uniform(-10, 10)), 4, 'Z')
        m.box((.05, .14, .03), c, 'Plastic', matrix=sm @ Matrix.Translation((0, .07, 0)), bevel=.008)
        m.cyl(.006, .14, '9aa0a6', 'Metal', matrix=sm @ Matrix.Translation((0, -.07, 0)), seg=6)
    # saw
    sw = PB @ Matrix.Translation((.6, -.05, .03))
    slab(m, [(-.25, -.05), (.2, -.05), (.25, .06), (-.25, .06)], .004, 'c4c8cc', 'Metal', matrix=sw)
    m.box((.1, .12, .025), BRICK, 'Plastic', matrix=sw @ Matrix.Translation((.3, .02, 0)), bevel=.01)
    # shelf on the pegboard with jars of screws
    wbox(m, (.7, .03, .16), WOODD, 'Wood', pos=(-.75, 1.42, -.38), bevel=B_XS, cell=0, chip=.2)
    for k in range(4):
        m.lathe([(0, 0), (.04, 0), (.04, .09), (0, .09)], 'cfe3e8', 'Glass', pos=(-1.0 + k * .16, 1.435, -.38), seg=10, exact=True)
        m.cyl(.042, .02, [CORAL, MUSTARD, TEAL, ETH][k], 'Metal', pos=(-1.0 + k * .16, 1.535, -.38), seg=10)
    # bench vice on the right end
    vm = M((1.05, .99, .38))
    m.box((.14, .1, .16), NAVY, 'Metal', matrix=vm @ Matrix.Translation((0, .05, 0)), bevel=.012)
    m.box((.14, .09, .04), NAVY, 'Metal', matrix=vm @ Matrix.Translation((0, .1, .12)), bevel=.01)
    m.cyl(.012, .3, '9aa0a6', 'Metal', matrix=vm @ Matrix.Translation((0, .08, .22)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), seg=8)
    m.cyl(.01, .16, '9aa0a6', 'Metal', matrix=vm @ Matrix.Translation((0, .08, .37)) @ Matrix.Rotation(math.pi / 2, 4, 'Z'), seg=6)
    # charger for Val, with its lead
    wbox(m, (.4, .25, .3), BRICK, 'Metal', pos=(.9, 1.115, -.2), bevel=B_M, cell=0, chip=.5)
    m.box((.2, .06, .01), MINT, 'Emit', pos=(.9, 1.16, -.047), bevel=0)
    for k in range(3):
        m.cyl(.012, .01, [HAZ, CREAM, CORAL][k], 'Plastic', pos=(.8 + k * .05, 1.06, -.045), rot=(90, 0, 0), seg=8)
    cable(m, (.75, 1.0, -.2), (.25, 1.0, .0), sag=-.0, r=.012, color=INK, via=[(.5, 1.0, -.25)])
    # a clamp lamp on the pegboard
    m.box((.06, .1, .08), INK, 'Metal', pos=(-1.15, 2.28, -.44), bevel=B_XS)
    m.tube([(-1.15, 2.33, -.42), (-1.05, 2.5, -.25), (-.8, 2.42, -.05)], .012, INK, 'Metal', seg=6, exact=True, curve=2)
    lm = facing((-.76, 2.38, -.02), (.3, -1, .2))
    m.lathe([(.03, .06), (.06, .02), (.1, -.06)], MUSTARD, 'Metal', matrix=lm, seg=12, exact=True)
    m.cyl(.085, .01, AMBER, 'Emit', matrix=lm @ Matrix.Translation((0, -.05, 0)), seg=12)
    label(m, 'VAL?', .14, CREAM, PB @ Matrix.Translation((.05, .45, .025)), depth=.006)
    ground_grime(m, floor=0, height=.3, k=.3)
    return m


@model('Funnel')
def funnel():
    m = Model('Funnel', 'Deck', ao=.6, aodist=.8)
    # guide wings either side of the Burner's mouth: framed steel sheets that turn near misses inwards
    for s in (-1, 1):
        Mw = Matrix.Translation(Vector((s * .85, 2.05, .6))) @ Euler((0, math.radians(s * 20), 0), 'YXZ').to_matrix().to_4x4()
        def at(x, y, z): return tuple(Mw @ Vector((x, y, z)))
        wbox(m, (.06, 1.3, 1.3), '6a7079', 'Metal', matrix=Mw, bevel=B_S, cell=.3, chip=.4, rust=.5)
        for (sx, sy, sz, px, py, pz) in ((.1, .08, 1.42, 0, .67, 0), (.1, .08, 1.42, 0, -.67, 0), (.1, 1.42, .08, 0, 0, .67), (.1, 1.42, .08, 0, 0, -.67)):
            wbox(m, (sx, sy, sz), STEELD, 'Metal', matrix=Mw @ Matrix.Translation(Vector((px, py, pz))), bevel=B_S, cell=.4, chip=.5)
        m.beam(at(-s * .05, -.6, -.6), at(-s * .05, .6, .6), .03, STEELD, 'Metal', seg=4, square=True)
        for q in ((.6, .6), (.6, -.6), (-.6, .6), (-.6, -.6), (0, .6), (0, -.6)):
            bolt(m, at(-s * .06, q[0], q[1]), Mw.to_3x3() @ Vector((-s, 0, 0)), .02, RIV, washer=False)
        streak(m, Mw @ Matrix.Translation((-s * .035, .5, .2)) @ Matrix.Rotation(-s * math.pi / 2, 4, 'Y'), .8, .12, RUSTC, '6a7079', seed=s + 2)
        dd.stripes(m, 1.25, .16, Matrix.Translation(Vector(at(-s * .045, .52, 0))) @ Euler((0, math.radians(s * 20 + s * 90), 0), 'YXZ').to_matrix().to_4x4(), n=6, ink=INK, haz=HAZ, worn=.6)
    hz(m, 1.8, .14, (0, 1.32, 1.2), n=7, seed=4)
    return m


@model('LampPost')
def lamppost():
    m = Model('LampPost', 'Deck', ao=.5)
    n0 = len(m.bm.faces)
    m.lathe([(.11, .2), (.09, .5), (.08, 3.0), (.065, 5.6)], STEELD, 'Metal', seg=10, exact=True)
    wear(m, n0, 0, mottle=.1)
    m.lathe([(.22, 0), (.22, .03), (.2, .04), (.14, .06), (.14, .26), (.11, .3)], INK, 'Metal', seg=10, exact=True)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        bolt(m, (math.cos(a) * .18, .04, math.sin(a) * .18), (0, 1, 0), .018, RIV, washer=False)
    m.box((.06, .14, .006), '3a3d44', 'Metal', pos=(0, .17, .143), bevel=.002)  # access door
    m.box((.1, .16, .06), MUSTARD, 'Metal', pos=(0, 2.4, .1), bevel=B_XS)  # fuse box
    m.box((.06, .04, .006), INK, 'Paint', pos=(0, 2.43, .131), bevel=0)
    for y in (1.2, 1.5):
        m.box((.18, .05, .004), HAZ if y < 1.3 else INK, 'Paint', pos=(0, y, 0), bevel=0) if False else m.cyl(.093, .05, HAZ if y < 1.3 else INK, 'Paint', pos=(0, y, 0), seg=10)
    m.tube([(0, 5.5, 0), (.05, 5.85, 0), (.3, 5.98, 0), (.9, 5.98, 0)], .045, STEELD, 'Metal', curve=3, seg=8, exact=True)
    m.beam((0, 5.2, 0), (.45, 5.95, 0), .018, STEELD, 'Metal', seg=6)
    # cobra head with a sodium lens
    m.lathe([(0, .14), (.12, .13), (.26, .06), (.31, 0), (.3, -.05), (.24, -.07), (0, -.07)], INK, 'Metal', pos=(.98, 5.98, 0), scale=(1.25, 1, .85), seg=16, exact=True)
    m.lathe([(.22, -.06), (.17, -.1), (0, -.12)], 'ffd28a', 'Emit', pos=(.98, 5.98, 0), scale=(1.25, 1, .85), seg=16, exact=True)
    m.box((.1, .03, .06), '3a3d44', 'Metal', pos=(.86, 6.12, 0), bevel=.006)
    return m


# ---------------------------------------------------------------- deck dressing that repeats along the whole deck
@model('Railing')
def railing():
    m = Model('Railing', 'Deck', ao=.5)
    for x in (-1.5, 0, 1.5):
        wbox(m, (.07, 1.08, .07), HAZ, 'Metal', pos=(x, .56, 0), bevel=B_S, cell=.35, chip=.4, rust=.3)
        m.box((.16, .015, .14), STEELD, 'Metal', pos=(x, .008, 0), bevel=B_XS)
        for dx in (-.055, .055):
            m.cyl(.012, .012, RIV, 'Metal', pos=(x + dx, .02, 0), seg=6)
        m.cyl(.042, .02, HAZ, 'Metal', pos=(x, 1.105, 0), seg=10)
    for y in (.55, 1.08):
        n0 = len(m.bm.faces)
        m.cyl(.03, 3.0, HAZ, 'Metal', pos=(0, y, 0), rot=(0, 0, 90), seg=10, caps=False)
        wear(m, n0, 0, mottle=.1)
    n0 = len(m.bm.faces)
    m.box((3.0, .12, .04), INK, 'Metal', pos=(0, .07, 0), bevel=B_XS)
    dd.stripes(m, 2.9, .09, M((0, .07, .021)), n=10, th=.004, ink=INK, haz=HAZ, worn=.6, seed=1, bevel=0)
    return m


@model('Fence')
def fence():
    m = Model('Fence', 'Deck', ao=.4)
    for x in (-2, 2):
        m.cyl(.045, 2.5, STEELD, 'Metal', pos=(x, 1.25, 0), seg=8)
        m.cyl(.05, .05, '3a3d44', 'Metal', pos=(x, 2.5, 0), seg=8)
        m.beam((x, 2.45, 0), (x, 2.75, -.25), .025, STEELD, 'Metal', seg=6)  # barbed-wire outrigger
    m.beam((-2, 1.2, .0), (-1.2, .2, 0), .015, STEELD, 'Metal', seg=4)
    for y in (.2, 2.2):
        m.cyl(.028, 4, STEELD, 'Metal', pos=(0, y, 0), rot=(0, 0, 90), seg=8)
    # chain-link as a lattice of thin diagonal wires, clipped to the frame
    x0, x1, y0, y1, step = -1.97, 1.97, .22, 2.18, .16
    def clip(c, d):
        pts = []
        for x in (x0, x1):
            y = c + d * x
            if y0 - 1e-6 <= y <= y1 + 1e-6:
                pts.append((x, y))
        for y in (y0, y1):
            x = (y - c) / d
            if x0 - 1e-6 <= x <= x1 + 1e-6:
                pts.append((x, y))
        return pts[:2] if len(pts) >= 2 else None
    k0 = int((y0 - x1 - 3) / step)
    for d in (1, -1):
        for k in range(k0, -k0):
            seg_ = clip(k * step, d)
            if seg_ and (Vector(seg_[0] + (0,)) - Vector(seg_[1] + (0,))).length > .05:
                (ax, ay_), (bx, by_) = seg_
                m.beam((ax, ay_, 0), (bx, by_, 0), .006, '9aa2aa', 'Metal', seg=3)
    for k in range(3):  # three strands of barbed wire
        y, z = 2.55 + k * .1, -.08 - k * .08
        m.cyl(.006, 4, '7a7f86', 'Metal', pos=(0, y, z), rot=(0, 0, 90), seg=3)
        for i in range(10):
            x = -1.8 + i * .4 + k * .13
            m.box((.006, .06, .006), '7a7f86', 'Metal', pos=(x, y, z), rot=(0, 0, 45), bevel=0)
            m.box((.006, .06, .006), '7a7f86', 'Metal', pos=(x, y, z), rot=(0, 0, -45), bevel=0)
    sg = M((.9, 1.5, .02))
    m.box((.5, .34, .008), CREAM, 'Metal', matrix=sg, bevel=.004)
    m.box((.46, .1, .004), BRICK, 'Paint', matrix=sg @ Matrix.Translation((0, .1, .005)), bevel=0)
    label(m, 'DANGER', .07, CREAM, sg @ Matrix.Translation((0, .1, .007)), depth=.002, font='Bungee-Regular.ttf')
    for k in range(2):
        m.box((.34 - k * .1, .02, .003), INK, 'Paint', matrix=sg @ Matrix.Translation((0, -.04 - k * .06, .005)), bevel=0)
    return m


# ---------------------------------------------------------------- the deck itself: concrete slabs, the pit edge, retaining walls
@model('Slab')
def slab_():
    m = Model('Slab', 'Deck', ao=.4, aodist=.5)
    wbox(m, (8, .4, 8), CONC, 'Rock', pos=(0, -.2, 0), bevel=B_L, cell=.8, chip=.25, bare='c8c4bc', mottle=.07, rust=0)
    # oil stains and tyre-worn patches lying flat on the top (a hair proud, so they never trip anyone)
    for i in range(3):
        x, z = R.uniform(-3, 3), R.uniform(-3, 3)
        r = R.uniform(.3, .7)
        m.cyl(r, .003, mixc(hexc(CONC), hexc('5c5a56'), .4), 'Rock', pos=(x, .0015, z), seg=14, vary=.03)
        m.cyl(r * .55, .004, mixc(hexc(CONC), hexc('4a4844'), .55), 'Rock', pos=(x + r * .15, .002, z - r * .1), seg=12, vary=.03)
    # a crack wandering in from one edge
    x, z = -4.0, R.uniform(-2, 2)
    pts = []
    for i in range(9):
        pts.append((x, z))
        x += R.uniform(.25, .45)
        z += R.uniform(-.2, .2)
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        d = Vector((bx - ax, 0, bz - az))
        m.box((.018, .003, d.length), '6a6862', 'Rock', matrix=Matrix.Translation(((ax + bx) / 2, .0015, (az + bz) / 2)) @ Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4(), bevel=0, vary=0)
    m.box((.08, .004, 7.6), HAZ, 'Paint', pos=(3.7, .002, 0), bevel=0)
    for k in range(6):  # gaps worn into the painted line
        m.box((.082, .005, R.uniform(.05, .2)), mixc(hexc(CONC), hexc(HAZ), .3), 'Rock', pos=(3.7, .0022, R.uniform(-3.6, 3.6)), bevel=0, vary=0)
    for x, z in ((-3.6, -3.6), (3.6, 3.6)):  # anchor bolts
        m.cyl(.03, .01, '7a7f86', 'Metal', pos=(x, .004, z), seg=6)
    return m


@model('Edge')
def edge():
    m = Model('Edge', 'Deck', ao=.5, aodist=.6)
    wbox(m, (8, .4, 1.2), CONC, 'Rock', pos=(0, -.2, -.6), bevel=B_L, cell=.8, chip=.25, bare='c8c4bc', mottle=.07)
    wbox(m, (8, .22, .3), CONCD, 'Rock', pos=(0, .11, -.15), bevel=B_L, cell=.5, chip=.35, bare='b8b4ac', mottle=.08)
    dd.stripes(m, 8, .16, M((0, .11, .005)), n=20, th=.008, ink=INK, haz=HAZ, worn=.8, seed=2, bevel=0)
    # steel nosing along the top of the kerb, bolted down
    wbox(m, (8, .012, .08), '7a7f86', 'Metal', pos=(0, .226, -.04), bevel=.003, cell=1.0, chip=.3, rust=.5)
    for i in range(8):
        m.cyl(.012, .008, RIV, 'Metal', pos=(-3.5 + i, .234, -.04), seg=6)
    # scupper slots let the rain out
    for x in (-2, 2):
        m.box((.3, .06, .01), '1a1a1c', 'Rock', pos=(x, .03, .004), bevel=0)
    return m


@model('Wall')
def wall():
    m = Model('Wall', 'Deck', ao=.7, aodist=2.5)
    n0 = wbox(m, (8, 36, 1.0), '8a8780', 'Rock', pos=(0, -16, -.5), bevel=B_XL, cell=2.0, chip=.2, bare='a8a49c', mottle=.09)
    def damp(f, l, rgb):  # damp and grime collect low down; a pale band of salt under each tie row
        y = l.vert.co.y
        k = max(0, min(1, (-24 - y) / 10))
        return mixc(rgb, hexc('5a5852'), .45 * k)
    repaint(m, n0, damp)
    for x in (-4, 4):
        wbox(m, (1.0, 36, 1.4), '77746e', 'Rock', pos=(x, -16, -.2), bevel=B_XL * 1.6, cell=2.0, chip=.2, bare='9a968e', mottle=.09)
        m.box((1.1, .3, 1.5), '6a675f', 'Rock', pos=(x, 1.85, -.2), bevel=B_L)
    for y in range(-32, 2, 6):
        m.box((8, .25, .2), '67645f', 'Rock', pos=(0, y, .02), bevel=B_L)
        for x in (-2.4, -.8, .8, 2.4):  # form-tie cones
            m.cyl(.035, .02, '55524c', 'Rock', pos=(x, y + 1.5, .005), rot=(90, 0, 0), seg=6)
    for x in (-2, 0, 2):  # formwork joints
        m.box((.03, 36, .004), '7a776f', 'Rock', pos=(x, -16, .002), bevel=0, vary=0)
    for x in (-1.6, 1.6):  # weep pipes, each with its stain
        m.cyl(.06, .2, '4a4f57', 'Metal', pos=(x, -3, .05), rot=(90, 0, 0), seg=8, caps=False)
        m.cyl(.045, .01, '151515', 'Metal', pos=(x, -3, .14), rot=(90, 0, 0), seg=8)
        streak(m, M((x, -3.05, .002)), 4.5, .35, '5e5040', '8a8780', seed=int(x))
    for i in range(4):
        x = R.uniform(-3, 3)
        streak(m, M((x, 1.9, .002)), R.uniform(3, 9), R.uniform(.15, .4), mixc(hexc(RUST), hexc('8a8780'), .4), '8a8780', seed=i + 5)
    return m


@model('Ladder')
def ladder():
    m = Model('Ladder', 'Deck', ao=.5, aodist=.4)
    # a steel ladder down the pit wall, with grab bars that curve over the edge onto the deck
    for x in (-.36, .36):
        n0 = len(m.bm.faces)
        m.box((.07, 35.2, .09), HAZ, 'Metal', pos=(x, -16.6, .28), bevel=B_S)
        wear(m, n0, B_S, chip=.4, rust=.5, mottle=.1)
        # grab hoops over the kerb
        m.tube([(x, .3, .28), (x, 1.2, .28), (x, 1.42, .2), (x, 1.42, -.45), (x, 1.2, -.6), (x, .02, -.6)], .035, HAZ, 'Metal', seg=8, exact=True, curve=2)
        m.box((.12, .02, .12), STEELD, 'Metal', pos=(x, .01, -.6), bevel=B_XS)
        for y in range(-32, 1, 6):  # wall brackets
            m.box((.06, .06, .3), STEELD, 'Metal', pos=(x, y, .13), bevel=B_XS)
            m.box((.14, .14, .015), STEELD, 'Metal', pos=(x, y, .007), bevel=B_XS)
    for i in range(100):
        y = -34 + .2 + i * .34
        if y > .9:
            break
        m.box((.72, .035, .035), STEEL if i % 9 else '9aa0a6', 'Metal', pos=(0, y, .28), rot=(45, 0, 0), bevel=0)
    m.box((.5, .16, .01), INK, 'Paint', pos=(0, .55, .33), bevel=.003)
    label(m, 'PIT', .1, HAZ, M((0, .55, .336)), depth=.003, font='Bungee-Regular.ttf')
    return m


@model('Lift')
def lift():
    m = Model('Lift', 'Deck', ao=.6, aodist=1.5)
    for x in (-1.2, 1.2):
        n0 = len(m.bm.faces)
        m.box((.25, 36, .25), HAZ, 'Metal', pos=(x, -14.5, .3), bevel=B_M)
        wear(m, n0, B_M, chip=.45, rust=.5, mottle=.1)
        m.box((.06, 36, .1), '3a3d44', 'Metal', pos=(x - math.copysign(.15, x), -14.5, .3), bevel=B_XS)  # guide rack
        for y in range(-32, 4, 3):
            m.box((.06, .06, .5), STEELD, 'Metal', pos=(x, y, .05), bevel=B_XS)
            m.box((.2, .2, .015), STEELD, 'Metal', pos=(x, y, .007), bevel=B_XS)
    # head frame: a beam, the winding drum with its motor, a beacon, the call box
    wbox(m, (2.8, .5, .4), HAZ, 'Metal', pos=(0, 3.5, .3), bevel=B_L, cell=.4, chip=.5, rust=.4)
    hz(m, 2.6, .3, (0, 3.5, .51), n=12, th=.01, seed=6)
    m.cyl(.3, .5, STEELD, 'Metal', pos=(0, 3.3, .75), rot=(0, 0, 90), seg=16, bevel=.02)
    for x in (-.25, .25):
        m.cyl(.36, .03, '3a3d44', 'Metal', pos=(x, 3.3, .75), rot=(0, 0, 90), seg=16)
    m.box((.4, .3, .3), NAVY, 'Metal', pos=(.6, 3.3, .75), bevel=B_S)
    for k in range(5):
        m.box((.42, .012, .26), '2a3a58', 'Metal', pos=(.6, 3.2 + k * .05, .75), bevel=0)
    m.cyl(.06, .08, INK, 'Metal', pos=(-.9, 3.79, .3), seg=10)
    m.lathe([(.05, 0), (.05, .08), (.03, .12), (0, .13)], 'ff9a2a', 'Emit', pos=(-.9, 3.83, .3), seg=10, exact=True)
    for x in (-.15, .15):
        m.cyl(.012, 2.0, '2a2a2e', 'Metal', pos=(x, 2.3, 1.05), seg=6)
    m.box((.22, .3, .1), MUSTARD, 'Metal', pos=(1.45, 1.0, .5), bevel=B_S)
    for k, c in enumerate((MINT, BRICK)):
        m.cyl(.03, .02, c, 'Plastic', pos=(1.45, 1.05 - k * .1, .56), rot=(90, 0, 0), seg=10)
    conduit(m, [(1.45, 1.15, .5), (1.45, 3.3, .5), (.8, 3.3, .5)], r=.016, every=.8)
    cage = m.part('Cage', pivot=(0, -31.8, 1.4))
    wbox(cage, (2.2, .12, 2.0), STEELD, 'Metal', pos=(0, -31.8, 1.4), bevel=B_S, cell=.5, chip=.4, rust=.5)
    for i in range(10):
        cage.box((2.0, .01, .04), '6a7079', 'Metal', pos=(0, -31.735, .5 + i * .2), bevel=0)
    for x in (-1.05, 1.05):
        for z in (.45, 2.35):
            cage.box((.08, 2.3, .08), HAZ, 'Metal', pos=(x, -30.7, z), bevel=B_XS)
    cage.box((2.2, .1, 2.0), HAZ, 'Metal', pos=(0, -29.55, 1.4), bevel=B_S)
    for s in (-1, 1):  # mesh side panels
        grille(cage, 1.8, 1.0, M((s * 1.05, -31.2, 1.4), (0, 90, 0)) @ Matrix.Rotation(0, 4, 'Z'), n=10, r=.008, color='9aa2aa')
        cage.box((.04, .04, 1.9), HAZ, 'Metal', pos=(s * 1.05, -30.7, 1.4), bevel=0)
    cage.box((2.2, 1.0, .03), '9aa2aa', 'Metal', pos=(0, -31.2, .42), bevel=0)
    cage.cyl(.03, 2.1, HAZ, 'Metal', pos=(0, -30.7, 2.4), rot=(0, 0, 90), seg=8)
    cage.text('LIFT', .4, INK, pos=(0, -31.2, 2.43), rot=(0, 180, 0), depth=.02)
    cage.box((.3, .3, .1), MUSTARD, 'Metal', pos=(-.8, -30.6, .5), bevel=B_S)
    cage.cyl(.035, .03, BRICK, 'Plastic', pos=(-.8, -30.6, .56), rot=(90, 0, 0), seg=10)
    return m


@model('Gantry')
def gantry():
    m = Model('Gantry', 'Deck', ao=.6, aodist=4)
    YEL, YELD = HAZ, 'c79a30'
    # lattice legs: four chords and bracing each side
    for x in (-9, 9):
        for z in (-3, 3):
            n0 = len(m.bm.faces)
            m.box((.6, 22, .6), YEL, 'Metal', pos=(x, 11, z), bevel=B_XL)
            wear(m, n0, B_XL, chip=.4, rust=.5, mottle=.1)
            m.box((1.2, .3, 1.2), '7a776f', 'Rock', pos=(x, .15, z), bevel=B_M)
            m.box((.8, .5, .8), YELD, 'Metal', pos=(x, .45, z), bevel=B_M)  # bogie
        m.box((.5, .5, 6.6), YEL, 'Metal', pos=(x, 22, 0), bevel=B_XL)
        for k in range(5):
            m.beam((x, k * 4.2 + .5, -3), (x, k * 4.2 + 4.5, 3), .12, YELD, 'Metal', square=True)
            m.beam((x, k * 4.2 + 4.5, -3), (x, k * 4.2 + 4.6, 3), .1, YELD, 'Metal', square=True)
        for y in range(2, 22, 2):  # ladder up the leg
            m.cyl(.025, .5, STEELD, 'Metal', pos=(x + math.copysign(.45, x), y, 3), rot=(0, 0, 90), seg=6) if False else None
    # box girders with a truss face, a rail on top, end trucks
    for z in (-3, 3):
        n0 = len(m.bm.faces)
        m.box((26, 1.2, .9), YEL, 'Metal', pos=(2, 22.8, z), bevel=B_XL)
        wear(m, n0, B_XL, chip=.4, rust=.4, mottle=.1)
        for i in range(13):
            x = -10.5 + i * 2
            m.beam((x, 22.3, z + math.copysign(.46, z)), (x + 1, 23.3, z + math.copysign(.46, z)), .06, YELD, 'Metal', square=True)
            m.beam((x + 1, 23.3, z + math.copysign(.46, z)), (x + 2, 22.3, z + math.copysign(.46, z)), .06, YELD, 'Metal', square=True)
        m.box((26, .12, .2), '4a4f57', 'Metal', pos=(2, 23.46, z), bevel=B_XS)
    for x in (-10.5, 14.5):
        hz(m, .9, 1.0, (x, 22.8, 0), rot=(0, 90, 0), n=4)
    # trolley, cab, cables and hook block
    m.box((3, 2.2, 6.5), INK, 'Metal', pos=(-1, 21.8, 0), bevel=B_XL)
    for z in (-2.8, 2.8):
        for x in (-2.2, .2):
            m.cyl(.3, .2, '3a3d44', 'Metal', pos=(x, 23.3, z), rot=(90, 0, 0), seg=12)
    m.box((2.2, 1.6, 1.6), '6fa5c4', 'Glass', pos=(-1, 21.2, 3.2), bevel=.04)
    for size, at in (((2.3, .1, 1.7), (0, .82, 0)), ((2.3, .1, 1.7), (0, -.82, 0)), ((.1, 1.6, 1.7), (-1.1, 0, 0)), ((.1, 1.6, 1.7), (1.1, 0, 0)), ((.06, 1.6, .06), (0, 0, .82))):
        m.box(size, INK, 'Metal', pos=(-1 + at[0], 21.2 + at[1], 3.2 + at[2]), bevel=B_S)
    cagelamp(m, (-1, 20.4, 3.5), r=.12, glow=AMBER, up=(0, -1, 0))
    m.lathe([(.12, 0), (.12, .1), (.06, .2), (0, .22)], 'ff9a2a', 'Emit', pos=(-1.8, 22.9, 0), seg=10, exact=True)
    for s in (-1, 1):
        m.beam((-1 + s * .5, 20.8, 0), (-1 + s * .5, 12, 0), .03, INK, 'Metal')
    m.box((2.2, .4, 1.4), HAZ, 'Metal', pos=(-1, 11.8, 0), bevel=B_L)
    hz(m, 2.0, .3, (-1, 11.8, .71), n=8, th=.01)
    for s in (-1, 1):
        m.cyl(.3, .25, '3a3d44', 'Metal', pos=(-1 + s * .5, 12.1, 0), rot=(90, 0, 0), seg=12)
    m.cyl(.08, .6, STEELD, 'Metal', pos=(-1, 11.3, 0), seg=10)
    m.torus(.3, .08, STEELD, 'Metal', pos=(-1.25, 10.75, 0), rot=(90, 0, 0), seg=14, rs=6, arc=.75, exact=True)
    return m


@model('Turbine')
def turbine():
    m = Model('Turbine', 'Deck', ao=.4, aodist=4)
    W_ = 'efefea'
    m.lathe([(2.0, 0), (2.0, .4), (1.25, .5), (1.2, 1.0), (.6, 40)], W_, 'Metal', pos=(0, 0, 0), seg=20, exact=True)
    for y in (13.3, 26.6):
        m.torus(1.2 - y / 40 * .6 + .01, .04, 'd8d8d2', 'Metal', pos=(0, y, 0), seg=20, rs=4, exact=True)
    m.box((.6, 2.0, .08), '6f7a80', 'Metal', pos=(0, 1.5, 1.19), bevel=.02)  # door
    for y in (6, 6.2, 6.4):
        m.box((2.6 - y * .03, .1, 2.6 - y * .03), BRICK, 'Paint', pos=(0, y, 0), bevel=0) if False else None
    m.box((1.6, 1.6, 4), W_, 'Metal', pos=(0, 40.5, -.6), bevel=.4)
    m.box((1.0, .4, 1.4), 'd8d8d2', 'Metal', pos=(0, 41.4, -1.4), bevel=.1)
    m.cyl(.12, .3, BRICK, 'Emit', pos=(0, 41.5, -2.3), seg=8)
    for x in (-.6, .6):
        m.box((.04, .5, 2.6), '7a8088', 'Metal', pos=(x * 1.35, 40.7, -.6), bevel=0)  # vents
    rot = m.part('Rotor', pivot=(0, 40.5, 1.5))
    rot.lathe([(0, 0), (.7, .1), (.72, .5), (.6, 1.4), (0, 1.8)], W_, 'Metal', pos=(0, 40.5, 1.3), rot=(90, 0, 0), seg=14)
    for i in range(3):
        a = math.radians(i * 120)
        def P(t, d=0):
            return (16 * t * math.cos(a) - d * math.sin(a), 40.5 + 16 * t * math.sin(a) + d * math.cos(a), 1.6)
        rot.tube([P(0), P(.08), P(.2, .25), P(.5, .15), P(.85, .05), P(1)], [.6, .55, .62, .4, .22, .1], W_, 'Metal', flat=.22, seg=8, exact=True)
        rot.tube([P(.86), P(1)], [.21, .1], BRICK, 'Paint', flat=.24, seg=8, exact=True)
    return m


@model('Wreck')
def wreck():
    m = Model('Wreck', 'Deck', ao=.7, aodist=3)
    # the bow of the old steamer Genesis, jutting out of the harbour wall (origin at the wall, bow towards +Z)
    HL, HB = 9.0, 3.0
    def _t(z): return min(1, max(0, (z - .5) / (HL - .5)))
    def beam_at(z): return HB * max(0, 1 - _t(z) ** 2.3) ** .55
    def top_at(z): return 2.4 + .75 * _t(z) ** 2
    def keel_at(z): return -2.4 + 3.9 * _t(z) ** 2.6
    def hull_pt(z, v, s):
        """A point on the hull side: v=0 at the gunwale, v=1 at the keel; s=+1 starboard (+X), -1 port."""
        y = top_at(z) + (keel_at(z) - top_at(z)) * v
        return (s * beam_at(z) * max(0, 1 - v ** 3.2) ** .5, y, z)
    ZS = [-2.2, -1, 0, 1, 2, 3, 4, 5, 6, 6.8, 7.5, 8.1, 8.6, HL]
    def hull_band(v0, v1, color, mat, steps=4):
        for s in (1, -1):
            vs, fs = [], []
            vv = [v0 + (v1 - v0) * k / steps for k in range(steps + 1)]
            for z in ZS:
                for v in vv:
                    vs.append(hull_pt(z, v, s))
            n = len(vv)
            for i in range(len(ZS) - 1):
                for j in range(n - 1):
                    q = [i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1]
                    fs.append(q if s > 0 else q[::-1])
            m.poly(vs, fs, color, mat, recalc=False, vary=0)
    hull_band(0, .4, '2f5559', 'Metal')     # weathered teal topsides
    hull_band(.4, .46, 'd8ccb0', 'Paint', 1)  # the cream boot stripe
    hull_band(.46, 1, '9a3f2e', 'Metal')    # red-oxide bottom, rusting
    # the deck: worn planks between the gunwales
    vs, fs = [], []
    for z in ZS:
        vs += [hull_pt(z, 0, -1), hull_pt(z, 0, 1)]
    for i in range(len(ZS) - 1):
        fs.append([2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1])
    m.poly([(x, y - .02, z) for x, y, z in vs], fs, '7a5536', 'Wood', recalc=False, vary=0)
    for k in range(-5, 6):  # plank seams
        x = k * .5
        z1 = max(z for z in [i * .1 for i in range(-22, 90)] if beam_at(z) > abs(x) + .2)
        m.box((.025, .012, z1 + 2.2), '4a3220', 'Wood', pos=(x, top_at(0) - .005, (z1 - 2.2) / 2), bevel=0)
    # gunwale cap and rail posts
    for s in (1, -1):
        pts = [hull_pt(z, 0, s) for z in ZS]
        m.tube([(x, y + .04, z) for x, y, z in pts], .07, '24393d', 'Metal', seg=6, curve=2)
        for z in [i * .9 - 1.8 for i in range(11)]:
            if z > HL - .6: break
            x, y, _ = hull_pt(z, 0, s)
            x -= s * .08
            m.cyl(.035, .75, 'b8a98a', 'Metal', pos=(x, y + .42, z), seg=6)
        rail = [hull_pt(z, 0, s) for z in ZS if z < HL - .4]
        m.tube([(x - s * .08, y + .8, z) for x, y, z in rail], .04, 'b8a98a', 'Metal', seg=6, curve=2)
        # portholes along the topsides
        for z in (-.8, .6, 2.0, 3.4, 4.8):
            x, y, _ = hull_pt(z, .2, s)
            dz = .5
            ang = math.degrees(math.atan2(beam_at(z + dz) - beam_at(z - dz), 2 * dz))
            m.torus(.22, .045, 'c9a24a', 'Metal', pos=(x + s * .02, y, z), rot=(0, s * ang, 90), seg=16, rs=6)
            m.cyl(.19, .02, '1b2228', 'Glass', pos=(x, y, z), rot=(0, s * ang, 90), seg=16)
        # the name on both bows, and hull plate seams
        x, y, _ = hull_pt(6.4, .17, s)
        ang = math.degrees(math.atan2(beam_at(6.9) - beam_at(5.9), 1))
        m.text('GENESIS', .42, 'e8dcc0', pos=(x + s * .03, y, 6.4), rot=(0, s * 90 - ang * s, 0), depth=.03, font='Bungee-Regular.ttf')
        for z in (1.2, 3.6, 5.8):
            a, b2 = hull_pt(z, .02, s), hull_pt(z, .95, s)
            m.beam((a[0] + s * .015, a[1], z), (b2[0] + s * .015, b2[1], z), .018, '22343a', 'Metal', seg=4)
        # hawse pipe and an anchor chain spilling down into the heap
        hx, hy, _ = hull_pt(7.6, .12, s)
        m.torus(.2, .07, '3a3f45', 'Metal', pos=(hx + s * .04, hy, 7.6), rot=(0, s * 60, 90), seg=14, rs=6)
        for i in range(9 if s > 0 else 5):
            m.torus(.11, .03, '5a4232', 'Metal', pos=(hx + s * (.12 + i * .02), hy - .12 - i * .2, 7.6 - i * .05),
                    rot=(0, 90 * (i % 2), 0), scale=(1, 1, 1.6), seg=10, rs=5)
    # rust streaks bleeding from the portholes and the hawse pipe
    for s in (1, -1):
        for z in (.6, 2.0, 3.4, 7.6):
            x, y, _ = hull_pt(z, .3, s)
            m.box((.012, .9, .16), '7d4a2a', 'Metal', pos=(x + s * .01, y - .3, z), rot=(0, s * 90, 0), bevel=0, vary=.15)
    # barnacles and shells along the red bottom
    for i in range(70):
        z = R.uniform(-1.5, 8.2)
        v = R.uniform(.55, .95)
        s = R.choice((1, -1))
        x, y, _ = hull_pt(z, v, s)
        m.ball(R.uniform(.04, .1), R.choice(('d8d2c4', 'b7b0a2', '8f8a80')), 'Rock', pos=(x, y, z), scale=(1, .6, 1))
    # deck gear: the welded cargo hatch, a windlass, bollards and the stump of the foremast
    m.box((1.5, .38, 1.5), '24393d', 'Metal', pos=(0, top_at(1.5) + .17, 1.5), bevel=.03)
    m.torus(.5, .035, 'd08a3a', 'Metal', pos=(0, top_at(1.5) + .38, 1.5), seg=24, rs=5)  # weld bead
    hatch = m.part('Hatch', pivot=(-.5, top_at(1.5) + .38, 1.5))
    hatch.cyl(.48, .1, '5a5d66', 'Metal', pos=(0, top_at(1.5) + .42, 1.5), seg=20, bevel=.02)
    hatch.box((.6, .05, .08), STEELD, 'Metal', pos=(0, top_at(1.5) + .5, 1.5), bevel=.01)
    hatch.cyl(.08, .06, 'c9a24a', 'Metal', pos=(.3, top_at(1.5) + .5, 1.5), seg=8)
    wz = 6.3
    m.cyl(.36, 1.2, '3a3f45', 'Metal', pos=(0, top_at(wz) + .45, wz), rot=(0, 0, 90), seg=16, bevel=.02)
    for s in (1, -1):
        m.box((.16, .7, .7), '24393d', 'Metal', pos=(s * .66, top_at(wz) + .35, wz), bevel=.02)
        for dz in (0, .45):
            m.cyl(.13, .42, '1f2a2e', 'Metal', pos=(s * 1.7, top_at(4.2 + dz) + .2, 4.2 + dz), seg=12, bevel=.02)
    m.cyl(.24, 2.6, '6b4527', 'Wood', pos=(.2, top_at(3.2) + 1.2, 3.2), rot=(8, 0, -14), r2=.17, seg=10)
    m.beam((-.8, top_at(3.2) + 2.1, 3.0), (1.3, top_at(3.2) + 2.5, 3.1), .07, '5a3a22', 'Wood', seg=6)
    for s in (1, -1):
        m.tube([(s * .05 + .5, top_at(3.2) + 2.4, 3.2), (s * 1.6, top_at(2.5) + 1, 2.5), (s * 2.6, top_at(1.4) + .1, 1.4)], .015, '3b3226', 'Cloth', seg=4)
    # the wheelhouse, smashed in against the wall
    WZ = -.9
    m.box((3.4, 1.9, 1.9), 'd8ccb0', 'Paint', pos=(0, top_at(WZ) + .95, WZ), bevel=.04)
    m.box((3.6, .14, 2.1), '24393d', 'Metal', pos=(0, top_at(WZ) + 1.95, WZ), rot=(0, 0, 6), bevel=.03)
    for x in (-1.05, -.35, .35, 1.05):
        m.box((.5, .55, .05), '1b2228', 'Glass', pos=(x, top_at(WZ) + 1.3, WZ + .96), bevel=0)
        m.box((.58, .07, .06), '2f5559', 'Metal', pos=(x, top_at(WZ) + 1.6, WZ + .97), bevel=0)
    m.box((.7, 1.3, .06), '2f5559', 'Metal', pos=(1.3, top_at(WZ) + .65, WZ + .96), bevel=.01)
    m.cyl(.3, .06, 'c9a24a', 'Metal', pos=(-1.2, top_at(WZ) + 1.75, WZ + 1.0), rot=(90, 0, 0), seg=16)  # ship's bell
    # a little navigation lamp on the stem
    m.cyl(.1, .22, 'c9a24a', 'Metal', pos=(0, top_at(HL - .5) + .35, HL - .5), seg=10)
    m.ball(.08, 'ff9a3c', 'Emit', pos=(0, top_at(HL - .5) + .5, HL - .5))

    # --- second pass: plate strakes, a lifebuoy, a searchlight and mast, rope and a crate, more rust
    for s in (1, -1):
        for v in (.13, .27, .6, .76):
            pts = [hull_pt(z, v, s) for z in ZS[:-1]]
            m.tube([(x + s * .012, y, z) for x, y, z in pts], .014, '24393d' if v < .4 else '7a3226', 'Metal', seg=4, exact=True, curve=2)
    lb = M((1.0, top_at(WZ) + 1.2, WZ + .99))
    for k in range(4):
        lb_c = BRICK if k % 2 else CREAM
        m.torus(.26, .06, lb_c, 'Plastic', matrix=lb @ Matrix.Rotation(math.pi / 2 * k, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X'), seg=8, rs=8, arc=.25, exact=True)
    m.box((.04, .1, .02), INK, 'Metal', pos=(1.0, top_at(WZ) + 1.48, WZ + .97), bevel=0)
    handle(m, (1.5, top_at(WZ) + .6, WZ + .99), (1.5, top_at(WZ) + .8, WZ + .99), (0, 0, 1), r=.012, off=.04)
    m.box((.8, .04, .08), '24393d', 'Metal', pos=(-.7, top_at(WZ) + 1.0, WZ + .99), bevel=.006)
    # searchlight and a bent radio mast on the wheelhouse roof
    ry = top_at(WZ) + 2.02
    m.cyl(.08, .2, '24393d', 'Metal', pos=(.9, ry + .1, WZ), seg=10)
    sl = facing((.9, ry + .32, WZ + .05), (0, .25, 1))
    m.lathe([(.12, -.18), (.16, -.1), (.17, .12), (.16, .14)], 'c9c3b0', 'Metal', matrix=sl, seg=14, exact=True)
    m.cyl(.15, .01, '3a4a50', 'Glass', matrix=sl @ Matrix.Translation((0, .135, 0)), seg=14)
    m.tube([(-1.0, ry, WZ - .3), (-1.0, ry + 1.6, WZ - .3), (-.9, ry + 2.1, WZ - .1), (-.6, ry + 2.3, WZ + .2)], .03, '5a5e64', 'Metal', seg=6, exact=True, curve=2)
    m.beam((-1.25, ry + 1.4, WZ - .3), (-.75, ry + 1.4, WZ - .3), .015, '5a5e64', 'Metal', seg=4)
    cable(m, (-1.0, ry + 1.5, WZ - .3), (1.4, ry, WZ - .9), sag=.3, r=.008)
    # rope coil and a crate on the foredeck, a broken rail section hanging out
    for k in range(4):
        m.torus(.32 - k * .06, .035, 'a8946a', 'Cloth', pos=(-1.1, top_at(5) + .04 + k * .05, 5.0), seg=14, rs=5, exact=True)
    n0 = len(m.bm.faces)
    m.plank((.6, .45, .5), WOOD, pos=(1.2, top_at(2.8) + .22, 2.8), rot=(0, 18, 0), vary=.05)
    wear(m, n0, .012, chip=.4, bare='c49a6a')
    for y in (.08, .36):
        m.box((.62, .04, .52), WOODD, 'Wood', pos=(1.2, top_at(2.8) + y, 2.8), rot=(0, 18, 0), bevel=.006)
    x0, y0, _ = hull_pt(4.6, 0, 1)
    m.tube([(x0 - .08, y0 + .8, 4.1), (x0 + .25, y0 + .3, 4.6), (x0 + .5, y0 - .3, 5.0)], .04, 'b8a98a', 'Metal', seg=6, exact=True, curve=2)
    return m



for name, fn in BUILD:
    if ONLY and name not in ONLY:
        continue
    R = random.Random(name)
    fn()

if ONLY:
    finish_all(None, os.environ.get('DECK_SHEET'))
else:
    finish_all(os.path.join(os.path.dirname(__file__), 'deck.blend'),
               os.path.join(os.path.dirname(__file__), '..', 'ref', 'deck_sheet.png'))
