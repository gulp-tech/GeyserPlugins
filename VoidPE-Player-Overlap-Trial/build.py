#!/usr/bin/env python3
"""1.0.55 trial: hide only PLAYER's underlying font bitmap, retain UI sprite."""
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile,ZIP_DEFLATED
from PIL import Image
import hashlib,json,sys
EXPECTED='5f2bbe2db286d24f1b40c77cb0fb6d013123d3175fe12c1fe3f45a0d7c78be71'
def build(src,out):
 assert hashlib.sha256(src.read_bytes()).hexdigest()==EXPECTED
 with ZipFile(src) as z:
  assert not z.testzip() and len(z.namelist())==len(set(z.namelist()))
  m=json.loads(z.read('manifest.json'));assert m['header']['version']==[1,0,54]
  m['header']['name']='VoidPE PLAYER Overlap Test';m['header']['description']='PLAYER glyph overlap trial; UI images unchanged';m['header']['version']=[1,0,55]
  for mod in m['modules']:
   if mod.get('type')=='resources':mod['version']=[1,0,55]
  im=Image.open(BytesIO(z.read('font/glyph_E3.png'))).convert('RGBA');assert im.size==(2048,2048)
  x,y=9*128,128;tile=im.crop((x,y,x+128,y+128));assert tile.getchannel('A').getbbox()==(0,58,48,70)
  # Retain the original shape and occupied bounds with nearly transparent alpha,
  # to try to preserve glyph advance while hiding the bitmap under the sprite.
  tile.putalpha(tile.getchannel('A').point(lambda a: 1 if a else 0));im.paste(tile,(x,y))
  buf=BytesIO();im.save(buf,format='PNG',optimize=True)
  with ZipFile(out,'w',ZIP_DEFLATED,compresslevel=9) as dst:
   for e in z.infolist():
    data=json.dumps(m,ensure_ascii=False,indent=2).encode() if e.filename=='manifest.json' else buf.getvalue() if e.filename=='font/glyph_E3.png' else z.read(e)
    dst.writestr(e,data)
if __name__=='__main__':
 if len(sys.argv)!=3:raise SystemExit('Usage: build.py 1.0.54.mcpack output.mcpack')
 build(Path(sys.argv[1]),Path(sys.argv[2]))
