import json
from pathlib import Path
base = Path(__file__).parent / 'evidence'
regular = json.loads((base / 'regular.json').read_text())
admin = json.loads((base / 'admin.json').read_text())
inv = json.loads((base / 'inventory.json').read_text())

def after(events, command, kind, text=None, who='ArenaTestOne'):
    start = next(i for i,e in enumerate(events) if e.get('name') == who and e['event'] == 'command' and e['data'] == command)
    next_cmd = next((i for i in range(start+1, len(events)) if events[i]['event'] == 'command'), len(events))
    found = [e for e in events[start+1:next_cmd] if e.get('name') == who and e['event'] == kind]
    assert found and (text is None or any(text in json.dumps(e,ensure_ascii=False) for e in found)), (command,kind,text)

for cmd,word in [('titles','Титулы'),('clan','Кланы'),('vench anvil','Кастомная наковальня')]: after(regular,cmd,'open_window',word)
for cmd,word in [('cases','Кейсы VoidPE'),('combat','Вы не в режиме боя'),('vmusic stop','Музыка выключена')]: after(regular,cmd,'system_chat',word)
after(regular,'nv','entity_effect')
for cmd,word in [('top','Топы'),('talisman','Талисманы'),('items','Кастомные предметы')]: after(admin,cmd,'open_window',word)
after(admin,'cases open titles','system_chat','Ты выбил',who='ArenaTestTwo')
items = [e['data'] for e in inv if e['who']=='ArenaTestTwo' and e['event']=='set_cursor_item']
assert any(x['contents']['itemCount']==64 and any(c['type']=='item_model' and c['data']=='voiditems:pot_berserk' for c in x['contents']['components']) for x in items)
assert any(e['event']=='window_items' and e['who']=='ArenaTestTwo' and e['data']['items'][36]['itemCount']==64 for e in inv)
print('Evidence checks passed: GUI, responses, effect, case reward and Java 64-stack cursor/back sync')
