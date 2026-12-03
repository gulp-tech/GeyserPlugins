#!/usr/bin/env python3
"""Build a test HUD overlay from VoidPE 1.0.65 without replacing existing controls."""
import json,sys,zipfile
from pathlib import Path
r=Path(__file__).resolve().parent
with zipfile.ZipFile(sys.argv[1]) as z: files={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
manifest=json.loads(files['manifest.json']);assert manifest['header']['version']==[1,0,65]
manifest['header']['version']=[1,0,66];manifest['header']['name']='VoidPE Event HUD Test';manifest['header']['description']='Active LMevent information, Bedrock HUD test'
for module in manifest['modules']: module['version']=[1,0,66]
files['manifest.json']=json.dumps(manifest,indent=2,ensure_ascii=False).encode()
hud=json.loads(files['ui/hud_screen.json']); marker='[VPEVENT]'
source={"type":"label","text":"#text","localize":False,"size":[0,0],"alpha":0,"bindings":[{"binding_name":"#bossName","binding_name_override":"#text","binding_type":"collection","binding_collection_name":"boss_bars"}]}
is_special="(not ((#text - '"+marker+"') = #text))"
def view(expression,target):return {"binding_type":"view","source_control_name":"voidpe_event_source","resolve_sibling_scope":True,"source_property_name":expression,"target_property_name":target}
def insert(control):return {"array_name":"controls","operation":"insert_back","value":[control]}
hud['boss_health_panel']={'modifications':[insert({'voidpe_event_source':source})]}
# Hide only the labelled carrier; other boss bars keep their ordinary rendering.
for path in ('boss_health_panel/boss_name','boss_health_panel/progress_bar_for_collections'):
 hud[path]={'bindings':[view('(not '+is_special+')','#visible')]}
hud['voidpe_event_row']={"type":"panel","size":[220,28],"anchor_from":"top_left","anchor_to":"top_left","controls":[
 {"voidpe_event_source":source},
 {"voidpe_event_label":{"type":"label","text":"#text","localize":False,"size":[220,28],"anchor_from":"top_left","anchor_to":"top_left","shadow":True,"visible":False,"bindings":[view(is_special,'#visible'),view("(#text - '"+marker+"')",'#text')]}}
]}
hud['voidpe_event_grid']={"type":"grid","grid_dimension_binding":"#boss_grid_dimension","grid_item_template":"hud.voidpe_event_row","grid_fill_direction":"vertical","collection_name":"boss_bars","anchor_from":"bottom_left","anchor_to":"bottom_left","offset":[6,-62],"size":[220,90],"layer":12,
 "bindings":[{"binding_name":"(not #on_new_death_screen)","binding_name_override":"#visible"}]}
hud['root_panel']={'modifications':[insert({'voidpe_event_grid@hud.voidpe_event_grid':{}})]}
files['ui/hud_screen.json']=json.dumps(hud,indent=2,ensure_ascii=False).encode()
out=r/'Geyser/packs/VoidPE-Event-HUD-1.0.66.mcpack'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
 for n,raw in files.items():z.writestr(n,raw)
print(out)
