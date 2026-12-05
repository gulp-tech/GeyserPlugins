#!/usr/bin/env python3
"""Compare patched menus to the user-provided originals. Requires PyYAML."""
import json
from pathlib import Path
import yaml

class UniqueSafeLoader(yaml.SafeLoader):
    pass

def no_duplicate_keys(loader, node, deep=False):
    pairs = loader.construct_pairs(node, deep=deep)
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate key: {key}')
        result[key] = value
    return result
UniqueSafeLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, no_duplicate_keys)
root = Path(__file__).parent
def load(name):
    return yaml.load((root / name).read_text(encoding='utf-8'), Loader=UniqueSafeLoader)
old, new = load('originals/sfr.yml'), load('sfr.yml')
oldshop, shop = load('originals/shop.yml'), load('shop.yml')
mapping = json.loads((root / 'sphere-skulls.json').read_text())
assert mapping['format_version'] == 1
hashes = mapping['skulls']['skin_hash']
assert len(hashes) == len(set(hashes)) == 5
assert all(50 <= len(h) <= 64 and set(h) <= set('0123456789abcdef') for h in hashes)
assert set(old['items']) == set(new['items'])
count = 0
for name, original in old['items'].items():
    edited = new['items'][name].copy()
    if name.startswith('Сфера '):
        assert edited.pop('material') == 'texture-' + hashes[original['model_data'] - 913001]
        assert 'model_data' not in edited
        edited['material'] = original['material']
        edited['model_data'] = original['model_data']
        count += 1
    assert edited == original, name
assert count == 10
old_meta = dict(old); old_meta.pop('items')
new_meta = dict(new); new_meta.pop('items')
assert old_meta == new_meta
assert set(oldshop['items']) == set(shop['items'])
for name, original in oldshop['items'].items():
    edited = shop['items'][name].copy()
    if name == 'Шарики /shars':
        assert edited.pop('material') == 'texture-' + hashes[0]
        assert 'model_data' not in edited
        assert edited.pop('click_commands') == ['[sound] ITEM_BOOK_PAGE_TURN', '[openguimenu] sfr']
        for key in ('material', 'model_data', 'click_commands'):
            edited[key] = original[key]
    assert edited == original, name
old_meta = dict(oldshop); old_meta.pop('items'); assert old_meta.pop('size') == 44
new_meta = dict(shop); new_meta.pop('items'); assert new_meta.pop('size') == 45
assert old_meta == new_meta
for menu in (new, shop):
    slots = []
    for item in menu['items'].values():
        slots.extend(item.get('slots', []))
    assert all(0 <= slot < menu['size'] for slot in slots)
    assert len(slots) == len(set(slots))
print('PASS: sphere textures, skull mapping, menu navigation, slots, prices and purchase commands')
