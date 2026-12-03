#!/usr/bin/env python3
"""Patch only recognized LMevent key/core items; never overwrite the source.
Usage: python3 build.py INPUT_LOOT NEW_OUTPUT_LOOT
Requires PyYAML for validation. Fails before writing if anything is unexpected.
"""
import argparse,copy,re
from collections import Counter
from pathlib import Path
import yaml

MODEL={'talisman':732001,'resource':732002,'sphere':732003,'potion':732004}
CORE=731001

class UniqueSafeLoader(yaml.SafeLoader): pass
def construct_mapping(loader,node,deep=False):
 result={}
 for key_node,value_node in node.value:
  key=loader.construct_object(key_node,deep=deep)
  if key in result: raise ValueError(f'duplicate YAML key {key!r} at line {key_node.start_mark.line+1}')
  result[key]=loader.construct_object(value_node,deep=deep)
 return result
UniqueSafeLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,construct_mapping)
def load(text):return yaml.load(text,Loader=UniqueSafeLoader)
def identify(item):
 if not isinstance(item,dict):return None
 typ=item.get('id',item.get('type',''));components=item.get('components');meta=item.get('meta')
 if components is not None:
  if not isinstance(components,dict): raise ValueError('components is not a mapping')
  data=components.get('minecraft:custom_data','')
  if not isinstance(data,str):raise ValueError('Unexpected custom_data')
  key=re.search(r'"lmstash:case_key"\s*:\s*"([^"]+)"',data)
  core=re.search(r'"lmenchanted:upgrade_core"\s*:\s*1b\b',data)
  if key and core:raise ValueError('mixed core and key markers')
  if key:
   k=key.group(1)
   if k not in MODEL or str(typ).lower()!='minecraft:tripwire_hook':raise ValueError(f'unexpected key {typ}:{k}')
   return ('modern',MODEL[k],k,'minecraft:custom_model_data')
  if core:
   if str(typ).lower()!='minecraft:player_head':raise ValueError('core is not player head')
   return ('modern',CORE,'core','minecraft:custom_model_data')
 if meta is not None:
  if not isinstance(meta,dict):raise ValueError('meta is not a mapping')
  data=meta.get('PublicBukkitValues','')
  if isinstance(data,dict): key=data.get('lmstash:case_key');core=data.get('lmenchanted:upgrade_core')
  elif isinstance(data,str):
   match=re.search(r'"lmstash:case_key"\s*:\s*"([^"]+)"',data);key=match.group(1) if match else None
   core=bool(re.search(r'"lmenchanted:upgrade_core"\s*:\s*1b?\b',data))
  else:raise ValueError('unexpected PublicBukkitValues')
  if key and core:raise ValueError('mixed core and key markers')
  if key:
   if key not in MODEL or str(typ).upper()!='TRIPWIRE_HOOK':raise ValueError(f'unexpected key {typ}:{key}')
   return ('legacy',MODEL[key],key,'custom-model-data')
  if core:
   if str(typ).upper()!='PLAYER_HEAD':raise ValueError('core is not player head')
   return ('legacy',CORE,'core','custom-model-data')
 return None

def patch(text):
 newline='\r\n' if '\r\n' in text else '\n'
 data=load(text); loot=data.get('loot')
 if not isinstance(loot,dict):raise ValueError('loot root missing')
 # Split only at the exact top-level record item declaration, then check that
 # each serialized item identifies itself and corresponds to its parsed YAML.
 records=[]
 for level,entries in loot.items():
  if not isinstance(entries,dict):continue
  for slot,entry in entries.items():
   if isinstance(entry,dict) and 'item' in entry:
    i=identify(entry['item'])
    records.append((level,slot,entry['item'],i))
 pattern=re.compile(r'(?m)^      item:\s*\r?\n')
 matches=list(pattern.finditer(text))
 if len(matches)!=len(records):raise ValueError(f'item block count differs {len(matches)} != {len(records)}')
 chunks=[];cursor=0;counts=Counter();changes=[]
 for n,m in enumerate(matches):
  end=matches[n+1].start() if n+1<len(matches) else len(text)
  chunks.append(text[cursor:m.start()]);block=text[m.start():end];level,slot,item,info=records[n]
  if info:
   style,number,name,field=info; container=item['components' if style=='modern' else 'meta']; present=container.get(field)
   expect="{floats:[%d.0f]}"%number if style=='modern' else number
   counts['found_'+name]+=1
   if present is not None:
    if present!=expect:raise ValueError(f'{level}.{slot}: existing conflicting model {present!r}')
    counts['already_'+name]+=1
   else:
    if style=='modern':
     marker=re.compile(r'(?m)^          minecraft:custom_data:.*$');replacement=("          minecraft:custom_model_data: '{floats:[%d.0f]}'"%number)+newline
    else:
     marker=re.compile(r'(?m)^          PublicBukkitValues:.*$');replacement=('          custom-model-data: %d'%number)+newline
    lines=list(marker.finditer(block))
    if len(lines)!=1:raise ValueError(f'{level}.{slot}: cannot find unique insertion point')
    pos=lines[0].start();block=block[:pos]+replacement+block[pos:]
    counts['changed_'+name]+=1;changes.append((level,slot,style,name,number,field))
  chunks.append(block);cursor=end
 chunks.append(text[cursor:]); result=''.join(chunks)
 # A parsed, reverse-projected diff guarantees all other YAML data remain intact.
 new=load(result); projected=copy.deepcopy(new)
 for level,slot,style,name,number,field in changes:
  item=projected['loot'][level][slot]['item']; container=item['components' if style=='modern' else 'meta']
  expected="{floats:[%d.0f]}"%number if style=='modern' else number
  assert container.pop(field)==expected
 if projected!=data:raise ValueError('Unexpected change outside recognized model fields')
 return result,counts,changes

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
 source=a.source.resolve();out=a.output.resolve()
 if not source.is_dir() or out.exists() or out==source or source in out.parents:p.error('source must exist; output must be new and outside source')
 files=sorted(source.glob('*.yml'))
 if not files:p.error('no YAML loot files found')
 planned=[];counts=Counter()
 for f in files:
  with f.open('r',encoding='utf8',newline='') as stream:text=stream.read()
  new,sub,changes=patch(text);counts.update(sub);planned.append((f.name,new,changes))
 out.mkdir(parents=True)
 for name,new,changes in planned:
  with (out/name).open('w',encoding='utf8',newline='') as stream:stream.write(new)
  print(name,':',len(changes),'changed:',', '.join(f'{lvl}.{slot}:{kind}' for lvl,slot,style,kind,num,field in changes))
 print('TOTAL',dict(counts))
if __name__=='__main__':main()
