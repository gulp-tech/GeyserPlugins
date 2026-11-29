#!/usr/bin/env python3
"""Check build invariants and exact bitmap lettering; not a game renderer."""
import io
import json
from pathlib import Path
import sys
import zipfile
from PIL import Image
from build_rank_pack_v4 import NAMES, FONT, CELL, WIDTH, HEIGHT, Y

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
    assert new_manifest['header']['version']==[1,0,16]
    assert old_manifest['modules'][0]['uuid']==new_manifest['modules'][0]['uuid']
    assert new_manifest['modules'][0]['version']==[1,0,16]
    atlas=Image.open(io.BytesIO(new.read('font/glyph_E2.png'))).convert('RGBA')
    previous=Image.open(io.BytesIO(v3.read('font/glyph_E2.png'))).convert('RGBA')
    assert atlas.size==previous.size==(1024,1024)
    for i in range(256):
        x,y=(i%16)*CELL,(i//16)*CELL
        tile=atlas.crop((x,y,x+CELL,y+CELL)); prev=previous.crop((x,y,x+CELL,y+CELL))
        bounds=tile.getchannel('A').getbbox()
        if not 1<=i<=15:
            assert bounds is None,(i,bounds)
            continue
        assert bounds and bounds[2]<=WIDTH and Y<=bounds[1]<bounds[3]<=Y+HEIGHT,(i,bounds)
        assert prev.getchannel('A').getbbox()[1:4:2]==bounds[1:4:2],(i,bounds)
        assert set(tile.getchannel('A').getdata()).issubset({0,255}),i
        name=NAMES[i-1];width=sum(len(FONT[ch][0]) for ch in name)+len(name)-1
        assert width<=50
        x0=11+(50-width)//2
        for ch in name:
            for row,line in enumerate(FONT[ch]):
                for col,bit in enumerate(line):
                    if bit=='1':assert tile.getpixel((x0+col,Y+1+row))==(255,255,255,255),(name,ch,row,col)
            x0+=len(FONT[ch][0])+1
print('PASS: V4 ZIP, UUID, original assets, V3 vertical bounds, binary alpha and exact text pixels; no Bedrock rendering test')
