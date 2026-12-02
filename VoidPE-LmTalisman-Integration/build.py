#!/usr/bin/env python3
"""Produce a test bundle from the user's LmTalisman 3.1 config and menus.
Requires PyYAML. All runtime behavior still requires a real Geyser test.
"""
import base64,copy,hashlib,json,re,sys,zipfile
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parent
IDS={'rock':('iron_golem',730001),'krait':('cave_spider',730002),'dionysus':('blaze',730003),'pufferfish':('pufferfish',730004),'cobra':('wither_skeleton',730005),'aegis':('shulker',730006),'rocket':('phantom',730007)}
EXPECTED=['09b8ec35d79efb6226a631564b7363cacd4f61427ee4482d9782d7964a715d4c','3e1e3b330b441a3b4503dca51d6ffd567d8025553c081e36b2e6f0710c39ae33','f1b2e414d6a50e96016c857a8305624b883d0fd77ddd80f8df3e8d7f0765724d','a88515281349b89e357f51c55941920bce610876155f5f3926e7ab202bb063ff','eb996bbecb755925dbc354594ac528830086a826dac65f18abb61f3a3411f3bb']
def write(path,obj):
 path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def build(paths):
 for p,h in zip(paths,EXPECTED):assert hashlib.sha256(p.read_bytes()).hexdigest()==h,p
 base,addon,config,tm,sm=paths
 cfg_text=config.read_bytes().decode('utf-8');cfg=yaml.safe_load(cfg_text)
 assert set(cfg['talismans'])==set(IDS) and len(cfg['spheres'])==5
 # Preserve everything including formatting except the 28 zero CMD values.
 out_text=cfg_text
 for name,(_,cmd) in IDS.items():
  pattern=r'(?ms)(^  '+re.escape(name)+r':\s*\r?\n)(.*?)(?=^  [A-Za-z0-9_]+:|\Z)'
  matches=list(re.finditer(pattern,out_text));assert len(matches)==1,name
  match=matches[0];body,count=re.subn(r'(?m)^(\s+custom_model_data:\s*)0(\s*)$',lambda m:m.group(1)+str(cmd)+m.group(2),match.group(2));assert count==4,(name,count)
  out_text=out_text[:match.start(2)]+body+out_text[match.end(2):]
 newcfg=yaml.safe_load(out_text);expected=copy.deepcopy(cfg)
 for name,(_,cmd) in IDS.items():
  for lvl in expected['talismans'][name].values():assert lvl['custom_model_data']==0;lvl['custom_model_data']=cmd
 assert newcfg==expected
 (ROOT/'LmTalisman').mkdir(exist_ok=True);(ROOT/'LmTalisman/config.yml').write_bytes(out_text.encode())
 textures={}
 for name,levels in cfg['spheres'].items():
  vals={v['texture'] for v in levels.values()};assert len(vals)==1
  text=next(iter(vals));url=json.loads(base64.b64decode(text))['textures']['SKIN']['url'];assert url.startswith('http://textures.minecraft.net/texture/')
  textures[name]=text
 assert len(set(textures.values()))==5
 # Skull mapping uses the exact profile value already stored in the plugin.
 write(ROOT/'custom_mappings/lmtalisman-skulls.json',{'format_version':1,'skulls':{'profile':list(textures.values())}})
 write(ROOT/'custom_mappings/lmtalisman-items.json',{'format_version':2,'items':{'minecraft:totem_of_undying':[
  {'type':'legacy','custom_model_data':cmd,'bedrock_identifier':f'geyser_custom:lm_{name}',
   'bedrock_options':{'icon':f'lm_talisman_{name}','allow_offhand':True,'creative_category':'items'}} for name,(_,cmd) in IDS.items()]}})
 # Change menu item appearance only; retain all payments, commands, lore and slots.
 for src,target,kind in [(tm,ROOT/'DeluxeMenus/talisman.yml','talisman'),(sm,ROOT/'DeluxeMenus/sfr.yml','sphere')]:
  txt=src.read_bytes().decode('utf-8');doc=yaml.safe_load(txt);lines=txt.splitlines(keepends=True)
  changes={}
  for key,item in doc['items'].items():
   cmds=item.get('left_click_commands',[])
   cmds=[x for x in cmds if '[console] talisman give %player_name% '+kind+' ' in x]
   if not cmds:continue
   assert len(cmds)==1;parts=cmds[0].split();id=parts[-2];lvl=int(parts[-1]);assert 1<=lvl<=4
   changes[key]=id
  assert len(changes)==(7 if kind=='talisman' else 10)
  # Item names are top-level children of items; operate on each item block.
  positions=[]
  for ix,line in enumerate(lines):
   match=re.fullmatch(r'  (.+):\s*\r?\n',line)
   if match and match.group(1) in changes:positions.append((ix,match.group(1)))
  assert len(positions)==len(changes)
  for ix,key in reversed(positions):
   end=ix+1
   while end<len(lines) and not re.match(r'^  \S.*:\s*$',lines[end].rstrip('\r\n')):end+=1
   block=''.join(lines[ix:end]);id=changes[key]
   if kind=='talisman':
    assert id in IDS
    block,n=re.subn(r'(?m)^(    material: TOTEM_OF_UNDYING)\s*$',lambda m:m.group(1)+'\n    model_data: '+str(IDS[id][1]),block,count=1);assert n==1
    new_slot={'cobra':29,'aegis':31,'rocket':33}.get(id)
    if new_slot is not None:
     block,n=re.subn(r'(?m)^(    - )\d+(\s*)$',lambda m:m.group(1)+str(new_slot)+m.group(2),block,count=1);assert n==1
   else:
    assert id in textures
    block,n=re.subn(r'(?m)^    material: .+$',lambda m:'    material: basehead-'+textures[id],block,count=1);assert n==1
    block,n=re.subn(r'(?m)^    model_data: \d+\s*\n','',block,count=1);assert n==1
   lines[ix:end]=[block]
  new=''.join(lines);parsed=yaml.safe_load(new);expected=copy.deepcopy(doc)
  for key,id in changes.items():
   if kind=='talisman':
    expected['items'][key]['model_data']=IDS[id][1]
    if id in ('cobra','aegis','rocket'):expected['items'][key]['slots']=[{'cobra':29,'aegis':31,'rocket':33}[id]]
   else:expected['items'][key]['material']='basehead-'+textures[id];del expected['items'][key]['model_data']
  assert parsed==expected
  target.parent.mkdir(parents=True,exist_ok=True);target.write_text(new,encoding='utf-8')
 with zipfile.ZipFile(base) as z,zipfile.ZipFile(addon) as add:
  assert not z.testzip() and not add.testzip() and len(z.namelist())==len(set(z.namelist()))
  m=json.loads(z.read('manifest.json'));assert m['header']['version']==[1,0,58]
  m['header']['name']='VoidPE LmTalisman Integration Test';m['header']['version']=[1,0,60];m['header']['description']='Bedrock rank pack plus seven LmTalisman icons'
  for mod in m['modules']:
   if mod.get('type')=='resources':mod['version']=[1,0,60]
  atlas={'resource_pack_name':'geyser_custom','texture_name':'atlas.items','texture_data':{}}
  assert 'textures/item_texture.json' not in z.namelist()
  extra={}
  for name,(original,cmd) in IDS.items():
   key=f'lm_talisman_{name}';path=f'textures/items/lm_talisman/{name}'
   atlas['texture_data'][key]={'textures':path}
   extra[path+'.png']=add.read(f'MoreTotemsRP/textures/items/totems/totem_{original}.png')
  extra['textures/item_texture.json']=json.dumps(atlas,ensure_ascii=False,indent=2).encode()
  with zipfile.ZipFile(ROOT/'packs/VoidPE-LmTalisman-test.mcpack','w',zipfile.ZIP_DEFLATED,compresslevel=9) as out:
   for e in z.infolist():
    if not e.is_dir():out.writestr(e,json.dumps(m,ensure_ascii=False,indent=2).encode() if e.filename=='manifest.json' else z.read(e))
   for n,v in extra.items():out.writestr(n,v)
if __name__=='__main__':
 if len(sys.argv)!=6:raise SystemExit('Usage: build.py base58.mcpack MoreTotems.mcaddon.zip config.yml talisman.yml sfr.yml')
 build([Path(s) for s in sys.argv[1:]])
