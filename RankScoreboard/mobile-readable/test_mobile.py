#!/usr/bin/env python3
"""Static checks, not a real phone or Bedrock render test."""
import json
from pathlib import Path
import sys
import zipfile
from build_mobile import edit_ui

src,dst=map(Path,sys.argv[1:])
with zipfile.ZipFile(src) as a,zipfile.ZipFile(dst) as b:
    assert b.testzip() is None and len(b.namelist())==len(set(b.namelist())) and set(a.namelist())==set(b.namelist())
    for n in set(a.namelist())-{'manifest.json','ui/scoreboards.json'}:assert a.read(n)==b.read(n),n
    old=json.loads(a.read('manifest.json'));new=json.loads(b.read('manifest.json'))
    assert old['header']['uuid']==new['header']['uuid'] and new['header']['version']==[1,0,32]
    assert old['modules'][0]['uuid']==new['modules'][0]['uuid']
    ui1=json.loads(a.read('ui/scoreboards.json'));ui2=json.loads(b.read('ui/scoreboards.json'))
    assert ui2==edit_ui(ui1)
    assert ui1['scoreboard_sidebar/main']==ui2['scoreboard_sidebar/main']
    row=ui2['scoreboard_sidebar_player'];line=row['controls'][0]['line']
    assert row['size']==['100%cm',9] and line['font_scale_factor']==0.9 and line['shadow'] is True
    assert 'font_type' not in line
    ranks=[next(iter(x.values())) for x in row['controls'] if next(iter(x)).startswith('rank_') and next(iter(x))!='rank_reserve']
    assert len(ranks)==15 and all(r['size']==[42,11] and r['offset']==[36,-1] for r in ranks)
print('Static checks passed. Readability/placement on phone require Bedrock testing.')
