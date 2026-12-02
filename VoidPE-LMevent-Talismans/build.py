#!/usr/bin/env python3
"""Replace tagged LmTalisman loot with recorded level-1 templates, preserving slots/chances.
Input: LMevent loot folder at commit 087be5a; uses PyYAML. See README for limits.
"""
from pathlib import Path
import copy,hashlib,re,sys,zipfile
import yaml
ROOT=Path(__file__).resolve().parent
SHA={'anomaly.yml':'586d532cf1d02f7410304aa646d910247fc024ab15570967e7a1ffb12ff43f9f','capsule.yml':'22b9c983a44318d427790cf9b1682bbfcd20e420742eb1e587e4ff14799be599','firencore.yml':'1a8e12ec9323fe7ce3abf80d563cdb7abbdc6890e7da0c8cb7fd25a05a74a1b9','meteorite.yml':'178886ac72b0b9faad4eef723610088a161357597d8deeb0d57451641e14fbaa','mistic.yml':'bc9a7dc6ade772d934479cb634913981a1fc44f7206b9729437f1fb61091e169','pvp_deadly.yml':'2b185c6773fd304af8b3fb2f965edb04af7106a67e8709b141687a9d4d872c7c','shulker.yml':'2be265aa0877f4cfecd6ff943fc4e8e1cf5f8696244b8947ce1a60f9aa5ede25','sunstrike.yml':'508ac45906ab999ba5c36e6995b2694d50d3fcf892a9b1fb417dfb84de489cdd'}
TEMPLATES={'rock':('sunstrike.yml','sunstrike_normal','13',730001),'dionysus':('capsule.yml','capsule_rarest','11',730003),'pufferfish':('capsule.yml','capsule_rarest','53',730004),'cobra':('capsule.yml','capsule_rarest','12',730005),'aegis':('shulker.yml','shulker_normal','53',730006)}

def getnode(n,key):return next(v for k,v in n.value if k.value==str(key))
def tagged(item):
 if not isinstance(item,dict):return None
 data=item.get('components',{}).get('minecraft:custom_data','')
 if not isinstance(data,str) or not re.search(r'"lmtalisman:item_type"\s*:\s*"talisman"',data):return None
 id=re.search(r'"lmtalisman:talisman_id"\s*:\s*"([\w-]+)"',data);level=re.search(r'"lmtalisman:item_level"\s*:\s*(\d+)',data)
 assert id and level and int(level.group(1))==1 and item['id']=='minecraft:totem_of_undying'
 return id.group(1)
def build(source):
 docs={};nodes={};lines={}
 for name,sha in SHA.items():
  data=(source/name).read_bytes();assert hashlib.sha256(data).hexdigest()==sha,name
  text=data.decode('utf-8');docs[name]=yaml.safe_load(text);nodes[name]=yaml.compose(text);lines[name]=text.splitlines(keepends=True)
 templates={};template_items={}
 for id,(name,rarity,slot,cmd) in TEMPLATES.items():
  item=docs[name]['loot'][rarity][slot]['item'];assert tagged(item)==id and item['count']==1
  assert 'minecraft:attribute_modifiers' in item['components'] and 'minecraft:custom_model_data' not in item['components']
  node=getnode(getnode(getnode(getnode(nodes[name],'loot'),rarity),slot),'item')
  block=''.join(lines[name][node.start_mark.line:node.end_mark.line]);assert block.startswith('        ==: org.bukkit.inventory.ItemStack')
  old='        components:\n';assert block.count(old)==1
  block=block.replace(old,old+f"          minecraft:custom_model_data: '{{floats:[{cmd}.0f]}}'\n",1)
  templates[id]=block
  template_items[id]=copy.deepcopy(item);template_items[id]['components']['minecraft:custom_model_data']=f'{{floats:[{cmd}.0f]}}'
 outdir=ROOT/'loot';outdir.mkdir(parents=True,exist_ok=True)
 total=0
 for name,doc in docs.items():
  expected=copy.deepcopy(doc);replacements=[]
  for rarity,entries in doc['loot'].items():
   for slot,entry in entries.items():
    if not isinstance(entry,dict) or 'item' not in entry:continue
    id=tagged(entry['item'])
    if not id:continue
    assert id in templates,(name,rarity,slot,id)
    node=getnode(getnode(getnode(getnode(nodes[name],'loot'),rarity),slot),'item')
    replacements.append((node.start_mark.line,node.end_mark.line,templates[id]));expected['loot'][rarity][slot]['item']=copy.deepcopy(template_items[id])
  assert replacements,name;newlines=lines[name][:]
  for start,end,block in sorted(replacements,reverse=True):newlines[start:end]=[block]
  result=''.join(newlines);assert yaml.safe_load(result)==expected,name
  (outdir/name).write_text(result,encoding='utf-8');total+=len(replacements)
  print(name,len(replacements),'talismans')
 assert total==36,total
 print('Total:',total,'replacements, five IDs; existing slot/chance and non-talisman data preserved')
if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('Usage: build.py original-loot-directory')
 build(Path(sys.argv[1]))
