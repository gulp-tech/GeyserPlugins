#!/usr/bin/env python3
"""Verify assets and geometry, not a Bedrock rendering test."""
from io import BytesIO
from pathlib import Path
import json
import sys
import zipfile
from PIL import Image
from build_nametag import CELL,WIDTH,HEIGHT,Y,RANKS,edit_ui,make_atlas

src,dst=map(Path,sys.argv[1:])
with zipfile.ZipFile(src) as a,zipfile.ZipFile(dst) as b:
    assert b.testzip() is None and len(b.namelist())==len(set(b.namelist())) and set(a.namelist())==set(b.namelist())
    for n in set(a.namelist())-{'manifest.json','ui/scoreboards.json','font/glyph_E2.png'}:assert a.read(n)==b.read(n),n
    m1=json.loads(a.read('manifest.json'));m2=json.loads(b.read('manifest.json'))
    assert m1['header']['uuid']==m2['header']['uuid'] and m2['header']['version']==[1,0,29]
    assert m1['modules'][0]['uuid']==m2['modules'][0]['uuid']
    ui1=json.loads(a.read('ui/scoreboards.json'));ui2=json.loads(b.read('ui/scoreboards.json'))
    assert ui1['scoreboard_sidebar_player']==ui2['scoreboard_sidebar_player'] and ui2==edit_ui(ui1)
    assert b.read('font/glyph_E2.png')==make_atlas(a)
    atlas=Image.open(BytesIO(b.read('font/glyph_E2.png'))).convert('RGBA')
    old=Image.open(BytesIO(a.read('font/glyph_E2.png'))).convert('RGBA')
    for index in range(256):
        x=index%16*CELL;y=index//16*CELL;box=(x,y,x+CELL,y+CELL)
        tile=atlas.crop(box)
        if 1<=index<=15:
            bbox=tile.getchannel('A').getbbox()
            assert bbox and bbox[0]>=0 and bbox[2]<=WIDTH and Y<=bbox[1] and bbox[3]<=Y+HEIGHT,(index,bbox)
        else:assert tile.tobytes()==old.crop(box).tobytes(),index
print('Static checks passed: 15 replacement glyphs, other assets preserved; client render not tested.')
