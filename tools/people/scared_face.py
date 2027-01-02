#!/usr/bin/env python3
"""A frightened face that lies over a person's own: eyes wide open and a mouth open to shout. Run from the library root; needs Pillow."""
from PIL import Image, ImageDraw, ImageFilter

S = 4
W = 256
image = Image.new('RGBA', (W * S, W * S), (0, 0, 0, 0))
draw = ImageDraw.Draw(image)


def oval(x, y, rx, ry, color):
    draw.ellipse([(x - rx) * S, (y - ry) * S, (x + rx) * S, (y + ry) * S], fill=color)


for x in (78, 178):
    oval(x, 92, 34, 27, (60, 36, 30, 255))
    oval(x, 93, 30, 23, (238, 232, 224, 255))
    oval(x, 93, 9, 9, (35, 24, 20, 255))
    # brows pulled up in the middle
    inner = x + (26 if x < 128 else -26)
    outer = x - (30 if x < 128 else -30)
    draw.line([(outer * S, 56 * S), (inner * S, 40 * S)], fill=(45, 30, 24, 255), width=9 * S)
oval(128, 188, 34, 44, (150, 72, 66, 255))
oval(128, 189, 28, 38, (40, 10, 10, 255))
draw.rectangle([108 * S, 154 * S, 148 * S, 164 * S], fill=(226, 218, 204, 255))
oval(128, 214, 17, 9, (140, 62, 62, 255))
image.resize((W, W), Image.LANCZOS).filter(ImageFilter.GaussianBlur(.6)).save('base/textures/skin/scared.webp', quality=92, method=6)
