#!/usr/bin/env python3
"""Build the Bedrock test pack and full mapping from the previous integration.
Usage: build_bundle.py base.mcpack existing-lmtalisman-items.json
"""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import io,json,sys
R=Path(__file__).resolve().parent
base=Path(sys.argv[1]);mapping=json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
assert mapping['format_version']==2 and len(mapping['items']['minecraft:totem_of_undying'])==7
assert 'minecraft:player_head' not in mapping['items']
mapping['items']['minecraft:player_head']=[{'type':'legacy','custom_model_data':731001,'bedrock_identifier':'geyser_custom:lmenchanted_core','bedrock_options':{'icon':'lmenchanted_core','creative_category':'items'}}]
(R/'custom_mappings').mkdir(exist_ok=True)
(R/'custom_mappings/lmtalisman-items.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
pack=R/'VoidPE-LmTalisman-Core-1.0.61.mcpack'
with ZipFile(base) as src,ZipFile(pack,'w',ZIP_DEFLATED,compresslevel=9) as dst:
 for info in src.infolist():
  data=src.read(info.filename)
  if info.filename=='manifest.json':
   j=json.loads(data);assert j['header']['version']==[1,0,60];j['header']['version']=[1,0,61];j['header']['description']='Bedrock rank pack, LmTalisman icons and LMEnchanted core';j['modules'][0]['version']=[1,0,61];data=json.dumps(j,ensure_ascii=False,indent=2).encode()
  if info.filename=='textures/item_texture.json':
   j=json.loads(data);assert 'lmenchanted_core' not in j['texture_data'];j['texture_data']['lmenchanted_core']={'textures':'textures/items/lmenchanted/core'};data=json.dumps(j,ensure_ascii=False,indent=2).encode()
  dst.writestr(info,data)
 dst.write(R/'core.png','textures/items/lmenchanted/core.png')
with ZipFile(pack) as z:
 assert z.testzip() is None and z.read('textures/items/lmenchanted/core.png')==(R/'core.png').read_bytes()
 atlas=json.loads(z.read('textures/item_texture.json'));assert all(e['bedrock_options']['icon'] in atlas['texture_data'] for arr in mapping['items'].values() for e in arr)
for name in ('LMEnchanted-1.0.0-core-test.jar','README.txt'):
 assert (R/name).exists()
with ZipFile(R/'LMEnchanted-Core-test-bundle.zip','w',ZIP_DEFLATED,compresslevel=9) as z:
 z.write(R/'README.txt','УСТАНОВКА.txt');z.write(R/'LMEnchanted-1.0.0-core-test.jar','plugins/LMEnchanted-1.0.0-core-test.jar');z.write(R/'custom_mappings/lmtalisman-items.json','Geyser/custom_mappings/lmtalisman-items.json');z.write(pack,'Geyser/packs/'+pack.name)
with ZipFile(R/'LMEnchanted-Core-test-bundle.zip') as z:assert z.testzip() is None
print('Built pack and bundle; 7 original talisman entries and core mapping validated.')
