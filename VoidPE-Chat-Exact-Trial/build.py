#!/usr/bin/env python3
"""Experimental inline sprites, using a constant marker at the prefix boundary.

NOT client-tested. Builds on the exact 1.0.45 trial. Requires config.yml from
this directory; do not deploy to production without Bedrock/Java testing.
"""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,json,sys

INPUT_SHA='3adc5ad9b04d8e2f2ef48da2ff5d0e20a90e6f87157a86d4747d940347cb3135'
MARKER='\ue400'
LIMIT=96

def ruler_patch(ruler):
    old=ruler['bindings']
    # Retain each screen's existing source binding. HUD source is the direct
    # chat_text_grid collection; history still uses a parent view binding.
    assert old[0].get('target_property_name', old[0].get('binding_name_override'))=='#vpe_raw'
    raw='#vpe_raw';m="'"+MARKER+"'"
    tests=[]
    for n in range(1,LIMIT+1):
        head=f"('%.{n}s' * {raw})"
        tests.append(f"((({head} - {m}) = {head}) * 1)")
    pos='('+' + '.join(tests)+' - 2)'
    head=f"('%.{LIMIT}s' * {raw})"
    found=f"(not (({head} - {m}) = {head}))"
    ruler['bindings']=[old[0],
        {'binding_type':'view','source_property_name':pos,'target_property_name':'#vpe_position'},
        {'binding_type':'view','source_property_name':found,'target_property_name':'#vpe_valid'},
        {'binding_type':'view','source_property_name':"(('%.' + #vpe_position + 's') * #vpe_raw)",'target_property_name':'#vpe_leading'}]
    assert len(ruler['controls'])==24
    for i,entry in enumerate(ruler['controls'],1):
        pic=entry[f'voidpe_inline_badge_{i:02}']; b=pic['bindings'][0]
        assert b['source_control_name']=='voidpe_ruler'
        ch=chr(0xe300+i)
        b['source_property_name']=f"(#vpe_valid and (not ((#vpe_raw - '{ch}') = #vpe_raw)))"

def patch(ui,path):
    label=ui[path];mods=label['modifications'];assert len(mods)==2
    ruler=mods[0]['value'][0]['voidpe_ruler'];ruler_patch(ruler)
    clean=mods[1]['value'][0]
    assert clean['target_property_name']=='#vpe_clean'
    clean['source_property_name']='('+clean['source_property_name']+" - '"+MARKER+"')"
    return ui

def build(src,dest):
    assert hashlib.sha256(src.read_bytes()).hexdigest()==INPUT_SHA
    with ZipFile(src) as old:
        assert old.testzip() is None and len(set(old.namelist()))==len(old.namelist())
        manifest=json.loads(old.read('manifest.json'));assert manifest['header']['version']==[1,0,45]
        manifest['header']['name']='VoidPE Inline Boundary Test'
        manifest['header']['description']='Experimental inline images; requires matching ChatEx config'
        manifest['header']['version']=[1,0,48]
        for m in manifest['modules']:
            if m.get('type')=='resources':m['version']=[1,0,48]
        targets={'ui/hud_screen.json':'chat_grid_item/chat_background/chat_text',
                 'ui/chat_screen.json':'messages_text/text'}
        with ZipFile(dest,'w',ZIP_DEFLATED,compresslevel=9) as out:
            for entry in old.infolist():
                if entry.filename=='manifest.json':data=json.dumps(manifest,ensure_ascii=False,indent=2).encode()
                elif entry.filename in targets:data=json.dumps(patch(json.loads(old.read(entry)),targets[entry.filename]),ensure_ascii=False,indent=2).encode()
                else:data=old.read(entry)
                out.writestr(entry,data)

def make_config(source,dest):
    text=source.read_text(encoding='utf-8')
    lines=text.splitlines(keepends=True);count=0
    for i,line in enumerate(lines):
        if line.startswith(('message-format:','global-message-format:')):
            assert line.count('%prefix')==1
            lines[i]=line.replace('%prefix',MARKER+'%prefix');count+=1
    assert count==2
    dest.write_text(''.join(lines),encoding='utf-8')

if __name__=='__main__':
    if len(sys.argv)!=5:raise SystemExit('Usage: build.py 1.0.45.mcpack out.mcpack original-config.yml out-config.yml')
    build(Path(sys.argv[1]),Path(sys.argv[2]));make_config(Path(sys.argv[3]),Path(sys.argv[4]))
