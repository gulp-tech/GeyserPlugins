#!/usr/bin/env python3
"""Create V5 from the provided ranks-pack.zip; needs Pillow and build_rank_pack_v3.py.

python3 build_rank_pack_v5.py ranks-pack.zip CleanScoreboard-ranks-v5.mcpack
"""
import hashlib
import io
import json
from pathlib import Path
from statistics import median
import sys
import zipfile
from PIL import Image, ImageDraw
from build_rank_pack_v3 import NAMES, SOURCE_HASH

# One extra art pixel vertically and ten horizontally compared with V4.
# Center relative to the cell as in the screenshot-confirmed V4; client test is still required.
CELL, WIDTH, HEIGHT, Y = 128, 72, 8, 60
# Native-resolution 5x6 Cyrillic: do not antialias or resize after drawing.
FONT = {
    'А': ['01110', '10001', '10001', '11111', '10001', '10001'],
    'Б': ['11111', '10000', '11110', '10001', '10001', '11110'],
    'В': ['11110', '10001', '11110', '10001', '10001', '11110'],
    'Г': ['11111', '10000', '10000', '10000', '10000', '10000'],
    'Д': ['00111', '01001', '01001', '01001', '11111', '10001'],
    'Е': ['11111', '10000', '11110', '10000', '10000', '11111'],
    'Ё': ['10101', '11111', '10000', '11110', '10000', '11111'],
    'Ж': ['10101', '10101', '01110', '00100', '01110', '10101'],
    'З': ['11110', '00001', '00110', '00001', '00001', '11110'],
    'И': ['10001', '10011', '10101', '10101', '11001', '10001'],
    'К': ['10001', '10010', '11100', '10010', '10001', '10001'],
    'Л': ['00111', '01001', '01001', '01001', '01001', '10001'],
    'М': ['10001', '11011', '10101', '10001', '10001', '10001'],
    'Н': ['10001', '10001', '11111', '10001', '10001', '10001'],
    'О': ['01110', '10001', '10001', '10001', '10001', '01110'],
    'П': ['11111', '10001', '10001', '10001', '10001', '10001'],
    'Р': ['11110', '10001', '10001', '11110', '10000', '10000'],
    'С': ['01111', '10000', '10000', '10000', '10000', '01111'],
    'Т': ['11111', '00100', '00100', '00100', '00100', '00100'],
    'У': ['10001', '10001', '01111', '00001', '00010', '11100'],
    'Ф': ['00100', '01110', '10101', '01110', '00100', '00100'],
    'Х': ['10001', '01010', '00100', '00100', '01010', '10001'],
    'Ы': ['10001', '10001', '11101', '10101', '10101', '11101'],
    'Ь': ['10000', '10000', '11110', '10001', '10001', '11110'],
    'Ю': ['10011', '10101', '11101', '10101', '10101', '10011'],
}


def rank_image(old, index, name):
    tile = old.crop((index * 128, 0, (index + 1) * 128, 128))
    alpha = tile.getchannel('A').point(lambda value: 0 if value <= 1 else value)
    tile.putalpha(alpha)
    bounds = alpha.getbbox()
    if not bounds:
        raise ValueError(f'Missing glyph U+{0xE200+index:04X}')
    # No filtered scaling. The old artwork supplies the border, colors and icon.
    tile = tile.crop(bounds).resize((WIDTH, HEIGHT), Image.Resampling.NEAREST)
    tile.putalpha(tile.getchannel('A').point(lambda value: 255 if value >= 128 else 0))
    pixels = tile.load()
    # Remove the blurry original text, replacing it with a darkened rank-colored panel.
    for y in range(1, 7):
        candidates = []
        for x in range(16, 70):
            r, g, b, a = pixels[x, y]
            if a > 180 and max(r, g, b)-min(r, g, b)>20 and min(r, g, b)<=160:
                candidates.append((r,g,b))
        if not candidates:
            candidates = [pixels[x,y][:3] for x in range(16,70)
                          if pixels[x,y][3]>180 and max(pixels[x,y][:3])<160]
        base = tuple(int(median([c[k] for c in candidates])) if candidates else 70 for k in range(3))
        color = tuple(int(v*0.48) for v in base) + (255,)
        for x in range(13,71):
            pixels[x,y] = color
    draw = ImageDraw.Draw(tile)
    # The creator emblem is hand-drawn, so it reads as a crown at this resolution.
    if index == 15:
        for row, line in enumerate(('..G.G.G..','..GGGGG..','...GGG...','..GGGGG..','..G.R.G..','..GGGGG..')):
            for col, pixel in enumerate(line):
                if pixel == 'G': draw.point((4+col,1+row),fill=(255,204,43,255))
                if pixel == 'R': draw.point((4+col,1+row),fill=(255,70,70,255))
    width = sum(len(FONT[ch][0]) for ch in name) + len(name)-1
    if width > 58:
        raise ValueError(f'Rank does not fit: {name}')
    x0 = 13 + (58-width)//2
    draw = ImageDraw.Draw(tile)
    for ch in name:
        for y, line in enumerate(FONT[ch]):
            for x, value in enumerate(line):
                if value == '1':
                    draw.point((x0+x, 1+y), fill=(255,255,255,255))
        x0 += len(FONT[ch][0])+1
    return tile


def build(source, output):
    if source.resolve() == output.resolve():
        raise ValueError('Input and output must differ')
    with zipfile.ZipFile(source) as outer:
        data = outer.read('CleanScoreboard.mcpack')
    if hashlib.sha256(data).hexdigest() != SOURCE_HASH:
        raise ValueError('Unexpected input pack; refusing to change unknown glyphs')
    with zipfile.ZipFile(io.BytesIO(data)) as old_pack:
        names=old_pack.namelist()
        if len(names)!=len(set(names)):
            raise ValueError('Duplicate paths in input pack')
        old=Image.open(io.BytesIO(old_pack.read('font/glyph_E2.png'))).convert('RGBA')
        if old.size!=(2048,2048):
            raise ValueError('Unexpected glyph atlas size')
        for index in range(256):
            x,y=(index%16)*128,(index//16)*128
            if index not in range(1,16) and old.crop((x,y,x+128,y+128)).getchannel('A').getbbox():
                raise ValueError(f'Unexpected non-empty glyph U+{0xE200+index:04X}')
        atlas=Image.new('RGBA',(CELL*16,CELL*16))
        for index,name in enumerate(NAMES,1):
            atlas.paste(rank_image(old,index,name),(index*CELL,Y))
        png=io.BytesIO(); atlas.save(png,'PNG',optimize=True)
        manifest=json.loads(old_pack.read('manifest.json'))
        manifest['header']['version']=[1,0,17]
        for module in manifest['modules']:
            if module.get('type')=='resources':module['version']=[1,0,17]
        output.parent.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(output,'w') as new:
            for entry in old_pack.infolist():
                if entry.filename=='font/glyph_E2.png': item=png.getvalue()
                elif entry.filename=='manifest.json': item=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
                else: item=old_pack.read(entry)
                new.writestr(entry,item)
    print(f'Created {output}, sha256={hashlib.sha256(output.read_bytes()).hexdigest()}')

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit(__doc__)
    build(Path(sys.argv[1]),Path(sys.argv[2]))
