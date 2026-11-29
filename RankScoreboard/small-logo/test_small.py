#!/usr/bin/env python3
"""Static package validation only, not a game-render test."""
from io import BytesIO
import json
from pathlib import Path
import sys
import zipfile
from PIL import Image
from build_small import make_ui,logo_png,digest,V4_SHA,IMAGE_SHA

pack,photo,out=map(Path,sys.argv[1:]);assert digest(pack.read_bytes())==V4_SHA and digest(photo.read_bytes())==IMAGE_SHA
with zipfile.ZipFile(pack) as old,zipfile.ZipFile(out) as new:
    assert new.testzip() is None and len(new.namelist())==len(set(new.namelist()))
    logo='textures/ui/voidpe_scoreboard_logo.png'
    assert set(new.namelist())==set(old.namelist())|{logo}
    for n in set(old.namelist())-{'manifest.json','ui/scoreboards.json'}:assert old.read(n)==new.read(n),n
    manifest=json.loads(new.read('manifest.json'));base=json.loads(old.read('manifest.json'))
    assert manifest['header']['uuid']==base['header']['uuid'] and manifest['header']['version']==[1,0,22]
    assert manifest['modules'][0]['uuid']==base['modules'][0]['uuid']
    ui=json.loads(new.read('ui/scoreboards.json'));assert ui==make_ui(json.loads(old.read('ui/scoreboards.json')))
    row=ui['scoreboard_sidebar_player']; assert row['size']==['100%cm',8]
    line=row['controls'][0]['line'];assert line['font_scale_factor']==0.8 and not any(b.get('target_property_name')=='#visible' for b in line['bindings'])
    images=[item for item in row['controls'] if next(iter(item)).startswith('rank_') and next(iter(item))!='rank_reserve']
    assert len(images)==15 and all(next(iter(i.values()))['size']==[38,10] for i in images)
    assert new.read(logo)==logo_png(photo.read_bytes())
    im=Image.open(BytesIO(new.read(logo)));assert im.size==(1014,282) and im.mode=='RGBA' and im.getchannel('A').getextrema()==(0,255)
print('Static pack/backup source/asset/JSON checks passed; Bedrock render NOT tested.')
