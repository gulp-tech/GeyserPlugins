#!/usr/bin/env python3
"""Adjust the 1.0.67 event overlay vertically based on the player's screenshot."""
import json,sys,zipfile
from pathlib import Path
root=Path(__file__).resolve().parent
with zipfile.ZipFile(sys.argv[1]) as z: files={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
manifest=json.loads(files['manifest.json']);assert manifest['header']['version']==[1,0,67]
manifest['header']['name']='VoidPE Event HUD Higher Test';manifest['header']['description']='Raised event panel above scoreboard'
manifest['header']['version']=[1,0,68]
for m in manifest['modules']:m['version']=[1,0,68]
files['manifest.json']=json.dumps(manifest,ensure_ascii=False,indent=2).encode()
hud=json.loads(files['ui/hud_screen.json']);grid=hud['voidpe_event_grid'];assert grid['offset']==[2,-5];grid['offset']=[2,-70]
files['ui/hud_screen.json']=json.dumps(hud,ensure_ascii=False,indent=2).encode()
out=root/'Geyser/packs/VoidPE-Event-HUD-Higher-1.0.68.mcpack'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
 for n,data in files.items():z.writestr(n,data)
print(out)
