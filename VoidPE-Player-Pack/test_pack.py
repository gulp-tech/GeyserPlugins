#!/usr/bin/env python3
"""Archive and expected changes only; this cannot verify Bedrock UI behavior."""
import copy,json,sys
from io import BytesIO
from zipfile import ZipFile
from PIL import Image,ImageChops
with ZipFile(sys.argv[1]) as a,ZipFile(sys.argv[2]) as b:
 assert not a.testzip() and not b.testzip() and len(b.namelist())==len(set(b.namelist()))
 changed={'manifest.json','ui/chat_screen.json','ui/hud_screen.json','ui/scoreboards.json','font/glyph_E3.png','textures/ui/lavamine_prefix/21.png'}
 assert set(b.namelist())==set(a.namelist())|{'textures/ui/lavamine_prefix/25.png'}
 for n in a.namelist():
  if n not in changed:assert a.read(n)==b.read(n),n
 assert json.loads(b.read('manifest.json'))['header']['version']==[1,0,54]
 atlas0=Image.open(BytesIO(a.read('font/glyph_E3.png'))).convert('RGBA');atlas=Image.open(BytesIO(b.read('font/glyph_E3.png'))).convert('RGBA')
 for n in range(256):
  x=(n%16)*128;y=(n//16)*128;box=(x,y,x+128,y+128)
  if n not in (21,25):assert atlas.crop(box).tobytes()==atlas0.crop(box).tobytes(),n
  else:assert atlas.crop(box).getchannel('A').getbbox()
 chat=json.loads(b.read('ui/chat_screen.json'));hud=json.loads(b.read('ui/hud_screen.json'));score=json.loads(b.read('ui/scoreboards.json'))
 for items,prefix in ((chat['messages_text/text']['modifications'][0]['value'][0]['voidpe_ruler']['controls'],'voidpe_inline_badge_'),(hud['chat_grid_item/chat_background/chat_text']['modifications'][0]['value'],'voidpe_inline_badge_'),(score['scoreboard_sidebar_player']['controls'],'lavamine_rank_')):
  def get(n):return next(i[n] for i in items if n in i)
  for i in (15,16):assert get(f'{prefix}{i:02}')['size']==[32,11]
  g=get(f'{prefix}25');assert g['texture']=='textures/ui/lavamine_prefix/25' and '\ue319' in json.dumps(g,ensure_ascii=False)
  assert sum(f'{prefix}{i:02}' in item for i in range(1,26) for item in items)==25
 for name in ('21','25'):
  im=Image.open(BytesIO(b.read(f'textures/ui/lavamine_prefix/{name}.png')));assert im.size==(512,128)
 line=next(i['line'] for i in score['scoreboard_sidebar_player']['controls'] if 'line' in i)
 assert '\ue319' in json.dumps(line,ensure_ascii=False)
print('Archive, 25 sprites, atlas and retained assets checked; NOT a Minecraft runtime test.')
