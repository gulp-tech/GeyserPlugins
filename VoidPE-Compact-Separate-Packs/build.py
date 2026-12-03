#!/usr/bin/env python3
"""Prepare two separate packs from the exact uploads; keep E3 in the badge pack only."""
from pathlib import Path
from io import BytesIO
import hashlib,json,sys,zipfile
from PIL import Image
ROOT=Path(__file__).resolve().parent
INPUTS={
 'hud':('VoidPE-Event-HUD-Higher-1.0.68.mcpack','2deb5e0cb5c12e1947f4ef0f04b91a08320adfcc36cfc95a112a07dc6694c8a8'),
 'social':('VoidPE-Social-Badges-sharp-test.mcpack','141172b46b8d2b0287961480dce6b8b11f6fa8da1ffc76a8a74c9ee812d1b810'),
 'quality':('VoidPE-Badges-Quality.mcpack','898133fc023863574a0d98921e4caacb7f9571f5fc2d03d0067a8a39bd9b9af9'),
 'ranks':('VoidPE-Ranks-Logo.mcpack','5a526a852bf63898458db7624f7a256de92751f7cbe9193948ba4980b01baa1e'),
 'emoji':('Emojis! V-3.1.mcpack','0e7e57184a8918a768952ec86ad064b1f13f4746d29093e31e7140a8f927c830'),
}
if len(sys.argv)!=2:raise SystemExit('Usage: python3 build.py <directory of five original mcpack files>')
folder=Path(sys.argv[1]);p={}
for key,(name,expected) in INPUTS.items():
 raw=(folder/name).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=expected:raise SystemExit('Unexpected input: '+name)
 with zipfile.ZipFile(BytesIO(raw)) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  p[key]={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
hud,social,quality,ranks,emoji=(p[k] for k in ('hud','social','quality','ranks','emoji'))
assert set(quality)=={'manifest.json','font/glyph_E3.png'}
assert quality['font/glyph_E3.png']==social['font/glyph_E3.png']
assert set(social)<=set(hud)
assert {n for n in social if social[n]!=hud[n]}=={'manifest.json','font/glyph_E3.png','ui/hud_screen.json','ui/scoreboards.json'}
assert json.loads(hud['manifest.json'])['header']['uuid']==json.loads(social['manifest.json'])['header']['uuid']
for other in (ranks,emoji):assert 'font/glyph_E3.png' not in other

def manifest(files,version,name,description):
 m=json.loads(files['manifest.json']);m['header']['name']=name;m['header']['description']=description;m['header']['version']=version
 for module in m['modules']:
  if module.get('type')=='resources':module['version']=version
 files['manifest.json']=(json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode()
def save(files,name):
 out=ROOT/name
 with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for n,data in sorted(files.items()):
   info=zipfile.ZipInfo(n,(2020,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
   z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 print(out,hashlib.sha256(out.read_bytes()).hexdigest())

# Newest HUD retains every file except duplicated E3; other version of E3 lives in badge pack.
h=dict(hud);del h['font/glyph_E3.png']
assert json.loads(hud['manifest.json'])['header']['version']==[1,0,68]
manifest(h,[1,0,70],'VoidPE Event HUD Higher - separate badges test','Original event HUD without competing E3 font')
save(h,'VoidPE-Event-HUD-Higher-no-E3-1.0.70-test.mcpack')
# Only resize the 24 rank cells of the original quality font; all other cells remain untouched.
q=dict(quality);atlas=Image.open(BytesIO(q['font/glyph_E3.png'])).convert('RGBA');assert atlas.size==(2048,2048)
for i in range(1,25):
 x,y=i%16*128,i//16*128;cell=atlas.crop((x,y,x+128,y+128));assert cell.getchannel('A').getbbox()==(0,52,96,76)
 tile=cell.crop((0,52,96,76)).resize((28,7),Image.Resampling.LANCZOS)
 atlas.paste((0,0,0,0),(x,y,x+128,y+128));atlas.alpha_composite(tile,(x,y+60))
b=BytesIO();atlas.save(b,format='PNG',optimize=True);q['font/glyph_E3.png']=b.getvalue()
manifest(q,[1,0,3],'VoidPE Badges Quality - All Ranks Compact','Compact all 24 rank glyphs; separate resource pack')
save(q,'VoidPE-Badges-Quality-Compact-1.0.3-test.mcpack')
