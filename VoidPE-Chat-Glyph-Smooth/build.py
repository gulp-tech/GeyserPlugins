#!/usr/bin/env python3
"""Smooth the EXISTING small font glyphs. Does not create a high-res UI sprite.

Requires Pillow. Input is the exact 1.0.37 pack. This is an unverified client
experiment: resampling can soften details and alpha/spacing may vary in Bedrock.
"""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from io import BytesIO
import hashlib,json,sys
from PIL import Image

EXPECTED='9e7621bb0cc85111ee6d507156cc6b2f6bc551c68771e976016d70547b0a745f'

def build(source,dest):
    assert hashlib.sha256(source.read_bytes()).hexdigest()==EXPECTED
    with ZipFile(source) as src:
        assert src.testzip() is None and len(src.namelist())==len(set(src.namelist()))
        m=json.loads(src.read('manifest.json'));assert m['header']['version']==[1,0,37]
        m['header']['name']='VoidPE Smooth Glyph Test'
        m['header']['description']='Experimental smoother small chat glyphs; not high resolution'
        m['header']['version']=[1,0,47]
        for module in m['modules']:
            if module.get('type')=='resources':module['version']=[1,0,47]
        atlas=Image.open(BytesIO(src.read('font/glyph_E3.png'))).convert('RGBA')
        assert atlas.size==(2048,2048)
        for i in range(1,25):
            x=(i%16)*128;y=(i//16)*128
            original=atlas.crop((x,y,x+128,y+128))
            assert original.getbbox()==(0,58,48,70),(i,original.getbbox())
            sprite=Image.open(BytesIO(src.read(f'textures/ui/lavamine_prefix/{i:02}.png'))).convert('RGBA')
            assert sprite.size==(512,128)
            # Pillow resamples RGBA in premultiplied-alpha space, reducing
            # jagged edges but preserving the same 48x12 glyph footprint.
            sprite=sprite.resize((48,12),Image.Resampling.LANCZOS)
            new=Image.new('RGBA',(128,128),(0,0,0,0));new.paste(sprite,(0,58))
            assert new.getbbox()==original.getbbox(),(i,new.getbbox())
            atlas.paste(new,(x,y))
        out=BytesIO();atlas.save(out,format='PNG',optimize=True)
        with ZipFile(dest,'w',ZIP_DEFLATED,compresslevel=9) as result:
            for entry in src.infolist():
                if entry.filename=='manifest.json':data=json.dumps(m,ensure_ascii=False,indent=2).encode()
                elif entry.filename=='font/glyph_E3.png':data=out.getvalue()
                else:data=src.read(entry)
                result.writestr(entry,data)
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: build.py old-1.0.37.mcpack output.mcpack')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
