#!/usr/bin/env python3
"""Narrow the invisible PLAYER font tile to test its effect on chat advance."""
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile,ZIP_DEFLATED
from PIL import Image
import hashlib,json,sys
EXPECTED='c4fa08eb6162543aab5f509a0762c92fa166ae74d2f7bbae41349d6f2d10c0af'
def build(src,out):
 assert hashlib.sha256(src.read_bytes()).hexdigest()==EXPECTED
 with ZipFile(src) as z:
  assert not z.testzip() and len(z.namelist())==len(set(z.namelist()))
  m=json.loads(z.read('manifest.json'));assert m['header']['version']==[1,0,55]
  m['header']['name']='VoidPE PLAYER Spacing Test';m['header']['version']=[1,0,56]
  m['header']['description']='Experimental PLAYER font advance; UI images unchanged'
  for mod in m['modules']:
   if mod.get('type')=='resources':mod['version']=[1,0,56]
  im=Image.open(BytesIO(z.read('font/glyph_E3.png'))).convert('RGBA');x,y=9*128,128
  assert im.crop((x,y,x+128,y+128)).getchannel('A').getbbox()==(0,58,48,70)
  # Reduce occupied alpha width only. The tiny-alpha glyph remains practically
  # invisible and the unchanged UI sprite still paints the visible PLAYER.
  im.paste((0,0,0,0),(x,y,x+128,y+128))
  im.paste((255,255,255,1),(x,y+58,x+12,y+70))
  buf=BytesIO();im.save(buf,format='PNG',optimize=True)
  with ZipFile(out,'w',ZIP_DEFLATED,compresslevel=9) as dst:
   for e in z.infolist():
    data=json.dumps(m,ensure_ascii=False,indent=2).encode() if e.filename=='manifest.json' else buf.getvalue() if e.filename=='font/glyph_E3.png' else z.read(e)
    dst.writestr(e,data)
if __name__=='__main__':
 if len(sys.argv)!=3:raise SystemExit('Usage: build.py 1.0.55.mcpack output.mcpack')
 build(Path(sys.argv[1]),Path(sys.argv[2]))
