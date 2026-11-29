#!/usr/bin/env python3
"""Restore the tested label and rank layout while keeping the wider logo."""
from pathlib import Path
import hashlib
import json
import sys
import zipfile

BASE_SHA='a35faef5b7445edd534099e9ad1d9615a66e69bf953f8af40ec9d907016e144c'

def make_ui(ui):
    # Starting with 1.0.22 restores the entire row and rank layout byte-for-
    # byte at the JSON value level. Only the logo width differs from that pack.
    mods=ui['scoreboard_sidebar/main']['modifications']
    logo=next(m['value']['voidpe_logo'] for m in mods if 'voidpe_logo' in m.get('value',{}))
    assert logo['size']==[70,19]
    logo['size']=[80,19]
    return ui

def build(source,dest):
    if source.resolve()==dest.resolve():raise ValueError('Output must differ from input')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=BASE_SHA:raise ValueError('Unexpected source pack')
    with zipfile.ZipFile(source) as src:
        if len(src.namelist())!=len(set(src.namelist())):raise ValueError('Duplicate files')
        manifest=json.loads(src.read('manifest.json'));manifest['header']['version']=[1,0,25]
        for module in manifest['modules']:
            if module.get('type')=='resources':module['version']=[1,0,25]
        ui=make_ui(json.loads(src.read('ui/scoreboards.json')))
        with zipfile.ZipFile(dest,'w') as out:
            for entry in src.infolist():
                if entry.filename=='manifest.json':data=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
                elif entry.filename=='ui/scoreboards.json':data=(json.dumps(ui,ensure_ascii=False,indent=2)+'\n').encode()
                else:data=src.read(entry)
                out.writestr(entry,data)
    print(dest,hashlib.sha256(dest.read_bytes()).hexdigest())

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: python3 build_restore.py small-logo.mcpack output.mcpack')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
