#!/usr/bin/env python3
"""Shrink rank font glyphs of the exact known LavaMine pack, preserving its sidebar sprites."""
from pathlib import Path
from io import BytesIO
import hashlib, json, sys, zipfile
from PIL import Image

ROOT=Path(__file__).resolve().parent
EXPECTED='c9793d182db7a741f5b39b02e0fbd00c7b572ee5a1aa6226091c370b01fd0c27'
OUT=ROOT/'LavaMine-compact-prefixes-test.mcpack'
if len(sys.argv)!=2:raise SystemExit('Usage: python3 build.py LavaMine-Scoreboard-Prefixes.mcpack')
source=Path(sys.argv[1])
if hashlib.sha256(source.read_bytes()).hexdigest()!=EXPECTED:raise SystemExit('Unexpected input pack. Do not overwrite a different pack.')
with zipfile.ZipFile(source) as old:
    if old.testzip() is not None or len(old.namelist())!=len(set(old.namelist())):raise SystemExit('Invalid zip')
    atlas=Image.open(BytesIO(old.read('font/glyph_E3.png'))).convert('RGBA')
    assert atlas.size==(2048,2048)
    for i in range(1,25):
        x,y=(i%16)*128,(i//16)*128
        sprite=Image.open(BytesIO(old.read(f'textures/ui/lavamine_prefix/{i:02d}.png'))).convert('RGBA')
        assert sprite.size==(512,128)
        # Only the original 24 cells are changed. The image is centered vertically,
        # like the original 64x16 tile, while preserving its 4:1 aspect ratio.
        atlas.paste((0,0,0,0),(x,y,x+128,y+128))
        tile=sprite.resize((28,7),Image.Resampling.LANCZOS)
        atlas.alpha_composite(tile,(x,y+60))
    buf=BytesIO();atlas.save(buf,format='PNG',optimize=True)
    manifest=json.loads(old.read('manifest.json'))
    assert manifest['header']['version']==[1,0,33]
    manifest['header']['name']='LavaMine Scoreboard + Compact Prefixes (Test)'
    manifest['header']['version']=[1,0,34]
    for m in manifest['modules']:
        if m.get('type')=='resources':m['version']=[1,0,34]
    with zipfile.ZipFile(OUT,'w') as new:
        for entry in old.infolist():
            data = (buf.getvalue() if entry.filename=='font/glyph_E3.png' else
                    json.dumps(manifest,ensure_ascii=False,indent=2).encode('utf-8') if entry.filename=='manifest.json' else old.read(entry.filename))
            new.writestr(entry,data)
print('Built', OUT, hashlib.sha256(OUT.read_bytes()).hexdigest())
