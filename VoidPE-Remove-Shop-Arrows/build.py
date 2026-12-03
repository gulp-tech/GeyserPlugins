#!/usr/bin/env python3
import io,json,sys,zipfile
from pathlib import Path
root=Path(__file__).resolve().parent
with zipfile.ZipFile(sys.argv[1]) as z:files={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
manifest=json.loads(files['manifest.json']); assert manifest['header']['version']==[1,0,64]
manifest['header']['name']='VoidPE Original Navigation Test';manifest['header']['description']='Pause logo and original shop navigation';manifest['header']['version']=[1,0,65]
for module in manifest['modules']:module['version']=[1,0,65]
files['manifest.json']=json.dumps(manifest,indent=2,ensure_ascii=False).encode()
atlas=json.loads(files['textures/item_texture.json'])
for n in ('voidpe_shop_back','voidpe_shop_forward'):del atlas['texture_data'][n]
files['textures/item_texture.json']=json.dumps(atlas,indent=2,ensure_ascii=False).encode()
for n in ('back','forward'):del files[f'textures/items/voidpe_shop/{n}.png']
out=root/'Geyser/packs/VoidPE-Original-Navigation-1.0.65.mcpack'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
 for n,raw in files.items():z.writestr(n,raw)
print(out)
