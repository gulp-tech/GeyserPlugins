#!/usr/bin/env python3
"""Check only intended changes, not actual Bedrock UI rendering."""
from pathlib import Path
import json
import sys
import zipfile
from build_fix import fix_ui

src,dst=map(Path,sys.argv[1:])
with zipfile.ZipFile(src) as a,zipfile.ZipFile(dst) as b:
    assert b.testzip() is None and len(b.namelist())==len(set(b.namelist()))
    assert set(a.namelist())==set(b.namelist())
    for n in set(a.namelist())-{'manifest.json','ui/scoreboards.json'}:assert a.read(n)==b.read(n),n
    old=json.loads(a.read('manifest.json'));new=json.loads(b.read('manifest.json'))
    assert old['header']['uuid']==new['header']['uuid'] and new['header']['version']==[1,0,24]
    assert old['modules'][0]['uuid']==new['modules'][0]['uuid']
    before=json.loads(a.read('ui/scoreboards.json'));after=json.loads(b.read('ui/scoreboards.json'))
    assert after==fix_ui(before)
    row=after['scoreboard_sidebar_player'];assert row['size']==['100%cm',8]
    assert row['controls'][0]['line']['font_type']=='smooth'
    logo=after['scoreboard_sidebar/main']['modifications'][0]['value']['voidpe_logo']
    assert logo['size']==[80,19]
print('Static checks passed; position and sizing require testing in Bedrock.')
