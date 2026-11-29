#!/usr/bin/env python3
"""Static pack checks, not a Minecraft Bedrock runtime/render test."""
import json
from pathlib import Path
import sys
import zipfile
from build_hd_v2 import sidebar_ui, RANKS, GLYPHS

v1,v2=map(Path,sys.argv[1:])
with zipfile.ZipFile(v1) as a, zipfile.ZipFile(v2) as b:
    assert b.testzip() is None and len(b.namelist())==len(set(b.namelist()))
    assert set(a.namelist())==set(b.namelist())
    for n in set(a.namelist())-{'manifest.json','ui/scoreboards.json'}:
        assert a.read(n)==b.read(n),n
    before=json.loads(a.read('manifest.json')); after=json.loads(b.read('manifest.json'))
    assert before['header']['uuid']==after['header']['uuid']
    assert before['modules'][0]['uuid']==after['modules'][0]['uuid']
    assert after['header']['version']==[1,0,19]
    ui=json.loads(b.read('ui/scoreboards.json')); assert ui==sidebar_ui()
    assert ui['scoreboard_sidebar/main/lists/scores']['ignored'] is True
    controls=ui['scoreboard_sidebar_player']['controls']
    label=controls[0]['line']; assert all(c.get('target_property_name')!='#visible' for c in label['bindings'])
    expr=label['bindings'][1]['source_property_name']
    assert all(ch in expr for ch in GLYPHS)
    for name,char in zip(RANKS,GLYPHS):
        obj=next(row['rank_'+name] for row in controls if 'rank_'+name in row)
        assert obj['size']==[44,11] and char in obj['bindings'][1]['source_property_name']
        assert obj['texture']+'.png' in b.namelist()
print('Static checks passed. Minecraft UI/render remains untested.')
