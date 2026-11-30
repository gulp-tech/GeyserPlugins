#!/usr/bin/env python3
"""Resize E3 inline glyphs and move scoreboard sprites closer, preserving old pack.
Usage: python3 build.py /path/to/LavaMine-Scoreboard-Prefixes.mcpack
Requires Pillow. No in-game testing performed.
"""
from io import BytesIO
from pathlib import Path
import json,sys,zipfile
from PIL import Image,ImageFilter

OUT=Path(__file__).resolve().parent/'VoidPE-Prefixes-Compact.mcpack'

def build(source):
    with zipfile.ZipFile(source) as z:
        assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
        manifest=json.loads(z.read('manifest.json'))
        assert manifest['header']['uuid']=='df95d9cd-4ced-4df6-857b-076208716b69'
        assert manifest['header']['version']==[1,0,33]
        manifest['header']['version']=[1,0,34]
        manifest['header']['name']='VoidPE Scoreboard + Compact Prefixes'
        for m in manifest['modules']:
            if m.get('type')=='resources':m['version']=[1,0,34]
        ui=json.loads(z.read('ui/scoreboards.json'))
        panel=ui['scoreboard_sidebar_player'];count=0
        for item in panel['controls']:
            for name,control in item.items():
                if name.startswith('lavamine_rank_') and name!='lavamine_rank_reserve':
                    assert control['offset']==[36,-1] and control['size']==[42,11]
                    control['offset']=[29,-1];count+=1
        assert count==24
        atlas=Image.new('RGBA',(2048,2048),(0,0,0,0))
        for i in range(1,25):
            img=Image.open(BytesIO(z.read(f'textures/ui/lavamine_prefix/{i:02}.png'))).convert('RGBA')
            assert img.size==(512,128)
            # 25% smaller physically than previous 64x16; lightly sharpen after downsampling.
            tile=img.resize((48,12),Image.Resampling.LANCZOS)
            alpha=tile.getchannel('A')
            tile=tile.convert('RGB').filter(ImageFilter.UnsharpMask(radius=.7,percent=100,threshold=2)).convert('RGBA')
            tile.putalpha(alpha)
            atlas.alpha_composite(tile,((i%16)*128,(i//16)*128+58))
        buffer=BytesIO();atlas.save(buffer,format='PNG',optimize=True)
        changes={'manifest.json':json.dumps(manifest,ensure_ascii=False,indent=2).encode(),
                 'ui/scoreboards.json':json.dumps(ui,ensure_ascii=False,indent=2).encode(),
                 'font/glyph_E3.png':buffer.getvalue()}
        with zipfile.ZipFile(OUT,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as out:
            for entry in z.infolist():out.writestr(entry.filename,changes.get(entry.filename,z.read(entry)))
    print('Built',OUT)

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit(__doc__)
    build(Path(sys.argv[1]))
