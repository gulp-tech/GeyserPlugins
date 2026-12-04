# VoidPE Bedrock-only adaptation of RaycastedAntiESP, AGPL-3.0-only.
import hashlib, pathlib, re, sys, zipfile
src, patched, classes, out = map(pathlib.Path,sys.argv[1:])
if src.resolve()==out.resolve() or hashlib.sha256(src.read_bytes()).hexdigest()!='2f5885ddf3b4bb0e0e1bd49ebc5465f5ca5980a8559535e7c2845cb4c65987fb': raise ValueError('wrong input')
changed=['games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsEntityViewController.class','games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsBlockViewController.class','games/cubi/raycastedantiesp/core/view/controller/PacketEntityViewController.class','games/cubi/raycastedantiesp/paper/EventListener.class','games/cubi/raycastedantiesp/paper/commands/Attribution.class']
added='ru/voidpe/antiesp/BedrockGate.class'
license_entry='META-INF/LICENSE-VoidPE-AGPL-3.0.txt'
license_text=pathlib.Path(__file__).with_name('AGPL-3.0.txt').read_bytes()
with zipfile.ZipFile(src) as a:
    names=a.namelist()
    if len(set(names))!=len(names) or added in names or license_entry in names or not set(changed).issubset(names): raise ValueError('unexpected input')
    config=a.read('config.yml')
    if config.count(b'only-check-sneaking: true')!=1: raise ValueError('unexpected config')
    config=config.replace(b'only-check-sneaking: true',b'only-check-sneaking: false')
    # Stronger test defaults only in the three visibility checks. Existing configs
    # are never overwritten by the plugin; operators may opt into the sample.
    for name in (b'player', b'entity', b'tile-entity'):
        start=config.index(b'    '+name+b':\r\n')
        # Find next 4-space section header, not an indented property.
        match=re.search(br'(?m)^    [a-z][a-z-]*:[ \t]*\r?$',config[start+1:])
        if not match: raise ValueError('missing next config section')
        end=start+1+match.start()
        block=config[start:end]
        if block.count(b'max-occluding-count: 3')!=1 or block.count(b'always-show-radius: 8')!=1: raise ValueError('unexpected '+name.decode()+' defaults')
        block=block.replace(b'max-occluding-count: 3',b'max-occluding-count: 0').replace(b'always-show-radius: 8',b'always-show-radius: 2')
        if name==b'tile-entity':
            if block.count(b'visible-recheck-interval-ticks: -1')!=1: raise ValueError('unexpected tile recheck')
            block=block.replace(b'visible-recheck-interval-ticks: -1',b'visible-recheck-interval-ticks: 5')
        config=config[:start]+block+config[end:]
    meta=a.read('plugin.yml')
    if meta.count(b'    - packetevents\n')!=1 or meta.count(b'version: 0.7.2-Paper-0.10.2-RELEASE\n')!=1: raise ValueError('unexpected plugin metadata')
    meta=meta.replace(b'    - packetevents\n',b'    - packetevents\n    - floodgate\n').replace(b'version: 0.7.2-Paper-0.10.2-RELEASE\n',b'version: 0.7.2-Paper-0.10.2-VoidPE-test-v2\n')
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
