#!/usr/bin/env python3
"""Build the combined Bedrock pack from the included base and prepared PNGs.
Requires Pillow. Static build; does not connect to a Minecraft server.
"""
from pathlib import Path
from io import BytesIO
import json, zipfile
from PIL import Image

ROOT = Path(__file__).resolve().parent
GROUPS = ['owner','zam.owner','gl.admin','developer','admin','curator.sostava','curator.media','ct.moderator','media-special','moderator','helper','builder','ml.helper','ghost','tt','yt','rocket','magister','moon','neo','paladin','guardian','meteor','star']
BASE = ROOT/'base-scoreboard.mcpack'
OUT = ROOT/'LavaMine-Scoreboard-Prefixes.mcpack'

def main():
    assert len(GROUPS) == 24 and len(set(GROUPS)) == 24
    commands=[]; mapping=['group\tcodepoint\tprefix_priority\ttexture\n']
    atlas=Image.new('RGBA',(2048,2048),(0,0,0,0)); textures={}
    for index, group in enumerate(GROUPS,1):
        cp=chr(0xE300+index); priority=1010-10*index
        path=ROOT/'sprites'/f'{index:02d}-{group}.png'
        img=Image.open(path).convert('RGBA')
        assert img.size == (512,128) and img.getchannel('A').getbbox()
        tile=img.resize((64,16),Image.Resampling.LANCZOS)
        atlas.alpha_composite(tile,((index%16)*128,(index//16)*128+56))
        texture=f'textures/ui/lavamine_prefix/{index:02d}.png'
        textures[texture]=path.read_bytes()
        commands.append(f'lp group {group} meta setprefix {priority} &f{cp}&r{{SPACE}}\n')
        mapping.append(f'{group}\tU+{ord(cp):04X}\t{priority}\t{texture}\n')
    (ROOT/'commands-console.txt').write_text(''.join(commands),encoding='utf-8')
    (ROOT/'mapping.tsv').write_text(''.join(mapping),encoding='utf-8')
    with zipfile.ZipFile(BASE) as source:
        assert source.testzip() is None
        assert len(source.namelist()) == len(set(source.namelist()))
        assert 'font/glyph_E3.png' not in source.namelist()
        ui=json.loads(source.read('ui/scoreboards.json'))
        panel=ui['scoreboard_sidebar_player']
        line=next(item['line'] for item in panel['controls'] if 'line' in item)
        binding=next(b for b in line['bindings'] if b.get('target_property_name')=='#rank_clean')
        existing=binding['source_property_name']; expr=existing
        strip='#player_name_sidebar'
        for i in range(1,25):
            cp=chr(0xE300+i)
            expr=f"({expr} - '{cp}')"
            strip=f"({strip} - '{cp}')"
        binding['source_property_name']=expr
        panel['controls'].append({'lavamine_rank_reserve':{
            'type':'panel','size':[80,9],'alpha':0.0,'anchor_from':'top_left','anchor_to':'top_left',
            'bindings':[{'binding_name':'#player_name_sidebar','binding_type':'collection','binding_collection_name':'scoreboard_players'},
                        {'binding_type':'view','source_property_name':f'(not ({strip} = #player_name_sidebar))','target_property_name':'#visible'}]}})
        for index,group in enumerate(GROUPS,1):
            cp=chr(0xE300+index)
            panel['controls'].append({f'lavamine_rank_{index:02d}':{
                'type':'image','texture':f'textures/ui/lavamine_prefix/{index:02d}',
                'size':[42,11],'offset':[36,-1], 'anchor_from':'top_left','anchor_to':'top_left','layer':4,
                'bindings':[{'binding_name':'#player_name_sidebar','binding_type':'collection','binding_collection_name':'scoreboard_players'},
                            {'binding_type':'view','source_property_name':f"(not ((#player_name_sidebar - '{cp}') = #player_name_sidebar))",'target_property_name':'#visible'}]}})
        manifest=json.loads(source.read('manifest.json'))
        assert manifest['header']['version']==[1,0,32]
        manifest['header']['name']='LavaMine Scoreboard + Prefixes'
        manifest['header']['description']='Mobile scoreboard with LavaMine rank badges'
        manifest['header']['version']=[1,0,33]
        for module in manifest['modules']:
            if module.get('type')=='resources':module['version']=[1,0,33]
        b=BytesIO();atlas.save(b,format='PNG',optimize=True)
        with zipfile.ZipFile(OUT,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as dest:
            for entry in source.infolist():
                if entry.filename=='manifest.json':data=json.dumps(manifest,ensure_ascii=False,indent=2).encode()
                elif entry.filename=='ui/scoreboards.json':data=json.dumps(ui,ensure_ascii=False,indent=2).encode()
                else:data=source.read(entry)
                dest.writestr(entry.filename,data)
            dest.writestr('font/glyph_E3.png',b.getvalue())
            for path,data in textures.items():dest.writestr(path,data)
    print(f'Built {OUT}: {len(GROUPS)} groups; no default prefix')

if __name__=='__main__':main()
