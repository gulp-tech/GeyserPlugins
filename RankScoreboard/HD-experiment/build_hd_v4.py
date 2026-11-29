#!/usr/bin/env python3
"""Enlarge all HD rank images slightly without changing artwork or text."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

SOURCE_SHA256='4e6266c4cb3548dba5fd37e985a7fa014ee9cd42b8c7c55d6b32151ef7b198c4'

def build(source,dest):
    if source.resolve()==dest.resolve(): raise ValueError('Output must differ from input')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=SOURCE_SHA256: raise ValueError('Unexpected HD v3 pack')
    with zipfile.ZipFile(source) as src:
        if len(src.namelist())!=len(set(src.namelist())): raise ValueError('Duplicate paths')
        manifest=json.loads(src.read('manifest.json'))
        manifest['header']['version']=[1,0,21]
        for module in manifest['modules']:
            if module.get('type')=='resources':module['version']=[1,0,21]
        ui=json.loads(src.read('ui/scoreboards.json'))
        controls=ui['scoreboard_sidebar_player']['controls']
        reserve=next(c['rank_reserve'] for c in controls if 'rank_reserve' in c)
        assert reserve['size']==[84,10]
        reserve['size']=[88,10]
        count=0
        for entry in controls:
            for name,control in entry.items():
                if name.startswith('rank_') and name!='rank_reserve':
                    assert control['type']=='image' and control['size']==[44,11] and control['offset']==[38,-0.5]
                    control['size']=[48,12]
                    control['offset']=[38,-1]
                    count+=1
        assert count==15
        with zipfile.ZipFile(dest,'w') as out:
            for entry in src.infolist():
                if entry.filename=='manifest.json': data=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
                elif entry.filename=='ui/scoreboards.json': data=(json.dumps(ui,ensure_ascii=False,indent=2)+'\n').encode()
                else:data=src.read(entry)
                out.writestr(entry,data)
    print(dest,hashlib.sha256(dest.read_bytes()).hexdigest())

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: python3 build_hd_v4.py hd-v3.mcpack hd-v4.mcpack')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
