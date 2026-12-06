"""The menu kit: riveted steel plates, buttons, icon wells, CRT glass, worn hazard tape and the focus glow.

Everything is drawn here so the pieces stay crisp and consistent. Plates are 9-sliced in UI Toolkit
(-unity-slice-*), the tread, scanlines and hazard tape tile with background-repeat.
Run with: uv run --with pillow --with numpy --with scipy python blender/uikit.py
"""
import os, math
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'game/Assets/UI/Art/')
rg = np.random.default_rng(7)

INK = (14, 12, 20)
VIO = (51, 40, 127)
VIO2 = (85, 70, 201)
VIO3 = (146, 132, 255)
AMB = (255, 184, 64)


def hexa(c, a=255):
    return (*c, a)


def blur(a, r, wrap=False):
    """Gaussian blur of a float array, normalised to 0..1; wrap keeps it tiling."""
    b = gaussian_filter(np.asarray(a, np.float32), r, mode='wrap' if wrap else 'reflect')
    return (b - b.min()) / (np.ptp(b) + 1e-9)


def fbm(h, w, scales, wrap=False, seed=0):
    r = np.random.default_rng(seed)
    o = np.zeros((h, w), np.float32)
    for i, s in enumerate(scales):
        o += .6 ** i * (blur(r.standard_normal((h, w)), s, wrap) - .5)
    return (o - o.min()) / (np.ptp(o) + 1e-9)


def lerp(a, b, t):
    return a + (b - a) * t


def rgba(img):
    return np.asarray(img.convert('RGBA'), np.float32) / 255


def save(a, name):
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'RGBA').save(OUT + name + '.png')
    print('UI', name, a.shape[1], 'x', a.shape[0])


def scratches(h, w, n, seed, length=(6, 40), alpha=(.15, .5)):
    """Light hairline scratches, as a float mask."""
    r = np.random.default_rng(seed)
    im = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y = r.uniform(0, w), r.uniform(0, h)
        ang = r.normal(-.35, .5)
        L = r.uniform(*length)
        d.line([(x, y), (x + math.cos(ang) * L, y + math.sin(ang) * L)], fill=int(255 * r.uniform(*alpha)), width=1)
    return np.asarray(im, np.float32) / 255


def chipped(mask, depth, seed, amount=.5):
    """Bite irregular chips out of the outer `depth` pixels of a mask (a 0..1 float array)."""
    h, w = mask.shape
    n = fbm(h, w, (3, 1.2), seed=seed)
    yy, xx = np.mgrid[0:h, 0:w]
    edge = np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy]).astype(np.float32)
    bite = (n > 1 - amount * .45) & (edge < depth)
    return np.where(bite, 0, mask)


def rivet(a, cx, cy, r, base=(120, 112, 160)):
    """A domed rivet with a highlight up-left and a shadow down-right, drawn into a float RGBA array."""
    h, w, _ = a.shape
    yy, xx = np.mgrid[0:h, 0:w]
    dx, dy = xx - cx, yy - cy
    d = np.sqrt(dx * dx + dy * dy)
    sh = np.clip(1 - np.sqrt((dx - 1.5) ** 2 + (dy - 2) ** 2) / (r + 2.5), 0, 1) ** 1.5 * .7
    a[..., :3] *= (1 - sh)[..., None]
    a[..., 3] = np.maximum(a[..., 3], sh)
    m = np.clip(r + .5 - d, 0, 1)
    lit = np.clip(1 - np.sqrt((dx + r * .35) ** 2 + (dy + r * .35) ** 2) / (r * 1.1), 0, 1)
    c = np.array(base, np.float32) / 255
    col = c[None, None, :] * (.55 + .8 * lit[..., None]) + .35 * (lit[..., None] ** 6)
    a[..., :3] = lerp(a[..., :3], col, m[..., None])
    a[..., 3] = np.maximum(a[..., 3], m)


