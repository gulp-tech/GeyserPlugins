#!/usr/bin/env python3
"""Build the replacement JAR only for the exact uploaded Geyser build.
JAVA, ECJ, ASM_CLASSES are build-only dependencies. Bukkit stubs are not packaged.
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
SPIGOT = 'org/geysermc/geyser/platform/spigot/GeyserSpigotPlugin.class'
HELPER = 'ru/voidpe/geyser/description/RussianCommandDescriptions.class'
GUARD = 'ru/voidpe/geyser/description/DeluxeCommandGuard.class'
DICTIONARY = 'voidpe-command-descriptions.properties'

def run(*args): subprocess.run(list(map(str, args)), check=True)

def main():
    if len(sys.argv) != 3:
        raise SystemExit('Usage: python3 build.py original-Geyser-Spigot.jar output.jar')
    source, dest = map(Path, sys.argv[1:])
    if source.resolve() == dest.resolve(): raise SystemExit('Refusing to overwrite original JAR')
    if hashlib.sha256(source.read_bytes()).hexdigest() != EXPECTED:
        raise SystemExit('Wrong input: this patch is for the uploaded Geyser JAR only')
    java, ecj, asm = (os.environ[k] for k in ('JAVA', 'ECJ', 'ASM_CLASSES'))
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        classes, patcher, stubs = (tmp / d for d in ('classes', 'patcher', 'stubs'))
        for p in (classes, patcher, stubs): p.mkdir()
        compiler = [java, '-cp', ecj, 'org.eclipse.jdt.internal.compiler.batch.Main', '-21', '-encoding', 'UTF-8']
        run(*compiler, '-d', stubs, *sorted((ROOT / 'tests/bukkit-stubs').rglob('*.java')))
        run(*compiler, '-cp', stubs, '-d', classes, ROOT / 'src/ru/voidpe/geyser/description/RussianCommandDescriptions.java', ROOT / 'src/ru/voidpe/geyser/description/DeluxeCommandGuard.java')
        run(*compiler, '-cp', asm, '-d', patcher, ROOT / 'tools/PatchTranslator.java', ROOT / 'tools/PatchSpigotPlugin.java')
        with zipfile.ZipFile(source) as zin:
            names = zin.namelist()
            if len(names) != len(set(names)) or not {TRANSLATOR, SPIGOT}.issubset(names) or {HELPER, GUARD, DICTIONARY} & set(names):
                raise SystemExit('Unexpected JAR entries; refusing to patch')
            if any(n.startswith('META-INF/') and n.upper().endswith(('.SF', '.RSA', '.DSA', '.EC')) for n in names):
                raise SystemExit('Signed JAR detected; refusing to invalidate the signature')
            patched = {}
            for entry, tool in ((TRANSLATOR, 'PatchTranslator'), (SPIGOT, 'PatchSpigotPlugin')):
                in_class, out_class = tmp / 'original.class', tmp / 'patched.class'
                in_class.write_bytes(zin.read(entry))
                run(java, '-cp', os.pathsep.join([asm, str(patcher)]), tool, in_class, out_class)
                patched[entry] = out_class.read_bytes()
            dest.parent.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(dest, 'w') as zout:
                for entry in zin.infolist():
                    zout.writestr(entry, patched[entry.filename] if entry.filename in patched else zin.read(entry))
                for entry in (HELPER, GUARD): zout.write(classes / entry, entry, compress_type=zipfile.ZIP_DEFLATED)
                zout.write(ROOT / 'src' / DICTIONARY, DICTIONARY, compress_type=zipfile.ZIP_DEFLATED)
    print('Created', dest, 'sha256', hashlib.sha256(dest.read_bytes()).hexdigest())

if __name__ == '__main__': main()
