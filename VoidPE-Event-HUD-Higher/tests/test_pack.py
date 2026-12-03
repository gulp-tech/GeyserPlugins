import json,sys,zipfile
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'Geyser/packs/VoidPE-Event-HUD-Higher-1.0.68.mcpack'
with zipfile.ZipFile(sys.argv[1]) as a,zipfile.ZipFile(p) as b:
 old={n:a.read(n) for n in a.namelist() if not n.endswith('/')};new={n:b.read(n) for n in b.namelist() if not n.endswith('/')}
 assert set(old)==set(new)
 assert {n for n in old if old[n]!=new[n]}=={'manifest.json','ui/hud_screen.json'}
 before=json.loads(old['ui/hud_screen.json']);after=json.loads(new['ui/hud_screen.json']);assert after['voidpe_event_grid']['offset']==[2,-70]
 after['voidpe_event_grid']['offset']=[2,-5];assert before==after
 assert json.loads(new['manifest.json'])['header']['version']==[1,0,68]
 assert old['ui/scoreboards.json']==new['ui/scoreboards.json']
print('OK: only vertical offset and manifest changed; scoreboard, text and plugin are untouched')
