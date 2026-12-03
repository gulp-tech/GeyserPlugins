#!/usr/bin/env python3
import hashlib, pathlib, subprocess, zipfile
root=pathlib.Path(__file__).resolve().parent.parent
specs=[('LMboss-1.3.0.jar','LMboss-1.3.0-protected-test.jar','com/example/lmboss/Boss.class'),('SvortexTimeClear-1.2.jar','SvortexTimeClear-1.2-protected-test.jar','com/svortex/timeclear/SvortexTimeClear.class')]
for original,patch,target in specs:
 raw=subprocess.check_output(['git','show','origin/arena/41da8305-geyserplugins:'+original],cwd=root.parent)
 import io
 with zipfile.ZipFile(io.BytesIO(raw)) as a,zipfile.ZipFile(root/patch) as b:
  old={i.filename:a.read(i.filename) for i in a.infolist() if not i.is_dir()}
  new={i.filename:b.read(i.filename) for i in b.infolist() if not i.is_dir()}
  changed={n for n in old if old[n]!=new.get(n)}
  assert changed=={target},changed
  added=set(new)-set(old)
  assert added==({'com/svortex/timeclear/BossProtection.class'} if original.startswith('Svortex') else set()),added
  assert b.testzip() is None
  print(patch,'only intended changes; SHA256',hashlib.sha256((root/patch).read_bytes()).hexdigest())
