#!/usr/bin/env python3
"""Unverified position-only experiment based on exact 1.0.48 pack.

Keeps original sprites and all other assets. A horizontal stack arranges the
invisible text ruler and the visible badge as siblings, so badge children do
not affect the label's own size. Client layout/bindings require testing.
"""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,json,sys

EXPECTED='a27d132ee76a6082534a9bd0530d718392e4a17707e51d9fe2400275adc0b536'

def patch(ui,path):
    mods=ui[path]['modifications'];assert len(mods)==2
    values=mods[0]['value'];assert len(values)==1
    ruler=values[0]['voidpe_ruler'];assert ruler['type']=='label'
    source=ruler['bindings'][0];assert source.get('target_property_name',source.get('binding_name_override'))=='#vpe_raw'
    pics=ruler.pop('controls');assert len(pics)==24
    # The row obtains raw text directly from the existing screen-specific source.
    # The ruler reads the row's raw property; sprite siblings read the ruler.
    ruler['bindings'][0]={'binding_type':'view','source_control_name':'voidpe_inline_row',
        'source_property_name':'#vpe_raw','target_property_name':'#vpe_raw'}
    for i,item in enumerate(pics,1):
        img=item[f'voidpe_inline_badge_{i:02}']
        assert img['anchor_from']=='top_right' and img['anchor_to']=='top_left'
        img['anchor_from']='top_left';img['anchor_to']='top_left'
        assert img['bindings'][0]['source_control_name']=='voidpe_ruler'
        img['bindings'][0]['resolve_sibling_scope']=True
    row={'type':'stack_panel','orientation':'horizontal','size':['100%',11],
         'anchor_from':'top_left','anchor_to':'top_left','bindings':[source],
         'controls':[{'voidpe_ruler':ruler}]+pics}
    mods[0]['value']=[{'voidpe_inline_row':row}]
    return ui

def build(src,dest):
    assert hashlib.sha256(src.read_bytes()).hexdigest()==EXPECTED
    with ZipFile(src) as old:
        assert old.testzip() is None and len(set(old.namelist()))==len(old.namelist())
        m=json.loads(old.read('manifest.json'));assert m['header']['version']==[1,0,48]
        m['header']['name']='VoidPE Inline Stack Position Test'
        m['header']['description']='Experimental layout change; sprites unchanged'
        m['header']['version']=[1,0,49]
        for mod in m['modules']:
            if mod.get('type')=='resources':mod['version']=[1,0,49]
        targets={'ui/hud_screen.json':'chat_grid_item/chat_background/chat_text',
                 'ui/chat_screen.json':'messages_text/text'}
        with ZipFile(dest,'w',ZIP_DEFLATED,compresslevel=9) as out:
            for entry in old.infolist():
                if entry.filename=='manifest.json':data=json.dumps(m,ensure_ascii=False,indent=2).encode()
                elif entry.filename in targets:data=json.dumps(patch(json.loads(old.read(entry)),targets[entry.filename]),ensure_ascii=False,indent=2).encode()
                else:data=old.read(entry)
                out.writestr(entry,data)
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: build.py 1.0.48.mcpack result.mcpack')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
