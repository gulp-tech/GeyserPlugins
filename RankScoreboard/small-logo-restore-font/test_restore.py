#!/usr/bin/env python3
"""Confirm old text, position and artwork; does not test Bedrock rendering."""
import json
from pathlib import Path
import sys
import zipfile
from build_restore import make_ui

src,dst=map(Path,sys.argv[1:])
with zipfile.ZipFile(src) as a,zipfile.ZipFile(dst) as b:
    assert b.testzip() is None and len(b.namelist())==len(set(b.namelist()))
    assert set(a.namelist())==set(b.namelist())
    for n in set(a.namelist())-{'manifest.json','ui/scoreboards.json'}:assert a.read(n)==b.read(n),n
    m1=json.loads(a.read('manifest.json'));m2=json.loads(b.read('manifest.json'))
    assert m1['header']['uuid']==m2['header']['uuid'] and m2['header']['version']==[1,0,25]
    assert m1['modules'][0]['uuid']==m2['modules'][0]['uuid']
    old=json.loads(a.read('ui/scoreboards.json'));new=json.loads(b.read('ui/scoreboards.json'))
    assert old['scoreboard_sidebar_player']==new['scoreboard_sidebar_player']
    assert 'font_type' not in new['scoreboard_sidebar_player']['controls'][0]['line']
    ranks=[next(iter(x.values())) for x in new['scoreboard_sidebar_player']['controls'] if next(iter(x)).startswith('rank_') and next(iter(x))!='rank_reserve']
    assert len(ranks)==15 and all(r['offset']==[30,-1] and r['size']==[38,10] for r in ranks)
    assert new==make_ui(old)
print('Static checks passed: original row/font/rank layout restored; game render untested.')
