#!/usr/bin/env python3
"""Widen the compact header image and add a gap before the rank badge."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

SOURCE_SHA='772ccecd5c8280db52636d87afea5f4e15bb93d6547154f5a86c8dc413a1229a'

def edit_ui(ui):
    logo=ui['scoreboard_sidebar/main']['modifications'][0]['value']['voidpe_logo']
    assert logo['size']==[80,11] and 'keep_ratio' not in logo
    # Fixed width avoids the parent/child layout cycle from version 1.0.23.
    # Disable aspect locking so the logo fills the wider, relatively low box.
    logo['size']=[80,15];logo['keep_ratio']=False
    lists=ui['scoreboard_sidebar/main/lists'];assert lists['offset']==[0,12];lists['offset']=[0,16]
    row=ui['scoreboard_sidebar_player'];assert row['size']==['100%cm',8]
    count=0
    for entry in row['controls']:
        for name,ctrl in entry.items():
            if name.startswith('rank_') and name!='rank_reserve':
                assert ctrl['size']==[42,11] and ctrl['offset']==[28,-1.5]
                ctrl['offset']=[32,-1.5];count+=1
    assert count==15
    return ui

def build(source,dest):
    if source.resolve()==dest.resolve():raise ValueError('Output must differ from input')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=SOURCE_SHA:raise ValueError('Unexpected input pack')
    with zipfile.ZipFile(source) as src:
        if len(src.namelist())!=len(set(src.namelist())):raise ValueError('Duplicate files')
        manifest=json.loads(src.read('manifest.json'));manifest['header']['version']=[1,0,27]
        for module in manifest['modules']:
            if module.get('type')=='resources':module['version']=[1,0,27]
        ui=edit_ui(json.loads(src.read('ui/scoreboards.json')))
        with zipfile.ZipFile(dest,'w') as out:
            for entry in src.infolist():
                if entry.filename=='manifest.json':data=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
                elif entry.filename=='ui/scoreboards.json':data=(json.dumps(ui,ensure_ascii=False,indent=2)+'\n').encode()
                else:data=src.read(entry)
                out.writestr(entry,data)
    print(dest,hashlib.sha256(dest.read_bytes()).hexdigest())

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: python3 build_adjust.py compact.mcpack output.mcpack')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
