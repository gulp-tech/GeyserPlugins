#!/usr/bin/env python3
"""Prepare loot from the exact uploaded revision; PyYAML is required.
Usage: build.py <original-LMstash-data.yml> <previous-event-loot-dir> <LmTalisman-config.yml> <skull-mapping.json>
The previous event loot dir must be the published, already-tested 36-talisman
replacement from VoidPE-LMevent-Talismans. No live server files are read.
"""
from pathlib import Path
import copy,hashlib,json,re,sys,yaml
ROOT=Path(__file__).resolve().parent
STASH_SHA='a9e13d03185e686951832dd65791266f6f92e764af0797fb80fe49efc1341254'
CMD={'rock':730001,'krait':730002,'dionysus':730003,'pufferfish':730004,'cobra':730005,'aegis':730006,'rocket':730007}
EVENTS={'anomaly.yml':1,'capsule.yml':1,'firencore.yml':1,'meteorite.yml':1,'mistic.yml':2,'pvp_deadly.yml':1,'shulker.yml':1,'sunstrike.yml':1}

def getnode(n,key):return next(v for k,v in n.value if k.value==str(key))
def info(item):
 comp=item.get('components',{});data=comp.get('minecraft:custom_data','')
 kind=re.search(r'"lmtalisman:item_type":"([^"]+)"',data);name=re.search(r'"lmtalisman:talisman_id":"([^"]+)"',data);level=re.search(r'"lmtalisman:item_level":(\d+)',data)
 return (kind.group(1),name.group(1),int(level.group(1))) if kind and name and level else None

def apply(text,select):
 doc=yaml.safe_load(text);expected=copy.deepcopy(doc);node=yaml.compose(text);lines=text.splitlines(keepends=True);changes=[]
 for tier,items in doc.get('loot',{}).items():
  for slot,record in items.items():
   if not isinstance(record,dict) or 'item' not in record:continue
   item=record['item'];cmd=select(tier,slot,item)
   if cmd is None:continue
   comp=item['components'];assert 'minecraft:custom_model_data' not in comp,(tier,slot)
   n=getnode(getnode(getnode(getnode(getnode(node,'loot'),tier),slot),'item'),'components')
   insert=n.start_mark.line;assert lines[insert].startswith('          minecraft:')
   changes.append((insert,f"          minecraft:custom_model_data: '{{floats:[{cmd}.0f]}}'\n"))
   expected['loot'][tier][slot]['item']['components']['minecraft:custom_model_data']=f'{{floats:[{cmd}.0f]}}'
 for pos,line in sorted(changes,reverse=True):lines.insert(pos,line)
 result=''.join(lines);assert yaml.safe_load(result)==expected
 return result,len(changes),doc,expected

def attr_matches(item,level):
 attrs=item['components']['minecraft:attribute_modifiers'];found=re.findall(r'\{amount:([-\d.]+)d,id:"[^"]+",operation:"([^"]+)",slot:"([^"]+)",type:"minecraft:([^"]+)"\}',attrs)
 actual={typ:(float(amt),op,slot) for amt,op,slot,typ in found};wanted={}
 for key,val in level['attributes'].items():
  op={'ADD_NUMBER':'add_value','ADD_SCALAR':'add_multiplied_base','MULTIPLY_SCALAR_1':'add_multiplied_total'}[val['operation']]
  wanted[key.removeprefix('GENERIC_').lower()]=(float(val['amount']),op,val['slot'].replace('_','').lower())
 assert actual==wanted,(actual,wanted)

def main(stash,events,config,skulls):
 stash=Path(stash);events=Path(events);cfg=yaml.safe_load(Path(config).read_text(encoding='utf-8'));registered=set(json.loads(Path(skulls).read_text())['skulls']['profile'])
 data=stash.read_bytes();assert hashlib.sha256(data).hexdigest()==STASH_SHA,'LMstash input changed; refusing to overwrite live data'
 seen=[];spheres=[]
 def stash_select(tier,slot,item):
  tag=info(item)
  if tag and tag[0]=='talisman':
   kind,name,level=tag;assert tier=='talisman' and level==1 and item['id']=='minecraft:totem_of_undying' and item['count']==1
   attr_matches(item,cfg['talismans'][name][level]);seen.append(name);return CMD[name]
  if tag and tag[0]=='sphere':
   kind,name,level=tag;assert tier=='sphere' and level in (1,2) and item['id']=='minecraft:player_head'
   attr_matches(item,cfg['spheres'][name][level]);texture=re.search(r'value:"([A-Za-z0-9+/=]+)"',item['components']['minecraft:profile']);assert texture
   assert texture.group(1)==cfg['spheres'][name][level]['texture'] and texture.group(1) in registered
   spheres.append((name,level))
  if 'lmenchanted:upgrade_core' in item.get('components',{}).get('minecraft:custom_data',''):raise AssertionError('Unexpected LMstash core: verify before processing')
  return None
 result,count,doc,out=apply(data.decode('utf-8'),stash_select);assert count==7 and set(seen)==set(CMD) and len(spheres)==10 and len(set(spheres))==10
 (ROOT/'LMstash').mkdir(parents=True,exist_ok=True);(ROOT/'LMstash/data.yml').write_text(result,encoding='utf-8')
 print('LMstash:',count,'talismans updated;',len(spheres),'sphere profiles and attributes already match, unchanged; no core present')
 total=0
 for name,want in EVENTS.items():
  def event_select(tier,slot,item):
   comp=item.get('components',{});data=comp.get('minecraft:custom_data','')
   if 'lmenchanted:upgrade_core' not in data:return None
   assert item['id']=='minecraft:player_head' and re.search(r'"lmenchanted:upgrade_core":1b',data) and item['count']==64
   return 731001
  result,count,doc,out=apply((events/name).read_text(encoding='utf-8'),event_select);assert count==want,(name,count,want)
  outpath=ROOT/'LMevent/loot'/name;outpath.parent.mkdir(parents=True,exist_ok=True);outpath.write_text(result,encoding='utf-8');total+=count
  # Prior level-1 replacements remain in this output.
  for tier,items in doc['loot'].items():
   for slot,rec in items.items():
    if not isinstance(rec,dict) or not isinstance(rec.get('item'),dict):continue
    tag=info(rec['item'])
    if tag and tag[0]=='talisman':
     assert tag[1] in CMD and tag[2]==1
     assert rec['item']['components']['minecraft:custom_model_data']==f'{{floats:[{CMD[tag[1]]}.0f]}}'
  print(name,count,'cores')
 assert total==9
 print('LMevent: 9 core entries updated; previous 36 talisman replacements retained; all other values preserved')
if __name__=='__main__':
 if len(sys.argv)!=5:raise SystemExit(__doc__)
 main(*sys.argv[1:])
