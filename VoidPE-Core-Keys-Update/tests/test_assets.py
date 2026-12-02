#!/usr/bin/env python3
"""Static regression audit. Requires PyYAML and Pillow."""
from pathlib import Path
from zipfile import ZipFile
from PIL import Image
import copy,io,json,sys,yaml
r=Path(__file__).resolve().parents[1]
base=Path(sys.argv[1]);old_mapping=Path(sys.argv[2]);old_menu=Path(sys.argv[3]);source_pack=Path(sys.argv[4])
old=json.loads(old_mapping.read_text(encoding='utf-8'));m=json.loads((r/'Geyser/custom_mappings/lmtalisman-items.json').read_text(encoding='utf-8'))
assert m['format_version']==1 and len(m['items']['minecraft:totem_of_undying'])==7
for mat,items in old['items'].items():
 assert len(items)==len(m['items'][mat])
 for original,new in zip(items,m['items'][mat]):
  assert new['name']=='%s'%original['bedrock_identifier'].split(':')[1]
  assert new['custom_model_data']==original['custom_model_data'] and new['icon']==original['bedrock_options']['icon']
  assert new['allow_offhand']==original['bedrock_options'].get('allow_offhand',False)
core=m['items']['minecraft:player_head'][0];assert core['texture_size']==64 and core['custom_model_data']==731001
keys=m['items']['minecraft:tripwire_hook'];assert [e['custom_model_data'] for e in keys]==[732001,732002,732003,732004]
menu=yaml.safe_load(old_menu.read_text(encoding='utf-8'));result=yaml.safe_load((r/'DeluxeMenus/gui_menus/keys_shop.yml').read_text(encoding='utf-8'));expected=copy.deepcopy(menu)
for label,cmd in zip(['Ключ Талисманов','Ключ Ресурсов','Ключ Сфер','Ключ Зелий'],[732001,732002,732003,732004]):expected['items'][label]['material']='TRIPWIRE_HOOK';expected['items'][label]['model_data']=cmd
assert result==expected
out=r/'Geyser/packs/VoidPE-Core-Keys-1.0.62.mcpack'
with ZipFile(base) as a,ZipFile(out) as b,ZipFile(source_pack) as source:
 assert a.testzip() is None and b.testzip() is None
 changed={'manifest.json','textures/item_texture.json','textures/items/lmenchanted/core.png'}
 assert all(a.read(name)==b.read(name) for name in a.namelist() if name not in changed)
 b_manifest=json.loads(b.read('manifest.json'));a_manifest=json.loads(a.read('manifest.json'))
 assert a_manifest['header']['uuid']==b_manifest['header']['uuid'] and b_manifest['header']['version']==[1,0,62]
 for kind,src in [('talisman','talisman'),('resource','resource'),('sphere','sphere'),('potion','enchant')]:
  name=next(x for x in source.namelist() if x.endswith('/textures/custom_items/cases/case_key_'+src+'.png'))
  assert b.read('textures/items/lm_keys/'+kind+'.png')==source.read(name)
 core=Image.open(io.BytesIO(b.read('textures/items/lmenchanted/core.png'))).convert('RGBA');assert core.size==(64,64)
 assert all(core.getpixel(pt)[3]==0 for pt in [(0,0),(0,63),(63,0),(63,63)])
 print('Static checks passed: menu unchanged except 4 models, same seven talisman mappings, four pixel-exact 16px keys, 64px core with transparency, pack contents preserved.')
