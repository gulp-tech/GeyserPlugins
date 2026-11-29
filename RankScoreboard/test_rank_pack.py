#!/usr/bin/env python3
"""Static tests for the supplied-source-derived Bedrock pack, not a client test."""
import io
import json
import sys
import zipfile
from pathlib import Path
from PIL import Image

source, output = map(Path, sys.argv[1:3])
with zipfile.ZipFile(source) as outer:
    inner = outer.read('CleanScoreboard.mcpack')
with zipfile.ZipFile(io.BytesIO(inner)) as old, zipfile.ZipFile(output) as new:
    assert new.testzip() is None
    assert set(old.namelist()) == set(new.namelist())
    for name in old.namelist():
        if name not in ('font/glyph_E2.png', 'manifest.json'):
            assert old.read(name) == new.read(name), name
    previous, manifest = map(json.loads, (old.read('manifest.json'), new.read('manifest.json')))
    assert manifest['header']['uuid'] == previous['header']['uuid']
    assert manifest['header']['version'] == [1, 0, 13]
    assert manifest['modules'][0]['uuid'] == previous['modules'][0]['uuid']
    assert manifest['modules'][0]['version'] == [1, 0, 13]
    atlas = Image.open(io.BytesIO(new.read('font/glyph_E2.png'))).convert('RGBA')
    assert atlas.size == (512, 512)
    for i in range(256):
        x, y = i % 16 * 32, i // 16 * 32
        tile = atlas.crop((x, y, x + 32, y + 32))
        bounds = tile.getchannel('A').getbbox()
        if 1 <= i <= 15:
            assert bounds is not None and bounds[0] == 0 and bounds[2] <= 30, (i, bounds)
            assert 24 <= bounds[1] < bounds[3] <= 31, (i, bounds)
        else:
            assert bounds is None, (i, bounds)
print('PASS: package, manifest, unchanged assets and 15 glyph bounds; not a Bedrock client test')
