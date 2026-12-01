#!/usr/bin/env python3
from zipfile import ZipFile
import copy,json,sys
with ZipFile(sys.argv[1]) as a,ZipFile(sys.argv[2]) as b:
 assert a.testzip() is None and b.testzip() is None and set(a.namelist())==set(b.namelist()) and len(b.namelist())==len(set(b.namelist()))
 for n in a.namelist():
  if n not in {'manifest.json','ui/hud_screen.json'}:assert a.read(n)==b.read(n),n
 assert json.loads(b.read('manifest.json'))['header']['version']==[1,0,53]
 key='chat_grid_item/chat_background/chat_text';old=json.loads(a.read('ui/hud_screen.json'));new=json.loads(b.read('ui/hud_screen.json'));base=old[key]['modifications'][0]['value'];items=new[key]['modifications'][0]['value'];assert len(base)==24 and len(items)==25
 label=items[0]['voidpe_hud_source'];assert label['text']=='#text' and label['alpha']==0 and label['bindings'][0]['binding_collection_name']=='chat_text_grid'
 for i in range(1,25):
  name=f'voidpe_inline_badge_{i:02}';prev=copy.deepcopy(base[i-1][name]);img=items[i][name]
  prev['visible']=False;prev['bindings']=img['bindings'];assert prev==img
  v=img['bindings'][0];assert v['source_control_name']=='voidpe_hud_source' and v['resolve_sibling_scope'] is True and chr(0xe300+i) in v['source_property_name'] and chr(0xe400) in v['source_property_name']
  assert a.read(img['texture']+'.png')==b.read(img['texture']+'.png')
 old[key]['modifications'][0]['value']=items;assert old==new
print('Archive, bindings, and unchanged assets verified. Not tested in Bedrock.')
