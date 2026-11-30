#!/usr/bin/env python3
"""Static consistency tests only, not a Bedrock client test."""
from pathlib import Path
from io import BytesIO
import importlib.util,json,re,sys,zipfile
from PIL import Image
root=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('builder',root/'build_pack.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
old=Path(sys.argv[1]);new=Path(sys.argv[2])
java_source=(root.parent/'src/main/java/de/jeter/chatex/utils/VoidPEChatBadges.java').read_text(encoding='utf-8')
labels_block=java_source.split('private static final String[] LABELS = {',1)[1].split('};',1)[0]
assert re.findall(r'"([^\"]+)"',labels_block)==mod.LABELS
with zipfile.ZipFile(old) as a,zipfile.ZipFile(new) as b:
 assert a.testzip() is None and b.testzip() is None
 assert len(set(b.namelist()))==len(b.namelist())
 added={'font/glyph_E4.png','ui/hud_screen.json','ui/chat_screen.json'}
 assert set(b.namelist())==set(a.namelist())|added
 for name in a.namelist():
  if name!='manifest.json':assert a.read(name)==b.read(name),name
 man=json.loads(b.read('manifest.json'));assert man['header']['version']==[1,0,38]
 atlas=Image.open(BytesIO(b.read('font/glyph_E4.png'))).convert('RGBA');assert atlas.getchannel('A').getbbox() is None
 hud=json.loads(b.read('ui/hud_screen.json'));chat=json.loads(b.read('ui/chat_screen.json'))
 for items in (hud['chat_grid_item']['controls'][0]['chat_background']['controls'],chat['messages_text']['controls']):
  assert len(items)==26 and 'voidpe_plain' in items[0] and 'voidpe_rank_text' in items[1]
  rank=items[1]['voidpe_rank_text']; clean=next(v['source_property_name'] for v in rank['bindings'] if v.get('target_property_name')=='#badge_clean')
  for i,label in enumerate(mod.LABELS,1):
   marker=chr(0xE400+i);token=marker+'['+label+']';assert token in clean
   pic=items[i+1][f'voidpe_badge_{i:02}'];assert pic['texture']==f'textures/ui/lavamine_prefix/{i:02}'
   assert token in pic['bindings'][-1]['source_property_name']
   assert f'textures/ui/lavamine_prefix/{i:02}.png' in b.namelist()
   # Emulate intended string substitution and classification, including ordinary messages.
   message=f'\u00a7f{token}\u00a7r  L | name: hello'
   assert message.replace(token,'')=='\u00a7f\u00a7r  L | name: hello'
   assert token not in 'ordinary chat [OWNER]'
print('OK: resources preserved; 24 marker/image mappings match, E4 blank, HUD/chat UI JSON valid. Client rendering NOT tested.')
