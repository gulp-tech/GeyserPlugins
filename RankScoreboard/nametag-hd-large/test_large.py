#!/usr/bin/env python3
"""Static checks only; not a Bedrock renderer."""
from io import BytesIO
from pathlib import Path
import json
import sys
import zipfile
from PIL import Image
from build_large import CELL,WIDTH,HEIGHT,Y,make_atlas

src,dst=map(Path,sys.argv[1:])
with zipfile.ZipFile(src) as a,zipfile.ZipFile(dst) as b:
    assert b.testzip() is None and len(b.namelist())==len(set(b.namelist())) and set(a.namelist())==set(b.namelist())
    for name in set(a.namelist())-{'manifest.json','font/glyph_E2.png'}:assert a.read(name)==b.read(name),name
    old=json.loads(a.read('manifest.json'));new=json.loads(b.read('manifest.json'))
    assert old['header']['uuid']==new['header']['uuid'] and new['header']['version']==[1,0,31]
    assert old['modules'][0]['uuid']==new['modules'][0]['uuid']
    assert b.read('font/glyph_E2.png')==make_atlas(a)
    atlas=Image.open(BytesIO(b.read('font/glyph_E2.png'))).convert('RGBA')
    old_atlas=Image.open(BytesIO(a.read('font/glyph_E2.png'))).convert('RGBA')
    for i in range(256):
        x=i%16*CELL;y=i//16*CELL;box=(x,y,x+CELL,y+CELL);tile=atlas.crop(box)
        if 1<=i<=15:
            bounds=tile.getchannel('A').getbbox()
            assert bounds and bounds[2]<=WIDTH and Y<=bounds[1] and bounds[3]<=Y+HEIGHT,(i,bounds)
        else:assert tile.tobytes()==old_atlas.crop(box).tobytes(),i
print('Static checks passed: UI unchanged, 15 glyphs replaced; game rendering not tested.')
