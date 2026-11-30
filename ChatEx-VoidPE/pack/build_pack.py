#!/usr/bin/env python3
"""Experimental Bedrock chat UI badge overlay. Requires Pillow, json5.
Usage: python3 build_pack.py /path/to/VoidPE-Scoreboard-Gap.mcpack output.mcpack
"""
from io import BytesIO
from pathlib import Path
import json,sys,zipfile
from PIL import Image

HERE=Path(__file__).resolve().parent
LABELS=['OWNER','ZAM.OWNER','GL.ADMIN','DEVELOPER','ADMIN','CURATOR.SOSTAVA','CURATOR.MEDIA','CT.MODERATOR','MEDIA-SPECIAL','MODERATOR','HELPER','BUILDER','ML.HELPER','GHOST','TIKTOK','YOUTUBE','ROCKET','MAGISTER','MOON','NEO','PALADIN','GUARDIAN','METEOR','STAR']

def test_expr(src):
    clean=src
    for i,label in enumerate(LABELS,1):
        token=chr(0xE400+i)+'['+label+']'
        clean=f"({clean} - '{token}')"
    return clean, f'(not ({clean} = {src}))'

def controls(hud):
    source='#chat_text' if hud else '#text'
    clean,has_badge=test_expr(source)
    base={'type':'label','size':['100% - 5px','default'] if hud else ['100% - 3px','default'],
          'anchor_from':'top_left','anchor_to':'top_left', 'color':'$chat_text_color',
          'enable_profanity_filter':True,'localize':False,'font_type':'$chat_font_type',
          'font_scale_factor':'$chat_font_scale_factor','line_padding':'$chat_line_spacing',
          'layer':31 if hud else 2}
    if hud:base.update({'shadow':True,'anims':['@hud.anim_chat_txt_wait']})
    else:base['text_tts']='#text_tts'
    def bindings(*extra):
        result=[]
        if hud:result.append({'binding_name':'#chat_text','binding_type':'collection','binding_collection_name':'chat_text_grid','binding_condition':'once'})
        result.extend(extra)
        return result
    vanilla=dict(base,text=source,offset=[2,0] if hud else [0,0])
    vanilla['bindings']=bindings({'binding_type':'view','source_property_name':f'(not {has_badge})','target_property_name':'#visible'})
    rank=dict(base,text='#badge_clean',offset=[47,0],size=['100% - 49px','default'])
    rank['bindings']=bindings({'binding_type':'view','source_property_name':clean,'target_property_name':'#badge_clean'},
                               {'binding_type':'view','source_property_name':has_badge,'target_property_name':'#visible'})
    items=[{'voidpe_plain':vanilla},{'voidpe_rank_text':rank}]
    for i,label in enumerate(LABELS,1):
        token=chr(0xE400+i)+'['+label+']'
        picture={'type':'image','texture':f'textures/ui/lavamine_prefix/{i:02}',
                 'size':[42,11],'offset':[2,0],'anchor_from':'top_left','anchor_to':'top_left',
                 'layer':32 if hud else 3,
                 'bindings':bindings({'binding_type':'view','source_property_name':f"(not (({source} - '{token}') = {source}))",'target_property_name':'#visible'})}
        if hud:picture['anims']=['@hud.anim_chat_txt_wait']
        items.append({f'voidpe_badge_{i:02}':picture})
    return items

def build(source,dest):
    # Minimal message-row templates based on Mojang bedrock-samples commit
    # 15701fa9c13923f12662984c32c124327e40e3d3; client compatibility is not tested.
    bg={'type':'image','texture':'textures/ui/Black','alpha':'$chat_background_opacity',
        'size':['100%','100%c'],'anims':['@hud.anim_chat_bg_wait'],'controls':controls(True)}
    huditem={'type':'panel','layer':1,'size':['100%-2px','100%c'],
             'anchor_from':'top_left','anchor_to':'top_left',
             'bindings':[{'binding_name':'(not #on_new_death_screen)','binding_name_override':'#visible'}],
             'controls':[{'chat_background':bg}]}
    messages={'type':'panel','size':['100%','100%c'],
              'bindings':[{'binding_name':'#chat_visible','binding_name_override':'#visible'}],
              'controls':controls(False)}
    # These overrides intentionally affect just the message row templates, not the full HUD/screen.
    uihud={'namespace':'hud','chat_grid_item':huditem}
    uichat={'namespace':'chat','messages_text':messages}
    with zipfile.ZipFile(source) as z:
        assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
        assert 'ui/hud_screen.json' not in z.namelist() and 'ui/chat_screen.json' not in z.namelist()
        assert 'font/glyph_E4.png' not in z.namelist()
        m=json.loads(z.read('manifest.json'))
        assert m['header']['uuid']=='df95d9cd-4ced-4df6-857b-076208716b69' and m['header']['version']==[1,0,37]
        m['header']['name']='VoidPE Chat Badge UI EXPERIMENTAL';m['header']['version']=[1,0,38]
        for mod in m['modules']:
            if mod.get('type')=='resources':mod['version']=[1,0,38]
        raw=BytesIO();Image.new('RGBA',(256,256),(0,0,0,0)).save(raw,format='PNG')
        with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as out:
            for entry in z.infolist():
                data=json.dumps(m,ensure_ascii=False,indent=2).encode() if entry.filename=='manifest.json' else z.read(entry)
                out.writestr(entry.filename,data)
            out.writestr('font/glyph_E4.png',raw.getvalue())
            out.writestr('ui/hud_screen.json',json.dumps(uihud,ensure_ascii=False,indent=2).encode())
            out.writestr('ui/chat_screen.json',json.dumps(uichat,ensure_ascii=False,indent=2).encode())
    print('Built experimental pack',dest)
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit(__doc__)
    build(Path(sys.argv[1]),Path(sys.argv[2]))
