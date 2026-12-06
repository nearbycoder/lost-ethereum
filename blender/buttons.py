"""Draws the button pictures (Xbox controller and mouse) that sit inside on-screen text, in Lost Ethereum's dark
industrial style: graphite bodies, a lavender rim and amber highlights. Face buttons keep their familiar colours.
Run:  uv run --with pillow --with resvg-py python blender/buttons.py"""
import io, json, os
from PIL import Image
import resvg_py

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '../game/Assets/UI/')
FONT = os.path.join(HERE, '../game/Assets/Fonts/ChakraPetch-Bold.ttf')
H, PAD, W = 128, 6, 1024
BODY, RIM, HI, AMBER = '#221f33', '#a89bff', '#ffffff', '#ffb840'


def text(x, y, s, size, fill=HI):
    return (f'<text x="{x}" y="{y + size * .36}" font-family="Chakra Petch" font-weight="700" font-size="{size}" '
            f'text-anchor="middle" fill="{fill}">{s}</text>')


def face(ch, c, dark):
    return 100, (f'<circle cx="50" cy="52" r="46" fill="{dark}"/><circle cx="50" cy="48" r="44" fill="{c}"/>'
                 f'<circle cx="50" cy="48" r="44" fill="none" stroke="#000" stroke-opacity=".25" stroke-width="3"/>'
                 f'<path d="M14 38a38 38 0 0 1 72 0c-14-8-58-8-72 0z" fill="#fff" opacity=".25"/>' + text(50, 47, ch, 58))


def bumper(ch):
    d = 'M34 22H112a12 12 0 0 1 12 12V68a12 12 0 0 1-12 12H18A12 12 0 0 1 6 68V52C6 34 17 22 34 22z'
    t = '' if ch[0] == 'L' else ' transform="translate(130 0) scale(-1 1)"'
    return 130, f'<g{t}><path d="{d}" fill="{BODY}" stroke="{RIM}" stroke-width="6"/></g>' + text(65, 51, ch, 42)


def trigger(ch):
    d = 'M52 4H74a16 16 0 0 1 16 16V82a12 12 0 0 1-12 12H22A12 12 0 0 1 10 82V58C10 26 25 4 52 4z'
    t = '' if ch[0] == 'L' else ' transform="translate(100 0) scale(-1 1)"'
    return 100, f'<g{t}><path d="{d}" fill="{BODY}" stroke="{RIM}" stroke-width="6"/></g>' + text(50, 58, ch, 42)


def stick(ch, extra=''):
    return 100, (f'<circle cx="50" cy="50" r="45" fill="{BODY}" stroke="{RIM}" stroke-width="6"/>'
                 f'<circle cx="50" cy="50" r="30" fill="#2e2a45"/>' + text(50, 50, ch, 46) + extra)


ARROWS = ''.join(f'<path d="M50 9l9 10H41z" fill="{AMBER}" transform="rotate({a} 50 50)"/>' for a in (0, 90, 180, 270))
PRESS = f'<path d="M50 21l8-10H42zM50 79l8 10H42z" fill="{AMBER}"/>'


def small(inner):
    return 100, f'<circle cx="50" cy="50" r="44" fill="{BODY}" stroke="{RIM}" stroke-width="6"/>' + inner


def dpad(which):
    arm = 'M36 8h28v28h28v28H64v28H36V64H8V36h28z'
    lit = {'up': 'M39 11h22v25l-11 10-11-10z', 'down': 'M39 89h22V64l-11-10-11 10z',
           'left': 'M11 39v22h25l10-11-10-11z', 'right': 'M89 39v22H64l-10-11 10-11z'}.get(which, '')
    return 100, (f'<path d="{arm}" fill="{BODY}" stroke="{RIM}" stroke-width="6" stroke-linejoin="round"/>' +
                 (f'<path d="{lit}" fill="{AMBER}"/>' if lit else ''))


def mouse(inner):
    return 78, (f'<rect x="8" y="4" width="62" height="92" rx="31" fill="{BODY}" stroke="{RIM}" stroke-width="6"/>' + inner +
                f'<path d="M9 43h60M39 6v37" stroke="{RIM}" stroke-width="4"/>')


B = dict(
    pad_a=face('A', '#4fb33a', '#24631a'), pad_b=face('B', '#e2473a', '#7d1a12'), pad_x=face('X', '#2f86dd', '#124a83'),
    pad_y=face('Y', '#f2b51d', '#8a6203'), pad_lb=bumper('LB'), pad_rb=bumper('RB'), pad_lt=trigger('LT'), pad_rt=trigger('RT'),
    pad_ls=stick('L', ARROWS), pad_rs=stick('R', ARROWS), pad_l3=stick('L', PRESS), pad_r3=stick('R', PRESS),
    pad_dpad=dpad(None), pad_up=dpad('up'), pad_down=dpad('down'), pad_left=dpad('left'), pad_right=dpad('right'),
    pad_view=small(f'<path d="M27 30h30v22H27z" fill="none" stroke="{HI}" stroke-width="6" stroke-linejoin="round"/>'
                   f'<path d="M43 46h30v24H43z" fill="{BODY}" stroke="{HI}" stroke-width="6" stroke-linejoin="round"/>'),
    pad_menu=small(f'<path d="M28 34h44M28 50h44M28 66h44" stroke="{HI}" stroke-width="8" stroke-linecap="round"/>'),
    mouse_l=mouse(f'<path d="M39 8v35H11V35C11 19 23 8 39 8z" fill="{AMBER}"/>'),
    mouse_r=mouse(f'<path d="M39 8v35h28V35C67 19 55 8 39 8z" fill="{AMBER}"/>'),
    mouse_m=mouse(f'<rect x="31" y="14" width="16" height="30" rx="8" fill="{AMBER}"/>'),
    mouse_move=(120, f'<rect x="33" y="10" width="54" height="80" rx="27" fill="{BODY}" stroke="{RIM}" stroke-width="6"/>'
                     f'<path d="M34 44h52M60 12v32" stroke="{RIM}" stroke-width="4"/>'
                     f'<path d="M4 50l16-13v26zM116 50l-16-13v26z" fill="{AMBER}"/>'),
    mouse_wheel=(78, f'<rect x="8" y="4" width="62" height="92" rx="31" fill="{BODY}" stroke="{RIM}" stroke-width="6"/>'
                     f'<rect x="30" y="18" width="18" height="36" rx="9" fill="{AMBER}"/>'),
)

sheet = Image.new('RGBA', (W, W), (0, 0, 0, 0))
x = y = PAD
rects = []
for n, (w, s) in B.items():
    pw = round(w * H / 100)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 100" width="{pw}" height="{H}">{s}</svg>'
    im = Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg, font_files=[FONT])))).convert('RGBA')
    if x + pw + PAD > W:
        x, y = PAD, y + H + PAD * 2
    sheet.paste(im, (x, y))
    rects.append(dict(name=n, x=x, y=W - y - H, w=pw, h=H))
    x += pw + PAD * 2
sheet.save(OUT + 'Buttons.png')
json.dump(dict(rects=rects), open(OUT + 'Buttons.json', 'w'), indent=1)
if os.environ.get('PREVIEW'):
    bg = Image.new('RGBA', sheet.size, (40, 36, 56, 255))
    bg.alpha_composite(sheet)
    bg.crop((0, 0, W, y + H + PAD)).convert('RGB').save(os.environ['PREVIEW'])
print(len(rects), 'buttons')
