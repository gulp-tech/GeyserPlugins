import json,sys,zipfile
from pathlib import Path
r=Path(__file__).resolve().parents[1]
with zipfile.ZipFile(sys.argv[1]) as old,zipfile.ZipFile(r/'Geyser/packs/VoidPE-Event-HUD-1.0.66.mcpack') as new:
 a={n:old.read(n) for n in old.namelist() if not n.endswith('/')};b={n:new.read(n) for n in new.namelist() if not n.endswith('/')}
 assert set(a)==set(b)
 assert {n for n in a if a[n]!=b[n]}=={'manifest.json','ui/hud_screen.json'}
 j=json.loads(b['manifest.json']);assert j['header']['version']==[1,0,66]
 h1=json.loads(a['ui/hud_screen.json']);h2=json.loads(b['ui/hud_screen.json']);assert all(h2[k]==v for k,v in h1.items())
 assert h2['boss_health_panel/boss_name']['bindings'][0]['target_property_name']=='#visible'
 assert h2['boss_health_panel/progress_bar_for_collections']['bindings'][0]['target_property_name']=='#visible'
 assert '[VPEVENT]' in json.dumps(h2['voidpe_event_row'],ensure_ascii=False)
 assert h2['voidpe_event_grid']['collection_name']=='boss_bars'
 for k in ('ui/scoreboards.json','ui/chat_screen.json','ui/pause_screen.json','ui/progress_screen.json'):assert a[k]==b[k]
print('OK: old HUD untouched, only HUD and manifest changed; marker/vanilla boss filtering configured')
