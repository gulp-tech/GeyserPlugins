#!/usr/bin/env python3
"""Validate output pixels and package contents; this does not render Bedrock UI."""
import io
import json
from pathlib import Path
import sys
import zipfile
from PIL import Image
from build_rank_pack_v3 import NAMES, FONT, CELL, Y

source, result = map(Path, sys.argv[1:3])
with zipfile.ZipFile(source) as outer:
    source_pack = outer.read('CleanScoreboard.mcpack')
with zipfile.ZipFile(io.BytesIO(source_pack)) as old, zipfile.ZipFile(result) as new:
    assert new.testzip() is None
    assert set(old.namelist()) == set(new.namelist())
    for name in old.namelist():
        if name not in {'manifest.json', 'font/glyph_E2.png'}:
            assert old.read(name) == new.read(name), name
    a, b = map(json.loads, (old.read('manifest.json'), new.read('manifest.json')))
    assert a['header']['uuid'] == b['header']['uuid'] and b['header']['version'] == [1, 0, 15]
    assert a['modules'][0]['uuid'] == b['modules'][0]['uuid'] and b['modules'][0]['version'] == [1, 0, 15]
    atlas = Image.open(io.BytesIO(new.read('font/glyph_E2.png'))).convert('RGBA')
    assert atlas.size == (1024,1024)
    assert Y-CELL//2 == 13-32//2  # same offset from the cell centre as V2, not a game-render guarantee
    for index in range(256):
        x, y = index % 16 * CELL, index // 16 * CELL
        tile = atlas.crop((x,y,x+CELL,y+CELL))
        bounds = tile.getchannel('A').getbbox()
        if not 1 <= index <= 15:
            assert bounds is None, (index,bounds)
            continue
        assert bounds and bounds[0] >= 0 and bounds[2] <= 50 and Y <= bounds[1] < bounds[3] <= Y+7, (index,bounds)
        name = NAMES[index-1]
        width=sum(len(FONT[ch][0]) for ch in name)+len(name)-1
        x0=10+(38-width)//2
        for ch in name:
            for row,line in enumerate(FONT[ch]):
                for col,bit in enumerate(line):
                    if bit=='1': assert tile.getpixel((x0+col,Y+1+row)) == (255,255,255,255), (name,ch,row,col)
            x0+=len(FONT[ch][0])+1
print('PASS: V3 pack, 15 cell bounds, exact unblurred text pixels and preserved files; no in-game test')
