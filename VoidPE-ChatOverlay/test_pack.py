#!/usr/bin/env python3
"""Archive and structural tests, NOT an in-game or renderer test."""
from pathlib import Path
import json
import sys
from zipfile import ZipFile

with ZipFile(Path(sys.argv[1])) as old, ZipFile(Path(sys.argv[2])) as pack:
    assert old.testzip() is None and pack.testzip() is None
    assert len(pack.namelist()) == len(set(pack.namelist()))
    assert set(pack.namelist()) == set(old.namelist()) | {'ui/hud_screen.json', 'ui/chat_screen.json'}
    for name in old.namelist():
        if name != 'manifest.json':
            assert old.read(name) == pack.read(name), name
    manifest = json.loads(pack.read('manifest.json'))
    assert manifest['header']['version'] == [1, 0, 39]
    assert manifest['header']['uuid'] == json.loads(old.read('manifest.json'))['header']['uuid']
    for path, target, parent, namespace in [
        ('ui/hud_screen.json', 'chat_grid_item/chat_background/chat_text', 'chat_text', 'hud'),
        ('ui/chat_screen.json', 'messages_text/text', 'text', 'chat'),
    ]:
        ui = json.loads(pack.read(path))
        assert set(ui) == {'namespace', target} and ui['namespace'] == namespace
        modifications = ui[target]['modifications']
        assert len(modifications) == 1
        change = modifications[0]
        assert change['array_name'] == 'controls' and change['operation'] == 'insert_back'
        assert len(change['value']) == 24
        for i, item in enumerate(change['value'], 1):
            badge = item[f'voidpe_chat_badge_{i:02}']
            assert badge['visible'] is False
            assert badge['size'] == [42, 11]
            assert badge['texture'] == f'textures/ui/lavamine_prefix/{i:02}'
            assert pack.read(badge['texture'] + '.png') == old.read(badge['texture'] + '.png')
            binding = badge['bindings'][0]
            assert binding['source_control_name'] == parent and binding['resolve_sibling_scope']
            assert binding['target_property_name'] == '#visible'
            assert "'" + chr(0xE300 + i) + "'" in binding['source_property_name']
print('Archive, unchanged scoreboard/sprites and targeted chat label overlays: OK. Bedrock rendering NOT tested.')
