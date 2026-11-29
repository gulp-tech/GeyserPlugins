#!/usr/bin/env python3
"""Experiment: smooth sidebar text and a full-width logo, leaving layout intact."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

SOURCE_SHA='a35faef5b7445edd534099e9ad1d9615a66e69bf953f8af40ec9d907016e144c'

def edit_ui(ui):
    row=ui['scoreboard_sidebar_player']
    line=next(x['line'] for x in row['controls'] if 'line' in x)
    assert line['font_scale_factor']==0.8 and 'font_type' not in line
    line['font_type']='smooth'
    line['backup_font_type']='default'
    mods=ui['scoreboard_sidebar/main']['modifications']
    logo=next(x['value']['voidpe_logo'] for x in mods if 'voidpe_logo' in x.get('value',{}))
    assert logo['size']==[70,19]
    # Fill the current main panel instead of adding a fixed minimum width.
    # This may be affected by Bedrock's layout rules and requires client testing.
    logo['size']=['100%',19]
    return ui

def build(source,dest):
    if source.resolve()==dest.resolve():raise ValueError('Output must differ from input')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=SOURCE_SHA:raise ValueError('Unexpected source pack')
    with zipfile.ZipFile(source) as src:
        if len(src.namelist())!=len(set(src.namelist())):raise ValueError('Duplicate files')
        manifest=json.loads(src.read('manifest.json'));manifest['header']['version']=[1,0,23]
        for module in manifest['modules']:
            if module.get('type')=='resources':module['version']=[1,0,23]
        ui=edit_ui(json.loads(src.read('ui/scoreboards.json')))
        with zipfile.ZipFile(dest,'w') as out:
            for entry in src.infolist():
                if entry.filename=='manifest.json':data=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
                elif entry.filename=='ui/scoreboards.json':data=(json.dumps(ui,ensure_ascii=False,indent=2)+'\n').encode()
                else:data=src.read(entry)
                out.writestr(entry,data)
    print(dest,hashlib.sha256(dest.read_bytes()).hexdigest())

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: python3 build_smooth.py small.mcpack output.mcpack')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
