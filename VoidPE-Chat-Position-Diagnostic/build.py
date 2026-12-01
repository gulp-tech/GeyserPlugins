#!/usr/bin/env python3
"""Diagnostic of inline-ruler computations in both chat screens, not a fix."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import copy,hashlib,json,sys

EXPECTED='3adc5ad9b04d8e2f2ef48da2ff5d0e20a90e6f87157a86d4747d940347cb3135'

def build(source,dest):
    assert hashlib.sha256(source.read_bytes()).hexdigest()==EXPECTED
    with ZipFile(source) as old:
        assert old.testzip() is None and len(old.namelist())==len(set(old.namelist()))
        manifest=json.loads(old.read('manifest.json'))
        assert manifest['header']['version']==[1,0,45]
        manifest['header']['name']='VoidPE Chat Position Diagnostic'
        manifest['header']['description']='Temporary diagnostics; not a working fix'
        manifest['header']['version']=[1,0,46]
        for m in manifest['modules']:
            if m.get('type')=='resources':m['version']=[1,0,46]
        outuis={}
        for file,path,hud in [('ui/hud_screen.json','chat_grid_item/chat_background/chat_text',True),('ui/chat_screen.json','messages_text/text',False)]:
            ui=json.loads(old.read(file));mods=ui[path]['modifications'];r=mods[0]['value'][0]['voidpe_ruler']
            # Independent siblings compute values without reading the invisible
            # ruler, avoiding assumptions about visibility/scope of that control.
            base={'type':'label','size':[280,9],'anchor_from':'top_left','anchor_to':'top_left',
                  'layer':70 if hud else 40,'color':[1,1,0],'shadow':True,'localize':False,
                  'font_type':'$chat_font_type','font_scale_factor':'$chat_font_scale_factor'}
            if hud:base['anims']=['@hud.anim_chat_txt_wait']
            bindings=copy.deepcopy(r['bindings'])
            number=copy.deepcopy(base);number.update({'text':'#debug_numbers','offset':[0,11],
                  'bindings':bindings+[{'binding_type':'view','source_property_name':"('I=' + #vpe_index + ' P=' + #vpe_position + ' V=' + (#vpe_valid * 1))",'target_property_name':'#debug_numbers'}]})
            leading=copy.deepcopy(base);leading.update({'text':'#vpe_leading','offset':[30,22],'bindings':copy.deepcopy(r['bindings'])})
            legend=copy.deepcopy(base);legend.update({'text':'PRE','offset':[0,22]})
            mods[0]['value'] += [{'voidpe_numbers':number},{'voidpe_prefix_legend':legend},{'voidpe_prefix':leading}]
            outuis[file]=json.dumps(ui,ensure_ascii=False,indent=2).encode()
        with ZipFile(dest,'w',ZIP_DEFLATED,compresslevel=9) as out:
            for entry in old.infolist():
                if entry.filename=='manifest.json':data=json.dumps(manifest,ensure_ascii=False,indent=2).encode()
                elif entry.filename in outuis:data=outuis[entry.filename]
                else:data=old.read(entry)
                out.writestr(entry,data)

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: build.py 1.0.45.mcpack diagnostic.mcpack')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
