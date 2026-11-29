#!/usr/bin/env python3
"""Build a smaller experimental sidebar with the supplied VOIDPE logo."""
from collections import deque
from io import BytesIO
from pathlib import Path
import hashlib
import json
import sys
import zipfile
from PIL import Image

V4_SHA='d981e0b4cc312db7ad292c5de454a95c1c5f20799650ddb01b09b2bba7ee937e'
IMAGE_SHA='998c3502c39110e60d679faf682235e6783d0e75f00cc0eaec883f74ef73d61a'

def digest(data):return hashlib.sha256(data).hexdigest()

def logo_png(raw):
    # Remove only edge-connected near-black JPEG background, leaving the
    # supplied design intact and retaining its dark blue outline.
    image=Image.open(BytesIO(raw)).convert('RGB')
    if image.size!=(1014,282):raise ValueError('Unexpected logo dimensions')
    w,h=image.size; pixels=image.load(); mask=bytearray(w*h);q=deque()
    def add(x,y):
        n=y*w+x
        if not mask[n] and max(pixels[x,y])<28:mask[n]=1;q.append((x,y))
    for x in range(w):add(x,0);add(x,h-1)
    for y in range(h):add(0,y);add(w-1,y)
    while q:
        x,y=q.popleft()
        for xx,yy in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if 0<=xx<w and 0<=yy<h:add(xx,yy)
    rgba=image.convert('RGBA'); p=rgba.load()
    for y in range(h):
        for x in range(w):
            if mask[y*w+x]:
                r,g,b=pixels[x,y]
                # Fade JPEG background at its edge, preserving colored pixels.
                alpha=max(0,min(255,round((max(r,g,b)-8)*255/20)))
                p[x,y]=(r,g,b,alpha)
    rgba.thumbnail((1014,282),Image.Resampling.LANCZOS)
    out=BytesIO();rgba.save(out,'PNG',optimize=True);return out.getvalue()

def make_ui(ui):
    # Use targeted modifications of vanilla controls; retain the existing
    # line bindings and all unrelated UI. The client still needs visual testing.
    row=ui['scoreboard_sidebar_player']
    assert row['size']==['100%cm',10] and row['max_size']==[180,10]
    row['size']=['100%cm',8];row['max_size']=[144,8]
    count=0
    for entry in row['controls']:
        for name,c in entry.items():
            if name=='line':
                assert c['size']==['default',10] and c['max_size']==[100,10]
                c['size']=['default',8];c['max_size']=[80,8];c['font_scale_factor']=0.8
            elif name=='rank_reserve':
                assert c['size']==[88,10];c['size']=[70,8]
            elif name.startswith('rank_'):
                assert c['type']=='image' and c['size']==[48,12] and c['offset']==[38,-1]
                c['size']=[38,10];c['offset']=[30,-1];count+=1
    if count!=15:raise ValueError('Expected 15 rank images')
    ui['scoreboard_sidebar/main/displayed_objective']={'ignored':True}
    ui['scoreboard_sidebar/displayed_objective_background']={'ignored':True}
    ui['scoreboard_sidebar/main/lists']={'offset':[0,20]}
    ui['scoreboard_sidebar/main']={'modifications':[{'array_name':'controls',
        'operation':'insert_back','value':{'voidpe_logo':{'type':'image',
        'texture':'textures/ui/voidpe_scoreboard_logo','size':[70,19],
        'anchor_from':'top_middle','anchor_to':'top_middle','layer':3}}}]}
    return ui

def build(pack,logo,dest):
    if dest.resolve() in (pack.resolve(),logo.resolve()):raise ValueError('Output must differ from inputs')
    original=pack.read_bytes();image=logo.read_bytes()
    if digest(original)!=V4_SHA or digest(image)!=IMAGE_SHA:raise ValueError('Unexpected source pack or logo')
    logo_data=logo_png(image)
    with zipfile.ZipFile(BytesIO(original)) as src:
        names=src.namelist(); logo_path='textures/ui/voidpe_scoreboard_logo.png'
        if len(names)!=len(set(names)) or logo_path in names:raise ValueError('Duplicate/occupied path')
        manifest=json.loads(src.read('manifest.json'));manifest['header']['version']=[1,0,22]
        for module in manifest['modules']:
            if module.get('type')=='resources':module['version']=[1,0,22]
        ui=make_ui(json.loads(src.read('ui/scoreboards.json')))
        with zipfile.ZipFile(dest,'w') as out:
            for entry in src.infolist():
                if entry.filename=='manifest.json':data=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
                elif entry.filename=='ui/scoreboards.json':data=(json.dumps(ui,ensure_ascii=False,indent=2)+'\n').encode()
                else:data=src.read(entry)
                out.writestr(entry,data)
            out.writestr(logo_path,logo_data,compress_type=zipfile.ZIP_DEFLATED)
    print(dest,digest(dest.read_bytes()))

if __name__=='__main__':
    if len(sys.argv)!=4:raise SystemExit('Usage: python3 build_small.py v4.mcpack photo.jpg small.mcpack')
    build(*map(Path,sys.argv[1:]))
