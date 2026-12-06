"""Line icons for the interface (white, tinted in the stylesheet) plus a few bits of UI art.
Run with: uv run --with pillow --with numpy --with resvg-py python blender/icons.py"""
import os, io, math
import resvg_py
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IC = os.path.join(ROOT, 'game/Assets/Resources/Icons/')
ART = os.path.join(ROOT, 'game/Assets/UI/Art/')
os.makedirs(IC, exist_ok=True)
os.makedirs(ART, exist_ok=True)
S = 'fill="none" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'
F = 'fill="white"'

I = {
 'target': '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.5" fill="white"/>',
 'key': '<circle cx="7.5" cy="15.5" r="4.5"/><path d="M10.7 12.3 20 3M17 6l3 3M14.5 8.5l2.5 2.5"/>',
 'coin': '<path d="M12 2 20 6.5v11L12 22l-8-4.5v-11z"/><path d="M12 6 8 12l4 2.4 4-2.4zM8 13.4l4 4.6 4-4.6-4 2.4z" fill="white" stroke="none"/>',
 'wallet': '<rect x="3" y="6" width="18" height="14" rx="2"/><path d="M3 10h18M16 15h2"/><path d="M6 6l9-3 1 3"/>',
 'backpack': '<path d="M6 8a6 6 0 0 1 12 0v12H6z"/><path d="M9 8V5a3 3 0 0 1 6 0v3M9 14h6v6H9z"/>',
 'cart': '<path d="M3 4h2.5l2.3 11h10.4L20.5 8H7"/><circle cx="9.5" cy="19" r="1.5"/><circle cx="17" cy="19" r="1.5"/>',
 'flame': '<path d="M12 22c4 0 7-2.8 7-6.8C19 10 14 8 14 3c-3 2-5 5-4.5 8.5C8.5 10.5 8 9 8 8c-2 2-3 4.5-3 7.2C5 19.2 8 22 12 22z"/><path d="M12 22c-1.8 0-3-1.3-3-3 0-2 2-3 3-5 1 2 3 3 3 5 0 1.7-1.2 3-3 3z"/>',
 'hand': '<path d="M8 13V5.5a1.5 1.5 0 0 1 3 0V11M11 10.5V4a1.5 1.5 0 0 1 3 0v7M14 10.5V5.5a1.5 1.5 0 0 1 3 0V13M17 9.5a1.5 1.5 0 0 1 3 0V15a7 7 0 0 1-7 7h-1.5a6 6 0 0 1-4.6-2.2L4 16a1.6 1.6 0 0 1 2.4-2.1L8 15.5"/>',
 't_hands': '<path d="M8 13V5.5a1.5 1.5 0 0 1 3 0V11M11 10.5V4a1.5 1.5 0 0 1 3 0v7M14 10.5V5.5a1.5 1.5 0 0 1 3 0V13M17 9.5a1.5 1.5 0 0 1 3 0V15a7 7 0 0 1-7 7h-1.5a6 6 0 0 1-4.6-2.2L4 16a1.6 1.6 0 0 1 2.4-2.1L8 15.5"/>',
 't_vacuum': '<path d="M3 14h9l4-4h3l2-2M3 14v4h9l4-4"/><path d="M16 10v4M21 8v8"/><circle cx="6" cy="9" r="1"/><circle cx="9" cy="7" r="1"/><circle cx="5" cy="5" r="1"/>',
 't_magnet': '<path d="M6 3v9a6 6 0 0 0 12 0V3h-4v9a2 2 0 0 1-4 0V3z"/><path d="M6 7h4M14 7h4"/>',
 't_torch': '<path d="M4 20l7-7M9 11l4 4 7-7-4-4z"/><path d="M18 2l1 2M22 6l-2-1M21 2l-1.5 1.5"/>',
 't_blackhole': '<circle cx="12" cy="12" r="3.5" fill="white"/><path d="M12 3a9 9 0 0 1 9 9M21 12a9 9 0 0 1-9 9M12 21a9 9 0 0 1-9-9M3 12a9 9 0 0 1 9-9" stroke-dasharray="6 4"/>',
 'stick': '<rect x="7" y="9" width="10" height="13" rx="2"/><path d="M9 9V3h6v6M10.5 5.5h.01M13.5 5.5h.01"/>',
 'crate': '<rect x="3" y="7" width="18" height="13" rx="1"/><path d="M3 11h18M10 11v3h4v-3M5 7l2-4h10l2 4"/>',
 'cat': '<path d="M4 20c0-6 2-9 5-10L8 4l4 3 4-3-1 6c3 1 5 4 5 10z"/><path d="M9.5 14h.01M14.5 14h.01M11 17h2"/>',
 'gear': '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1"/><circle cx="12" cy="12" r="7"/>',
 'trophy': '<path d="M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0z"/><path d="M7 6H4a3 3 0 0 0 3 4M17 6h3a3 3 0 0 1-3 4"/>',
 'lock': '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
 'layers': '<path d="M12 3 2 8l10 5 10-5zM2 13l10 5 10-5M2 18l10 5 10-5"/>',
 'pulse': '<circle cx="12" cy="12" r="2" fill="white"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="10" stroke-dasharray="3 3"/>',
 'grapple': '<path d="M12 3v11M7 9l5 5 5-5M5 13a7 7 0 0 0 14 0"/><circle cx="12" cy="3" r="1.5"/>',
 'drone': '<rect x="9" y="10" width="6" height="4" rx="1"/><path d="M9 11 5 7M15 11l4-4M9 13l-4 4M15 13l4 4"/><path d="M2 7h6M16 7h6M2 17h6M16 17h6"/>',
 'lift': '<rect x="5" y="3" width="14" height="18" rx="1"/><path d="M12 3v18M8.5 9 10 7l1.5 2M12.5 15l1.5 2 1.5-2"/>',
 'word': '<path d="M4 5h16v14H4z"/><path d="M7 9h10M7 12h7M7 15h9"/>',
 'player': '<circle cx="12" cy="7" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
 'tools': '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.5 2.5-2.4-.6-.6-2.4z"/>',
 'search': '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>',
 'factory': '<path d="M3 21V10l5 3V10l5 3V6h5v15zM16 6V3"/>',
 'play': '<path d="M7 4v16l13-8z"/>',
 'new': '<path d="M12 5v14M5 12h14"/>',
 'load': '<path d="M4 4h6l2 3h8v13H4z"/>',
 'info': '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5h.01"/>',
 'exit': '<path d="M15 4h4v16h-4M10 8l-4 4 4 4M6 12h10"/>',
 'home': '<path d="M3 11 12 3l9 8M5 9v12h14V9"/>',
 'book': '<path d="M4 4h6a3 3 0 0 1 3 3v14a2 2 0 0 0-2-2H4zM20 4h-6a3 3 0 0 0-3 3"/><path d="M20 4v15h-7"/>',
 # upgrades
 'carry': '<path d="M6 21h12M8 21l1-12h6l1 12M10 9V6a2 2 0 0 1 4 0v3"/>',
 'walk': '<path d="M4 18h6l2-5 4 1 4 4M7 14l2-6 4 1M14 5.5a1.5 1.5 0 1 0 0-.01"/>',
 'lamp': '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.5V16h8v-2.5A6 6 0 0 0 12 3z"/>',
 'throw': '<path d="M4 20c4-10 10-14 16-15"/><path d="m15 4 5 1-1 5"/><circle cx="6" cy="17" r="2"/>',
 'reach': '<path d="M3 12h18M17 8l4 4-4 4M7 8l-4 4 4 4"/>',
 'springs': '<path d="M6 20h12M8 17h8l-8-3h8l-8-3h8l-8-3h8M12 4v4"/>',
 'muscles': '<path d="M4 14c0-4 3-8 7-8 2 0 3 2 2 3-2 1-3 2-3 4 3-2 9-2 10 2 1 5-4 7-9 7-5 0-7-3-7-8z"/>',
 'jetpack': '<rect x="7" y="4" width="10" height="11" rx="3"/><path d="M9 15l-1 3 1 3M15 15l1 3-1 3M12 4v11"/>',
 'vacuum': '<path d="M3 14h9l4-4h3l2-2M3 14v4h9l4-4"/><path d="M16 10v4M21 8v8"/><circle cx="6" cy="9" r="1"/><circle cx="9" cy="7" r="1"/>',
 'tank': '<rect x="6" y="4" width="12" height="17" rx="3"/><path d="M6 12h12M10 2h4"/>',
 'suction': '<path d="M4 12h6M14 12h6M8 8l-4 4 4 4M16 8l4 4-4 4"/>',
 'turbo': '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
 'nozzle': '<path d="M3 10h8l6-4v12l-6-4H3z"/><path d="M20 9v6"/>',
 'blow': '<path d="M3 8h10a3 3 0 1 0-3-3M3 12h15a3 3 0 1 1-3 3M3 16h7"/>',
 'multi': '<path d="M3 6h12M3 12h12M3 18h12M18 4l3 2-3 2M18 10l3 2-3 2M18 16l3 2-3 2"/>',
 'goldvac': '<path d="M12 2 20 6.5v11L12 22l-8-4.5v-11z"/><path d="M8 12h8M12 8v8"/>',
 'finds': '<path d="M3 5h18l-7 8v6l-4 2v-8z"/>',
 'magnet': '<path d="M6 3v9a6 6 0 0 0 12 0V3h-4v9a2 2 0 0 1-4 0V3z"/><path d="M6 7h4M14 7h4"/>',
 'magcap': '<path d="M6 3v9a6 6 0 0 0 12 0V3h-4v9a2 2 0 0 1-4 0V3z"/><path d="M12 20v3M9 21l-1 2M15 21l1 2"/>',
 'magstr': '<path d="M6 3v9a6 6 0 0 0 12 0V3h-4v9a2 2 0 0 1-4 0V3z"/><path d="M20 15l2 2-2 2M4 15l-2 2 2 2"/>',
 'magrad': '<circle cx="12" cy="12" r="9" stroke-dasharray="3 3"/><path d="M9 7v5a3 3 0 0 0 6 0V7"/>',
 'deep': '<path d="M12 3v15M7 13l5 5 5-5M4 21h16"/>',
 'eddy': '<path d="M12 12m-2 0a2 2 0 1 0 4 0 4 4 0 1 0-8 0 6 6 0 1 0 12 0 8 8 0 1 0-16 0"/>',
 'torch': '<path d="M4 20l7-7M9 11l4 4 7-7-4-4z"/><path d="M18 2l1 2M22 6l-2-1M21 2l-1.5 1.5"/>',
 'torchspd': '<path d="M4 20l7-7M9 11l4 4 7-7-4-4z"/><path d="M15 19h6M17 22h4"/>',
 'blackhole': '<circle cx="12" cy="12" r="3.5" fill="white"/><path d="M12 3a9 9 0 0 1 9 9M21 12a9 9 0 0 1-9 9M12 21a9 9 0 0 1-9-9M3 12a9 9 0 0 1 9-9" stroke-dasharray="6 4"/>',
 'bhsize': '<circle cx="12" cy="12" r="4" fill="white"/><circle cx="12" cy="12" r="9"/><path d="M12 1v3M12 20v3M1 12h3M20 12h3"/>',
 'merge': '<path d="M6 3v6a6 6 0 0 0 6 6 6 6 0 0 0 6-6V3M12 15v6"/><path d="M12 2 9 7h6z" fill="white"/>',
 'eff': '<path d="M12 22c4 0 7-2.8 7-6.8C19 10 14 8 14 3c-3 2-5 5-4.5 8.5C8.5 10.5 8 9 8 8c-2 2-3 4.5-3 7.2C5 19.2 8 22 12 22z"/><path d="M12 13v6M9 16h6"/>',
 'mouth': '<rect x="3" y="7" width="18" height="10" rx="2"/><path d="M7 12h10M3 4h4M17 4h4M3 20h4M17 20h4"/>',
 'streak': '<path d="M3 17l5-5 4 4 9-9"/><path d="M15 7h6v6"/>',
 'gas': '<path d="M5 21V5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v16zM5 11h10M15 8l3 2v7a2 2 0 0 0 4 0V9l-3-3"/>',
 'hopper': '<path d="M3 4h18l-6 8v8h-6v-8z"/>',
 'radio': '<rect x="3" y="8" width="18" height="12" rx="2"/><circle cx="8" cy="14" r="3"/><path d="M14 12h4M14 16h4M7 8l10-5"/>',
 'drones': '<rect x="9" y="10" width="6" height="4" rx="1"/><path d="M9 11 5 7M15 11l4-4M9 13l-4 4M15 13l4 4"/><path d="M2 7h6M16 7h6M2 17h6M16 17h6"/>',
 'dspeed': '<path d="M4 12h10M6 8h8M6 16h8M16 6l5 6-5 6"/>',
 'dcap': '<path d="M4 8h16l-2 12H6z"/><path d="M9 8V5a3 3 0 0 1 6 0v3"/>',
 'dorder': '<path d="M12 2a7 7 0 0 1 7 7c0 5-7 13-7 13S5 14 5 9a7 7 0 0 1 7-7z"/><circle cx="12" cy="9" r="2.5"/>',
 'miner': '<path d="M4 18h16M6 18V11h9l3 7M9 11V7h4v4"/><circle cx="8" cy="20" r="1.5"/><circle cx="16" cy="20" r="1.5"/>',
 'mspeed': '<path d="M12 3v3M12 18v3M3 12h3M18 12h3"/><circle cx="12" cy="12" r="5"/><path d="M12 12l3-2"/>',
 'crack': '<rect x="3" y="7" width="18" height="13" rx="1"/><path d="M12 7l-2 4 3 2-2 4 1 3"/>',
 'valscan': '<rect x="5" y="6" width="14" height="10" rx="2"/><path d="M9 11h.01M15 11h.01M10 20h4M12 16v4M12 2v4"/>',
 'valfetch': '<rect x="5" y="6" width="14" height="10" rx="2"/><path d="M9 11h.01M15 11h.01M3 20h8M8 17l3 3-3 3"/>',
 'prange': '<circle cx="12" cy="12" r="2" fill="white"/><circle cx="12" cy="12" r="7" stroke-dasharray="3 3"/><path d="M21 12h2M1 12h2M12 1v2M12 21v2"/>',
 'slots': '<rect x="3" y="8" width="18" height="8" rx="1"/><path d="M6 11v2M10 11v2M14 11v2M18 11v2"/>',
 'readspd': '<circle cx="12" cy="13" r="8"/><path d="M12 13V9M9 2h6"/>',
 'luck': '<path d="M12 12c-2-4-7-4-7 0s5 4 7 0zM12 12c4-2 4-7 0-7s-4 5 0 7zM12 12c2 4 7 4 7 0s-5-4-7 0zM12 12c-4 2-4 7 0 7s4-5 0-7z"/>',
 'crypt': '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 7.5-2"/><path d="M12 15v2"/>',
 'pulse_': '',
}
I['pulse_'] = I['pulse']
del I['pulse_']


