#!/usr/bin/env python3
from zipfile import ZipFile
from io import BytesIO
from PIL import Image
import json,sys
with ZipFile(sys.argv[1]) as a,ZipFile(sys.argv[2]) as b:
 assert not a.testzip() and not b.testzip() and set(a.namelist())==set(b.namelist()) and len(b.namelist())==len(set(b.namelist()))
 changed={'manifest.json','font/glyph_E3.png','ui/chat_screen.json','ui/hud_screen.json','ui/scoreboards.json','textures/ui/lavamine_prefix/15.png','textures/ui/lavamine_prefix/16.png'}
 for n in a.namelist():
  if n not in changed:assert a.read(n)==b.read(n),n
 assert json.loads(b.read('manifest.json'))['header']['version']==[1,0,58]
 aa=Image.open(BytesIO(a.read('font/glyph_E3.png'))).convert('RGBA');bb=Image.open(BytesIO(b.read('font/glyph_E3.png'))).convert('RGBA')
 for i in range(256):
  x=i%16*128;y=i//16*128;box=(x,y,x+128,y+128)
  if i not in (15,16):assert aa.crop(box).tobytes()==bb.crop(box).tobytes(),i
  else:assert bb.crop(box).getchannel('A').getbbox()==(0,58,48,70)
 for file,key in [('ui/chat_screen.json','chat'),('ui/hud_screen.json','hud'),('ui/scoreboards.json','score')]:
  j0=json.loads(a.read(file));j1=json.loads(b.read(file))
  def getlist(j):
   if key=='chat':return j['messages_text/text']['modifications'][0]['value'][0]['voidpe_ruler']['controls'],'voidpe_inline_badge_'
   if key=='hud':return j['chat_grid_item/chat_background/chat_text']['modifications'][0]['value'],'voidpe_inline_badge_'
   return j['scoreboard_sidebar_player']['controls'],'lavamine_rank_'
  items,prefix=getlist(j0)
  for i in (15,16):
   img=next(it[f'{prefix}{i:02}'] for it in items if f'{prefix}{i:02}' in it);assert img['size']==[32,11];img['size']=[42,11]
  assert j0==j1
print('All unrelated assets preserved; new sprites and sizes verified. Bedrock runtime not tested.')
