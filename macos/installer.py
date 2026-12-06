# /// script
# requires-python = ">=3.10"
# dependencies = ["dmgbuild==1.6.7", "Pillow>=11,<13"]
# ///
"""Build the Finder installer window from the same artwork as the game menus."""

import argparse
import plistlib
import tempfile
from pathlib import Path

import dmgbuild
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
WINDOW = (680, 430)
GAME_ICON = (184, 271)
FOLDER_ICON = (496, 271)
SCALE = 2
LANCZOS = Image.Resampling.LANCZOS


def scaled(pair):
    return tuple(value * SCALE for value in pair)


def background(directory):
    # The game's menu look: near-black violet, a faint grid, Bungee title, lavender arrow.
    width, height = scaled(WINDOW)
    canvas = Image.new("RGBA", (width, height), (14, 12, 20, 255))
    draw = ImageDraw.Draw(canvas)
    for y in range(height):
        k = y / height
        draw.line(((0, y), (width, y)), fill=(int(14 + 22 * k), int(12 + 10 * k), int(20 + 36 * k), 255))
    grid = Image.new("RGBA", (width, height))
    lines = ImageDraw.Draw(grid)
    for x in range(0, width, 32 * SCALE):
        lines.line(((x, 0), (x, height)), fill=(255, 255, 255, 9), width=SCALE)
    for y in range(0, height, 32 * SCALE):
        lines.line(((0, y), (width, y)), fill=(255, 255, 255, 9), width=SCALE)
    canvas.alpha_composite(grid)
    draw = ImageDraw.Draw(canvas)
    title = ImageFont.truetype(str(ROOT / "game/Assets/Fonts/Bungee-Regular.ttf"), 44 * SCALE)
    body = ImageFont.truetype(str(ROOT / "game/Assets/Fonts/ChakraPetch-SemiBold.ttf"), 19 * SCALE)
    draw.text(scaled((340, 70)), "LOST ETHEREUM", font=title, anchor="mm", fill=(236, 232, 246))
    draw.text(scaled((340, 122)), "Drag the game into Applications", font=body, anchor="mm", fill=(160, 152, 186))
    for x, y in (GAME_ICON, FOLDER_ICON):
        draw.rounded_rectangle((*scaled((x - 84, y - 70)), *scaled((x + 84, y + 78))), radius=10 * SCALE,
                               fill=(32, 29, 46, 255), outline=(66, 60, 92, 255), width=SCALE)
    y = GAME_ICON[1]
    for x, radius in ((292, 3), (304, 4), (318, 5)):
        draw.ellipse((*scaled((x - radius, y - radius)), *scaled((x + radius, y + radius))), fill=(98, 84, 214))
    draw.polygon([scaled((334, y - 18)), scaled((362, y)), scaled((334, y + 18))], fill=(146, 132, 255))

    image = canvas.convert("RGB")
    base = directory / "lost.png"
    image.resize(WINDOW, LANCZOS).save(base, dpi=(72, 72))
    image.save(directory / "lost@2x.png", dpi=(144, 144))
    return base


def build(app, output):
    with (app / "Contents/Info.plist").open("rb") as file:
        icon = plistlib.load(file)["CFBundleIconFile"]
    with tempfile.TemporaryDirectory() as temporary:
        settings = {
            "format": "UDZO",
            "filesystem": "HFS+",
            "files": [str(app)],
            "symlinks": {"Applications": "/Applications"},
            "icon": str(app / "Contents/Resources" / icon),
            "icon_locations": {app.name: GAME_ICON, "Applications": FOLDER_ICON},
            "window_rect": ((180, 120), WINDOW),
            "background": str(background(Path(temporary))),
            "default_view": "icon-view",
            "icon_size": 96,
            "text_size": 14,
            "show_toolbar": False,
            "show_sidebar": False,
        }
        dmgbuild.build_dmg(str(output), "Lost Ethereum", settings=settings)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.app.resolve(), args.output.resolve())
