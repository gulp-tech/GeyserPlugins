#!/usr/bin/env python3
"""Regression checks for the isolated mapping candidate; not a Bedrock test."""
import json
import sys
from pathlib import Path

candidate = json.loads(Path(__file__).with_name('Geyser-voidpe-mapping-candidate.json').read_text(encoding='utf-8'))
original = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
assert candidate['format_version'] == 2
assert candidate.keys() == original.keys()
assert candidate['items'].keys() == original['items'].keys()
for item in original['items']:
    if item != 'minecraft:potion':
        assert candidate['items'][item] == original['items'][item], item
potions = candidate['items']['minecraft:potion']
assert potions[0] == original['items']['minecraft:potion'][0]
models = {p['model'] for p in potions}
assert models == {'minecraft:potion', 'voiditems:pot_berserk', 'voiditems:pot_warrior', 'voiditems:pot_runner', 'voiditems:pot_tank'}
assert len(models) == len(potions) == len({p['bedrock_identifier'] for p in potions})
for p in potions:
    assert p['components']['minecraft:max_stack_size'] == 64
    assert p['bedrock_options']['icon'] == 'potion_bottle_drinkable'
print('OK: 5 unique models with size 64; unrelated mappings preserved. No game client tested.')
