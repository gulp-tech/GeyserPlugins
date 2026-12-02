#!/usr/bin/env python3
"""Build from the user's attached menu, pack.zip, previous 1.0.61 pack/mapping.
Usage: build.py <pack.zip> <keys_shop.yml> <base-1.0.61.mcpack> <v2-lmtalisman-items.json>
Requires PyYAML, Pillow. Server plugin must already be compiled.
"""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import copy,io,json,sys,yaml
from PIL import Image
R=Path(__file__).resolve().parent
KEYS={'talisman':('Ключ Талисманов',732001,'talisman'),'resource':('Ключ Ресурсов',732002,'resource'),'sphere':('Ключ Сфер',732003,'sphere'),'potion':('Ключ Зелий',732004,'enchant')}

def build(pack,menu,base,mapping):
 old=json.loads(Path(mapping).read_text(encoding='utf-8'));assert old['format_version']==2
 # V1 is intentionally used: Geyser v2 JSON currently cannot set texture_size.
 # Preserve the old identifiers, predicates, icons and offhand permissions.
 result={'format_version':1,'items':{}}
 for material,entries in old['items'].items():
  result['items'][material]=[]
  for e in entries:
   assert e['type']=='legacy' and e['bedrock_identifier'].startswith('geyser_custom:')
   options=e['bedrock_options'];item={'name':e['bedrock_identifier'].split(':')[1], 'custom_model_data':e['custom_model_data'], 'icon':options['icon'], 'allow_offhand':options.get('allow_offhand',False), 'creative_category':4}
   if material=='minecraft:player_head':assert item['custom_model_data']==731001;item['texture_size']=64
   result['items'][material].append(item)
 assert len(result['items']['minecraft:totem_of_undying'])==7 and len(result['items']['minecraft:player_head'])==1
 result['items']['minecraft:tripwire_hook']=[{'name':'lm_key_'+kind,'custom_model_data':cmd,'icon':'lm_key_'+kind,'allow_offhand':True,'creative_category':4} for kind,(_,cmd,_) in KEYS.items()]
 (R/'Geyser/custom_mappings').mkdir(parents=True,exist_ok=True);(R/'Geyser/custom_mappings/lmtalisman-items.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 text=Path(menu).read_text(encoding='utf-8');parsed=yaml.safe_load(text);expect=copy.deepcopy(parsed);lines=text.splitlines(keepends=True)
 for kind,(label,cmd,_) in KEYS.items():
  entry=parsed['items'][label];assert any('lmcase givekey %player_name% '+kind in c for c in entry['left_click_commands']);assert 'model_data' not in entry
  start=next(i for i,line in enumerate(lines) if line.rstrip()==f'  {label}:');end=next((i for i in range(start+1,len(lines)) if lines[i].startswith('  ') and not lines[i].startswith('    ') and lines[i].rstrip().endswith(':')),len(lines))
  idx=next(i for i in range(start,end) if lines[i].startswith('    material: '));lines[idx]='    material: TRIPWIRE_HOOK\n    model_data: '+str(cmd)+'\n';expect['items'][label]['material']='TRIPWIRE_HOOK';expect['items'][label]['model_data']=cmd
 new=''.join(lines);assert yaml.safe_load(new)==expect
 (R/'DeluxeMenus/gui_menus').mkdir(parents=True,exist_ok=True);(R/'DeluxeMenus/gui_menus/keys_shop.yml').write_text(new,encoding='utf-8')
 icon=Image.open(R/'core.png').convert('RGBA');assert icon.size==(64,64) and all(icon.getpixel(pt)[3]==0 for pt in [(0,0),(63,0),(0,63),(63,63)])
 keybytes={}
 with ZipFile(pack) as zp:
  for kind,(_,_,iconname) in KEYS.items():
   matches=[x for x in zp.namelist() if x.endswith('/textures/custom_items/cases/case_key_'+iconname+'.png')];assert len(matches)==1
   raw=zp.read(matches[0]);im=Image.open(io.BytesIO(raw));assert im.size==(16,16);keybytes[kind]=raw
 (R/'Geyser/packs').mkdir(parents=True,exist_ok=True);out=R/'Geyser/packs/VoidPE-Core-Keys-1.0.62.mcpack'
 with ZipFile(base) as src,ZipFile(out,'w',ZIP_DEFLATED,compresslevel=9) as dst:
  assert src.testzip() is None
  for item in src.infolist():
   data=src.read(item.filename)
   if item.filename=='manifest.json':
    m=json.loads(data);assert m['header']['version']==[1,0,61];m['header']['version']=[1,0,62];m['header']['description']='Bedrock talismans, corrected core and four case keys';m['modules'][0]['version']=[1,0,62];data=json.dumps(m,ensure_ascii=False,indent=2).encode()
   elif item.filename=='textures/item_texture.json':
    atlas=json.loads(data)
    for kind in KEYS:atlas['texture_data']['lm_key_'+kind]={'textures':'textures/items/lm_keys/'+kind}
    data=json.dumps(atlas,ensure_ascii=False,indent=2).encode()
   elif item.filename=='textures/items/lmenchanted/core.png':data=(R/'core.png').read_bytes()
   dst.writestr(item,data)
  for kind,raw in keybytes.items():dst.writestr('textures/items/lm_keys/'+kind+'.png',raw)
 with ZipFile(out) as z:
  assert z.testzip() is None and z.read('textures/items/lmenchanted/core.png')==(R/'core.png').read_bytes()
  atlas=json.loads(z.read('textures/item_texture.json'));assert all(e['icon'] in atlas['texture_data'] for arr in result['items'].values() for e in arr)
  for kind,raw in keybytes.items():assert z.read('textures/items/lm_keys/'+kind+'.png')==raw
 print('Built: 7 talismans + 1 core + 4 keys; menu differs only by four materials/models; core texture_size=64; original key pixels copied.')
if __name__=='__main__':
 if len(sys.argv)!=5:raise SystemExit(__doc__)
 build(*sys.argv[1:])
