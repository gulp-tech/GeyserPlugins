import hashlib, pathlib, sys, zipfile
src, patched, compiled, out = map(pathlib.Path,sys.argv[1:])
if src.resolve()==out.resolve(): raise ValueError('refusing to overwrite source')
if hashlib.sha256(src.read_bytes()).hexdigest()!='2be7cd65718334249454d8bb3688fdd395e1ba479464eef605fc330a670ae0b7': raise ValueError('Unexpected input JAR')
target='ac/boar/geyser/GeyserBoar.class'
new=['ru/voidpe/boarkick/KickWindow.class','ru/voidpe/boarkick/KickListener.class','ru/voidpe/boarkick/KickListener$Scheduler.class']
with zipfile.ZipFile(src) as z:
    infos=z.infolist(); names=[i.filename for i in infos]
    if len(set(names))!=len(names) or target not in names or set(new)&set(names): raise ValueError('unexpected structure')
    with zipfile.ZipFile(out,'w') as dest:
        dest.comment=z.comment
        for i in infos: dest.writestr(i,(patched/target).read_bytes() if i.filename==target else z.read(i))
        for n in new: dest.writestr(n,(compiled/n).read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(src) as a, zipfile.ZipFile(out) as b:
    if b.testzip() or set(b.namelist())-set(a.namelist())!=set(new) or set(a.namelist())-set(b.namelist()) or {n for n in a.namelist() if a.read(n)!=b.read(n)}!={target}: raise ValueError('unexpected modifications')
print('SHA-256',hashlib.sha256(out.read_bytes()).hexdigest())
