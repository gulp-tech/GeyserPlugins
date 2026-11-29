#!/usr/bin/env python3
"""Static checks only; not a Bedrock rendering test."""
import importlib.util
from io import BytesIO
import json
from pathlib import Path
import sys
import zipfile
from PIL import Image

spec=importlib.util.spec_from_file_location('build_hd',Path(__file__).with_name('build_hd.py'))
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
pack, v5=map(Path,sys.argv[1:])
with zipfile.ZipFile(pack) as z, zipfile.ZipFile(v5) as base:
    assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
    original=set(base.namelist()); new=set(z.namelist())-original
    assert new=={'textures/ui/rankhd/'+n+'.png' for n in b.RANKS}
    for path in original-{'manifest.json','ui/scoreboards.json'}:
        assert z.read(path)==base.read(path),path
    m=json.loads(z.read('manifest.json')); old=json.loads(base.read('manifest.json'))
    assert m['header']['uuid']==old['header']['uuid'] and m['header']['version']==[1,0,18]
    assert m['modules'][0]['uuid']==old['modules'][0]['uuid']
    u=json.loads(z.read('ui/scoreboards.json')); assert u==b.ui()
    assert u['scoreboard_sidebar/main/lists/scores']['ignored'] is True
    controls=u['scoreboard_sidebar_player']['controls']
    assert len(controls)==18
    for glyph,name in zip(b.GLYPHS,b.RANKS):
        control=next(c['rank_'+name] for c in controls if 'rank_'+name in c)
        assert glyph in control['bindings'][1]['source_property_name']
        image=Image.open(BytesIO(z.read(control['texture']+'.png')))
        assert image.size==(512,128) and image.mode=='RGBA'
        assert image.getpixel((0,0))[3]<=4 and image.getchannel('A').getextrema()==(0,255)
print('Static ZIP/JSON/asset/retained-file checks passed; UI behavior NOT tested.')
