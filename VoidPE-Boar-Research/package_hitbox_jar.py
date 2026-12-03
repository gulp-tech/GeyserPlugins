#!/usr/bin/env python3
"""python3 package_hitbox_jar.py original.jar patched-dir compiled-dir output.jar"""
import hashlib, pathlib, sys, zipfile
source, patched, compiled, output = map(pathlib.Path, sys.argv[1:])
if source.resolve() == output.resolve(): raise ValueError('refusing to overwrite source')
if hashlib.sha256(source.read_bytes()).hexdigest() != '3b61ea268d00fc4150a3a317d8ceeb85a3b4f60b5d5bd8de9e241420d3031d7e': raise ValueError('unknown source')
target='ac/boar/anticheat/check/impl/reach/Reach.class'
added=['ru/voidpe/boar/HitboxMonitor.class','ru/voidpe/boar/HitboxWindow.class']
replacement=(patched/target).read_bytes()
with zipfile.ZipFile(source) as src:
    infos=src.infolist(); names=[x.filename for x in infos]
    if len(names)!=len(set(names)) or target not in names or set(added)&set(names): raise ValueError('unexpected input')
    with zipfile.ZipFile(output,'w') as dst:
        dst.comment=src.comment
        for info in infos: dst.writestr(info, replacement if info.filename==target else src.read(info))
        for name in added: dst.writestr(name,(compiled/name).read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(source) as src, zipfile.ZipFile(output) as dst:
    if dst.testzip() or set(dst.namelist())-set(src.namelist()) != set(added) or {n for n in src.namelist() if src.read(n)!=dst.read(n)}!={target}: raise ValueError('verification failed')
print('SHA-256:',hashlib.sha256(output.read_bytes()).hexdigest())
