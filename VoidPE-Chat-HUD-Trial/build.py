#!/usr/bin/env python3
"""Unverified HUD collection-binding test; uses 1.0.50's unchanged PNGs."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib,json,sys

EXPECTED='0821a077e606a6f348cdb9a1fc929e9be8cb92ecbfb4954ef700cdf87484e970'
MARKER='\ue400'

def build(src,dest):
 assert hashlib.sha256(src.read_bytes()).hexdigest()==EXPECTED
 with ZipFile(src) as old:
  assert old.testzip() is None and len(old.namelist())==len(set(old.namelist()))
  m=json.loads(old.read('manifest.json'));assert m['header']['version']==[1,0,50]
  m['header']['name']='VoidPE Inline HUD Test'
  m['header']['description']='Temporary chat alignment and HUD test; textures unchanged'
  m['header']['version']=[1,0,51]
  for mod in m['modules']:
   if mod.get('type')=='resources':mod['version']=[1,0,51]
  hud=json.loads(old.read('ui/hud_screen.json'));h=hud['chat_grid_item/chat_background/chat_text']
  items=h['modifications'][0]['value'];assert len(items)==1
  ruler=items[0]['voidpe_ruler'];pics=ruler['controls'];assert len(pics)==24
  for n,item in enumerate(pics,1):
   img=item[f'voidpe_inline_badge_{n:02}'];assert img['offset']==[27,-1]
   img['offset']=[26,0]
   ch=chr(0xe300+n)
   found=lambda marker: f"(not ((#vpe_raw - '{marker}') = #vpe_raw))"
   img['bindings']=[{'binding_name':'#chat_text','binding_name_override':'#vpe_raw',
       'binding_type':'collection','binding_collection_name':'chat_text_grid','binding_condition':'once'},
       {'binding_type':'view','source_property_name':f'({found(MARKER)} and {found(ch)})',
       'target_property_name':'#visible'}]
  # Move images out of the invisible ruler. The HUD collection is now read by
  # each image, the same data source previously shown by the COL diagnostic.
  # This avoids requiring children to resolve a hidden ruler's property bag.
  h['modifications'][0]['value']=pics
  chat=json.loads(old.read('ui/chat_screen.json'));r=chat['messages_text/text']['modifications'][0]['value'][0]['voidpe_ruler']
  for n,item in enumerate(r['controls'],1):
   img=item[f'voidpe_inline_badge_{n:02}'];assert img['offset']==[27,-1];img['offset']=[26,0]
  with ZipFile(dest,'w',ZIP_DEFLATED,compresslevel=9) as out:
   for entry in old.infolist():
    if entry.filename=='manifest.json':data=json.dumps(m,ensure_ascii=False,indent=2).encode()
    elif entry.filename=='ui/hud_screen.json':data=json.dumps(hud,ensure_ascii=False,indent=2).encode()
    elif entry.filename=='ui/chat_screen.json':data=json.dumps(chat,ensure_ascii=False,indent=2).encode()
    else:data=old.read(entry)
    out.writestr(entry,data)
if __name__=='__main__':
 if len(sys.argv)!=3:raise SystemExit('Usage: build.py 1.0.50.mcpack result.mcpack')
 build(Path(sys.argv[1]),Path(sys.argv[2]))
