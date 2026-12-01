#!/usr/bin/env python3
"""1.0.57: experimental glyph-advance adjustments for PLAYER, TT, YT."""
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile,ZIP_DEFLATED
from PIL import Image
import hashlib,json,sys
# Set SHA from the exact v1.0.56 archive before building.
EXPECTED='28e8fb4ee3deca4b5f1628a01fe37cc34c1710cb20f457923f8ed3607a481008'
def build(src,out):
 assert hashlib.sha256(src.read_bytes()).hexdigest()==EXPECTED
 with ZipFile(src) as z:
  assert not z.testzip() and len(z.namelist())==len(set(z.namelist()))
  m=json.loads(z.read('manifest.json'));assert m['header']['version']==[1,0,56]
  m['header']['name']='VoidPE Rank Spacing Test';m['header']['version']=[1,0,57]
  m['header']['description']='Experimental PLAYER and social rank font advance'
  for mod in m['modules']:
   if mod.get('type')=='resources':mod['version']=[1,0,57]
  im=Image.open(BytesIO(z.read('font/glyph_E3.png'))).convert('RGBA');assert im.size==(2048,2048)
  for i in (15,16):
   x=(i%16)*128;y=(i//16)*128
   old=im.crop((x,y,x+128,y+128));assert old.getchannel('A').getbbox()==(0,58,48,70)
   graphic=old.crop((0,58,48,70)).resize((38,12),Image.Resampling.LANCZOS)
   im.paste((0,0,0,0),(x,y,x+128,y+128));im.paste(graphic,(x,y+58))
  x,y=9*128,128
  assert im.crop((x,y,x+128,y+128)).getchannel('A').getbbox()==(0,58,12,70)
  im.paste((0,0,0,0),(x,y,x+128,y+128));im.paste((255,255,255,1),(x,y+58,x+1,y+70))
  b=BytesIO();im.save(b,format='PNG',optimize=True)
  with ZipFile(out,'w',ZIP_DEFLATED,compresslevel=9) as dst:
   for e in z.infolist():
    data=json.dumps(m,ensure_ascii=False,indent=2).encode() if e.filename=='manifest.json' else b.getvalue() if e.filename=='font/glyph_E3.png' else z.read(e)
    dst.writestr(e,data)
if __name__=='__main__':
 if len(sys.argv)!=3:raise SystemExit('Usage: build.py 1.0.56.mcpack output.mcpack')
 build(Path(sys.argv[1]),Path(sys.argv[2]))
