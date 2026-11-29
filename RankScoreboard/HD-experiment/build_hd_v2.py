#!/usr/bin/env python3
"""Build HD v2 from the first experimental pack. No Bedrock client test implied."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile
from build_hd import RANKS, GLYPHS

SOURCE_SHA256='da5d28e321e17287df93455aae7b07ef3ca38d9d000b2bf68f3d710b7b5d4ba2'

def sidebar_ui():
    collection={'binding_name':'#player_name_sidebar','binding_type':'collection',
                'binding_collection_name':'scoreboard_players'}
    def view(expr,target):
        return {'binding_type':'view','source_property_name':expr,'target_property_name':target}
    clean='#player_name_sidebar'
    for char in GLYPHS: clean=f"({clean} - '{char}')"
    has_label="(not ((#player_name_sidebar - 'Донат:') = #player_name_sidebar))"
    # Render every row with one always-visible label. Its text is identical to
    # the incoming row except that rank markers are removed on ALL rows.
    # No Boolean expression can hide an ordinary scoreboard line anymore.
    label={'type':'label','size':['default',10],'max_size':[100,10],
           'anchor_from':'top_left','anchor_to':'top_left','layer':2,
           'text':'#rank_clean','color':'$player_name_color','locked_alpha':1.0,
           'localize':False,'bindings':[collection,view(clean,'#rank_clean')]}
    reserve={'type':'panel','size':[84,10],'alpha':0.0,'anchor_from':'top_left',
             'anchor_to':'top_left','bindings':[collection,view(has_label,'#visible')]}
    controls=[{'line':label},{'rank_reserve':reserve}]
    for glyph,name in zip(GLYPHS,RANKS):
        contains=f"(not ((#player_name_sidebar - '{glyph}') = #player_name_sidebar))"
        controls.append({'rank_'+name:{'type':'image','texture':'textures/ui/rankhd/'+name,
            'size':[44,11],'offset':[38,-0.5],'anchor_from':'top_left','anchor_to':'top_left',
            'layer':4,'bindings':[collection,view(f'({has_label} and {contains})','#visible')]}})
    return {'namespace':'scoreboard','scoreboard_sidebar/main/lists/scores':{'ignored':True},
            'scoreboard_sidebar_player':{'type':'panel','size':['100%cm',10],'max_size':[180,10],
                'anchor_from':'top_left','anchor_to':'top_left',
                'bindings':[{'binding_type':'collection_details','binding_collection_name':'scoreboard_players'}],
                'controls':controls}}

def build(source,dest):
    if source.resolve()==dest.resolve(): raise ValueError('Output must be a different file')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=SOURCE_SHA256: raise ValueError('Unexpected HD v1 pack')
    with zipfile.ZipFile(source) as src:
        if len(src.namelist())!=len(set(src.namelist())): raise ValueError('Duplicate paths')
        manifest=json.loads(src.read('manifest.json'))
        manifest['header']['version']=[1,0,19]
        for module in manifest['modules']:
            if module.get('type')=='resources': module['version']=[1,0,19]
        with zipfile.ZipFile(dest,'w') as out:
            for entry in src.infolist():
                if entry.filename=='manifest.json':data=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
                elif entry.filename=='ui/scoreboards.json':data=(json.dumps(sidebar_ui(),ensure_ascii=False,indent=2)+'\n').encode()
                else:data=src.read(entry)
                out.writestr(entry,data)
    print(dest,hashlib.sha256(dest.read_bytes()).hexdigest())

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: python3 build_hd_v2.py hd-v1.mcpack hd-v2.mcpack')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
