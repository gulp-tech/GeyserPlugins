#!/usr/bin/env python3
import importlib.util,io,json,subprocess,sys,tempfile,zipfile
from pathlib import Path
from PIL import Image,ImageChops
import yaml
root=Path(__file__).resolve().parents[1]
base=Path(sys.argv[1]);source=Path(sys.argv[2]);menus=Path(sys.argv[3])
spec=importlib.util.spec_from_file_location('patch',root/'patch_menus.py');patch=importlib.util.module_from_spec(spec);spec.loader.exec_module(patch)
pack=root/'Geyser/packs/VoidPE-Shop-UI-1.0.63.mcpack'
with zipfile.ZipFile(base) as a,zipfile.ZipFile(pack) as b,zipfile.ZipFile(source) as s:
    a_entries={n:a.read(n) for n in a.namelist() if not n.endswith('/')}; b_entries={n:b.read(n) for n in b.namelist() if not n.endswith('/')}
    changed={n for n in a_entries if a_entries[n]!=b_entries[n]}
    assert changed=={'manifest.json','textures/item_texture.json'},changed
    assert set(b_entries)-set(a_entries)=={'textures/items/voidpe_shop/back.png','textures/items/voidpe_shop/forward.png','ui/pause_screen.json','ui/progress_screen.json'}
    assert b_entries['textures/items/voidpe_shop/back.png']==s.read(next(n for n in s.namelist() if n.endswith('/textures/gui/arrow_back.png')))
    im=Image.open(io.BytesIO(b_entries['textures/items/voidpe_shop/back.png'])).convert('RGBA').transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    assert ImageChops.difference(im,Image.open(io.BytesIO(b_entries['textures/items/voidpe_shop/forward.png'])).convert('RGBA')).getbbox() is None
    for n in ('ui/pause_screen.json','ui/progress_screen.json','textures/item_texture.json','manifest.json'):json.loads(b_entries[n])
    assert json.loads(b_entries['manifest.json'])['header']['version']==[1,0,63]
    assert 'voidepe.millida.trade' in b_entries['ui/pause_screen.json'].decode() and 't.me/voidpe_bedrock' in b_entries['ui/pause_screen.json'].decode()
    assert 'voidpe_scoreboard_logo' in b_entries['ui/progress_screen.json'].decode()
    for n in ('ui/scoreboards.json','ui/hud_screen.json','ui/chat_screen.json','font/glyph_E0.png','textures/ui/voidpe_scoreboard_logo.png'):assert b_entries[n]==a_entries[n]
with tempfile.TemporaryDirectory() as t:
    out=Path(t)/'out'; subprocess.run([sys.executable,str(root/'patch_menus.py'),str(menus),str(out)],check=True,stdout=subprocess.DEVNULL)
    for rel,(name,mat,num) in patch.TARGETS.items():
        original=yaml.safe_load((menus/rel).read_text());changed=yaml.safe_load((out/rel).read_text())
        assert changed['items'][name].pop('model_data')==num
        if rel=='shop.yml':assert changed['items'][patch.FORWARD_TARGET[1]].pop('model_data')==patch.FORWARD
        assert original==changed,rel
    sold=yaml.safe_load((out/'shop_monetka_gui/consumables.yml').read_text())['items']['Стрелы']
    assert sold['material']=='ARROW' and 'model_data' not in sold
    p=subprocess.run([sys.executable,str(root/'patch_menus.py'),str(out),str(Path(t)/'again')],capture_output=True)
    assert p.returncode!=0 and not (Path(t)/'again').exists()
print('OK: unchanged base assets, arrows, targeted YAML, sale item, fail-closed patch')
