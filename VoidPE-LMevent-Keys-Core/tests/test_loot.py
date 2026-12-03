#!/usr/bin/env python3
import importlib.util,sys
from collections import Counter
from pathlib import Path
root=Path(__file__).resolve().parents[1];src=Path(sys.argv[1]);dst=root/'loot'
spec=importlib.util.spec_from_file_location('patcher',root/'build.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
total=Counter()
for f in sorted(src.glob('*.yml')):
 with f.open(encoding='utf8',newline='') as h: original=h.read()
 with (dst/f.name).open(encoding='utf8',newline='') as h: actual=h.read()
 expected,count,changes=p.patch(original);assert actual==expected,f.name
 again,c2,repeat=p.patch(actual);assert again==actual and not repeat,f.name
 total.update(count)
assert total['found_core']==9 and total['changed_core']==7 and total['already_core']==2
assert sum(total['found_'+k] for k in p.MODEL)==13
assert sum(total['changed_'+k] for k in p.MODEL)==13
for model in [731001,732001,732002,732003,732004]:
 assert model in set(p.MODEL.values())|{p.CORE}
# A foreign CMD must not be replaced, and a malformed target never silently passes.
f=src/'anomaly.yml';text=f.read_text(encoding='utf8')
marker='          minecraft:custom_data: \'{PublicBukkitValues:{"lmstash:case_key":"resource"}}\''
assert marker in text
bad=text.replace(marker,"          minecraft:custom_model_data: '{floats:[123.0f]}'\n"+marker,1)
try:p.patch(bad);raise AssertionError('conflict accepted')
except ValueError as e:assert 'conflicting model' in str(e)
print('OK: 11 YAMLs, 13 keys + 9 cores, existing models kept, data preservation, idempotence, conflict refusal')
