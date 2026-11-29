#!/usr/bin/env python3
"""Sharpen reduced original rank glyphs; slightly widen only the header logo."""
from io import BytesIO
from pathlib import Path
import hashlib
import json
import sys
import zipfile
from PIL import Image,ImageFilter

SOURCE_SHA='de455b020fd80ac74b3f34313245c608a1623c3b7ea6ed7d8eb97f8e4a671632'
RANKS=['igrok','putnik','voin','strazh','prizrak','fantom','feniks','vladyka','youtube','tiktok','stazher','helper','moder','kurator','creator']
CELL=128;WIDTH=48;HEIGHT=10;Y=59

def edit_ui(ui):
    logo=ui['scoreboard_sidebar/main']['modifications'][0]['value']['voidpe_logo']
    assert logo['size']==[64,18] and logo['keep_ratio'] is True
    # Requested slightly wider, not taller. A small horizontal distortion is intentional.
    logo['size']=[72,18];logo['keep_ratio']=False
    return ui

def make_atlas(pack):
    old=Image.open(BytesIO(pack.read('font/glyph_E2.png'))).convert('RGBA')
    if old.size!=(CELL*16,CELL*16):raise ValueError('Unexpected atlas dimensions')
    atlas=old.copy()
    for index,name in enumerate(RANKS,1):
        src=Image.open(BytesIO(pack.read('textures/ui/rankhd/'+name+'.png'))).convert('RGBA')
        if src.size!=(512,128):raise ValueError('Unexpected badge dimensions')
        # Preserve the supplied artwork; sharpen rather than redraw lettering.
        sprite=src.resize((WIDTH,HEIGHT),Image.Resampling.LANCZOS)
        sprite=sprite.filter(ImageFilter.UnsharpMask(radius=0.7,percent=140,threshold=2))
        x=index*CELL
        atlas.paste((0,0,0,0),(x,0,x+CELL,CELL));atlas.paste(sprite,(x,Y))
    out=BytesIO();atlas.save(out,'PNG',optimize=True);return out.getvalue()

def build(source,dest):
    if source.resolve()==dest.resolve():raise ValueError('Output must differ from input')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=SOURCE_SHA:raise ValueError('Unexpected input pack')
    with zipfile.ZipFile(source) as src:
        if len(src.namelist())!=len(set(src.namelist())):raise ValueError('Duplicate files')
        manifest=json.loads(src.read('manifest.json'));manifest['header']['version']=[1,0,30]
        for module in manifest['modules']:
            if module.get('type')=='resources':module['version']=[1,0,30]
        ui=edit_ui(json.loads(src.read('ui/scoreboards.json')));atlas=make_atlas(src)
        with zipfile.ZipFile(dest,'w') as out:
            for entry in src.infolist():
                if entry.filename=='manifest.json':data=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
                elif entry.filename=='ui/scoreboards.json':data=(json.dumps(ui,ensure_ascii=False,indent=2)+'\n').encode()
                elif entry.filename=='font/glyph_E2.png':data=atlas
                else:data=src.read(entry)
                out.writestr(entry,data)
    print(dest,hashlib.sha256(dest.read_bytes()).hexdigest())

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: python3 build_sharp.py original.mcpack output.mcpack')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
