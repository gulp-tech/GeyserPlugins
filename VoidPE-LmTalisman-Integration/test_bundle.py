#!/usr/bin/env python3
"""File/consistency tests, not a server/client test. Requires PyYAML."""
from pathlib import Path
import base64,json,sys,zipfile
import yaml
from build import IDS
r=Path(__file__).resolve().parent
conf=yaml.safe_load((r/'LmTalisman/config.yml').read_text())
menu=yaml.safe_load((r/'DeluxeMenus/talisman.yml').read_text());sm=yaml.safe_load((r/'DeluxeMenus/sfr.yml').read_text())
items=json.loads((r/'custom_mappings/lmtalisman-items.json').read_text());skulls=json.loads((r/'custom_mappings/lmtalisman-skulls.json').read_text())
with zipfile.ZipFile(r/'packs/VoidPE-LmTalisman-test.mcpack') as z,zipfile.ZipFile(sys.argv[1]) as base:
 assert not z.testzip() and len(z.namelist())==len(set(z.namelist()))
 assert json.loads(z.read('manifest.json'))['header']['version']==[1,0,60]
 for n in base.namelist():
  if n!='manifest.json' and not n.endswith('/'):assert base.read(n)==z.read(n),n
 atlas=json.loads(z.read('textures/item_texture.json'))['texture_data'];assert len(atlas)==7
 defs=items['items']['minecraft:totem_of_undying'];assert len(defs)==7
 for entry in defs:
  name=entry['bedrock_identifier'].removeprefix('geyser_custom:lm_');cmd=IDS[name][1]
  assert entry['type']=='legacy' and entry['custom_model_data']==cmd and entry['bedrock_options']['allow_offhand']
  icon=entry['bedrock_options']['icon'];assert atlas[icon]['textures']+'.png' in z.namelist()
  assert all(v['custom_model_data']==cmd for v in conf['talismans'][name].values())
  offers=[it for it in menu['items'].values() if any(' talisman '+name+' 1' in x for x in it.get('left_click_commands',[]))];assert len(offers)==1 and offers[0]['model_data']==cmd
  assert z.read(atlas[icon]['textures']+'.png').startswith(b'\x89PNG\r\n\x1a\n')
 assert len(skulls['skulls']['profile'])==5 and len(set(skulls['skulls']['profile']))==5
 for name,levels in conf['spheres'].items():
  profile=levels[1]['texture'];assert profile in skulls['skulls']['profile'];assert all(v['texture']==profile for v in levels.values())
  assert 'textures' in json.loads(base64.b64decode(profile))
  offers=[it for it in sm['items'].values() if any(' sphere '+name+' ' in x for x in it.get('left_click_commands',[]))];assert len(offers)==2
  assert all(it['material']=='basehead-'+profile for it in offers)
 for doc in (menu,sm):
  slots=[]
  for item in doc['items'].values():slots.extend(item.get('slots',[]))
  assert len(set(slots))==len(slots) and all(0<=s<doc['size'] for s in slots)
print('Verified archive, 7 CMDs, menu/texture matches, 5 head profiles, slot uniqueness and base preservation. No Geyser, Paper, GUI or Bedrock runtime test.')
