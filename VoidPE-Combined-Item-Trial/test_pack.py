#!/usr/bin/env python3
from zipfile import ZipFile
import json,sys
with ZipFile(sys.argv[1]) as base,ZipFile(sys.argv[2]) as spheres,ZipFile(sys.argv[3]) as tal,ZipFile(sys.argv[4]) as out:
 for z in (base,spheres,tal,out):assert not z.testzip() and len(z.namelist())==len(set(z.namelist()))
 assert json.loads(out.read('manifest.json'))['header']['version']==[1,0,59]
 for n in base.namelist():
  if n!='manifest.json' and not n.endswith('/'):assert out.read(n)==base.read(n),n
 for z in (spheres,tal):
  for n in z.namelist():
   if not n.endswith('/') and n not in ('manifest.json','pack_icon.png','textures/item_texture.json'):assert out.read(n)==z.read(n),n
 items=json.loads(out.read('textures/item_texture.json'))['texture_data']
 for i in range(1,5):assert f'sphere{i}' in items
 for n,v in items.items():assert v['textures']+'.png' in out.namelist(),n
 for n in list(items):
  if n.startswith('vt_talisman_'):assert items[n]==items[n[3:]]
 for n in out.namelist():
  if n.endswith('.json'):json.loads(out.read(n))
print('ZIP, JSON, item textures, atlas references, and unchanged old assets verified. No Geyser/client runtime test.')
