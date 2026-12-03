#!/usr/bin/env python3
"""Create a compact MAGISTER glyph only, from the exact uploaded quality pack."""
from pathlib import Path
from io import BytesIO
import hashlib, json, sys, zipfile
from PIL import Image

EXPECTED = '898133fc023863574a0d98921e4caacb7f9571f5fc2d03d0067a8a39bd9b9af9'
ROOT = Path(__file__).resolve().parent
if len(sys.argv) != 2: raise SystemExit('Usage: python3 build.py VoidPE-Badges-Quality.mcpack')
source=Path(sys.argv[1]); data=source.read_bytes()
if hashlib.sha256(data).hexdigest()!=EXPECTED: raise SystemExit('Wrong input pack')
with zipfile.ZipFile(BytesIO(data)) as z:
    if z.testzip() or len(z.namelist())!=len(set(z.namelist())): raise SystemExit('Invalid ZIP')
    files={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
assert set(files)=={'manifest.json','font/glyph_E3.png'}
manifest=json.loads(files['manifest.json']); assert manifest['header']['version']==[1,0,0]
atlas=Image.open(BytesIO(files['font/glyph_E3.png'])).convert('RGBA'); assert atlas.size==(2048,2048)
# U+E312: MAGISTER, index 18 in the original sprites/commands mapping.
i=18; x=(i%16)*128; y=(i//16)*128
cell=atlas.crop((x,y,x+128,y+128)); assert cell.getchannel('A').getbbox()==(0,52,96,76)
tile=cell.crop((0,52,96,76)).resize((28,7), Image.Resampling.LANCZOS)
atlas.paste((0,0,0,0),(x,y,x+128,y+128)); atlas.alpha_composite(tile,(x,y+60))
buf=BytesIO(); atlas.save(buf,format='PNG',optimize=True); files['font/glyph_E3.png']=buf.getvalue()
manifest['header']['version']=[1,0,1]; manifest['header']['name']='VoidPE Badges Quality - Compact Magister Test'
manifest['header']['description']='Original quality badges with compact MAGISTER glyph'
for m in manifest['modules']: m['version']=[1,0,1]
files['manifest.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
out=ROOT/'VoidPE-Badges-Quality-Compact-Magister-test.mcpack'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for name,raw in sorted(files.items()):
        info=zipfile.ZipInfo(name,(2020,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(info,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
print(out,hashlib.sha256(out.read_bytes()).hexdigest())
