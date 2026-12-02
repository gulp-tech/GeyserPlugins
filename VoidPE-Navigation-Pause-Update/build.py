#!/usr/bin/env python3
"""Create the test pack from the previous 1.0.63 pack and two generated icons."""
import json,sys,zipfile
from pathlib import Path
root=Path(__file__).resolve().parent
with zipfile.ZipFile(sys.argv[1]) as z: files={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
manifest=json.loads(files['manifest.json']); assert manifest['header']['version']==[1,0,63]
manifest['header']['name']='VoidPE Navigation and Pause Logo Test';manifest['header']['description']='Directional shop arrows and pause logo test'; manifest['header']['version']=[1,0,64]
for module in manifest['modules']: module['version']=[1,0,64]
files['manifest.json']=json.dumps(manifest,indent=2,ensure_ascii=False).encode()
pause=json.loads(files['ui/pause_screen.json'])
# The vanilla 1.26.60 pause menu puts its logo inside this menu_background control.
# Limit the substitution to pause (do not replace the Minecraft texture globally).
# Parent ratio is 5:1; 72% width and 100% height gives the 3.6:1 logo ratio.
pause['menu_background/button_panel/title_image/image']={'texture':'textures/ui/voidpe_scoreboard_logo','size':['72%','100%']}
files['ui/pause_screen.json']=json.dumps(pause,indent=2,ensure_ascii=False).encode()
for name in ('back','forward'):files[f'textures/items/voidpe_shop/{name}.png']=(root/f'navigation_{name}.png').read_bytes()
out=root/'Geyser/packs/VoidPE-Navigation-Pause-1.0.64.mcpack'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
 for n,data in files.items():z.writestr(n,data)
print(out)
