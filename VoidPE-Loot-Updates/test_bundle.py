#!/usr/bin/env python3
"""Independent semantic comparisons against uploaded stash and prior event output."""
from pathlib import Path
import copy,json,re,sys,yaml
from build import CMD,EVENTS,info
root=Path(__file__).parent;stash=Path(sys.argv[1]);old_events=Path(sys.argv[2]);config=Path(sys.argv[3]);mapping=Path(sys.argv[4])
old=yaml.safe_load(stash.read_text(encoding='utf-8'));new=yaml.safe_load((root/'LMstash/data.yml').read_text(encoding='utf-8'));reverted=copy.deepcopy(new);seen=[]
for tier,items in old['loot'].items():
 for slot,entry in items.items():
  item=entry['item'];tag=info(item)
  if tag and tag[0]=='talisman':
   comp=reverted['loot'][tier][slot]['item']['components'];assert comp.pop('minecraft:custom_model_data')==f'{{floats:[{CMD[tag[1]]}.0f]}}';seen.append((tag,slot))
assert len(seen)==7 and reverted==old
assert new['cases']==old['cases'] and new['loot']['sphere']==old['loot']['sphere']
total=0;talismans=0
for name,n in EVENTS.items():
 before=yaml.safe_load((old_events/name).read_text(encoding='utf-8'));after=yaml.safe_load((root/'LMevent/loot'/name).read_text(encoding='utf-8'));rev=copy.deepcopy(after);count=0
 for tier,items in before['loot'].items():
  for slot,record in items.items():
   item=record.get('item',{}) if isinstance(record,dict) else {};c=item.get('components',{}) if isinstance(item,dict) else {};data=c.get('minecraft:custom_data','')
   if 'lmenchanted:upgrade_core' in data:
    assert rev['loot'][tier][slot]['item']['components'].pop('minecraft:custom_model_data')=='{floats:[731001.0f]}'
    assert item['id']=='minecraft:player_head' and item['count']==64;count+=1
   tag=info(item) if item else None
   if tag and tag[0]=='talisman':
    assert c['minecraft:custom_model_data']==f'{{floats:[{CMD[tag[1]]}.0f]}}';talismans+=1
 assert count==n and rev==before,name;total+=count
assert total==9 and talismans==36
print('Audit passed: 7 LMstash talismans; 10 unchanged spheres; 9 event cores; prior 36 event talismans. YAML reverts exactly to inputs.')
