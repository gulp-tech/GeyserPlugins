#!/usr/bin/env python3
"""Build/test against the exact Geyser-Spigot JAR supplied by the server owner."""
import hashlib, os, subprocess, sys, tempfile, zipfile
from pathlib import Path
root=Path(__file__).resolve().parent
expected={'a11e4cc14effc45b07a3cd77337ec4fb9392a82535e1603418dcef474441f468','e2c5d55257a52e1c8b840be42626637cc49e0b6995c44719d046a223282b3be3'}
if len(sys.argv)!=2: raise SystemExit('Usage: JAVA=... ECJ=... python3 build.py Geyser-Spigot.jar')
jar=Path(sys.argv[1]).resolve()
if hashlib.sha256(jar.read_bytes()).hexdigest() not in expected: raise SystemExit('Unexpected Geyser JAR')
java=os.environ['JAVA'];ecj=os.environ['ECJ']
def run(*a):subprocess.run([str(x) for x in a],check=True)
with tempfile.TemporaryDirectory() as raw:
 t=Path(raw); stubs=t/'stubs'; classes=t/'classes'; mocks=t/'mocks'
 for p in (stubs,classes,mocks):p.mkdir()
 ecj_cmd=[java,'-cp',ecj,'org.eclipse.jdt.internal.compiler.batch.Main','-21','-encoding','UTF-8','-nowarn']
 run(*ecj_cmd,'-d',stubs,*sorted((root/'src/stubs/java').rglob('*.java')))
 run(*ecj_cmd,'-cp',os.pathsep.join([str(stubs),str(jar)]),'-d',classes,*sorted((root/'src/main/java').rglob('*.java')))
 run(*ecj_cmd,'-cp',os.pathsep.join(map(str,[jar,classes,stubs])),'-d',mocks,*sorted((root/'tests/mocks').rglob('*.java')),*sorted((root/'tests').glob('*.java')))
 cp=os.pathsep.join(map(str,[mocks,classes,stubs,jar]))
 for test in ('DisplayPolicyTest','DeviceDetectorTest','ViewerTest','RankLookupTest','BridgeTest'):
  run(java,'-ea','-Xverify:all','-cp',cp,'ru.voidpe.nametag.'+test)
 out=root/'VoidPENametag-0.1.3-test.jar'
 with zipfile.ZipFile(out,'w') as z:
  def write(name,data):
   info=zipfile.ZipInfo(name,(2020,1,1,0,0,0)); info.compress_type=zipfile.ZIP_DEFLATED; info.external_attr=0o644<<16
   z.writestr(info,data)
  write('extension.yml',(root/'src/main/extension.yml').read_bytes())
  for cls in sorted(classes.rglob('*.class')):
   name=cls.relative_to(classes).as_posix(); assert name.startswith('ru/voidpe/nametag/'); write(name,cls.read_bytes())
 with zipfile.ZipFile(out) as z: assert z.testzip() is None and all(x=='extension.yml' or x.startswith('ru/voidpe/nametag/') for x in z.namelist())
 print('Output:',out,'SHA256:',hashlib.sha256(out.read_bytes()).hexdigest())
