#!/usr/bin/env python3
"""Temporary HUD diagnostic for the #chat_text collection, not a finished fix."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib,json,sys

SHA='b3a5f03d661a471b4f0a6bf5a6ca72ebef2209a4588020389e89cbbb67410270'

def build(src,dest):
    assert hashlib.sha256(src.read_bytes()).hexdigest()==SHA
    with ZipFile(src) as old:
        assert old.testzip() is None and len(old.namelist())==len(set(old.namelist()))
        m=json.loads(old.read('manifest.json'));assert m['header']['version']==[1,0,43]
        m['header']['name']='VoidPE Chat Collection Diagnostic ONLY'
        m['header']['description']='Temporary chat collection binding diagnostic; not a finished fix'
        m['header']['version']=[1,0,44]
        for module in m['modules']:
            if module.get('type')=='resources':module['version']=[1,0,44]
        hud=json.loads(old.read('ui/hud_screen.json'))
        controls=hud['chat_grid_item/chat_background/chat_text']['modifications'][0]['value']
        ruler=controls[0]['voidpe_ruler'];old_binding=ruler['bindings'][0]
        assert old_binding['source_control_name']=='chat_text' and old_binding['target_property_name']=='#vpe_raw'
        ruler['bindings'][0]={
            'binding_name':'#chat_text','binding_name_override':'#vpe_raw',
            'binding_type':'collection','binding_collection_name':'chat_text_grid','binding_condition':'once'}
        # Show the raw collection value as well. This can contain chat text;
        # use a private test server and remove the diagnostic after testing.
        common={'type':'label','size':[220,9],'anchor_from':'top_left','anchor_to':'top_left',
                'layer':70,'color':[1,1,0],'shadow':True,'localize':False,'font_scale_factor':1.0,
                'anims':['@hud.anim_chat_txt_wait']}
        controls.append({'voidpe_debug_collection_marker':dict(common,text='COL',offset=[0,22])})
        controls.append({'voidpe_debug_collection':dict(common,text='#text',offset=[26,22],bindings=[{
            'binding_name':'#chat_text','binding_name_override':'#text',
            'binding_type':'collection','binding_collection_name':'chat_text_grid','binding_condition':'once'}])})
        with ZipFile(dest,'w',ZIP_DEFLATED,compresslevel=9) as out:
            for entry in old.infolist():
                if entry.filename=='manifest.json':data=json.dumps(m,ensure_ascii=False,indent=2).encode()
                elif entry.filename=='ui/hud_screen.json':data=json.dumps(hud,ensure_ascii=False,indent=2).encode()
                else:data=old.read(entry)
                out.writestr(entry,data)

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: build.py diagnostic-1.0.43.mcpack output.mcpack')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
