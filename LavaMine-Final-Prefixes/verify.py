#!/usr/bin/env python3
"""Static verification only. Requires Pillow and PyYAML."""
from pathlib import Path
from io import BytesIO
import json,zipfile
import yaml
from PIL import Image
from build import GROUPS
root=Path(__file__).resolve().parent
commands=(root/'commands-console.txt').read_text(encoding='utf-8').splitlines()
assert len(commands)==len(GROUPS)==24
cfg=yaml.safe_load((root/'config.yml').read_text(encoding='utf-8'))
assert cfg['conditions']['lavamine_prefix']['true']==''
assert cfg['conditions']['lavamine_prefix']['false']=='%vault_prefix%'
assert '%condition:lavamine_prefix%' in cfg['scoreboard']['scoreboards']['survival']['lines'][2]
assert cfg['scoreboard']['disable-condition']=='%world%=hub'
with zipfile.ZipFile(root/'base-scoreboard.mcpack') as old, zipfile.ZipFile(root/'LavaMine-Scoreboard-Prefixes.mcpack') as z:
    assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
    assert set(z.namelist())==set(old.namelist())|{'font/glyph_E3.png'}|{f'textures/ui/lavamine_prefix/{i:02}.png' for i in range(1,25)}
    for name in old.namelist():
        if name not in ('manifest.json','ui/scoreboards.json'):assert z.read(name)==old.read(name),name
    manifest=json.loads(z.read('manifest.json'));assert manifest['header']['version']==[1,0,33]
    old_ui=json.loads(old.read('ui/scoreboards.json'));ui=json.loads(z.read('ui/scoreboards.json'))
    panel=ui['scoreboard_sidebar_player'];controls=panel['controls'];old_panel=old_ui['scoreboard_sidebar_player']
    assert len(controls)==len(old_panel['controls'])+25
    for a,b in zip(controls[1:len(old_panel['controls'])],old_panel['controls'][1:]):assert a==b
    expr=next(b['source_property_name'] for b in controls[0]['line']['bindings'] if b.get('target_property_name')=='#rank_clean')
    atlas=Image.open(BytesIO(z.read('font/glyph_E3.png'))).convert('RGBA');assert atlas.size==(2048,2048)
    for i,g in enumerate(GROUPS,1):
        cp=chr(0xE300+i); priority=1010-10*i
        assert commands[i-1]==f'lp group {g} meta setprefix {priority} &f{cp}&r{{SPACE}}'
        assert f"- '{cp}'" in expr
        control=next(c[f'lavamine_rank_{i:02}'] for c in controls if f'lavamine_rank_{i:02}' in c)
        assert control['texture']==f'textures/ui/lavamine_prefix/{i:02}'
        assert cp in control['bindings'][1]['source_property_name']
        sprite=Image.open(BytesIO(z.read(control['texture']+'.png'))).convert('RGBA')
        assert sprite.size==(512,128) and sprite.getchannel('A').getextrema()[0]==0
        x=(i%16)*128;y=(i//16)*128
        box=atlas.crop((x,y,x+128,y+128)).getchannel('A').getbbox()
        assert box and box[2]<=64 and 56<=box[1]<box[3]<=72,(g,box)
    assert not atlas.crop((9*128,128,10*128,256)).getchannel('A').getbbox() # U+E319: no default
assert not any(' default ' in c for c in commands)
print('OK: 24 commands, glyph cells, sprites, UI conditions, base preservation, ZIP and TAB YAML. No Bedrock runtime test.')
