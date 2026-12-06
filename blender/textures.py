"""Procedural textures: grime/wear detail, noise, the packed-junk ground and particle sprites.
Run with: uv run --with pillow --with numpy --with scipy python blender/textures.py"""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(ROOT, 'game/Assets/Textures/')
os.makedirs(T, exist_ok=True)
rg = np.random.default_rng(11)
G = lambda a, s: gaussian_filter(a, s, mode='wrap')


def norm(a, lo=0., hi=1.):
    a = (a - a.min()) / (a.max() - a.min() + 1e-9)
    return lo + a * (hi - lo)


def fbm(n, scales, p=.6, seed=0):
    r = np.random.default_rng(seed)
    o = 0
    for i, s in enumerate(scales):
        o = o + p ** i * norm(G(r.standard_normal((n, n)), s), -1, 1)
    return norm(o)


def save(chans, name):
    a = np.stack([np.clip(c, 0, 1) for c in chans], -1)
    Image.fromarray((a * 255).astype(np.uint8), 'RGBA' if a.shape[-1] == 4 else 'RGB').save(T + name + '.png')
    print('TEX', name)


# ---- grime: r soft grime, g scratches, b stains/rust blotches, a wood grain -----------------------------------------
N = 512
grime = fbm(N, (48, 20, 8, 3, 1.2), .62, 1)
grime = .5 + (grime - .5) * 1.4
sc = Image.new('L', (N * 3, N * 3), 0)
d = ImageDraw.Draw(sc)
for i in range(420):
    x, y = rg.uniform(N, 2 * N), rg.uniform(N, 2 * N)
    a = rg.normal(.3, .5)
    L = rg.uniform(6, 60)
    w = 1 if rg.random() < .8 else 2
    pts = [(x, y)]
    for k in range(4):
        a += rg.normal(0, .12)
        x += math.cos(a) * L / 4
        y += math.sin(a) * L / 4
        pts.append((x, y))
    for ox in (-N, 0, N):
        for oy in (-N, 0, N):
            d.line([(p[0] + ox, p[1] + oy) for p in pts], fill=int(rg.uniform(90, 255)), width=w)
scr = np.asarray(sc.crop((N, N, 2 * N, 2 * N)), np.float32) / 255
scr = np.maximum(scr * .9, G(scr, 1.2) * 1.4)
blot = fbm(N, (30, 14, 6, 2), .55, 7)
blot = np.clip((blot - .45) * 2.2, 0, 1) * (.6 + .4 * fbm(N, (3, 1), .5, 8))
yy, xx = np.mgrid[0:N, 0:N]
warp = norm(G(rg.standard_normal((N, N)), (40, 4)), -1, 1)
grain = .5 + .25 * np.sin(xx / N * 2 * math.pi * 23 + warp * 5) + .25 * norm(G(rg.standard_normal((N, N)), (40, .7)), -1, 1)
save([grime, scr, blot, norm(grain)], 'Grime')

# ---- noise: four independent tileable fbm channels (sky, water, sparkles) --------------------------------------
M = 256
save([fbm(M, (24, 12, 6, 3), .6, 21), fbm(M, (16, 8, 4, 2), .6, 22), fbm(M, (6, 3, 1.5), .6, 23), fbm(M, (40, 20, 10, 5), .55, 24)], 'Noise')

# ---- junk: packed rubbish seen from above, colourful scraps with height in alpha ------------------------------------
J = 1024
pal = [(.55, .53, .5), (.45, .38, .3), (.62, .58, .52), (.72, .4, .25), (.3, .45, .5), (.68, .55, .3), (.4, .4, .45),
       (.25, .23, .22), (.75, .7, .6), (.5, .3, .35), (.35, .5, .35), (.6, .6, .65)]
