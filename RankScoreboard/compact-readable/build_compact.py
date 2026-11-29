#!/usr/bin/env python3
"""Compact logo and a more readable badge, using the known default font."""
from pathlib import Path
import hashlib
import json
import sys
import zipfile

SOURCE_SHA='8fdd12eef8888aa31db1c35f34f7af14a337f793c31cbc871355df155ff7f71b'

def edit_ui(ui):
    row=ui['scoreboard_sidebar_player'];line=next(c['line'] for c in row['controls'] if 'line' in c)
    assert row['size']==['100%cm',8] and line['font_scale_factor']==0.8 and 'font_type' not in line
    n=0
    for entry in row['controls']:
        for name,ctrl in entry.items():
            if name.startswith('rank_') and name!='rank_reserve':
                assert ctrl['size']==[38,10] and ctrl['offset']==[30,-1]
                # Widen to use the reserved row width; the 1-unit height
                # increase is centered around the previous badge.
                ctrl['size']=[42,11];ctrl['offset']=[28,-1.5];n+=1
    assert n==15
    logo=ui['scoreboard_sidebar/main']['modifications'][0]['value']['voidpe_logo']
    assert logo['size']==[80,19];logo['size']=[80,11]
    lists=ui['scoreboard_sidebar/main/lists']
    assert lists['offset']==[0,20];lists['offset']=[0,12]
    return ui

def build(source,dest):
    if source.resolve()==dest.resolve():raise ValueError('Output must differ from input')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=SOURCE_SHA:raise ValueError('Unexpected input pack')
    with zipfile.ZipFile(source) as src:
        if len(src.namelist())!=len(set(src.namelist())):raise ValueError('Duplicate files')
        manifest=json.loads(src.read('manifest.json'));manifest['header']['version']=[1,0,26]
        for module in manifest['modules']:
            if module.get('type')=='resources':module['version']=[1,0,26]
        ui=edit_ui(json.loads(src.read('ui/scoreboards.json')))
        with zipfile.ZipFile(dest,'w') as out:
            for e in src.infolist():
                if e.filename=='manifest.json':data=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
                elif e.filename=='ui/scoreboards.json':data=(json.dumps(ui,ensure_ascii=False,indent=2)+'\n').encode()
                else:data=src.read(e)
                out.writestr(e,data)
    print(dest,hashlib.sha256(dest.read_bytes()).hexdigest())

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: python3 build_compact.py restored-font.mcpack out.mcpack')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
