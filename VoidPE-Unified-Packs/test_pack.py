#!/usr/bin/env python3
"""Static checks of the merged resource pack; not a Bedrock rendering test."""
import json, sys, zipfile
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageChops

folder=Path(sys.argv[1]); root=Path(__file__).resolve().parent
names=['VoidPE-Event-HUD-Higher-1.0.68.mcpack','VoidPE-Social-Badges-sharp-test.mcpack','VoidPE-Badges-Quality.mcpack','VoidPE-Ranks-Logo.mcpack','Emojis! V-3.1.mcpack']
def read(p):
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == len(set(z.namelist()))
        return {n:z.read(n) for n in z.namelist() if not n.endswith('/')}
hud,social,quality,ranks,emoji = [read(folder/n) for n in names]
result=read(root/'VoidPE-Unified-1.0.69-test.mcpack')
assert set(result)==set().union(hud,social,quality,ranks,emoji)
changed={'manifest.json','font/glyph_E3.png','ui/chat_screen.json','ui/progress_screen.json','textures/item_texture.json'}
for path in set(hud)-changed: assert result[path]==hud[path], path
for source,ignore in [(ranks, {'manifest.json','ui/progress_screen.json','textures/item_texture.json'}),(emoji,{'manifest.json','pack_icon.png','ui/chat_screen.json'})]:
    for path in set(source)-ignore: assert result[path]==source[path], path
m=json.loads(result['manifest.json']); old=json.loads(hud['manifest.json'])
assert m['header']['uuid']==old['header']['uuid'] and m['header']['version']==[1,0,69]
assert m['modules'][0]['uuid']==old['modules'][0]['uuid'] and m['modules'][0]['version']==[1,0,69]
# Import only the JSON parser definitions, without invoking the build script.
import ast
source=(root/'build.py').read_text(); tree=ast.parse(source)
ns={'json':json}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('strip_json_comments','parse')],type_ignores=[]),str(root/'build.py'),'exec'),ns)
parse=ns['parse']
for path,sources in [('ui/chat_screen.json',(hud,emoji)),('ui/progress_screen.json',(hud,ranks))]:
    merged=parse(result[path])
    for src in sources:
        for key,value in parse(src[path]).items(): assert merged[key]==value,(path,key)
it=parse(result['textures/item_texture.json'])
for src in (hud,ranks):
    for key,value in parse(src['textures/item_texture.json'])['texture_data'].items(): assert it['texture_data'][key]==value,key
for name,data in result.items():
    if name.endswith('.json'): parse(data)
    if name.endswith('.png'):
        with Image.open(BytesIO(data)) as im: im.verify()
a=Image.open(BytesIO(quality['font/glyph_E3.png'])).convert('RGBA')
b=Image.open(BytesIO(result['font/glyph_E3.png'])).convert('RGBA')
for i in range(256):
    box=((i%16)*128,(i//16)*128,(i%16+1)*128,(i//16+1)*128)
    ca,cb=a.crop(box),b.crop(box)
    if 1<=i<=24:
        assert cb.getchannel('A').getbbox()==(0,60,28,67),(i,cb.getchannel('A').getbbox())
        assert ca.tobytes()!=cb.tobytes()
    else: assert ca.tobytes()==cb.tobytes(),hex(i)
assert result['font/glyph_EF.png']==emoji['font/glyph_EF.png']
print('OK: ZIP, JSON, PNG, coverage, merged UI/items, manifest, all 256 E3 cells, emoji font')
