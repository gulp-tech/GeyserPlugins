#!/usr/bin/env python3
"""Build a smaller one-codepoint-per-rank Bedrock pack from the supplied archive.

Usage: python3 build_rank_pack.py /path/to/ranks-pack.zip /path/to/output.mcpack
Requires Pillow. Never modifies the input files. The source glyphs are used to
preserve the existing backgrounds, colors, and codepoint-to-rank mapping.
"""
from __future__ import annotations

import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

from PIL import Image

EXPECTED_SOURCE_SHA256 = 'fbe39e7da1267107a4f67bf82a981171ffc0621c7ae3d757904a6481caddd838'
OLD_CELL = 128
CELL = 32
HEIGHT = 7
MAX_WIDTH = 30
Y = 13  # V2: move the artwork 11px up, calibrated from the supplied Bedrock screenshot.
RANKS = 15


def build(source: Path, output: Path) -> None:
    if source.resolve() == output.resolve():
        raise ValueError('Input and output must be different files')
    with zipfile.ZipFile(source) as archive:
        raw_pack = archive.read('CleanScoreboard.mcpack')
    if hashlib.sha256(raw_pack).hexdigest() != EXPECTED_SOURCE_SHA256:
        raise ValueError('Unexpected input pack: refusing to alter unrelated glyphs')
    with zipfile.ZipFile(io.BytesIO(raw_pack)) as original:
        names = original.namelist()
        if len(names) != len(set(names)):
            raise ValueError('Duplicate files in source pack')
        old = Image.open(io.BytesIO(original.read('font/glyph_E2.png'))).convert('RGBA')
        if old.size != (OLD_CELL * 16, OLD_CELL * 16):
            raise ValueError('Unexpected source atlas size')
        # Refuse to silently discard other characters on this glyph page.
        for index in range(256):
            x, y = (index % 16) * OLD_CELL, (index // 16) * OLD_CELL
            if index not in range(1, RANKS + 1) and old.crop((x, y, x + OLD_CELL, y + OLD_CELL)).getchannel('A').getbbox():
                raise ValueError(f'Unexpected non-empty glyph U+{0xE200 + index:04X}')
        atlas = Image.new('RGBA', (CELL * 16, CELL * 16))
        for index in range(1, RANKS + 1):
            x = index * OLD_CELL
            tile = old.crop((x, 0, x + OLD_CELL, OLD_CELL))
            # The current pack includes alpha=1 anchor pixels at the very top
            # and bottom; they are not part of the visible rank image.
            alpha = tile.getchannel('A').point(lambda a: 0 if a <= 1 else a)
            tile.putalpha(alpha)
            bounds = alpha.getbbox()
            if not bounds:
                raise ValueError(f'Missing rank U+{0xE200 + index:04X}')
            art = tile.crop(bounds)
            scale = min(MAX_WIDTH / art.width, HEIGHT / art.height)
            size = (max(1, round(art.width * scale)), max(1, round(art.height * scale)))
            art = art.resize(size, Image.Resampling.LANCZOS)
            # Placement is based on the user screenshot, not a guaranteed Bedrock baseline.
            atlas.paste(art, (index * CELL, Y + (HEIGHT - size[1])))
        glyph = io.BytesIO()
        atlas.save(glyph, format='PNG', optimize=True)
        manifest = json.loads(original.read('manifest.json'))
        # Keep both original UUIDs; bump version so clients can identify an update.
        manifest['header']['version'] = [1, 0, 14]
        for module in manifest['modules']:
            if module.get('type') == 'resources':
                module['version'] = [1, 0, 14]
        output.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(output, 'w') as result:
            for entry in original.infolist():
                if entry.filename == 'font/glyph_E2.png':
                    data = glyph.getvalue()
                elif entry.filename == 'manifest.json':
                    data = (json.dumps(manifest, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
                else:
                    data = original.read(entry)
                result.writestr(entry, data)
    print(f'Created {output} sha256={hashlib.sha256(output.read_bytes()).hexdigest()}')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    build(Path(sys.argv[1]), Path(sys.argv[2]))
