#!/usr/bin/env python3
"""Archive and source structure tests only; not a Bedrock client test."""
from zipfile import ZipFile
import copy,json,sys
with ZipFile(sys.argv[1]) as a,ZipFile(sys.argv[2]) as b:
 assert a.testzip() is None and b.testzip() is None and set(a.namelist())==set(b.namelist())
 assert len(set(b.namelist()))==len(b.namelist())
 for n in a.namelist():
  if n not in {'manifest.json','ui/hud_screen.json','ui/chat_screen.json'}:assert a.read(n)==b.read(n),n
 assert json.loads(b.read('manifest.json'))['header']['version']==[1,0,51]
 key='chat_grid_item/chat_background/chat_text';oldhud=json.loads(a.read('ui/hud_screen.json'));hud=json.loads(b.read('ui/hud_screen.json'))
 prev=oldhud[key]['modifications'][0]['value'][0]['voidpe_ruler']['controls'];pics=hud[key]['modifications'][0]['value'];assert len(pics)==24
 for n,entry in enumerate(pics,1):
  name=f'voidpe_inline_badge_{n:02}';pic=entry[name];old=prev[n-1][name]
  for k in old:
   if k not in ('offset','bindings'):assert old[k]==pic[k],(n,k)
  assert pic['offset']==[26,0] and pic['bindings'][0]=={'binding_name':'#chat_text','binding_name_override':'#vpe_raw','binding_type':'collection','binding_collection_name':'chat_text_grid','binding_condition':'once'}
  assert pic['bindings'][1]['target_property_name']=='#visible' and chr(0xe300+n) in pic['bindings'][1]['source_property_name'] and '\ue400' in pic['bindings'][1]['source_property_name']
  assert a.read(pic['texture']+'.png')==b.read(pic['texture']+'.png')
 oldcopy=copy.deepcopy(oldhud);oldcopy[key]['modifications'][0]['value']=pics;assert oldcopy==hud
 key='messages_text/text';oldchat=json.loads(a.read('ui/chat_screen.json'));chat=json.loads(b.read('ui/chat_screen.json'));r=oldchat[key]['modifications'][0]['value'][0]['voidpe_ruler']
 for n,entry in enumerate(r['controls'],1):entry[f'voidpe_inline_badge_{n:02}']['offset']=[26,0]
 assert oldchat==chat
print('Archive, exact images, offsets and direct HUD bindings OK. Runtime not tested.')
