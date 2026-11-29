#!/usr/bin/env python3
"""Check build invariants and exact bitmap lettering; not a game renderer."""
import io
import json
from pathlib import Path
import sys
import zipfile
from PIL import Image
from build_rank_pack_v5 import NAMES, FONT, CELL, WIDTH, HEIGHT, Y

source, result, prior = map(Path,sys.argv[1:4])
with zipfile.ZipFile(source) as outer:
    source_pack=outer.read('CleanScoreboard.mcpack')
with zipfile.ZipFile(io.BytesIO(source_pack)) as old, zipfile.ZipFile(result) as new, zipfile.ZipFile(prior) as v3:
    assert new.testzip() is None
    assert set(old.namelist())==set(new.namelist())
    for name in old.namelist():
        if name not in {'manifest.json','font/glyph_E2.png'}:
            assert old.read(name)==new.read(name),name
    old_manifest,new_manifest=map(json.loads,(old.read('manifest.json'),new.read('manifest.json')))
    assert old_manifest['header']['uuid']==new_manifest['header']['uuid']
    assert new_manifest['header']['version']==[1,0,17]
    assert old_manifest['modules'][0]['uuid']==new_manifest['modules'][0]['uuid']
    assert new_manifest['modules'][0]['version']==[1,0,17]
    atlas=Image.open(io.BytesIO(new.read('font/glyph_E2.png'))).convert('RGBA')
    previous=Image.open(io.BytesIO(v3.read('font/glyph_E2.png'))).convert('RGBA')
    assert atlas.size==(2048,2048) and previous.size==(1024,1024)
    for i in range(256):
        x,y=(i%16)*CELL,(i//16)*CELL
        tile=atlas.crop((x,y,x+CELL,y+CELL)); prev=previous.crop(((i%16)*64,(i//16)*64,(i%16+1)*64,(i//16+1)*64))
        bounds=tile.getchannel('A').getbbox()
        if not 1<=i<=15:
            assert bounds is None,(i,bounds)
            continue
        assert bounds and bounds[2]<=WIDTH and Y<=bounds[1]<bounds[3]<=Y+HEIGHT,(i,bounds)
        # The V5 tile is 128px, centred one half-pixel above V4's 64px tile;
        # this arithmetic does not substitute for visual validation in Bedrock.
        assert prev.getchannel('A').getbbox() is not None
        assert Y-CELL//2 == 29-64//2-1 and HEIGHT==8
        assert set(tile.getchannel('A').getdata()).issubset({0,255}),i
        name=NAMES[i-1];width=sum(len(FONT[ch][0]) for ch in name)+len(name)-1
        assert width<=58
        x0=13+(58-width)//2
        for ch in name:
            for row,line in enumerate(FONT[ch]):
                for col,bit in enumerate(line):
                    if bit=='1':assert tile.getpixel((x0+col,Y+1+row))==(255,255,255,255),(name,ch,row,col)
            x0+=len(FONT[ch][0])+1
print('PASS: V5 ZIP, UUID, preserved assets, 8px bounds, binary alpha and exact letter pixels; no Bedrock rendering test')
