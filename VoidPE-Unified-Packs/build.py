#!/usr/bin/env python3
"""Merge the exact five user-provided packs; fail on any unreviewed collision."""
from io import BytesIO
from pathlib import Path
import hashlib, json, sys, zipfile
from PIL import Image

ROOT = Path(__file__).resolve().parent
INPUTS = {
    'hud': ('VoidPE-Event-HUD-Higher-1.0.68.mcpack', '2deb5e0cb5c12e1947f4ef0f04b91a08320adfcc36cfc95a112a07dc6694c8a8'),
    'social': ('VoidPE-Social-Badges-sharp-test.mcpack', '141172b46b8d2b0287961480dce6b8b11f6fa8da1ffc76a8a74c9ee812d1b810'),
    'quality': ('VoidPE-Badges-Quality.mcpack', '898133fc023863574a0d98921e4caacb7f9571f5fc2d03d0067a8a39bd9b9af9'),
    'ranks': ('VoidPE-Ranks-Logo.mcpack', '5a526a852bf63898458db7624f7a256de92751f7cbe9193948ba4980b01baa1e'),
    'emoji': ('Emojis! V-3.1.mcpack', '0e7e57184a8918a768952ec86ad064b1f13f4746d29093e31e7140a8f927c830'),
}

def load(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f'Unexpected input: {path}')
    with zipfile.ZipFile(BytesIO(raw)) as z:
        if z.testzip() or len(z.namelist()) != len(set(z.namelist())):
            raise ValueError(f'Invalid ZIP: {path}')
        return {n: z.read(n) for n in z.namelist() if not n.endswith('/')}

def strip_json_comments(text):
    # Bedrock UI supports // and /* */ comments. Do not touch quoted strings.
    out, i, string, escape = [], 0, False, False
    while i < len(text):
        c = text[i]
        if string:
            out.append(c)
            if escape: escape = False
            elif c == '\\': escape = True
            elif c == '"': string = False
            i += 1
        elif c == '"':
            string = True; out.append(c); i += 1
        elif text[i:i+2] == '//':
            end = text.find('\n', i+2); i = len(text) if end < 0 else end
        elif text[i:i+2] == '/*':
            end = text.find('*/', i+2)
            if end < 0: raise ValueError('Unclosed comment')
            out.append(' '); i = end + 2
        else:
            out.append(c); i += 1
    if string: raise ValueError('Unclosed string')
    return ''.join(out)

def parse(raw): return json.loads(strip_json_comments(raw.decode('utf-8-sig')))
def encode(obj): return (json.dumps(obj, ensure_ascii=False, indent=2) + '\n').encode('utf-8')

def add_disjoint(dst, src):
    for key, value in src.items():
        if key in dst and dst[key] != value:
            raise ValueError(f'Unreviewed JSON key conflict: {key}')
        dst[key] = value

if len(sys.argv) != 2: raise SystemExit('Usage: python3 build.py <directory with five input packs>')
folder = Path(sys.argv[1])
packs = {key: load(folder / name, sha) for key, (name, sha) in INPUTS.items()}
hud, social, quality, ranks, emoji = (packs[k] for k in ('hud','social','quality','ranks','emoji'))
assert quality['font/glyph_E3.png'] == social['font/glyph_E3.png']
assert set(social) <= set(hud)
assert {n for n in social if social[n] != hud[n]} == {'manifest.json', 'font/glyph_E3.png', 'ui/hud_screen.json', 'ui/scoreboards.json'}
assert set(quality) == {'manifest.json', 'font/glyph_E3.png'}
# HUD is the newest complete pack. All social files other than E3 are already in it.
out = dict(hud)
for source, exceptions in ((ranks, {'manifest.json','textures/item_texture.json','ui/progress_screen.json'}),
                           (emoji, {'manifest.json','pack_icon.png','ui/chat_screen.json'})):
    for name, data in source.items():
        if name in exceptions: continue
        if name in out and out[name] != data: raise ValueError(f'Unreviewed file collision: {name}')
        out[name] = data
# Both packs extend different chat definitions; retain the individual definitions intact.
chat = parse(hud['ui/chat_screen.json']); add_disjoint(chat, parse(emoji['ui/chat_screen.json']))
out['ui/chat_screen.json'] = encode(chat)
progress = parse(hud['ui/progress_screen.json']); add_disjoint(progress, parse(ranks['ui/progress_screen.json']))
out['ui/progress_screen.json'] = encode(progress)
items = parse(hud['textures/item_texture.json']); extra = parse(ranks['textures/item_texture.json'])
assert set(extra) == {'resource_pack_name', 'texture_data'}
add_disjoint(items['texture_data'], extra['texture_data'])
out['textures/item_texture.json'] = encode(items)
# Use sharp/quality E3 as source; shrink only rank cells, retain every other cell.
atlas = Image.open(BytesIO(quality['font/glyph_E3.png'])).convert('RGBA')
assert atlas.size == (2048, 2048)
for i in range(1,25):
    x, y = (i % 16)*128, (i // 16)*128
    cell = atlas.crop((x,y,x+128,y+128))
    assert cell.getchannel('A').getbbox() == (0,52,96,76)
    tile = cell.crop((0,52,96,76)).resize((28,7), Image.Resampling.LANCZOS)
    atlas.paste((0,0,0,0), (x,y,x+128,y+128))
    atlas.alpha_composite(tile, (x,y+60))
buffer = BytesIO(); atlas.save(buffer, format='PNG', optimize=True)
out['font/glyph_E3.png'] = buffer.getvalue()
m = parse(hud['manifest.json'])
assert m['header']['version'] == [1,0,68] and m['header']['uuid'] == 'df95d9cd-4ced-4df6-857b-076208716b69'
m['header']['name'] = 'VoidPE Unified HUD, Badges and Emojis Test'
m['header']['description'] = 'Merged HUD, rank badges, loading logo and Emojis V-3.1; compact rank glyphs'
m['header']['version'] = [1,0,69]
# Preserve credits for source assets.
m['metadata']['authors'] = list(dict.fromkeys(m['metadata'].get('authors', []) + ['ya-rifat','EchoRif']))
for mod in m['modules']:
    if mod.get('type') == 'resources': mod['version'] = [1,0,69]
out['manifest.json'] = encode(m)
path = ROOT/'VoidPE-Unified-1.0.69-test.mcpack'
with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for name in sorted(out):
        info = zipfile.ZipInfo(name, (2020,1,1,0,0,0)); info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, out[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
print(path, hashlib.sha256(path.read_bytes()).hexdigest())
