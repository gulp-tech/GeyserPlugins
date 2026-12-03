#!/usr/bin/env python3
"""Move the 1.0.66 event panel to the top-right of the scoreboard logo."""
import json,sys,zipfile
from pathlib import Path
r=Path(__file__).resolve().parent
with zipfile.ZipFile(sys.argv[1]) as z:
 files={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
m=json.loads(files['manifest.json']);assert m['header']['version']==[1,0,66]
m['header']['version']=[1,0,67]; m['header']['name']='VoidPE Event HUD Above Scoreboard Test';m['header']['description']='Event name and coordinates above scoreboard'
for module in m['modules']:module['version']=[1,0,67]
files['manifest.json']=json.dumps(m,indent=2,ensure_ascii=False).encode()
hud=json.loads(files['ui/hud_screen.json']);root=hud['root_panel'];values=root['modifications'][0]['value']; assert values==[{'voidpe_event_grid@hud.voidpe_event_grid':{}}];del hud['root_panel']
grid=hud['voidpe_event_grid'];assert grid['anchor_from']=='bottom_left' and grid['anchor_to']=='bottom_left'
grid.update({'anchor_from':'bottom_right','anchor_to':'top_right','offset':[2,-5],'size':[220,60]})
row=hud['voidpe_event_row'];row.update({'anchor_from':'bottom_right','anchor_to':'bottom_right'})
label=row['controls'][1]['voidpe_event_label'];label.update({'anchor_from':'bottom_right','anchor_to':'bottom_right','text_alignment':'right'})
files['ui/hud_screen.json']=json.dumps(hud,ensure_ascii=False,indent=2).encode()
score=json.loads(files['ui/scoreboards.json']);mods=score['scoreboard_sidebar/main']['modifications'];logos=[]
for m in mods:
 val=m['value'];vals=val if isinstance(val,list) else [val]
 for item in vals:
  if 'voidpe_logo' in item:logos.append(item['voidpe_logo'])
assert len(logos)==1 and not logos[0].get('controls')
# A child of the existing fixed-size logo follows the scoreboard's actual top,
# without changing the layout, sidebar data or the player's normal boss bars.
logos[0]['controls']=[{'voidpe_event_grid@hud.voidpe_event_grid':{}}]
files['ui/scoreboards.json']=json.dumps(score,ensure_ascii=False,indent=2).encode()
out=r/'Geyser/packs/VoidPE-Event-HUD-Above-1.0.67.mcpack'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
 for n,data in files.items():z.writestr(n,data)
print(out)
