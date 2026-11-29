#!/usr/bin/env python3
"""Use higher-resolution original rank artwork in Bedrock font glyphs."""
from io import BytesIO
from pathlib import Path
import hashlib
import json
import sys
import zipfile
from PIL import Image,ImageFilter

SOURCE_SHA='4f4a7b67a7a42d2e2e9702f440f8081154a052df89bdcda86890e23cf3c92f73'
RANKS=['igrok','putnik','voin','strazh','prizrak','fantom','feniks','vladyka','youtube','tiktok','stazher','helper','moder','kurator','creator']
CELL=128;WIDTH=64;HEIGHT=16;Y=56

def make_atlas(pack):
    atlas=Image.open(BytesIO(pack.read('font/glyph_E2.png'))).convert('RGBA')
    if atlas.size!=(CELL*16,CELL*16):raise ValueError('Unexpected atlas size')
    for index,name in enumerate(RANKS,1):
        src=Image.open(BytesIO(pack.read('textures/ui/rankhd/'+name+'.png'))).convert('RGBA')
        if src.size!=(512,128):raise ValueError('Unexpected badge dimensions')
        sprite=src.resize((WIDTH,HEIGHT),Image.Resampling.LANCZOS)
        sprite=sprite.filter(ImageFilter.UnsharpMask(radius=0.6,percent=90,threshold=2))
        x=index*CELL
        atlas.paste((0,0,0,0),(x,0,x+CELL,CELL));atlas.paste(sprite,(x,Y))
    out=BytesIO();atlas.save(out,'PNG',optimize=True);return out.getvalue()

def build(source,dest):
    if source.resolve()==dest.resolve():raise ValueError('Output must differ from input')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=SOURCE_SHA:raise ValueError('Unexpected input pack')
    with zipfile.ZipFile(source) as src:
        if len(src.namelist())!=len(set(src.namelist())):raise ValueError('Duplicate files')
        manifest=json.loads(src.read('manifest.json'));manifest['header']['version']=[1,0,31]
        for module in manifest['modules']:
            if module.get('type')=='resources':module['version']=[1,0,31]
        atlas=make_atlas(src)
        with zipfile.ZipFile(dest,'w') as out:
            for entry in src.infolist():
                if entry.filename=='manifest.json':data=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
                elif entry.filename=='font/glyph_E2.png':data=atlas
                else:data=src.read(entry)
                out.writestr(entry,data)
    print(dest,hashlib.sha256(dest.read_bytes()).hexdigest())

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: python3 build_large.py old.mcpack output.mcpack')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
