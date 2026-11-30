#!/usr/bin/env python3
"""Shift existing rank sprite by four UI units; input v1.0.36 mcpack."""
from pathlib import Path
import json,sys,zipfile
out=Path(__file__).resolve().parent/'VoidPE-Scoreboard-Gap.mcpack'
with zipfile.ZipFile(sys.argv[1]) as src:
 assert src.testzip() is None and len(set(src.namelist()))==len(src.namelist())
 manifest=json.loads(src.read('manifest.json'))
 assert manifest['header']['uuid']=='df95d9cd-4ced-4df6-857b-076208716b69' and manifest['header']['version']==[1,0,36]
 manifest['header']['version']=[1,0,37];manifest['header']['name']='VoidPE Scoreboard Gap Test'
 for module in manifest['modules']:
  if module.get('type')=='resources':module['version']=[1,0,37]
 ui=json.loads(src.read('ui/scoreboards.json'));n=0
 for item in ui['scoreboard_sidebar_player']['controls']:
  for name,ctrl in item.items():
   if name.startswith('lavamine_rank_') and name!='lavamine_rank_reserve':
    assert ctrl['offset']==[32,-1] and ctrl['size']==[42,11]
    ctrl['offset']=[36,-1];n+=1
 assert n==24
 changes={'manifest.json':json.dumps(manifest,ensure_ascii=False,indent=2).encode(),'ui/scoreboards.json':json.dumps(ui,ensure_ascii=False,indent=2).encode()}
 with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as dst:
  for info in src.infolist():dst.writestr(info.filename,changes.get(info.filename,src.read(info)))
print(out)
