"""Every piece of scrap in the landfill.

blender -b -P blender/trash.py

All pieces share one look: chunky toy proportions, bevelled edges that catch the light,
a dusty palette with a few loud colours, and baked ambient occlusion. Each piece is centred
on its own bounds so it spins naturally when thrown. Sizes are a touch larger than life so
the heap reads well from a first-person camera.

Second pass: every piece is built from its real construction (seams, rims, screws, labels,
hinges), then weathered in vertex colour (trash_detail.weather): grime pooled low, sun-bleached
tops, dust on upward faces, rust on steel. The Unity shader layers triplanar grime on top.
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
from trash_detail import *

reset()
R = random.Random(4)

# a dusty palette with a few loud accents
RUST, CREAM, TEAL, MUSTARD, BRICK, NAVY = 'b8643a', 'e8dcc0', '3f8f8a', 'd9a43a', 'b0453a', '34486b'
OLIVE, PLUM, SKY, MINT, CORAL, INK = '7c8048', '6b4a7a', '74a6cf', '8fc9a8', 'e77a5f', '2b2a2e'
STEEL, ALU, CARD, CARD2, PAPER = '8a9098', 'c4c8cc', 'c49a63', 'a97e4c', 'ddd6c4'
ETH = '6f63d9'
DARK, CHROME, BRASS, COPPER, GOLD = '1d1e22', 'd6dade', 'c9a24a', 'b87346', 'e8b93a'
TAU = 2 * math.pi


def M(name, folder='Trash', ao=.7, aodist=.4):
    return Model(name, folder, ao=ao, aodist=aodist)


def lerpc(a, b, t):
    return mixc(col(a), col(b), t)


def can_body(m, r, h, color, ribs=(), open_top=False, seg=24, wall=.004, inner=None, bead=True):
    """A steel can: seamed bottom, ribbed wall, rolled top bead (open or with a lid panel)."""
    y0, y1 = -h / 2, h / 2
    prof = [(0, y0 + .006), (r * .8, y0 + .006), (r * .86, y0 + .002), (r * .93, y0), (r * .985, y0 + .004), (r, y0 + .012)]
    for y in sorted(ribs):
        prof += [(r, y - .006), (r * .975, y), (r, y + .006)]
    prof += [(r, y1 - .01), (r * .985, y1 - .004)]
    if open_top:
        ri = r - wall
        prof += [(r * .99, y1), (ri, y1), (ri, y0 + .01), (0, y0 + .01)]
        m.lathe(prof, color, 'Metal', seg=seg, exact=True,
                colorfn=(lambda c, f: col(inner) if (c.x * c.x + c.z * c.z) < (r - wall * .5) ** 2 and c.y > y0 + .008 else f) if inner else None)
    else:
        prof += [(r * .93, y1), (r * .9, y1 - .006), (r * .82, y1 - .006), (0, y1 - .004)]
        m.lathe(prof, color, 'Metal', seg=seg, exact=True)
    if bead:
        m.torus(r * .965, .0045, color, 'Metal', pos=(0, y1, 0), seg=seg, rs=4, exact=True)
    return m


# ---------------------------------------------------------------- layer 1: household
# -- tin can: torn-open lid hinged back, ribbed steel, a wrapped soup label with a dent through it
m = M('TinCan')
r, h = .075, .2
can_body(m, r, h, ALU, ribs=(-.074, .074), open_top=True, inner='d8c48c', seg=20)
band(m, r + .0012, -.062, .062, BRICK, seg=20, mat='Paper')
band(m, r + .0018, -.024, .0, CREAM, seg=20, mat='Paper')
for y_ in (-.062, .052):
    band(m, r + .0018, y_, y_ + .01, '8c2f28', seg=20, mat='Paper')
band(m, r + .0024, -.026, .002, MUSTARD, a0=1.25, a1=1.9, seg=5, mat='Paper')          # the logo plate on the front
band(m, r + .0028, -.02, -.004, BRICK, a0=1.38, a1=1.77, seg=4, mat='Paper')
band(m, r + .0024, .026, .044, CREAM, a0=1.2, a1=1.95, seg=6, mat='Paper')              # a little white banner
band(m, r + .0024, -.05, -.036, '6f8f3a', a0=3.6, a1=4.4, seg=6, mat='Paper')         # leaf mark round the back
lid = [(0, .0015), (r * .6, .0015), (r * .66, .0035), (r * .72, .0015), (r * .9, .003), (r * .92, -.001), (0, -.001)]
Hm = Matrix.Translation((0, h / 2 + .003, -r - .004)) @ Matrix.Rotation(math.radians(-100), 4, 'X')     # torn back and hanging down the back
m.lathe(lid, ALU, 'Metal', matrix=Hm @ Matrix.Translation((0, 0, -r * .9)) @ Matrix.Rotation(math.pi, 4, 'X'), seg=16, exact=True)
dent(m, (r * .95, -.03, .035), .05, .01)
dent(m, (-r * .7, -.08, -r * .7), .035, .008)
weather(m, grime=.3, bleach=.15, dust=.12, rust=.35, rustscale=22, seed=1, rustlow=.6)

# -- soda can: stamped flat across the middle so both rolled ends stay round, the wall folded in a concertina, a red label with
#    a white wave and a big FIZZ, silver top with the ring-pull bent up over a dark mouth
m = M('SodaCan')
r, h = .05, .14
SODA, SODAD = 'd8443a', '9e2a26'
y0, y1 = -h / 2, h / 2
prof = [(0, y0 + .012), (r * .55, y0 + .008), (r * .78, y0), (r * .92, y0 + .004), (r, y0 + .016)]
prof += [(r, y0 + .024 + i * (h - .05) / 8) for i in range(9)]
prof += [(r, y1 - .022), (r * .9, y1 - .01), (r * .84, y1 - .002), (r * .8, y1), (r * .76, y1 - .005), (0, y1 - .005)]
m.lathe(prof, ALU, 'Metal', seg=24, exact=True)
band(m, r + .0016, y0 + .02, y1 - .024, SODA, seg=24, rows=5, mat='Paint')                            # the printed red wall
band(m, r + .0028, y0 + .02, y0 + .029, SODAD, seg=24, mat='Paint')                                    # dark foot stripe
# a white wave sweeping round the can
WV = []
for i in range(25):
    a_ = TAU * i / 24
    yc = -.006 + .012 * math.sin(a_ * 2 + .6)
    WV += [((r + .003) * math.cos(a_), yc - .0065, (r + .003) * math.sin(a_)), ((r + .003) * math.cos(a_), yc + .0065, (r + .003) * math.sin(a_))]
m.poly(WV, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(24)], 'f6f2ea', 'Paint', smooth=True, vary=0)
# the logo, printed on the front and wrapped onto the curve
nv = len(m.bm.verts)
decal(m, 'FIZZ', .03, 'fff6dc', pos=(0, .03, r + .004), rot=(0, 180, 0), lift=0)
decal(m, 'cola', .014, 'f6f2ea', pos=(0, -.034, r + .004), rot=(0, 180, 0), lift=0)
m.bm.verts.ensure_lookup_table()
for v in m.bm.verts[nv:]:
    a_ = v.co.x / (r + .0042)
    v.co.x, v.co.z = (r + .0042) * math.sin(a_), (r + .0042) * math.cos(a_)
# the top: rolled rim, recessed lid, the drinking hole and a ring-pull levered up
m.torus(r * .8, .0035, ALU, 'Metal', pos=(0, y1, 0), seg=16, rs=4, exact=True)
m.prism(circle(10, .011, 1.25, .8), .002, '141416', 'Metal', pos=(0, y1 - .004, .018), rot=(90, 0, 0))
tabM = Matrix.Translation((0, y1 - .002, .002)) @ Matrix.Rotation(math.radians(-35), 4, 'X')
m.prism([(-.008, -.014), (.008, -.014), (.011, -.004), (.011, .006), (.006, .012), (-.006, .012), (-.011, .006), (-.011, -.004)], .0022, 'd8dce0',
        'Metal', matrix=tabM @ Matrix.Translation((0, .001, -.013)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), bevel=.0006)
m.prism(circle(8, .0045, 1.2, 1), .003, '141416', 'Metal', matrix=tabM @ Matrix.Translation((0, .0012, -.017)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
m.cyl(.0035, .003, ALU, 'Metal', pos=(0, y1 - .004, 0), seg=8)                                         # the rivet
# the stamp: ends squeezed to ovals, the middle flattened hard and folded like a concertina
def _crush(v):
    t = 1 - ss(.012, .045, abs(v.y + .012))
    s_ = .82 - .36 * t
    fold = 1 - .06 * t * abs(math.sin(v.y * 95))
    return Vector((v.x * (1 + (1 - s_) * .75) * fold, v.y * (.96 - .05 * t), v.z * s_ * fold))
deform(m, _crush)
crumple(m, .0012, freq=40, seed=3)
dent(m, (.03, -.02, .03), .03, .006)
deform(m, lambda v: Matrix.Rotation(math.radians(14), 3, 'Z') @ v)
weather(m, grime=.25, bleach=.15, dust=.12, seed=2)

# -- cardboard box: hollow shipping box, flaps every which way, torn tape, shipping label, a crushed corner
m = M('CardboardBox', aodist=.6)
w, h, d, t = .5, .36, .4, .012
inside = '9c7646'
m.box((w, t, d), CARD2, 'Paper', pos=(0, -h / 2 + t / 2, 0), bevel=BV_S)
for s in (-1, 1):
    m.box((w, h, t), CARD, 'Paper', pos=(0, 0, s * (d / 2 - t / 2)), bevel=BV_S, sub=1)
    m.box((t, h, d - 2 * t), CARD, 'Paper', pos=(s * (w / 2 - t / 2), 0, 0), bevel=BV_S, sub=1)
m.box((w - 2 * t - .002, .002, d - 2 * t - .002), inside, 'Paper', pos=(0, -h / 2 + t + .001, 0), bevel=0)
top = h / 2
flap = lambda hinge, ang, out, L, W, c: slab(m, hinge, (0, math.sin(math.radians(ang)), out * math.cos(math.radians(ang))) if out else None,
                                             (1, 0, 0), L, W, t * .8, c, 'Paper')
slab(m, (0, top, d / 2), (0, math.sin(math.radians(-62)), math.cos(math.radians(-62))), (1, 0, 0), d / 2, w - .004, t * .8, CARD, 'Paper')
slab(m, (0, top, -d / 2), (0, math.sin(math.radians(72)), -math.cos(math.radians(72))), (1, 0, 0), d / 2, w - .004, t * .8, CARD, 'Paper')
slab(m, (w / 2, top, 0), (math.cos(math.radians(130)), math.sin(math.radians(130)), 0), (0, 0, 1), w / 2 * .9, d - .03, t * .8, CARD2, 'Paper')
slab(m, (-w / 2, top, 0), (-math.cos(math.radians(-76)), math.sin(math.radians(-76)), 0), (0, 0, 1), w / 2 * .5, d - .03, t * .8, CARD, 'Paper',
     jit=.004)                                                                          # half torn off
# packing tape: torn strip over the front hinge
ca, sa = math.cos(math.radians(-62)), math.sin(math.radians(-62))
slab(m, (0, top + .0065, d / 2 + .001), (0, sa, ca), (1, 0, 0), .12, .07, .0015, 'd8cfae', 'Plastic', bevel=0)
m.box((.07, .07, .0015), 'd8cfae', 'Plastic', pos=(0, top - .035, d / 2 + .0015), bevel=0)
# shipping label with a barcode and a red stripe, on the front
lx, ly = .12, -.05
m.box((.15, .11, .002), 'f2efe6', 'Paper', pos=(lx, ly, d / 2 + .0015), rot=(0, 0, -3), bevel=0)
m.box((.15, .018, .0022), BRICK, 'Paper', pos=(lx - .0025, ly + .045, d / 2 + .002), rot=(0, 0, -3), bevel=0)
for i in range(11):
    m.box((.003 + .003 * (i % 3 == 0), .035, .0024), INK, 'Paper', pos=(lx - .05 + i * .01, ly - .02 + i * .0005, d / 2 + .0025), rot=(0, 0, -3), bevel=0)
for i in range(3):
    m.box((.07 - i * .015, .005, .0024), '8a8a8a', 'Paper', pos=(lx - .03 + i * .007, ly + .022 - i * .01, d / 2 + .0025), rot=(0, 0, -3), bevel=0)
# 'this way up' arrows on the side
for z in (-.06, .06):
    m.prism([(-.012, -.05), (.012, -.05), (.012, .01), (.03, .01), (0, .045), (-.03, .01), (-.012, .01)], .002, INK, 'Paper',
            pos=(w / 2 + .001, .04, z), rot=(0, 90, 0))
decal(m, 'FRAGILE', .055, BRICK, pos=(-.06, .1, d / 2 + .001), rot=(0, 180, 0))
dent(m, (w / 2, top, d / 2), .16, .045)
dent(m, (-w / 2, -h / 2, -d / 2), .1, .02)
crumple(m, .0025, freq=9, seed=4)
weather(m, grime=.35, bleach=.2, dust=.2, stain=.35, staincol='7a5634', stainscale=4, seed=4)

# -- newspaper stack: folded bundles, yellowing from the bottom up, twine knotted on top, a front page
m = M('NewspaperStack', aodist=.5)
for i in range(6):
    age = 1 - i / 5
    c = lerpc('e6dfcc', 'c9b487', age * .8)
    sx, sz = .4 + R.uniform(-.015, .015), .29 + R.uniform(-.015, .015)
    ox, oz, ry = R.uniform(-.015, .015), R.uniform(-.015, .015), R.uniform(-6, 6)
    y = -.112 + i * .045
    m.box((sx, .038, sz), c, 'Paper', pos=(ox, y - .003, oz), rot=(0, ry, 0), bevel=BV_S)
    m.box((sx - .012, .006, sz - .012), lerpc(c, 'ffffff', .25), 'Paper', pos=(ox + .004, y + .018, oz), rot=(0, ry, 0), bevel=0)  # top sheet
    ca, sa = math.cos(math.radians(ry)), math.sin(math.radians(ry))
    m.cyl(.021, sx - .004, lerpc(c, '000000', .05), 'Paper', pos=(ox, y - .001, oz), rot=(0, ry, 90), seg=8)
    if i == 5:
        top_y, TR = y + .022, Matrix.Translation((ox, 0, oz)) @ Matrix.Rotation(math.radians(-ry), 4, 'Y')
        P = lambda x, z: tuple(TR @ Vector((x, top_y, z)))
        m.box((sx - .05, .002, .035), INK, 'Paper', pos=P(0, -.1), rot=(0, ry, 0), bevel=0)                  # headline
        m.box((.13, .002, .09), '7d8a94', 'Paper', pos=P(-.1, -.015), rot=(0, ry, 0), bevel=0)               # photo
        m.box((.07, .0022, .05), 'a9b4ba', 'Paper', pos=P(-.11, -.02), rot=(0, ry, 0), bevel=0)
        for col_ in range(2):
            for ln in range(6):
                m.box((.1, .0021, .005), '6d6a62', 'Paper', pos=P(.04 + col_ * .11, -.05 + ln * .016), rot=(0, ry, 0), bevel=0)
for x in (-.1, .1):
    m.tube([(x, -.14, -.152), (x, .152, -.152), (x + .005, .158, 0), (x, .152, .152), (x, -.14, .152), (x, -.142, 0)], .006, 'b08a52', 'Cloth',
           closed=True, seg=6, exact=True)
m.tube([(-.208, -.14, 0), (-.208, .152, 0), (0, .159, .005), (.208, .152, 0), (.208, -.14, 0), (0, -.142, 0)], .006, 'b08a52', 'Cloth',
       closed=True, seg=6, exact=True)
orb(m, .014, 'a88250', 'Cloth', pos=(.1, .161, 0), scale=(1.2, .8, 1))
m.tube([(.1, .162, 0), (.13, .166, .03), (.16, .16, .02)], .004, 'b08a52', 'Cloth', seg=5, exact=True, curve=2)
m.tube([(.1, .162, 0), (.12, .164, -.035), (.13, .158, -.06)], .004, 'b08a52', 'Cloth', seg=5, exact=True, curve=2)
weather(m, grime=.3, bleach=.1, dust=.12, stain=.3, staincol='a68a55', stainscale=6, seed=5)

# -- plastic bottle: petaloid base, grip ribs, wrap label with a wave, knurled cap and tamper ring; crushed in on one side
m = M('PlasticBottle')
prof = [(0, -.146), (.022, -.15), (.046, -.148), (.06, -.136), (.062, -.12), (.062, -.085)]
for y in (-.075, -.06, -.045):
    prof += [(.062, y - .006), (.057, y)]
prof += [(.062, -.04)]
prof += [(.062, .03), (.056, .06), (.04, .095), (.026, .116), (.022, .124), (.027, .127), (.027, .131), (.021, .133), (.021, .142)]
m.lathe(prof, '9fd8c0', 'Glass', seg=22, exact=True)
deform(m, lambda v: Vector((v.x * (1 - .16 * (.5 + .5 * math.cos(5 * math.atan2(v.z, v.x))) * ss(-.122, -.15, v.y)), v.y,
                            v.z * (1 - .16 * (.5 + .5 * math.cos(5 * math.atan2(v.z, v.x))) * ss(-.122, -.15, v.y)))))
wv = lambda c, f: col(SKY) if c.y > -.005 + .008 * math.sin(math.atan2(c.z, c.x) * 2) else (col('2f6f9a') if c.y < -.026 else f)
band(m, .0628, -.032, .028, 'f4f1ea', seg=22, rows=3, mat='Paper', colorfn=wv)
band(m, .064, -.012, .008, CORAL, a0=1.3, a1=1.85, seg=4, mat='Paper')
m.prism(gear(12, .0245, .0228), .022, SKY, 'Plastic', pos=(0, .155, 0), rot=(90, 0, 0))
m.cyl(.0215, .004, lerpc(SKY, 'ffffff', .3), 'Plastic', pos=(0, .1665, 0), seg=16)
m.torus(.0235, .0025, SKY, 'Plastic', pos=(0, .139, 0), seg=14, rs=4, exact=True)
dent(m, (.06, .0, .02), .06, .016)
dent(m, (-.04, .06, -.04), .04, .01)
weather(m, grime=.25, bleach=.2, dust=.15, seed=6)

# -- milk jug: one-gallon jug with the hollow carry handle, embossed panels, a cap and a printed label
m = M('MilkJug')
jug = 'f2efe6'
m.box((.18, .22, .17), jug, 'Plastic', pos=(.01, -.03, 0), bevel=.04, seg=3, sub=2)
m.box((.13, .05, .13), jug, 'Plastic', pos=(-.01, .1, 0), bevel=.035, seg=2, taper=.7)
m.cyl(.028, .03, jug, 'Plastic', pos=(.035, .135, .035), seg=16)
m.prism(gear(12, .0315, .0295), .022, SKY, 'Plastic', pos=(.035, .158, .035), rot=(90, 0, 0))
m.torus(.03, .003, SKY, 'Plastic', pos=(.035, .143, .035), seg=12, rs=4, exact=True)
m.tube([(-.07, .085, -.0), (-.112, .09, 0), (-.122, .04, 0), (-.11, -.01, 0), (-.08, -.03, 0)], .019, jug, 'Plastic', curve=2, seg=10, exact=True)
for s in (-1, 1):
    m.box((.11, .12, .006), 'ebe7dc', 'Plastic', pos=(.015, -.04, s * .086), bevel=.003)
    m.box((.006, .13, .1), 'ebe7dc', 'Plastic', pos=(.101, -.04, 0), bevel=.003)
m.box((.12, .085, .002), SKY, 'Paper', pos=(.015, -.03, .0905), bevel=0)
m.box((.12, .015, .0022), '2f6f9a', 'Paper', pos=(.015, -.075, .0907), bevel=0)
decal(m, 'MILK', .04, 'ffffff', pos=(.015, -.02, .0915), rot=(0, 180, 0))
m.prism(circle(10, .011), .002, 'ffffff', 'Paper', pos=(-.03, -.05, .0912))
dent(m, (.1, -.06, .08), .06, .018)
crumple(m, .0018, freq=14, seed=7)
weather(m, grime=.3, bleach=.12, dust=.15, stain=.18, staincol='c8b48a', seed=7)

# -- pizza box: open lid, greasy inside, one leftover slice with pepperoni
m = M('PizzaBox', aodist=.3)
bw, bh = .42, .048
pc = 'd7b98a'
m.box((bw, .006, bw), pc, 'Paper', pos=(0, -bh / 2 + .003, 0), bevel=.002)
for s in (-1, 1):
    m.box((bw, bh, .008), pc, 'Paper', pos=(0, 0, s * (bw / 2 - .004)), bevel=BV_XS)
    m.box((.008, bh, bw - .016), pc, 'Paper', pos=(s * (bw / 2 - .004), 0, 0), bevel=BV_XS)
ang = 17                                                                                # hinge torn: the lid has slid back and sits askew
LM = Matrix.Translation((.015, bh / 2, -bw / 2 - .1)) @ Matrix.Rotation(math.radians(4), 4, 'Y') @ Matrix.Rotation(math.radians(-ang), 4, 'X')
m.box((bw, .006, bw), pc, 'Paper', matrix=LM @ Matrix.Translation((0, .003, bw / 2)), bevel=.002)
m.box((bw - .01, bh * .8, .005), pc, 'Paper', matrix=LM @ Matrix.Translation((0, -bh * .4, bw - .003)), bevel=.002)
for (x, z, rr, c) in ((0, .21, .118, BRICK), (0, .21, .1, 'f2e6c8'), (.135, .07, .03, '9a7a4a'), (-.14, .345, .022, 'a88a5a')):
    m.prism(circle(16, rr), .001, c, 'Paper', matrix=LM @ Matrix.Translation((x, .0065 + (rr < .11) * .0004, z)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
decal(m, 'PIZZA', .062, BRICK, matrix=LM @ Matrix.Translation((0, .0085, .195)) @ Matrix.Rotation(math.pi, 4, 'Y') @ Matrix.Rotation(math.pi / 2, 4, 'X'), lift=0)
m.prism([(0, .03), (-.02, -.012), (.02, -.012)], .001, MUSTARD, 'Paper', matrix=LM @ Matrix.Translation((0, .0078, .262)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
for (x, z) in ((-.006, .255), (.007, .262), (0, .245)):
    m.prism(circle(6, .0045), .001, BRICK, 'Paper', matrix=LM @ Matrix.Translation((x, .0082, z)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
# the trattoria checker border round the lid
for k in range(4):
    a_ = k * math.pi / 2
    Rk = LM @ Matrix.Translation((0, 0, bw / 2)) @ Matrix.Rotation(a_, 4, 'Y')
    m.box((bw - .03, .001, .03), 'f2e6c8', 'Paper', matrix=Rk @ Matrix.Translation((0, .0066, bw / 2 - .028)), bevel=0)
    for i in range(7):
        m.box((.027, .001, .027), BRICK, 'Paper', matrix=Rk @ Matrix.Translation((-bw / 2 + .042 + i * .056, .0071, bw / 2 - .028)), bevel=0)
# a red stripe round the box walls
for s in (-1, 1):
    m.box((bw - .01, .012, .002), BRICK, 'Paper', pos=(0, .004, s * (bw / 2 + .0008)), bevel=0)
    m.box((.002, .012, bw - .01), BRICK, 'Paper', pos=(s * (bw / 2 + .0008), .004, 0), bevel=0)
# the leftover slice: dough wedge, sauce, cheese, crust and pepperoni
sl = [(0, 0), (.15, -.06), (.15, .06)]
yb = -bh / 2 + .006
m.prism([(0, 0), (.17, -.07), (.17, .07)], .008, 'e0b46a', 'Paper', pos=(-.06, yb + .004, .04), rot=(90, 25, 0), bevel=.002)
m.prism([(.01, 0), (.158, -.06), (.158, .06)], .004, 'e8c35a', 'Paper', pos=(-.06, yb + .009, .04), rot=(90, 25, 0), bevel=.0015)
m.tube([(-.06 + .17 * math.cos(math.radians(25)) + .07 * s * math.sin(math.radians(25)) * 1, yb + .009,
         .04 - .17 * math.sin(math.radians(25)) + .07 * s * math.cos(math.radians(25))) for s in (-1, -.5, 0, .5, 1)],
       .011, 'c98a45', 'Paper', curve=2, seg=8, exact=True)
for (u, v_) in ((.06, .012), (.1, -.025), (.12, .03), (.035, -.004)):
    a = math.radians(25)
    m.cyl(.014, .003, 'b0453a', 'Paper', pos=(-.06 + u * math.cos(a) + v_ * math.sin(a), yb + .012, .04 - u * math.sin(a) + v_ * math.cos(a)), seg=10)
for (x, z, rr) in ((.1, -.08, .05), (-.1, -.12, .035), (.12, .12, .03)):
    m.prism(circle(10, rr, 1, .8), .001, '9a7444', 'Paper', pos=(x, yb + .0011, z), rot=(90, 0, 0))                    # grease spots
for i in range(5):
    m.prism(circle(5, .006, 1.3, 1, R.uniform(0, 3)), .004, 'c98a45', 'Paper', pos=(R.uniform(-.15, .15), yb + .002, R.uniform(-.15, .15)), rot=(90, 0, 0))
weather(m, grime=.3, bleach=.15, dust=.15, stain=.25, staincol='8a6a3c', stainscale=7, seed=8)

# -- sneaker: canvas upper with wrapped side stripes, rubber toe cap, padded collar, laces through eyelets, cupsole with tread
m = M('Sneaker', aodist=.25)
def shoe_col(c, f):
    if c.z < -.105 and c.y < .06: return col('f4f1ea')                  # rubber toe cap
    return f
m.blend([('limb', [(0, .035, -.14), (0, .05, -.04), (0, .07, .07)], [.045, .058, .06]),
         ('ball', (0, .09, .1), .062, (.98, 1, 1.12))], CORAL, 'Cloth', tris=520, colorfn=shoe_col)
deform(m, lambda v: Vector((v.x, max(v.y, .0), v.z)))
deform(m, lambda v: Vector((v.x, min(v.y, .148), v.z)), select=lambda v: v.z > .03)       # the opening
foot = [(.0, -.172), (.035, -.165), (.058, -.135), (.063, -.08), (.058, -.03), (.046, .03), (.05, .09), (.052, .13), (.04, .162), (.0, .172)]
foot = foot + [(-x, z) for x, z in reversed(foot[1:-1])]
foot = [(x * .92, z) for x, z in foot]
m.prism(foot, .022, 'f4f1ea', 'Rubber', pos=(0, .0, 0), rot=(90, 0, 0), bevel=.007)
m.prism([(x * 1.02, z * 1.01) for x, z in foot], .008, '6d6a62', 'Rubber', pos=(0, -.014, 0), rot=(90, 0, 0), bevel=.003)
m.prism([(x * 1.01, z * 1.005) for x, z in foot], .004, NAVY, 'Rubber', pos=(0, .004, 0), rot=(90, 0, 0))   # foxing stripe
tr = bvh(m)
for s in (-1, 1):
    for k, (c, w) in enumerate(((NAVY, .018), (MUSTARD, .009))):
        y0 = .022 + k * .026
        wrap(m, (s * .2, y0, -.075), (0, .055, .17), (0, w, 0), 8, 1, c, (-s, 0, 0), mat='Cloth', tree=tr)
m.prism(circle(14, .036, 1, 1.35), .003, '1a1a1e', 'Cloth', pos=(0, .1495, .1), rot=(90, 0, 0))
m.torus(.038, .012, lerpc(CORAL, '000000', .15), 'Cloth', pos=(0, .148, .1), seg=14, rs=6, exact=True, scale=(1, 1, 1.3))
m.box((.054, .01, .07), lerpc(CORAL, 'ffffff', .25), 'Cloth', pos=(0, .15, .045), rot=(-52, 0, 0), bevel=.004)   # tongue
for i in range(4):
    z = -.06 + i * .028
    pts = []
    for s in (-1, 1):
        q, n = hit(m, (s * .026, .3, z), (0, -1, 0), tree=tr)
        if q is None: continue
        rivet(m, tuple(q), (0, 0, -s * 35), r=.0045, color=ALU)
        pts.append(q + Vector((0, .004, 0)))
    if len(pts) == 2:
        mid = (pts[0] + pts[1]) / 2 + Vector((0, .006, .008))
        m.tube([pts[0], mid, pts[1] + Vector((0, 0, .02))], .003, 'f4f1ea', 'Cloth', seg=5, exact=True)
q, _ = hit(m, (0, .3, .03), (0, -1, 0), tree=tr)
q = q + Vector((0, .01, 0))
m.tube([q, q + Vector((.035, .01, .02)), q + Vector((.06, -.03, .03)), q + Vector((.065, -.06, .02))], .003, 'f4f1ea', 'Cloth', seg=5, exact=True, curve=2)
m.tube([q, q + Vector((-.03, .008, .025)), q + Vector((-.05, -.025, .04))], .003, 'f4f1ea', 'Cloth', seg=5, exact=True, curve=2)
m.box((.026, .035, .006), NAVY, 'Cloth', pos=(0, .14, .173), rot=(12, 0, 0), bevel=.003)   # heel tab
deform(m, lambda v: v + Vector((0, .022 * ss(-.09, -.175, v.z) ** 1.5, 0)))                 # toe spring
weather(m, grime=.4, bleach=.15, dust=.18, stain=.2, staincol='6a5a40', seed=9)

# -- cooking pot: rolled rim, riveted loop handles, scorched base, burnt crust inside, a ding in the rim
m = M('CookingPot')
pr, ph = .155, .18
m.lathe([(0, -ph / 2), (pr * .9, -ph / 2), (pr * .98, -ph / 2 + .006), (pr, -ph / 2 + .02), (pr, ph / 2 - .01), (pr * .995, ph / 2 - .002),
         (pr - .006, ph / 2 - .004), (pr - .006, -ph / 2 + .016), (pr * .9, -ph / 2 + .012), (0, -ph / 2 + .012)], STEEL, 'Metal', seg=28, exact=True,
        colorfn=lambda c, f: lerpc(f, '2a2420', ss(-.05, -.09, c.y) * .85) if c.x * c.x + c.z * c.z > (pr - .004) ** 2 else
        (lerpc(f, '6a5a48', .5) if c.y < -.03 else f))
m.torus(pr - .0015, .0055, STEEL, 'Metal', pos=(0, ph / 2 - .004, 0), seg=28, rs=4, exact=True)
m.cyl(pr * .92, .006, '3a3430', 'Metal', pos=(0, -ph / 2 - .002, 0), seg=28)
m.prism([(.09 * math.cos(a) * (1 + .25 * math.sin(a * 3)), .08 * math.sin(a) * (1 + .2 * math.cos(a * 2))) for a in [i * TAU / 12 for i in range(12)]],
        .004, '3b2a1e', 'Rock', pos=(.01, -ph / 2 + .014, 0), rot=(90, 0, 0))                     # burnt crust
for s in (-1, 1):
    m.tube([(s * pr, .045, -.045), (s * (pr + .045), .055, -.035), (s * (pr + .055), .06, 0), (s * (pr + .045), .055, .035), (s * pr, .045, .045)],
           .009, ALU, 'Metal', curve=2, seg=8, exact=True)
    for z in (-.04, .04):
        m.box((.006, .03, .022), ALU, 'Metal', pos=(s * (pr + .002), .045, z), bevel=0)
        rivet(m, (s * (pr + .005), .045, z), '+x' if s > 0 else '-x', r=.005, color=ALU)
# the lid, knocked askew on the rim, with a bakelite knob and its steam vent
lid_ = [(0, .034), (pr * .35, .03), (pr * .7, .019), (pr * .95, .006), (pr * 1.03, -.001), (pr * 1.03, -.006), (pr * .97, -.004), (0, .026)]
m.lathe(lid_, lerpc(STEEL, 'ffffff', .12), 'Metal', pos=(pr * .16, ph / 2 + .012, -pr * .05), rot=(-4, 0, -11), seg=28, exact=True)
m.cyl(.018, .014, '262222', 'Plastic', pos=(pr * .16 - .007, ph / 2 + .052, -pr * .05), rot=(-4, 0, -11), seg=12, bevel=.003)
m.cyl(.03, .008, '262222', 'Plastic', pos=(pr * .16 - .009, ph / 2 + .064, -pr * .05), rot=(-4, 0, -11), seg=14, bevel=.003)
m.cyl(.005, .004, '111111', 'Metal', pos=(pr * .16 + .07, ph / 2 + .028, -pr * .05), rot=(-4, 0, -21), seg=8)
dent(m, (pr, ph / 2 - .01, pr * .3), .05, .014)
dent(m, (-pr * .5, -.02, pr * .85), .045, .008)
weather(m, grime=.45, bleach=.08, dust=.15, rust=.2, rustscale=14, seed=10)

# -- zinc bucket: rolled bands, wire bail with a wooden grip, riveted ears, spangled galvanising, a dent
m = M('ZincBucket')
zc = 'a9b0b6'
y0, y1, r0, r1 = -.14, .14, .13, .168
rr = lambda y: r0 + (r1 - r0) * (y - y0) / (y1 - y0)
prof = [(0, y0 + .004), (r0 - .008, y0 + .004), (r0 - .004, y0), (r0 + .004, y0 + .004), (r0 + .006, y0 + .014), (rr(y0 + .02), y0 + .02)]
for yb in (-.07, .07):
    prof += [(rr(yb - .012), yb - .012), (rr(yb) + .007, yb), (rr(yb + .012), yb + .012)]
prof += [(rr(y1 - .006), y1 - .006), (rr(y1) - .004, y1), (rr(y1) - .006, y1 - .006), (r0 - .006 + .002, y0 + .02), (0, y0 + .016)]
spangle = lambda c, f: lerpc(f, 'd2d8dc' if noise.noise(c * 60) > .1 else '8f979e', abs(noise.noise(c * 60)) * .6)
m.lathe(prof, zc, 'Metal', seg=26, exact=True, colorfn=spangle)
m.torus(r1 - .004, .007, 'b8bec4', 'Metal', pos=(0, y1, 0), seg=26, rs=4, exact=True)
for s in (-1, 1):
    m.prism([(-.025, -.02), (.025, -.02), (.018, .02), (0, .03), (-.018, .02)], .004, 'b8bec4', 'Metal', pos=(s * (r1 - .004), .1, 0),
            rot=(0, 90, 0), bevel=.0015)
    for z in (-.012, .012):
        rivet(m, (s * (r1 - .0), .095, z), '+x' if s > 0 else '-x', r=.0045, color=ALU)
bail = [(s * (r1 + .004), .11, 0) for s in (-1,)] + [(-.15, .2, 0), (-.08, .28, 0), (0, .3, 0), (.08, .28, 0), (.15, .2, 0), (r1 + .004, .11, 0)]
bail = [Matrix.Rotation(math.radians(-20), 3, 'X') @ (Vector(p_) - Vector((0, .11, 0))) + Vector((0, .11, 0)) for p_ in bail]
m.tube(bail, .0045, ALU, 'Metal', curve=2, seg=6, exact=True)
mid = bail[3]
m.cyl(.016, .08, 'a0744a', 'Wood', pos=tuple(mid), rot=(-20, 0, 90), seg=8, bevel=.003)
dent(m, (r1 * .7, .03, r1 * .7), .07, .02)
dent(m, (-r1 * .9, .1, r1 * .3), .05, .012)
weather(m, grime=.35, bleach=.1, dust=.15, rust=.3, rustscale=11, seed=11, rustlow=.5)

# -- toaster: chrome body with ribbed side panels, slots with a half-ejected slice, lever, browning dial, crumb tray, cord
m = M('Toaster', aodist=.3)
tc = 'd9dde1'
m.box((.29, .2, .16), tc, 'Metal', pos=(0, -.005, 0), bevel=.045, seg=3, sub=1)
for s in (-1, 1):
    for i in range(4):
        m.box((.22, .008, .004), 'eef0f2', 'Metal', pos=(0, -.06 + i * .03, s * .081), bevel=0)
for z in (-.034, .034):
    m.box((.22, .006, .036), '9fa4a8', 'Metal', pos=(0, .095, z), bevel=.004)
    m.box((.2, .004, .022), DARK, 'Metal', pos=(0, .097, z), bevel=0)
# the toast: crust edge, toasted top
m.box((.15, .15, .014), 'e7c088', 'Paper', pos=(.0, .044, -.034), bevel=.006, seg=1,
      colorfn=lambda c, f: lerpc(f, '6e4524', ss(.03, .07, c.y)))
m.box((.012, .08, .02), INK, 'Plastic', pos=(.148, -.01, 0), bevel=.003)                 # lever slot
m.box((.03, .022, .03), INK, 'Plastic', pos=(.162, .02, 0), bevel=.007)                 # lever knob
m.cyl(.018, .014, INK, 'Plastic', pos=(-.08, -.055, .084), rot=(90, 0, 0), seg=14)
m.box((.003, .012, .003), CREAM, 'Plastic', pos=(-.08, -.047, .092), bevel=0)
for i in range(5):
    a = math.radians(150 - i * 30)
    m.box((.003, .003, .002), INK, 'Paint', pos=(-.08 + .027 * math.cos(a), -.055 + .027 * math.sin(a), .0805), bevel=0)
m.box((.24, .012, .13), DARK, 'Plastic', pos=(0, -.105, 0), bevel=.004)
m.box((.06, .01, .02), INK, 'Plastic', pos=(-.13, -.1, .06), bevel=.003)                 # crumb tray tab
for x in (-.11, .11):
    for z in (-.055, .055):
        m.cyl(.01, .008, DARK, 'Rubber', pos=(x, -.114, z), seg=6)
m.tube([(-.145, -.08, -.03), (-.155, -.09, -.04), (-.155, -.105, -.07), (-.12, -.11, -.08), (-.08, -.11, -.075)], .005, INK, 'Rubber', curve=2, seg=6, exact=True)
m.box((.02, .012, .016), INK, 'Plastic', pos=(-.075, -.108, -.075), bevel=.003)
weather(m, grime=.35, bleach=.08, dust=.2, stain=.2, staincol='6b5236', seed=12)

# -- desk lamp: weighted base with a rocker switch, sprung two-bar arm, knobbed joints, vented shade with a bulb
m = M('DeskLamp', aodist=.3)
m.lathe([(0, -.16), (.088, -.16), (.09, -.155), (.085, -.14), (.03, -.13), (.02, -.124), (0, -.124)], INK, 'Metal', seg=22, exact=True)
m.box((.022, .01, .016), CORAL, 'Plastic', pos=(.045, -.135, .045), rot=(-8, 45, 0), bevel=.003)
m.cyl(.018, .03, TEAL, 'Metal', pos=(0, -.115, 0), seg=12)
A, B, C = Vector((0, -.11, 0)), Vector((.0, .03, .065)), Vector((0, .125, -.04))
for s in (-1, 1):
    o = Vector((s * .012, 0, 0))
    m.beam(A + o, B + o, .006, TEAL, 'Metal', seg=8)
    m.beam(B + o, C + o, .006, TEAL, 'Metal', seg=8)
m.tube(helix(A + (B - A) * .25 + Vector((0, 0, -.018)), A + (B - A) * .75 + Vector((0, 0, -.018)), .006, 6, 5), .0016, ALU, 'Metal', seg=3, exact=True)
m.tube(helix(B + (C - B) * .25 + Vector((0, .015, 0)), B + (C - B) * .75 + Vector((0, .015, 0)), .006, 6, 5), .0016, ALU, 'Metal', seg=3, exact=True)
for p_ in (B, C):
    m.cyl(.011, .036, TEAL, 'Metal', pos=tuple(p_), rot=(0, 0, 90), seg=12)
    m.cyl(.009, .01, INK, 'Plastic', pos=tuple(p_ + Vector((.023, 0, 0))), rot=(0, 0, 90), seg=12)
sh = Vector((0, .135, -.07))
m.lathe([(.014, .012), (.024, .0), (.03, -.02), (.05, -.045), (.085, -.1), (.088, -.106), (.083, -.104), (.046, -.05), (.026, -.026), (0, -.024)],
        TEAL, 'Metal', pos=tuple(sh), rot=(42, 0, 0), seg=18, exact=True)
orb(m, .03, 'f4ead0', 'Glass', pos=tuple(sh + Vector((0, -.04, .04))), seg=10, rings=5)
m.tube([(-.05, -.15, -.07), (-.015, -.15, -.05), (-.012, -.128, -.02)], .0035, INK, 'Rubber', curve=3)
weather(m, grime=.3, bleach=.15, dust=.2, rust=.08, seed=13)

# -- keyboard: sculpted keycaps with legends, coloured escape/enter, a missing key showing its switch
m = M('Keyboard', aodist=.15)
kb = 'd4cfc4'
tilt = 4
TRk = Matrix.Rotation(math.radians(-tilt), 4, 'X')
def kp(x, y, z):
    return tuple(TRk @ Vector((x, y, z)))
m.box((.46, .026, .16), kb, 'Plastic', pos=kp(0, -.006, 0), rot=(tilt, 0, 0), bevel=.008, seg=2)
m.box((.44, .004, .145), '8f8a80', 'Plastic', pos=kp(0, .0075, 0), rot=(tilt, 0, 0), bevel=0)
rows = [[1] * 13 + [2], [1.5] + [1] * 12 + [1.5], [1.75] + [1] * 11 + [2.25], [2.25] + [1] * 10 + [2.75], [1.5, 1.25, 1.25, 6.25, 1.25, 1.25, 1.25, 1.5]]
U = .0295
rng = random.Random(9)
for ri, row in enumerate(rows):
    x = -sum(row) * U / 2
    z = .06 - ri * U
    for ki, wu in enumerate(row):
        cx = x + wu * U / 2
        x += wu * U
        c = 'ebe7de' if (wu == 1 and ri in (1, 2, 3)) else 'a9a49a'
        if ri == 0 and ki == 0: c = CORAL
        if ri == 2 and ki == len(row) - 1: c = MUSTARD
        if ri == 4 and wu > 5: c = 'ebe7de'
        if (ri, ki) in ((1, 5), (3, 7)):
            m.box((.007, .008, .002), '7a7a72', 'Plastic', pos=kp(cx, .012, z), rot=(tilt, 0, 0), bevel=0)
            m.box((.002, .008, .007), '7a7a72', 'Plastic', pos=kp(cx, .012, z), rot=(tilt, 0, 0), bevel=0)
            continue
        if rng.random() < .12: c = lerpc(c, 'c9b07a', .45)                               # yellowed caps
        kh = .014 + ri * .0012
        frustum(m, (wu * U - .004, kh, U - .004), (1 - .006 / (wu * U), .78), c, 'Plastic', pos=kp(cx, .0095 + kh / 2, z), rot=(tilt, 0, 0),
                vary=.03)
        lg = '55534d' if c != INK else 'eeeeee'
        lw, ld = (.0075, .0025) if rng.random() < .5 else (.005, .006)
        if wu > 5 or rng.random() < .1: lw, ld = .0, .0
        if lw:
            m.box((lw, .001, ld), lg, 'Plastic', pos=kp(cx - (wu * U - .012) / 2 * (wu > 1.2), .0095 + kh + .0004, z + .003), rot=(tilt, 0, 0), bevel=0, vary=0)
m.box((.06, .003, .008), '7de0ff', 'Emit', pos=kp(.19, .0085, .074), rot=(tilt, 0, 0), bevel=0)
for x in (-.03, .03):
    m.box((.004, .004, .006), '9be27a' if x < 0 else '3a3b40', 'Emit', pos=kp(.19 + x * .5, .009, .074), rot=(tilt, 0, 0), bevel=0)
for x in (-.19, .19):
    m.box((.04, .012, .012), '8f8a80', 'Plastic', pos=kp(x, -.023, -.07), rot=(tilt + 30, 0, 0), bevel=0)
crumple(m, .0006, freq=40, seed=14)
weather(m, grime=.3, bleach=.2, dust=.25, stain=.15, staincol='8a7a5a', seed=14)

# -- rubber duck: smooth squeaky body, two-part beak, glossy eyes with highlights, wing bumps, a squeaker plug
m = M('RubberDuck', aodist=.2)
yel = 'f5cc3b'
m.blend([('ball', (0, -.025, -.01), .1, (1.22, .82, 1.05)), ('ball', (0, .07, .055), .066), ('ball', (0, .025, .055), .05),
         ('limb', [(0, -.015, -.1), (0, .025, -.135), (0, .05, -.14)], [.045, .03, .012])], yel, 'Plastic', tris=850, smooth=6,
        colorfn=lambda c, f: lerpc(f, 'e8a52a', ss(-.04, -.11, c.y) * .5))
for s in (-1, 1):
    orb(m, .05, lerpc(yel, 'e8a52a', .25), 'Plastic', pos=(s * .095, -.01, -.025), scale=(.35, .55, 1), rot=(0, s * 12, -s * 10), seg=10, rings=5)
orb(m, .028, 'f28c2b', 'Plastic', pos=(0, .062, .128), scale=(1.15, .42, 1.45), seg=10, rings=5)
orb(m, .022, 'e07a22', 'Plastic', pos=(0, .047, .122), scale=(1, .32, 1.2), seg=8, rings=4)
for s in (-1, 1):
    orb(m, .014, 'f4f1ea', 'Plastic', pos=(s * .036, .09, .1), scale=(1, 1.2, .6))
    orb(m, .009, INK, 'Plastic', pos=(s * .039, .091, .105), scale=(1, 1.2, .6))
    orb(m, .0028, 'ffffff', 'Emit', pos=(s * .041, .095, .1105), seg=6, rings=3)
m.cyl(.018, .006, 'e07a22', 'Rubber', pos=(0, -.105, -.01), seg=12)
weather(m, grime=.3, bleach=.25, dust=.15, stain=.2, staincol='8a7a4a', seed=15)

# -- trash bag: a soft black sack slumped on its bottom, lumpy with whatever is inside, deep folds gathered up into a twisted neck,
#    knotted, the spare plastic flared out above the knot in floppy ears, a yellow twist tie round the neck
m = M('TrashBag', aodist=.5)
BAG = '24272d'
prof = [(0, -.2), (.12, -.2), (.19, -.192), (.222, -.165), (.235, -.12), (.236, -.07), (.228, -.02), (.21, .025), (.18, .065), (.14, .1),
        (.1, .128), (.066, .15), (.042, .168), (.032, .184), (.03, .2), (0, .2)]
m.lathe(prof, BAG, 'Plastic', seg=40, exact=True)
BULGES = [(Vector((.75, -.05, .66)).normalized(), .045, .5), (Vector((-.7, -.2, -.7)).normalized(), .035, .55),
          (Vector((-.5, .1, .85)).normalized(), .03, .45), (Vector((.9, .05, -.45)).normalized(), .03, .5)]


def _fold(v):
    # the gathered folds: ridges fanning down from the neck, strongest under it, fading out round the belly
    t = ss(-.1, .12, v.y) * (1 - ss(.17, .2, v.y) * .5)
    a_ = math.atan2(v.z, v.x)
    w_ = math.sin(a_ * 10 + v.y * 5 + noise.noise(v * 5) * 1.2)
    return t, math.copysign(abs(w_) ** .55, w_)


def _shape(v):
    rr_ = math.hypot(v.x, v.z)
    if rr_ < 1e-6:
        return v
    d = v.normalized()
    k = 1 + .06 * noise.noise(d * 2.3 + Vector((3, 1, 2)))                                     # soft lumps from what is inside
    for dirn, amp, wid in BULGES:                                                                 # a few hard corners pushing out
        k += amp / .2 * max(0, 1 - (d - dirn).length / wid) ** 2 * ss(.18, -.05, v.y)
    t, w_ = _fold(v)
    k *= 1 + .12 * t * w_
    k *= 1 + .025 * ss(-.05, -.18, v.y) * math.sin(v.y * 120 + math.atan2(v.z, v.x) * 3)           # sagging wrinkles round the foot
    return Vector((v.x * k, v.y, v.z * k))


deform(m, _shape)


def _sheen(v, c, mt):
    # black bin-bag plastic: a grey sheen on fold crests and stretched bulges, near black in the creases
    t, w_ = _fold(v)
    c = c.lerp(Vector(hexc('606a7a')), max(0, w_) * t * .6 + max(0, noise.noise(v * 6)) * .2 + ss(-.05, .2, v.y) * .08)
    return c.lerp(Vector(hexc('0d0e11')), max(0, -w_) * t * .55)


tint(m, _sheen, mats=('Plastic',))
# the twisted neck, the yellow tie, the knot and the floppy ears of spare plastic above it
m.tube(helix((0, .172, 0), (0, .204, 0), .03, 1.75, 6), .008, '30343b', 'Plastic', seg=4, exact=True)
m.torus(.037, .0065, 'f2c230', 'Plastic', pos=(0, .19, 0), seg=14, rs=4, exact=True)
m.tube([(.035, .19, .012), (.06, .196, .03), (.072, .182, .05), (.066, .168, .058)], .0045, 'f2c230', 'Plastic', seg=4, exact=True, curve=2)
orb(m, .042, BAG, 'Plastic', pos=(0, .215, 0), scale=(1.15, .75, 1), seg=10, rings=5)
for i, (a_, L, up) in enumerate(((.4, .12, .03), (2.3, .1, .05), (3.9, .115, .02))):
    d_ = Vector((math.cos(a_), 0, math.sin(a_)))
    pts = [Vector((0, .222, 0)), d_ * L * .4 + Vector((0, .222 + up, 0)), d_ * L * .8 + Vector((0, .215 + up * .9, 0)), d_ * L + Vector((0, .2 + up * .4, 0))]
    m.tube([tuple(p_) for p_ in pts], [.018, .028, .024, .008], '343943' if i % 2 else '2a2e35', 'Plastic', flat=.22, seg=6, exact=True, curve=2)
# a split low on one side with a crumpled paper corner poking out of it
tree = bvh(m)
loc, nrm = hit(m, (.0, -.1, .0), (-.55, 0, -.83), tree=tree)                                  # cast inwards from the front-right
q = loc - nrm * .004
rq = Vector((0, 1, 0)).rotation_difference(nrm).to_matrix().to_4x4()
m.lathe([(0, -.002), (.03, -.002), (.026, .0), (0, .0)], '060608', 'Plastic', matrix=Matrix.Translation(q + nrm * .002) @ rq @ Matrix.Diagonal((1.3, 1, .7, 1)),
        seg=10, exact=True)
m.rock((.05, .04, .045), 'ece6d4', pos=tuple(q + nrm * .012), mat='Paper', seed=3, cuts=10, sub=2, bevel=.002)
deform(m, lambda v: Vector((v.x, v.y * .89, v.z * .93)))                                 # settled a little lower and rounder
weather(m, grime=.25, bleach=.1, dust=.28, seed=16)

# -- paint can: lid levered up and askew, ETH-purple drips down the label, wire bail handle
m = M('PaintCan')
r, h = .1, .17
can_body(m, r, h, 'c9ccd0', ribs=(-.06, .06), seg=20)
band(m, r + .0012, -.05, .05, CREAM, seg=20, rows=2, colorfn=lambda c, f: col(NAVY) if c.y < -.025 else f)
band(m, r + .0024, -.018, .018, NAVY, a0=2.4, a1=3.0, seg=4)
band(m, r + .0012, .05, .07, ETH, seg=20, rows=1, mat='Paint', rag=.006, seed=3)
ang = 9
m.lathe([(0, .008), (r * .92, .008), (r * .96, .002), (r * .98, -.006), (r * .9, -.006), (r * .85, .002), (0, .002)], '9da2a8', 'Metal',
        pos=(-.01, h / 2 + .012, .006), rot=(ang, 0, -6), seg=16, exact=True,
        colorfn=lambda c, f: col(ETH) if c.x > .055 and c.y < .006 else f)
for i, (a, L) in enumerate(((1.4, .1), (1.75, .06), (2.2, .13), (4.0, .08))):
    x, z = (r + .003) * math.cos(a), (r + .003) * math.sin(a)
    pts = [(x, .07, z), (x * 1.01, .07 - L * .5, z * 1.01), (x, .07 - L, z)]
    m.tube(pts, [.006, .0045, .004], ETH, 'Paint', seg=6, exact=True)
    orb(m, .0065, ETH, 'Paint', pos=(x, .07 - L - .002, z), scale=(1, 1.3, 1), seg=6, rings=3)
for s in (-1, 1):
    m.box((.008, .03, .025), 'b0b4b8', 'Metal', pos=(s * (r + .003), .045, 0), bevel=.003)
bail = [(-r - .006, .05, 0), (-r * .9, .12, 0), (-r * .5, .175, 0), (0, .19, 0), (r * .5, .175, 0), (r * .9, .12, 0), (r + .006, .05, 0)]
bail = [Matrix.Rotation(math.radians(22), 3, 'X') @ (Vector(p_) - Vector((0, .05, 0))) + Vector((0, .05, 0)) for p_ in bail]
m.tube(bail, .003, ALU, 'Metal', curve=2, seg=5, exact=True)
m.cyl(.011, .05, INK, 'Plastic', pos=tuple(bail[3]), rot=(22, 0, 90), seg=10)
dent(m, (r * .7, -.05, -r * .7), .05, .012)
weather(m, grime=.35, bleach=.15, dust=.15, rust=.25, rustscale=16, seed=18)

# -- terracotta flower pot: chipped rim, salt bloom, moss at the foot, dry soil and a dead plant
m = M('FlowerPot')
tc = 'c06a45'
prof = [(0, -.112), (.075, -.112), (.088, -.122), (.092, -.118), (.126, .086), (.15, .09), (.152, .096), (.152, .128), (.147, .134),
        (.124, .134), (.12, .125), (.112, -.09), (0, -.09)]
def pot_col(c, f):
    rr = math.hypot(c.x, c.z)
    out = rr > .118 + (c.y + .1) * .1 - .004
    if not out: return lerpc(f, '6a3a24', .45)
    f = lerpc(f, 'e9e1cf', ss(.075, .13, c.y) * .55 * (.5 + .5 * noise.noise(c * 25)))          # salt bloom under the rim
    f = lerpc(f, '6e7a3a', ss(-.06, -.112, c.y) * .55 * (.4 + .6 * abs(noise.noise(c * 18))))     # moss creeping up the foot
    return f
m.lathe(prof, tc, 'Rock', seg=28, exact=True, colorfn=pot_col)
m.lathe([(0, .098), (.08, .101), (.115, .098), (.122, .094), (0, .094)], '5b4030', 'Rock', seg=24, exact=True,
        colorfn=lambda c, f: lerpc(f, '3a2a20', abs(noise.noise(c * 40))))
for i in range(6):
    a = R.uniform(0, TAU)
    rr_ = R.uniform(.03, .1)
    m.prism(circle(5, .009, 1, .7, a), .008, '8a7a68', 'Rock', pos=(rr_ * math.cos(a), .101, rr_ * math.sin(a)), rot=(90, 0, 0))
stem = [(0, .1, 0), (.01, .15, .005), (.025, .2, .01), (.06, .225, .02), (.085, .205, .025)]
m.tube(stem, [.006, .005, .0045, .004, .003], '7a6a3a', 'Wood', curve=2, seg=6, exact=True)
m.tube([(.01, .15, .005), (-.03, .17, -.01), (-.055, .16, -.02)], [.004, .003, .0025], '7a6a3a', 'Wood', curve=2, seg=5, exact=True)
leaf = [(0, 0), (.012, .015), (.014, .035), (.006, .05), (0, .055), (-.006, .05), (-.014, .035), (-.012, .015)]
for p_, rt, c in (((.085, .203, .025), (20, 30, 150), '8a7a3a'), ((-.055, .158, -.02), (-30, 70, -140), 'a08850'),
                  ((.025, .2, .01), (10, -40, 60), '6f6a3a'), ((.04, .101, .07), (88, 20, 0), '9a7a48')):
    m.prism(leaf, .002, c, 'Cloth', pos=p_, rot=rt, bevel=0)
deform(m, lambda v: v - Vector((0, .02 * ss(.6, 1, math.cos(math.atan2(v.z, v.x) - 2.3)) * ss(.08, .13, v.y), 0)),
       select=lambda v: math.hypot(v.x, v.z) > .11)                                       # chipped rim
weather(m, grime=.3, bleach=.15, dust=.2, seed=19)

# -- VHS tape: two-tone shell with seam and screws, window onto the reels, scribbled label, tape spilling from the flap
m = M('VhsTape', aodist=.15)
m.box((.2, .016, .11), '1f2024', 'Plastic', pos=(0, -.008, 0), bevel=.004)
m.box((.2, .016, .11), '2e2f35', 'Plastic', pos=(0, .008, 0), bevel=.004)
m.box((.202, .002, .112), '45464c', 'Plastic', pos=(0, 0, 0), bevel=0)                    # seam
m.box((.1, .002, .036), '3a4a56', 'Glass', pos=(0, .0165, -.012), bevel=.001)
for x, rr_ in ((-.032, .03), (.032, .018)):
    m.cyl(rr_, .002, '3a2a22', 'Plastic', pos=(x, .0158, -.012), seg=20)
    m.prism(gear(6, .009, .007), .002, 'e9e5dc', 'Plastic', pos=(x, .0165, -.012), rot=(90, 0, 0))
m.box((.12, .002, .048), 'efe6cf', 'Paper', pos=(0, .0165, .03), rot=(0, 1.5, 0), bevel=0)
m.box((.12, .0022, .008), BRICK, 'Paper', pos=(0, .0167, .05), rot=(0, 1.5, 0), bevel=0)
for i, (L, x) in enumerate(((.08, -.01), (.06, -.02), (.035, -.03))):
    m.box((L, .0024, .0028), '3a4a8a', 'Paper', pos=(x, .0168, .036 - i * .01), rot=(0, 1.5 + (i - 1) * 2.5, 0), bevel=0)
m.box((.13, .024, .003), 'efe6cf', 'Paper', pos=(0, 0, .0555), bevel=0)                    # spine label
m.box((.06, .004, .0032), '3a4a8a', 'Paper', pos=(-.02, .002, .0565), bevel=0)
for x in (-.085, .085):
    for z in (-.045, .045):
        screw(m, (x, -.0162, z), '-y', r=.004, color='7a7a7a', slot=False)
m.tube([(-.04, 0, .054), (-.03, -.004, .062), (-.005, .002, .06), (.0, -.002, .055)], .0025, '3a2a22', 'Plastic', curve=3, flat=.25)
weather(m, grime=.25, bleach=.15, dust=.3, seed=20)

# -- kettle: enamel body with chips, bakelite handle and knob, whistle cap on the spout, scorched base
m = M('Kettle')
def ket_col(c, f):
    f = lerpc(f, '3a2a20', ss(-.07, -.1, c.y) * .8)
    return f
prof = [(0, -.1), (.085, -.1), (.1, -.096), (.112, -.08), (.12, -.05), (.118, -.0), (.11, .04), (.09, .07), (.065, .088), (.062, .094),
        (.058, .094), (0, .094)]
m.lathe(prof, MUSTARD, 'Metal', seg=24, exact=True, colorfn=ket_col, curve=0)
m.torus(.1195, .004, 'c08a2a', 'Metal', pos=(0, -.045, 0), seg=24, rs=4, exact=True)
m.lathe([(0, .11), (.03, .108), (.055, .1), (.062, .094), (.06, .09), (0, .09)], MUSTARD, 'Metal', seg=20, exact=True)
m.lathe([(0, .125), (.012, .124), (.016, .118), (.01, .112), (.008, .108), (0, .106)], INK, 'Plastic', seg=12, exact=True)
m.tube([(-.07, .07, 0), (-.06, .15, 0), (0, .175, 0), (.06, .15, 0), (.07, .07, 0)], .013, INK, 'Plastic', curve=2, seg=10, exact=True)
for s in (-1, 1):
    m.box((.022, .02, .02), ALU, 'Metal', pos=(s * .07, .07, 0), rot=(0, 0, s * 35), bevel=.004)
m.tube([(.09, -.04, 0), (.14, -.01, 0), (.17, .03, 0), (.19, .06, 0)], [.028, .022, .017, .015], MUSTARD, 'Metal', curve=2, seg=12, exact=True)
m.cyl(.017, .022, ALU, 'Metal', pos=(.196, .07, 0), rot=(0, 0, -45), seg=10)
m.box((.03, .004, .008), INK, 'Plastic', pos=(.2, .087, 0), rot=(0, 0, -10), bevel=.0015)
for (a, y, s) in ((1.3, .015, 1.0), (4.4, -.03, .8)):
    band(m, .1202, y - .008 * s, y + .008 * s, '4a4a52', a0=a, a1=a + .14 * s, seg=2, mat='Metal', rag=.002, seed=int(a * 10))   # enamel chips
weather(m, grime=.35, bleach=.15, dust=.2, rust=.15, seed=21)

# -- teddy bear: plush with muzzle, button eyes, inner ears, paw pads, a seam, a patch, a bow
m = M('TeddyBear', aodist=.3)
fur = 'a77850'
def bear_col(c, f):
    return lerpc(f, '8a6038', ss(.0, 1, noise.noise(c * 30)) * .3)
m.blend([('ball', (0, -.04, 0), .1, (1, 1.15, .9)), ('ball', (0, .11, 0), .08), ('ball', (-.06, .17, 0), .03), ('ball', (.06, .17, 0), .03),
         ('limb', [(-.08, .0, 0), (-.13, -.07, .03)], [.035, .03]), ('limb', [(.08, .0, 0), (.13, -.07, .03)], [.035, .03]),
         ('limb', [(-.05, -.12, .03), (-.07, -.16, .1)], [.04, .035]), ('limb', [(.05, -.12, .03), (.07, -.16, .1)], [.04, .035])],
        fur, 'Cloth', tris=560, colorfn=bear_col)
orb(m, .036, 'd8b48a', 'Cloth', pos=(0, .097, .06), scale=(1.25, .85, .7), seg=10, rings=5)
m.prism([(-.014, .006), (.014, .006), (0, -.01)], .01, INK, 'Plastic', pos=(0, .108, .087), rot=(-15, 0, 0), bevel=.003)
m.box((.002, .014, .002), INK, 'Cloth', pos=(0, .092, .085), bevel=0)
for s in (-1, 1):
    m.cyl(.011, .006, INK, 'Plastic', pos=(s * .032, .13, .066), rot=(78, s * 25, 0), seg=10)
    m.cyl(.026, .006, 'd8b48a', 'Cloth', pos=(s * .06, .172, .02), rot=(80, 0, 0), seg=10)
    orb(m, .028, 'd8b48a', 'Cloth', pos=(s * .072, -.165, .132), scale=(1, 1, .3), rot=(-20, 0, 0))
for i in range(7):
    m.box((.002, .008, .002), '5a3a22', 'Cloth', pos=(0, -.11 + i * .022, .09 - abs(i - 3) * .003), rot=(-10, 0, 0), bevel=0)
m.box((.045, .045, .004), '6f8f9a', 'Cloth', pos=(-.035, -.03, .089), rot=(-5, 10, 12), bevel=.002)
for i in range(4):
    for s in (-1, 1):
        m.box((.012, .002, .002), CREAM, 'Cloth', pos=(-.035 - .02 + i * .013, -.03 + s * .02 + i * .003, .092), rot=(0, 10, 12 + 50 * s), bevel=0)
m.box((.03, .004, .003), INK, 'Plastic', pos=(.035, .02, .087), rot=(0, 0, 40), bevel=0)
for i in range(3):
    m.box((.002, .014, .002), INK, 'Cloth', pos=(.03 + i * .006, .015 + i * .006, .089), rot=(0, 0, -50), bevel=0)
m.torus(.012, .007, CORAL, 'Cloth', pos=(-.022, .05, .072), rot=(80, 0, 20), seg=8, rs=5, scale=(1.6, 1, 1), exact=True)
m.torus(.012, .007, CORAL, 'Cloth', pos=(.022, .05, .072), rot=(80, 0, -20), seg=8, rs=5, scale=(1.6, 1, 1), exact=True)
orb(m, .011, 'c95a45', 'Cloth', pos=(0, .05, .078))
m.tube([(0, .045, .08), (-.012, .02, .085), (-.016, .0, .088)], .005, CORAL, 'Cloth', flat=.3, seg=5, exact=True)
m.tube([(0, .045, .08), (.012, .022, .086), (.02, .004, .089)], .005, CORAL, 'Cloth', flat=.3, seg=5, exact=True)
weather(m, grime=.35, bleach=.2, dust=.15, stain=.2, staincol='5a4028', seed=22)

# -- jerry can: pressed X panels, welded seam, triple handle, cam-lever spout cap
m = M('GasCan', aodist=.4)
jw, jh, jd = .29, .36, .15
m.box((jw, jh, jd), BRICK, 'Metal', pos=(0, -.03, 0), bevel=.025, seg=2, sub=2)
for s in (-1, 1):
    zf = s * (jd / 2 + .002)
    m.box((jw - .05, jh - .06, .004), '9c3a30', 'Metal', pos=(0, -.03, zf), bevel=.002)
    for a in (1, -1):
        L = math.hypot(jw - .08, jh - .09)
        m.box((L, .022, .006), 'c8564a', 'Metal', pos=(0, -.03, zf + s * .002), rot=(0, 0, a * math.degrees(math.atan2(jh - .09, jw - .08))), bevel=.003)
    m.box((jw - .07, .018, .006), 'c8564a', 'Metal', pos=(0, -.03 + (jh - .1) / 2, zf + s * .002), bevel=.003)
    m.box((jw - .07, .018, .006), 'c8564a', 'Metal', pos=(0, -.03 - (jh - .1) / 2, zf + s * .002), bevel=.003)
m.box((jw + .008, .012, .012), '8a332a', 'Metal', pos=(0, .15 - .03, 0), bevel=.004)
m.box((.012, jh - .03, .012), '8a332a', 'Metal', pos=(jw / 2 + .002, -.03, 0), bevel=.004)
m.box((.012, jh - .03, .012), '8a332a', 'Metal', pos=(-jw / 2 - .002, -.03, 0), bevel=.004)
for x in (-.11, -.06, -.01):
    m.tube([(x, .148, -.04), (x, .19, -.04), (x, .19, .04), (x, .148, .04)], .011, BRICK, 'Metal', seg=8, exact=True)
m.box((.13, .018, .022), BRICK, 'Metal', pos=(-.06, .19, 0), bevel=.006)
m.cyl(.03, .03, '9c3a30', 'Metal', pos=(.09, .16, 0), seg=14)
m.lathe([(0, .006), (.03, .006), (.034, .002), (.034, -.006), (0, -.006)], MUSTARD, 'Metal', pos=(.09, .18, 0), seg=14, exact=True)
m.box((.07, .008, .02), MUSTARD, 'Metal', pos=(.06, .19, 0), rot=(0, 0, 12), bevel=.003)
m.box((.13, .05, .002), 'e8dcc0', 'Paper', pos=(-.0, .08 - .03, jd / 2 + .009), rot=(0, 0, 0), bevel=0)
decal(m, 'GAS', .036, BRICK, pos=(0, .05, jd / 2 + .01), rot=(0, 180, 0))
dent(m, (jw / 2, -.1, jd / 2), .07, .015)
weather(m, grime=.35, bleach=.2, dust=.2, rust=.35, rustscale=9, seed=23)
# ---------------------------------------------------------------- layer 2: bulky
TO_X = Matrix.Rotation(math.radians(-90), 3, 'Z')     # build round things around Y, then lay the axle along X

# -- tyre: bulging sidewalls, staggered chunky tread, a pressed-steel wheel with vent holes, lug nuts and a valve
m = M('Tire', aodist=.5)
rub = '2a2b2f'
prof = [(.3, -.072), (.32, -.094), (.37, -.106), (.42, -.104), (.455, -.094), (.474, -.076), (.48, -.04), (.481, 0), (.48, .04), (.474, .076),
        (.455, .094), (.42, .104), (.37, .106), (.32, .094), (.3, .072)]
m.lathe(prof, rub, 'Rubber', seg=32, exact=True, colorfn=lambda c, f: lerpc(f, '45464b', ss(.4, .44, math.hypot(c.x, c.z)) * .6) if abs(c.y) > .09 else f)
for sgn in (-1, 1):
    if sgn > 0:
        m.torus(.395, .003, '3a3b40', 'Rubber', pos=(0, sgn * .106, 0), seg=32, rs=3, exact=True)
N = 21
for i in range(N):
    for k, zc in enumerate((-.045, .045)):
        a = TAU * (i + .5 * k) / N
        ca, sa = math.cos(a), math.sin(a)
        frustum(m, (.075, .03, .062), (.8, .8), '232428', 'Rubber', matrix=Matrix.Translation((ca * .49, zc, sa * .49)) @
                Matrix(((ca, -sa, 0), (sa, ca, 0), (0, 0, 1))).to_4x4() @ Matrix.Rotation(math.radians(-90), 4, 'Z') @
                Matrix.Rotation(math.radians(18 * (1 if k else -1)), 4, 'Y'))
whl = '7f868d'
m.lathe([(.296, -.08), (.31, -.072), (.287, -.058), (.287, .058), (.31, .072), (.296, .08), (.276, .06), (.27, .03), (.21, .04), (.15, .028),
         (.09, .034), (.06, .046), (.06, .03), (.15, .012), (.27, .0), (.29, -.078)], whl, 'Metal', seg=28, exact=True)
for i in range(6):
    a = TAU * i / 6 + .3
    m.prism(circle(10, .028, 1.6, 1, 0), .004, '1a1b1f', 'Metal', pos=(.19 * math.cos(a), .036, .19 * math.sin(a)), rot=(90, 0, -math.degrees(a)))
for i in range(5):
    a = TAU * i / 5
    bolt(m, (.1 * math.cos(a), .026, .1 * math.sin(a)), '+y', r=.012, color='b0b4b8')
m.lathe([(0, .07), (.03, .066), (.05, .052), (.055, .046), (0, .046)], CHROME, 'Metal', seg=16, exact=True)
m.cyl(.006, .04, INK, 'Rubber', pos=(.265, .05, .07), rot=(0, 0, 0), seg=6)
m.cyl(.0065, .008, ALU, 'Metal', pos=(.265, .074, .07), seg=6)
deform(m, lambda v: TO_X @ v)
weather(m, grime=.3, bleach=.25, dust=.35, rust=.4, rustscale=8, seed=24)

# -- microwave: door with a framed window and handle, LCD clock, keypad, side vents, feet and a cord
m = M('Microwave', aodist=.5)
mc = 'e4dfd2'
m.box((.54, .3, .4), mc, 'Paint', pos=(0, .005, -.005), bevel=.022, seg=2, sub=1)
m.box((.55, .022, .41), lerpc(mc, '000000', .1), 'Paint', pos=(0, -.143, -.005), bevel=.008)
m.box((.38, .27, .016), 'd6d1c4', 'Plastic', pos=(-.075, .01, .2), bevel=.008)
m.box((.29, .19, .006), '2b3236', 'Glass', pos=(-.085, .01, .209), bevel=.004)
m.box((.3, .2, .004), '596266', 'Plastic', pos=(-.085, .01, .207), bevel=.002)
for k, (x, w_) in enumerate(((-.16, .05), (-.11, .02))):
    m.box((w_, .2, .002), '4a575c', 'Glass', pos=(x, .01, .2125), rot=(0, 0, -22), bevel=0)      # glare streaks
m.box((.022, .2, .03), 'c9c4b8', 'Plastic', pos=(.09, .01, .215), bevel=.008)
m.box((.13, .27, .012), 'cfcabd', 'Plastic', pos=(.2, .01, .198), bevel=.006)
m.box((.1, .045, .004), '16241c', 'Emit', pos=(.2, .1, .205), bevel=.002)
decal(m, '12:00', .03, '9be27a', pos=(.2, .1, .2075), rot=(0, 180, 0), mat='Emit')
for r_ in range(4):
    for c_ in range(3):
        frustum(m, (.026, .006, .02), .8, 'f2efe6' if r_ < 3 else ('9be27a' if c_ == 2 else CORAL), 'Plastic',
                pos=(.168 + c_ * .032, .045 - r_ * .03, .2045), rot=(90, 0, 0))
m.cyl(.022, .016, INK, 'Plastic', pos=(.2, -.1, .207), rot=(90, 0, 0), seg=14)
m.box((.004, .016, .004), CREAM, 'Plastic', pos=(.2, -.09, .216), bevel=0)
vents(m, 7, (.004, .14, .05), .018, (.273, .03, -.1), axis=(0, 0, 1), color='3a3a3e', mat='Paint')
for x in (-.22, .22):
    for z in (-.15, .15):
        m.cyl(.018, .012, DARK, 'Rubber', pos=(x, -.158, z), seg=8)
m.tube([(.15, -.05, -.205), (.17, -.1, -.212), (.12, -.14, -.214), (.04, -.15, -.212)], .007, INK, 'Rubber', seg=6, exact=True, curve=2)
m.box((.035, .02, .025), INK, 'Plastic', pos=(.02, -.15, -.212), bevel=.004)
decal(m, 'WAVEMASTER', .022, '8a8678', pos=(-.075, -.115, .209), rot=(0, 180, 0))
dent(m, (-.27, .1, .05), .1, .02)
weather(m, grime=.35, bleach=.15, dust=.25, rust=.35, rustmats=('Paint',), rustscale=6, rustlow=.25, seed=25)

# -- wooden crate: frame and slats with nail heads, a stencilled lot number, one slat split and sprung loose
m = M('WoodCrate', aodist=.6)
s_ = .55
woods = ['b98b55', 'c49460', 'a87c4a', 'b4864f', 'c79c63']
wc = lambda: R.choice(woods)
e = s_ / 2 - .035
for y in (-1, 1):
    for z in (-1, 1):
        m.plank((s_, .07, .07), wc(), pos=(0, y * e, z * e))
        m.plank((.07, .07, s_), wc(), pos=(y * e, z * e, 0))
for x in (-1, 1):
    for z in (-1, 1):
        m.plank((.07, s_ - .14, .07), wc(), pos=(x * e, 0, z * e))
nail = lambda pos, face: m.cyl(.006, .003, '4a4642', 'Metal', pos=pos, rot=FACE[face], seg=5, caps=True)
for i in range(4):
    y = -.18 + i * .12
    for f in (-1, 1):
        if f == 1 and i == 2:
            m.plank((.2, .09, .025), wc(), pos=(-.13, y - .01, s_ / 2 - .02), rot=(0, 0, -6), jit=.004)   # split slat
            m.plank((.2, .09, .025), wc(), pos=(.12, y + .03, s_ / 2 + .005), rot=(25, 12, 10), jit=.004)
            continue
        m.plank((s_ - .1, .09, .025), wc(), pos=(0, y, f * (s_ / 2 - .02)))
        m.plank((.025, .09, s_ - .1), wc(), pos=(f * (s_ / 2 - .02), y, 0))
        for xx in (-1, 1):
            nail((xx * (s_ / 2 - .05), y, f * (s_ / 2 - .006)), '+z' if f > 0 else '-z')
            nail((f * (s_ / 2 - .006), y, xx * (s_ / 2 - .05)), '+x' if f > 0 else '-x')
    m.plank((s_ - .1, .025, .09), wc(), pos=(0, s_ / 2 - .02, -.18 + i * .12))
    for xx in (-1, 1):
        nail((xx * (s_ / 2 - .05), s_ / 2 - .006, -.18 + i * .12), '+y')
decal(m, 'LOT 7', .06, '3a3230', pos=(-.01, -.06, s_ / 2 - .0065), rot=(0, 180, 0))
decal(m, 'THIS SIDE UP', .032, '3a3230', pos=(s_ / 2 - .0065, -.18, 0), rot=(0, -90, 0))
m.prism([(-.012, -.03), (.012, -.03), (.012, .0), (.028, .0), (0, .03), (-.028, .0), (-.012, .0)], .002, '3a3230', 'Paint',
        pos=(s_ / 2 - .006, -.06, 0), rot=(0, 90, 0))
weather(m, grime=.4, bleach=.25, dust=.25, stain=.3, staincol='5a4a38', stainscale=4, seed=26)

# -- traffic cone: black rubber base with a stepped collar, ribbed orange cone, two reflective collars, scuffs
m = M('TrafficCone')
oct_ = [(.19 * math.cos(a) * 1.0, .19 * math.sin(a)) for a in [math.radians(22.5 + 45 * i) for i in range(8)]]
sq = [(x * 1.05 if abs(x) > .1 else x, z) for x, z in [(.19, .15), (.15, .19), (-.15, .19), (-.19, .15), (-.19, -.15), (-.15, -.19), (.15, -.19), (.19, -.15)]]
m.prism(sq, .03, '2a2b2f', 'Rubber', pos=(0, -.26, 0), rot=(90, 0, 0), bevel=.01)
m.lathe([(.17, -.245), (.16, -.235), (.15, -.225), (0, -.225)], '2a2b2f', 'Rubber', seg=24, exact=True)
m.lathe([(.152, -.228), (.15, -.2), (.13, -.12), (.1, -.02), (.07, .08), (.042, .2), (.032, .262), (.024, .27), (.016, .27), (.014, .25)],
        'f27030', 'Plastic', seg=24, exact=True, colorfn=lambda c, f: lerpc(f, 'ff8a48', ss(.0, .27, c.y) * .5))
cone_r = lambda y: .152 - (y + .228) * (.152 - .032) / (.262 + .228)
for y0_, y1_ in ((-.06, .03), (.1, .16)):
    m.lathe([(cone_r(y0_) + .003, y0_), (cone_r(y1_) + .003, y1_)], 'eef0f0', 'Plastic', seg=24, exact=True,
            colorfn=lambda c, f: lerpc(f, 'ffffff', .3))
for i in range(4):
    a = TAU * i / 4 + .785
    m.box((.06, .012, .012), '1f2023', 'Rubber', pos=(.145 * math.cos(a), -.24, .145 * math.sin(a)), rot=(0, -math.degrees(a), 0), bevel=.003)
weather(m, grime=.35, bleach=.3, dust=.25, stain=.3, staincol='2a2420', stainscale=9, seed=27)

# -- office chair: five-star base on twin casters, bellows gas lift, piped cushions on plastic shells, armrests, a tear in the seat
m = M('OfficeChair', aodist=.5)
for i in range(5):
    a = math.radians(i * 72 + 10)
    ca, sa = math.cos(a), math.sin(a)
    m.beam((0, -.38, 0), (.29 * ca, -.41, .29 * sa), .02, INK, 'Plastic', square=True, bevel=.006)
    m.box((.05, .02, .05), '3a3b40', 'Plastic', pos=(.29 * ca, -.405, .29 * sa), rot=(0, -math.degrees(a), 0), bevel=.006)
    m.box((.03, .03, .035), '3a3b40', 'Plastic', pos=(.29 * ca, -.43, .29 * sa), rot=(0, -math.degrees(a) + 30, 0), bevel=.006)
    for s in (-1, 1):
        m.cyl(.024, .012, '1a1b1f', 'Rubber', pos=(.29 * ca + s * .016 * -sa * 0 + s * .02 * math.cos(a + 1.05), -.465, .29 * sa + s * .02 * math.sin(a + 1.05)),
              rot=(0, -math.degrees(a + 1.05), 90), seg=12)
m.lathe([(0, -.36), (.05, -.36), (.055, -.39), (.04, -.4), (0, -.4)], INK, 'Plastic', seg=16, exact=True)
bel = [(.033, -.35)]
for i in range(6):
    bel += [(.03, -.33 + i * .025), (.024, -.32 + i * .025)]
m.lathe(bel + [(.02, -.18), (0, -.18)], '1f2023', 'Rubber', seg=12, exact=True)
m.cyl(.018, .1, CHROME, 'Metal', pos=(0, -.14, 0), seg=12)
m.box((.2, .05, .18), '3a3b40', 'Metal', pos=(0, -.1, 0), bevel=.01)
m.box((.12, .012, .02), INK, 'Plastic', pos=(.15, -.105, .05), rot=(0, -20, 0), bevel=.004)
m.box((.47, .02, .45), INK, 'Plastic', pos=(0, -.065, 0), bevel=.008)
m.box((.46, .075, .44), NAVY, 'Cloth', pos=(0, -.02, 0), bevel=.03, seg=2, sub=1)
for (a_, b_) in (((-.23, .018, .22), (.23, .018, .22)), ((-.23, .018, -.22), (.23, .018, -.22))):
    m.beam(a_, b_, .005, lerpc(NAVY, 'ffffff', .2), 'Cloth', seg=5)
m.prism([(-.06, -.03), (.04, -.05), (.07, .02), (.0, .05), (-.07, .03)], .004, 'e8d7a8', 'Cloth', pos=(.08, .0175, .06), rot=(90, 0, 0))
m.prism([(-.07, -.035), (.045, -.058), (.08, .022), (.0, .058), (-.08, .036)], .002, '1e2a42', 'Cloth', pos=(.08, .016, .06), rot=(90, 0, 0))
TB = Matrix.Translation((0, .29, -.215)) @ Matrix.Rotation(math.radians(-10), 4, 'X')
P = lambda x, y, z: tuple(TB @ Vector((x, y, z)))
m.box((.44, .5, .07), NAVY, 'Cloth', matrix=TB, bevel=.03, seg=2, sub=1)
m.box((.42, .48, .02), INK, 'Plastic', matrix=TB @ Matrix.Translation((0, 0, -.04)), bevel=.008)
for y in (-.08, .1):
    m.box((.4, .006, .004), lerpc(NAVY, 'ffffff', .15), 'Cloth', pos=P(0, y, .036), rot=(-10, 0, 0), bevel=0)
m.tube([(0, -.1, -.06), (0, -.07, -.2), (0, .02, -.265), (0, .1, -.268)], .018, '3a3b40', 'Metal', seg=8, exact=True, curve=2, flat=.4)
for s in (-1, 1):
    m.box((.03, .14, .03), INK, 'Plastic', pos=(s * .25, .05, -.02), bevel=.008)
    m.box((.04, .02, .06), INK, 'Plastic', pos=(s * .25, -.03, -.02), bevel=.006)
    m.box((.06, .03, .26), '3a3b40', 'Rubber', pos=(s * .255, .13, -.02), bevel=.012)
weather(m, grime=.35, bleach=.25, dust=.3, stain=.25, staincol='2a2a2a', seed=28)

# -- PC tower: beige ATX case, yellowed by the sun, drive bays, floppy slot, LEDs, front vents, a badge, thumbscrews
m = M('PcTower', aodist=.5)
beige = 'd8d3c6'
m.box((.2, .44, .43), beige, 'Plastic', pos=(0, 0, -.015), bevel=.01, sub=1)
m.box((.2, .44, .032), 'cfc9b8', 'Plastic', pos=(0, 0, .218), bevel=.01, seg=2)
for i, y in enumerate((.175, .12)):
    m.box((.16, .045, .006), 'c4bdab', 'Plastic', pos=(0, y, .236), bevel=.003)
    if i == 0:
        m.box((.13, .008, .002), '8a8476', 'Plastic', pos=(0, y + .004, .2395), bevel=0)
        m.box((.016, .007, .004), '9a9484', 'Plastic', pos=(.055, y - .012, .24), bevel=.0015)
        m.box((.006, .004, .002), '6a6a6a', 'Plastic', pos=(-.06, y - .012, .2395), bevel=0)
m.box((.12, .03, .006), 'c4bdab', 'Plastic', pos=(.0, .065, .236), bevel=.003)
m.box((.09, .005, .002), '2b2a2e', 'Plastic', pos=(.0, .068, .2395), bevel=0)
m.box((.014, .008, .004), '9a9484', 'Plastic', pos=(.045, .057, .2395), bevel=.0015)
m.cyl(.018, .008, 'bfb8a4', 'Plastic', pos=(-.03, -.02, .236), rot=(90, 0, 0), seg=14)
m.cyl(.006, .006, '9a9484', 'Plastic', pos=(.03, -.02, .236), rot=(90, 0, 0), seg=8)
m.box((.008, .004, .003), '9be27a', 'Emit', pos=(.06, -.005, .235), bevel=0)
m.box((.008, .004, .003), 'f2a33a', 'Emit', pos=(.06, -.025, .235), bevel=0)
vents(m, 8, (.13, .006, .004), .016, (0, -.13, .2355), axis=(0, 1, 0), color='4a463e')
m.box((.045, .04, .002), 'b8bcc2', 'Paper', pos=(.05, -.185, .2355), rot=(0, 0, 3), bevel=0)
m.box((.035, .012, .0022), ETH, 'Paper', pos=(.05, -.18, .236), rot=(0, 0, 3), bevel=0)
for y in (-.17, .17):
    screw(m, (0, y, -.231), '-z', r=.008, color='9a9a92', cross=True)
for i in range(4):
    for j in range(4):
        m.prism(circle(8, .009), .002, '4a463e', 'Plastic', pos=(.1005, .05 + i * .024 - .036, -.1 + j * .024 - .036), rot=(0, 90, 0))
m.box((.002, .43, .41), 'cfc9b8', 'Plastic', pos=(-.1, 0, -.015), bevel=0)
for z in (-.18, .17):
    m.box((.18, .012, .03), '3a3830', 'Rubber', pos=(0, -.226, z), bevel=.004)
tint(m, lambda v, c, mt: c.lerp(Vector(hexc('d6c08a')), ss(-.1, .25, v.y) * .35) if mt == 'Plastic' and c.x > .6 else c)
weather(m, grime=.35, bleach=.1, dust=.35, seed=29)

# -- CRT telly: wood-veneer cabinet, bulging cracked screen, knobs and buttons, speaker grille, vented back, rabbit ears
m = M('CrtTv', aodist=.6)
m.box((.6, .5, .38), 'a0683c', 'Wood', pos=(0, -.02, .1), bevel=.03, seg=2, sub=1)
m.box((.56, .46, .02), '3a3836', 'Plastic', pos=(0, -.02, .29), bevel=.015, seg=2)
frustum(m, (.5, .42, .36), (.62, .62), '4a4744', 'Plastic', pos=(0, -.03, -.17), rot=(-90, 0, 0), bottom=True)
vents(m, 9, (.012, .004, .2), .03, (0, .102, -.17), axis=(1, 0, 0), color='242322', rot=(-16, 0, 0))
m.box((.42, .35, .02), '222826', 'Plastic', pos=(-.05, .0, .296), bevel=.012)
m.box((.39, .32, .03), '2f3e3c', 'Glass', pos=(-.05, .0, .3), bevel=.02, seg=2, sub=3,
      colorfn=lambda c, f: lerpc(f, '4a5e5a', ss(.1, -.1, c.x + c.y * .5) * .5))
deform(m, lambda v: v + Vector((0, 0, .018 * (1 - ((v.x + .05) / .2) ** 2) * (1 - (v.y / .16) ** 2))),
       select=lambda v: v.z > .305 and abs(v.x + .05) < .195 and abs(v.y) < .16)
for (a_, b_) in (((-.12, .07), (-.04, .0)), ((-.04, .0), (.02, .05)), ((-.04, .0), (-.06, -.09)), ((-.06, -.09), (.03, -.12))):
    m.beam((a_[0], a_[1], .337), (b_[0], b_[1], .337), .0018, 'b9cbc6', 'Glass', seg=3)
m.box((.08, .3, .004), '2a2826', 'Plastic', pos=(.24, .0, .301), bevel=.002)
for i, y in enumerate((.1, .02)):
    m.prism(gear(10, .026, .023), .03, '1f1e1d', 'Plastic', pos=(.24, y, .31), bevel=.003)
    m.box((.004, .018, .004), CREAM, 'Plastic', pos=(.24, y + .012, .326), bevel=0)
for i in range(3):
    m.box((.035, .014, .012), 'b8b2a6', 'Plastic', pos=(.24, -.05 - i * .025, .306), bevel=.003)
vents(m, 6, (.06, .004, .003), .01, (.24, -.14, .302), axis=(0, 1, 0), color='151515')
m.box((.005, .005, .003), 'ff5a4a', 'Emit', pos=(.27, -.05, .304), bevel=0)
decal(m, 'TELEVOX', .028, 'c9b58a', pos=(-.05, -.235, .302), rot=(0, 180, 0))
m.lathe([(0, .243), (.06, .232), (.07, .23), (0, .23)], '2a2826', 'Plastic', pos=(0, 0, -.05), seg=16, exact=True)
for s, tip in ((-1, (-.2, .46, -.17)), (1, (.22, .44, -.02))):
    m.beam((s * .01, .24, -.05), tip, .005, ALU, 'Metal', seg=6)
    orb(m, .011, ALU, 'Metal', pos=tip)
for x in (-.25, .25):
    for z in (-.04, .25):
        m.cyl(.025, .02, DARK, 'Rubber', pos=(x, -.28, z), seg=8)
weather(m, grime=.35, bleach=.2, dust=.3, stain=.2, staincol='4a3a2a', seed=30)

# -- column radiator: eight cast sections, header pipes, a red handwheel valve, lockshield, bleed key and feet; chipped paint, rust at the foot
m = M('Radiator', aodist=.4)
rc = 'ddd5c2'
for i in range(8):
    x = -.28 + i * .08
    for z in (-.04, .04):
        m.lathe([(0, -.268), (.018, -.262), (.026, -.24), (.026, .24), (.018, .262), (0, .268)], rc, 'Paint', pos=(x, 0, z * 1.3), seg=8, exact=True)
    m.box((.05, .44, .06), lerpc(rc, '000000', .06), 'Paint', pos=(x, 0, 0), bevel=.006)
    for y in (-.24, .24):
        m.box((.066, .05, .13), rc, 'Paint', pos=(x, y, 0), bevel=.014)
for y in (-.24, .24):
    m.cyl(.028, .64, 'ddd8cb', 'Paint', pos=(0, y, 0), rot=(0, 0, 90), seg=8)
for s in (-1, 1):
    m.box((.04, .1, .05), rc, 'Paint', pos=(s * .24, -.29, 0), bevel=.01)
m.cyl(.022, .05, BRASS, 'Metal', pos=(.335, -.24, 0), rot=(0, 0, 90), seg=10, bevel=.004)
m.cyl(.02, .06, BRASS, 'Metal', pos=(.335, -.21, 0), seg=10)
m.torus(.03, .006, BRICK, 'Paint', pos=(.335, -.17, 0), seg=14, rs=5, exact=True)
for i in range(4):
    a = TAU * i / 4
    m.beam((.335, -.17, 0), (.335 + .03 * math.cos(a), -.17, .03 * math.sin(a)), .004, BRICK, 'Paint', seg=5)
m.cyl(.008, .016, BRICK, 'Paint', pos=(.335, -.166, 0), seg=8)
m.cyl(.022, .05, BRASS, 'Metal', pos=(-.335, -.24, 0), rot=(0, 0, 90), seg=10, bevel=.004)
m.cyl(.016, .03, 'f2efe6', 'Plastic', pos=(-.37, -.24, 0), rot=(0, 0, 90), seg=10)
m.cyl(.008, .02, BRASS, 'Metal', pos=(-.33, .24, .0), rot=(0, 0, 90), seg=6)
m.box((.012, .02, .004), BRASS, 'Metal', pos=(-.343, .24, 0), bevel=.001)
weather(m, grime=.4, bleach=.15, dust=.3, rust=.45, rustmats=('Paint', 'Metal'), rustscale=10, rustlow=.5, seed=31)

# -- oil drum: rolling hoops, chimes, bungs in a recessed lid, hazard diamond, a cream stripe, rusting from the bottom up
m = M('OilDrum', aodist=.6)
dr, dh = .285, .84
prof = [(0, -dh / 2 + .02), (dr - .02, -dh / 2 + .02), (dr - .012, -dh / 2), (dr - .004, -dh / 2), (dr, -dh / 2 + .012), (dr - .006, -dh / 2 + .03)]
for yb in (-.14, .14):
    prof += [(dr - .006, yb - .022), (dr + .008, yb - .008), (dr + .008, yb + .008), (dr - .006, yb + .022)]
    if yb < 0:
        prof += [(dr - .006, -.104), (dr - .006, -.098), (dr - .006, .098), (dr - .006, .104)]
prof += [(dr - .006, dh / 2 - .03), (dr, dh / 2 - .012), (dr - .004, dh / 2), (dr - .012, dh / 2), (dr - .02, dh / 2 - .02), (0, dh / 2 - .02)]
stripe = lambda c, f: col(CREAM) if abs(c.y) < .1 and math.hypot(c.x, c.z) > dr - .01 else f
m.lathe(prof, TEAL, 'Metal', seg=32, exact=True, colorfn=stripe)
for (x, z, rr_) in ((.15, .05, .035), (-.16, -.08, .02)):
    m.cyl(rr_ + .01, .008, '2f6b67', 'Metal', pos=(x, dh / 2 - .016, z), seg=12)
    m.cyl(rr_, .016, ALU, 'Metal', pos=(x, dh / 2 - .01, z), seg=6, bevel=.003)
band(m, dr + .0015, .2, .3, MUSTARD, a0=1.3, a1=1.84, seg=4, mat='Paper')
decal(m, 'OIL', .05, INK, pos=(0, .25, dr + .004), rot=(0, 180, 0))
decal(m, '208L', .05, '2f6b67', pos=(0, .0, dr + .004), rot=(0, 180, 0))
dent(m, (dr * .7, -.25, dr * .7), .12, .03)
dent(m, (-dr, .05, .1), .09, .018)
weather(m, grime=.35, bleach=.25, dust=.3, rust=.55, rustscale=6, rustlow=.4, seed=32)

# -- suitcase: vintage leather case, brass corners, two buckled straps, piped seam, latches, travel stickers and a luggage tag
m = M('Suitcase', aodist=.4)
lc = 'a3533d'
m.box((.58, .4, .19), lc, 'Cloth', pos=(0, -.01, 0), bevel=.035, seg=2, sub=1)
m.box((.585, .405, .012), '6e3a2c', 'Cloth', pos=(0, -.01, 0), bevel=.005)
for x in (-.29, .29):
    for y in (-.21, .19):
        for z in (-.095, .095):
            orb(m, .026, BRASS, 'Metal', pos=(x * .97, y * .99, z * .95), scale=(1, 1, .9), seg=8, rings=4)
for x in (-.17, .17):
    m.box((.045, .41, .2), '5a2e22', 'Cloth', pos=(x, -.01, 0), bevel=.01)
    m.box((.05, .035, .006), BRASS, 'Metal', pos=(x, .07, .102), bevel=.003)
    m.box((.03, .02, .007), '5a2e22', 'Cloth', pos=(x, .07, .103), bevel=.002)
m.tube([(-.07, .19, 0), (-.07, .25, 0), (.07, .25, 0), (.07, .19, 0)], .016, '4a2a1e', 'Cloth', seg=8, exact=True, curve=2)
for x in (-.07, .07):
    m.box((.035, .015, .05), BRASS, 'Metal', pos=(x, .192, 0), bevel=.004)
for x in (-.1, .1):
    m.box((.04, .03, .015), BRASS, 'Metal', pos=(x, .175, .098), bevel=.005)
for (x, y, rt, c, shp) in ((-.06, .02, -8, TEAL, 'c'), (.05, -.08, 6, MUSTARD, 'r'), (-.02, -.12, -3, CREAM, 'r'), (.04, .08, 12, CORAL, 'c'),
                           (-.07, -.1, 15, NAVY, 'o')):
    if shp == 'c':
        m.prism(circle(14, .045), .002, c, 'Paper', pos=(x, y, .0965), rot=(0, 0, rt))
        m.prism(circle(14, .028), .0025, CREAM, 'Paper', pos=(x, y, .0965), rot=(0, 0, rt))
    elif shp == 'o':
        m.prism(circle(14, .04, 1.4, .8), .002, c, 'Paper', pos=(x, y, .0965), rot=(0, 0, rt))
    else:
        m.box((.1, .065, .002), c, 'Paper', pos=(x, y, .0965), rot=(0, 0, rt), bevel=0)
        m.box((.08, .008, .0025), BRICK, 'Paper', pos=(x, y + .015, .0965), rot=(0, 0, rt), bevel=0)
m.tube([(.06, .25, 0), (.08, .23, .02), (.1, .18, .03)], .002, 'c9b58a', 'Cloth', seg=4, exact=True)
m.box((.04, .065, .003), 'efe2c0', 'Paper', pos=(.105, .15, .035), rot=(-10, 20, -8), bevel=.001)
weather(m, grime=.35, bleach=.25, dust=.25, stain=.25, staincol='4a2a1e', seed=33)

# -- acoustic guitar: sunburst top with binding, rosette, bridge and pins, tortoiseshell guard, fretted neck, tuners, one snapped string
m = M('Guitar', aodist=.3)
def burst(c, f):
    d = min(math.hypot(c.x, (c.y + .2) * .9) / .17, math.hypot(c.x, c.y - .03) / .13)
    f = lerpc('e0a865', '5a2a14', ss(.55, 1.05, d))
    if abs(c.z) > .043: f = lerpc(f, CREAM, .8)
    if c.z < -.03: f = lerpc('8a4a24', '4a2414', ss(.6, 1.0, d))
    return f
m.blend([('ball', (0, -.2, 0), .17, (1, 1, .32)), ('ball', (0, .03, 0), .13, (1, 1, .32))], 'c27a3c', 'Wood', tris=900, colorfn=burst)
m.cyl(.047, .004, '140d08', 'Wood', pos=(0, -.06, .05), rot=(90, 0, 0), seg=18)
m.torus(.056, .0045, CREAM, 'Wood', pos=(0, -.06, .051), rot=(90, 0, 0), seg=18, rs=3, exact=True)
m.torus(.064, .0025, '2a1a10', 'Wood', pos=(0, -.06, .051), rot=(90, 0, 0), seg=18, rs=3, exact=True)
m.prism([(.0, .0), (.05, -.02), (.07, -.07), (.04, -.1), (.0, -.085)], .002, '6a2a14', 'Plastic', pos=(.035, -.085, .051),
        colorfn=lambda c, f: lerpc(f, 'c88a3a', ss(.2, .8, noise.noise(c * 60))))
m.box((.11, .014, .012), '2a1a10', 'Wood', pos=(0, -.26, .053), bevel=.004)
m.box((.07, .004, .004), CREAM, 'Plastic', pos=(0, -.255, .06), bevel=0)
for i in range(6):
    m.cyl(.0035, .006, CREAM, 'Plastic', pos=(-.025 + i * .01, -.268, .06), rot=(90, 0, 0), seg=6)
m.box((.058, .5, .03), '6a4a2a', 'Wood', pos=(0, .38, -.005), bevel=.008)
m.box((.054, .46, .008), '2a1a10', 'Wood', pos=(0, .395, .013), bevel=.002)
for i in range(13):
    y = .17 + .44 * (1 - .945 ** i) / (1 - .945 ** 13)
    m.box((.054, .002, .003), ALU, 'Metal', pos=(0, y, .0175), bevel=0)
for k in (2, 4, 6, 8, 11):
    y = .17 + .44 * (1 - .945 ** (k + .5)) / (1 - .945 ** 13)
    m.cyl(.004, .001, CREAM, 'Plastic', pos=(0, y, .0172), rot=(90, 0, 0), seg=8)
m.box((.056, .006, .006), CREAM, 'Plastic', pos=(0, .628, .018), bevel=0)
HS = Matrix.Translation((0, .68, -.01)) @ Matrix.Rotation(math.radians(-12), 4, 'X')
m.box((.085, .14, .022), '2a1a10', 'Wood', matrix=HS, bevel=.008)
for s in (-1, 1):
    for i in range(3):
        q = HS @ Vector((s * .045, -.04 + i * .04, -.004))
        m.cyl(.005, .03, ALU, 'Metal', pos=tuple(q), rot=(0, 0, 90), seg=6)
        m.box((.006, .016, .01), CREAM, 'Plastic', pos=tuple(q + Vector((s * .018, 0, 0))), bevel=.002)
        m.cyl(.004, .014, CHROME, 'Metal', pos=tuple(HS @ Vector((s * .02, -.04 + i * .04, .014))), rot=(-12, 0, 0), seg=6)
for i in range(6):
    x0, x1 = -.025 + i * .01, -.022 + i * .0088
    top = (x1, .628, .022) if i != 4 else (x1, .45, .024)
    m.beam((x0, -.255, .063), top, .0009 + .0002 * (5 - i), 'd8d0c0' if i < 3 else BRASS, 'Metal', seg=3)
m.tube(helix((.013, .45, .026), (.03, .34, .06), .012, 3, 6), .0012, BRASS, 'Metal', seg=3, exact=True)
weather(m, grime=.3, bleach=.25, dust=.2, seed=34)

# -- bicycle wheel: knobbly tyre on a two-tone rim with a brake track, 32 tangential spokes, hub, quick-release, a reflector; slightly tacoed
m = M('BicycleWheel', aodist=.2)
m.torus(.318, .022, '2a2b2f', 'Rubber', seg=40, rs=8, exact=True)
for i in range(36):
    a = TAU * i / 36
    ca, sa = math.cos(a), math.sin(a)
    for zz in ((-.01, .01) if i % 2 else (0,)):
        frustum(m, (.012, .008, .012), .6, '1f2024', 'Rubber', matrix=Matrix.Translation((ca * .34, zz, sa * .34)) @
                Matrix(((ca, -sa, 0), (sa, ca, 0), (0, 0, 1))).to_4x4() @ Matrix.Rotation(math.radians(-90), 4, 'Z'))
m.lathe([(.3, -.011), (.296, -.0125), (.278, -.007), (.274, 0), (.278, .007), (.296, .0125), (.3, .011)], INK, 'Metal', seg=40, exact=True,
        colorfn=lambda c, f: col('b8bcc2') if abs(c.y) > .0095 else f)
m.lathe([(0, -.045), (.012, -.045), (.012, -.03), (.03, -.03), (.03, -.026), (.014, -.024), (.016, 0), (.014, .024), (.03, .026), (.03, .03),
         (.012, .03), (.012, .045), (0, .045)], ALU, 'Metal', seg=14, exact=True)
for i in range(32):
    a = TAU * i / 32
    side = 1 if i % 2 else -1
    tw = .55 * (1 if (i // 2) % 2 else -1)
    hub = (.028 * math.cos(a + tw), side * .028, .028 * math.sin(a + tw))
    rim = (.276 * math.cos(a), side * .004, .276 * math.sin(a))
    m.beam(hub, rim, .0012, 'c9ccd0', 'Metal', seg=3)
m.cyl(.006, .1, ALU, 'Metal', seg=6)
m.cyl(.008, .008, ALU, 'Metal', pos=(0, -.05, 0), seg=8)
m.box((.07, .008, .014), ALU, 'Metal', pos=(.03, .052, .012), rot=(0, -20, 0), bevel=.003)
m.cyl(.004, .03, ALU, 'Metal', pos=(.285, 0, .0), rot=(0, 0, 90), seg=6)
m.box((.05, .006, .02), 'f28c2b', 'Plastic', pos=(.15 * math.cos(1.0), .0, .15 * math.sin(1.0)), rot=(0, -math.degrees(1.0), 0), bevel=.002)
m.box((.012, .012, .012), INK, 'Plastic', pos=(.15 * math.cos(1.0), .0, .15 * math.sin(1.0)), bevel=.002)
deform(m, lambda v: v + Vector((0, .007 * math.sin(2 * math.atan2(v.z, v.x)) * ss(.05, .3, math.hypot(v.x, v.z)), 0)))
deform(m, lambda v: TO_X @ v)
weather(m, grime=.3, bleach=.2, dust=.3, rust=.25, rustscale=20, seed=35)

# -- propane tank: welded domed body, foot ring, protective collar with hand holes, brass valve with handwheel, a warning label
m = M('PropaneTank', aodist=.4)
pc = 'f0ede4'
m.lathe([(0, -.29), (.08, -.288), (.13, -.27), (.16, -.24), (.17, -.2), (.17, .0), (.172, .006), (.17, .012), (.17, .17), (.155, .225),
         (.12, .26), (.06, .275), (0, .278)], pc, 'Paint', seg=28, exact=True)
m.lathe([(.12, -.35), (.13, -.35), (.13, -.27), (.125, -.265), (.12, -.27)], '7c8287', 'Metal', seg=24, exact=True)
for i in range(3):
    a = TAU * i / 3 + .5
    m.prism(circle(8, .016, 1.6, 1), .004, '25272b', 'Metal', pos=(.131 * math.cos(a), -.31, .131 * math.sin(a)), rot=(0, 90 - math.degrees(a), 0))
m.lathe([(.11, .25), (.115, .25), (.115, .345), (.11, .35), (.105, .345), (.105, .26)], pc, 'Paint', seg=24, exact=True)
for s in (-1, 1):
    m.prism(circle(10, .025, 1.7, 1), .004, '25272b', 'Paint', pos=(s * .116, .32, 0), rot=(0, 90, 0))
m.cyl(.022, .05, BRASS, 'Metal', pos=(0, .3, 0), seg=10, bevel=.004)
m.box((.03, .022, .022), BRASS, 'Metal', pos=(.025, .3, 0), bevel=.004)
m.cyl(.006, .03, BRASS, 'Metal', pos=(0, .335, 0), seg=6)
m.prism(gear(5, .032, .02), .01, BRICK, 'Metal', pos=(0, .352, 0), rot=(90, 0, 0), bevel=.002)
band(m, .1715, -.09, .05, 'f4f1ea', a0=1.0, a1=2.1, seg=6, mat='Paper')
band(m, .1725, .02, .045, BRICK, a0=1.02, a1=2.08, seg=6, mat='Paper')
m.prism([(0, .028), (.028, 0), (0, -.028), (-.028, 0)], .002, BRICK, 'Paper', pos=(0, -.03, .174), rot=(0, 180, 0))
dent(m, (.12, -.05, .12), .07, .015)
weather(m, grime=.35, bleach=.2, dust=.25, rust=.45, rustmats=('Paint', 'Metal'), rustscale=9, rustlow=.45, seed=36)

# ---------------------------------------------------------------- layer 3: heavy metal
# -- washing machine: porthole door with chrome ring and a sock pressed to the glass, program dial, drawer, kick plate, rust at the feet
m = M('WashingMachine', aodist=.7)
wm = 'f2f0ea'
m.box((.62, .8, .6), wm, 'Paint', pos=(0, -.015, 0), bevel=.03, seg=2, sub=1)
m.box((.65, .03, .63), 'e6e3da', 'Paint', pos=(0, .405, .003), bevel=.012)
m.box((.6, .13, .015), 'dcd9d0', 'Plastic', pos=(0, .32, .306), bevel=.008)
m.box((.17, .085, .02), 'eceae4', 'Plastic', pos=(-.19, .32, .312), bevel=.006)
m.box((.07, .015, .006), '9a978e', 'Plastic', pos=(-.19, .3, .322), bevel=.002)
m.cyl(.045, .02, 'eceae4', 'Plastic', pos=(.17, .32, .318), rot=(90, 0, 0), seg=16)
m.prism(gear(12, .032, .029), .022, '9a978e', 'Plastic', pos=(.17, .32, .322))
m.box((.005, .024, .004), BRICK, 'Paint', pos=(.17, .335, .334), bevel=0)
for i in range(9):
    a = math.radians(200 - i * 27.5)
    m.box((.005, .005, .002), ['9be27a', MUSTARD, SKY][i % 3], 'Paint', pos=(.17 + .058 * math.cos(a), .32 + .052 * math.sin(a), .315), bevel=0)
m.box((.08, .03, .004), '16241c', 'Emit', pos=(.0, .33, .315), bevel=.002)
decal(m, '0:42', .022, '9be27a', pos=(.0, .33, .318), rot=(0, 180, 0), mat='Emit')
for i in range(3):
    m.box((.022, .012, .008), 'c9c6bd', 'Plastic', pos=(-.03 + i * .03, .29, .316), bevel=.003)
dc = (0, -.05, .3)
m.lathe([(.16, 0), (.2, .0), (.235, .012), (.24, .03), (.225, .04), (.17, .036), (.155, .025)], 'e9e7e0', 'Plastic', pos=dc, rot=(90, 0, 0), seg=32, exact=True)
m.torus(.2, .012, CHROME, 'Metal', pos=(0, -.05, .336), rot=(90, 0, 0), seg=32, rs=6, exact=True)
def wash(c, f):
    q = Vector((c.x, c.y, 0))
    if (q - Vector((.05, -.06, 0))).length < .055: return lerpc(CORAL, '8a3a2a', .3)
    if (q - Vector((-.06, -.09, 0))).length < .05: return col('5a7ab0')
    return lerpc(f, '8fb0bc', ss(.06, .14, c.x + c.y) * .6)
m.lathe([(0, .055), (.08, .05), (.14, .035), (.165, .02), (.165, 0), (0, 0)], '3e5a66', 'Glass', pos=dc, rot=(90, 0, 0), seg=28, exact=True,
        colorfn=lambda c, f: wash(Vector((c.x, -c.z, 0)), f))
m.box((.04, .1, .03), 'd9d6ce', 'Plastic', pos=(.235, -.05, .335), bevel=.01)
m.box((.03, .06, .02), 'c9c6bd', 'Plastic', pos=(-.24, -.05, .315), bevel=.006)
m.box((.6, .09, .01), 'd6d3ca', 'Paint', pos=(0, -.36, .302), bevel=.004)
m.box((.1, .06, .006), 'c9c6bd', 'Plastic', pos=(.2, -.36, .309), bevel=.003)
m.box((.03, .004, .004), '6a6a6a', 'Plastic', pos=(.2, -.36, .313), bevel=0)
for x in (-.27, .27):
    for z in (-.25, .25):
        m.cyl(.025, .02, '3a3a3e', 'Rubber', pos=(x, -.42, z), seg=8)
m.tube([(-.2, -.2, -.3), (-.25, -.3, -.34), (-.15, -.4, -.33)], .016, '8a8a84', 'Rubber', seg=8, exact=True, curve=2)
dent(m, (.31, .1, .1), .15, .02)
weather(m, grime=.4, bleach=.15, dust=.3, rust=.4, rustmats=('Paint',), rustscale=7, rustlow=.15, seed=37)

# -- fridge: rounded retro two-door, gasket seam, chrome handles and badge, a note, a photo and fridge magnets, grille, yellowed and rusting low
m = M('Fridge', aodist=.8)
fc = 'dfe8e6'
m.box((.7, 1.56, .63), fc, 'Paint', pos=(0, .02, -.035), bevel=.06, seg=3, sub=2)
m.box((.68, .48, .05), fc, 'Paint', pos=(0, .54, .295), bevel=.035, seg=2)
m.box((.68, .98, .05), fc, 'Paint', pos=(0, -.21, .295), bevel=.035, seg=2)
m.box((.66, .012, .02), '6a7270', 'Rubber', pos=(0, .295, .285), bevel=0)
for y, hh in ((.54, .2), (-.02, .3)):
    m.box((.026, hh, .03), CHROME, 'Metal', pos=(.27, y, .345), bevel=.01)
    for k in (-1, 1):
        m.box((.03, .03, .03), CHROME, 'Metal', pos=(.27, y + k * hh / 2, .328), bevel=.008)
for y in (.72, .36, .2, -.66):
    m.box((.04, .05, .02), CHROME, 'Metal', pos=(-.345, y, .3), bevel=.006)
m.box((.16, .04, .006), CHROME, 'Metal', pos=(-.12, .2, .322), bevel=.003)
decal(m, 'FROSTY', .028, NAVY, pos=(-.12, .2, .3255), rot=(0, 180, 0))
m.box((.14, .17, .002), 'f4efe0', 'Paper', pos=(-.1, -.12, .3215), rot=(0, 0, 4), bevel=0)
for i in range(5):
    m.box((.1 - (i % 2) * .03, .006, .0023), '3a4a8a', 'Paper', pos=(-.1 - (i % 2) * .01, -.08 - i * .022, .3225), rot=(0, 0, 4), bevel=0)
m.box((.11, .08, .002), 'f4f1ea', 'Paper', pos=(.07, .55, .3215), rot=(0, 0, -7), bevel=0)
m.box((.095, .055, .0022), '7aa0c8', 'Paper', pos=(.07, .555, .3222), rot=(0, 0, -7), bevel=0)
m.box((.095, .02, .0024), '6a8a4a', 'Paper', pos=(.068, .537, .3228), rot=(0, 0, -7), bevel=0)
for (x, y, c, k) in ((-.1, -.03, CORAL, 'c'), (.07, .6, MUSTARD, 's'), (-.2, .45, ETH, 'c'), (-.05, .4, TEAL, 's'), (.12, -.3, MINT, 'c')):
    if k == 'c':
        m.cyl(.022, .012, c, 'Plastic', pos=(x, y, .327), rot=(90, 0, 0), seg=12)
    else:
        m.box((.035, .035, .012), c, 'Plastic', pos=(x, y, .327), rot=(0, 0, 20), bevel=.004)
m.box((.62, .1, .01), '9aa3a2', 'Metal', pos=(0, -.73, .27), bevel=.004)
vents(m, 8, (.5, .006, .004), .011, (0, -.73, .276), axis=(0, 1, 0), color='3a3e3e', mat='Metal')
for x in (-.3, .3):
    for z in (-.3, .25):
        m.cyl(.025, .03, '3a3a3e', 'Metal', pos=(x, -.785, z), seg=8)
dent(m, (.35, -.4, .2), .14, .025)
tint(m, lambda v, c, mt: c.lerp(Vector(hexc('e9dcaf')), ss(.0, .8, v.y) * .3) if mt == 'Paint' else c)
weather(m, grime=.4, bleach=.15, dust=.3, rust=.45, rustmats=('Paint',), rustscale=6, rustlow=.15, seed=38)

# -- engine block: inline four with valve cover, plug leads, intake runners, rusty exhaust manifold, pulleys and belt, filter, sump, flywheel
m = M('EngineBlock', aodist=.5)
iron = '5d6166'
m.box((.56, .26, .34), iron, 'Metal', pos=(0, -.03, 0), bevel=.02, sub=1)
for x in (-.18, .0, .18):
    for s in (-1, 1):
        m.box((.03, .22, .012), lerpc(iron, '000000', .1), 'Metal', pos=(x, -.03, s * .172), bevel=0)
m.box((.58, .08, .32), '6a6e73', 'Metal', pos=(0, .14, 0), bevel=.012)
m.box((.56, .07, .24), BRICK, 'Paint', pos=(0, .215, 0), bevel=.025, seg=2)
for s in (-1, 1):
    m.box((.5, .012, .016), 'c8564a', 'Paint', pos=(0, .252, s * .05), bevel=.004)
for x in (-.24, 0, .24):
    for z in (-.11, .11):
        bolt(m, (x, .184, z), '+y', r=.008, color='9a9a92')
m.cyl(.028, .025, INK, 'Plastic', pos=(.18, .255, -.0), seg=10)
leads = [MUSTARD, MUSTARD, MUSTARD, MUSTARD]
for i, x in enumerate((-.21, -.07, .07, .21)):
    m.cyl(.012, .05, INK, 'Rubber', pos=(x, .2, .135), rot=(35, 0, 0), seg=8)
    m.tube([(x, .22, .155), (x * .7 + .1, .3, .14), (.3, .27, .12), (.33, .18, .1)], .005, INK, 'Rubber', seg=4, exact=True, curve=2)
m.cyl(.04, .05, INK, 'Plastic', pos=(.33, .15, .1), seg=10)
for i, x in enumerate((-.21, -.07, .07, .21)):
    m.tube([(x, .13, -.165), (x, .12, -.22), (x * .8, .03, -.25)], .022, 'a8acb0', 'Metal', seg=7, exact=True, curve=1)
m.box((.5, .07, .07), 'a8acb0', 'Metal', pos=(0, .02, -.25), bevel=.02)
m.cyl(.05, .07, 'a8acb0', 'Metal', pos=(.27, .03, -.25), rot=(0, 0, 90), seg=14)
for i, x in enumerate((-.21, -.07, .07, .21)):
    m.tube([(x, .11, .17), (x, .06, .22), (x * .5 + .02, -.05, .23), (.05, -.12, .23)], .019, '8a5a3a', 'Metal', seg=7, exact=True)
m.tube([(.05, -.12, .23), (.15, -.15, .23), (.3, -.15, .22)], .03, '7a4a2e', 'Metal', seg=10, exact=True, curve=2)
m.box((.06, .2, .3), '4f5357', 'Metal', pos=(.31, .0, 0), bevel=.015)
m.lathe([(0, .02), (.07, .02), (.075, .012), (.06, 0), (.075, -.012), (.07, -.02), (0, -.02)], '3f4347', 'Metal', pos=(.36, -.08, 0), rot=(0, 0, 90), seg=16, exact=True)
m.cyl(.04, .05, '3f4347', 'Metal', pos=(.36, .12, .0), rot=(0, 0, 90), seg=14, bevel=.004)
m.cyl(.055, .1, ALU, 'Metal', pos=(.31, .1, .17), rot=(0, 0, 90), seg=14)
m.cyl(.03, .03, ALU, 'Metal', pos=(.375, .1, .17), rot=(0, 0, 90), seg=12)
m.tube([(.385, -.08, .075), (.385, .12, .04), (.385, .1, .2), (.385, .14, -.04), (.385, -.08, -.075), (.385, -.155, 0)], .008, '1f2023', 'Rubber',
       closed=True, seg=4, exact=True, flat=.4, curve=2)
m.cyl(.04, .1, BRICK, 'Paint', pos=(-.15, -.08, .2), rot=(90, 0, 0), seg=14, bevel=.005)
m.lathe([(0, -.16), (.25, -.16), (.27, -.18), (.24, -.26), (0, -.26)], '4a4e53', 'Metal', seg=4, exact=True, rot=(0, 45, 0), scale=(1.35, 1, .95))
m.prism(gear(24, .2, .19), .03, '3f4347', 'Metal', pos=(-.3, -.03, 0), rot=(0, 90, 0))
m.cyl(.05, .04, '6a6e73', 'Metal', pos=(-.32, -.03, 0), rot=(0, 0, 90), seg=12)
weather(m, grime=.45, bleach=.1, dust=.25, rust=.4, rustmats=('Metal', 'Paint'), rustscale=8, rustlow=.3, stain=.2, staincol='1e1a16', seed=39)

# -- mining rig: open aluminium frame, six cards with fans and glowing accents, risers on blue USB leads, motherboard, PSU and cable loom
m = M('MiningRig', aodist=.4)
for x in (-.4, .4):
    for z in (-.18, .18):
        m.beam((x, -.25, z), (x, .25, z), .015, ALU, 'Metal', square=True, bevel=.004)
for y in (-.25, .25):
    for z in (-.18, .18):
        m.beam((-.4, y, z), (.4, y, z), .015, ALU, 'Metal', square=True, bevel=.004)
for x in (-.4, .4):
    for y in (-.25, .25):
        m.beam((x, y, -.18), (x, y, .18), .015, ALU, 'Metal', square=True, bevel=0)
m.beam((-.4, .02, -.1), (.4, .02, -.1), .012, ALU, 'Metal', square=True, bevel=0)
for i in range(6):
    x = -.32 + i * .128
    acc = ETH if i % 2 else TEAL
    m.box((.035, .2, .3), INK, 'Metal', pos=(x, .12, 0), bevel=.006)
    m.box((.037, .025, .29), acc, 'Plastic', pos=(x, .225, 0), bevel=0)
    m.box((.004, .01, .2), acc, 'Emit', pos=(x + .019, .2, 0), bevel=0)
    m.box((.03, .006, .28), '2a6b45', 'Metal', pos=(x - .006, .02, 0), bevel=0)
    for z in (-.07, .07):
        m.cyl(.06, .004, '2f3035', 'Plastic', pos=(x + .019, .12, z), rot=(0, 0, 90), seg=10, caps=False)
        m.prism(gear(5, .055, .018), .003, '55565e', 'Plastic', pos=(x + .019, .12, z), rot=(0, 90, 15 * i))
        m.cyl(.016, .006, acc, 'Plastic', pos=(x + .021, .12, z), rot=(0, 0, 90), seg=6)
    m.box((.06, .008, .04), '2a6b45', 'Metal', pos=(x, -.08, .1), bevel=0)
    m.tube([(x, -.08, .12), (x + .02, -.12, .14), (x * .5, -.16, .12), (.0, -.14, .0)], .004, '3a6ad0', 'Rubber', seg=3, exact=True, curve=1)
m.box((.4, .015, .25), '2a6b45', 'Metal', pos=(-.05, -.15, 0), bevel=.003)
for k in range(4):
    m.box((.01, .03, .12), INK, 'Plastic', pos=(-.12 + k * .02, -.13, -.04), bevel=.002)
m.box((.07, .04, .07), ALU, 'Metal', pos=(.06, -.12, .0), bevel=.006)
m.box((.2, .14, .16), '3b3d42', 'Metal', pos=(.27, -.17, -.06), bevel=.01)
m.cyl(.05, .004, '1f2023', 'Metal', pos=(.27, -.098, -.06), seg=14)
for k in range(5):
    m.box((.09, .003, .004), '55585e', 'Metal', pos=(.27, -.096, -.1 + k * .02), bevel=0)
for k, c in enumerate((MUSTARD, INK, MUSTARD, INK)):
    m.tube([(.2, -.13, .02 + k * .012), (.12, -.05, .12 + k * .01), (.0 - k * .08, .03, .14)], .005, c, 'Rubber', seg=4, exact=True, curve=2)
weather(m, grime=.3, bleach=.1, dust=.35, seed=40)

# -- graphics card: faceted two-tone shroud, twin fans with hub badges, finned heatsink, gold fingers, IO bracket, power socket, backplate
m = M('Gpu', aodist=.2)
m.box((.3, .012, .125), '2a6b45', 'Metal', pos=(0, -.012, 0), bevel=.002)
m.box((.3, .006, .125), '2b2a2e', 'Metal', pos=(0, -.021, 0), bevel=.002)
for i in range(22):
    m.box((.003, .022, .11), 'b8bcc2', 'Metal', pos=(-.12 + i * .0115, .005, 0), bevel=0)
m.prism([(-.15, -.06), (.15, -.06), (.15, .045), (.12, .062), (-.12, .062), (-.15, .045)], .012, INK, 'Plastic', pos=(0, .022, 0), rot=(90, 0, 0), bevel=.003)
m.prism([(.03, -.064), (.15, -.064), (.15, -.04), (.06, -.04)], .013, ETH, 'Plastic', pos=(0, .0225, 0), rot=(90, 0, 0), bevel=.002)
m.prism([(-.15, .04), (-.06, .065), (-.03, .065), (-.15, .03)], .013, ETH, 'Plastic', pos=(0, .0225, 0), rot=(90, 0, 0), bevel=.002)
for x in (-.07, .07):
    m.cyl(.052, .004, '1d1e22', 'Plastic', pos=(x, .028, 0), seg=20, caps=False)
    m.prism(gear(7, .048, .02), .003, '55565e', 'Plastic', pos=(x, .025, 0), rot=(90, 0, 0))
    m.cyl(.016, .006, ETH, 'Plastic', pos=(x, .028, 0), seg=12)
    m.prism(circle(4, .006), .001, 'eeeeee', 'Paint', pos=(x, .031, 0), rot=(90, 45, 0))
m.box((.008, .065, .135), ALU, 'Metal', pos=(-.155, -.005, .005), bevel=.002)
for k, (z, w_) in enumerate(((-.04, .02), (-.01, .02), (.025, .03))):
    m.box((.002, .012, w_), DARK, 'Metal', pos=(-.16, -.0, z), bevel=0)
vents(m, 5, (.002, .03, .006), .012, (-.16, .02, .04), axis=(0, 0, 1), color=DARK, mat='Metal')
m.box((.09, .004, .012), GOLD, 'Metal', pos=(-.03, -.012, -.068), bevel=0)
m.box((.035, .02, .015), DARK, 'Plastic', pos=(.11, .01, -.064), bevel=.002)
m.box((.002, .01, .1), ETH, 'Emit', pos=(.151, .02, 0), bevel=0)
weather(m, grime=.25, bleach=.1, dust=.35, seed=41)

# -- car door: pressed panel with a crease, chrome-trimmed window frame, glass half wound down, mirror, handle and lock, primer patch, rust along the sill
m = M('CarDoor', aodist=.5)
door = [(-.5, -.45), (.46, -.45), (.5, -.38), (.5, .05), (.47, .08), (-.48, .08), (-.5, .05)]
m.prism(door, .06, SKY, 'Paint', pos=(0, 0, 0), bevel=.014)
deform(m, lambda v: v + Vector((0, 0, .008 * (1 - ((v.y + .18) / .3) ** 2))), select=lambda v: v.z > .025 and -.48 < v.y < .12)
m.box((.96, .012, .006), lerpc(SKY, 'ffffff', .25), 'Paint', pos=(0, -.12, .04), bevel=.002)
m.box((.94, .026, .01), '1f2023', 'Rubber', pos=(0, -.24, .038), bevel=.004)
for a_, b_ in (((-.47, .08), (-.45, .44)), ((-.45, .44), (.18, .43)), ((.18, .43), (.45, .1)), ((-.47, .09), (.45, .09))):
    m.beam((a_[0], a_[1], 0), (b_[0], b_[1], 0), .02, SKY, 'Paint', square=True, bevel=.006)
    m.beam((a_[0], a_[1], .022), (b_[0], b_[1], .022), .005, CHROME, 'Metal', seg=6)
m.prism([(-.44, .1), (.42, .1), (.31, .24), (-.44, .24)], .006, '5c7f86', 'Glass', pos=(0, 0, .0), bevel=.002,
        colorfn=lambda c, f: lerpc(f, 'a8c4c8', ss(.05, -.05, abs(c.x - c.y * .6 + .05) - .04)))
m.box((.14, .035, .02), '1f2023', 'Plastic', pos=(.32, .02, .034), bevel=.006)
m.box((.12, .022, .012), CHROME, 'Metal', pos=(.32, .02, .045), bevel=.005)
m.cyl(.01, .01, CHROME, 'Metal', pos=(.4, .02, .036), rot=(90, 0, 0), seg=8)
m.box((.04, .05, .04), '1f2023', 'Plastic', pos=(.42, .14, .025), bevel=.01)
m.box((.1, .07, .032), SKY, 'Paint', pos=(.47, .17, .036), rot=(0, -8, 0), bevel=.012)
m.box((.085, .055, .004), '8ab0c0', 'Glass', pos=(.47, .17, .0205), rot=(0, -8, 0), bevel=.002)
m.prism([(-.3, -.35), (-.08, -.38), (-.02, -.25), (-.12, -.15), (-.32, -.2)], .002, '9a9c9a', 'Paint', pos=(0, 0, .039))
for y in (-.3, -.05):
    m.box((.02, .08, .04), '3a3c40', 'Metal', pos=(-.505, y, -.01), bevel=.006)
m.box((.9, .45, .01), '4a4440', 'Cloth', pos=(0, -.2, -.035), bevel=.004)
m.box((.4, .035, .016), '3a3430', 'Plastic', pos=(.05, -.08, -.046), bevel=.006)
m.prism(circle(14, .06), .004, '2a2624', 'Plastic', pos=(-.3, -.32, -.041))
m.cyl(.012, .01, CHROME, 'Metal', pos=(.1, .0, -.044), rot=(90, 0, 0), seg=8)
m.box((.07, .01, .008), CHROME, 'Metal', pos=(.135, .0, -.05), bevel=.003)
dent(m, (.1, -.3, .06), .14, .03)
weather(m, grime=.4, bleach=.3, dust=.3, rust=.6, rustmats=('Paint', 'Metal'), rustscale=7, rustlow=.25, seed=42)

# -- server rack: cabinet with vented sides, racked servers with drive bays and LEDs, a switch with patch leads spilling out, one empty slot, casters
m = M('ServerRack', aodist=.7)
cab = '25272c'
for s in (-1, 1):
    m.box((.025, 1.14, .55), '2c2f35', 'Metal', pos=(s * .2875, 0, 0), bevel=.008, sub=1)
    vents(m, 7, (.003, .012, .3), .06, (s * .3005, .15, -.05), axis=(0, 1, 0), color='15161a', mat='Metal')
for y in (-.585, .585):
    m.box((.6, .03, .57), cab, 'Metal', pos=(0, y, 0), bevel=.01)
for x in (-.25, .25):
    m.box((.03, 1.14, .02), '3a3d44', 'Metal', pos=(x, 0, .25), bevel=.004)
m.box((.55, 1.14, .012), '2c2f35', 'Metal', pos=(0, 0, -.27), bevel=.004)
vents(m, 12, (.4, .012, .003), .06, (0, .1, -.2775), axis=(0, 1, 0), color='15161a', mat='Metal')
units = [(1, 'srv'), (2, 'srv2'), (1, 'sw'), (1, 'patch'), (1, 'gap'), (2, 'srv2'), (1, 'srv'), (2, 'ups')]
y = .54
U_ = .09
sw_y = 0
rng = random.Random(3)
for k, (n, kind) in enumerate(units):
    hgt = n * U_
    cy = y - hgt / 2
    y -= hgt + .01
    if kind == 'gap':
        m.box((.48, hgt - .01, .01), '0e0f12', 'Metal', pos=(0, cy, .18), bevel=0)
        continue
    if kind == 'sw':
        sw_y = cy
    face = {'srv': '3a3d44', 'srv2': '41444c', 'sw': '2e3036', 'patch': '2a2c31', 'ups': '1f2125'}[kind]
    m.box((.5, hgt - .012, .02), face, 'Metal', pos=(0, cy, .262), bevel=.005)
    for s in (-1, 1):
        m.box((.012, hgt * .6, .02), ALU, 'Metal', pos=(s * .225, cy, .277), bevel=0)
    if kind in ('srv', 'srv2'):
        for j in range(4 * n):
            bx = -.17 + (j % 4) * .07
            by = cy + (j // 4 - (n - 1) / 2) * .045
            m.box((.06, .03, .004), '2a2c31', 'Metal', pos=(bx, by, .274), bevel=0)
            if j % 2 == 0 or kind == 'srv':
                m.box((.006, .006, .003), rng.choice(['9be27a', '9be27a', '7de0ff', 'f2a33a']), 'Emit', pos=(bx + .022, by, .277), bevel=0)
    elif kind == 'sw':
        for j in range(16):
            m.box((.016, .012, .003), '111215', 'Metal', pos=(-.16 + j * .02, cy, .274), bevel=0)
    elif kind == 'patch':
        for j in range(7):
            m.box((.016, .012, .003), '111215', 'Metal', pos=(-.16 + j * .045, cy, .274), bevel=0)
    else:
        m.box((.06, .025, .004), '16241c', 'Emit', pos=(.1, cy, .274), bevel=.002)
        m.cyl(.012, .006, '9be27a', 'Emit', pos=(-.15, cy, .274), rot=(90, 0, 0), seg=10)
leads = [TEAL, MUSTARD, CORAL, SKY, MUSTARD, TEAL]
for j, c in enumerate(leads):
    x0 = -.16 + j * .04
    x1 = -.16 + j * .06
    m.tube([(x0, sw_y, .28), (x0 + .01, sw_y - .06 - j * .02, .31), (x1 * .7, sw_y - .14 - j * .02, .3), (x1, sw_y - .095, .28)], .0045, c, 'Rubber',
           seg=4, exact=True, curve=2)
m.tube([(.12, sw_y, .28), (.16, sw_y - .1, .32), (.2, sw_y - .3, .33), (.18, sw_y - .45, .31)], .0045, CORAL, 'Rubber', seg=4, exact=True, curve=2)
for x in (-.25, .25):
    for z in (-.22, .22):
        m.box((.04, .025, .04), '3a3d44', 'Metal', pos=(x, -.612, z), bevel=.004)
        m.cyl(.02, .016, DARK, 'Rubber', pos=(x, -.635, z), rot=(0, 0, 90), seg=8)
for x in (-.13, .13):
    m.cyl(.08, .004, '15161a', 'Metal', pos=(x, .601, 0), seg=16)
    m.prism(gear(5, .07, .02), .003, '3a3d44', 'Metal', pos=(x, .603, 0), rot=(90, 0, 0))
m.box((.12, .05, .002), 'f2efe6', 'Paper', pos=(-.1, .5, .2745), bevel=0)
weather(m, grime=.3, bleach=.15, dust=.4, rust=.15, rustscale=9, seed=43)

# -- vending machine: lit header, glazed front onto shelves of snacks with price strips, keypad and coin panel, delivery flap, side livery, dents
m = M('VendingMachine', aodist=.8)
vc = BRICK
m.box((.9, 1.8, .5), vc, 'Paint', pos=(0, 0, -.11), bevel=.04, seg=2, sub=1)
for (x0, x1, y0, y1) in ((-.45, -.4, -.9, .9), (.17, .45, -.9, .9), (-.4, .17, .62, .9), (-.4, .17, -.9, -.55)):
    m.box((x1 - x0, y1 - y0, .16), vc, 'Paint', pos=((x0 + x1) / 2, (y0 + y1) / 2, .2), bevel=.012)
m.box((.86, .2, .03), 'f4efe0', 'Emit', pos=(0, .77, .285), bevel=.012, colorfn=lambda c, f: lerpc(f, 'ffcf7a', .25))
decal(m, 'SNAX', .14, BRICK, pos=(-.1, .77, .3015), rot=(0, 180, 0), mat='Emit')
fx0, fx1, fy0, fy1 = -.4, .17, -.55, .62
for a_, b_ in (((fx0, fy0), (fx1, fy0)), ((fx0, fy1), (fx1, fy1)), ((fx0, fy0), (fx0, fy1)), ((fx1, fy0), (fx1, fy1))):
    m.beam((a_[0], a_[1], .29), (b_[0], b_[1], .29), .02, '8a3a30', 'Paint', square=True, bevel=.005)
m.box((fx1 - fx0, fy1 - fy0, .02), '1c2024', 'Plastic', pos=((fx0 + fx1) / 2, (fy0 + fy1) / 2, .15), bevel=0)
snacks = [MUSTARD, TEAL, CORAL, MINT, ETH, SKY, 'f4f1ea', 'c9473a']
for r_ in range(5):
    sy = fy0 + .06 + r_ * .23
    m.box((fx1 - fx0 - .02, .012, .1), '6a6e73', 'Metal', pos=((fx0 + fx1) / 2, sy, .23), bevel=0)
    m.box((fx1 - fx0 - .02, .022, .004), 'efe8d4', 'Paper', pos=((fx0 + fx1) / 2, sy, .282), bevel=0)
    for c_ in range(5):
        x = fx0 + .06 + c_ * .113
        c = snacks[(r_ * 3 + c_) % len(snacks)]
        if (r_, c_) in ((1, 3), (3, 0), (4, 2)):
            continue
        if (r_ + c_) % 3 == 0:
            m.cyl(.03, .14, c, 'Plastic', pos=(x, sy + .077, .24), seg=12, colorfn=lambda q, f: col('f4f1ea') if abs(q.y) < .02 else f)
            m.cyl(.015, .02, 'f4f1ea', 'Plastic', pos=(x, sy + .157, .24), seg=8)
        else:
            frustum(m, (.085, .15, .04), (.8, .5), c, 'Plastic', pos=(x, sy + .082, .24), colorfn=lambda q, f: col('f4f1ea') if abs(q.y) < .018 else f,
                    bottom=True)
for (x, w_) in ((-.25, .04), (-.05, .08), (.1, .03)):
    m.box((w_, 1.15, .004), '6a8088', 'Glass', pos=(x, .03, .296), rot=(0, 0, -12), bevel=0)
m.box((.2, .9, .02), '2b2a2e', 'Plastic', pos=(.31, .17, .285), bevel=.01)
m.box((.15, .05, .004), '16241c', 'Emit', pos=(.31, .52, .296), bevel=.002)
decal(m, '1.50', .03, 'f2a33a', pos=(.31, .52, .2985), rot=(0, 180, 0), mat='Emit')
for r_ in range(4):
    for c_ in range(3):
        frustum(m, (.036, .006, .03), .8, ALU, 'Plastic', pos=(.27 + c_ * .042, .43 - r_ * .042, .297), rot=(90, 0, 0))
m.box((.05, .08, .012), ALU, 'Metal', pos=(.31, .2, .3), bevel=.004)
m.box((.008, .035, .004), DARK, 'Metal', pos=(.31, .2, .307), bevel=0)
m.box((.12, .04, .01), ALU, 'Metal', pos=(.31, .08, .3), bevel=.003)
m.box((.1, .006, .004), DARK, 'Metal', pos=(.31, .08, .306), bevel=0)
m.box((.07, .06, .03), '1f2023', 'Metal', pos=(.31, -.1, .29), bevel=.006)
m.box((.6, .2, .03), '1f2023', 'Metal', pos=(-.12, -.7, .285), bevel=.012)
m.box((.54, .14, .012), '3a3c40', 'Plastic', pos=(-.12, -.7, .302), rot=(-12, 0, 0), bevel=.004)
m.box((.84, .08, .02), '2b2a2e', 'Metal', pos=(0, -.86, .29), bevel=.006)
for s in (-1, 1):
    m.box((.004, .12, .5), MUSTARD, 'Paint', pos=(s * .451, -.2, -.05), rot=(-30, 0, 0), bevel=0)
    m.box((.004, .05, .5), CREAM, 'Paint', pos=(s * .451, -.05, -.05), rot=(-30, 0, 0), bevel=0)
m.prism(circle(12, .06), .002, MINT, 'Paper', pos=(.31, -.3, .296), rot=(0, 0, 0))
m.box((.12, .05, .002), CREAM, 'Paper', pos=(-.3, -.48, .301), rot=(0, 0, 8), bevel=0)
dent(m, (.45, -.3, .2), .2, .035)
weather(m, grime=.4, bleach=.3, dust=.3, rust=.45, rustmats=('Paint', 'Metal'), rustscale=5, rustlow=.2, seed=44)

# -- anvil: polished face, curved horn, heel with hardy and pritchel holes, a waist and splayed feet; rust creeping up from the base
m = M('Anvil', aodist=.4)
ai = '3f4247'
m.box((.42, .07, .15), ai, 'Metal', pos=(-.08, .14, 0), bevel=.012)
m.box((.41, .004, .14), 'a9aeb3', 'Metal', pos=(-.08, .177, 0), bevel=0)
m.box((.08, .05, .13), ai, 'Metal', pos=(.17, .13, 0), bevel=.01)
hp = [(.2, .14, 0), (.26, .138, 0), (.31, .128, 0), (.34, .118, 0)]
m.tube(hp, [.058, .04, .02, .006], ai, 'Metal', seg=12, exact=True, curve=2, flat=1.0)
m.box((.012, .004, .012), '0e0f12', 'Metal', pos=(-.24, .1795, .0), bevel=0)
m.box((.016, .004, .016), '0e0f12', 'Metal', pos=(-.19, .1795, 0), bevel=0)
frustum(m, (.24, .14, .16), (1.45, 1.0), ai, 'Metal', pos=(-.05, .04, 0), rot=(180, 0, 0), bottom=True)
frustum(m, (.3, .06, .24), (.7, .55), ai, 'Metal', pos=(-.05, -.1, 0), bottom=True)
for sx in (-1, 1):
    for sz in (-1, 1):
        m.box((.1, .04, .07), ai, 'Metal', pos=(-.05 + sx * .14, -.16, sz * .1), rot=(0, sx * sz * 20, 0), bevel=.01)
m.prism([(-.35, .12), (-.3, .175), (-.12, .175), (-.12, .105)], .13, ai, 'Metal', bevel=.01)
weather(m, grime=.35, bleach=.1, dust=.2, rust=.55, rustscale=9, rustlow=.6, seed=45)

# -- manhole cover: heavy cast lid sitting in its own frame ring, raised CITY SEWER lettering round a band, a field of diamond studs,
#    a star medallion, pick holes; high points worn bright, hollows dark and rusty
m = M('ManholeCover', aodist=.2)
mh, hi_ = '3a3d42', 'b4b9be'
# the frame ring, a dark gap, then the lid with a raised rim, the lettering band and a sunk field
m.lathe([(.318, -.034), (.36, -.034), (.36, .004), (.352, .01), (.334, .01), (.328, .002), (.322, -.02)], '4e5258', 'Metal', seg=40, exact=True)
m.lathe([(0, -.03), (.316, -.03), (.318, .006), (.31, .016), (.298, .016), (.292, .011), (.236, .011), (.23, .016), (.214, .016),
         (.208, .008), (0, .008)], mh, 'Metal', seg=40, exact=True)
# the lettering, raised and running round the band with the letter tops facing out
for word, centre in (('CITY', 90), ('SEWER', 270)):
    for i, ch in enumerate(word):
        th = math.radians(centre - (i - (len(word) - 1) / 2) * 14 * (1 if centre == 90 else -1))
        m.bm.verts.index_update()
        nv = len(m.bm.verts)
        m.text(ch, .064, mh, depth=.008)
        m.bm.verts.ensure_lookup_table()
        m.bm.verts.index_update()
        up_out = centre == 90
        phi = math.pi / 2 - th if up_out else -math.pi / 2 - th
        Mx = Matrix.Translation((.262 * math.cos(th), .012, .262 * math.sin(th))) @ Matrix.Rotation(phi, 4, 'Y') @ Matrix.Rotation(math.pi / 2, 4, 'X')
        for v in m.bm.verts[nv:]:
            v.co = Mx @ v.co
        m.bm.normal_update()
        bmesh.ops.delete(m.bm, geom=[f for f in m.bm.faces if f.normal.y < -.9 and f.verts[0].index >= nv], context='FACES_ONLY')   # nobody sees their undersides
# the field of diamond studs and the medallion
for i in range(-5, 6):
    for j in range(-5, 6):
        x, z = (i + j) * .026, (i - j) * .026
        rr_ = math.hypot(x, z)
        if rr_ > .185 or rr_ < .07:
            continue
        frustum(m, (.026, .012, .026), .5, mh, 'Metal', pos=(x, .014, z), rot=(0, 45, 0))
m.cyl(.06, .01, mh, 'Metal', pos=(0, .013, 0), seg=24, bevel=.003)
m.prism([(math.cos(math.radians(90 + k * 36)) * (.042 if k % 2 == 0 else .018), math.sin(math.radians(90 + k * 36)) * (.042 if k % 2 == 0 else .018))
         for k in range(10)], .006, mh, 'Metal', pos=(0, .019, 0), rot=(90, 0, 0), bevel=.001)
# two pick holes in the band, between the words
for x in (-.262, .262):
    m.box((.014, .0012, .046), '08090b', 'Metal', pos=(x, .0116, 0), bevel=0)
# worn bright on every high point, dark and rusty down in the hollows
tint(m, lambda v, c, mt: c.lerp(Vector(hexc(hi_)), ss(.0125, .018, v.y) * .8 * (1 - ss(.31, .33, math.hypot(v.x, v.z)))).lerp(
    Vector(hexc('1c1d20')), ss(.011, .006, v.y) * ss(.0, .01, v.y + .004) * .6 * (1 - ss(.315, .32, math.hypot(v.x, v.z)))))
weather(m, grime=.2, bleach=.05, dust=.25, rust=.5, rustscale=9, rustlow=.0, seed=46)

# -- steel I-beam: thick flanges on a web with root fillets, red-oxide primer flaking to dark mill scale and rust, a bolted end plate,
#    a flame-cut far end on the skew with blue heat tint and slag, punched bolt holes, stiffeners, a yellow paint mark and a mill stencil
m = M('SteelBeam', aodist=.4)
L = 2.2
OXIDE, OXIDE2, SCALE = 'a8472e', '8e3a27', '3e434c'


def xbox(size, color, pos=(0, 0, 0), n=22, ch=.006):
    """A long chamfered bar along X with stations every L/n, so vertex-colour weathering and the skew cut have vertices to work with."""
    w, hh, d = size[0] / 2, size[1] / 2, size[2] / 2
    sec = [(hh, d - ch), (hh - ch, d), (-hh + ch, d), (-hh, d - ch), (-hh, -d + ch), (-hh + ch, -d), (hh - ch, -d), (hh, -d + ch)]
    xs = [-w + 2 * w * (i / n) ** 1 for i in range(n + 1)]
    xs = sorted(set(xs + [-w + .03, -w + .08, w - .03]))
    vs, fs = [], []
    for x in xs:
        vs += [(x, y, z) for y, z in sec]
    k = len(sec)
    for i in range(len(xs) - 1):
        for j in range(k):
            fs.append((i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j))
    fs += [tuple(range(k)), tuple((len(xs) - 1) * k + j for j in range(k))]
    m.poly(vs, fs, color, 'Metal', pos=pos, smooth=False)


for s_ in (-1, 1):
    xbox((L, .036, .26), OXIDE, pos=(0, s_ * .167, 0))                                                         # flanges
    for z in (-1, 1):
        m.box((L, .014, .014), OXIDE2, 'Metal', pos=(0, s_ * .143, z * .019), rot=(45, 0, 0), bevel=0)        # root fillets
xbox((L, .3, .026), OXIDE2, ch=.003)                                                                           # web
# stiffeners either side of the web
for x in (.25, -.45):
    for z in (-1, 1):
        m.box((.016, .298, .11), OXIDE, 'Metal', pos=(x, 0, z * .069), bevel=.003)
# the end plate, bolted, in grey primer
m.box((.026, .37, .27), '6f747a', 'Metal', pos=(L / 2 + .006, 0, 0), bevel=.005)
for y in (-.12, 0, .12):
    for z in (-.085, .085):
        bolt(m, (L / 2 + .019, y, z), '+x', r=.017, color='5a5f66')
# punched bolt holes through the web and the top flange
for i in range(4):
    m.cyl(.017, .03, '15110d', 'Metal', pos=(-.82 + (i % 2) * .1, .06 - (i // 2) * .12, 0), rot=(90, 0, 0), seg=10)
for i in range(3):
    m.cyl(.016, .04, '15110d', 'Metal', pos=(-.25 + i * .14, .167, .085 * (1 if i % 2 else -1)), seg=10)
m.cyl(.016, .04, '15110d', 'Metal', pos=(.62, .167, .085), seg=10)
m.cyl(.016, .04, '15110d', 'Metal', pos=(.62, -.167, -.085), seg=10)
# a yellow spray-paint stripe and number, and the mill stencil on the web
m.box((.06, .002, .262), 'f0c22e', 'Paint', pos=(.78, .1855, 0), bevel=0)
decal(m, 'B-14', .08, 'f0c22e', pos=(-.3, .1855, -.02), rot=(90, 0, 0))
decal(m, 'S275  IPE360  #4471', .05, 'e8e2d0', pos=(-.1, .02, .0145), rot=(0, 180, 0))
decal(m, 'S275  IPE360  #4471', .05, 'e8e2d0', pos=(.1, .02, -.0145), rot=(0, 0, 0))
# the far end was flame-cut on the skew: torch tint creeping back and a bead of slag along the bottom of the cut
deform(m, lambda v: v + Vector((v.y * .14 + v.z * .05, 0, 0)) * ss(-L / 2 + .12, -L / 2, v.x))
rs_ = random.Random(47)
for i in range(7):
    y_ = -.19 + rs_.uniform(0, .01)
    z_ = rs_.uniform(-.12, .12)
    orb(m, .009, '2a2420', 'Metal', pos=(-L / 2 - .028 + z_ * .05 + .002, y_, z_), scale=(1, .6, 1.4), seg=6, rings=3)


def _beam_col(v, c, mt):
    if mt != 'Metal':
        return c
    n = noise.noise(v * Vector((3.5, 7, 7)) + Vector((3, 1, 7))) * .7 + noise.noise(v * 14) * .3
    c = c.lerp(Vector(hexc(SCALE)), ss(.0, .16, n) * .95)                                     # primer flaked off to mill scale
    t = ss(-L / 2 + .25, -L / 2, v.x)
    return c.lerp(Vector(hexc('4c4a78')), t * .5).lerp(Vector(hexc('2a2420')), ss(-L / 2 + .06, -L / 2 - .02, v.x) * .7)


tint(m, _beam_col)
weather(m, grime=.3, bleach=.15, dust=.3, rust=.7, rustscale=4, rustlow=.15, seed=47)

# ---------------------------------------------------------------- layer 4: the old harbour
def barnacles(m, pts, seed=0, r=.012):
    rng = random.Random(seed)
    for q, n in pts:
        q, n = Vector(q), Vector(n).normalized()
        rot = Vector((0, 1, 0)).rotation_difference(n).to_euler('YXZ')
        k = rng.uniform(.7, 1.3) * r
        m.lathe([(k, 0), (k * .8, k * .7), (k * .45, k * .9), (k * .3, k * .6), (0, k * .55)], lerpc('d9d4c4', '9a948a', rng.random()), 'Rock',
                pos=tuple(q), rot=tuple(math.degrees(a) for a in (rot.x, rot.y, rot.z)), seg=6, exact=True, smooth=False)


# -- admiralty anchor: tapered shank, iron stock with ball ends, ring with a frayed rope, curved arms with spade flukes, barnacles and weed
m = M('Anchor', aodist=.5)
ai = '3c3f44'
frustum(m, (.085, .86, .07), (.75, .85), ai, 'Metal', pos=(0, .03, 0), bottom=True)
m.torus(.085, .026, ai, 'Metal', pos=(0, .55, 0), rot=(90, 0, 0), seg=16, rs=8, exact=True)
m.box((.06, .06, .05), ai, 'Metal', pos=(0, .47, 0), bevel=.012)
m.cyl(.028, .5, '45484d', 'Metal', pos=(0, .38, 0), rot=(90, 0, 0), seg=10)
for s in (-1, 1):
    orb(m, .04, '45484d', 'Metal', pos=(0, .38, s * .25), seg=10, rings=5)
m.torus(.36, .042, ai, 'Metal', pos=(0, -.12, 0), rot=(90, 0, 0), arc=.5, seg=18, rs=8, exact=True)
orb(m, .06, ai, 'Metal', pos=(0, -.47, 0), scale=(1.2, .8, 1), seg=10, rings=5)
for s in (-1, 1):
    m.prism([(0, -.04), (.1, .04), (.065, .17), (0, .24), (-.065, .17), (-.1, .04)], .04, ai, 'Metal', pos=(s * .37, -.13, 0),
            rot=(0, 0, -s * 30), bevel=.01)
m.tube([(-.05, .6, .0), (-.1, .64, .03), (-.12, .58, .05), (-.07, .52, .04), (0, .52, .03), (.05, .5, .0)], .016, 'b08a52', 'Cloth', curve=2, seg=6,
       exact=True)
m.tube([(.05, .5, 0), (.07, .38, .04), (.06, .25, .06), (.08, .12, .05)], [.016, .015, .013, .008], 'b08a52', 'Cloth', curve=2, seg=6, exact=True)
for k in range(3):
    m.tube([(.08, .12, .05), (.08 + (k - 1) * .015, .09, .05 + k * .01), (.08 + (k - 1) * .03, .06, .055)], .004, 'c9a870', 'Cloth', seg=3, exact=True)
barnacles(m, [((.03, -.5, .03), (.3, -1, .8)), ((-.04, -.48, .04), (-.2, -.5, 1)), ((.1, -.43, .035), (.4, -.3, 1)), ((-.2, -.37, .035), (-.4, -.6, 1)),
              ((.25, -.32, .035), (.5, -.2, 1)), ((.0, -.3, .035), (0, 0, 1)), ((.03, -.2, .035), (0, 0, 1)), ((-.03, -.15, -.035), (0, 0, -1)),
              ((-.24, -.35, -.035), (0, 0, -1))], seed=1)
for k, (a_, b_) in enumerate((((.0, .36, .25), (.02, .2, .26)), ((.0, .36, -.25), (-.03, .22, -.27)), ((.35, -.05, .02), (.39, -.25, .05)))):
    mid = (Vector(a_) + Vector(b_)) / 2 + Vector((.02, 0, .02))
    m.tube([a_, mid, b_], [.008, .007, .003], '5f6a2a', 'Cloth', seg=4, exact=True, curve=2, flat=.4)
weather(m, grime=.3, bleach=.15, dust=.2, rust=.6, rustscale=8, rustlow=.2, seed=48)

# -- ship's wheel: turned spokes and handles, a wooden rim with a brass ring, a brass-capped hub; one handle snapped off
m = M('ShipWheel', aodist=.3)
wd = '8c5a32'
m.torus(.47, .034, '7a4a2a', 'Wood', rot=(90, 0, 0), seg=32, rs=6, exact=True, flat=.7)
m.torus(.4, .022, '7a4a2a', 'Wood', rot=(90, 0, 0), seg=32, rs=5, exact=True)
m.torus(.435, .008, BRASS, 'Metal', pos=(0, 0, .022), rot=(90, 0, 0), seg=32, rs=4, exact=True)
m.lathe([(0, -.06), (.1, -.06), (.11, -.05), (.11, .05), (.1, .06), (0, .06)], wd, 'Wood', rot=(90, 0, 0), seg=16, exact=True)
m.lathe([(0, .09), (.04, .085), (.06, .07), (.065, .06), (0, .06)], BRASS, 'Metal', rot=(90, 0, 0), seg=14, exact=True)
for i in range(8):
    a = math.radians(i * 45 + 22.5)
    m.prism(circle(6, .008), .006, BRASS, 'Metal', pos=(.085 * math.cos(a), .085 * math.sin(a), .062))
for i in range(8):
    a = math.radians(i * 45)
    tip = .7 if i != 3 else .53
    prof = [(.02, .1), (.026, .14), (.02, .2), (.024, .3), (.02, .38), (.024, .42), (.024, .5)]
    if i != 3:
        prof += [(.034, .52), (.026, .55), (.036, .6), (.028, .65), (.032, .68), (.016, .7), (0, .702)]
    else:
        prof += [(.03, .515), (.02, .53), (0, .532)]
    m.lathe(prof, wd, 'Wood', rot=(0, 0, math.degrees(a) - 90), seg=8, exact=True,
            colorfn=lambda c, f: lerpc(f, '5a3a22', .3) if (c.y > .5 and int(c.y * 60) % 2) else f)
weather(m, grime=.25, bleach=.3, dust=.2, stain=.25, staincol='4a3a28', seed=49)

# -- barrel: individual staves with gaps, iron hoops and rivets, a boarded head sunk below the chime, a bung, staves sun-bleached unevenly
m = M('Barrel', aodist=.6)
bul = lambda y: .245 + .045 * (1 - (y / .43) ** 2)
NS = 18
for i in range(NS):
    a0 = TAU * i / NS + .006
    a1 = TAU * (i + 1) / NS - .006
    c = lerpc('8a5a34', R.choice(['a06a3a', '7a4a2a', '946238', '86552f']), .6)
    band(m, .25, -.43, .43, c, a0=a0, a1=a1, seg=1, rows=8, mat='Wood', rfn=lambda a, y: bul(y), seed=i)
    band(m, .25, .38, .43, lerpc(c, '000000', .2), a0=a1, a1=a0, seg=1, rows=1, mat='Wood', rfn=lambda a, y: bul(y) - .022, seed=i)
    band(m, .25, -.43, -.38, lerpc(c, '000000', .2), a0=a1, a1=a0, seg=1, rows=1, mat='Wood', rfn=lambda a, y: bul(y) - .022, seed=i)
m.lathe([(0, -.43), (bul(-.43) - .02, -.43), (bul(-.43) - .004, -.43), (bul(-.43) - .004, .43), (bul(.43) - .02, .43), (0, .43)], '2a1a10', 'Wood',
        seg=NS, exact=True)
m.lathe([(0, .39), (bul(.39) - .02, .39)], '7a4a2a', 'Wood', seg=NS, exact=True, smooth=False)
for k in range(5):
    m.box((bul(.39) * 1.8 * math.sqrt(max(0, 1 - ((k - 2) * .09 / .24) ** 2)), .004, .085), R.choice(['8a5a34', '7a4a2a', '946238']), 'Wood',
          pos=(0, .392, (k - 2) * .09), bevel=0)
m.cyl(.022, .012, '5a3a22', 'Wood', pos=(.12, .398, .05), seg=10)
for y in (-.34, -.2, .2, .34):
    band(m, .25, y - .022, y + .022, '45474b', seg=NS * 2, rows=1, mat='Metal', rfn=lambda a, yy: bul(yy) + .004)
    for k in range(3):
        a = 1.2 + k * .35
        rivet(m, ((bul(y) + .004) * math.cos(a), y, (bul(y) + .004) * math.sin(a)), (90, 90 - math.degrees(a), 0),
              r=.006, color='5a5c60')
m.cyl(.02, .02, '5a3a22', 'Wood', pos=(bul(0) * math.cos(1.57), 0, bul(0) + .004), rot=(90, 0, 0), seg=10)
weather(m, grime=.4, bleach=.3, dust=.25, rust=.45, rustscale=10, seed=50)

# -- message in a bottle: sea-frosted green glass with a punt, the scroll showing through, cork under red wax, twine, a starfish hitchhiker
m = M('MessageBottle', aodist=.2)
def glass(c, f):
    f = lerpc(f, 'b9dcc8', ss(.0, .14, c.y) * .2)
    if abs(c.x) < .03 and -.09 < c.y < .03:
        f = lerpc(f, 'e6dcb8', .55)                            # the rolled message, seen through the glass
    return f
m.lathe([(0, -.13), (.03, -.14), (.054, -.14), (.06, -.13), (.06, -.0), (.056, .025), (.04, .05), (.025, .07), (.02, .085), (.019, .12), (.024, .124),
         (.024, .134), (.019, .138), (.016, .138), (.016, .13)], '5fa58a', 'Glass', seg=20, exact=True, colorfn=glass)
m.cyl(.0175, .03, 'b98b55', 'Wood', pos=(0, .146, 0), seg=10)
m.lathe([(0, .166), (.02, .164), (.026, .152), (.027, .14), (.024, .134), (.02, .136), (0, .14)], '9a2a22', 'Plastic', seg=12, exact=True)
for (a, L) in ((.4, .02), (2.2, .03), (4.0, .015)):
    m.tube([(.026 * math.cos(a), .14, .026 * math.sin(a)), (.027 * math.cos(a), .14 - L, .027 * math.sin(a))], [.004, .003], '9a2a22', 'Plastic',
           seg=4, exact=True)
m.tube(helix((0, .1, 0), (0, .115, 0), .0215, 3, 7), .0022, 'c9a870', 'Cloth', seg=3, exact=True)
m.tube([(.021, .108, 0), (.035, .09, .01), (.045, .055, .02)], .0022, 'c9a870', 'Cloth', seg=3, exact=True)
m.box((.022, .03, .002), 'efe2c0', 'Paper', pos=(.05, .045, .022), rot=(10, -20, 8), bevel=0)
star = [(math.cos(a) * (.026 if i % 2 == 0 else .011), math.sin(a) * (.026 if i % 2 == 0 else .011)) for i, a in enumerate(math.pi / 2 + k * math.pi / 5 for k in range(10))]
m.prism(star, .008, CORAL, 'Rock', pos=(.0, -.07, .062), rot=(0, 0, 10), bevel=.003)
barnacles(m, [((.055, -.13, .03), (1, -.2, .5)), ((-.05, -.135, .03), (-1, -.3, .5)), ((.02, -.13, -.06), (.3, -.3, -1))], seed=2, r=.008)
weather(m, grime=.2, bleach=.35, dust=.2, seed=51)

# -- cannon: cast barrel with reinforce rings and muzzle swell, a dark bore, trunnions, cascabel knob, vent; rust and barnacles from the seabed
m = M('Cannon', aodist=.6)
ci = '464b52'
prof = [(0, -.6), (.04, -.6), (.055, -.62), (.07, -.6), (.045, -.58), (.1, -.57), (.155, -.55), (.165, -.53), (.165, -.5), (.158, -.48),
        (.155, -.3), (.165, -.29), (.165, -.25), (.15, -.24), (.13, .2), (.142, .21), (.142, .24), (.12, .26), (.115, .38), (.13, .44), (.15, .48),
        (.15, .52), (.085, .53), (.07, .5), (.07, -.35), (0, -.35)]
prof = [(r_ * 1.17, y_ * 1.05) for r_, y_ in prof]
m.lathe(prof, ci, 'Metal', seg=24, exact=True, colorfn=lambda c, f: col('0d0e10') if math.hypot(c.x, c.z) < .075 and c.y > -.36 else f)
orb(m, .06, ci, 'Metal', pos=(0, -.7, 0), seg=10, rings=5)
for s in (-1, 1):
    m.cyl(.04, .05, ci, 'Metal', pos=(s * .18, -.0, 0), rot=(0, 0, 90), seg=12)
m.cyl(.025, .012, '1a1b1e', 'Metal', pos=(0, -.47, .184), rot=(90, 0, 0), seg=10)
# a hank of old mooring rope still lashed round the chase, one frayed end trailing
m.tube(helix((0, .06, 0), (0, .17, 0), .17, 3.2, 14), .011, 'b39a6c', 'Paper', seg=6, exact=True)
m.tube([(.15, .17, .05), (.2, .2, .1), (.24, .16, .17), (.25, .1, .22)], [.011, .01, .008, .004], 'a88f62', 'Paper', seg=6, exact=True, curve=2)
m.prism(circle(10, .035), .006, '45484d', 'Metal', pos=(0, -.15, .172), rot=(-6, 0, 0))
deform(m, lambda v: Matrix.Rotation(math.radians(90), 3, 'X') @ v)
barnacles(m, [((.05, -.12, .3), (.3, -1, 0)), ((-.04, -.13, .1), (-.2, -1, 0)), ((.1, -.08, .35), (.8, -.6, 0)), ((-.09, -.1, -.2), (-.6, -.8, 0)),
              ((.0, -.15, -.3), (0, -1, 0)), ((.12, -.05, -.4), (1, -.3, 0))], seed=3, r=.014)
weather(m, grime=.35, bleach=.15, dust=.25, rust=.6, rustscale=7, rustlow=.5, seed=52)

# -- treasure: a burst leather purse tipped over, spilling struck coins: three neat stacks, a scatter of loose ones (a few
#    silver and copper among the gold, some stamped with a Xi), one rolling on its edge, a ruby, a pearl and a ring
m = M('TreasureCoins', aodist=.3)
CR = .032
COIN_TOP = [(0, .0032), (.022, .0032), (.025, .0043), (.0295, .0043), (CR, .0028), (CR, -.0028), (.0295, -.0043), (0, -.0043)]
COIN_STACK = [(0, .0043), (.0295, .0043), (CR, .0028), (CR, -.0028), (.0295, -.0043), (0, -.0043)]
rng = random.Random(11)


def coin(pos, rot=(0, 0, 0), c=GOLD, stacked=False, xi=False):
    base = col(c)
    lo, hi = mixc(base, (.35, .22, .05), .35), mixc(base, (1, .97, .8), .4)
    def cf(q, f):
        rq = math.hypot(q.x, q.z)
        if rq > CR - .0015 and abs(q.y) < .0036:
            return lo                                                                              # the reeded edge, in shadow
        if rq > .0235:
            return hi                                                                              # the bright raised rim
        return base
    m.lathe(COIN_STACK if stacked else COIN_TOP, c, 'Metal', pos=pos, rot=rot, seg=12, exact=True, colorfn=cf)
    if xi:                                                                                         # the Xi stamped in the field
        M_ = Matrix.Translation(pos) @ Euler([math.radians(x) for x in rot], 'YXZ').to_matrix().to_4x4()
        for k, w_ in ((-1, .016), (0, .011), (1, .016)):
            m.box((w_, .0012, .0028), lerpc(c, 'fff2b0', .45), 'Metal', matrix=M_ @ Matrix.Translation((0, .0036, k * .0055)), bevel=0)


def gold():
    return lerpc(GOLD, 'fff0b0' if rng.random() < .5 else 'c9942a', rng.uniform(0, .3))


# the purse: soft leather slumped on its side, wrinkled, the ruffled mouth gaping towards the spill, its drawstring undone
PM = Matrix.Translation((-.105, .027, -.052)) @ Matrix.Rotation(math.radians(35), 4, 'Y') @ Matrix.Rotation(math.radians(-86), 4, 'Z')
nv = len(m.bm.verts)
m.lathe([(0, -.062), (.03, -.06), (.05, -.042), (.058, -.012), (.054, .018), (.042, .036), (.033, .046), (.038, .056), (.05, .068), (.046, .07),
         (.03, .058), (0, .05)], '7a4a2a', 'Cloth', seg=16, exact=True,
        colorfn=lambda q, f: col('24160e') if q.y > .054 and math.hypot(q.x, q.z) < .035 else lerpc(f, '5a321c', ss(-.3, .6, noise.noise(q * 40))))
m.bm.verts.ensure_lookup_table()
for v in m.bm.verts[nv:]:
    q = v.co.copy()
    a_ = math.atan2(q.z, q.x)
    k = 1 + .14 * ss(.05, .066, q.y) * math.sin(a_ * 7) + .05 * noise.noise(q * 30) * (1 - ss(.03, .05, q.y))   # ruffles and wrinkles
    q = Vector((q.x * k * .66, q.y, q.z * k))                                                          # slumped flat under its own weight
    v.co = PM @ q
m.torus(.034, .004, 'c9a24a', 'Cloth', matrix=PM @ Matrix.Diagonal((.66, 1, 1, 1)) @ Matrix.Translation((0, .046, 0)), seg=12, rs=4, exact=True)
m.tube([(-.068, .006, -.03), (-.045, .004, -.005), (-.03, .003, .03), (-.045, .003, .06)], .004, 'c9a24a', 'Cloth', seg=4, exact=True, curve=2)
# three stacks: neat at the bottom, slipping at the top
for (sx, sz, n, lean) in ((.02, -.065, 6, 0), (.085, -.015, 4, 3), (-.04, .05, 3, 0)):
    for k in range(n):
        top = k == n - 1
        coin((sx + rng.uniform(-.002, .002) + k * lean * .0012, .0043 + k * .0086, sz + rng.uniform(-.002, .002)),
             (rng.uniform(-2, 2), rng.uniform(0, 360), rng.uniform(-2, 2) + lean), gold(), stacked=not top, xi=top)
# the spill: loose coins fanned out from the purse mouth, some lying on others
LOOSE = [(-.055, -.02, 0), (-.015, -.025, 0), (.035, .03, 0), (.075, .065, 0), (-.08, .025, 0), (.12, -.06, 0), (.13, .03, 0),
         (.03, .09, 0), (-.005, .03, 1), (.045, -.03, 1), (-.1, .07, 0), (.095, .1, 0)]
for i, (x, z, lay) in enumerate(LOOSE):
    z *= .85
    c = (ALU if i == 4 else COPPER) if i in (4, 9) else gold()
    coin((x, .0043 + lay * .006, z), (rng.uniform(-6, 6) + lay * 7, rng.uniform(0, 360), rng.uniform(-6, 6)), c, xi=i % 3 == 0)
coin((.06, CR + .001, .05), (0, 30, 90), gold())                                                  # one rolling away on its edge
# the jewels: a cut ruby, a pearl, a ring with a sapphire
m.lathe([(0, -.012), (.018, .0), (.014, .008), (0, .009)], 'c4243a', 'Glass', pos=(.11, .014, -.08), rot=(-15, 20, 10), seg=6, exact=True, smooth=False)
orb(m, .013, 'f2ece0', 'Glass', pos=(-.03, .012, -.005), seg=10, rings=5)
m.torus(.018, .0045, GOLD, 'Metal', pos=(.0, .012, .085), rot=(70, 0, 15), seg=14, rs=5, exact=True)
orb(m, .006, '3a8ad0', 'Glass', pos=(.0, .03, .085), seg=6, rings=3)
weather(m, grime=.2, bleach=.05, dust=.12, seed=53)

# ---------------------------------------------------------------- specials
# three USB sticks that must read apart at a glance: black ribbed with a purple cap + lanyard, cream swivel with a steel cover, red rugged one on a keyring
for i in range(3):
    m = M(f'UsbStick{i}', aodist=.08)
    if i == 0:
        m.box((.13, .036, .056), INK, 'Rubber', pos=(-.005, 0, 0), bevel=.012, seg=2)
        for k in range(5):
            m.box((.006, .038, .058), '3a3a40', 'Rubber', pos=(-.06 + k * .012, 0, 0), bevel=.003)
        m.box((.045, .018, .042), ALU, 'Metal', pos=(.082, 0, 0), bevel=.003)
        for z in (-.01, .01):
            m.box((.008, .004, .006), INK, 'Metal', pos=(.088, .0075, z), bevel=0)
        m.box((.028, .034, .06), ETH, 'Plastic', pos=(-.077, 0, 0), bevel=.01, seg=2)
        m.torus(.009, .0025, ETH, 'Plastic', pos=(-.096, 0, 0), seg=10, rs=4, exact=True)
        m.tube([(-.1, 0, 0), (-.103, .003, .012), (-.1, -.004, .025)], .003, ETH, 'Cloth', seg=4, exact=True, flat=.4)
        m.box((.004, .002, .004), 'ff6a6a', 'Emit', pos=(.04, .0165, .015), bevel=0)
        m.box((.05, .0015, .02), '6a6a72', 'Paint', pos=(.0, .0165, 0), bevel=0)
    elif i == 1:
        # key-style: a thin brushed-steel blade with the plug, set in a fat teal rubber head with a key-ring hole
        m.box((.1, .012, .036), 'b9bec4', 'Metal', pos=(.02, 0, 0), bevel=.003,
              colorfn=lambda c, f: lerpc(f, 'dfe3e6', .5 + .5 * math.sin(c.x * 700)))
        m.box((.035, .014, .03), ALU, 'Metal', pos=(.09, 0, 0), bevel=.002)
        for z in (-.007, .007):
            m.box((.006, .004, .005), INK, 'Metal', pos=(.095, .0065, z), bevel=0)
        m.prism(circle(18, .036, 1.05, .9), .034, TEAL, 'Rubber', pos=(-.055, 0, 0), rot=(90, 0, 0), bevel=.008)
        m.cyl(.011, .036, '1e4a46', 'Rubber', pos=(-.075, 0, 0), seg=10, caps=False)
        m.torus(.011, .0025, CREAM, 'Plastic', pos=(-.075, .0175, 0), seg=10, rs=3, exact=True)
        m.box((.03, .0015, .02), CREAM, 'Paper', pos=(-.04, .0175, 0), bevel=0)
        m.box((.004, .002, .004), '7de0ff', 'Emit', pos=(-.024, .0175, .015), bevel=0)
    else:
        m.box((.14, .036, .06), BRICK, 'Plastic', pos=(-.01, 0, 0), bevel=.014, seg=2)
        for x in (-.075, .055):
            m.box((.02, .04, .064), '2a2b2f', 'Rubber', pos=(x, 0, 0), bevel=.008)
        m.box((.03, .02, .046), ALU, 'Metal', pos=(.078, 0, 0), bevel=.003)
        m.box((.04, .0015, .03), 'e8dcb0', 'Paper', pos=(-.01, .018, .0), rot=(0, 6, 0), bevel=0)
        m.box((.022, .002, .003), '3a4a8a', 'Paper', pos=(-.012, .019, .004), rot=(0, 10, 0), bevel=0)
        m.box((.014, .002, .003), '3a4a8a', 'Paper', pos=(-.014, .019, -.005), rot=(0, -4, 0), bevel=0)
        m.torus(.004, .002, ALU, 'Metal', pos=(-.088, 0, 0), rot=(90, 0, 0), seg=8, rs=3, exact=True)
        m.torus(.016, .0022, ALU, 'Metal', pos=(-.1, .0, .0), rot=(0, 0, 0), seg=16, rs=4, exact=True, scale=(1, 1, 1))
        m.box((.004, .002, .004), '9be27a', 'Emit', pos=(.025, .0185, .02), bevel=0)
    weather(m, grime=.2, bleach=.1, dust=.15, seed=60 + i)

# -- hardware wallet (the one you are looking for): graphite body with an ETH-purple waist band, a glowing screen showing the
#    ETH diamond and the balance, two big side buttons, a brushed-steel swivel cover with an inlaid diamond, USB-C, a purple lanyard
m = M('HardWallet', aodist=.1)
HW_BODY, HW_STEEL = '25262e', 'c3c8ce'
brushed = lambda c, f: lerpc(f, 'e6e9ec', .5 + .5 * math.sin(c.x * 900))
m.box((.186, .022, .05), HW_BODY, 'Plastic', pos=(.016, 0, 0), bevel=.008, seg=2)
m.box((.188, .005, .0515), ETH, 'Plastic', pos=(.016, -.0015, 0), bevel=.002)                  # the purple waist band all round
m.box((.006, .0225, .0505), '3a3b45', 'Plastic', pos=(-.066, 0, 0), bevel=.002)              # shoulder where the cover pivots
# the screen: a black glass bezel round a lit panel, the ETH diamond on the left, the balance on the right
m.box((.1, .002, .038), '0a0a0e', 'Glass', pos=(.024, .0115, 0), bevel=.001)
m.box((.088, .0015, .029), '241f5c', 'Emit', pos=(.024, .0122, 0), bevel=0)
gx, gy = -.006, .0131
facet = lambda pts, c: m.prism(pts, .0008, c, 'Emit', pos=(gx, gy, 0), rot=(90, 0, 0))
facet([(0, .0125), (-.0075, -.0005), (0, -.0045)], 'f0edff')                                 # upper diamond, lit side
facet([(0, .0125), (0, -.0045), (.0075, -.0005)], 'a99eff')                                  # upper diamond, shaded side
facet([(-.0075, -.0025), (0, -.0065), (0, -.0125)], 'd6d0ff')                                # lower chevron
facet([(0, -.0065), (.0075, -.0025), (0, -.0125)], '8f82ff')
decal(m, 'ETH', .011, 'ffffff', pos=(.04, .0131, .006), rot=(90, 0, 0), mat='Emit', lift=0)
for k, (w_, c_) in enumerate(((.034, 'c8c0ff'), (.022, '8f84ff'))):
    m.box((w_, .0006, .0028), c_, 'Emit', pos=(.028 + w_ / 2, .0131, -.0035 - k * .0055), bevel=0)
m.box((.004, .0008, .004), '7dffb0', 'Emit', pos=(.094, .0115, .018), bevel=0)               # status LED
# two chunky side buttons with purple caps in steel collars
for x in (-.046, -.028):
    m.cyl(.0068, .003, HW_STEEL, 'Metal', pos=(x, .002, .0255), rot=(90, 0, 0), seg=10)
    m.cyl(.0052, .004, ETH, 'Plastic', pos=(x, .002, .0275), rot=(90, 0, 0), seg=10)
# USB-C port in a steel collar
m.box((.004, .011, .022), HW_STEEL, 'Metal', pos=(.108, 0, 0), bevel=.0015)
m.box((.0015, .005, .016), '07070a', 'Metal', pos=(.1105, 0, 0), bevel=0)
# the swivel cover: brushed steel top and bottom plates joined by an end bridge, round the pivot pin
cv = Matrix.Translation((-.064, 0, 0)) @ Matrix.Rotation(math.radians(2), 4, 'Y')
for y in (-.0135, .0135):
    m.prism([(-.012, -.027), (.138, -.027), (.138, -.019), (.035, -.019), (.035, .019), (.138, .019), (.138, .027), (-.012, .027)],
            .003, HW_STEEL, 'Metal', matrix=cv @ Matrix.Translation((0, y, 0)) @ Matrix.Rotation(math.radians(90), 4, 'X'), bevel=.0008,
            colorfn=brushed)
m.box((.006, .03, .056), HW_STEEL, 'Metal', matrix=cv @ Matrix.Translation((.141, 0, 0)), bevel=.002, colorfn=brushed)
m.cyl(.011, .03, HW_STEEL, 'Metal', matrix=cv, seg=14)
m.cyl(.0045, .0315, '8a9098', 'Metal', matrix=cv, seg=6)                                        # the pivot pin
# the inlaid ETH diamond on the cover's solid end
for pts, c_ in (([(0, .011), (-.0065, 0), (0, -.0035)], 'b4a9ff'), ([(0, .011), (0, -.0035), (.0065, 0)], ETH),
                ([(-.0065, -.002), (0, -.0055), (0, -.011)], '9a8fff'), ([(0, -.0055), (.0065, -.002), (0, -.011)], '5a4fc0')):
    m.prism(pts, .0008, c_, 'Emit', pos=(-.048, .0154, 0), rot=(90, 0, 0))
# a lanyard ring through the pivot end and a short woven purple strap
m.torus(.0055, .0016, HW_STEEL, 'Metal', pos=(-.083, 0, 0), rot=(90, 0, 0), seg=8, rs=4, exact=True)
m.tube([(-.087, .0, -.002), (-.094, .0, -.009), (-.104, 0, -.006), (-.106, 0, .001), (-.1, 0, .008), (-.091, 0, .006)], .0034, ETH, 'Cloth',
       seg=4, exact=True, flat=.35, closed=True, curve=2)
m.box((.006, .0045, .007), HW_STEEL, 'Metal', pos=(-.09, 0, .0035), rot=(0, 30, 0), bevel=.001)    # crimp where the strap meets
weather(m, grime=.15, bleach=.05, dust=.1, seed=63)

# -- cat food tin: ring-pull lid peeled back and curling, a lump of food, a label with a cat on it
m = M('CatFood', aodist=.1)
r, h = .068, .062
can_body(m, r, h, ALU, ribs=(-.02, .02), open_top=True, inner='d8c48c', seg=20)
band(m, r + .0012, -.016, .016, MINT, seg=20, mat='Paper')
band(m, r + .0018, -.016, -.01, TEAL, seg=20, mat='Paper')
m.prism(circle(10, .011), .002, CREAM, 'Paper', pos=(0, .0, r + .0018), rot=(0, 0, 0))
for s in (-1, 1):
    m.prism([(-.004, 0), (.004, 0), (0, .007)], .002, CREAM, 'Paper', pos=(s * .007, .008, r + .0016), rot=(0, 0, -s * 15))
    m.box((.0025, .003, .001), INK, 'Paper', pos=(s * .004, .002, r + .0032), bevel=0)
m.blend([('ball', (0, h / 2 - .004, 0), .052, (1, .35, 1)), ('ball', (.015, h / 2 + .004, -.01), .024), ('ball', (-.02, h / 2, .012), .02)],
        'b0683a', 'Cloth', tris=220, colorfn=lambda c, f: lerpc(f, '7a4022', ss(-.3, .5, noise.noise(c * 80))))
LR = r * .92
Hm = Matrix.Translation((0, h / 2 + .002, -LR)) @ Matrix.Rotation(math.radians(-26), 4, 'X')
m.lathe([(0, .0012), (LR * .95, .0012), (LR, .002), (LR * 1.02, -.001), (0, -.001)], 'd2d6da', 'Metal', matrix=Hm @ Matrix.Translation((0, 0, LR)),
        seg=16, exact=True)
m.torus(.012, .0025, 'd2d6da', 'Metal', matrix=Hm @ Matrix.Translation((0, .003, 2 * LR - .008)), seg=10, rs=3, exact=True)
m.box((.012, .002, .02), 'd2d6da', 'Metal', matrix=Hm @ Matrix.Translation((0, .003, 2 * LR - .025)), bevel=0)
weather(m, grime=.25, bleach=.1, dust=.15, rust=.2, rustscale=24, seed=64)

# -- VAL's lost parts: same hazard-yellow paint, dark steel and cream as the robot on the deck, but battered from the heap
HAZ, STEELD, AMBER = 'e9b93a', '4a4f57', 'f2a33a'
def hazard(m, centre, w, h, n, axis_rot=(0, 0, 0)):
    """A yellow/black chevron strip on a plate (in the XY plane, facing +Z, then rotated)."""
    Mx = Matrix.Translation(centre) @ Euler([math.radians(a) for a in axis_rot], 'YXZ').to_matrix().to_4x4()
    m.box((w, h, .003), HAZ, 'Paint', matrix=Mx, bevel=0)
    for k in range(n):
        x = -w / 2 + (k + .5) * w / n
        m.prism([(x - .25 * w / n, -h / 2), (x + .25 * w / n, -h / 2), (x + .25 * w / n + h * .6, h / 2), (x - .25 * w / n + h * .6, h / 2)], .0035, INK, 'Paint',
                matrix=Mx @ Matrix.Translation((-h * .3, 0, .0005)))


m = M('RobotHead', aodist=.3)
m.box((.27, .19, .23), CREAM, 'Plastic', pos=(0, -.01, 0), bevel=.05, seg=3)
m.box((.25, .024, .21), STEELD, 'Metal', pos=(0, -.11, 0), bevel=.01)
m.lathe([(0, -.165), (.036, -.165), (.04, -.158), (.04, -.15), (.034, -.144), (.038, -.138), (.038, -.128), (0, -.128)], STEELD, 'Metal', seg=12, exact=True)
for k, c in enumerate((CORAL, MUSTARD, SKY)):
    m.tube([(-.012 + k * .012, -.16, 0), (-.02 + k * .02, -.17, .01 * k), (-.03 + k * .03, -.168, .02)], .003, c, 'Rubber', seg=4, exact=True)
m.box((.24, .14, .02), INK, 'Metal', pos=(0, .0, .113), bevel=.018, seg=2)
m.box((.215, .115, .02), '0d1a14', 'Screen', pos=(0, .0, .118), bevel=.01)
m.box((.04, .022, .004), '8fe0b0', 'Emit', pos=(-.05, .01, .129), bevel=.002)
m.box((.04, .006, .004), '2a4a38', 'Screen', pos=(.05, .01, .129), bevel=0)
for (a_, b_) in (((.03, .045), (.07, -.0)), ((.07, -.0), (.06, -.04)), ((.07, .0), (.1, .02))):
    m.beam((a_[0], a_[1], .13), (b_[0], b_[1], .13), .0012, 'a8c4b8', 'Glass', seg=3)
for s in (-1, 1):
    m.cyl(.055, .02, STEELD, 'Metal', pos=(s * .14, -.01, 0), rot=(0, 0, 90), seg=14, bevel=.004)
    m.cyl(.038, .022, HAZ, 'Paint', pos=(s * .143, -.01, 0), rot=(0, 0, 90), seg=12)
    m.cyl(.012, .006, AMBER, 'Emit' if s < 0 else 'Plastic', pos=(s * .155, -.01, 0), rot=(0, 0, 90), seg=8)
    for k in range(4):
        a = TAU * k / 4 + .785
        screw(m, (s * .15, -.01 + .045 * math.cos(a), .045 * math.sin(a)), '+x' if s > 0 else '-x', r=.0045, slot=False)
m.beam((.07, .085, -.02), (.1, .16, -.03), .006, STEEL, 'Metal', seg=6)
m.beam((.1, .16, -.03), (.12, .18, .0), .005, STEEL, 'Metal', seg=6)
orb(m, .016, CORAL, 'Plastic', pos=(.12, .185, .0), seg=10, rings=5)
hazard(m, (0, .087, -.06), .2, .03, 6, axis_rot=(-90, 0, 0))
dent(m, (-.1, .08, .08), .07, .02)
weather(m, grime=.35, bleach=.15, dust=.3, rust=.25, rustscale=12, rustmats=('Metal', 'Paint'), seed=65)

m = M('RobotArm', aodist=.3)
orb(m, .055, STEELD, 'Metal', pos=(0, .23, 0), seg=12, rings=6)
m.cyl(.058, .028, HAZ, 'Paint', pos=(0, .19, 0), seg=14, bevel=.006)
for k, c in enumerate((CORAL, MUSTARD, '3a6ad0', INK)):
    a = TAU * k / 4
    m.tube([(.02 * math.cos(a), .27, .02 * math.sin(a)), (.03 * math.cos(a), .29, .03 * math.sin(a)), (.04 * math.cos(a + .3), .285, .04 * math.sin(a + .3))],
           .0035, c, 'Rubber', seg=4, exact=True)
m.cyl(.028, .3, STEEL, 'Metal', pos=(0, .03, 0), seg=12)
m.box((.056, .17, .05), HAZ, 'Paint', pos=(0, .07, .005), bevel=.014)
hazard(m, (0, .03, .031), .045, .07, 3, axis_rot=(0, 0, 90))
m.beam((-.035, .16, -.02), (-.035, -.08, -.02), .008, CHROME, 'Metal', seg=8)
m.cyl(.013, .1, '5a5f66', 'Metal', pos=(-.035, .1, -.02), seg=8)
prof = [(.026, -.2)] + [(.034 if k % 2 else .027, -.19 + k * .012) for k in range(9)] + [(.026, -.07)]
m.lathe(prof, '2a2b30', 'Rubber', seg=10, exact=True)
m.cyl(.036, .03, HAZ, 'Paint', pos=(0, -.215, 0), seg=12, bevel=.005)
m.cyl(.025, .03, STEELD, 'Metal', pos=(0, -.24, 0), seg=10)
for s in (-1, 1):
    f0 = Vector((s * .018, -.25, 0))
    f1 = f0 + Vector((s * .022, -.035, 0))
    f2 = f1 + Vector((-s * .022, -.035, 0))
    m.tube([f0, f1, f2], [.011, .009, .007], CORAL, 'Plastic', seg=6, curve=2, exact=True)
    orb(m, .009, STEELD, 'Metal', pos=tuple(f1), seg=6, rings=3)
weather(m, grime=.35, bleach=.15, dust=.3, rust=.25, rustscale=12, rustmats=('Metal', 'Paint'), seed=66)

m = M('RobotTread', aodist=.3)
Lh, Rr = .19, .043
path = []
for k in range(26):
    t = k / 26
    per = 2 * (2 * Lh) + 2 * math.pi * Rr
    d = t * per
    if d < 2 * Lh:
        path.append((Vector((-Lh + d, Rr, 0)), 0.0))
    elif d < 2 * Lh + math.pi * Rr:
        a = (d - 2 * Lh) / Rr
        path.append((Vector((Lh + Rr * math.sin(a), Rr * math.cos(a), 0)), -a))
    elif d < 4 * Lh + math.pi * Rr:
        path.append((Vector((Lh - (d - 2 * Lh - math.pi * Rr), -Rr, 0)), -math.pi))
    else:
        a = (d - 4 * Lh - math.pi * Rr) / Rr
        path.append((Vector((-Lh - Rr * math.sin(a), -Rr * math.cos(a), 0)), -math.pi - a))
for q, a in path:
    Mx = Matrix.Translation(q) @ Matrix.Rotation(a, 4, 'Z')
    frustum(m, (.032, .01, .13), (.75, .95), '2b2a30', 'Rubber', matrix=Mx @ Matrix.Translation((0, .005, 0)))
    m.box((.028, .004, .1), '3a3940', 'Rubber', matrix=Mx @ Matrix.Translation((0, -.002, 0)), bevel=0)
for x in (-Lh, 0, Lh):
    m.cyl(.045, .11, STEELD, 'Metal', pos=(x, 0, 0), rot=(90, 0, 0), seg=14, bevel=.006)
    for s in (-1, 1):
        m.cyl(.028, .01, HAZ, 'Paint', pos=(x, 0, s * .058), rot=(90, 0, 0), seg=10)
        bolt(m, (x, 0, s * .063), '+z' if s > 0 else '-z', r=.009, color='9a9a92')
m.prism(gear(10, .05, .04), .02, STEEL, 'Metal', pos=(Lh, 0, .0))
m.box((2 * Lh, .03, .1), STEELD, 'Metal', pos=(0, 0, 0), bevel=.008)
m.tube([(0, .02, -.05), (.05, .07, -.07), (.1, .06, -.08)], .006, '3a6ad0', 'Rubber', seg=4, exact=True, curve=2)
weather(m, grime=.45, bleach=.1, dust=.35, rust=.3, rustscale=12, rustmats=('Metal', 'Paint'), stain=.2, staincol='3a2e22', seed=67)

m = M('RobotCore', aodist=.3)
m.box((.24, .22, .22), HAZ, 'Paint', pos=(0, 0, 0), bevel=.03, seg=2, sub=1)
m.box((.245, .02, .225), STEELD, 'Metal', pos=(0, -.1, 0), bevel=.008)
m.box((.243, .008, .223), INK, 'Metal', pos=(0, .095, 0), bevel=.003)
m.box((.17, .11, .02), INK, 'Metal', pos=(0, .0, .113), bevel=.01, seg=2)
m.box((.15, .09, .02), '1b1c22', 'Screen', pos=(0, .0, .118), bevel=.005)
for k, c in enumerate(('8fe0b0', AMBER, ETH)):
    m.cyl(.008, .006, c, 'Emit' if k != 1 else 'Plastic', pos=(-.045 + k * .028, .025, .129), rot=(90, 0, 0), seg=8)
vents(m, 4, (.05, .004, .003), .01, (.04, -.02, .129), axis=(0, 1, 0), color=STEELD, mat='Metal')
hazard(m, (0, -.075, .1115), .22, .016, 7)
for s in (-1, 1):
    m.cyl(.04, .016, STEELD, 'Metal', pos=(s * .124, .04, 0), rot=(0, 0, 90), seg=12, bevel=.004)
    m.cyl(.026, .02, INK, 'Metal', pos=(s * .128, .04, 0), rot=(0, 0, 90), seg=10)
    screw(m, (s * .1, .08, .111), '+z', r=.005)
    screw(m, (s * .1, -.08, .111), '+z', r=.005)
m.box((.15, .13, .04), STEELD, 'Metal', pos=(0, 0, -.125), bevel=.012, seg=2)
m.box((.1, .035, .012), '201a40', 'Glass', pos=(0, .02, -.146), bevel=.004)
for k in range(3):
    m.box((.022, .024, .006), 'a89bff' if k < 2 else '3a3466', 'Emit', pos=(-.03 + k * .03, .02, -.151), bevel=.002)
m.prism([(0, .014), (.009, 0), (0, -.014), (-.009, 0)], .003, 'a89bff', 'Emit', pos=(0, -.03, -.146))
m.cyl(.035, .02, STEELD, 'Metal', pos=(0, .12, 0), seg=14, bevel=.004)
for k, c in enumerate((CORAL, MUSTARD)):
    m.tube([(.13, .04 + k * .01, .01), (.138, .06 + k * .01, .03), (.14, .03, .05)], .004, c, 'Rubber', seg=4, exact=True)
dent(m, (.12, -.06, .1), .06, .015)
weather(m, grime=.35, bleach=.15, dust=.3, rust=.25, rustscale=12, rustmats=('Metal', 'Paint'), seed=68)

# Locked containers: in the heap, opened with the cutter
# -- locked crate: planked sides over a dark core, steel corner brackets and banding with rivets, a brass padlock on a hasp, rope handles, a glowing ETH mark
m = M('LockedCrate', folder='Props', aodist=.8)
S = .9
m.box((S - .02, S - .02, S - .02), '2a1e14', 'Wood', bevel=.01)
pw = S / 5
for k in range(5):
    t = -S / 2 + pw * (k + .5)
    for f in (-1, 1):
        m.plank((S, pw - .008, .03), R.choice(['a5794a', '9a6e40', 'b08450']), pos=(0, t, f * (S / 2 - .006)))
        m.plank((.03, pw - .008, S - .03), R.choice(['a5794a', '9a6e40', 'b08450']), pos=(f * (S / 2 - .006), t, 0))
        m.plank((S - .03, .03, pw - .008), R.choice(['a5794a', '9a6e40', 'b08450']), pos=(0, f * (S / 2 - .006), t))
st = '4a4f57'
for sx in (-1, 1):
    for sy in (-1, 1):
        for sz in (-1, 1):
            c = Vector((sx, sy, sz)) * (S / 2 + .004)
            m.box((.14, .14, .012), st, 'Metal', pos=tuple(c - Vector((sx * .066, sy * .066, 0))), bevel=.004)
            m.box((.012, .14, .14), st, 'Metal', pos=tuple(c - Vector((0, sy * .066, sz * .066))), bevel=.004)
            m.box((.14, .012, .14), st, 'Metal', pos=tuple(c - Vector((sx * .066, 0, sz * .066))), bevel=.004)
for y in (-.22, .22):
    for f in (-1, 1):
        m.box((S - .26, .05, .008), '5a5f66', 'Metal', pos=(0, y, f * (S / 2 + .01)), bevel=.002)
        m.box((.008, .05, S - .26), '5a5f66', 'Metal', pos=(f * (S / 2 + .01), y, 0), bevel=.002)
        for x in (-.25, .25):
            rivet(m, (x, y, f * (S / 2 + .014)), '+z' if f > 0 else '-z', r=.008, color='7a7f86')
m.box((.07, .12, .012), st, 'Metal', pos=(0, .37, S / 2 + .012), bevel=.003)
m.box((.06, .08, .03), st, 'Metal', pos=(0, .29, S / 2 + .02), bevel=.004)
m.torus(.034, .008, CHROME, 'Metal', pos=(0, .27, S / 2 + .045), rot=(90, 0, 0), arc=.5, seg=10, rs=5, exact=True)
m.box((.1, .085, .035), BRASS, 'Metal', pos=(0, .21, S / 2 + .045), bevel=.012, seg=2)
m.box((.008, .022, .004), '2a1e14', 'Metal', pos=(0, .2, S / 2 + .064), bevel=0)
for f in (-1, 1):
    m.tube([(f * (S / 2 + .01), .1, -.12), (f * (S / 2 + .035), .06, -.1), (f * (S / 2 + .04), .02, 0), (f * (S / 2 + .035), .06, .1), (f * (S / 2 + .01), .1, .12)],
           .016, 'b08a52', 'Cloth', seg=8, exact=True, curve=2)
    for z in (-.12, .12):
        m.box((.02, .06, .06), st, 'Metal', pos=(f * (S / 2 + .012), .1, z), bevel=.006)
m.prism([(0, .07), (.045, 0), (0, -.07), (-.045, 0)], .01, 'a89bff', 'Emit', pos=(.27, -.1, S / 2 + .012))
m.prism([(0, .085), (.055, 0), (0, -.085), (-.055, 0)], .006, '3a3466', 'Metal', pos=(.27, -.1, S / 2 + .008))
decal(m, 'NO. 0x7E', .06, 'e8dcc0', pos=(-.16, -.1, S / 2 + .0095), rot=(0, 180, 0))
weather(m, grime=.4, bleach=.25, dust=.3, rust=.45, rustscale=7, stain=.2, staincol='3a2a1a', seed=69)

# -- safe: inset door with gold pinstripes and a brass maker's plate, knurled dial with ticks, three-spoke handle, barrel hinges, keyhole, feet; dented and rusting
m = M('Safe', folder='Props', aodist=.8)
sg = '3d5a4f'
m.box((.88, .96, .82), sg, 'Paint', pos=(0, .02, -.035), bevel=.05, seg=2, sub=1)
m.box((.74, .82, .03), '2a3d35', 'Metal', pos=(0, .03, .385), bevel=.01)
m.box((.72, .8, .04), sg, 'Paint', pos=(0, .03, .4), bevel=.018, seg=2)
for (a_, b_) in (((-.32, -.33), (.32, -.33)), ((-.32, .39), (.32, .39)), ((-.32, -.33), (-.32, .39)), ((.32, -.33), (.32, .39))):
    strip(m, (a_[0], a_[1], .4205), (b_[0], b_[1], .4205), .008, GOLD, 'Paint', up=(0, 0, 1))
m.box((.24, .07, .006), BRASS, 'Metal', pos=(0, -.24, .423), bevel=.003)
decal(m, 'STRONGHOLD', .03, '3a2a14', pos=(0, -.24, .4265), rot=(0, 180, 0))
dc_ = (.05, .14, .42)
m.lathe([(.1, 0), (.1, .012), (.085, .03), (0, .034)], 'c9ccd0', 'Metal', pos=dc_, rot=(90, 0, 0), seg=24, exact=True)
m.prism(gear(20, .1, .094), .02, 'b8bcc2', 'Metal', pos=(.05, .14, .432))
m.cyl(.035, .03, '9a9ea4', 'Metal', pos=(.05, .14, .47), rot=(90, 0, 0), seg=14)
for i in range(24):
    a = math.radians(i * 15)
    L_ = .018 if i % 6 == 0 else .01
    m.box((.003, L_, .003), INK, 'Paint', pos=(.05 + .07 * math.cos(a), .14 + .07 * math.sin(a), .4545), rot=(0, 0, math.degrees(a) + 90), bevel=0)
m.prism([(-.008, 0), (.008, 0), (0, -.016)], .006, BRICK, 'Paint', pos=(.05, .26, .424))
hb = Vector((.05, -.08, .44))
m.cyl(.03, .04, 'c9ccd0', 'Metal', pos=tuple(hb), rot=(90, 0, 0), seg=14)
for k in range(3):
    a = math.radians(90 + k * 120 + 20)
    tip = hb + Vector((math.cos(a), math.sin(a), 0)) * .12 + Vector((0, 0, .02))
    m.beam(hb + Vector((0, 0, .01)), tip, .011, 'c9ccd0', 'Metal', seg=8)
    orb(m, .022, 'c9ccd0', 'Metal', pos=tuple(tip), seg=10, rings=5)
m.prism(circle(10, .02, 1, 1.2), .004, BRASS, 'Metal', pos=(-.2, .14, .422))
m.box((.006, .02, .002), '111111', 'Metal', pos=(-.2, .136, .4245), bevel=0)
for y in (-.25, .3):
    m.cyl(.035, .16, 'c9ccd0', 'Metal', pos=(-.37, y, .42), seg=14, bevel=.006)
    orb(m, .02, 'c9ccd0', 'Metal', pos=(-.37, y + .09, .42), seg=8, rings=4)
for x in (-.36, .36):
    for z in (-.36, .29):
        m.box((.1, .04, .1), '2a2b2f', 'Metal', pos=(x, -.48, z), bevel=.012)
dent(m, (.44, .3, .2), .16, .03)
dent(m, (-.2, .5, .1), .12, .02)
weather(m, grime=.4, bleach=.2, dust=.3, rust=.45, rustmats=('Paint', 'Metal'), rustscale=6, rustlow=.25, seed=70)

for m_ in Model.all:
    recentre(m_)
    print(f"TRIS {m_.name} {tris(m_)}")
finish_all(os.path.join(os.path.dirname(__file__), 'trash.blend'),
           os.path.join(os.path.dirname(__file__), '..', 'ref', 'trash_sheet.png'))
