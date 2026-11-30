#!/usr/bin/env python3
"""Static checks only; requires PyYAML. No server connection or changes."""
from pathlib import Path
import ast, copy, re
import yaml
root=Path(__file__).resolve().parent
module=ast.parse((root/'generate.py').read_text(encoding='utf-8'))
groups=next(ast.literal_eval(n.value) for n in module.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='GROUPS' for t in n.targets))
lines=(root/'commands-console.txt').read_text(encoding='utf-8').splitlines()
assert len(groups)==len(lines)==25 and len({g[0] for g in groups})==25
for (group,label,color,priority),line in zip(groups,lines):
 assert re.fullmatch(r'[a-z0-9.-]+',group) and color in '0123456789abcdef' and ' ' not in label
 assert line==f'lp group {group} meta setprefix {priority} &8[&{color}&l{label}&8]&r{{SPACE}}'
 assert line.count('{SPACE}')==1
assert len({g[3] for g in groups})==25
config=yaml.safe_load((root/'config.yml').read_text(encoding='utf-8'))
assert set(config['primary-group-finding-list'])=={g[0] for g in groups}
assert '%condition:lavamine_prefix%' in config['scoreboard']['scoreboards']['survival']['lines'][2]
condition=config['conditions']['lavamine_prefix']
assert condition['conditions']==['%vault_prefix%='] and condition['false']=='%vault_prefix%'
assert 'ИГРОК' in condition['true']
assert config['scoreboard']['disable-condition']=='%world%=hub'
assert config['assign-groups-by-permissions'] is False
if (root.parent/'LavaMine-TAB/config.yml').exists():
 previous=yaml.safe_load((root.parent/'LavaMine-TAB/config.yml').read_text(encoding='utf-8'))
 original=copy.deepcopy(config)
 original['scoreboard']['scoreboards']['survival']['lines'][2]=previous['scoreboard']['scoreboards']['survival']['lines'][2]
 del original['conditions']['lavamine_prefix']
 assert original==previous, 'Unrelated TAB settings changed'
print('25 prefixes, unique priorities and TAB YAML verified. This does not test LuckPerms or Bedrock in-game.')
