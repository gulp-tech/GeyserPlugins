"""Check recorded lab evidence, not the state of any running server."""
import json
import re
from pathlib import Path

HERE = Path(__file__).parent / 'evidence'
def load(name):
    return json.loads((HERE / name).read_text(encoding='utf-8'))
def flat(o):
    if isinstance(o, list):
        return ''.join(map(flat, o))
    if isinstance(o, dict):
        return ''.join(v.get('value', '') if k in ('text', '') and isinstance(v, dict)
                       and v.get('type') == 'string' else flat(v) for k,v in o.items())
    return ''
def data_queries(x, who='ArenaTestOne'):
    return [flat(e['data']) for e in x['events'] if e['who'] == who and e['type'] == 'system_chat'
            and 'commands.data.entity.query' in json.dumps(e['data'], ensure_ascii=False)]
def passing(filename, count):
    x = load(filename)
    assert len(x['checks']) == count and all(c['pass'] for c in x['checks']), filename
    assert not any(e.get('who') == 'runner' and e['type'] == 'error' for e in x['events']), filename
    return x

deep = passing('deep-results.json', 20)
assert any(e['type'] == 'attack' for e in deep['events'])
assert any(e['who'] == 'ArenaTestOne' and e['type'] == 'update_health' and e['data']['health'] < 20 for e in deep['events'])
assert any('В режиме боя команды запрещены' in flat(e['data']) for e in deep['events'] if e['type'] == 'system_chat')
assert any(e['type'] == 'position' and e['who'] == 'ArenaTestTwo' and abs(e['data']['x']-90.5)<0.01 and abs(e['data']['z']+119.5)<0.01 for e in deep['events'])

sh = passing('shulker-results-fixed.json', 8)
queries = data_queries(sh)
assert len(queries) == 4
for q in queries:
    assert re.search(r'Slot: 0b, id: "minecraft:shulker_box", count: 1.*minecraft:container.*slot: 0, item: \{id: "minecraft:diamond", count: 10', q), q
    assert 'Slot: 2b, id: "minecraft:shulker_box", count: 1' in q
# Last query occurs after the reconnect and must not retain an open-session marker.
assert 'voidshulker:open_session' not in queries[-1]

items = passing('items-deep-results.json', 13)
assert sum('Ты выбил' in flat(e['data']) for e in items['events'] if e['who']=='ArenaTestTwo' and e['type']=='system_chat') == 1
q = data_queries(items)[0]
assert 'minecraft:paper' in q and 'sphere4' in q and 'minecraft:dragon_egg' not in q
assert 'voidenchants:' in data_queries(items)[-1]
first = load('items-first-attempt.json')
assert any(c['name']=='night vision packet' and c['pass'] for c in first['checks'])
assert any(e['who']=='runner' and e['type']=='error' for e in first['events'])  # runner defect, not silently discarded

gift = passing('gift-deep-results.json', 2)
assert re.search(r'id: "minecraft:diamond", count: 1', data_queries(gift)[-1])
passing('gift-restart-results.json', 1)
gift100 = passing('gift100-results.json', 2)
assert re.search(r'id: "minecraft:diamond", count: 1', data_queries(gift100)[-1])
passing('gift100-restart-results.json', 1)
second = passing('gift100-second-player.json', 2)
assert re.search(r'id: "minecraft:diamond", count: 1', data_queries(second)[-1])
mine = passing('mine-deep-results.json', 4)
assert 'minecraft:iron_ingot' in flat(next(e['data'] for e in mine['events'] if e['type']=='system_chat' and 'commands.data.entity.query' in json.dumps(e['data'])))
city = passing('city-deep-results.json', 5)
assert sum('нельзя ломать' in flat(e['data']) for e in city['events'] if e['who']=='ArenaTestTwo' and e['type']=='system_chat') >= 2

for size in (16, 64):
    x = passing(f'potions-{size}-results.json', 8)
    q = data_queries(x)
    assert len(q) == 4
    for potion, query in zip(('pot_berserk','pot_warrior','pot_runner','pot_tank'), q):
        assert f'count: {size-1}' in query and potion in query and 'minecraft:glass_bottle' in query
    expected = { 'pot_berserk': {(4,2),(0,2)}, 'pot_warrior': {(4,1),(0,0)},
                 'pot_runner': {(0,2),(7,1)}, 'pot_tank': {(10,1),(11,0)} }
    for potion, pairs in expected.items():
        ix = next(i for i,e in enumerate(x['events']) if e['type']=='use_item' and e['data']['id']==potion)
        stop = next((i for i in range(ix+1,len(x['events'])) if x['events'][i]['type']=='command'),len(x['events']))
        seen = {(e['data']['effectId'],e['data']['amplifier']) for e in x['events'][ix:stop] if e['type']=='entity_effect' and e['who']=='ArenaTestTwo'}
        assert pairs <= seen, (potion,size,seen)

banned = load('potion-banned-results.json')
assert not banned['checks'][0]['pass']
assert any('Здесь этот предмет запрещён' in flat(e['data']) for e in banned['events'] if e['who']=='ArenaTestTwo' and e['type']=='system_chat')
print('Recorded evidence verified: clans, combat, shulker server data, cases, gifts, mining, potions, city protection; expected banned-world and runner failures retained.')
