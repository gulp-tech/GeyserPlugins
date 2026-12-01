#!/usr/bin/env python3
"""Static/simulation tests only. They do NOT evaluate Minecraft JSON UI."""
from pathlib import Path
from zipfile import ZipFile
import importlib.util
import json
import sys

root=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('build',root/'build.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
with ZipFile(sys.argv[1]) as old, ZipFile(sys.argv[2]) as new:
    assert old.testzip() is None and new.testzip() is None
    assert len(new.namelist())==len(set(new.namelist()))
    assert set(old.namelist())==set(new.namelist())
    changed={'manifest.json','ui/hud_screen.json','ui/chat_screen.json'}
    for name in old.namelist():
        if name not in changed: assert old.read(name)==new.read(name),name
    m=json.loads(new.read('manifest.json'));assert m['header']['version']==[1,0,42]
    for file,path,parent in [('ui/hud_screen.json','chat_grid_item/chat_background/chat_text','chat_text'),('ui/chat_screen.json','messages_text/text','text')]:
        ui=json.loads(new.read(file)); label=ui[path]
        assert label['text']=='#vpe_clean'
        assert len(label['modifications'])==2
        ruler=label['modifications'][0]['value'][0]['voidpe_ruler']
        assert ruler['alpha']==0 and not ruler['propagate_alpha']
        assert ruler['anchor_from']=='top_left' and ruler['size']==['default','default']
        assert len(ruler['controls'])==24
        bindings=ruler['bindings'];assert bindings[0]['source_control_name']==parent
        assert '%.96s' in next(x['source_property_name'] for x in bindings if x['target_property_name']=='#vpe_valid')
        rank_expr=next(x['source_property_name'] for x in bindings if x['target_property_name']=='#vpe_index')
        marker_expr=next(x['source_property_name'] for x in bindings if x['target_property_name']=='#vpe_marker')
        assert '#vpe_glyph_' not in marker_expr
        assert marker_expr.count("'%.'") == 24
        for i,ch in enumerate(b.CHARS,1):
            assert "'"+ch+"'" in marker_expr
            assert "'"+ch+"'" in rank_expr
            pic=ruler['controls'][i-1][f'voidpe_inline_badge_{i:02}']
            assert pic['anchor_from']=='top_right' and pic['anchor_to']=='top_left'
            assert pic['texture']==f'textures/ui/lavamine_prefix/{i:02}'
            assert "'"+ch+"'" in pic['bindings'][0]['source_property_name']
            assert new.read(pic['texture']+'.png')==old.read(pic['texture']+'.png')

# Simulate intended byte-prefix calculations, not the Bedrock expression interpreter.
for clan in ('', 'ABC', 'КЛАН', 'MMMMiiii', 'Юникод测试'):
    for i,c in enumerate(b.CHARS,1):
        leading=f'§fʟ §7| {clan} §f| §f'
        text=leading+c+'§r            Ник: сообщение'
        raw=text.encode('utf8');mark=c.encode('utf8')
        assert sum(i for i,x in enumerate(b.CHARS,1) if x in text)==i
        assert mark in raw[:b.MAX_BYTES]
        position=sum(mark not in raw[:n] for n in range(1,b.MAX_BYTES+1))-2
        assert position==len(leading.encode('utf8'))
        assert raw[:position].decode('utf8')==leading
        cleaned=text
        for glyph in b.CHARS:cleaned=cleaned.replace(glyph,'')
        assert cleaned==leading+'§r            Ник: сообщение'
print('Archive and algorithm simulation OK. Bedrock binding, layout, rendering and performance NOT tested.')
