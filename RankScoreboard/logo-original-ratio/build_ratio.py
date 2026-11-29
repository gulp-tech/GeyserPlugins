#!/usr/bin/env python3
"""Keep full-width logo with the original picture's aspect ratio."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

SOURCE_SHA='ab57805ce9630a2755958ca0f189e8e59b495c43cf27b243eca51c2f92a6376d'

def edit_ui(ui):
    logo=ui['scoreboard_sidebar/main']['modifications'][0]['value']['voidpe_logo']
    assert logo['size']==[80,15] and logo['keep_ratio'] is False
    # 1014:282 source image -> 80 x 22.25, preserving its original proportions.
    logo['size']=[80,22.25];logo['keep_ratio']=True
    lists=ui['scoreboard_sidebar/main/lists'];assert lists['offset']==[0,16];lists['offset']=[0,23.25]
    return ui

def build(source,dest):
    if source.resolve()==dest.resolve():raise ValueError('Output must differ from input')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=SOURCE_SHA:raise ValueError('Unexpected input pack')
    with zipfile.ZipFile(source) as src:
        if len(src.namelist())!=len(set(src.namelist())):raise ValueError('Duplicate files')
        manifest=json.loads(src.read('manifest.json'));manifest['header']['version']=[1,0,28]
        for module in manifest['modules']:
            if module.get('type')=='resources':module['version']=[1,0,28]
        ui=edit_ui(json.loads(src.read('ui/scoreboards.json')))
        with zipfile.ZipFile(dest,'w') as out:
            for entry in src.infolist():
                if entry.filename=='manifest.json':data=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
                elif entry.filename=='ui/scoreboards.json':data=(json.dumps(ui,ensure_ascii=False,indent=2)+'\n').encode()
                else:data=src.read(entry)
                out.writestr(entry,data)
    print(dest,hashlib.sha256(dest.read_bytes()).hexdigest())

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: python3 build_ratio.py logo-gap.mcpack output.mcpack')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
