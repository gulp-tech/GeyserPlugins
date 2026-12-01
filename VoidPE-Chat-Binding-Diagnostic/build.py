#!/usr/bin/env python3
"""Temporary diagnostic overlay; NOT a fix. Input must be exact 1.0.42 pack."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib,json,sys

SHA='330c0c69b869e2446214f30986a4ff25309c08c28c1f6552261caf5c67bea885'

def label(text,offset,binding=None):
    obj={'type':'label','text':text,'size':[180,9], 'offset':offset,
         'anchor_from':'top_left','anchor_to':'top_left','layer':70,
         'color':[1,1,0],'shadow':True,'localize':False,'font_scale_factor':1.0,
         'anims':['@hud.anim_chat_txt_wait']}
    if binding:obj['bindings']=[binding]
    return obj

def build(src,dst):
    assert hashlib.sha256(src.read_bytes()).hexdigest()==SHA
    with ZipFile(src) as old:
        assert old.testzip() is None and len(old.namelist())==len(set(old.namelist()))
        m=json.loads(old.read('manifest.json'));assert m['header']['version']==[1,0,42]
        m['header']['name']='VoidPE Chat Diagnostic ONLY'
        m['header']['description']='Temporary diagnostic. Not a chat fix.'
        m['header']['version']=[1,0,43]
        for mod in m['modules']:
            if mod.get('type')=='resources':mod['version']=[1,0,43]
        hud=json.loads(old.read('ui/hud_screen.json'))
        target=hud['chat_grid_item/chat_background/chat_text'];mods=target['modifications']
        assert len(mods)==2 and mods[0]['array_name']=='controls'
        raw="('RAW=' + ((not ((#text - '\ue301') = #text)) * 1))"
        calc="('RANK=' + #vpe_index + ' OK=' + (#vpe_valid * 1) + ' POS=' + #vpe_position)"
        parent={'binding_type':'view','source_control_name':'chat_text','resolve_sibling_scope':True,
                'source_property_name':raw,'target_property_name':'#debug_raw'}
        sibling={'binding_type':'view','source_control_name':'voidpe_ruler','resolve_sibling_scope':True,
                 'source_property_name':calc,'target_property_name':'#debug_calc'}
        mods[0]['value'].extend([
          {'voidpe_debug_marker':label('DBG',[0,11])},
          {'voidpe_debug_raw':label('#debug_raw',[25,11],parent)},
          {'voidpe_debug_calc':label('#debug_calc',[75,11],sibling)}])
        with ZipFile(dst,'w',ZIP_DEFLATED,compresslevel=9) as out:
            for info in old.infolist():
                if info.filename=='manifest.json': data=json.dumps(m,ensure_ascii=False,indent=2).encode()
                elif info.filename=='ui/hud_screen.json': data=json.dumps(hud,ensure_ascii=False,indent=2).encode()
                else:data=old.read(info)
                out.writestr(info,data)

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: build.py 1.0.42.mcpack diagnostic.mcpack')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
