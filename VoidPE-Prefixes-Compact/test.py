#!/usr/bin/env python3
"""Static checks; pass original pack as argument. Requires Pillow."""
from io import BytesIO
from pathlib import Path
import json,sys,zipfile
from PIL import Image

old_path=Path(sys.argv[1]);new_path=Path(__file__).resolve().parent/'VoidPE-Prefixes-Compact.mcpack'
with zipfile.ZipFile(old_path) as old,zipfile.ZipFile(new_path) as new:
 assert new.testzip() is None and old.testzip() is None
 assert len(set(new.namelist()))==len(new.namelist()) and set(new.namelist())==set(old.namelist())
 modified={'manifest.json','ui/scoreboards.json','font/glyph_E3.png'}
 for n in old.namelist():
  if n not in modified:assert old.read(n)==new.read(n),n
 old_manifest=json.loads(old.read('manifest.json'));manifest=json.loads(new.read('manifest.json'))
 assert manifest['header']['uuid']==old_manifest['header']['uuid'] and manifest['header']['version']==[1,0,34]
 old_ui=json.loads(old.read('ui/scoreboards.json'));ui=json.loads(new.read('ui/scoreboards.json'))
 count=0
 for item in ui['scoreboard_sidebar_player']['controls']:
  for name,control in item.items():
   if name.startswith('lavamine_rank_') and name!='lavamine_rank_reserve':
    assert control['size']==[42,11] and control['offset']==[29,-1]
    control['offset']=[36,-1];count+=1
 assert count==24 and ui==old_ui
 atlas=Image.open(BytesIO(new.read('font/glyph_E3.png'))).convert('RGBA');assert atlas.size==(2048,2048)
 for i in range(256):
  x=(i%16)*128;y=(i//16)*128;box=atlas.crop((x,y,x+128,y+128)).getchannel('A').getbbox()
  if 1<=i<=24:assert box and box[2]<=48 and box[1]>=58 and box[3]<=70,(i,box)
  else:assert box is None,i
 print('OK: 24 compact glyphs, unchanged sprites, no default glyph; scoreboard offsets, manifest, other pack assets verified. No client test.')
