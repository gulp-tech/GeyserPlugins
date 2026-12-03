#!/usr/bin/env python3
from pathlib import Path
from io import BytesIO
import json,sys,zipfile
from PIL import Image
root=Path(__file__).resolve().parent
with zipfile.ZipFile(sys.argv[1]) as old,zipfile.ZipFile(root/'LavaMine-compact-prefixes-test.mcpack') as new:
    assert new.testzip() is None and len(set(new.namelist()))==len(new.namelist())
    assert set(old.namelist())==set(new.namelist())
    changed={n for n in old.namelist() if old.read(n)!=new.read(n)}
    assert changed=={'manifest.json','font/glyph_E3.png'},changed
    a=json.loads(old.read('manifest.json'));b=json.loads(new.read('manifest.json'))
    assert a['header']['uuid']==b['header']['uuid'] and b['header']['version']==[1,0,34]
    assert [m['uuid'] for m in a['modules']]==[m['uuid'] for m in b['modules']]
    before=Image.open(BytesIO(old.read('font/glyph_E3.png'))).convert('RGBA')
    after=Image.open(BytesIO(new.read('font/glyph_E3.png'))).convert('RGBA')
    assert before.size==after.size==(2048,2048)
    # All changes confined to 24 rank cells; nothing else in the atlas is altered.
    masked=after.copy()
    for i in range(1,25):
        x,y=(i%16)*128,(i//16)*128
        b0=before.crop((x,y,x+128,y+128));b1=after.crop((x,y,x+128,y+128))
        oldbox=b0.getchannel('A').getbbox();newbox=b1.getchannel('A').getbbox()
        assert oldbox and newbox and oldbox[2]<=64 and oldbox[3]-oldbox[1]<=16,(i,oldbox)
        assert newbox[2]<=28 and 60<=newbox[1]<newbox[3]<=67,(i,newbox)
        masked.paste(b0,(x,y))
    assert before.tobytes() == masked.tobytes()
    print('OK: 24 smaller glyphs; all non-glyph cells, sidebar sprites/UI and UUID preserved; no in-game rendering test')
