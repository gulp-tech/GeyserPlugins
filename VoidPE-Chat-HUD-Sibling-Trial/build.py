#!/usr/bin/env python3
"""HUD sibling-label binding experiment; does not alter open chat or textures."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,json,sys

EXPECTED='db7c2a90209ba8ecaf2b1088516dd984beea5caa8f3d8a1f3a12f5a7ed264f57'
def build(src,dest):
 assert hashlib.sha256(src.read_bytes()).hexdigest()==EXPECTED
 with ZipFile(src) as old:
  assert old.testzip() is None and len(old.namelist())==len(set(old.namelist()))
  m=json.loads(old.read('manifest.json'));assert m['header']['version']==[1,0,52]
  m['header']['name']='VoidPE HUD Sibling Binding Test'
  m['header']['description']='HUD badge visibility experiment; open chat and textures unchanged'
  m['header']['version']=[1,0,53]
  for mod in m['modules']:
   if mod.get('type')=='resources':mod['version']=[1,0,53]
  hud=json.loads(old.read('ui/hud_screen.json'));controls=hud['chat_grid_item/chat_background/chat_text']['modifications'][0]['value']
  assert len(controls)==24
  # This label uses exactly the collection -> #text path shown by diagnostic 1.0.44.
  # It remains visible for updates, but transparent and zero-sized.
  label={'voidpe_hud_source':{'type':'label','text':'#text','localize':False,
    'size':[0,0],'alpha':0,'anchor_from':'top_left','anchor_to':'top_left',
    'bindings':[{'binding_name':'#chat_text','binding_name_override':'#text',
    'binding_type':'collection','binding_collection_name':'chat_text_grid','binding_condition':'once'}]}}
  for n,item in enumerate(controls,1):
   img=item[f'voidpe_inline_badge_{n:02}'];ch=chr(0xe300+n)
   img['visible']=False
   # Never show any default image if the source does not initialize. Require both
   # marker and specific rank, unlike 1.0.52 that displayed STAR on every line.
   match=lambda s:f"(not ((#text - '{s}') = #text))"
   img['bindings']=[{'binding_type':'view','source_control_name':'voidpe_hud_source',
     'resolve_sibling_scope':True,'source_property_name':f'({match(chr(0xe400))} and {match(ch)})',
     'target_property_name':'#visible'}]
  controls.insert(0,label)
  with ZipFile(dest,'w',ZIP_DEFLATED,compresslevel=9) as out:
   for entry in old.infolist():
    if entry.filename=='manifest.json':data=json.dumps(m,ensure_ascii=False,indent=2).encode()
    elif entry.filename=='ui/hud_screen.json':data=json.dumps(hud,ensure_ascii=False,indent=2).encode()
    else:data=old.read(entry)
    out.writestr(entry,data)
if __name__=='__main__':
 if len(sys.argv)!=3:raise SystemExit('Usage: build.py 1.0.52.mcpack result.mcpack')
 build(Path(sys.argv[1]),Path(sys.argv[2]))
