"""Compose a vertical MP4 from a supplied raster chart and explicit focus regions."""

import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont, ImageOps


WIDTH, HEIGHT, FPS = 1080, 1920, 30
FRAME = (52, 484, 1028, 1372)
PLOT_SIZE = (944, 856)
BG, INK, TEAL, MUTED = '#101c27', '#f3faf9', '#63dfbf', '#a8c1c7'
FULL = (0, 0, 1, 1)


def load_spec(path):
    spec = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(spec, dict):
        raise ValueError('The JSON root must be an object.')
    for key in ('title', 'summary'):
        if not isinstance(spec.get(key), str) or not spec[key].strip():
            raise ValueError(f'{key} must be a non-empty string.')
    duration = spec.get('duration', 10)
    if type(duration) not in (float, int) or not 8 <= duration <= 12:
        raise ValueError('duration must be a number between 8 and 12.')
    spec['duration'] = duration
    regions = spec.get('regions')
    if not isinstance(regions, list) or len(regions) not in (2, 3):
        raise ValueError('Provide two or three regions in playback order.')
    for region in regions:
        if not isinstance(region, dict):
            raise ValueError('Each region must be an object.')
        box = region.get('box')
        if (not isinstance(box, list) or len(box) != 4
                or any(type(value) not in (int, float) or not 0 <= value <= 1 for value in box)
                or box[2] - box[0] < .04 or box[3] - box[1] < .04):
            raise ValueError('Each box needs normalized x0, y0, x1, y1 with width and height at least 0.04.')
        if not isinstance(region.get('label'), str) or not region['label'].strip():
            raise ValueError('Each region needs a non-empty label.')
    return spec


def load_image(path, mode):
    with Image.open(path) as original:
        source = ImageOps.exif_transpose(original).convert('RGBA')
    if mode == 'RGBA':
        return source
    backing = Image.new('RGBA', source.size, 'white')
    return Image.alpha_composite(backing, source).convert('RGB')


def fit_lines(draw, text, font_path, max_size, width, line_limit):
    # Split whitespace-delimited languages by word and CJK runs by glyph.
    tokens = []
    for word in text.split():
        if tokens:
            tokens.append(' ')
        plain = ''
        for char in word:
            if '\u2e80' <= char <= '\uffef':
                if plain:
                    tokens.append(plain)
                    plain = ''
                tokens.append(char)
            else:
                plain += char
        if plain:
            tokens.append(plain)
    for size in range(max_size, 31, -2):
        font = ImageFont.truetype(font_path, size) if font_path else ImageFont.load_default(size)
        lines, current = [], ''
        for token in tokens:
            if draw.textlength(current + token, font=font) > width and current.strip():
                lines.append(current.rstrip())
                current = ''
            current += token if current else token.lstrip()
        lines.append(current.rstrip())
        if len(lines) <= line_limit and all(draw.textlength(line, font=font) <= width for line in lines):
            return font, lines
    raise ValueError(f'Text is too long for a phone-sized caption: {text!r}')


def camera_path(chart, regions):
    width, height = chart.size
    pane_w, pane_h = PLOT_SIZE
    overview_scale = min(pane_w / width, pane_h / height)
    poses = []
    for x0, y0, x1, y1 in (FULL, *(region['box'] for region in regions), FULL):
        scale = min(pane_w / ((x1 - x0) * width), pane_h / ((y1 - y0) * height))
        if (x0, y0, x1, y1) != FULL:
            scale = min(max(overview_scale, .87 * scale), 3.2 * overview_scale)
        poses.append(((x0 + x1) * width / 2, (y0 + y1) * height / 2, scale))
    return poses


def timeline(seconds, duration, count):
    # Opening / focus beats / closing. Each incoming beat eases in over half a second.
    if seconds < 1.7:
        return 0, 1.0
    beat = (duration - 3.15) / count
    index = min(count + 1, 1 + int((seconds - 1.7) / beat))
    local = min(1.0, (seconds - 1.7 - (index - 1) * beat) / .52)
    return index, local * local * (3 - 2 * local)


