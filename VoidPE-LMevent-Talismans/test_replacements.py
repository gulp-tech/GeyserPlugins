#!/usr/bin/env python3
"""Audit eight replacement files vs supplied original loot and LmTalisman config; no runtime test."""
from pathlib import Path
import copy,re,sys,yaml
from build import SHA,TEMPLATES,tagged
src=Path(sys.argv[1]);config=yaml.safe_load(Path(sys.argv[2]).read_text(encoding='utf-8'));output=Path(__file__).parent/'loot'
total=0
for name in SHA:
 original=yaml.safe_load((src/name).read_text(encoding='utf-8'));new=yaml.safe_load((output/name).read_text(encoding='utf-8'));assert set(original['loot'])==set(new['loot'])
 for tier,entries in original['loot'].items():
  assert set(entries)==set(new['loot'][tier])
  for slot,record in entries.items():
   id=tagged(record.get('item',{})) if isinstance(record,dict) else None
   actual=new['loot'][tier][slot]
   if not id:assert actual==record,(name,tier,slot);continue
   total+=1;assert {k:v for k,v in actual.items() if k!='item'}=={k:v for k,v in record.items() if k!='item'}
   item=actual['item'];assert tagged(item)==id
   assert item['count']==1 and item['components']['minecraft:custom_model_data']==f"{{floats:[{TEMPLATES[id][3]}.0f]}}"
   # Source template is an actual serialized level-1 plugin item.
   fn,rarity,key,_=TEMPLATES[id];source=yaml.safe_load((src/fn).read_text(encoding='utf-8'))['loot'][rarity][key]['item'];expected=copy.deepcopy(source)
   expected['components']['minecraft:custom_model_data']=f"{{floats:[{TEMPLATES[id][3]}.0f]}}";assert item==expected
   attrs=item['components']['minecraft:attribute_modifiers']
   matches=re.findall(r'\{amount:([-\d.]+)d,id:"[^"]+",operation:"([^"]+)",slot:"([^"]+)",type:"minecraft:([^"]+)"\}',attrs)
   actual_attrs={t:(float(n),o,s) for n,o,s,t in matches};want={}
   for k,v in config['talismans'][id][1]['attributes'].items():
    attr=k.removeprefix('GENERIC_').lower();op={'ADD_NUMBER':'add_value','ADD_SCALAR':'add_multiplied_base','MULTIPLY_SCALAR_1':'add_multiplied_total'}[v['operation']];want[attr]=(float(v['amount']),op,v['slot'].replace('_','').lower())
   assert actual_attrs==want,(id,actual_attrs,want)
assert total==36,total
print('36 tagged level-1 replacements validated; per-entry chance, all non-talisman data and five template attributes preserved. No Paper/Geyser runtime test.')
