#!/usr/bin/env python3
"""Static checks only: python3 verify.py (requires Pillow and PyYAML)."""
from pathlib import Path
from io import BytesIO
import ast,json,zipfile
import yaml
from PIL import Image
root=Path(__file__).resolve().parent
module=ast.parse((root/'build.py').read_text(encoding='utf-8'))
groups=next(ast.literal_eval(n.value) for n in module.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='GROUPS' for t in n.targets))
commands=(root/'commands-console.txt').read_text(encoding='utf-8').splitlines()
prompts=(root/'prompts.txt').read_text(encoding='utf-8').splitlines()
assert len(groups)==len(commands)==len(prompts)==25
assert len({g[0] for g in groups})==25 and len({g[3] for g in groups})==25
for i,((group,label,color,priority,_),cmd,prompt) in enumerate(zip(groups,commands,prompts),1):
 assert cmd==f'lp group {group} meta setprefix {priority} &f{chr(0xE300+i)}&r{{SPACE}}'
 assert prompt.startswith(group+': ') and '«'+label+'»' in prompt
with zipfile.ZipFile(root/'LavaMine-Prefixes.mcpack') as z:
 assert z.testzip() is None and set(z.namelist())=={'manifest.json','font/glyph_E3.png'}
 manifest=json.loads(z.read('manifest.json'))
 assert manifest['format_version']==2 and manifest['header']['uuid']!=manifest['modules'][0]['uuid']
 atlas=Image.open(BytesIO(z.read('font/glyph_E3.png'))).convert('RGBA')
 assert atlas.size==(2048,2048)
 for i in range(256):
  x=(i%16)*128; y=(i//16)*128
  box=atlas.crop((x,y,x+128,y+128)).getchannel('A').getbbox()
  if 1<=i<=25: assert box is not None and box[0]>=0 and box[2]<=64 and box[1]>=56 and box[3]<=72,(i,box)
  else: assert box is None,i
cfg=yaml.safe_load((root/'config.yml').read_text(encoding='utf-8'))
assert '%condition:lavamine_prefix%' in cfg['scoreboard']['scoreboards']['survival']['lines'][2]
assert cfg['conditions']['lavamine_prefix']['false']=='%vault_prefix%'
assert cfg['scoreboard']['disable-condition']=='%world%=hub'
assert set(cfg['primary-group-finding-list'])=={g[0] for g in groups}
print('25 prompts, commands and private-use glyph cells; mcpack and TAB YAML verified. No in-game test.')
