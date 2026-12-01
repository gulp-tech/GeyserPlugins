#!/usr/bin/env python3
"""Checks archive and glyph data; does not test the Bedrock renderer."""
from zipfile import ZipFile
from io import BytesIO
from PIL import Image
import json,sys
with ZipFile(sys.argv[1]) as old,ZipFile(sys.argv[2]) as new:
    assert old.testzip() is None and new.testzip() is None
    assert len(new.namelist())==len(set(new.namelist())) and set(old.namelist())==set(new.namelist())
    for n in old.namelist():
        if n not in {'manifest.json','font/glyph_E3.png'}:assert old.read(n)==new.read(n),n
    assert json.loads(new.read('manifest.json'))['header']['version']==[1,0,47]
    a=Image.open(BytesIO(old.read('font/glyph_E3.png'))).convert('RGBA')
    b=Image.open(BytesIO(new.read('font/glyph_E3.png'))).convert('RGBA')
    assert a.size==b.size==(2048,2048)
    for n in range(256):
        x=(n%16)*128;y=(n//16)*128;box=(x,y,x+128,y+128)
        ca,cb=a.crop(box),b.crop(box)
        if 1<=n<=24:
            assert ca.getbbox()==cb.getbbox()==(0,58,48,70),n
            assert ca.tobytes()!=cb.tobytes(),n
        else:assert ca.tobytes()==cb.tobytes(),n
print('Archive and glyph checks OK; Bedrock runtime not tested.')
