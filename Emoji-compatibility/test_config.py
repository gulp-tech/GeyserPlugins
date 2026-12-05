#!/usr/bin/env python3
"""Check the supplied UBlocker config against the original config and Bedrock pack.

Usage: python test_config.py ORIGINAL_CHAT_YML EMOJIS_MCPACK FIXED_CHAT_YML
Requires PyYAML. Does not require or start a Minecraft server.
"""
import json
import re
import sys
import zipfile

import yaml

original_path, pack_path, fixed_path = sys.argv[1:]
with open(original_path, encoding="utf-8") as f:
    original = yaml.safe_load(f)
with open(fixed_path, encoding="utf-8") as f:
    fixed = yaml.safe_load(f)
with zipfile.ZipFile(pack_path) as archive:
    panel = archive.read("ui/emoji_panel.json").decode("utf-8")
    variables = archive.read("ui/_global_variables.json").decode("utf-8")

assert re.search(r'"\$use_custom_emojis"\s*:\s*false', variables)
values = re.findall(r'"\$emoji_code_\d+"\s*:\s*"((?:\\.|[^"\\])*)"', panel)
emojis = {json.loads('"' + v + '"') for v in values}
assert len(emojis) == 160 and all(len(c) == 1 for c in emojis)
old_rule = original["chat_settings"]["allowed_chat_chars"]
new_rule = fixed["chat_settings"]["allowed_chat_chars"]
assert old_rule["mode"] == new_rule["mode"] == "STRING"
assert old_rule["enable"] == new_rule["enable"] is True
old_chars, new_chars = old_rule["pattern"], new_rule["pattern"]
assert set(new_chars) - set(old_chars) == emojis - set(old_chars)
assert all(c in new_chars for c in emojis)
assert '\uEF50' not in new_chars  # not present in the pack's selectable emoji list
assert '\uE000' not in new_chars  # optional custom emoji is disabled
assert '😊' not in new_chars       # unrelated supplementary Unicode remains blocked
for sample in ("Привет!", "hello 123", "^_^"):
    assert all(c in new_chars for c in sample)
assert all(c in new_chars for c in "Привет " + ''.join(emojis))
new_rule["pattern"] = old_chars
assert fixed == original, "A setting other than the chat allowlist changed"
print(f"PASS: {len(emojis)} pack emojis allowed; all other settings unchanged")