def bevel_frame(w, h, rim, face_top, face_bot, hi, lo, chamfer=0):
    """A plate: dark outline, lit top/left bevel, shadowed bottom/right, vertical gradient face."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a = np.zeros((h, w, 4), np.float32)
    t = (yy / (h - 1))[..., None]
    a[..., :3] = lerp(np.array(face_top) / 255, np.array(face_bot) / 255, t)
    a[..., 3] = 1
    edge = np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy])
    # chamfered corners
    if chamfer:
        cm = np.minimum.reduce([xx + yy, (w - 1 - xx) + yy, xx + (h - 1 - yy), (w - 1 - xx) + (h - 1 - yy)])
        a[..., 3] *= np.clip(cm - chamfer + 1, 0, 1)
        edge = np.minimum(edge, (cm - chamfer) / 1.4142)
    top = (yy <= xx) & (yy <= (h - 1 - yy)) | (xx < yy) & (xx <= (w - 1 - xx)) & (xx <= (h - 1 - yy))
    band = (edge >= 1) & (edge < rim + 1)
    a[..., :3] = np.where((band & top)[..., None], lerp(a[..., :3], np.array(hi) / 255, .7), a[..., :3])
    a[..., :3] = np.where((band & ~top)[..., None], lerp(a[..., :3], np.array(lo) / 255, .8), a[..., :3])
    a[..., :3] = np.where((edge < 1)[..., None], np.array(INK) / 255, a[..., :3])
    return a, edge


# ---- the big riveted plate behind every menu box ---------------------------------------------------------------------
def plate():
    W = H = 384
    S = 56  # slice
    a, edge = bevel_frame(W, H, 3, (46, 37, 92), (30, 25, 62), (100, 86, 196), (12, 10, 22), chamfer=16)
    # the frame band: brushed violet steel with scratches; the field inside is darker and quiet (it gets stretched)
    n = fbm(H, W, (24, 6, 1.5), seed=1)
    brush = blur(rg.standard_normal((H, W)), .6)
    brush = blur(np.repeat(rg.standard_normal((H, 1)), W, 1) + .3 * rg.standard_normal((H, W)), .8)
    sc = scratches(H, W, 260, 3)
    frame = (edge >= 4) & (edge < 36)
    shade = (.86 + .18 * n + .07 * (brush - .5))[..., None]
    a[..., :3] = np.where(frame[..., None], a[..., :3] * shade + .22 * sc[..., None], a[..., :3])
    # rusty grime gathers in the frame, mostly low down
    rust = (fbm(H, W, (5, 2, .8), seed=13) * (.7 + .5 * (np.mgrid[0:H, 0:W][0] / H))) > .78
    a[..., :3] = np.where((rust & frame)[..., None], lerp(a[..., :3], np.array((150, 84, 40)) / 255, .55), a[..., :3])
    # inner groove: dark line then a highlight, so the field looks inset
    g1 = (edge >= 36) & (edge < 38.5)
    g2 = (edge >= 38.5) & (edge < 40)
    a[..., :3] = np.where(g1[..., None], np.array((10, 8, 18)) / 255, a[..., :3])
    a[..., :3] = np.where(g2[..., None], np.array((78, 64, 170)) / 255, a[..., :3])
    field = edge >= 40
    yy = np.mgrid[0:H, 0:W][0].astype(np.float32)
    fcol = lerp(np.array((27, 22, 50)) / 255, np.array((18, 15, 33)) / 255, (yy / H)[..., None])
    soft = fbm(H, W, (40,), seed=9)[..., None]
    a[..., :3] = np.where(field[..., None], fcol * (.94 + .1 * soft), a[..., :3])
    # inner shadow under the groove
    sh = np.clip(1 - (edge - 40) / 14, 0, 1) * field
    a[..., :3] *= (1 - .45 * sh)[..., None]
    # paint chips on the outer rim show bare steel
    chips = (fbm(H, W, (2.5, 1), seed=5) > .8) & (edge >= 1) & (edge < 9) & (a[..., 3] > .5)
    a[..., :3] = np.where(chips[..., None], np.array((150, 146, 172)) / 255, a[..., :3])
    for cx, cy in ((22, 22), (W - 23, 22), (22, H - 23), (W - 23, H - 23)):
        rivet(a, cx, cy, 7, (150, 140, 200))
    save(a, 'plate')
    return S


# ---- buttons: a raised violet plate (and a hot one for the main action, a red one for danger) -----------------------
def button(name, top, bot, hi):
    W, H = 192, 72
    a, edge = bevel_frame(W, H, 1, top, bot, hi, (8, 6, 14), chamfer=6)
    # 3px drop on the bottom edge
    yy, xx = np.mgrid[0:H, 0:W]
    a[..., :3] = np.where(((yy > H - 5) & (edge >= 1))[..., None], a[..., :3] * .55, a[..., :3])
    brush = blur(np.repeat(rg.standard_normal((H, 1)), W, 1) + .4 * rg.standard_normal((H, W)), .7)
    sc = scratches(H, W, 30, 11, (4, 18), (.08, .25))
    inner = edge >= 2
    a[..., :3] = np.where(inner[..., None], a[..., :3] * (.95 + .08 * brush[..., None]) + .12 * sc[..., None], a[..., :3])
    chips = (fbm(H, W, (1.6, .8), seed=len(name)) > .83) & (edge >= 1) & (edge < 4)
    a[..., :3] = np.where(chips[..., None], np.array((150, 146, 172)) / 255, a[..., :3])
    save(a, name)


# ---- a recessed well for icons --------------------------------------------------------------------------------------
def well():
    W = H = 64
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    a = np.zeros((H, W, 4), np.float32)
    a[..., :3] = np.array((11, 9, 19)) / 255
    a[..., 3] = 1
    edge = np.minimum.reduce([xx, yy, W - 1 - xx, H - 1 - yy])
    cm = np.minimum.reduce([xx + yy, (W - 1 - xx) + yy, xx + (H - 1 - yy), (W - 1 - xx) + (H - 1 - yy)])
    a[..., 3] *= np.clip(cm - 6 + 1, 0, 1)
    # inner shadow from the top and left, a lit lip on the bottom
    sh = np.clip(1 - yy / 10, 0, 1) * .8 + np.clip(1 - xx / 8, 0, 1) * .4
    a[..., :3] *= (1 - np.clip(sh, 0, .85))[..., None]
    lip = (yy >= H - 2) & (edge < 2)
    a[..., :3] = np.where(lip[..., None], np.array((70, 58, 140)) / 255, a[..., :3])
    a[..., :3] = np.where(((edge < 1) & ~lip)[..., None], np.array((5, 4, 9)) / 255, a[..., :3])
    save(a, 'well')


# ---- the CRT glass inset: a bezel with screws, dark glass with a violet bloom at the edges ---------------------------
def crt():
    W = H = 256
    a, edge = bevel_frame(W, H, 2, (34, 28, 64), (24, 20, 46), (80, 68, 160), (8, 6, 14), chamfer=10)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    glass = edge >= 16
    gcol = np.array((12, 10, 26)) / 255
    bloom = np.clip(1 - (edge - 16) / 22, 0, 1) * glass
    col = gcol + bloom[..., None] * (np.array((70, 56, 170)) / 255) * .45
    a[..., :3] = np.where(glass[..., None], col, a[..., :3])
    rim = (edge >= 14) & (edge < 16)
    a[..., :3] = np.where(rim[..., None], np.array((6, 5, 12)) / 255, a[..., :3])
    lip = (edge >= 16) & (edge < 17) & (yy < H / 2)
    a[..., :3] = np.where(lip[..., None], np.array((110, 96, 220)) / 255, a[..., :3])
    for cx, cy in ((8, 8), (W - 9, 8), (8, H - 9), (W - 9, H - 9)):
        rivet(a, cx, cy, 3, (90, 84, 130))
    save(a, 'crt')


def scan():
    a = np.zeros((4, 4, 4), np.float32)
    a[0, :, 3] = .10
    a[1, :, 3] = .04
    save(a, 'scan')


# ---- worn hazard tape, tiling sideways ------------------------------------------------------------------------------
def hazard():
    W, H = 256, 32
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    p = 64
    s = ((xx + yy) % p) < p / 2
    amber = np.array(AMB) / 255
    dark = np.array((22, 18, 30)) / 255
    a = np.zeros((H, W, 4), np.float32)
    a[..., :3] = np.where(s[..., None], amber, dark)
    a[..., 3] = 1
    # soften the stripe edges a touch
    wear = fbm(H, W, (6, 2, .8), wrap=True, seed=21)
    grime = fbm(H, W, (10, 3), wrap=True, seed=22)
    chips = (wear > .74) & s
    a[..., :3] = np.where(chips[..., None], np.array((60, 50, 54)) / 255, a[..., :3])
    a[..., :3] *= (.78 + .3 * grime)[..., None]
    # darker edges top and bottom, like the tape is bent over a lip
    a[..., :3] *= (1 - .45 * np.clip(1 - np.minimum(yy, H - 1 - yy) / 4, 0, 1))[..., None]
    save(a, 'hazard')


# ---- diamond tread, a faint tiling texture for big panels ----------------------------------------------------------
def tread():
    W = H = 48
    a = np.zeros((H, W, 4), np.float32)
    im = Image.new('L', (W * 4, H * 4), 0)
    d = ImageDraw.Draw(im)
    for cx, cy, ang in ((W, H, 45), (W * 3, H * 3, 45), (W * 3, H, -45), (W, H * 3, -45)):
        L, T = W * .9, W * .18
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        pts = [(-L / 2, -T / 2), (L / 2, -T / 2), (L / 2, T / 2), (-L / 2, T / 2)]
        d.polygon([(cx + x * c - y * s, cy + x * s + y * c) for x, y in pts], fill=255)
    m = np.asarray(im.resize((W, H), Image.LANCZOS), np.float32) / 255
    sh = np.roll(np.roll(m, 1, 0), 1, 1)
    hi = np.roll(np.roll(m, -1, 0), -1, 1)
    a[..., :3] = np.array((150, 140, 230)) / 255
    a[..., 3] = np.clip(m * .10 + (hi - m).clip(0) * .0 + (m - sh).clip(0) * .22, 0, 1)
    a[..., :3] = np.where(((m - hi) > .2)[..., None], np.array((0, 0, 0)), a[..., :3])
    a[..., 3] = np.where((m - hi) > .2, .35, a[..., 3])
    save(a, 'tread')


# ---- the amber glow that sits behind the focus ring -----------------------------------------------------------------
def glow():
    W = H = 96
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    edge = np.minimum.reduce([xx, yy, W - 1 - xx, H - 1 - yy])
    r = 14
    d = np.abs(edge - r)
    a = np.zeros((H, W, 4), np.float32)
    a[..., :3] = np.array(AMB) / 255
    a[..., 3] = np.exp(-(d / 5.5) ** 2) * .55 * (edge < r + 3) + (edge >= r) * 0
    a[..., 3] = np.where(edge > r, np.exp(-((edge - r) / 3) ** 2) * .55, a[..., 3])
    save(a, 'glow')


# ---- a soft white radial glow, tinted in the stylesheet (the shop's selection halo and its upgrade art) ------------
def soft():
    n = 256
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    r = np.hypot(xx - n / 2 + .5, yy - n / 2 + .5) / (n / 2)
    a = np.ones((n, n, 4), np.float32)
    a[..., 3] = np.clip(1 - r, 0, 1) ** 2.2
    save(a, 'soft')


# ---- a stamped steel tag for each seed-word slot, two rivets and a few scuffs (9-sliced, 18 px) -----------------
def tag(name='tag', top=(196, 186, 196), bot=(150, 140, 156)):
    w, h = 96, 48
    a, edge = bevel_frame(w, h, 2, top, bot, (236, 228, 232), (92, 82, 104), chamfer=6)
    a[..., :3] *= (1 + (fbm(h, w, (3, 9), seed=7) - .5) * .12)[..., None]
    s = scratches(h, w, 10, 11, (4, 16), (.08, .22))
    a[..., :3] = lerp(a[..., :3], np.ones(3), s[..., None] * .5)
    for cx in (8, w - 9):
        rivet(a, cx, h / 2 - .5, 2.6, (170, 160, 176))
    save(a, name)


# ---- HUD glass: dark smoked glass, a thin bevelled rim and tiny corner rivets --------------------------------------
def glass(name, rim_top, rim_bot):
    W = H = 96
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    a = np.zeros((H, W, 4), np.float32)
    edge = np.minimum.reduce([xx, yy, W - 1 - xx, H - 1 - yy])
    cm = np.minimum.reduce([xx + yy, (W - 1 - xx) + yy, xx + (H - 1 - yy), (W - 1 - xx) + (H - 1 - yy)])
    inside = np.clip(cm - 7 + 1, 0, 1)
    t = (yy / (H - 1))[..., None]
    a[..., :3] = lerp(np.array((22, 18, 38)) / 255, np.array((12, 10, 20)) / 255, t)
    a[..., 3] = .86 * inside
    rim = lerp(np.array(rim_top) / 255, np.array(rim_bot) / 255, t)
    edge2 = np.minimum(edge, (cm - 7) / 1.4142)
    r1 = (edge2 >= 1) & (edge2 < 3)
    a[..., :3] = np.where(r1[..., None], rim, a[..., :3])
    a[..., 3] = np.where(r1, inside, a[..., 3])
    r0 = edge2 < 1
    a[..., :3] = np.where(r0[..., None], np.array((6, 5, 10)) / 255, a[..., :3])
    a[..., 3] = np.where(r0, inside * .9, a[..., 3])
    hl = (edge2 >= 3) & (edge2 < 4) & (yy < 8)
    a[..., :3] = np.where(hl[..., None], np.array((255, 255, 255)) * .25 / 255 + a[..., :3], a[..., :3])
    for cx, cy in ((9, 9), (W - 10, 9), (9, H - 10), (W - 10, H - 10)):
        rivet(a, cx, cy, 2.2, (140, 130, 190))
    save(a, name)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    plate()
    button('btn', (54, 44, 104), (38, 31, 76), (104, 90, 210))
    button('btn_go', (112, 96, 232), (78, 64, 190), (170, 160, 255))
    button('btn_red', (128, 40, 48), (92, 26, 34), (200, 90, 96))
    well()
    crt()
    scan()
    hazard()
    tread()
    glow()
    soft()
    tag()
    tag('tag_gold', (255, 214, 120), (214, 150, 52))
    glass('glass', (120, 106, 230), (60, 48, 140))
    glass('glass_gold', (255, 214, 110), (190, 120, 30))
    glass('glass_amber', (255, 196, 90), (210, 130, 40))
