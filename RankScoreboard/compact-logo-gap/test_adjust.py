#!/usr/bin/env python3
"""Static archive/UI checks; does not test Bedrock rendering."""
import json
from pathlib import Path
import sys
import zipfile
from build_adjust import edit_ui

src,dst=map(Path,sys.argv[1:])
with zipfile.ZipFile(src) as a,zipfile.ZipFile(dst) as b:
    assert b.testzip() is None and len(b.namelist())==len(set(b.namelist())) and set(a.namelist())==set(b.namelist())
    for n in set(a.namelist())-{'manifest.json','ui/scoreboards.json'}:assert a.read(n)==b.read(n),n
    old=json.loads(a.read('manifest.json'));new=json.loads(b.read('manifest.json'))
    assert old['header']['uuid']==new['header']['uuid'] and new['header']['version']==[1,0,27]
    assert old['modules'][0]['uuid']==new['modules'][0]['uuid']
    ui=json.loads(b.read('ui/scoreboards.json'));assert ui==edit_ui(json.loads(a.read('ui/scoreboards.json')))
    row=ui['scoreboard_sidebar_player'];assert row['size']==['100%cm',8]
    ranks=[next(iter(x.values())) for x in row['controls'] if next(iter(x)).startswith('rank_') and next(iter(x))!='rank_reserve']
    assert len(ranks)==15 and all(r['size']==[42,11] and r['offset']==[32,-1.5] for r in ranks)
    logo=ui['scoreboard_sidebar/main']['modifications'][0]['value']['voidpe_logo']
    assert logo['size']==[80,15] and logo['keep_ratio'] is False
    assert ui['scoreboard_sidebar/main/lists']['offset']==[0,16]
print('Static checks passed; client rendering and row spacing remain untested.')
