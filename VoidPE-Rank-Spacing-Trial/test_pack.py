#!/usr/bin/env python3
from zipfile import ZipFile
from io import BytesIO
from PIL import Image
import json,sys
with ZipFile(sys.argv[1]) as a,ZipFile(sys.argv[2]) as b:
 assert not a.testzip() and not b.testzip() and set(a.namelist())==set(b.namelist()) and len(b.namelist())==len(set(b.namelist()))
 for n in a.namelist():
  if n not in ('manifest.json','font/glyph_E3.png'):assert a.read(n)==b.read(n),n
 assert json.loads(b.read('manifest.json'))['header']['version']==[1,0,57]
 aa=Image.open(BytesIO(a.read('font/glyph_E3.png'))).convert('RGBA');bb=Image.open(BytesIO(b.read('font/glyph_E3.png'))).convert('RGBA')
 for i in range(256):
  x=i%16*128;y=i//16*128;box=(x,y,x+128,y+128);a1=aa.crop(box);b1=bb.crop(box)
  if i in (15,16):assert a1.getchannel('A').getbbox()==(0,58,48,70) and b1.getchannel('A').getbbox()==(0,58,38,70)
  elif i==25:assert a1.getchannel('A').getbbox()==(0,58,12,70) and b1.getchannel('A').getbbox()==(0,58,1,70) and b1.getchannel('A').getextrema()==(0,1)
  else:assert a1.tobytes()==b1.tobytes(),i
print('Glyph tiles for TT, YT and PLAYER changed; UI images and all other files unchanged. No Bedrock runtime test.')
