#!/usr/bin/env python3
"""Use selected new TT/YT graphics; display their UI sprites at 42x11."""
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile,ZIP_DEFLATED
from PIL import Image
import hashlib,json,sys
ROOT=Path(__file__).resolve().parent
EXPECTED='98fc269b69b366bfc6a7675d598fa9099b6e255e6267c57a3db76bdd40258d25'
def build(src,out):
 assert hashlib.sha256(src.read_bytes()).hexdigest()==EXPECTED
 with ZipFile(src) as z:
  assert not z.testzip() and len(z.namelist())==len(set(z.namelist()))
  m=json.loads(z.read('manifest.json'));assert m['header']['version']==[1,0,57]
  m['header']['name']='VoidPE New Social Badges Test';m['header']['version']=[1,0,58]
  m['header']['description']='New TT and YT badges in normal size; experimental chat layout'
  for mod in m['modules']:
   if mod.get('type')=='resources':mod['version']=[1,0,58]
  atlas=Image.open(BytesIO(z.read('font/glyph_E3.png'))).convert('RGBA')
  for i in (15,16):
   x=i%16*128;y=i//16*128;im=Image.open(ROOT/'assets'/f'{i:02}.png').convert('RGBA')
   assert im.size==(512,128) and atlas.crop((x,y,x+128,y+128)).getchannel('A').getbbox()==(0,58,38,70)
   atlas.paste((0,0,0,0),(x,y,x+128,y+128));atlas.alpha_composite(im.resize((48,12),Image.Resampling.LANCZOS),(x,y+58))
  b=BytesIO();atlas.save(b,format='PNG',optimize=True)
  chat=json.loads(z.read('ui/chat_screen.json'));hud=json.loads(z.read('ui/hud_screen.json'));score=json.loads(z.read('ui/scoreboards.json'))
  lists=((chat['messages_text/text']['modifications'][0]['value'][0]['voidpe_ruler']['controls'],'voidpe_inline_badge_'),(hud['chat_grid_item/chat_background/chat_text']['modifications'][0]['value'],'voidpe_inline_badge_'),(score['scoreboard_sidebar_player']['controls'],'lavamine_rank_'))
  for items,prefix in lists:
   for i in (15,16):
    image=next(it[f'{prefix}{i:02}'] for it in items if f'{prefix}{i:02}' in it)
    assert image['size']==[32,11];image['size']=[42,11]
  repl={'manifest.json':json.dumps(m,ensure_ascii=False,indent=2).encode(),'font/glyph_E3.png':b.getvalue(),
   'ui/chat_screen.json':json.dumps(chat,ensure_ascii=False,indent=2).encode(),'ui/hud_screen.json':json.dumps(hud,ensure_ascii=False,indent=2).encode(),
   'ui/scoreboards.json':json.dumps(score,ensure_ascii=False,indent=2).encode(),
   **{f'textures/ui/lavamine_prefix/{i:02}.png':(ROOT/'assets'/f'{i:02}.png').read_bytes() for i in (15,16)}}
  with ZipFile(out,'w',ZIP_DEFLATED,compresslevel=9) as dst:
   for entry in z.infolist():dst.writestr(entry,repl.get(entry.filename,z.read(entry)))
if __name__=='__main__':
 if len(sys.argv)!=3:raise SystemExit('Usage: build.py 1.0.57.mcpack output.mcpack')
 build(Path(sys.argv[1]),Path(sys.argv[2]))
