#!/usr/bin/env python3
"""Test expanded file with the unmodified v1 helper and actual Geyser registry, using Bukkit mocks."""
import pathlib, subprocess, sys, tempfile, zipfile
java,ecj,asm,base,geyser=sys.argv[1:]
root=pathlib.Path(__file__).resolve().parent
runner=(root.parent/'tests/run_test.py').read_text(encoding='utf-8')
old='var protectedCmd=new Command("ban","unchanged","admin.ban");'
new='var protectedCmd=new Command("untouched_admin","unchanged","admin.ban");var ban=new Command("ban","Ban player","admin.ban");Bukkit.commands.put("ban",ban);'
assert runner.count(old)==1;runner=runner.replace(old,new)
old='Bukkit.commands.put("ban",protectedCmd);';new='Bukkit.commands.put("untouched_admin",protectedCmd);'
assert runner.count(old)==1;runner=runner.replace(old,new)
old='ck(protectedCmd.getDescription().equals("unchanged")&&protectedCmd.permission.equals("admin.ban")'
new='ck(ban.getDescription().equals("Заблокировать игрока")&&ban.permission.equals("admin.ban"),"staff description/permission");ck(protectedCmd.getDescription().equals("unchanged")&&protectedCmd.permission.equals("admin.ban")'
assert runner.count(old)==1;runner=runner.replace(old,new)
with tempfile.TemporaryDirectory(prefix='plhide-extended-') as tmp:
 p=pathlib.Path(tmp);jar=p/'test.jar';run=p/'run_test.py';run.write_text(runner,encoding='utf8')
 with zipfile.ZipFile(base) as source,zipfile.ZipFile(jar,'w') as target:
  assert source.testzip() is None
  for info in source.infolist():
   target.writestr(info,(root/'command-descriptions.yml').read_bytes() if info.filename=='command-descriptions.yml' else source.read(info))
 with zipfile.ZipFile(jar) as z:assert z.testzip() is None
 subprocess.run([sys.executable,str(run),java,ecj,asm,str(jar),geyser],check=True)
 print('PASS expanded YAML with actual v1 helper and Geyser method; no new plugin required')
