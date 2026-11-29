#!/usr/bin/env python3
"""Experimental Bedrock scoreboard images, not production-ready.

Requires Pillow. Usage: python3 build_hd.py ranks-pack.zip v5.mcpack out.mcpack
This does not contact or alter the server. Test on a separate Geyser instance.
"""
from collections import deque
from io import BytesIO
from pathlib import Path
import hashlib
import json
import sys
import zipfile
from PIL import Image

PACK_HASH='fbe39e7da1267107a4f67bf82a981171ffc0621c7ae3d757904a6481caddd838'
V5_HASH='fd585bb9ff9dcff8b4e6f6f31515211f976d1bdcb617cc25c1ad0047321aebe4'
# Prefix characters U+E201..U+E20F, in the order of the supplied pack.
RANKS=['igrok','putnik','voin','strazh','prizrak','fantom','feniks','vladyka',
       'youtube','tiktok','stazher','helper','moder','kurator','creator']
GLYPHS=[chr(0xE201+i) for i in range(15)]


def image_from_source(raw):
    """Remove the edge-connected white matte only, retaining enclosed white lettering."""
    im=Image.open(BytesIO(raw)).convert('RGB').resize((512,128),Image.Resampling.LANCZOS)
    pixels=im.load(); w,h=im.size; seen=bytearray(w*h); queue=deque()
    def add(x,y):
        pos=y*w+x
        if not seen[pos] and min(pixels[x,y])>=200:
            seen[pos]=1; queue.append((x,y))
    for x in range(w): add(x,0); add(x,h-1)
    for y in range(h): add(0,y); add(w-1,y)
    while queue:
        x,y=queue.popleft()
        for xx,yy in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if 0<=xx<w and 0<=yy<h: add(xx,yy)
    rgba=im.convert('RGBA'); dest=rgba.load()
    for y in range(h):
        for x in range(w):
            if seen[y*w+x]:
                rgb=pixels[x,y]; alpha=max(255-c for c in rgb)
                if alpha==0: dest[x,y]=(0,0,0,0)
                else:
                    color=tuple(max(0,min(255,round(255-(255-c)*255/alpha))) for c in rgb)
                    dest[x,y]=color+(alpha,)
    buf=BytesIO(); rgba.save(buf,'PNG',optimize=True); return buf.getvalue()


def ui():
    # These bindings and position are unverified hypotheses based on Mojang's
    # sidebar collection and the supplied screenshots, not a real-client test.
    collection={'binding_name':'#player_name_sidebar','binding_type':'collection',
                'binding_collection_name':'scoreboard_players'}
    stripped='#player_name_sidebar'
    for glyph in GLYPHS: stripped=f'({stripped} - \'{glyph}\')'
    has_label="(not ((#player_name_sidebar - 'Донат:') = #player_name_sidebar))"
    has_rank=f'(not ({stripped} = #player_name_sidebar))'
    matches=f'({has_label} and {has_rank})'
    def view(source,target):return {'binding_type':'view','source_property_name':source,'target_property_name':target}
    def label(text,expression):
        return {'type':'label','size':['default',10],'max_size':[100,10],
                'anchor_from':'top_left','anchor_to':'top_left','layer':2,
                'text':text,'color':'$player_name_color','locked_alpha':1.0,'localize':False,
                'bindings':[collection,view(expression,'#visible')]}
    raw=label('#player_name_sidebar',f'(not {matches})')
    clean=label('#rank_clean',matches)
    clean['bindings'].insert(1,view(stripped,'#rank_clean'))
    reserve={'type':'panel','size':[80,10],'alpha':0.0,'anchor_from':'top_left','anchor_to':'top_left',
             'bindings':[collection,view(matches,'#visible')]}
    controls=[{'plain_line':raw},{'rank_line':clean},{'rank_reserve':reserve}]
    for glyph,name in zip(GLYPHS,RANKS):
        contains=f"(not ((#player_name_sidebar - '{glyph}') = #player_name_sidebar))"
        controls.append({'rank_'+name:{'type':'image','texture':'textures/ui/rankhd/'+name,
            'size':[40,10],'offset':[38,0],'anchor_from':'top_left','anchor_to':'top_left',
            'layer':4,'bindings':[collection,view(f'({has_label} and {contains})','#visible')]}})
    return {'namespace':'scoreboard','scoreboard_sidebar/main/lists/scores':{'ignored':True},
            'scoreboard_sidebar_player':{'type':'panel','size':['100%cm',10],'max_size':[180,10],
                 'anchor_from':'top_left','anchor_to':'top_left',
                 'bindings':[{'binding_type':'collection_details','binding_collection_name':'scoreboard_players'}],
                 'controls':controls}}


def build(archive_path,v5_path,output_path):
    if output_path.resolve() in (archive_path.resolve(),v5_path.resolve()): raise ValueError('Output must differ from inputs')
    v5=v5_path.read_bytes()
    if hashlib.sha256(v5).hexdigest()!=V5_HASH: raise ValueError('Unexpected V5 pack')
    with zipfile.ZipFile(archive_path) as archive:
        original=archive.read('CleanScoreboard.mcpack')
        if hashlib.sha256(original).hexdigest()!=PACK_HASH: raise ValueError('Unexpected source pack')
        images={name:image_from_source(archive.read('ranks/'+name+'.png')) for name in RANKS}
    with zipfile.ZipFile(BytesIO(v5)) as src:
        if len(src.namelist())!=len(set(src.namelist())): raise ValueError('Duplicate paths')
        manifest=json.loads(src.read('manifest.json'))
        manifest['header']['version']=[1,0,18]
        for m in manifest['modules']:
            if m.get('type')=='resources':m['version']=[1,0,18]
        ui_data=(json.dumps(ui(),ensure_ascii=False,indent=2)+'\n').encode('utf8')
        output_path.parent.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(output_path,'w') as result:
            for entry in src.infolist():
                if entry.filename=='ui/scoreboards.json': data=ui_data
                elif entry.filename=='manifest.json': data=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
                else:data=src.read(entry)
                result.writestr(entry,data)
            for name,data in images.items():
                result.writestr('textures/ui/rankhd/'+name+'.png',data,compress_type=zipfile.ZIP_DEFLATED)
    print(f'EXPERIMENTAL {output_path} sha256={hashlib.sha256(output_path.read_bytes()).hexdigest()}')

if __name__=='__main__':
    if len(sys.argv)!=4:raise SystemExit(__doc__)
    build(*map(Path,sys.argv[1:]))
