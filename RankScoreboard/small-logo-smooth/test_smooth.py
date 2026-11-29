#!/usr/bin/env python3
"""Static checks; no Minecraft Bedrock runtime or render validation."""
import json
from pathlib import Path
import sys
import zipfile
from build_smooth import edit_ui

src,dst=map(Path,sys.argv[1:])
with zipfile.ZipFile(src) as a,zipfile.ZipFile(dst) as b:
    assert b.testzip() is None and len(b.namelist())==len(set(b.namelist()))
    assert set(a.namelist())==set(b.namelist())
    for name in set(a.namelist())-{'manifest.json','ui/scoreboards.json'}:
        assert a.read(name)==b.read(name),name
    m1=json.loads(a.read('manifest.json'));m2=json.loads(b.read('manifest.json'))
    assert m1['header']['uuid']==m2['header']['uuid'] and m2['header']['version']==[1,0,23]
    assert m1['modules'][0]['uuid']==m2['modules'][0]['uuid']
    ui=json.loads(b.read('ui/scoreboards.json'))
    assert ui==edit_ui(json.loads(a.read('ui/scoreboards.json')))
    row=ui['scoreboard_sidebar_player'];assert row['size']==['100%cm',8]
    assert row['controls'][0]['line']['font_type']=='smooth'
    assert row['controls'][0]['line']['font_scale_factor']==0.8
    logo=ui['scoreboard_sidebar/main']['modifications'][0]['value']['voidpe_logo']
    assert logo['size']==['100%',19]
print('Static checks passed; smooth font, Cyrillic and width require Bedrock testing.')
