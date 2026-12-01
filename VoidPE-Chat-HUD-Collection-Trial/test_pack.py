#!/usr/bin/env python3
"""Checks byte preservation and changes, not Bedrock runtime behavior."""
from zipfile import ZipFile
import copy,json,sys
with ZipFile(sys.argv[1]) as a,ZipFile(sys.argv[2]) as b:
 assert a.testzip() is None and b.testzip() is None and set(a.namelist())==set(b.namelist())
 assert len(set(b.namelist()))==len(b.namelist())
 for n in a.namelist():
  if n not in {'manifest.json','ui/hud_screen.json'}:assert a.read(n)==b.read(n),n
 assert json.loads(b.read('manifest.json'))['header']['version']==[1,0,52]
 key='chat_grid_item/chat_background/chat_text';old=json.loads(a.read('ui/hud_screen.json'));new=json.loads(b.read('ui/hud_screen.json'));expected=copy.deepcopy(old)
 pics=expected[key]['modifications'][0]['value'];assert len(pics)==24
 for i,item in enumerate(pics,1):
  img=item[f'voidpe_inline_badge_{i:02}'];assert img.pop('visible') is False
  img['bindings']=[{'binding_name':'#chat_text','binding_type':'collection','binding_collection_name':'chat_text_grid'},
    {'binding_type':'view','source_property_name':f"(not ((#chat_text - '{chr(0xe300+i)}') = #chat_text))",'target_property_name':'#visible'}]
  assert img['offset']==[26,0] and a.read(img['texture']+'.png')==b.read(img['texture']+'.png')
 assert new==expected
print('Only HUD bindings and manifest changed; all sprites and open chat are byte-identical. Real client not tested.')
