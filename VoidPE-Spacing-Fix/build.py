#!/usr/bin/env python3
"""Build scoreboard spacing / OWNER letter spacing test; Pillow required.
Usage: python3 build.py VoidPE-Owner-Chat-Test.mcpack
"""
from pathlib import Path
from io import BytesIO
import json,sys,zipfile
from PIL import Image,ImageDraw
OUT=Path(__file__).resolve().parent/'VoidPE-Spacing-Test.mcpack'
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
  assert manifest['header']['uuid']=='df95d9cd-4ced-4df6-857b-076208716b69' and manifest['header']['version']==[1,0,35]
  manifest['header']['name']='VoidPE Prefix Spacing Test';manifest['header']['version']=[1,0,36]
  for module in manifest['modules']:
   if module.get('type')=='resources':module['version']=[1,0,36]
  ui=json.loads(z.read('ui/scoreboards.json'));count=0
  for item in ui['scoreboard_sidebar_player']['controls']:
   for name,ctrl in item.items():
    if name.startswith('lavamine_rank_') and name!='lavamine_rank_reserve':
     assert ctrl['offset']==[29,-1] and ctrl['size']==[42,11]
     ctrl['offset']=[32,-1];count+=1
  assert count==24
  atlas=Image.open(BytesIO(z.read('font/glyph_E3.png'))).convert('RGBA');assert atlas.size==(2048,2048)
  tile=atlas.crop((128,58,176,70));d=ImageDraw.Draw(tile)
  for y in range(2,10):d.line((6,y,41,y),fill=tile.getpixel((6,y)))
  for dy,colour in [(1,(120,0,0,255)),(0,(255,255,255,255))]:
   for i,ch in enumerate('OWNER'):
    for y,row in enumerate(LETTERS[ch]):
     for x,bit in enumerate(row):
      if bit=='1':tile.putpixel((7+i*7+x,2+y+dy),colour)
  atlas.paste(tile,(128,58));b=BytesIO();atlas.save(b,format='PNG',optimize=True)
  changes={'manifest.json':json.dumps(manifest,ensure_ascii=False,indent=2).encode(),'ui/scoreboards.json':json.dumps(ui,ensure_ascii=False,indent=2).encode(),'font/glyph_E3.png':b.getvalue()}
  with zipfile.ZipFile(OUT,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as out:
   for entry in z.infolist():out.writestr(entry.filename,changes.get(entry.filename,z.read(entry)))
 print(OUT)
if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit(__doc__)
 build(Path(sys.argv[1]))
