#!/usr/bin/env python3
"""Redraw the OWNER inline glyph at native 48x12 pixels. Requires Pillow.
Usage: python3 build.py /path/to/VoidPE-Prefixes-Compact.mcpack
"""
from pathlib import Path
from io import BytesIO
import json,sys,zipfile
from PIL import Image,ImageDraw
OUT=Path(__file__).resolve().parent/'VoidPE-Owner-Chat-Test.mcpack'
LETTERS={
 'O':['01110','11011','11011','11011','11011','11011','01110'],
 'W':['10001','10001','10001','10101','10101','10101','01010'],
 'N':['11001','11101','11101','11011','10111','10111','10011'],
 'E':['11111','11000','11000','11110','11000','11000','11111'],
 'R':['11110','11011','11011','11110','11100','11010','11011'],
}
def build(source):
 with zipfile.ZipFile(source) as z:
  assert not z.testzip() and len(set(z.namelist()))==len(z.namelist())
  manifest=json.loads(z.read('manifest.json'))
  assert manifest['header']['uuid']=='df95d9cd-4ced-4df6-857b-076208716b69'
  assert manifest['header']['version']==[1,0,34]
  manifest['header']['name']='VoidPE Compact OWNER Chat Test'
  manifest['header']['version']=[1,0,35]
  for mod in manifest['modules']:
   if mod.get('type')=='resources':mod['version']=[1,0,35]
  atlas=Image.open(BytesIO(z.read('font/glyph_E3.png'))).convert('RGBA')
  assert atlas.size==(2048,2048)
  tile=atlas.crop((128,58,176,70)); draw=ImageDraw.Draw(tile)
  # Replace only the letters in the small glyph; keep coloured border and studs.
  for y in range(2,10):draw.line((7,y,40,y),fill=tile.getpixel((7,y)))
  for dy,colour in [(1,(120,0,0,255)),(0,(255,255,255,255))]:
   for i,ch in enumerate('OWNER'):
    for y,row in enumerate(LETTERS[ch]):
     for x,bit in enumerate(row):
      if bit=='1':tile.putpixel((9+i*6+x,2+y+dy),colour)
  atlas.paste(tile,(128,58))
  b=BytesIO();atlas.save(b,format='PNG',optimize=True)
  with zipfile.ZipFile(OUT,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as out:
   for entry in z.infolist():
    if entry.filename=='manifest.json':data=json.dumps(manifest,ensure_ascii=False,indent=2).encode()
    elif entry.filename=='font/glyph_E3.png':data=b.getvalue()
    else:data=z.read(entry)
    out.writestr(entry.filename,data)
 print(OUT)
if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit(__doc__)
 build(Path(sys.argv[1]))
