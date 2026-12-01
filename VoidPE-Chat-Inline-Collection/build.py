#!/usr/bin/env python3
"""Experimental follow-up to the 1.0.44 collection diagnostic; not client verified."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib,json,sys

SHA='330c0c69b869e2446214f30986a4ff25309c08c28c1f6552261caf5c67bea885'

def build(src,dest):
    assert hashlib.sha256(src.read_bytes()).hexdigest()==SHA, 'Expected exact 1.0.42 pack'
    with ZipFile(src) as old:
        assert old.testzip() is None and len(old.namelist())==len(set(old.namelist()))
        m=json.loads(old.read('manifest.json'));assert m['header']['version']==[1,0,42]
        m['header']['name']='VoidPE Inline Chat Collection Test'
        m['header']['description']='Experimental HUD collection binding; client test required'
        m['header']['version']=[1,0,45]
        for mod in m['modules']:
            if mod.get('type')=='resources':mod['version']=[1,0,45]
        hud=json.loads(old.read('ui/hud_screen.json'))
        ruler=hud['chat_grid_item/chat_background/chat_text']['modifications'][0]['value'][0]['voidpe_ruler']
        assert ruler['bindings'][0]['source_control_name']=='chat_text'
        ruler['bindings'][0]={'binding_name':'#chat_text','binding_name_override':'#vpe_raw',
            'binding_type':'collection','binding_collection_name':'chat_text_grid','binding_condition':'once'}
        # A hidden control may stop evaluating its bindings: do not gate the
        # ruler itself on a value calculated by its own view bindings.
        assert ruler['bindings'][-1]['target_property_name']=='#visible'
        ruler['bindings'].pop()
        # Only show a particular sprite if that marker was found in the first
        # 96 bytes; a missing or too-late prefix must not draw at a bogus x.
        for i,entry in enumerate(ruler['controls'],1):
            pic=entry[f'voidpe_inline_badge_{i:02}'];binding=pic['bindings'][0]
            ch=chr(0xe300+i);head="('%.96s' * #vpe_raw)"
            binding['source_property_name']=f"(not (({head} - '{ch}') = {head}))"
        # History has no verified collection binding; retain prior code, but
        # avoid a hidden-state evaluation cycle there as well.
        chat=json.loads(old.read('ui/chat_screen.json'))
        hr=chat['messages_text/text']['modifications'][0]['value'][0]['voidpe_ruler']
        assert hr['bindings'][-1]['target_property_name']=='#visible'
        hr['bindings'].pop()
        for i,entry in enumerate(hr['controls'],1):
            binding=entry[f'voidpe_inline_badge_{i:02}']['bindings'][0]
            ch=chr(0xe300+i);head="('%.96s' * #vpe_raw)"
            binding['source_property_name']=f"(not (({head} - '{ch}') = {head}))"
        with ZipFile(dest,'w',ZIP_DEFLATED,compresslevel=9) as out:
            for entry in old.infolist():
                if entry.filename=='manifest.json':data=json.dumps(m,ensure_ascii=False,indent=2).encode()
                elif entry.filename=='ui/hud_screen.json':data=json.dumps(hud,ensure_ascii=False,indent=2).encode()
                elif entry.filename=='ui/chat_screen.json':data=json.dumps(chat,ensure_ascii=False,indent=2).encode()
                else:data=old.read(entry)
                out.writestr(entry,data)

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: build.py 1.0.42.mcpack result.mcpack')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