img = Image.new('RGB', (J * 3, J * 3), (60, 55, 52))
hgt = Image.new('L', (J * 3, J * 3), 30)
di, dh = ImageDraw.Draw(img), ImageDraw.Draw(hgt)
for i in range(2600):
    cx, cy = rg.uniform(J, 2 * J), rg.uniform(J, 2 * J)
    s = rg.uniform(6, 34) * (1 if rg.random() < .85 else 2)
    c = pal[rg.integers(len(pal))]
    v = rg.uniform(.7, 1.1)
    col = tuple(int(255 * min(1, k * v)) for k in c)
    a0 = rg.uniform(0, 6.28)
    kind = rg.random()
    hv = int(80 + i / 2600 * 160)
    for ox in (-J, 0, J):
        for oy in (-J, 0, J):
            x, y = cx + ox, cy + oy
            if kind < .55:  # flat shard
                pts = [(x + math.cos(a0 + k * 1.6 + rg.normal(0, .25)) * s * rg.uniform(.5, 1), y + math.sin(a0 + k * 1.6) * s * rg.uniform(.5, 1)) for k in range(4)]
                di.polygon(pts, fill=col)
                dh.polygon(pts, fill=hv)
            elif kind < .8:  # can / round lid
                di.ellipse([x - s * .5, y - s * .5, x + s * .5, y + s * .5], fill=col, outline=tuple(int(k * .6) for k in col))
                dh.ellipse([x - s * .5, y - s * .5, x + s * .5, y + s * .5], fill=hv)
            else:  # stick / pipe
                e = (x + math.cos(a0) * s * 1.6, y + math.sin(a0) * s * 1.6)
                di.line([(x, y), e], fill=col, width=max(2, int(s * .25)))
                dh.line([(x, y), e], fill=hv, width=max(2, int(s * .25)))
img = img.crop((J, J, 2 * J, 2 * J))
hgt = hgt.crop((J, J, 2 * J, 2 * J))
rgb = np.asarray(img, np.float32) / 255
h = np.asarray(hgt, np.float32) / 255
# shade by height so the gaps read as dark holes
sh = np.clip(.35 + h * .9, 0, 1.15)
rgb = rgb * sh[..., None] * (.85 + .3 * fbm(J, (60, 20, 6), .5, 31))[..., None]
save([rgb[..., 0], rgb[..., 1], rgb[..., 2], G(h, 1)], 'Junk')


# ---- particle sprites -----------------------------------------------------------------------------------------
def sprite(fn, name, n=128):
    yy, xx = np.mgrid[0:n, 0:n]
    u, v = (xx + .5) / n * 2 - 1, (yy + .5) / n * 2 - 1
    r = np.sqrt(u * u + v * v)
    a = np.clip(fn(u, v, r, np.arctan2(v, u)), 0, 1)
    save([np.ones_like(a), np.ones_like(a), np.ones_like(a), a], name)


sprite(lambda u, v, r, t: (1 - np.clip((r - .82) / .12, 0, 1)), 'P_Disc', 64)
puff = fbm(128, (10, 5, 2), .6, 41)
sprite(lambda u, v, r, t: np.clip(1 - r, 0, 1) ** 1.5 * (.55 + puff * .9), 'P_Puff')
sprite(lambda u, v, r, t: np.clip(1 - r, 0, 1) ** 2.2, 'P_Soft', 64)
sprite(lambda u, v, r, t: np.clip(1 - r * (1.3 + 3.5 * np.abs(np.sin(t * 2))), 0, 1) ** 1.4 + np.clip(1 - r * 4, 0, 1), 'P_Star', 64)
sprite(lambda u, v, r, t: np.clip(1 - np.abs(v) * 7, 0, 1) * np.clip(1 - np.abs(u), 0, 1) ** .5, 'P_Spark', 64)
fl = fbm(128, (8, 4, 2), .6, 43)
sprite(lambda u, v, r, t: np.clip(1 - np.sqrt(u * u * 2.2 + (v - .15) ** 2 * (0.7 + (v > .1) * 1.5)), 0, 1) ** 1.2 * (.6 + fl * .8), 'P_Flame')
# a little shard of scrap that tumbles
sprite(lambda u, v, r, t: ((np.abs(u) + np.abs(v) * 1.6) < .8).astype(float), 'P_Shard', 32)
