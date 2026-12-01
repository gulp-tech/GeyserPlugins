#!/usr/bin/env python3
"""Archive, boundary algorithm, and config checks, not Minecraft runtime tests."""
from pathlib import Path
from zipfile import ZipFile
import json,sys
oldpack,newpack,oldconfig,newconfig=map(Path,sys.argv[1:])
mark='\ue400'
with ZipFile(oldpack) as a,ZipFile(newpack) as b:
    assert a.testzip() is None and b.testzip() is None and set(a.namelist())==set(b.namelist())
    assert len(b.namelist())==len(set(b.namelist()))
    for n in a.namelist():
        if n not in {'manifest.json','ui/hud_screen.json','ui/chat_screen.json'}:assert a.read(n)==b.read(n),n
    assert json.loads(b.read('manifest.json'))['header']['version']==[1,0,48]
    for fname,path in [('ui/hud_screen.json','chat_grid_item/chat_background/chat_text'),('ui/chat_screen.json','messages_text/text')]:
        ui=json.loads(b.read(fname));label=ui[path];mods=label['modifications'];r=mods[0]['value'][0]['voidpe_ruler']
        assert mark in mods[1]['value'][0]['source_property_name']
        assert len(r['controls'])==24 and len(r['bindings'])==4
        assert mark in r['bindings'][1]['source_property_name'] and '#vpe_marker' not in r['bindings'][1]['source_property_name']
        assert r['alpha']==0 and r['propagate_alpha'] is False
        for n,item in enumerate(r['controls'],1):
            pic=item[f'voidpe_inline_badge_{n:02}'];assert pic['texture']==f'textures/ui/lavamine_prefix/{n:02}'
            assert '#vpe_valid' in pic['bindings'][0]['source_property_name']
            assert b.read(pic['texture']+'.png')==a.read(pic['texture']+'.png')
    hud=json.loads(b.read('ui/hud_screen.json'))['chat_grid_item/chat_background/chat_text']['modifications'][0]['value'][0]['voidpe_ruler']
    assert hud['bindings'][0]['binding_collection_name']=='chat_text_grid'
old=oldconfig.read_text('utf8');new=newconfig.read_text('utf8')
assert new.replace(mark,'')==old and new.count(mark)==2
for line in new.splitlines():
    if line.startswith(('message-format:','global-message-format:')):assert mark+'%prefix' in line
# Byte arithmetic simulation of intended expression, not Bedrock expressions/UI.
for clan in ('','A','КЛАН','long Clan Name','混合测试'):
    for rank in range(25):
        leading='§fʟ §7| '+clan+' §f| §f'
        text=leading+mark+('' if rank==0 else chr(0xe300+rank))+'§r           Ник: hello'
        raw=text.encode('utf8');m=mark.encode('utf8')
        pos=sum(m not in raw[:n] for n in range(1,97))-2
        assert pos==len(leading.encode('utf8')) and raw[:pos].decode('utf8')==leading
        cleaned=text.replace(mark,'')
        for i in range(1,25):cleaned=cleaned.replace(chr(0xe300+i),'')
        assert cleaned==leading+'§r           Ник: hello'
print('Archive and 125 byte-boundary simulations passed. Bedrock evaluation, layout, Java and performance NOT tested.')
