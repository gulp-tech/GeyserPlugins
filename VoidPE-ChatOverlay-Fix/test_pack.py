#!/usr/bin/env python3
"""Static tests; these do not test Bedrock UI bindings or visual rendering."""
from pathlib import Path
from zipfile import ZipFile
import json
import sys

with ZipFile(Path(sys.argv[1])) as old, ZipFile(Path(sys.argv[2])) as new:
    assert old.testzip() is None and new.testzip() is None
    assert len(new.namelist()) == len(set(new.namelist()))
    assert set(old.namelist()) == set(new.namelist())
    ui_paths = {'ui/hud_screen.json', 'ui/chat_screen.json'}
    for name in old.namelist():
        if name not in ui_paths | {'manifest.json'}:
            assert old.read(name) == new.read(name), name
    assert json.loads(new.read('manifest.json'))['header']['version'] == [1, 0, 40]
    for name, path in [('ui/hud_screen.json', 'chat_grid_item/chat_background/chat_text'),
                       ('ui/chat_screen.json', 'messages_text/text')]:
        before, after = json.loads(old.read(name)), json.loads(new.read(name))
        label = after[path]
        assert label['text'] == '#voidpe_clean_text'
        assert label['modifications'][0] == before[path]['modifications'][0]
        binding = label['modifications'][1]['value'][0]
        assert binding['target_property_name'] == '#voidpe_clean_text'
        for i in range(1, 25):
            assert "'" + chr(0xE300 + i) + "'" in binding['source_property_name']
        for message in ['§f\ue301§r           ʟ | Clan | Nick: hello',
                        'обычное сообщение',
                        '§f\ue318§r           ɢ | Клан | Ник: Привет']:
            clean = message
            for i in range(1, 25):
                clean = clean.replace(chr(0xE300 + i), '')
            assert clean == ''.join(c for c in message if not '\ue301' <= c <= '\ue318')
print('Static tests pass; actual Bedrock UI binding and rendering not tested.')
