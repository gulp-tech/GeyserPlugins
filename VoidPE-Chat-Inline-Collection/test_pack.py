#!/usr/bin/env python3
"""Structural checks, not a Minecraft test."""
from zipfile import ZipFile
import json,sys
with ZipFile(sys.argv[1]) as old,ZipFile(sys.argv[2]) as new:
    assert old.testzip() is None and new.testzip() is None
    assert len(new.namelist())==len(set(new.namelist()))
    assert set(old.namelist())==set(new.namelist())
    for n in old.namelist():
        if n not in {'manifest.json','ui/hud_screen.json','ui/chat_screen.json'}:assert old.read(n)==new.read(n),n
    assert json.loads(new.read('manifest.json'))['header']['version']==[1,0,45]
    for f,p in [('ui/hud_screen.json','chat_grid_item/chat_background/chat_text'),('ui/chat_screen.json','messages_text/text')]:
        ui=json.loads(new.read(f));r=ui[p]['modifications'][0]['value'][0]['voidpe_ruler']
        assert len(r['controls'])==24 and r['alpha']==0 and r['propagate_alpha'] is False
        assert not any(x.get('target_property_name')=='#visible' for x in r['bindings'])
        for i,c in enumerate(r['controls'],1):
            pic=c[f'voidpe_inline_badge_{i:02}'];assert pic['texture']==f'textures/ui/lavamine_prefix/{i:02}'
            assert '%.96s' in pic['bindings'][0]['source_property_name']
            assert new.read(pic['texture']+'.png')==old.read(pic['texture']+'.png')
    hud=json.loads(new.read('ui/hud_screen.json'));b=hud['chat_grid_item/chat_background/chat_text']['modifications'][0]['value'][0]['voidpe_ruler']['bindings'][0]
    assert b=={'binding_name':'#chat_text','binding_name_override':'#vpe_raw','binding_type':'collection','binding_collection_name':'chat_text_grid','binding_condition':'once'}
print('Structure and assets OK; Minecraft behavior unverified.')
