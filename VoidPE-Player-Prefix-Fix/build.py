#!/usr/bin/env python3
"""Patch only U+E319 of the supplied compact badge pack. Requires Pillow."""
import hashlib, io, json, pathlib, zipfile
from PIL import Image, ImageChops

root = pathlib.Path(__file__).resolve().parent
src = root / 'original-compact-backup.mcpack'
asset = root / 'player-source.png'
out = root / 'VoidPE-Badges-Quality-PLAYER-1.0.4-test.mcpack'
assert hashlib.sha256(src.read_bytes()).hexdigest() == '4d8ce451f29a8b099b62434a9da15920bfc35126c84d2d9e19eb92f26fcc5617'
assert hashlib.sha256(asset.read_bytes()).hexdigest() == '9dcc206bae4027613d8c729b040d139b36ddbc049dabd0e4402bbb344ac9f700'
with zipfile.ZipFile(src) as old:
    assert old.testzip() is None and len(set(old.namelist())) == len(old.namelist())
    meta = json.loads(old.read('manifest.json'))
    assert meta['header']['version'] == [1, 0, 3]
    meta['header']['version'] = [1, 0, 4]
    meta['header']['name'] = 'VoidPE Badges Quality - Compact + PLAYER Test'
    meta['header']['description'] = 'Compact rank glyphs with PLAYER E319'
    for module in meta['modules']:
        if module.get('type') == 'resources': module['version'] = [1, 0, 4]
    old_atlas = Image.open(io.BytesIO(old.read('font/glyph_E3.png'))).convert('RGBA')
    assert old_atlas.size == (2048, 2048)
    atlas = old_atlas.copy()
    index = 0x19
    x, y = (index % 16) * 128, (index // 16) * 128
    box = (x, y, x + 128, y + 128)
    # Match the 28x7 compact style already used for U+E301–U+E318.
    image = Image.open(asset).convert('RGBA').resize((28, 7), Image.Resampling.LANCZOS)
    atlas.paste((0, 0, 0, 0), box)
    atlas.alpha_composite(image, (x, y + 60))
    assert atlas.crop(box).getchannel('A').getbbox() == (0, 60, 28, 67)
    for i in range(256):
        if i == index: continue
        x1, y1 = (i % 16) * 128, (i // 16) * 128
        cell = (x1, y1, x1 + 128, y1 + 128)
        assert old_atlas.crop(cell).tobytes() == atlas.crop(cell).tobytes(), f'Unexpected change at E3{i:02X}'
    data = io.BytesIO(); atlas.save(data, format='PNG', optimize=True)
    replace = {'manifest.json': json.dumps(meta, ensure_ascii=False, indent=2).encode() + b'\n', 'font/glyph_E3.png': data.getvalue()}
    with zipfile.ZipFile(out, 'w') as new:
        new.comment = old.comment
        for info in old.infolist(): new.writestr(info, replace.get(info.filename, old.read(info.filename)))
with zipfile.ZipFile(src) as old, zipfile.ZipFile(out) as new:
    assert new.testzip() is None
    assert old.namelist() == new.namelist()
    assert {n for n in old.namelist() if old.read(n) != new.read(n)} == {'manifest.json', 'font/glyph_E3.png'}
    before = json.loads(old.read('manifest.json')); after = json.loads(new.read('manifest.json'))
    assert before['header']['uuid'] == after['header']['uuid']
    assert before['modules'][0]['uuid'] == after['modules'][0]['uuid']
    assert after['header']['version'] == [1, 0, 4]
print('PASS: only E319 pixels changed, UUID preserved, zip valid')
print('SHA-256:', hashlib.sha256(out.read_bytes()).hexdigest())
