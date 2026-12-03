from pathlib import Path
from io import BytesIO
from PIL import Image
import json,sys,zipfile
root=Path(__file__).resolve().parent

def read(path):
 with zipfile.ZipFile(path) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  return {n:z.read(n) for n in z.namelist()}
old=read(sys.argv[1]);new=read(root/'VoidPE-Badges-Quality-All-Ranks-Compact-test.mcpack')
assert set(old)==set(new)=={'manifest.json','font/glyph_E3.png'}
a=Image.open(BytesIO(old['font/glyph_E3.png'])).convert('RGBA');b=Image.open(BytesIO(new['font/glyph_E3.png'])).convert('RGBA')
for i in range(256):
 box=(i%16*128,i//16*128,(i%16+1)*128,(i//16+1)*128);aa=a.crop(box);bb=b.crop(box)
 if 1<=i<=24:
  assert aa.tobytes()!=bb.tobytes() and bb.getchannel('A').getbbox()==(0,60,28,67),hex(0xe300+i)
 else: assert aa.tobytes()==bb.tobytes(),hex(0xe300+i)
m=json.loads(old['manifest.json']);n=json.loads(new['manifest.json'])
assert m['header']['uuid']==n['header']['uuid'] and n['header']['version']==[1,0,2]
assert m['modules'][0]['uuid']==n['modules'][0]['uuid'] and n['modules'][0]['version']==[1,0,2]
print('OK: all 24 ranks compact; 232 other cells preserved; ZIP, UUID and version valid')
