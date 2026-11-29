#!/usr/bin/env python3
"""Static artifact checks; does not replace testing in Bedrock."""
from io import BytesIO
import json
from pathlib import Path
import sys
import zipfile
from PIL import Image
from build_hd_v3 import RANKS,clean_edge

v2,v3=map(Path,sys.argv[1:]); textures={'textures/ui/rankhd/'+n+'.png' for n in RANKS}
with zipfile.ZipFile(v2) as a, zipfile.ZipFile(v3) as b:
    assert b.testzip() is None and len(b.namelist())==len(set(b.namelist()))
    assert set(a.namelist())==set(b.namelist())
    for n in set(a.namelist())-textures-{'manifest.json'}:
        assert a.read(n)==b.read(n),n
    ma=json.loads(a.read('manifest.json'));mb=json.loads(b.read('manifest.json'))
    assert ma['header']['uuid']==mb['header']['uuid'] and mb['header']['version']==[1,0,20]
    assert ma['modules'][0]['uuid']==mb['modules'][0]['uuid']
    for n in textures:
        old=a.read(n);new=b.read(n)
        assert clean_edge(old)==new
        orig=Image.open(BytesIO(old)).convert('RGBA');img=Image.open(BytesIO(new)).convert('RGBA')
        assert orig.size==img.size==(512,128)
        # Center of the artwork and its lettering must not change.
        assert orig.crop((70,20,440,110)).tobytes()==img.crop((70,20,440,110)).tobytes(),n
        assert img.getchannel('A').getextrema()==(0,255)
print('Static archive, unchanged UI and interior artwork checks passed; Bedrock not tested.')
