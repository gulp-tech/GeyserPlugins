#!/usr/bin/env python3
"""Checks only file/JSON differences; cannot verify in-game placement."""
from zipfile import ZipFile
import copy,json,sys
with ZipFile(sys.argv[1]) as old,ZipFile(sys.argv[2]) as new:
 assert old.testzip() is None and new.testzip() is None
 assert len(set(new.namelist()))==len(new.namelist()) and set(old.namelist())==set(new.namelist())
 changed={'manifest.json','ui/hud_screen.json','ui/chat_screen.json'}
 for n in old.namelist():
  if n not in changed:assert old.read(n)==new.read(n),n
 assert json.loads(new.read('manifest.json'))['header']['version']==[1,0,50]
 for name,key in [('ui/hud_screen.json','chat_grid_item/chat_background/chat_text'),('ui/chat_screen.json','messages_text/text')]:
  a=json.loads(old.read(name));b=json.loads(new.read(name));expected=copy.deepcopy(a)
  controls=expected[key]['modifications'][0]['value'][0]['voidpe_ruler']['controls']
  for i,entry in enumerate(controls,1):
   img=entry[f'voidpe_inline_badge_{i:02}'];img['anchor_from']='top_left';img['offset']=[27,-1]
   assert old.read(img['texture']+'.png')==new.read(img['texture']+'.png')
  assert b==expected,name
print('Only intended 24 image anchors/offsets and manifest changed. No Bedrock client test.')
