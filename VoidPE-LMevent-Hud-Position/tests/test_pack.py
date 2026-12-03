import json,sys,zipfile
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'Geyser/packs/VoidPE-Event-HUD-Above-1.0.67.mcpack'
with zipfile.ZipFile(sys.argv[1]) as a,zipfile.ZipFile(p) as b:
 old={n:a.read(n) for n in a.namelist() if not n.endswith('/')};new={n:b.read(n) for n in b.namelist() if not n.endswith('/')}
 assert set(old)==set(new)
 assert {n for n in old if old[n]!=new[n]}=={'manifest.json','ui/hud_screen.json','ui/scoreboards.json'}
 x=json.loads(old['ui/hud_screen.json']);y=json.loads(new['ui/hud_screen.json'])
 assert x.pop('root_panel')['modifications'][0]['value']==[{'voidpe_event_grid@hud.voidpe_event_grid':{}}]
 g=y['voidpe_event_grid'];assert (g['anchor_from'],g['anchor_to'],g['offset'],g['size'])==('bottom_right','top_right',[2,-5],[220,60])
 g.update({'anchor_from':'bottom_left','anchor_to':'bottom_left','offset':[6,-62],'size':[220,90]})
 row=y['voidpe_event_row'];assert row['anchor_from']=='bottom_right' and row['anchor_to']=='bottom_right';row.update({'anchor_from':'top_left','anchor_to':'top_left'})
 label=row['controls'][1]['voidpe_event_label'];assert label.pop('text_alignment')=='right';label.update({'anchor_from':'top_left','anchor_to':'top_left'})
 assert x==y,'other HUD changes'
 s1=json.loads(old['ui/scoreboards.json']);s2=json.loads(new['ui/scoreboards.json'])
 logo=s2['scoreboard_sidebar/main']['modifications'][0]['value']['voidpe_logo'];assert logo.pop('controls')==[{'voidpe_event_grid@hud.voidpe_event_grid':{}}];assert s1==s2
 assert json.loads(new['manifest.json'])['header']['version']==[1,0,67]
 for n in ('ui/pause_screen.json','ui/progress_screen.json','ui/chat_screen.json'):assert old[n]==new[n]
print('OK: moved HUD to scoreboard logo; other controls and data retained')
