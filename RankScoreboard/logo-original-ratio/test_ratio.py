#!/usr/bin/env python3
"""Static archive checks only, not a real Bedrock render."""
import json
from pathlib import Path
import sys
import zipfile
from build_ratio import edit_ui

src,dst=map(Path,sys.argv[1:])
with zipfile.ZipFile(src) as a,zipfile.ZipFile(dst) as b:
    assert b.testzip() is None and len(b.namelist())==len(set(b.namelist())) and set(a.namelist())==set(b.namelist())
    for n in set(a.namelist())-{'manifest.json','ui/scoreboards.json'}:assert a.read(n)==b.read(n),n
    old=json.loads(a.read('manifest.json'));new=json.loads(b.read('manifest.json'))
    assert old['header']['uuid']==new['header']['uuid'] and new['header']['version']==[1,0,28]
    assert old['modules'][0]['uuid']==new['modules'][0]['uuid']
    before=json.loads(a.read('ui/scoreboards.json'));after=json.loads(b.read('ui/scoreboards.json'))
    assert before['scoreboard_sidebar_player']==after['scoreboard_sidebar_player']
    assert after==edit_ui(before)
    logo=after['scoreboard_sidebar/main']['modifications'][0]['value']['voidpe_logo']
    assert logo['size']==[80,22.25] and logo['keep_ratio'] is True
    assert abs(logo['size'][0]/logo['size'][1]-1014/282)<0.01
    assert after['scoreboard_sidebar/main/lists']['offset']==[0,23.25]
print('Static checks passed. Logo rendering and spacing in Bedrock remain untested.')
