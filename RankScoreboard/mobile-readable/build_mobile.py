#!/usr/bin/env python3
"""Improve mobile sidebar legibility without changing fonts globally."""
from pathlib import Path
import hashlib
import json
import sys
import zipfile

SOURCE_SHA='8ecfee83ef98df0f8a6b49cb5f3468bcafb2a1947af0cb2d16b041db859f1bea'

def edit_ui(ui):
    row=ui['scoreboard_sidebar_player']
    assert row['size']==['100%cm',8] and row['max_size']==[144,8]
    row['size']=['100%cm',9];row['max_size']=[162,9]
    count=0
    for entry in row['controls']:
        for name,ctrl in entry.items():
            if name=='line':
                assert ctrl['size']==['default',8] and ctrl['max_size']==[80,8] and ctrl['font_scale_factor']==0.8
                assert 'font_type' not in ctrl
                ctrl['size']=['default',9];ctrl['max_size']=[90,9]
                ctrl['font_scale_factor']=0.9;ctrl['shadow']=True
            elif name=='rank_reserve':
                assert ctrl['size']==[70,8];ctrl['size']=[80,9]
            elif name.startswith('rank_'):
                assert ctrl['size']==[42,11] and ctrl['offset']==[32,-1.5]
                ctrl['offset']=[36,-1];count+=1
    assert count==15
    return ui

def build(source,dest):
    if source.resolve()==dest.resolve():raise ValueError('Output must differ from input')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=SOURCE_SHA:raise ValueError('Unexpected input pack')
    with zipfile.ZipFile(source) as src:
        if len(src.namelist())!=len(set(src.namelist())):raise ValueError('Duplicate files')
        manifest=json.loads(src.read('manifest.json'));manifest['header']['version']=[1,0,32]
        for module in manifest['modules']:
            if module.get('type')=='resources':module['version']=[1,0,32]
        ui=edit_ui(json.loads(src.read('ui/scoreboards.json')))
        with zipfile.ZipFile(dest,'w') as out:
            for entry in src.infolist():
                if entry.filename=='manifest.json':data=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
                elif entry.filename=='ui/scoreboards.json':data=(json.dumps(ui,ensure_ascii=False,indent=2)+'\n').encode()
                else:data=src.read(entry)
                out.writestr(entry,data)
    print(dest,hashlib.sha256(dest.read_bytes()).hexdigest())

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: python3 build_mobile.py input.mcpack output.mcpack')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
