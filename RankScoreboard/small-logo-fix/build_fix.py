#!/usr/bin/env python3
"""Replace the potentially circular full-width logo size with a fixed width."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

SOURCE_SHA='ef9da1c9da89294a1e308698e10e34c15bf69a1de2eb392155801e3ea3728e34'

def fix_ui(ui):
    mods=ui['scoreboard_sidebar/main']['modifications']
    logo=next(m['value']['voidpe_logo'] for m in mods if 'voidpe_logo' in m.get('value',{}))
    assert logo['size']==['100%',19]
    # Sized to approximately match the original content width, rather than
    # depending on the size of the parent whose size depends on its children.
    logo['size']=[80,19]
    return ui

def build(source,dest):
    if source.resolve()==dest.resolve():raise ValueError('Output must differ from input')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=SOURCE_SHA:raise ValueError('Unexpected source pack')
    with zipfile.ZipFile(source) as src:
        if len(src.namelist())!=len(set(src.namelist())):raise ValueError('Duplicate files')
        manifest=json.loads(src.read('manifest.json'));manifest['header']['version']=[1,0,24]
        for module in manifest['modules']:
            if module.get('type')=='resources':module['version']=[1,0,24]
        ui=fix_ui(json.loads(src.read('ui/scoreboards.json')))
        with zipfile.ZipFile(dest,'w') as out:
            for entry in src.infolist():
                if entry.filename=='manifest.json':data=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
                elif entry.filename=='ui/scoreboards.json':data=(json.dumps(ui,ensure_ascii=False,indent=2)+'\n').encode()
                else:data=src.read(entry)
                out.writestr(entry,data)
    print(dest,hashlib.sha256(dest.read_bytes()).hexdigest())

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: python3 build_fix.py source.mcpack output.mcpack')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
