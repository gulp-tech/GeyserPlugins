#!/usr/bin/env python3
"""Create V4 from the provided ranks-pack.zip; needs Pillow and build_rank_pack_v3.py.

python3 build_rank_pack_v4.py ranks-pack.zip CleanScoreboard-ranks-v4.mcpack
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

CELL, WIDTH, HEIGHT, Y = 64, 62, 7, 29
# Native-resolution 4-5x5 Cyrillic: do not antialias or resize after drawing.
FONT = {
 'А':['0110','1001','1111','1001','1001'], 'Б':['1111','1000','1110','1001','1110'],
 'В':['1110','1001','1110','1001','1110'], 'Г':['1111','1000','1000','1000','1000'],
 'Д':['0111','0101','0101','1111','1001'], 'Е':['1111','1000','1110','1000','1111'],
 'Ё':['1001','1111','1110','1000','1111'], 'Ж':['10101','10101','01110','10101','10101'],
 'З':['1110','0001','0110','0001','1110'], 'И':['1001','1011','1011','1101','1001'],
 'К':['1001','1010','1100','1010','1001'], 'Л':['0111','0101','0101','0101','1001'],
 'М':['10001','11011','10101','10001','10001'], 'Н':['1001','1001','1111','1001','1001'],
 'О':['0110','1001','1001','1001','0110'], 'П':['1111','1001','1001','1001','1001'],
 'Р':['1110','1001','1110','1000','1000'], 'С':['0111','1000','1000','1000','0111'],
 'Т':['1111','0110','0110','0110','0110'], 'У':['1001','1001','0111','0001','1110'],
 'Ф':['01110','10101','11111','10101','01110'], 'Х':['1001','0110','0110','0110','1001'],
 'Ы':['10001','10001','11101','10101','11101'], 'Ь':['1000','1000','1110','1001','1110'],
 'Ю':['10011','10101','11101','10101','10011'],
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
    for y in range(1, 6):
        candidates = []
        for x in range(13, 60):
            r, g, b, a = pixels[x, y]
            if a > 180 and max(r, g, b)-min(r, g, b)>20 and min(r, g, b)<=160:
                candidates.append((r,g,b))
        if not candidates:
            candidates = [pixels[x,y][:3] for x in range(13,60)
                          if pixels[x,y][3]>180 and max(pixels[x,y][:3])<160]
        base = tuple(int(median([c[k] for c in candidates])) if candidates else 70 for k in range(3))
        color = tuple(int(v*0.48) for v in base) + (255,)
        for x in range(11,61):
            pixels[x,y] = color
    width = sum(len(FONT[ch][0]) for ch in name) + len(name)-1
    if width > 50:
        raise ValueError(f'Rank does not fit: {name}')
    x0 = 11 + (50-width)//2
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
        manifest['header']['version']=[1,0,16]
        for module in manifest['modules']:
            if module.get('type')=='resources':module['version']=[1,0,16]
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
