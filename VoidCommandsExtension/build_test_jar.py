#!/usr/bin/env python3
"""Reproducibly build/test against the user's Geyser JAR without shipping stubs.
Set JAVA to a Java 21+ binary and ECJ to an Eclipse JDT compiler JAR.
Usage: python3 build_test_jar.py Geyser-Spigot.jar
"""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
EXPECTED = 'a11e4cc14effc45b07a3cd77337ec4fb9392a82535e1603418dcef474441f468'
OUT = ROOT / 'VoidCommandsExtension-1.0.3-test.jar'

def run(*args): subprocess.run([str(a) for a in args], check=True)

def main():
    if len(sys.argv) != 2: raise SystemExit('Usage: build_test_jar.py original-Geyser-Spigot.jar')
    source = Path(sys.argv[1])
    if hashlib.sha256(source.read_bytes()).hexdigest() != EXPECTED: raise SystemExit('Unexpected Geyser JAR SHA-256')
    java, ecj = os.environ['JAVA'], os.environ['ECJ']
    with tempfile.TemporaryDirectory() as td:
        td = Path(td); stubs=td/'stubs'; classes=td/'classes'; mocks=td/'mocks'
        for p in (stubs,classes,mocks): p.mkdir()
        ecjbase=[java,'-cp',ecj,'org.eclipse.jdt.internal.compiler.batch.Main','-21','-encoding','UTF-8','-nowarn']
        run(*ecjbase,'-d',stubs,*sorted((ROOT/'src/bukkitStubs/java').rglob('*.java')))
        run(*ecjbase,'-cp',os.pathsep.join([str(source),str(stubs)]),'-d',classes,*sorted((ROOT/'src/main/java').rglob('*.java')))
        run(*ecjbase,'-cp',stubs,'-d',mocks,*sorted((ROOT/'tests/mocks').rglob('*.java')))
        cp=os.pathsep.join(map(str,[mocks,stubs,classes,source]))
        run(*ecjbase,'-cp',cp,'-d',mocks,*sorted((ROOT/'tests/ru').rglob('*.java')),*sorted((ROOT/'src/selfTest/java').rglob('*.java')))
        for name in ('SuggestionTextTest','CompletionBridgeTest','CommandGraphTest','RealGeyserRecordTest'):
            run(java,'-ea','-Xverify:all','-cp',cp,'ru.voidpe.geyser.commands.'+name)
        metadata=(ROOT/'src/main/resources/extension.yml').read_text(encoding='utf8')
        for k,v in {'id':'voidcommands','name':'VoidCommandsExtension','version':'1.0.3','api':'2.11.0','author':'VoidPE'}.items():
            metadata=metadata.replace('${'+k+'}',v)
        assert '${' not in metadata
        with zipfile.ZipFile(OUT,'w',compression=zipfile.ZIP_DEFLATED) as out:
            def put(name,data):
                info=zipfile.ZipInfo(name,(2020,1,1,0,0,0)); info.compress_type=zipfile.ZIP_DEFLATED; info.external_attr=0o644 << 16
                out.writestr(info,data)
            put('extension.yml',metadata.encode('utf8'))
            for path in sorted(classes.rglob('*.class')):
                assert str(path.relative_to(classes)).startswith('ru/voidpe/')
                put(path.relative_to(classes).as_posix(),path.read_bytes())
    with zipfile.ZipFile(OUT) as check:
        assert check.testzip() is None
        assert all(not x.startswith(('org/bukkit/','org/geysermc/','org/cloudburstmc/')) for x in check.namelist())
    print('Created',OUT,'SHA256',hashlib.sha256(OUT.read_bytes()).hexdigest())

if __name__=='__main__': main()
