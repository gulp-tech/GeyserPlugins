#!/usr/bin/env python3
"""UNVERIFIED client test: place scoreboard sprites after dynamic clan text.

Builds on the user-provided 1.0.39 pack; requires only Python 3.
The label/format-string behavior and performance MUST be tested in Bedrock.
"""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import json
import sys

EXPECTED_SHA = '403a130baa6d0dd8b4b711f00603b8708048a33606eb61af2eb9f6335296beb7'
MAX_BYTES = 96
CHARS = [chr(0xE300+i) for i in range(1,25)]


def contains(text, marker):
    return f"(not (({text} - {marker}) = {text}))"


def make_ruler(parent, hud):
    # #vpe_raw is the untouched factory text. Find which private-use glyph
    # appears, then find its byte position by testing successive UTF-8 prefixes.
    # The invisible ruler uses the exact leading text to measure its display width.
    raw = '#vpe_raw'
    marker = '#vpe_marker'
    index = '(' + ' + '.join('(' + contains(raw, "'" + c + "'") + f' * {i})' for i,c in enumerate(CHARS,1)) + ')'
    # Construct the actual character, not the string name of a property bag key.
    # Each glyph is three UTF-8 bytes: %.3s selects it; %.0s yields nothing.
    marker_parts = []
    for c in CHARS:
        quoted = "'" + c + "'"
        present = contains(raw, quoted)
        marker_parts.append("(('%.' + (" + present + " * 3) + 's') * " + quoted + ")")
    marker_expr = '(' + ' + '.join(marker_parts) + ')'
    found = contains(f"('%.{MAX_BYTES}s' * {raw})", marker)
    tests = []
    for n in range(1, MAX_BYTES+1):
        head = f"('%.{n}s' * {raw})"
        tests.append(f"((({head} - {marker}) = {head}) * 1)")
    position = '(' + ' + '.join(tests) + ' - 2)'
    bindings = [
        {'binding_type':'view','source_control_name':parent,'resolve_sibling_scope':True,'source_property_name':'#text','target_property_name':raw},
        {'binding_type':'view','source_property_name':index,'target_property_name':'#vpe_index'},
        {'binding_type':'view','source_property_name':marker_expr,'target_property_name':marker},
        {'binding_type':'view','source_property_name':position,'target_property_name':'#vpe_position'},
        {'binding_type':'view','source_property_name':f'((#vpe_index > 0) and {found})','target_property_name':'#vpe_valid'},
        {'binding_type':'view','source_property_name':"(('%.' + #vpe_position + 's') * #vpe_raw)",'target_property_name':'#vpe_leading'},
        {'binding_type':'view','source_property_name':'#vpe_valid','target_property_name':'#visible'},
    ]
    images=[]
    for i,ch in enumerate(CHARS,1):
        pic={
            'type':'image','texture':f'textures/ui/lavamine_prefix/{i:02}',
            'size':[42,11],'offset':[0,-1], 'anchor_from':'top_right','anchor_to':'top_left',
            'layer':32 if hud else 3,'visible':False,
            'bindings':[{'binding_type':'view','source_control_name':'voidpe_ruler',
                'resolve_sibling_scope':True,'source_property_name':contains(raw,"'" + ch + "'"),
                'target_property_name':'#visible'}],
        }
        if hud: pic['anims']=['@hud.anim_chat_txt_wait']
        images.append({f'voidpe_inline_badge_{i:02}':pic})
    return {'type':'label','anchor_from':'top_left','anchor_to':'top_left',
        'size':['default','default'],'text':'#vpe_leading', 'alpha':0.0,'propagate_alpha':False,
        'font_type':'$chat_font_type','font_scale_factor':'$chat_font_scale_factor',
        'line_padding':'$chat_line_spacing','localize':False,'enable_profanity_filter':True,
        'bindings':bindings,'controls':images}


def patch_ui(ui,path,parent,hud):
    label=ui[path]
    assert set(label)=={'modifications'}
    mods=label['modifications']
    assert len(mods)==1 and mods[0]['array_name']=='controls' and len(mods[0]['value'])==24
    # The original 1.0.39 draws all badges at x=0. Replace those controls with
    # one text-measuring ruler. Original text is retained as #text for detection.
    mods[0]['value']=[{'voidpe_ruler':make_ruler(parent,hud)}]
    clean='#text'
    for c in CHARS: clean=f"({clean} - '{c}')"
    label['text']='#vpe_clean'
    mods.append({'array_name':'bindings','operation':'insert_back','value':[
        {'binding_type':'view','source_property_name':clean,'target_property_name':'#vpe_clean'}]})
    return ui


def build(src,dest):
    assert hashlib.sha256(src.read_bytes()).hexdigest()==EXPECTED_SHA, 'Input is not the user-uploaded 1.0.39 pack'
    with ZipFile(src) as old:
        assert old.testzip() is None and len(old.namelist())==len(set(old.namelist()))
        manifest=json.loads(old.read('manifest.json'))
        assert manifest['header']['version']==[1,0,39]
        manifest['header']['name']='VoidPE Inline Chat Trial 2'
        manifest['header']['description']='Experimental dynamic chat image position; client testing required'
        manifest['header']['version']=[1,0,42]
        for module in manifest['modules']:
            if module.get('type')=='resources':module['version']=[1,0,42]
        targets={
            'ui/hud_screen.json':('chat_grid_item/chat_background/chat_text','chat_text',True),
            'ui/chat_screen.json':('messages_text/text','text',False),
        }
        with ZipFile(dest,'w',ZIP_DEFLATED,compresslevel=9) as out:
            for entry in old.infolist():
                if entry.filename=='manifest.json': data=json.dumps(manifest,ensure_ascii=False,indent=2).encode()
                elif entry.filename in targets:
                    path,parent,hud=targets[entry.filename]
                    data=json.dumps(patch_ui(json.loads(old.read(entry)),path,parent,hud),ensure_ascii=False,indent=2).encode()
                else:data=old.read(entry)
                out.writestr(entry,data)

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: python3 build.py user-1.0.39.mcpack output.mcpack')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
