#!/usr/bin/env python3
"""Rebuild the single replacement JAR from the exact user-provided Geyser.

Required environment variables: JAVA, ECJ (Eclipse compiler jar), ASM_CLASSES
(compiled ASM 9+ core). These are build-only tools, never packaged in Geyser.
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
TRANSLATOR = 'org/geysermc/geyser/translator/protocol/java/JavaCommandsTranslator.class'
HELPER = 'ru/voidpe/geyser/description/RussianCommandDescriptions.class'
DICTIONARY = 'voidpe-command-descriptions.properties'

def run(*args):
    subprocess.run(list(map(str, args)), check=True)

def main():
    if len(sys.argv) != 3:
        raise SystemExit('Usage: python3 build.py original-Geyser-Spigot.jar output.jar')
    source, dest = map(Path, sys.argv[1:])
    if source.resolve() == dest.resolve():
        raise SystemExit('Refusing to overwrite original JAR')
    if hashlib.sha256(source.read_bytes()).hexdigest() != EXPECTED:
        raise SystemExit('Wrong input: this patch is for the uploaded Geyser JAR only')
    java, ecj, asm = (os.environ[k] for k in ('JAVA', 'ECJ', 'ASM_CLASSES'))
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        classes = tmp / 'classes'
        patcher = tmp / 'patcher'
        classes.mkdir(); patcher.mkdir()
        run(java, '-cp', ecj, 'org.eclipse.jdt.internal.compiler.batch.Main', '-21', '-encoding', 'UTF-8', '-d', classes, ROOT / 'src/ru/voidpe/geyser/description/RussianCommandDescriptions.java')
        run(java, '-cp', ecj, 'org.eclipse.jdt.internal.compiler.batch.Main', '-21', '-encoding', 'UTF-8', '-cp', asm, '-d', patcher, ROOT / 'tools/PatchTranslator.java')
        with zipfile.ZipFile(source) as zin:
            names = zin.namelist()
            if len(names) != len(set(names)) or TRANSLATOR not in names or HELPER in names or DICTIONARY in names:
                raise SystemExit('Unexpected JAR entries; refusing to patch')
            if any(n.startswith('META-INF/') and n.upper().endswith(('.SF', '.RSA', '.DSA', '.EC')) for n in names):
                raise SystemExit('Signed JAR detected; refusing to invalidate the signature')
            (tmp / 'original.class').write_bytes(zin.read(TRANSLATOR))
            run(java, '-cp', os.pathsep.join([asm, str(patcher)]), 'PatchTranslator', tmp / 'original.class', tmp / 'patched.class')
            dest.parent.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(dest, 'w') as zout:
                for entry in zin.infolist():
                    zout.writestr(entry, (tmp / 'patched.class').read_bytes() if entry.filename == TRANSLATOR else zin.read(entry))
                zout.write(classes / HELPER, HELPER, compress_type=zipfile.ZIP_DEFLATED)
                zout.write(ROOT / 'src' / DICTIONARY, DICTIONARY, compress_type=zipfile.ZIP_DEFLATED)
    print('Created', dest, 'sha256', hashlib.sha256(dest.read_bytes()).hexdigest())

if __name__ == '__main__':
    main()
