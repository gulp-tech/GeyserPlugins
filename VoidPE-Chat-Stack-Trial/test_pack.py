#!/usr/bin/env python3
"""Structural/byte checks, not a Minecraft client test."""
from zipfile import ZipFile
import copy,json,sys
with ZipFile(sys.argv[1]) as old,ZipFile(sys.argv[2]) as new:
    assert old.testzip() is None and new.testzip() is None
    assert len(set(new.namelist()))==len(new.namelist()) and set(old.namelist())==set(new.namelist())
    changed={'manifest.json','ui/hud_screen.json','ui/chat_screen.json'}
    for n in old.namelist():
        if n not in changed:assert old.read(n)==new.read(n),n
    assert json.loads(new.read('manifest.json'))['header']['version']==[1,0,49]
    for file,path in [('ui/hud_screen.json','chat_grid_item/chat_background/chat_text'),('ui/chat_screen.json','messages_text/text')]:
        a=json.loads(old.read(file))[path];b=json.loads(new.read(file))[path]
        assert a['text']==b['text'] and a['modifications'][1]==b['modifications'][1]
        before=a['modifications'][0]['value'][0]['voidpe_ruler']
        row=b['modifications'][0]['value'][0]['voidpe_inline_row']
        assert row['type']=='stack_panel' and row['orientation']=='horizontal' and len(row['controls'])==25
        assert row['bindings']==[before['bindings'][0]]
        ruler=row['controls'][0]['voidpe_ruler'];assert 'controls' not in ruler
        assert ruler['text']==before['text'] and ruler['alpha']==before['alpha']
        assert ruler['bindings'][1:]==before['bindings'][1:]
        assert ruler['bindings'][0]['source_control_name']=='voidpe_inline_row'
        for i in range(1,25):
            key=f'voidpe_inline_badge_{i:02}';prev=before['controls'][i-1][key];pic=row['controls'][i][key]
            expected=copy.deepcopy(prev);expected['anchor_from']='top_left';expected['anchor_to']='top_left'
            assert pic==expected and new.read(pic['texture']+'.png')==old.read(pic['texture']+'.png')
print('Archive and exact sprite preservation checks passed; runtime layout not tested.')
