#!/usr/bin/env python3
"""Static validation, not a Bedrock client test."""
from pathlib import Path
import json
import sys
import zipfile
from build_compact import edit_ui

source,dest=map(Path,sys.argv[1:])
with zipfile.ZipFile(source) as a,zipfile.ZipFile(dest) as b:
    assert b.testzip() is None and len(b.namelist())==len(set(b.namelist())) and set(a.namelist())==set(b.namelist())
    for n in set(a.namelist())-{'manifest.json','ui/scoreboards.json'}:assert a.read(n)==b.read(n),n
    old=json.loads(a.read('manifest.json'));new=json.loads(b.read('manifest.json'))
    assert old['header']['uuid']==new['header']['uuid'] and new['header']['version']==[1,0,26]
    assert old['modules'][0]['uuid']==new['modules'][0]['uuid']
    oldui=json.loads(a.read('ui/scoreboards.json'));newui=json.loads(b.read('ui/scoreboards.json'))
    assert newui==edit_ui(oldui)
    row=newui['scoreboard_sidebar_player'];line=row['controls'][0]['line']
    assert row['size']==['100%cm',8] and line['font_scale_factor']==0.8 and 'font_type' not in line
    ranks=[next(iter(x.values())) for x in row['controls'] if next(iter(x)).startswith('rank_') and next(iter(x))!='rank_reserve']
    assert len(ranks)==15 and all(r['size']==[42,11] and r['offset']==[28,-1.5] for r in ranks)
    assert newui['scoreboard_sidebar/main/lists']['offset']==[0,12]
    assert newui['scoreboard_sidebar/main']['modifications'][0]['value']['voidpe_logo']['size']==[80,11]
print('Static checks passed. Readability, spacing, logo and overlap need a Bedrock test.')
