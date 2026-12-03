from pathlib import Path
from io import BytesIO
from PIL import Image
import json,sys,zipfile
p=Path(__file__).resolve().parent
with zipfile.ZipFile(sys.argv[1]) as z:
 assert z.testzip() is None
 old={n:z.read(n) for n in z.namelist()}
with zipfile.ZipFile(p/'VoidPE-Badges-Quality-Compact-Magister-test.mcpack') as z:
 assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
 new={n:z.read(n) for n in z.namelist()}
assert set(old)==set(new)=={'manifest.json','font/glyph_E3.png'}
a=Image.open(BytesIO(old['font/glyph_E3.png'])).convert('RGBA');b=Image.open(BytesIO(new['font/glyph_E3.png'])).convert('RGBA')
for i in range(256):
 box=((i%16)*128,(i//16)*128,(i%16+1)*128,(i//16+1)*128); aa=a.crop(box);bb=b.crop(box)
 if i==18: assert aa.tobytes()!=bb.tobytes() and bb.getchannel('A').getbbox()==(0,60,28,67)
 else: assert aa.tobytes()==bb.tobytes(),hex(0xe300+i)
m=json.loads(old['manifest.json']);n=json.loads(new['manifest.json']);assert m['header']['uuid']==n['header']['uuid'] and n['header']['version']==[1,0,1]
assert m['modules'][0]['uuid']==n['modules'][0]['uuid'] and n['modules'][0]['version']==[1,0,1]
print('OK: only MAGISTER glyph changed; other 255 cells intact; ZIP, UUID and version valid')
