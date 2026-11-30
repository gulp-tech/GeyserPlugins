#!/usr/bin/env python3
"""Static verification: python3 verify.py /path/to/original-config.yml"""
import copy
import pathlib
import sys
import yaml

class UniqueLoader(yaml.SafeLoader):
    pass

def unique_mapping(loader, node, deep=False):
    result = {}
    for key, value in node.value:
        k = loader.construct_object(key, deep=deep)
        if k in result:
            raise ValueError(f'duplicate YAML key: {k!r}')
        result[k] = loader.construct_object(value, deep=deep)
    return result

UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)
if len(sys.argv) != 2:
    raise SystemExit(__doc__)
original = yaml.load(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'), Loader=UniqueLoader)
updated = yaml.load((pathlib.Path(__file__).parent / 'config.yml').read_text(encoding='utf-8'), Loader=UniqueLoader)
expected = {'owner', 'zam.owner', 'gl.admin', 'developer', 'admin', 'curator.sostava', 'curator.media', 'ct.moderator', 'media-special', 'moderator', 'helper', 'builder', 'ml.helper', 'ghost', 'tt', 'yt', 'rocket', 'magister', 'moon', 'neo', 'paladin', 'guardian', 'meteor', 'star', 'default'}
placeholder = '%luckperms_primary_group_name%'
replacements = updated['placeholder-output-replacements'][placeholder]
assert set(replacements) == expected and all(isinstance(v, str) and v for v in replacements.values())
assert set(updated['primary-group-finding-list']) == expected
assert updated['assign-groups-by-permissions'] is False
assert updated['placeholder-refresh-intervals'][placeholder] == 1000
line = updated['scoreboard']['scoreboards']['survival']['lines'][2]
assert placeholder in line and '%vault_prefix%' not in line
# Reverse only deliberate changes; all unrelated original settings must survive.
restored = copy.deepcopy(updated)
restored['scoreboard']['scoreboards']['survival']['lines'][2] = original['scoreboard']['scoreboards']['survival']['lines'][2]
del restored['placeholder-output-replacements'][placeholder]
del restored['placeholder-refresh-intervals'][placeholder]
restored['primary-group-finding-list'] = original['primary-group-finding-list']
assert restored == original, 'Unexpected modification to unrelated configuration'
print('YAML parsed without duplicate keys; 24 pictured groups + default mapped; unrelated settings preserved.')
