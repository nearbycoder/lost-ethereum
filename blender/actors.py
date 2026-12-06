"""Things that move: Nonce the cat, VAL the robot, drones, miners, and the tools you hold.

blender -b -P blender/actors.py </dev/null

The game animates these by sub-part name and pivot (see LostBuild.cs, Cat.cs, Robot.cs, Drone.cs, Miner.cs):
  Cat:   Body, Head, Tail          Val: Tread, Core, Arms, Head, Eye (child of Head, scaled round its pivot)
  Drone: Rotor0..3 (spin on local Y)                Miner: Drill (spins on local Y)
The tools are single meshes held at the camera, +Z forward, so their back, top and left side get the detail.
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
from actors_detail import *

reset()
INK, STEEL, STEELD, HAZ, CREAM = '2b2a2e', '8a9098', '4a4f57', 'e9b93a', 'e8dcc0'
ETH, ETHD, CORAL, MINT, TEAL, RUST, NAVY = '6f63d9', '4a4199', 'e77a5f', '8fc9a8', '3f8f8a', 'b8643a', '34486b'
ORANGE, GINGER, GINGERD, WHITE, PINK = 'e0913f', 'de8a34', 'a8551c', 'f4ece0', 'eba3a0'
GINGERL = 'f0b46a'


def smooth01(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- Nonce, a ginger landfill cat (about 45 cm long)
def cat_fur(c, f):
    """Ginger tabby with a white bib, belly and socks; stripes are painted into the vertex colours."""
    x, y, z = c
    g, gd, gl, w = col(GINGER), col(GINGERD), col(GINGERL), col(WHITE)
    n = noise.noise(Vector((x * 18, y * 18, z * 18)))
    # tabby bands across the back and flanks, stronger along the spine
    s = .5 + .5 * math.sin(z * 62 + abs(x) * 26 - y * 8 + n * 1.8)
    band = smooth01(.58, .8, s) * smooth01(.12, .2, y) * (.65 + .35 * smooth01(.2, .3, y))
    base = mixc(gl, g, smooth01(.1, .26, y))
    base = mixc(base, gd, band * .8)
    base = mixc(base, gd, smooth01(.27, .33, y) * smooth01(.05, 0, abs(x)) * .55)  # dark spine line
    # white: bib on the chest, the belly, and the socks
    bib = smooth01(.075, .05, abs(x) - (y - .15) * .2) * smooth01(.04, .1, z) * smooth01(.3, .22, y)
    belly = smooth01(.06, .035, abs(x)) * smooth01(.15, .11, y)
    sock = smooth01(.07, .045, y + n * .01)
    wt = max(bib, belly, sock)
    return mixc(base, w, wt)


def cat_head(c, f):
    x, y, z = c
    g, gd, gl, w = col(GINGER), col(GINGERD), col(GINGERL), col(WHITE)
    n = noise.noise(Vector((x * 30, y * 30, z * 30)))
    base = mixc(gl, g, smooth01(.31, .38, y))
    # the tabby "M" on the forehead and stripes on the cheeks
    m = 0
    if y > .375 and z > .17:
        for cx in (0, .022, -.022):
            m = max(m, smooth01(.008, .003, abs(x - cx - (y - .4) * (cx * 3))))
        m *= smooth01(.375, .395, y)
    ck = 0
    if abs(x) > .075:
        ck = smooth01(.55, .85, .5 + .5 * math.sin(y * 150 + abs(x) * 30 + n)) * smooth01(.075, .095, abs(x)) * smooth01(.38, .35, y)
    base = mixc(base, gd, max(m, ck) * .8)
    base = mixc(base, gd, smooth01(.12, .05, z) * smooth01(.38, .43, y) * .5)
    # white muzzle and chin
    mz = smooth01(.05, .03, (Vector((x * .9, (y - .318) * 1.25, (z - .27) * .7))).length + n * .004)
    return mixc(base, w, mz)


m = Model('Cat', 'Actors', ao=.55, aodist=.12)
body = m.part('Body', pivot=(0, 0, 0))
legs = []
for sx in (-1, 1):
    legs += [('limb', [(sx * .056, .2, .1), (sx * .058, .12, .125), (sx * .054, .045, .13), (sx * .054, .022, .138)], [.044, .03, .025, .026]),
             ('ball', (sx * .054, .02, .148), .03, (1, .6, 1.25)),
             ('ball', (sx * .066, .17, -.12), .072, (.72, 1.05, 1.08)),
             ('limb', [(sx * .068, .15, -.15), (sx * .066, .09, -.18), (sx * .062, .045, -.155), (sx * .06, .022, -.13)], [.05, .032, .025, .026]),
             ('ball', (sx * .06, .02, -.118), .03, (1, .6, 1.3))]
body.blend([('ball', (0, .215, .075), .1, (1.02, .98, 1.05)),
            ('ball', (0, .205, -.02), .102, (.94, .92, 1.25)),
            ('ball', (0, .21, -.12), .098, (1.06, .95, 1.0)),
            ('ball', (0, .272, .128), .066, (1, 1, 1.05)),
            ('ball', (0, .162, .1), .07, (.95, .9, 1.0))] + legs,
           GINGER, 'Cloth', voxel=.0055, smooth=10, tris=3300, colorfn=cat_fur)
# a violet collar with an amber tag
neck = Vector((0, .275, .145))
nd = Vector((0, .48, .88)).normalized()
ring(body, .064, .0078, ETHD, 'Cloth', along(neck, nd), seg=26, rs=6)
ring(body, .0655, .0032, ETH, 'Cloth', along(neck + nd * .004, nd), seg=26, rs=4)
tagp = Vector((0, .2, .19))
tn = Vector((0, -.25, 1)).normalized()
ring(body, .006, .0018, 'c9a04a', 'Metal', Matrix.Translation(tagp + Vector((0, .018, -.004))) @ Matrix.Rotation(math.pi / 2, 4, 'Z'), seg=10, rs=4)
ccyl(body, .016, .004, AMBER, 'Metal', along(tagp, tn), seg=18, b=.0012)
eth_logo(body, frame(tagp + tn * .002, tn), .009, ETHD, '3a2f86', 'Metal', .0008)

head = m.part('Head', pivot=(0, .32, .17), parent=body)
head.blend([('ball', (0, .37, .2), .084, (1.1, .9, .95)),
            ('ball', (0, .355, .21), .082, (1.18, .86, .92)),
            ('ball', (.044, .33, .23), .05, (1.12, .82, .92)),
            ('ball', (-.044, .33, .23), .05, (1.12, .82, .92)),
            ('ball', (.016, .322, .27), .025, (1.05, .85, .9)),
            ('ball', (-.016, .322, .27), .025, (1.05, .85, .9)),
            ('ball', (0, .308, .262), .02, (1.1, .8, .9))],
           GINGER, 'Cloth', voxel=.004, smooth=8, tris=2300, colorfn=cat_head)
skull = BVHTree.FromBMesh(head.bm)


def on_head(p, toward=(0, 0, 1), sink=.006):
    """Where a ray from the middle of the skull through p meets the fur, pushed in by sink; and the surface normal there."""
    o = Vector((0, .355, .2))
    hit, nrm, _, _ = skull.ray_cast(o, (Vector(p) - o).normalized(), 1)
    return hit - nrm * sink, (nrm + Vector(toward) * 1.1).normalized()


for s in (-1, 1):
    # ears: a rounded triangle, cupped pink inside, with a tuft
    ear = [(-.038, 0), (-.024, .03), (-.01, .058), (-.003, .066), (.004, .064), (.012, .055), (.03, .028), (.04, 0)]
    E = Matrix.Translation((s * .052, .418, .19)) @ Euler((math.radians(-12), math.radians(s * -18), math.radians(s * -20)), 'YXZ').to_matrix().to_4x4()
    head.prism(ear, .016, GINGER, 'Cloth', matrix=E @ Matrix.Translation((0, -.012, 0)), bevel=.005, vary=0,
               colorfn=lambda c, f: mixc(col(GINGER), col(GINGERD), smooth01(.02, .05, c.y)))
    inner = [(-.026, .002), (-.014, .03), (-.004, .05), (.003, .049), (.012, .036), (.026, .004)]
    head.prism(inner, .006, PINK, 'Cloth', matrix=E @ Matrix.Translation((0, -.008, .007)), bevel=.0025, vary=0,
               colorfn=lambda c, f: mixc(col('f4c2bd'), col('c97f7d'), smooth01(.0, .04, c.y)))
    for k in range(3):
        head.tube([E @ Vector((-.012 + k * .009, -.004, .011)), E @ Vector((-.008 + k * .006, .02, .013)), E @ Vector((-.004 + k * .004, .038, .009))],
                  [.0035, .0025, .0008], WHITE, 'Cloth', seg=5, curve=3, exact=True, vary=0)
    # big glossy eyes: a domed iris with a round pupil painted in, a dark lid line and two catch-lights
    ep, ed = on_head((s * .039, .362, .27), sink=.0068)
    Me = along(ep, ed, s * 8) @ Matrix.Diagonal((1.08, 1, 1, 1))
    ER, EH, RP = .0232, .0088, .0108
    prof = []
    for r_ in (0, RP * .5, RP - .0006, RP + .0006, ER * .62, ER * .86 - .0006, ER * .86 + .0006, ER * .97, ER):
        prof.append((r_, EH * math.sqrt(max(0, 1 - (r_ / ER) ** 2))))
    prof.append((ER * .9, -.004))

    def iris(c, f):
        d = math.hypot(c.x, c.z)
        if d < RP: return col('120d0c')
        if d > ER * .86: return col('3d4a1a')
        return mixc(col('d9ec7c'), col('5f9a2e'), smooth01(RP, ER * .86, d) * .9)
    head.lathe(prof, 'a9d34f', 'Glass', matrix=Me, seg=24, exact=True, vary=0, colorfn=iris)
    ring(head, ER * 1.0, .0024, '3a2416', 'Cloth', Me @ Matrix.Translation((0, .0012, 0)), seg=24, rs=4, vary=0)
    for hx, hz, hr in ((-.42, .36, .0055), (.34, -.4, .0026)):
        q = Vector((hx * ER, 0, -hz * ER))
        d = q.length / ER
        q.y = EH * math.sqrt(max(0, 1 - d * d)) + .0002
        ccyl(head, hr, .0012, 'ffffff', 'Emit', Me @ Matrix.Translation(q), seg=10, vary=0)
    # whiskers fanning from the muzzle pads
    for k in range(3):
        a = Vector((s * .03, .322 - k * .006, .282))
        b = Vector((s * .085, .33 - k * .016, .29 - k * .004))
        c = Vector((s * .135, .325 - k * .03, .283 - k * .01))
        head.tube([a, b, c], [.0013, .0011, .0005], 'fbf7ef', 'Plastic', seg=4, curve=3, exact=True, vary=0)
    # brow whiskers
    head.tube([(s * .028, .392, .262), (s * .045, .418, .262), (s * .056, .43, .25)], [.0009, .0007, .0004], 'fbf7ef', 'Plastic', seg=3, curve=2, exact=True, vary=0)
# nose and mouth
head.prism([(-.011, .004), (.011, .004), (.0065, -.003), (0, -.0075), (-.0065, -.003)], .008, PINK, 'Plastic', pos=(0, .336, .289),
           rot=(-18, 0, 0), bevel=.0025, vary=0, colorfn=lambda c, f: mixc(col('d97c7c'), col('f3b5b2'), smooth01(-.005, .004, c.y)))
head.tube([(0, .327, .292), (0, .321, .293)], .0011, '5a3326', 'Plastic', seg=4, exact=True, vary=0)
for s in (-1, 1):
    head.tube([(0, .3205, .293), (s * .006, .3175, .2915), (s * .012, .3205, .2885)], .0011, '5a3326', 'Plastic', seg=4, curve=3, exact=True, vary=0)

# a bigger head is a cuter head
hp = head.pivot
for v in head.bm.verts:
    v.co = hp + (v.co - hp) * 1.08

tail = m.part('Tail', pivot=(0, .27, -.21), parent=body)
tp = [(0, .27, -.205), (0, .3, -.27), (0, .36, -.32), (0, .44, -.34), (.015, .51, -.32), (.04, .55, -.285), (.06, .555, -.255)]
tr = [.026, .026, .024, .023, .021, .018, .012]
base = Vector(tp[0])


def tail_fur(c, f):
    d = (Vector(c) - base).length
    s = .5 + .5 * math.sin(d * 68)
    return mixc(mixc(col(GINGER), col(GINGERD), smooth01(.55, .8, s) * .85), col(GINGERD), smooth01(.32, .38, d))


tail.blend([('limb', tp, tr)], GINGER, 'Cloth', voxel=.004, smooth=3, tris=260, colorfn=tail_fur)

# ---------------------------------------------------------------- VAL: four parts on the workbench, and the walking robot
XA = (1, 0, 0)
m = Model('Val', 'Actors', ao=.7, aodist=.25)
tread = m.part('Tread', pivot=(0, 0, 0))
for s in (-1, 1):
    X = s * .22
    track(tread, X, (.1, 0), .085, .42, .15, .026, RUBBER, '2b2a30', n=36, every=3)
    for z in (-.21, .21):
        ccyl(tread, .074, .1, STEELD, 'Metal', along((X, .1, z), XA), seg=14, b=.01)
        ccyl(tread, .046, .114, HAZ, 'Paint', along((X, .1, z), XA), seg=10, b=.006)
        bolt(tread, (X + s * .057, .1, z), (s, 0, 0), r=.014)
    tread.prism(gear_outline(10, .052, .064), .11, STEEL, 'Metal', matrix=frame((X, .1, 0), XA))
    ccyl(tread, .03, .122, STEELD, 'Metal', along((X, .1, 0), XA), seg=12, b=.004)
    # fender over the track
    tread.box((.17, .018, .5), HAZ, 'Paint', pos=(X, .21, 0), bevel=.007)
    hazard(tread, frame((X + s * .0855, .203, .17), (s, 0, 0)), .1, .02, 5)
    hazard(tread, frame((X + s * .0855, .203, -.17), (s, 0, 0)), .1, .02, 5)
tread.box((.3, .09, .44), STEELD, 'Metal', pos=(0, .17, 0), bevel=.018, seg=2)
tread.box((.24, .03, .36), STEEL, 'Metal', pos=(0, .225, 0), bevel=.008)
ccyl(tread, .09, .04, INK, 'Metal', Matrix.Translation((0, .25, 0)), seg=16, b=.008)
tread.box((.32, .05, .04), INK, 'Rubber', pos=(0, .14, .24), bevel=.015)
for s in (-1, 1):
    led(tread, (s * .11, .17, .222), (0, 0, 1), .01, AMBER)

core = m.part('Core', pivot=(0, .25, 0))
core.box((.46, .42, .36), HAZ, 'Paint', pos=(0, .48, 0), bevel=.05, seg=3)
core.box((.47, .03, .37), STEELD, 'Metal', pos=(0, .29, 0), bevel=.012, seg=2)
core.box((.468, .012, .368), INK, 'Metal', pos=(0, .62, 0), bevel=.004)
# chest: a bezelled panel of lights and a speaker grille
core.box((.32, .19, .03), INK, 'Metal', pos=(0, .47, .175), bevel=.012, seg=2)
core.box((.29, .16, .02), '1b1c22', 'Screen', pos=(0, .47, .184), bevel=.006)
for i, c in enumerate((MINT, AMBER, ETH)):
    led(core, (-.085 + i * .05, .51, .193), (0, 0, 1), .013, c)
for i in range(5):
    core.box((.1, .007, .004), STEELD, 'Metal', pos=(.075, .42 + i * .015, .195), bevel=0, vary=0)
for k in range(6):
    core.box((.022, .01, .004), [MINT, MINT, MINT, AMBER, CORAL, '2a2c33'][k], 'Emit' if k < 5 else 'Metal', pos=(-.095 + k * .026, .425, .195), bevel=0, vary=0)
core.text('VAL', .066, INK, pos=(0, .585, .181), rot=(0, 180, 0), depth=.006)
hazard(core, frame((0, .315, .181), (0, 0, 1)), .44, .028, 11)
for sx in (-1, 1):
    screw(core, (sx * .2, .6, .181), (0, 0, 1), .007)
    # shoulder sockets and side vents
    ccyl(core, .075, .03, STEELD, 'Metal', along((sx * .232, .6, 0), XA), seg=14, b=.008)
    ccyl(core, .05, .036, INK, 'Metal', along((sx * .232, .6, 0), XA), seg=12)
    vent(core, frame((sx * .231, .43, 0), (sx, 0, 0)), .2, .12, 5)
# back: a battery with a glowing ether window
core.box((.3, .26, .07), STEELD, 'Metal', pos=(0, .47, -.2), bevel=.02, seg=2)
core.box((.2, .07, .02), '201a40', 'Glass', pos=(0, .5, -.236), bevel=.006)
for k in range(4):
    core.box((.036, .044, .01), ETHL if k < 3 else '3a3466', 'Emit', pos=(-.06 + k * .04, .5, -.244), bevel=.003, vary=0)
eth_logo(core, frame((0, .41, -.236), (0, 0, -1)), .026, ETHL, ETHD)
for sx in (-1, 1):
    core.box((.03, .3, .03), INK, 'Rubber', pos=(sx * .16, .47, -.235), bevel=.01)
ccyl(core, .05, .04, STEELD, 'Metal', Matrix.Translation((0, .69, 0)), seg=16, b=.008)

arms = m.part('Arms', pivot=(0, .55, 0))
for s in (-1, 1):
    sh, el, wr = Vector((s * .27, .6, 0)), Vector((s * .36, .39, .08)), Vector((s * .34, .31, .24))
    lball(arms, .056, STEELD, 'Metal', pos=sh, seg=10, rings=5)
    ccyl(arms, .062, .03, HAZ, 'Paint', along(sh + Vector((s * .03, 0, 0)), XA), seg=14, b=.008)
    ccyl(arms, .028, (el - sh).length, STEEL, 'Metal', along((sh + el) / 2, el - sh), seg=12)
    arms.box((.056, .14, .05), HAZ, 'Paint', matrix=along(sh.lerp(el, .45), el - sh), bevel=.014)
    arms.beam(sh.lerp(el, .2) + Vector((0, 0, -.035)), sh.lerp(el, .85) + Vector((0, 0, -.035)), .008, CHROME, 'Metal', seg=8)
    lball(arms, .04, STEELD, 'Metal', pos=el, seg=10, rings=5)
    ccyl(arms, .044, .06, INK, 'Rubber', along(el, XA), seg=12, b=.01)
    ccyl(arms, .024, (wr - el).length, STEEL, 'Metal', along((el + wr) / 2, wr - el), seg=12)
    # a rubber gaiter over the forearm
    L = (wr - el).length
    prof = [(.024, .03)] + [(.032 if k % 2 else .026, .045 + k * .012) for k in range(9)] + [(.024, .16)]
    arms.lathe(prof, RUBBER, 'Rubber', matrix=along(el, wr - el), seg=8, exact=True)
    # gripper: a wrist collar and two fingers
    d = (wr - el).normalized()
    ccyl(arms, .034, .03, HAZ, 'Paint', along(wr, d), seg=12, b=.006)
    ccyl(arms, .024, .03, STEELD, 'Metal', along(wr + d * .025, d), seg=10)
    for fy in (-1, 1):
        f0 = wr + d * .035 + Vector((0, fy * .018, 0))
        f1 = f0 + d * .035 + Vector((0, fy * .012, 0))
        f2 = f1 + d * .03 + Vector((0, -fy * .016, 0))
        arms.tube([f0, f1, f2], [.011, .009, .007], CORAL, 'Plastic', seg=6, curve=2, exact=True)
        lball(arms, .009, STEELD, 'Metal', pos=f1, seg=6, rings=3)

headp = m.part('Head', pivot=(0, .7, 0))
headp.lathe([(0, .705), (.036, .705), (.04, .712), (.04, .722), (.034, .728), (.038, .734), (.038, .744), (.032, .75), (.036, .756), (.036, .766), (0, .766)],
            RUBBER, 'Rubber', seg=14, exact=True)
headp.box((.35, .225, .245), CREAM, 'Plastic', pos=(0, .86, 0), bevel=.055, seg=3)
headp.box((.3, .026, .22), STEELD, 'Metal', pos=(0, .762, 0), bevel=.01, seg=2)
headp.box((.285, .165, .02), INK, 'Metal', pos=(0, .865, .117), bevel=.02, seg=2)
headp.box((.255, .135, .02), '0d1a14', 'Screen', pos=(0, .865, .123), bevel=.012, seg=2)
for s in (-1, 1):
    # ear discs: amber lamp in a steel cup
    ccyl(headp, .06, .025, STEELD, 'Metal', along((s * .18, .86, 0), XA), seg=14, b=.008)
    ccyl(headp, .042, .03, HAZ, 'Paint', along((s * .185, .86, 0), XA), seg=12, b=.006)
    led(headp, (s * .2, .86, 0), (s, 0, 0), .016, AMBER)
    for k in range(2):
        a = k * math.pi + math.pi / 4
        screw(headp, (s * .193, .86 + math.cos(a) * .05, math.sin(a) * .05), (s, 0, 0), .0045)
    screw(headp, (s * .125, .935, .118), (0, 0, 1), .005)
# antenna with a little lamp, and a carry handle
ccyl(headp, .02, .02, STEELD, 'Metal', Matrix.Translation((.1, .975, -.03)), seg=10, b=.004)
headp.beam((.1, .98, -.03), (.13, 1.08, -.05), .006, CHROME, 'Metal', seg=6)
lball(headp, .018, AMBER, 'Emit', pos=(.132, 1.09, -.052), seg=12, rings=6)
headp.tube([(-.08, .97, -.06), (-.08, 1.0, -.04), (-.08, 1.01, .0), (-.08, 1.0, .04), (-.08, .97, .06)], .008, STEELD, 'Metal', curve=2, seg=6, exact=True)
for z in (-.06, .06):
    ccyl(headp, .014, .01, INK, 'Metal', Matrix.Translation((-.08, .972, z)), seg=10, b=.003)
for k in range(4):
    headp.box((.11, .006, .012), '2c2e34', 'Metal', pos=(.035, .973, -.07 + k * .02), bevel=0, vary=0)
eye = m.part('Eye', pivot=(0, .86, .13), parent=headp)
FZ = Matrix.Rotation(math.pi / 2, 4, 'X')
for s in (-1, 1):
    E = Matrix.Translation((s * .058, .868, .1335)) @ FZ @ Matrix.Diagonal((1, 1, 1.3, 1))
    ccyl(eye, .025, .006, '6fd04f', 'Emit', E, seg=18, vary=0)
    ccyl(eye, .017, .004, 'a6f27e', 'Emit', E @ Matrix.Translation((0, .003, 0)), seg=14, vary=0)
    ccyl(eye, .006, .003, 'ffffff', 'Emit', Matrix.Translation((s * .058 - .009, .884, .139)) @ FZ, seg=10, vary=0)
eye.box((.04, .008, .004), '6fd04f', 'Emit', pos=(0, .822, .1325), bevel=.002, vary=0)

# ---------------------------------------------------------------- collector drone
m = Model('Drone', 'Actors', ao=.6, aodist=.2)
m.lathe([(0, -.075), (.16, -.075), (.21, -.06), (.24, -.03), (.245, .0), (.235, .03), (.2, .055), (0, .06)], INK, 'Plastic', seg=28, exact=True)
m.lathe([(0, .11), (.07, .108), (.13, .095), (.165, .07), (.18, .05), (.18, .045), (0, .045)], HAZ, 'Paint', seg=28, exact=True)
ring(m, .18, .008, STEELD, 'Metal', Matrix.Translation((0, .048, 0)), seg=28, rs=4)
for k in range(4):
    a = k * math.pi / 2 + math.pi / 4
    m.box((.05, .008, .012), INK, 'Plastic', pos=(math.sin(a) * .1, .1, math.cos(a) * .1), rot=(-8, math.degrees(a), 0), bevel=0, vary=0)
eth_logo(m, frame((0, .111, 0), (0, 1, 0), (0, 0, 1)), .028, ETHL, ETHD)
# a camera eye at the front and a status ring
ccyl(m, .045, .04, STEELD, 'Metal', Matrix.Translation((0, -.03, .225)) @ FZ, seg=18, b=.008)
lball(m, .032, '15151c', 'Glass', M=Matrix.Translation((0, -.03, .24)) @ FZ, seg=16, rings=4, half=True, scale=(1, .7, 1))
ccyl(m, .007, .002, 'ffffff', 'Emit', Matrix.Translation((-.01, -.02, .262)) @ FZ, seg=8, vary=0)
ring(m, .04, .005, MINT, 'Emit', Matrix.Translation((0, -.03, .246)) @ FZ, seg=18, rs=4)
for i, (x, z) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
    P = Vector((x * .42, .07, z * .42))
    d = Vector((x, 0, z)).normalized()
    m.box((.05, .036, .42), STEELD, 'Metal', matrix=frame(Vector((x * .25, .03, z * .25)), Vector((x, .1, z))), bevel=.01)
    m.box((.026, .012, .3), HAZ, 'Paint', matrix=frame(Vector((x * .24, .05, z * .24)), Vector((x, .1, z))), bevel=0)
    # finned motor can
    m.lathe([(0, -.055), (.042, -.055), (.048, -.045), (.054, -.035), (.054, -.02), (.048, -.015), (.054, -.005), (.054, .01), (.048, .015),
             (.048, .045), (.032, .05), (0, .05)], INK, 'Plastic', matrix=Matrix.Translation(P), seg=12, exact=True)
    ccyl(m, .028, .02, STEEL, 'Metal', Matrix.Translation(P + Vector((0, .058, 0))), seg=10, b=.004)
    led(m, P + Vector((0, -.06, 0)) + d * .03, (d.x, -1, d.z), .009, MINT if z > 0 else CORAL)
    # rotor guard ring on three spokes
    ring(m, .2, .013, HAZ, 'Plastic', Matrix.Translation(P + Vector((0, .04, 0))) @ Matrix.Diagonal((1, 1.6, 1, 1)), seg=24, rs=4)
    for k in range(3):
        a = k * 2 * math.pi / 3 + (0 if x * z > 0 else math.pi / 3)
        m.beam(P + Vector((math.cos(a) * .045, -.02, math.sin(a) * .045)), P + Vector((math.cos(a) * .19, .04, math.sin(a) * .19)), .006, STEELD, 'Metal', seg=5)
    r = m.part(f'Rotor{i}', pivot=(x * .42, .13, z * .42))
    C = Vector((x * .42, .13, z * .42))
    r.lathe([(0, -.012), (.022, -.012), (.022, .004), (.014, .014), (0, .018)], STEEL, 'Metal', pos=C, seg=10, exact=True)
    for k in range(2):
        a = k * math.pi
        bl = []
        for t in range(6):
            u = .02 + t * .033
            w = .028 * (1 - .45 * t / 5) + .006
            tw = math.radians(22 - t * 3)
            bl.append((u, -w * .6 * math.cos(tw), w * .4 * math.sin(tw)))
            bl.append((u, w * .4 * math.cos(tw), -w * .6 * math.sin(tw)))
        vs = [C + Vector((math.cos(a) * u - math.sin(a) * z0, y0, math.sin(a) * u + math.cos(a) * z0)) for u, z0, y0 in bl]
        V = [v + Vector((0, .0025, 0)) for v in vs] + [v - Vector((0, .0025, 0)) for v in vs]
        n = len(vs)
        fs = []
        for t in range(5):
            a0, a1, b0, b1 = t * 2, t * 2 + 1, t * 2 + 2, t * 2 + 3
            fs += [(a0, b0, b1, a1), (n + a0, n + a1, n + b1, n + b0), (a0, n + a0, n + b0, b0), (a1, b1, n + b1, n + a1)]
        fs += [(0, 1, n + 1, n), (n - 2, n + n - 2, n + n - 1, n - 1)]
        r.poly(V, fs, '2f3036', 'Plastic', smooth=False)
        r.box((.012, .0055, .02), CORAL, 'Paint', pos=C + Vector((math.cos(a) * .19, 0, math.sin(a) * .19)), rot=(0, -math.degrees(a), 0), bevel=0, vary=0)
# basket hanging underneath: a wire cage with a rim
for x in (-.15, .15):
    for z in (-.15, .15):
        m.beam((x * .8, -.07, z * .8), (x, -.15, z), .007, STEEL, 'Metal', seg=5)
B0, B1 = -.31, -.15


def rr(y, inset=0):
    return [(a, y, b) for a, b in round_rect(.34 - 2 * inset, .34 - 2 * inset, .03, 2)]


m.tube(rr(B1), .009, HAZ, 'Paint', closed=True, seg=6, exact=True)
m.tube(rr(B0, .012), .007, STEELD, 'Metal', closed=True, seg=5, exact=True)
m.tube(rr((B0 + B1) / 2, .006), .0045, STEEL, 'Metal', closed=True, seg=4, exact=True)
m.box((.31, .012, .31), STEELD, 'Metal', pos=(0, B0 - .002, 0), bevel=.006)
for k in range(5):
    m.box((.28, .006, .01), INK, 'Metal', pos=(0, B0 + .006, -.12 + k * .06), bevel=0, vary=0)
for j in range(5):
    t = -.12 + j * .06
    for a, b in (((t, .17), (t * .93, .158)), ((t, -.17), (t * .93, -.158)), ((.17, t), (.158, t * .93)), ((-.17, t), (-.158, t * .93))):
        m.beam((a[0], B1, a[1]), (b[0], B0, b[1]), .0035, STEEL, 'Metal', seg=4)
# landing skids
for s in (-1, 1):
    m.beam((s * .1, -.07, .08), (s * .2, -.33, .1), .008, INK, 'Metal', seg=6)
    m.beam((s * .1, -.07, -.08), (s * .2, -.33, -.1), .008, INK, 'Metal', seg=6)
    m.tube([(s * .2, -.33, -.2), (s * .2, -.335, -.1), (s * .2, -.335, .1), (s * .2, -.33, .2), (s * .2, -.31, .24)], .011, INK, 'Rubber', curve=2, seg=6, exact=True)

# ---------------------------------------------------------------- miner: a tracked auger rig that bores down into the heap
m = Model('Miner', 'Actors', ao=.7, aodist=.5)
for s in (-1, 1):
    X = s * .75
    track(m, X, (.22, 0), .2, 1.36, .36, .06, RUBBER, '29282d', n=36, every=3)
    for z in (-.68, -.34, 0, .34, .68):
        big = abs(z) > .5
        r, wy = (.17, .22) if big else (.12, .17)
        ccyl(m, r, .26, STEELD, 'Metal', along((X, wy, z), XA), seg=12 if big else 8, b=.015)
        ccyl(m, r * .5, .29, HAZ, 'Paint', along((X, wy, z), XA), seg=6, b=.01)
    m.box((.4, .05, 1.6), RUST, 'Paint', pos=(X, .46, 0), bevel=.02)
    hazard(m, frame((X + s * .201, .46, 0), (s, 0, 0)), 1.2, .045, 16)
m.box((1.3, .55, 1.6), RUST, 'Paint', pos=(0, .72, 0), bevel=.06, seg=2)
m.box((1.32, .06, 1.62), STEELD, 'Metal', pos=(0, .99, 0), bevel=.02)
for s in (-1, 1):
    vent(m, frame((s * .651, .72, -.35), (s, 0, 0)), .5, .3, 4)
    for z in (-.7, .7):
        bolt(m, (s * .651, .92, z), (s, 0, 0), .02)
hazard(m, frame((0, .58, .801), (0, 0, 1)), 1.2, .1, 12)
eth_logo(m, frame((0, .8, .802), (0, 0, 1)), .09, ETHL, ETHD)
for s in (-1, 1):
    led(m, (s * .55, .8, .805), (0, 0, 1), .035, AMBER)
# cab
m.box((.95, .55, .85), HAZ, 'Paint', pos=(0, 1.3, -.25), bevel=.06, seg=2)
m.box((1.0, .06, .9), STEELD, 'Metal', pos=(0, 1.6, -.25), bevel=.025)
m.box((.75, .32, .03), '3d6f8a', 'Glass', pos=(0, 1.33, .18), bevel=.02)
m.box((.8, .37, .02), INK, 'Metal', pos=(0, 1.33, .17), bevel=.02)
m.box((.04, .35, .025), INK, 'Metal', pos=(0, 1.33, .19), bevel=.006)
for s in (-1, 1):
    m.box((.03, .3, .5), '3d6f8a', 'Glass', pos=(s * .476, 1.33, -.25), bevel=.01)
    m.box((.035, .2, .03), INK, 'Metal', pos=(s * .476, 1.33, -.25), bevel=.005)
    m.box((.12, .1, .06), INK, 'Metal', pos=(s * .35, 1.62, .17), bevel=.015)
    led(m, (s * .35, 1.62, .2), (0, 0, 1), .04, 'fff1c8')
led(m, (0, 1.63, -.5), (0, 1, 0), .05, AMBER)
# exhaust stack with a rain flap
ccyl(m, .08, .8, STEELD, 'Metal', Matrix.Translation((.4, 1.85, -.55)), seg=14, b=.01)
ccyl(m, .1, .06, INK, 'Metal', Matrix.Translation((.4, 1.55, -.55)), seg=14, b=.01)
for k in range(2):
    ccyl(m, .088, .02, STEEL, 'Metal', Matrix.Translation((.4, 1.85 + k * .15, -.55)), seg=12)
m.box((.18, .015, .18), STEEL, 'Metal', pos=(.4, 2.27, -.53), rot=(-20, 0, 0), bevel=.005)
# boom reaching out to the auger head
for s in (-1, 1):
    m.box((.1, .12, .5), RUST, 'Paint', pos=(s * .22, .95, .95), rot=(12, 0, 0), bevel=.025)
    m.beam((s * .2, .78, .82), (s * .2, .78, 1.08), .03, CHROME, 'Metal', seg=8)
    ccyl(m, .05, .26, STEELD, 'Metal', along((s * .2, .78, .72), (0, 0, 1)), seg=10)
m.box((.55, .14, .16), RUST, 'Paint', pos=(0, .92, 1.15), bevel=.03)
ccyl(m, .24, .07, STEELD, 'Metal', Matrix.Translation((0, .83, 1.1)), seg=24, b=.012)
for k in range(4):
    a = k * math.pi / 2 + math.pi / 4
    bolt(m, (math.cos(a) * .2, .865, 1.1 + math.sin(a) * .2), (0, 1, 0), .014)
hose(m, [(.3, .85, .9), (.38, .95, 1.0), (.3, .95, 1.15), (.22, .9, 1.2)], .028, '3e3f45', ribs=5, seg=6, band=STEEL)

d = m.part('Drill', pivot=(0, .6, 1.1))
C = Vector((0, .6, 1.1))
ccyl(d, .2, .2, HAZ, 'Paint', Matrix.Translation(C + Vector((0, .1, 0))), seg=20, b=.02)
stripe_ring(d, .202, .03, .17, 8, M=Matrix.Translation(C), seg=2, skew=.25)
ccyl(d, .12, .06, STEELD, 'Metal', Matrix.Translation(C + Vector((0, -.02, 0))), seg=18, b=.01)
ccyl(d, .06, .85, STEEL, 'Metal', Matrix.Translation(C + Vector((0, -.455, 0))), seg=12)
# a helical flight round the shaft, narrowing to the tip
fl = []
turns, H, N = 3.0, .8, 54
for k in range(N + 1):
    t = k / N
    fl.append((t * turns * 2 * math.pi, -.05 - t * H, .2 - .12 * t ** 1.6))
vs, fs = [], []
for a, y, rad in fl:
    for rw, dy in ((.055, .008), (rad, .006), (rad, -.006), (.055, -.008)):
        vs.append(C + Vector((math.cos(a) * rw, y + dy, math.sin(a) * rw)))
for k in range(N):
    for j in range(3):
        fs.append((k * 4 + j, k * 4 + (j + 1) % 4, (k + 1) * 4 + (j + 1) % 4, (k + 1) * 4 + j))
fs += [(0, 3, 2, 1), (N * 4, N * 4 + 1, N * 4 + 2, N * 4 + 3)]
d.poly(vs, fs, CHROME, 'Metal', smooth=True)
d.lathe([(.06, 0), (.05, -.1), (.02, -.17), (0, -.2)], STEELD, 'Metal', pos=C + Vector((0, -.87, 0)), seg=10, smooth=False, exact=True)
for k in range(3):
    a = k * 2 * math.pi / 3
    d.box((.03, .06, .06), HAZ, 'Metal', pos=C + Vector((math.cos(a) * .05, -.92, math.sin(a) * .05)), rot=(0, -math.degrees(a), 30), bevel=0)

# ---------------------------------------------------------------- the tools in your hands (held at the camera, +Z forward)
Z = Matrix.Rotation(math.pi / 2, 4, 'X')  # turns a Y-axis primitive to point along +Z


def zcyl(p, r, z0, z1, color, mat='Metal', y=0, x=0, seg=24, bevel=0, **kw):
    """Cylinder along Z from z0 to z1."""
    ccyl(p, r, z1 - z0, color, mat, Matrix.Translation((x, y, (z0 + z1) / 2)) @ Z, seg=seg, b=bevel, **kw)


def zlathe(p, prof, color, mat='Metal', y=0, x=0, seg=24, **kw):
    """Revolve [(r, z)] around the Z axis."""
    p.lathe([(r, z) for r, z in prof], color, mat, matrix=Matrix.Translation((x, y, 0)) @ Z, seg=seg, exact=True, **kw)


def zring(p, R, r, z, color, mat='Metal', y=0, x=0, **kw):
    ring(p, R, r, color, mat, Matrix.Translation((x, y, z)) @ Z, **kw)


# Vacuum: a yellow suction cannon with a glass dust can and a corrugated hose
m = Model('Tool_Vacuum', 'Tools', ao=.6, aodist=.08)
zlathe(m, [(0, -.14), (.06, -.14), (.072, -.13), (.074, -.1), (.074, .0), (.07, .02), (.07, .2), (.066, .23), (.05, .24), (0, .24)], HAZ, 'Plastic', seg=32)
for z in (-.035, .1, .19):
    zcyl(m, .0745, z - .004, z + .004, INK, 'Plastic', seg=28)
stripe_ring(m, .0712, .03, .07, 9, M=Z, seg=2)
# rear motor: a rubber cap with cooling ribs and a fan grille glowing amber
zlathe(m, [(0, -.12), (.08, -.12), (.086, -.13), (.086, -.14), (.09, -.145), (.09, -.155), (.086, -.16), (.086, -.17), (.09, -.175), (.09, -.185),
           (.086, -.19), (.086, -.2), (.08, -.212), (0, -.212)], INK, 'Rubber', seg=32)
zcyl(m, .07, -.222, -.21, HAZ, 'Plastic', seg=32, bevel=.004)
zcyl(m, .055, -.226, -.218, STEELD, 'Metal', seg=28)
zcyl(m, .05, -.228, -.224, AMBER, 'Emit', seg=28)
for k in range(7):
    a = k * 2 * math.pi / 7
    m.box((.008, .046, .004), INK, 'Metal', matrix=Matrix.Translation((math.cos(a) * .025, math.sin(a) * .025, -.229)) @ Matrix.Rotation(a + math.radians(-60), 4, 'Z') @ Matrix.Rotation(math.radians(25), 4, 'Y'), bevel=0, vary=0)
zring(m, .051, .004, -.231, STEEL, seg=28, rs=4)
for k in range(2):
    m.box((.1, .004, .004), STEEL, 'Metal', pos=(0, 0, -.232), rot=(0, 0, 45 + k * 90), bevel=0, vary=0)
zcyl(m, .012, -.236, -.228, CHROME, 'Metal', seg=12, bevel=.003)
for k in range(6):
    a = k * math.pi / 3 + .3
    screw(m, (math.cos(a) * .062, math.sin(a) * .062, -.222), (0, 0, -1), .0042)
# nozzle: a steel funnel with a rubber bumper and a fan inside
zlathe(m, [(.05, .22), (.058, .27), (.062, .3), (.068, .32), (.08, .38), (.097, .45), (.104, .5), (.1, .505), (.088, .5), (.06, .4), (.04, .3), (.03, .25), (0, .25)], STEEL, 'Metal', seg=32)
for z, r in ((.3, .0625), (.38, .081)):
    zring(m, r, .0045, z, STEELD, seg=32, rs=4)
zring(m, .1, .011, .505, INK, 'Rubber', seg=32, rs=6)
zcyl(m, .052, .222, .245, STEELD, 'Metal', seg=28, bevel=.004)
for k in range(5):
    a = k * 2 * math.pi / 5
    m.box((.026, .004, .04), STEEL, 'Metal', matrix=Matrix.Translation((math.cos(a) * .018, math.sin(a) * .018, .3)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(math.radians(30), 4, 'X'), bevel=0, vary=0)
zcyl(m, .01, .28, .31, INK, 'Metal', seg=10)
for k in range(4):
    a = k * math.pi / 2 + math.pi / 4
    bolt(m, (math.cos(a) * .058, math.sin(a) * .058, .245), (0, 0, 1), .005)
hazard(m, frame((0, .081, .47), (0, 1, .15), (0, 0, 1)), .03, .05, 3)
# glass dust can on top, held by clamps, with a violet fill gauge
DY = .118
m.box((.07, .03, .2), STEELD, 'Metal', pos=(0, .075, -.03), bevel=.01, seg=2)
zcyl(m, .046, -.12, .06, '9fd6c0', 'Glass', y=DY, seg=24)
for z in (-.13, .07):
    zcyl(m, .051, z - .01, z + .01, STEELD, 'Metal', y=DY, seg=28, bevel=.005)
for z in (-.065, .0):
    zring(m, .048, .0045, z, INK, y=DY, seg=28, rs=4)
    m.box((.014, .012, .012), STEEL, 'Metal', pos=(-.048, DY, z), bevel=.003)
for k in range(5):
    m.box((.006, .012, .022), [ETHL, ETHL, ETHL, '403a70', '403a70'][k], 'Emit', pos=(-.046, DY - .014, -.1 + k * .026), rot=(0, 0, -18), bevel=.0015, vary=0)
zcyl(m, .02, .08, .11, STEELD, 'Metal', y=DY, seg=14, bevel=.004)
hose(m, [(0, DY, .1), (0, DY - .005, .14), (0, .07, .19)], .014, '3e3f45', ribs=6, seg=8, band=None)
for z in (-.13, .07):
    for k in range(2):
        a = k * math.pi + math.pi / 2
        screw(m, (math.cos(a) * .036, DY + math.sin(a) * .036, z - .011 if z < 0 else z + .011), (0, 0, -1 if z < 0 else 1), .0035)
# left side: pressure gauge, power switch, status lamps and a label
dial(m, frame((-.069, .028, -.07), (-1, .4, 0)), .022, ang=40)
m.box((.012, .026, .04), INK, 'Metal', pos=(-.07, -.03, -.06), bevel=.004)
m.box((.012, .014, .02), CORAL, 'Plastic', pos=(-.076, -.028, -.055), rot=(-15, 0, 0), bevel=.003)
for k in range(3):
    led(m, (-.066, .03, .04 + k * .022), (-1, .45, 0), .0055, [MINT, MINT, AMBER][k])
m.text('SUCK-O', .018, INK, pos=(-.0712, .0, .15), rot=(0, 90, 0), depth=.002)
eth_logo(m, frame((.0712, .0, .14), (1, 0, 0)), .016)
for z in (-.1, .16):
    for a in (.7, 2.4):
        screw(m, (-math.cos(a) * .074, math.sin(a) * .074, z), (-math.cos(a), math.sin(a), 0), .0042)
pistol(m, (0, -.06, -.06), 12)
hose(m, [(0, -.03, -.2), (0, -.06, -.28), (.03, -.14, -.36), (.08, -.25, -.42)], .03, '50545c', ribs=11, seg=8, band=STEEL)

# Magnet: a big horseshoe on a coil-wound body
m = Model('Tool_Magnet', 'Tools', ao=.6, aodist=.08)
RED = 'd8443a'
m.box((.11, .11, .32), NAVY, 'Paint', pos=(0, 0, -.02), bevel=.022, seg=2)
m.box((.114, .02, .324), '2a3a58', 'Paint', pos=(0, .045, -.02), bevel=.008)
m.box((.08, .03, .25), INK, 'Metal', pos=(0, .064, -.04), bevel=.008)
for k in range(5):
    led(m, (0, .08, -.13 + k * .03), (0, 1, 0), .006, ETHL if k < 4 else '403a70')
for z in (-.155, .075):
    for x in (-.03, .03):
        screw(m, (x, .08, z), (0, 1, 0), .004)
# copper coil windings
cz0, cz1, cr = .02, .14, .068
zcyl(m, .058, cz0 - .02, cz1 + .02, STEELD, 'Metal', seg=24)
for z in (cz0 - .012, cz1 + .012):
    zcyl(m, .078, z - .006, z + .006, INK, 'Plastic', seg=28, bevel=.002)
pts = []
turns = 11
for k in range(turns * 18 + 1):
    t = k / (turns * 18)
    a = t * turns * 2 * math.pi
    pts.append((math.cos(a) * cr, math.sin(a) * cr, cz0 + t * (cz1 - cz0)))
m.tube(pts, .0055, COPPER, 'Metal', seg=5, exact=True, vary=0)
zcyl(m, cr - .002, cz0, cz1, 'a85a2c', 'Metal', seg=24)
m.tube([(.0, .068, cz1), (.03, .07, cz1 + .03), (.05, .055, .2), (.06, .03, .22)], .004, COPPER, 'Metal', curve=3, seg=5, exact=True)
# capacitors on the right
for k in range(2):
    zcyl(m, .016, -.15 + k * .07, -.1 + k * .07, [TEAL, ETH][k], 'Plastic', x=.07, y=.02, seg=14, bevel=.004)
    zcyl(m, .012, -.155 + k * .07, -.095 + k * .07, CHROME, 'Metal', x=.07, y=.02, seg=10)
# the horseshoe, with steel pole shoes and a violet field between them
ring(m, .13, .046, RED, 'Paint', Matrix.Translation((0, 0, .25)) @ Matrix.Rotation(math.pi, 4, 'Y'), seg=20, rs=14, arc=.5)
for s in (-1, 1):
    m.box((.094, .094, .13), RED, 'Paint', pos=(s * .13, 0, .315), bevel=.018, seg=2)
    m.box((.098, .098, .05), CHROME, 'Metal', pos=(s * .13, 0, .405), bevel=.012, seg=2)
    for k in range(3):
        m.box((.1, .1, .004), STEELD, 'Metal', pos=(s * .13, 0, .39 + k * .012), bevel=.002)
    m.box((.004, .06, .03), ETHL, 'Emit', pos=(s * .081, 0, .41), bevel=.0015, vary=0)
    m.text('N' if s < 0 else 'S', .036, 'f3ebdc', pos=(s * .13, .0485, .32), rot=(90, 0, 0), depth=.003)
for k in range(4):
    ring(m, .083, .0018, ETHL, 'Emit', Matrix.Translation((0, (k - 1.5) * .014, .41)) @ Matrix.Diagonal((1, 1, .35 + k * .1 - abs(k - 1.5) * .1, 1)), seg=16, rs=4, arc=.5)
# the clamp holding horseshoe to the body
m.box((.14, .06, .05), STEELD, 'Metal', pos=(0, 0, .155), bevel=.012, seg=2)
for s in (-1, 1):
    bolt(m, (s * .05, .03, .155), (0, 1, 0), .008)
hazard(m, frame((-.0555, .01, -.06), (-1, 0, 0)), .16, .03, 8)
m.text('MAG-9', .02, 'f3ebdc', pos=(-.0555, -.025, -.06), rot=(0, 90, 0), depth=.002)
for z in (-.16, .1):
    for y in (-.035, .035):
        screw(m, (-.0555, y, z), (-1, 0, 0), .004)
# rear: a charge dial ringed in amber
zcyl(m, .045, -.2, -.18, STEELD, 'Metal', seg=24, bevel=.006)
zring(m, .034, .004, -.2, AMBER, 'Emit', seg=24, rs=4)
zcyl(m, .028, -.205, -.198, INK, 'Metal', seg=20)
for k in range(5):
    a = k * 2 * math.pi / 5
    m.box((.006, .012, .003), ETHL if k < 3 else '403a70', 'Emit', pos=(math.cos(a) * .018, math.sin(a) * .018, -.206), rot=(0, 0, math.degrees(a) + 90), bevel=0, vary=0)
zcyl(m, .008, -.21, -.2, CHROME, 'Metal', seg=10, bevel=.002)
pistol(m, (0, -.055, -.07), 12)
hose(m, [(.04, -.04, -.2), (.05, -.08, -.28), (.08, -.18, -.36)], .012, INK, ribs=10, seg=8, depth=.08)

# Torch: twin gas bottles, gauges, hoses and a brass nozzle with a pilot flame
m = Model('Tool_Torch', 'Tools', ao=.6, aodist=.08)
for s, c in ((-1, CORAL), (1, MINT)):
    X = s * .062
    zlathe(m, [(0, -.27), (.025, -.268), (.038, -.258), (.044, -.24), (.045, -.22), (.045, .02), (.043, .04), (.036, .055), (.022, .065), (0, .066)], c, 'Paint', x=X, y=-.015, seg=24)
    zcyl(m, .0462, -.15, -.1, 'f3ebdc', 'Paper', x=X, y=-.015, seg=24)
    m.text('O2' if s > 0 else 'GAS', .016, INK, pos=(X + s * .0465, -.015, -.125), rot=(0, -90 * s, 0), depth=.002)
    zcyl(m, .013, .062, .08, BRASS, 'Metal', x=X, y=-.015, seg=12)
    knurl(m, Matrix.Translation((X, -.015, -.287)) @ Z, .02, .012, 12, c)
    dial(m, frame((X, .045, -.25), (0, 1, -.6)), .02, ang=-30 if s < 0 else 60)
    m.beam((X, .02, -.26), (X, .035, -.25), .006, BRASS, 'Metal', seg=6)
    hose(m, [(X, -.015, .08), (X * .9, -.01, .12), (X * .4, -.02, .15), (0, -.03, .16)], .008, '3a5f9a' if s > 0 else '9a3a3a', ribs=8, seg=6, depth=.08)
m.box((.06, .05, .3), STEELD, 'Metal', pos=(0, .035, -.1), bevel=.012, seg=2)
# steel straps round both bottles
for z in (-.2, -.03):
    band = [(x, y - .015, z) for x, y in round_rect(.222, .098, .047, 4)]
    m.tube(band, [.005] * len(band), STEEL, 'Metal', closed=True, seg=4, exact=True, flat=.4)
    bolt(m, (0, .035 + .025, z), (0, 1, 0), .006)
# mixing block and nozzle
m.box((.05, .05, .06), BRASS, 'Metal', pos=(0, -.03, .17), bevel=.008)
for s in (-1, 1):
    knurl(m, along((s * .036, -.03, .17), XA), .012, .012, 10, '3a5f9a' if s > 0 else '9a3a3a')
nz = [Vector((0, -.03, .2)), Vector((0, -.035, .28)), Vector((0, -.05, .36))]
m.tube(nz, .011, BRASS, 'Metal', curve=4, seg=12, exact=True)
for k in range(3):
    ccyl(m, .015, .008, BRASS, 'Metal', along(nz[0].lerp(nz[1], .3 + k * .15), nz[1] - nz[0]), seg=12, b=.002)
D = (nz[2] - nz[1]).normalized()
m.lathe([(.012, 0), (.018, .02), (.02, .05), (.017, .056), (.012, .05), (0, .048)], 'b0782e', 'Metal', matrix=along(nz[2], D), seg=16, exact=True)
ring(m, .013, .0035, 'a8b8ff', 'Emit', along(nz[2] + D * .052, D), seg=14, rs=4)
m.lathe([(.008, 0), (.01, .01), (.006, .026), (0, .04)], '9aa8ff', 'Emit', matrix=along(nz[2] + D * .05, D), seg=10, exact=True)
m.lathe([(.004, 0), (.005, .006), (.002, .016), (0, .022)], 'ffffff', 'Emit', matrix=along(nz[2] + D * .052, D), seg=8, exact=True)
# igniter switch, lamps and a hazard plate on top
m.box((.016, .03, .05), INK, 'Metal', pos=(-.03, .065, -.05), bevel=.005)
m.box((.012, .012, .02), AMBER, 'Plastic', pos=(-.03, .085, -.045), rot=(20, 0, 0), bevel=.003)
for k in range(2):
    led(m, (-.03, .061, -.15 + k * .03), (0, 1, 0), .0055, [AMBER, MINT][k])
hazard(m, frame((0, .061, .0), (0, 1, 0), (0, 0, 1)), .045, .06, 4)
for z in (-.22, .03):
    for s in (-1, 1):
        screw(m, (s * .022, .061, z), (0, 1, 0), .004)
pistol(m, (0, -.07, -.07), 12)

# Black hole gun: a singularity held in containment rings
m = Model('Tool_BlackHole', 'Tools', ao=.6, aodist=.08)
m.box((.13, .12, .3), INK, 'Metal', pos=(0, 0, -.02), bevel=.03, seg=2)
m.box((.134, .03, .2), '3a3940', 'Metal', pos=(0, .045, -.04), bevel=.01)
for s in (-1, 1):
    for k in range(6):
        m.box((.012, .08, .01), '3a3940', 'Metal', pos=(s * .068, 0, -.15 + k * .022), bevel=.003)
# energy cell on top: a glass tube with a glowing core
zcyl(m, .026, -.16, .06, '8f82ff', 'Emit', y=.085, seg=20)
zcyl(m, .012, -.165, .065, 'e6e0ff', 'Emit', y=.085, seg=10)
for z in (-.165, -.08, .0, .065):
    zcyl(m, .036, z - .008, z + .008, STEELD, 'Metal', y=.085, seg=20, bevel=.003)
for s in (-1, 1):
    m.box((.012, .03, .2), STEELD, 'Metal', pos=(s * .03, .07, -.05), bevel=.004)
# muzzle: three containment rings on struts round a dark singularity
zcyl(m, .06, .13, .17, STEELD, 'Metal', seg=28, bevel=.008)
zcyl(m, .045, .17, .19, '3a3940', 'Metal', seg=24, bevel=.006)
for i, z in enumerate((.2, .265, .33)):
    R = .1 - i * .014
    zring(m, R, .014, z, '3a3940', 'Metal', seg=32, rs=8)
    zring(m, R - .012, .007, z, ETHL, 'Emit', seg=32, rs=5)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        m.box((.02, .03, .02), AMBER if i == 1 else STEELD, 'Paint' if i == 1 else 'Metal', pos=(math.cos(a) * (R + .006), math.sin(a) * (R + .006), z), rot=(0, 0, math.degrees(a) - 90), bevel=.005)
for k in range(3):
    a = k * 2 * math.pi / 3 + math.pi / 2
    m.beam((math.cos(a) * .055, math.sin(a) * .055, .15), (math.cos(a) * .085, math.sin(a) * .085, .335), .008, STEELD, 'Metal', seg=6)
lball(m, .042, '06050c', 'Glass', pos=(0, 0, .28), seg=20, rings=10)
ring(m, .058, .003, AMBER, 'Emit', Matrix.Translation((0, 0, .28)) @ Matrix.Rotation(math.radians(70), 4, 'X'), seg=32, rs=4)
ring(m, .05, .0055, ETHD, 'Emit', Matrix.Translation((0, 0, .28)) @ Matrix.Rotation(math.radians(70), 4, 'X') @ Matrix.Diagonal((1, .3, 1, 1)), seg=32, rs=4)
# rear: a glowing reactor cap and cable
zcyl(m, .05, -.19, -.17, STEELD, 'Metal', seg=28, bevel=.006)
zcyl(m, .038, -.196, -.19, ETHL, 'Emit', seg=28)
zring(m, .026, .004, -.197, INK, seg=20, rs=4)
for k in range(6):
    a = k * math.pi / 3
    screw(m, (math.cos(a) * .045, math.sin(a) * .045, -.191), (0, 0, -1), .0035)
# left side: ether logo, name plate and hazard stripes clear of the cooling fins
eth_logo(m, frame((-.066, .012, .095), (-1, 0, 0)), .02)
m.text('VOID', .02, AMBER, pos=(-.0662, .022, .02), rot=(0, 90, 0), depth=.002)
hazard(m, frame((-.066, -.042, .045), (-1, 0, 0)), .14, .018, 8, AMBER)
for z in (-.15, .11):
    for y in (-.045, .045):
        screw(m, (-.066, y, z), (-1, 0, 0), .0045)
pistol(m, (0, -.06, -.07), 12, color='2f2e34', trig=AMBER)
hose(m, [(-.03, -.04, -.18), (-.04, -.1, -.24), (-.02, -.2, -.3)], .01, ETHD, ribs=10, seg=8, depth=.1)

# convex faces only: let Blender, not Unity, split the concave outlines (grips, ears, gears)
for mm in Model.all:
    for p in mm.parts:
        ng = [f for f in p.bm.faces if len(f.verts) > 4]
        if ng:
            bmesh.ops.triangulate(p.bm, faces=ng, quad_method='BEAUTY', ngon_method='EAR_CLIP')

finish_all(os.path.join(os.path.dirname(__file__), 'actors.blend'),
           os.path.join(os.path.dirname(__file__), '..', 'ref', 'actors_sheet.png'))
