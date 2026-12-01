#!/usr/bin/env python3
"""Build 1.0.54 from 1.0.53. Requires Pillow; not a runtime test."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from io import BytesIO
from PIL import Image
import copy,hashlib,json,sys
ROOT=Path(__file__).resolve().parent
EXPECTED='48afc40e3c0d091eba9ce4a794ad4a71b568a299a19d5af2a3a7e25c3ac26f46'

def build(src,out):
 assert hashlib.sha256(src.read_bytes()).hexdigest()==EXPECTED
 with ZipFile(src) as z:
  assert not z.testzip() and len(z.namelist())==len(set(z.namelist()))
  m=json.loads(z.read('manifest.json'));assert m['header']['version']==[1,0,53]
  m['header']['name']='VoidPE Player and Rank Badges Test';m['header']['version']=[1,0,54]
  m['header']['description']='PLAYER, PALADIN and narrower social badges; HUD experimental'
  for mod in m['modules']:
   if mod.get('type')=='resources':mod['version']=[1,0,54]
  atlas=Image.open(BytesIO(z.read('font/glyph_E3.png'))).convert('RGBA');assert atlas.size==(2048,2048)
  for i in (21,25):
   tile=Image.open(ROOT/'assets'/f'{i:02}.png').convert('RGBA').resize((48,12),Image.Resampling.LANCZOS)
   x=(i%16)*128;y=(i//16)*128
   if i==25:assert atlas.crop((x,y,x+128,y+128)).getchannel('A').getbbox() is None
   atlas.paste((0,0,0,0),(x,y,x+128,y+128));atlas.alpha_composite(tile,(x,y+58))
  b=BytesIO();atlas.save(b,format='PNG',optimize=True)
  chat=json.loads(z.read('ui/chat_screen.json'));pics=chat['messages_text/text']['modifications'][0]['value'][0]['voidpe_ruler']['controls']
  hud=json.loads(z.read('ui/hud_screen.json'));hpics=hud['chat_grid_item/chat_background/chat_text']['modifications'][0]['value']
  score=json.loads(z.read('ui/scoreboards.json'));spics=score['scoreboard_sidebar_player']['controls']
  def byname(items,n):return next(item[n] for item in items if n in item)
  for items,prefix in ((pics,'voidpe_inline_badge_'),(hpics,'voidpe_inline_badge_'),(spics,'lavamine_rank_')):
   for n in (15,16):byname(items,f'{prefix}{n:02}')['size']=[32,11]
   image=copy.deepcopy(byname(items,f'{prefix}24'));image['texture']='textures/ui/lavamine_prefix/25'
   for binding in image['bindings']:
    if 'source_property_name' in binding:
     assert '\ue318' in binding['source_property_name'];binding['source_property_name']=binding['source_property_name'].replace('\ue318','\ue319')
   items.append({f'{prefix}25':image})
  line=byname(spics,'line');rank=next(v for v in line['bindings'] if v.get('target_property_name')=='#rank_clean')
  assert '\ue318' in rank['source_property_name'];rank['source_property_name']=f"({rank['source_property_name']} - '\ue319')"
  reserve=byname(spics,'lavamine_rank_reserve');rb=next(v for v in reserve['bindings'] if v.get('target_property_name')=='#visible')
  assert " - '\ue318') = #player_name_sidebar))" in rb['source_property_name']
  rb['source_property_name']=rb['source_property_name'].replace(" - '\ue318') = #player_name_sidebar))"," - '\ue318') - '\ue319') = #player_name_sidebar))").replace('(not (','(not ((',1)
  replacements={'manifest.json':json.dumps(m,ensure_ascii=False,indent=2).encode(),
   'ui/chat_screen.json':json.dumps(chat,ensure_ascii=False,indent=2).encode(),
   'ui/hud_screen.json':json.dumps(hud,ensure_ascii=False,indent=2).encode(),
   'ui/scoreboards.json':json.dumps(score,ensure_ascii=False,indent=2).encode(),
   'font/glyph_E3.png':b.getvalue(), 'textures/ui/lavamine_prefix/21.png':(ROOT/'assets/21.png').read_bytes()}
  with ZipFile(out,'w',ZIP_DEFLATED,compresslevel=9) as dest:
   for e in z.infolist():dest.writestr(e,replacements.get(e.filename,z.read(e)))
   dest.writestr('textures/ui/lavamine_prefix/25.png',(ROOT/'assets/25.png').read_bytes())
if __name__=='__main__':
 if len(sys.argv)!=3:raise SystemExit('Usage: build.py v1.0.53.mcpack out.mcpack')
 build(Path(sys.argv[1]),Path(sys.argv[2]))
