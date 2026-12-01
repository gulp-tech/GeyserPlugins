#!/usr/bin/env python3
"""Fixed-offset placement test for the shown no-clan line, not a dynamic fix.

Only image anchor/offset properties and manifest are changed from 1.0.48.
Requires the same ChatEx config as 1.0.48.
"""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,json,sys
EXPECTED='a27d132ee76a6082534a9bd0530d718392e4a17707e51d9fe2400275adc0b536'
X=27

def build(src,dest):
 assert hashlib.sha256(src.read_bytes()).hexdigest()==EXPECTED
 with ZipFile(src) as old:
  assert old.testzip() is None and len(old.namelist())==len(set(old.namelist()))
  manifest=json.loads(old.read('manifest.json'));assert manifest['header']['version']==[1,0,48]
  manifest['header']['name']='VoidPE Chat Fixed Offset Test'
  manifest['header']['description']='Temporary no-clan placement test; textures unchanged'
  manifest['header']['version']=[1,0,50]
  for m in manifest['modules']:
   if m.get('type')=='resources':m['version']=[1,0,50]
  screens={'ui/hud_screen.json':'chat_grid_item/chat_background/chat_text','ui/chat_screen.json':'messages_text/text'}
  uis={}
  for name,key in screens.items():
   ui=json.loads(old.read(name));r=ui[key]['modifications'][0]['value'][0]['voidpe_ruler'];assert len(r['controls'])==24
   for i,entry in enumerate(r['controls'],1):
    img=entry[f'voidpe_inline_badge_{i:02}'];assert img['anchor_from']=='top_right' and img['anchor_to']=='top_left' and img['offset']==[0,-1]
    img['anchor_from']='top_left';img['offset']=[X,-1]
   uis[name]=json.dumps(ui,ensure_ascii=False,indent=2).encode()
  with ZipFile(dest,'w',ZIP_DEFLATED,compresslevel=9) as out:
   for entry in old.infolist():
    if entry.filename=='manifest.json':data=json.dumps(manifest,ensure_ascii=False,indent=2).encode()
    elif entry.filename in uis:data=uis[entry.filename]
    else:data=old.read(entry)
    out.writestr(entry,data)
if __name__=='__main__':
 if len(sys.argv)!=3:raise SystemExit('Usage: build.py 1.0.48.mcpack result.mcpack')
 build(Path(sys.argv[1]),Path(sys.argv[2]))
