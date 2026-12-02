#!/usr/bin/env python3
"""Combine existing Bedrock assets. No Geyser item mappings are installed here."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,json,sys
EXPECTED=['09b8ec35d79efb6226a631564b7363cacd4f61427ee4482d9782d7964a715d4c','9892ea27b7979c4c03a6f85d55d592814a96ec392fe9c5824837d63e598955f1','13a27dce46315e37635ebe7f44a018db1885f9bce07978f54adc39fb71ed2899']
def build(paths,out):
 for p,sha in zip(paths,EXPECTED):assert hashlib.sha256(p.read_bytes()).hexdigest()==sha,p
 with ZipFile(paths[0]) as base,ZipFile(paths[1]) as sphere,ZipFile(paths[2]) as talisman:
  for z in (base,sphere,talisman):assert not z.testzip() and len(z.namelist())==len(set(z.namelist()))
  files={n:base.read(n) for n in base.namelist() if not n.endswith('/')}
  manifest=json.loads(files['manifest.json']);assert manifest['header']['version']==[1,0,58]
  manifest['header']['name']='VoidPE Talismans and Spheres - resource trial';manifest['header']['version']=[1,0,59]
  manifest['header']['description']='Base pack and item assets; Geyser mappings required separately'
  for mod in manifest['modules']:
   if mod.get('type')=='resources':mod['version']=[1,0,59]
  files['manifest.json']=json.dumps(manifest,indent=2,ensure_ascii=False).encode()
  entries={}
  for z in (sphere,talisman):
   atlas=json.loads(z.read('textures/item_texture.json'));assert atlas['texture_name']=='atlas.items'
   for key,value in atlas['texture_data'].items():
    assert key not in entries;entries[key]=value
   for n in z.namelist():
    if n.endswith('/') or n in ('manifest.json','pack_icon.png','textures/item_texture.json'):continue
    assert n not in files,n;files[n]=z.read(n)
  # Older mappings in main use talisman_<id>; keep original vt_ keys as well.
  for key,val in list(entries.items()):
   if key.startswith('vt_talisman_'):
    alias=key.removeprefix('vt_');assert alias not in entries;entries[alias]=val
  for val in entries.values():assert val['textures']+'.png' in files,val
  files['textures/item_texture.json']=json.dumps({'resource_pack_name':'geyser_custom','texture_name':'atlas.items','texture_data':entries},indent=2,ensure_ascii=False).encode()
  with ZipFile(out,'w',ZIP_DEFLATED,compresslevel=9) as dst:
   for name,data in files.items():dst.writestr(name,data)
if __name__=='__main__':
 if len(sys.argv)!=5:raise SystemExit('Usage: build.py base-1.0.58.mcpack VoidSpheres.mcpack VoidTalismans.mcpack out.mcpack')
 build([Path(x) for x in sys.argv[1:4]],Path(sys.argv[4]))