def svg(body, size=128):
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24"><g {S}>{body}</g></svg>'
    return Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=s))))


for n, b in I.items():
    svg(b).save(IC + n + '.png')
print('ICONS', len(I))

# ---- UI art -------------------------------------------------------------------------------------------
# a hexagonal coin with the diamond mark, in gold
s = '''<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24">
<path d="M12 1.5 21.5 7v10L12 22.5 2.5 17V7z" fill="#ffcc54" stroke="#b8862a" stroke-width="1"/>
<path d="M12 4.5 19 8.5v7L12 19.5 5 15.5v-7z" fill="#ffe08a"/>
<path d="M12 6.5 8.6 12l3.4 2 3.4-2zM8.6 13.2l3.4 4.6 3.4-4.6-3.4 2z" fill="#a8741c"/></svg>'''
Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=s)))).save(ART + 'coin.png')
# hazard stripes
W, H = 256, 16
im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
for x in range(-H, W + H, 16):
    d.polygon([(x, H), (x + 8, H), (x + 8 + H, 0), (x + H, 0)], fill=(255, 184, 64, 255))
im.save(ART + 'hazard.png')
# faint blueprint grid for the upgrade tree
G = 512
im = Image.new('RGBA', (G, G), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
for i in range(0, G, 32):
    a = 26 if i % 128 == 0 else 12
    d.line([(i, 0), (i, G)], fill=(146, 132, 255, a))
    d.line([(0, i), (G, i)], fill=(146, 132, 255, a))
im.save(ART + 'grid.png')
print('ART done')
