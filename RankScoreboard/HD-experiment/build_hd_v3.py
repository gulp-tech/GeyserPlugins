#!/usr/bin/env python3
"""Remove likely white-matte specks at outer edges of HD v2 rank images."""
from io import BytesIO
from pathlib import Path
import hashlib
import json
import sys
import zipfile
from PIL import Image
from build_hd import RANKS

SOURCE_SHA256='e6dc5b1fb3a2866a30c4d5c2979f1e1513fc1694f2b8a9d2e7b0e36db7c46a15'

def clean_edge(data):
    """Dematte pale, near-neutral edge pixels against nearby dark outline.

    Only pixels adjacent to transparency are candidates; artwork, lettering,
    and saturated outlines are otherwise unchanged. Existing almost-transparent
    matte residue is made transparent. This is an approximation, not a perfect
    reconstruction of the pre-white-background artwork.
    """
    src=Image.open(BytesIO(data)).convert('RGBA'); dst=src.copy()
    pixels=src.load(); out=dst.load(); width,height=src.size
    for y in range(height):
        for x in range(width):
            r,g,b,a=pixels[x,y]
            if a<8:
                out[x,y]=(0,0,0,0)
                continue
            if a!=255 or min(r,g,b)<110 or max(r,g,b)-min(r,g,b)>45:
                continue
            outside=False; candidates=[]
            for dy in range(-2,3):
                for dx in range(-2,3):
                    xx=x+dx; yy=y+dy
                    if not (0<=xx<width and 0<=yy<height):
                        outside=True
                        continue
                    q=pixels[xx,yy]
                    if q[3]<16: outside=True
                    if q[3]>240 and max(q[:3])<110: candidates.append(q[:3])
            if outside and candidates:
                fg=min(candidates,key=sum)
                denominator=sum((255-c)**2 for c in fg)
                coverage=sum((255-c)*(255-f) for c,f in zip((r,g,b),fg))/denominator
                alpha=max(0,min(255,round(255*coverage)))
                out[x,y]=fg+(alpha,)
    result=BytesIO();dst.save(result,format='PNG',optimize=True)
    return result.getvalue()

def build(source,dest):
    if source.resolve()==dest.resolve(): raise ValueError('Output must differ from input')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=SOURCE_SHA256: raise ValueError('Unexpected HD v2 pack')
    paths={'textures/ui/rankhd/'+name+'.png' for name in RANKS}
    with zipfile.ZipFile(source) as src:
        if len(src.namelist())!=len(set(src.namelist())) or not paths.issubset(src.namelist()):
            raise ValueError('Duplicate or missing files')
        manifest=json.loads(src.read('manifest.json'))
        manifest['header']['version']=[1,0,20]
        for module in manifest['modules']:
            if module.get('type')=='resources':module['version']=[1,0,20]
        with zipfile.ZipFile(dest,'w') as out:
            for entry in src.infolist():
                if entry.filename=='manifest.json':
                    data=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
                elif entry.filename in paths:
                    data=clean_edge(src.read(entry))
                else:data=src.read(entry)
                out.writestr(entry,data)
    print(dest,hashlib.sha256(dest.read_bytes()).hexdigest())

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: python3 build_hd_v3.py hd-v2.mcpack hd-v3.mcpack')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
