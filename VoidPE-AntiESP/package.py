# VoidPE Bedrock-only adaptation of RaycastedAntiESP, AGPL-3.0-only.
import hashlib, pathlib, sys, zipfile
src, patched, classes, out = map(pathlib.Path,sys.argv[1:])
if src.resolve()==out.resolve() or hashlib.sha256(src.read_bytes()).hexdigest()!='2f5885ddf3b4bb0e0e1bd49ebc5465f5ca5980a8559535e7c2845cb4c65987fb': raise ValueError('wrong input')
changed=['games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsEntityViewController.class','games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsBlockViewController.class','games/cubi/raycastedantiesp/paper/EventListener.class','games/cubi/raycastedantiesp/paper/commands/Attribution.class']
added='ru/voidpe/antiesp/BedrockGate.class'
license_entry='META-INF/LICENSE-VoidPE-AGPL-3.0.txt'
license_text=pathlib.Path(__file__).with_name('AGPL-3.0.txt').read_bytes()
with zipfile.ZipFile(src) as a:
    names=a.namelist()
    if len(set(names))!=len(names) or added in names or license_entry in names or not set(changed).issubset(names): raise ValueError('unexpected input')
    config=a.read('config.yml')
    if config.count(b'only-check-sneaking: true')!=1: raise ValueError('unexpected config')
    config=config.replace(b'only-check-sneaking: true',b'only-check-sneaking: false')
    meta=a.read('plugin.yml')
    if meta.count(b'    - packetevents\n')!=1 or meta.count(b'version: 0.7.2-Paper-0.10.2-RELEASE\n')!=1: raise ValueError('unexpected plugin metadata')
    meta=meta.replace(b'    - packetevents\n',b'    - packetevents\n    - floodgate\n').replace(b'version: 0.7.2-Paper-0.10.2-RELEASE\n',b'version: 0.7.2-Paper-0.10.2-VoidPE-Bedrock-test\n')
    with zipfile.ZipFile(out,'w') as b:
        b.comment=a.comment
        for i in a.infolist():
            data=(patched/i.filename).read_bytes() if i.filename in changed else meta if i.filename=='plugin.yml' else config if i.filename=='config.yml' else a.read(i)
            b.writestr(i,data)
        b.writestr(added,(classes/added).read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
        b.writestr(license_entry,license_text,compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(src) as a,zipfile.ZipFile(out) as b:
    if b.testzip() or set(b.namelist())-set(a.namelist())!={added,license_entry} or set(a.namelist())-set(b.namelist()) or {n for n in a.namelist() if a.read(n)!=b.read(n)}!=set(changed+['plugin.yml','config.yml']): raise ValueError('bad output')
print(hashlib.sha256(out.read_bytes()).hexdigest())
