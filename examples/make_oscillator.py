"""Build the original example source chart from its analytic equation."""

import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    image = Image.new('RGB', (1320, 1060), 'white')
    draw = ImageDraw.Draw(image)
    ink, grid, teal = '#162b3a', '#d7e5e7', '#00846f'
    left, top, right, bottom = 156, 208, 1250, 900
    label = ImageFont.load_default(39)
    small = ImageFont.load_default(32)

    def point(t, value):
        return (left + t / 8 * (right - left), top + (1.15 - value) / 2.3 * (bottom - top))

    draw.text((67, 57), 'Displacement (normalized)', font=ImageFont.load_default(54), fill=ink)
    draw.line((72, 153, 125, 153), fill=teal, width=8)
    draw.text((144, 153), 'Damped response', font=small, fill=ink, anchor='lm')
    for tick in range(9):
        x, _ = point(tick, 0)
        draw.line((x, top, x, bottom), fill=grid, width=2)
        draw.text((x, bottom + 20), str(tick), font=label, fill=ink, anchor='mt')
    for tick in (-1, -.5, 0, .5, 1):
        _, y = point(0, tick)
        draw.line((left, y, right, y), fill='#79929b' if tick == 0 else grid, width=2)
        draw.text((left - 20, y), f'{tick:g}', font=label, fill=ink, anchor='rm')
    draw.line((left, top, left, bottom, right, bottom), fill=ink, width=4)
    response = []
    for sample in range(1201):
        t = 8 * sample / 1200
        response.append(point(t, math.exp(-.42 * t) * math.cos(4.4 * t)))
    draw.line(response, fill=teal, width=8, joint='curve')
    draw.text(((left + right) / 2, 1000), 'Time (s)', font=label, fill=ink, anchor='mm')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    image.save(args.output)


if __name__ == '__main__':
    main()
