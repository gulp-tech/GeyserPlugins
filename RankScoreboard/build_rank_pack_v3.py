#!/usr/bin/env python3
"""Build readable rank labels from the provided CleanScoreboard inside ranks-pack.zip.

Requires Pillow. Usage: python3 build_rank_pack_v3.py ranks-pack.zip output.mcpack
V3 retains the old codepoints and uses 50x7 badges with hand-drawn 5px letters.
"""
import hashlib
import io
import json
from pathlib import Path
from statistics import median
import sys
import zipfile
from PIL import Image, ImageDraw

SOURCE_HASH = 'fbe39e7da1267107a4f67bf82a981171ffc0621c7ae3d757904a6481caddd838'
NAMES = ['ИГРОК', 'ПУТНИК', 'ВОИН', 'СТРАЖ', 'ПРИЗРАК', 'ФАНТОМ', 'ФЕНИКС', 'ВЛАДЫКА',
         'ЮТУБЕР', 'ТИКТОКЕР', 'СТАЖЁР', 'ХЕЛПЕР', 'МОДЕРАТОР', 'КУРАТОР', 'СОЗДАТЕЛЬ']
# Hand-drawn 3-5x5 Cyrillic. Wider glyphs distinguish И, М, Ж, Ы, Ю and Д.
FONT = {
 'А':['010','101','111','101','101'], 'Б':['111','100','110','101','110'],
 'В':['110','101','110','101','110'], 'Г':['111','100','100','100','100'],
 'Д':['0111','0101','0101','1111','1001'], 'Е':['111','100','110','100','111'],
 'Ё':['101','111','110','100','111'], 'Ж':['10101','01110','00100','01110','10101'],
 'З':['110','001','010','001','110'], 'И':['1001','1011','1011','1101','1001'],
 'К':['101','101','110','101','101'], 'Л':['011','101','101','101','101'],
 'М':['1001','1111','1111','1001','1001'], 'Н':['101','101','111','101','101'],
 'О':['111','101','101','101','111'], 'П':['111','101','101','101','101'],
 'Р':['110','101','110','100','100'], 'С':['011','100','100','100','011'],
 'Т':['111','010','010','010','010'], 'У':['101','101','011','001','110'],
 'Ф':['010','111','111','111','010'], 'Х':['101','101','010','101','101'],
 'Ы':['1001','1001','1101','1011','1101'], 'Ь':['100','100','110','101','110'],
 'Ю':['1011','1110','1110','1110','1011'],
}
CELL, WIDTH, HEIGHT = 64, 50, 7
# Keep the same position relative to the cell centre as V2 (13 - 16 = 29 - 32).
# This is a calibration hypothesis, not a substitute for a Bedrock client test.
Y = 29


def rank_image(old, index, name):
    tile = old.crop((index * 128, 0, (index + 1) * 128, 128))
    alpha = tile.getchannel('A').point(lambda a: 0 if a <= 1 else a)
    tile.putalpha(alpha)
    bounds = alpha.getbbox()
    if not bounds:
        raise ValueError(f'Missing glyph U+{0xE200+index:04X}')
    # Keep the colors, border and icon from the existing transparent artwork.
    image = tile.crop(bounds).resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    pixels = image.load()
    for y in range(1, 6):
        candidates = []
        for x in range(12, 48):
            r, g, b, a = pixels[x, y]
            if a > 180 and max(r, g, b) - min(r, g, b) > 20 and min(r, g, b) <= 160:
                candidates.append((r, g, b))
        if not candidates:
            candidates = [pixels[x, y][:3] for x in range(12, 48)
                          if pixels[x, y][3] > 180 and max(pixels[x, y][:3]) < 160]
        base = tuple(int(median([c[k] for c in candidates])) if candidates else 70 for k in range(3))
        color = tuple(int(v * 0.48) for v in base) + (255,)
        for x in range(10, 48):
            pixels[x, y] = color
    # Draw individual opaque pixels; never interpolate these letters.
    width = sum(len(FONT[ch][0]) for ch in name) + len(name) - 1
    if width > 38:
        raise ValueError(f'Rank does not fit: {name}')
    x0 = 10 + (38 - width) // 2
    draw = ImageDraw.Draw(image)
    for ch in name:
        for y, line in enumerate(FONT[ch]):
            for x, value in enumerate(line):
                if value == '1':
                    draw.point((x0 + x, 1 + y), fill=(255, 255, 255, 255))
        x0 += len(FONT[ch][0]) + 1
    return image


def build(source, output):
    if source.resolve() == output.resolve():
        raise ValueError('Input and output must differ')
    with zipfile.ZipFile(source) as outer:
        raw = outer.read('CleanScoreboard.mcpack')
    if hashlib.sha256(raw).hexdigest() != SOURCE_HASH:
        raise ValueError('Unexpected input pack; refusing to change unknown glyphs')
    with zipfile.ZipFile(io.BytesIO(raw)) as old_pack:
        names = old_pack.namelist()
        if len(names) != len(set(names)):
            raise ValueError('Duplicate paths in input pack')
        old = Image.open(io.BytesIO(old_pack.read('font/glyph_E2.png'))).convert('RGBA')
        if old.size != (2048, 2048):
            raise ValueError('Unexpected glyph atlas size')
        for index in range(256):
            x, y = (index % 16) * 128, (index // 16) * 128
            if index not in range(1, 16) and old.crop((x, y, x + 128, y + 128)).getchannel('A').getbbox():
                raise ValueError(f'Unexpected non-empty glyph U+{0xE200+index:04X}')
        atlas = Image.new('RGBA', (CELL*16, CELL*16))
        for index, name in enumerate(NAMES, 1):
            atlas.paste(rank_image(old, index, name), (index*CELL, Y))
        png = io.BytesIO()
        atlas.save(png, 'PNG', optimize=True)
        manifest = json.loads(old_pack.read('manifest.json'))
        manifest['header']['version'] = [1, 0, 15]
        for module in manifest['modules']:
            if module.get('type') == 'resources':
                module['version'] = [1, 0, 15]
        output.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(output, 'w') as new:
            for entry in old_pack.infolist():
                data = png.getvalue() if entry.filename == 'font/glyph_E2.png' else (
                    (json.dumps(manifest, ensure_ascii=False, indent=2) + '\n').encode() if entry.filename == 'manifest.json' else old_pack.read(entry))
                new.writestr(entry, data)
    print(f'Created {output}, sha256={hashlib.sha256(output.read_bytes()).hexdigest()}')

if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    build(Path(sys.argv[1]), Path(sys.argv[2]))
