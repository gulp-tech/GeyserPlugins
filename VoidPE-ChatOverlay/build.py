#!/usr/bin/env python3
"""Create a reversible trial overlay on the original Bedrock chat labels.

Input: VoidPE Scoreboard Gap 1.0.37; Python 3 stdlib only.
This does not replace the game's message panels, backgrounds, text or bindings.
Actual rendering and animation timing still need testing in Bedrock.
"""
from pathlib import Path
import json
import sys
from zipfile import ZipFile, ZIP_DEFLATED

EXPECTED_UUID = 'df95d9cd-4ced-4df6-857b-076208716b69'


def pictures(source_control, hud):
    controls = []
    for index in range(1, 25):
        ch = chr(0xE300 + index)
        image = {
            'type': 'image',
            'texture': f'textures/ui/lavamine_prefix/{index:02}',
            'size': [42, 11],
            'offset': [0, -1],
            'anchor_from': 'top_left',
            'anchor_to': 'top_left',
            'layer': 32 if hud else 3,
            'visible': False,
            'bindings': [{
                'binding_type': 'view',
                'source_control_name': source_control,
                'resolve_sibling_scope': True,
                'source_property_name': f"(not ((#text - '{ch}') = #text))",
                'target_property_name': '#visible',
            }],
        }
        if hud:
            image['anims'] = ['@hud.anim_chat_txt_wait']
        controls.append({f'voidpe_chat_badge_{index:02}': image})
    return controls


def modification(path, source_control, hud):
    return {
        'namespace': 'hud' if hud else 'chat',
        path: {'modifications': [{
            'array_name': 'controls',
            'operation': 'insert_back',
            'value': pictures(source_control, hud),
        }]},
    }


def build(source, dest):
    with ZipFile(source) as old:
        assert old.testzip() is None
        assert len(old.namelist()) == len(set(old.namelist()))
        assert not {'ui/hud_screen.json', 'ui/chat_screen.json', 'font/glyph_E4.png'} & set(old.namelist())
        manifest = json.loads(old.read('manifest.json'))
        assert manifest['header']['uuid'] == EXPECTED_UUID
        assert manifest['header']['version'] == [1, 0, 37]
        manifest['header']['name'] = 'VoidPE Chat Overlay Trial'
        manifest['header']['description'] = 'Test overlay; vanilla chat controls preserved; install instead of earlier pack'
        manifest['header']['version'] = [1, 0, 39]
        for module in manifest['modules']:
            if module.get('type') == 'resources':
                module['version'] = [1, 0, 39]
        for index in range(1, 25):
            assert f'textures/ui/lavamine_prefix/{index:02}.png' in old.namelist()
        with ZipFile(dest, 'w', ZIP_DEFLATED, compresslevel=9) as out:
            for entry in old.infolist():
                data = json.dumps(manifest, ensure_ascii=False, indent=2).encode() if entry.filename == 'manifest.json' else old.read(entry)
                out.writestr(entry, data)
            hud = modification('chat_grid_item/chat_background/chat_text', 'chat_text', True)
            chat = modification('messages_text/text', 'text', False)
            out.writestr('ui/hud_screen.json', json.dumps(hud, ensure_ascii=False, indent=2).encode())
            out.writestr('ui/chat_screen.json', json.dumps(chat, ensure_ascii=False, indent=2).encode())


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('Usage: python3 build.py input.mcpack output.mcpack')
    build(Path(sys.argv[1]), Path(sys.argv[2]))
