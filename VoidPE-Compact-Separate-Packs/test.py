#!/usr/bin/env python3
from io import BytesIO
from pathlib import Path
import json,sys,zipfile
from PIL import Image
root=Path(__file__).resolve().parent;folder=Path(sys.argv[1])
def read(p):
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  return {n:z.read(n) for n in z.namelist() if not n.endswith('/')}
h=read(folder/'VoidPE-Event-HUD-Higher-1.0.68.mcpack'); q=read(folder/'VoidPE-Badges-Quality.mcpack'); social=read(folder/'VoidPE-Social-Badges-sharp-test.mcpack')
r=read(folder/'VoidPE-Ranks-Logo.mcpack');e=read(folder/'Emojis! V-3.1.mcpack')
nh=read(root/'VoidPE-Event-HUD-Higher-no-E3-1.0.70-test.mcpack');nq=read(root/'VoidPE-Badges-Quality-Compact-1.0.3-test.mcpack')
assert set(nh)==set(h)-{'font/glyph_E3.png'}
for name in set(nh)-{'manifest.json'}: assert nh[name]==h[name],name
assert set(nq)==set(q)
for new,old,version in [(nh,h,[1,0,70]),(nq,q,[1,0,3])]:
 a=json.loads(new['manifest.json']);b=json.loads(old['manifest.json']);assert a['header']['uuid']==b['header']['uuid'] and a['header']['version']==version
 assert a['modules'][0]['uuid']==b['modules'][0]['uuid'] and a['modules'][0]['version']==version
assert len({json.loads(x['manifest.json'])['header']['uuid'] for x in [nh,nq,r,e]})==4
assert sum('font/glyph_E3.png' in x for x in [nh,nq,r,e])==1
assert set(social)<=set(h) and social['font/glyph_E3.png']==q['font/glyph_E3.png']
a=Image.open(BytesIO(q['font/glyph_E3.png'])).convert('RGBA');b=Image.open(BytesIO(nq['font/glyph_E3.png'])).convert('RGBA')
for i in range(256):
 box=(i%16*128,i//16*128,(i%16+1)*128,(i//16+1)*128); aa=a.crop(box);bb=b.crop(box)
 if 1<=i<=24:assert aa.tobytes()!=bb.tobytes() and bb.getchannel('A').getbbox()==(0,60,28,67),hex(0xe300+i)
 else:assert aa.tobytes()==bb.tobytes(),hex(0xe300+i)
print('OK: ZIP/UUIDs, single E3, all 24 cells including YT (U+E310), 232 unchanged cells, HUD content intact')
