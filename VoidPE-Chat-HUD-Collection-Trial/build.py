#!/usr/bin/env python3
"""Experimental HUD-only change, matching scoreboard's collection/view pattern.

Unverified in Minecraft. Based on exact 1.0.51; open-chat UI and every image
remain byte-for-byte unchanged.
"""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,json,sys

EXPECTED='3640e610a91ce8a2e5dfba4c3a84edf649d5e82d16c58f5051817f1c9b577271'

def build(src,dest):
 assert hashlib.sha256(src.read_bytes()).hexdigest()==EXPECTED
 with ZipFile(src) as old:
  assert old.testzip() is None and len(old.namelist())==len(set(old.namelist()))
  m=json.loads(old.read('manifest.json'));assert m['header']['version']==[1,0,51]
  m['header']['name']='VoidPE HUD Collection Pattern Test'
  m['header']['description']='HUD-only visibility test; open chat and images unchanged'
  m['header']['version']=[1,0,52]
  for mod in m['modules']:
   if mod.get('type')=='resources':mod['version']=[1,0,52]
  hud=json.loads(old.read('ui/hud_screen.json'));h=hud['chat_grid_item/chat_background/chat_text']
  controls=h['modifications'][0]['value'];assert len(controls)==24
  for n,item in enumerate(controls,1):
   img=item[f'voidpe_inline_badge_{n:02}'];assert img['visible'] is False
   assert img['bindings'][0]['binding_collection_name']=='chat_text_grid'
   del img['visible']
   ch=chr(0xe300+n)
   img['bindings']=[{'binding_name':'#chat_text','binding_type':'collection',
                      'binding_collection_name':'chat_text_grid'},
                    {'binding_type':'view',
                     'source_property_name':f"(not ((#chat_text - '{ch}') = #chat_text))",
                     'target_property_name':'#visible'}]
  with ZipFile(dest,'w',ZIP_DEFLATED,compresslevel=9) as out:
   for entry in old.infolist():
    if entry.filename=='manifest.json':data=json.dumps(m,ensure_ascii=False,indent=2).encode()
    elif entry.filename=='ui/hud_screen.json':data=json.dumps(hud,ensure_ascii=False,indent=2).encode()
    else:data=old.read(entry)
    out.writestr(entry,data)

if __name__=='__main__':
 if len(sys.argv)!=3:raise SystemExit('Usage: build.py 1.0.51.mcpack result.mcpack')
 build(Path(sys.argv[1]),Path(sys.argv[2]))
