"""The skyline beyond the pit: ship-to-shore cranes over the harbour and floodlight masts on the rim.

blender -b -P blender/skyline.py

These are only ever seen from far away against the dusk, so they are built for silhouette:
open trusses, a long boom, red aviation lights and warm floodlights that bloom.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

reset()

RUST, RUSTD, INK, STEEL = 'c0602f', '8a3f22', '23202a', '5a5866'
LAMP, RED = 'ffd58a', 'ff3b30'


def truss(m, a, b, w, color, r=.22, step=4.0):
    """A square lattice girder from a to b, w wide: four chords and zig-zag lacing on each side."""
    a, b = Vector(a), Vector(b)
    d = b - a
    L = d.length
    f = d.normalized()
    up = Vector((0, 1, 0)) if abs(f.y) < .9 else Vector((1, 0, 0))
    s = f.cross(up).normalized()
    u = s.cross(f).normalized()
    h = w / 2
    corners = [s * h + u * h, -s * h + u * h, -s * h - u * h, s * h - u * h]
    for c in corners:
        m.beam(tuple(a + c), tuple(b + c), r, color, 'Metal', square=True)
    n = max(1, int(L / step))
    for i in range(n):
        p0, p1 = a + d * (i / n), a + d * ((i + 1) / n)
        for k in range(4):
            c0, c1 = corners[k], corners[(k + 1) % 4]
            if i % 2:
                c0, c1 = c1, c0
            m.beam(tuple(p0 + c0), tuple(p1 + c1), r * .6, color, 'Metal', square=True)


# ---- a ship-to-shore container crane, about 60 m tall with a 90 m boom ------------------------------------------------
m = Model('Crane', 'Skyline', ao=.4, aodist=4)
X, Z = 9.0, 8.0          # leg spread
TOP = 38.0               # portal beam height
for sx in (-1, 1):
    for sz in (-1, 1):
        truss(m, (sx * X, 0, sz * Z), (sx * X, TOP, sz * Z), 1.6, RUST)
        m.box((2.6, 1.4, 2.6), INK, 'Metal', pos=(sx * X, .7, sz * Z), bevel=.1)  # bogies
    truss(m, (sx * X, TOP, -Z - 2), (sx * X, TOP, Z + 2), 1.8, RUST)          # sill beams
    truss(m, (sx * X, 14, -Z), (sx * X, 14, Z), 1.0, RUST)
    m.beam((sx * X, 2, -Z), (sx * X, TOP - 2, Z), .35, RUSTD, 'Metal', square=True)  # bracing
for sz in (-1, 1):
    truss(m, (-X, TOP, sz * Z), (X, TOP, sz * Z), 1.8, RUST)
# the boom: out over the water (+z) and back over the land (-z)
for sx in (-1, 1):
    truss(m, (sx * 3.2, TOP + 3, -28), (sx * 3.2, TOP + 3, 62), 2.4, RUST, r=.28, step=5)
for z in range(-28, 63, 10):
    m.beam((-3.2, TOP + 4.2, z), (3.2, TOP + 4.2, z), .3, RUSTD, 'Metal', square=True)
# A-frame tower and its stays
APEX = (0, TOP + 24, 2)
for sx in (-1, 1):
    for sz in (-1, 1):
        m.beam((sx * X * .8, TOP, sz * Z * .8), APEX, .6, RUST, 'Metal', square=True)
for end in ((-3.2, TOP + 4, 62), (3.2, TOP + 4, 62), (-3.2, TOP + 4, 34), (3.2, TOP + 4, 34), (0, TOP + 4, -28)):
    m.beam(APEX, end, .16, STEEL, 'Metal')
# machinery house, cab and trolley
m.box((10, 5, 9), 'd7d2c6', 'Paint', pos=(0, TOP + 7.5, -18), bevel=.15)
m.box((10.2, .5, 9.2), INK, 'Metal', pos=(0, TOP + 10.2, -18), bevel=.1)
m.box((3.2, 2.6, 3.2), 'e8e2d4', 'Paint', pos=(0, TOP + .5, 30), bevel=.1)
m.box((2.4, 1.2, .1), '1d2a3a', 'Glass', pos=(0, TOP + .9, 31.65), bevel=0)
m.box((7.6, 1.8, 4), INK, 'Metal', pos=(0, TOP + 1.6, 40), bevel=.1)
for sx in (-1, 1):
    m.cyl(.05, 18, STEEL, 'Metal', pos=(sx * 1.2, TOP - 8, 40))
m.box((6, 1.2, 2.6), 'd9a43a', 'Paint', pos=(0, TOP - 17.5, 40), bevel=.08)  # spreader
# lights: floodlights under the boom and portal, red aviation lights on the high points
for z in (-20, 0, 20, 45):
    m.box((1.2, .35, .8), LAMP, 'Emit', pos=(0, TOP + 1.1, z), bevel=0)
for p in (APEX, (0, TOP + 5.4, 62), (0, TOP + 5.4, -28), (0, TOP + 10.6, -18)):
    m.ball(.45, RED, 'Emit', pos=(p[0], p[1] + .5, p[2]))

# ---- a floodlight mast for the rim of the pit ---------------------------------------------------------------------------
m = Model('FloodMast', 'Skyline', ao=.4, aodist=2)
m.cyl(.45, 26, STEEL, 'Metal', pos=(0, 13, 0), r2=.28, seg=12)
m.cyl(.9, .6, INK, 'Metal', pos=(0, .3, 0), seg=12, bevel=.05)
m.box((4.4, .25, .9), INK, 'Metal', pos=(0, 26.1, 0), bevel=.04)
m.box((4.4, .2, .2), INK, 'Metal', pos=(0, 25.3, -.4), bevel=0)
for i in range(4):
    x = -1.65 + i * 1.1
    m.box((.9, .7, .35), '2c2a33', 'Metal', pos=(x, 26.8, -.25), rot=(-25, 0, 0), bevel=.04)
    m.box((.72, .52, .05), LAMP, 'Emit', pos=(x, 26.72, -.46), rot=(-25, 0, 0), bevel=0)
m.ball(.25, RED, 'Emit', pos=(0, 27.6, 0))

finish_all(os.path.join(os.path.dirname(__file__), 'skyline.blend'),
           os.path.join(os.path.dirname(__file__), '..', 'ref', 'skyline_sheet.png'))
