#!/usr/bin/env python3
"""Trial 1.0.40: clean the font rank glyph underneath the existing chat image.

Input is the 1.0.39 trial overlay. This keeps the scoreboard and underlying
font atlas intact. Requires Python 3 standard library only. Client rendering,
layout, and Bedrock version compatibility require in-game testing.
"""
from pathlib import Path
import json
import sys
from zipfile import ZIP_DEFLATED, ZipFile


def clean_expression():
    expression = '#text'
    for i in range(1, 25):
        expression = f"({expression} - '{chr(0xE300 + i)}')"
    return expression


def patch_ui(ui, path):
    label = ui[path]
    assert set(label) == {'modifications'}
    # Do not overwrite #text: the rank images still need it for their detection.
    # Display only a cleaned copy and leave the original message binding in place.
    label['text'] = '#voidpe_clean_text'
    label['modifications'].append({
        'array_name': 'bindings',
        'operation': 'insert_back',
        'value': [{
            'binding_type': 'view',
            'source_property_name': clean_expression(),
            'target_property_name': '#voidpe_clean_text',
        }],
    })
    return ui


def build(source, destination):
    with ZipFile(source) as old:
        assert old.testzip() is None
        assert len(old.namelist()) == len(set(old.namelist()))
        manifest = json.loads(old.read('manifest.json'))
        assert manifest['header']['uuid'] == 'df95d9cd-4ced-4df6-857b-076208716b69'
        assert manifest['header']['version'] == [1, 0, 39]
        manifest['header']['name'] = 'VoidPE Chat Overlay Trial 2'
        manifest['header']['description'] = 'Trial: hide duplicate rank glyph in chat'
        manifest['header']['version'] = [1, 0, 40]
        for module in manifest['modules']:
            if module.get('type') == 'resources':
                module['version'] = [1, 0, 40]
        targets = {
            'ui/hud_screen.json': 'chat_grid_item/chat_background/chat_text',
            'ui/chat_screen.json': 'messages_text/text',
        }
        with ZipFile(destination, 'w', ZIP_DEFLATED, compresslevel=9) as out:
            for entry in old.infolist():
                name = entry.filename
                if name == 'manifest.json':
                    data = json.dumps(manifest, ensure_ascii=False, indent=2).encode()
                elif name in targets:
                    ui = patch_ui(json.loads(old.read(name)), targets[name])
                    data = json.dumps(ui, ensure_ascii=False, indent=2).encode()
                else:
                    data = old.read(name)
                out.writestr(entry, data)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('Usage: python3 build.py 1.0.39.mcpack output.mcpack')
    build(Path(sys.argv[1]), Path(sys.argv[2]))
