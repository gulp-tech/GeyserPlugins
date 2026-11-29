#!/usr/bin/env python3
"""Compare the v4 pack to v3. Static checks only, no Bedrock runtime."""
import json
import sys
import zipfile
from pathlib import Path

v3,v4=map(Path,sys.argv[1:])
with zipfile.ZipFile(v3) as a,zipfile.ZipFile(v4) as b:
    assert b.testzip() is None and len(b.namelist())==len(set(b.namelist()))
    assert set(a.namelist())==set(b.namelist())
    for name in set(a.namelist())-{'manifest.json','ui/scoreboards.json'}:
        assert a.read(name)==b.read(name),name
    old=json.loads(a.read('manifest.json'));new=json.loads(b.read('manifest.json'))
    assert new['header']['uuid']==old['header']['uuid'] and new['header']['version']==[1,0,21]
    assert new['modules'][0]['uuid']==old['modules'][0]['uuid']
    old_ui=json.loads(a.read('ui/scoreboards.json'));new_ui=json.loads(b.read('ui/scoreboards.json'))
    controls=new_ui['scoreboard_sidebar_player']['controls']
    reserve=next(c['rank_reserve'] for c in controls if 'rank_reserve' in c)
    assert reserve['size']==[88,10];reserve['size']=[84,10]
    count=0
    for entry in controls:
        for name,control in entry.items():
            if name.startswith('rank_') and name!='rank_reserve':
                assert control['size']==[48,12] and control['offset']==[38,-1]
                control['size']=[44,11];control['offset']=[38,-0.5];count+=1
    assert count==15 and new_ui==old_ui
print('Static checks passed: only intended UI sizes/manifest changed; Bedrock not tested.')
