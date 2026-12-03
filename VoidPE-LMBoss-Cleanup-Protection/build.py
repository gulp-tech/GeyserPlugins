#!/usr/bin/env python3
"""Patch the exact user-supplied jars. JAVA, ECJ_JAR and ASM_DIR can be overridden."""
import hashlib, os, subprocess, tempfile, zipfile
from pathlib import Path
root = Path(__file__).resolve().parent
java = os.environ.get('JAVA', '/tmp/voidcmd-build-jdk/jdk4py/java-runtime/bin/java')
ecj = os.environ.get('ECJ_JAR', '/tmp/voidcmd-build-npm/package/jar/ctxo-jdt-analyzer-17.jar')
asm = os.environ.get('ASM_DIR', '/tmp/voidcmd-build/asm')
repo = root.parent
originals = {
 'boss': ('LMboss-1.3.0.jar', '666f8688fd6cd94a706df626e4e8f19311ba8873169ef819ba27f267c90cb965', 'com/example/lmboss/Boss.class', 'LMboss-1.3.0-protected-test.jar'),
 'cleaner': ('SvortexTimeClear-1.2.jar', '90399cfd0fa61fb0a6ef0d3cae8a0481b2c45575035e19e6e28e137c4a6f2615', 'com/svortex/timeclear/SvortexTimeClear.class', 'SvortexTimeClear-1.2-protected-test.jar')}
def run(*args): subprocess.run(args, check=True)
with tempfile.TemporaryDirectory() as t:
 t=Path(t); classes=t/'classes'; classes.mkdir()
 run(java, '-cp', ecj, 'org.eclipse.jdt.internal.compiler.batch.Main', '-17', '-cp', asm, '-d', str(classes), str(root/'tools/PatchBossCleanup.java'))
 stubs=list((root/'tests/stubs').rglob('*.java'))
 run(java, '-cp', ecj, 'org.eclipse.jdt.internal.compiler.batch.Main', '-8', '-d', str(classes), *(str(p) for p in stubs), str(root/'src/com/svortex/timeclear/BossProtection.java'))
 for kind, (name, sha, target, output) in originals.items():
  raw=subprocess.check_output(['git','show','origin/arena/41da8305-geyserplugins:'+name], cwd=repo)
  if hashlib.sha256(raw).hexdigest()!=sha: raise RuntimeError('Unexpected original '+name)
  source=t/name; source.write_bytes(raw)
  with zipfile.ZipFile(source) as z:
   inp=t/'original.class'; out=t/'patched.class'; inp.write_bytes(z.read(target))
   run(java, '-cp', str(classes)+os.pathsep+asm, 'PatchBossCleanup', kind, str(inp), str(out))
   with zipfile.ZipFile(root/output, 'w') as dest:
    for info in z.infolist():
     dest.writestr(info, out.read_bytes() if info.filename == target else z.read(info.filename))
    if kind=='cleaner': dest.writestr('com/svortex/timeclear/BossProtection.class', (classes/'com/svortex/timeclear/BossProtection.class').read_bytes())
  print(output, hashlib.sha256((root/output).read_bytes()).hexdigest())
