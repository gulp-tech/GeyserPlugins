#!/usr/bin/env python3
"""Compare only intended menu changes; usage python test_menus.py MAPPING_JSON PACK_MCPACK."""
import json, re, sys, zipfile
from pathlib import Path
import yaml

class UniqueLoader(yaml.SafeLoader): pass
def unique(loader,node,deep=False):
 result={}
 for k,v in loader.construct_pairs(node,deep=deep):
  if k in result:raise ValueError('duplicate key: '+str(k))
  result[k]=v
 return result
UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,unique)
root=Path(__file__).parent
def load(p):return yaml.load((root/p).read_text(encoding='utf8'),Loader=UniqueLoader)
base,new=load('originals/talisman.yml'),load('talisman.yml')
oldshop,shop=load('originals/shop.yml'),load('shop.yml')
ids={'rock':730001,'krait':730002,'dionysus':730003,'pufferfish':730004,'cobra':730005,'aegis':730006,'rocket':730007}
assert base.keys()==new.keys() and all(base[k]==new[k] for k in base if k!='items')
assert base['items'].keys()==new['items'].keys();found={}
for name,old in base['items'].items():
 out=new['items'][name].copy();commands=old.get('left_click_commands',[])
 tokens=[re.fullmatch(r'\[console\] talisman give %player_name% talisman ([a-z]+) 1',s) for s in commands];tokens=[m for m in tokens if m]
 if tokens:
  assert len(tokens)==1;key=tokens[0].group(1);assert out.pop('model_data')==ids[key];found[key]=name
 assert out==old,name
assert set(found)==set(ids)
assert oldshop.keys()==shop.keys() and all(oldshop[k]==shop[k] for k in oldshop if k!='items')
assert oldshop['items'].keys()==shop['items'].keys()
for name,old in oldshop['items'].items():
 out=shop['items'][name].copy()
 if name=='Талисманы /talismanshop':
  assert out.pop('model_data')==730001
  assert out['click_commands']==['[sound] ITEM_BOOK_PAGE_TURN','[openguimenu] talisman']
  out['click_commands']=old['click_commands']
 assert out==old,name
assert shop['items']['Шарики /shars']==oldshop['items']['Шарики /shars']
for menu in (new,shop):
 slots=[slot for item in menu['items'].values() for slot in item.get('slots',[])]
 assert len(slots)==len(set(slots)) and all(0<=s<menu['size'] for s in slots)
if len(sys.argv)==3:
 mapping=json.loads(Path(sys.argv[1]).read_text());entries=mapping['items']['minecraft:totem_of_undying']
 with zipfile.ZipFile(sys.argv[2]) as z:
  assert z.testzip() is None;atlas=json.loads(z.read('textures/item_texture.json'))['texture_data']
  for key,cmd in ids.items():
   matching=[e for e in entries if e['custom_model_data']==cmd];assert len(matching)==1
   entry=matching[0];icon=(entry.get('bedrock_options') or entry)['icon'];assert icon=='lm_talisman_'+key
   assert atlas[icon]['textures']+'.png' in z.namelist()
else:raise SystemExit('Usage: python test_menus.py MAPPING_JSON PACK_MCPACK')
print('PASS: seven icon IDs match existing Geyser mapping and pack; all prices, purchase commands, slots, sphere section and other items preserved')