def render(chart, spec, intro, output, poster, font_path):
    poses = camera_path(chart, spec['regions'])
    labels = ['Full view', *(item['label'] for item in spec['regions']), 'Full view']
    plate = Image.new('RGB', (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(plate)
    draw.text((54, 62), 'FIGURE REEL', font=ImageFont.load_default(31), fill=TEAL)
    draw.line((54, 126, 1026, 126), fill='#354a55', width=2)
    title_width = 710 if intro is not None else 970
    title_font, title = fit_lines(draw, spec['title'], font_path, 92, title_width, 2)
    summary_font, summary = fit_lines(draw, spec['summary'], font_path, 53, 968, 3)
    for row, line in enumerate(title):
        draw.text((52, 178 + row * 105), line, font=title_font, fill=INK, anchor='lt')
    draw.rounded_rectangle((52, 1535, 1028, 1816), radius=30, fill='#1a2a37')
    for row, line in enumerate(summary):
        draw.text((87, 1600 + row * 66), line, font=summary_font, fill=INK, anchor='lt')
    label_fonts = [fit_lines(draw, label, font_path, 54, 970, 1)[0] for label in labels]
    if intro is not None:
        intro.thumbnail((244, 244), Image.Resampling.LANCZOS)
    num_frames = round(spec['duration'] * FPS)

    def frame(number):
        index, blend = timeline(number / FPS, num_frames / FPS, len(spec['regions']))
        cx, cy, scale = [a + (b - a) * blend for a, b in zip(poses[max(0, index - 1)], poses[index])]
        pane_w, pane_h = PLOT_SIZE
        pane = chart.transform(PLOT_SIZE, Image.Transform.AFFINE,
                               (1 / scale, 0, cx - pane_w / (2 * scale),
                                0, 1 / scale, cy - pane_h / (2 * scale)),
                               resample=Image.Resampling.BICUBIC, fillcolor='white')
        canvas = plate.copy()
        draw = ImageDraw.Draw(canvas)
        focus = index not in (0, len(labels) - 1)
        draw.rounded_rectangle(FRAME, radius=12, fill=TEAL if focus else '#425f6b')
        canvas.paste(pane, (68, 500))
        if intro is not None and index == 0:
            canvas.paste(intro, (1028 - intro.width, 163 + (244 - intro.height) // 2), intro)
        draw.text((54, 1408), labels[index], font=label_fonts[index], fill=TEAL if focus else MUTED, anchor='lt')
        for step in range(len(labels)):
            start = 54 + round(step * 972 / len(labels))
            end = 54 + round((step + 1) * 972 / len(labels)) - 11
            draw.rounded_rectangle((start, 1866, end, 1874), radius=4,
                                   fill=TEAL if step <= index else '#354a55')
        return canvas

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        encoded = Path(temporary) / 'render.mp4'
        cmd = [imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'error', '-f', 'rawvideo',
               '-pix_fmt', 'rgb24', '-s', f'{WIDTH}x{HEIGHT}', '-r', str(FPS), '-i', '-', '-an',
               '-c:v', 'libx264', '-preset', 'fast', '-crf', '17', '-pix_fmt', 'yuv420p',
               '-movflags', '+faststart', str(encoded)]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as process:
            try:
                for number in range(num_frames):
                    process.stdin.write(frame(number).tobytes())
            finally:
                process.stdin.close()
            if process.wait():
                raise ValueError('FFmpeg failed to encode the video.')
        os.replace(encoded, output)
    if poster:
        poster.parent.mkdir(parents=True, exist_ok=True)
        frame(0).save(poster)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--chart', required=True, type=Path, help='Source PNG or JPEG')
    parser.add_argument('--spec', required=True, type=Path, help='JSON title, summary and focus regions')
    parser.add_argument('--out', required=True, type=Path, help='Destination MP4')
    parser.add_argument('--intro', type=Path, help='Optional independent, transparent illustration PNG')
    parser.add_argument('--poster', type=Path, help='Optional opening frame PNG')
    parser.add_argument('--font', help='TrueType or OpenType font covering the caption language')
    args = parser.parse_args()
    try:
        sources = {path.resolve() for path in (args.chart, args.spec, args.intro) if path}
        outputs = [path.resolve() for path in (args.out, args.poster) if path]
        if sources.intersection(outputs) or len(set(outputs)) != len(outputs):
            raise ValueError('The input and output paths must be distinct.')
        if args.out.suffix.lower() != '.mp4' or (args.poster and args.poster.suffix.lower() != '.png'):
            raise ValueError('Use .mp4 for the video and .png for the poster.')
        intro = load_image(args.intro, 'RGBA') if args.intro else None
        if intro is not None:
            low, high = intro.getchannel('A').getextrema()
            if low == 255 or high == 0:
                raise ValueError('The intro must contain both visible and transparent pixels.')
        render(load_image(args.chart, 'RGB'), load_spec(args.spec), intro, args.out, args.poster, args.font)
    except (ValueError, OSError) as error:
        parser.exit(1, f'Figure Reel: {error}\n')


if __name__ == '__main__':
    main()
