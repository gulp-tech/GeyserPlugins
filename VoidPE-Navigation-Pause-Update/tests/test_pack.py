import io,json,sys,zipfile
from pathlib import Path
from PIL import Image,ImageChops
r=Path(__file__).resolve().parents[1]
with zipfile.ZipFile(sys.argv[1]) as a, zipfile.ZipFile(r/'Geyser/packs/VoidPE-Navigation-Pause-1.0.64.mcpack') as b:
 A={n:a.read(n) for n in a.namelist() if not n.endswith('/')};B={n:b.read(n) for n in b.namelist() if not n.endswith('/')}
 assert set(A)==set(B)
 assert {n for n in A if A[n]!=B[n]}=={'manifest.json','ui/pause_screen.json','textures/items/voidpe_shop/back.png','textures/items/voidpe_shop/forward.png'}
 old=json.loads(A['ui/pause_screen.json']);new=json.loads(B['ui/pause_screen.json']);assert new.pop('menu_background/button_panel/title_image/image')=={'texture':'textures/ui/voidpe_scoreboard_logo','size':['72%','100%']};assert old==new
 manifest=json.loads(B['manifest.json']);assert manifest['header']['version']==[1,0,64]
 back=Image.open(io.BytesIO(B['textures/items/voidpe_shop/back.png'])).convert('RGBA');forward=Image.open(io.BytesIO(B['textures/items/voidpe_shop/forward.png'])).convert('RGBA')
 assert back.size==(64,64) and back.getpixel((0,0))[3]==0 and back.getbbox() is not None
 assert ImageChops.difference(back.transpose(Image.Transpose.FLIP_LEFT_RIGHT),forward).getbbox() is None
 assert B['textures/ui/voidpe_scoreboard_logo.png']==A['textures/ui/voidpe_scoreboard_logo.png']
 mapping=json.loads((r/'Geyser/custom_mappings/voidpe-shop-arrows.json').read_text());assert [entries[0]['texture_size'] for entries in mapping['items'].values()]==[64,64]
 print('OK: only 4 changed pack files, pause links unchanged, icons transparent/mirrored, mapping 64px')
