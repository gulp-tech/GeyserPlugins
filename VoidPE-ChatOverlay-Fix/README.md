# VoidPE Chat Overlay trial 2 (1.0.40)

**Not tested in the Bedrock client.** This follow-up attempts to remove the duplicated font glyph observed in the 1.0.39 screenshot while keeping the separate 42×11 scoreboard image. It does this by binding the existing chat label to a cleaned copy of its original text with only U+E301–U+E318 removed. The original #text binding is retained for image detection. The scoreboard, font atlas, badge image controls, and all other resources remain byte-for-byte the same as trial 1.0.39.

The accompanying ChatEx config differs from the prior trial config only by widening the space reserved after the prefix. The required width varies by client scale/font and may need adjustment. Ordinary players without a prefix will still have leading spaces. Accidental rank glyphs typed elsewhere in a message can still trigger a badge and will be stripped from the display. No other text is intentionally removed. The experiment may fail to bind, hide chat text, or overlap/wrap on different Bedrock versions or with other UI packs. Do not assume static tests demonstrate in-game behavior.

Replace the previous pack, do not stack it. Preserve backups of the previous pack and config. `voidpe-bedrock-badges: false` must remain in ChatEx. Restart the server and client, and test HUD and opened chat, local and global, ordinary and long messages, including users without prefixes. If chat text is missing, restore the prior pack and config.

Build from 1.0.39 and statically test:

```
python3 VoidPE-ChatOverlay-Fix/build.py /path/to/VoidPE-ChatOverlay-trial.mcpack /path/to/trial2.mcpack
python3 VoidPE-ChatOverlay-Fix/test_pack.py /path/to/VoidPE-ChatOverlay-trial.mcpack /path/to/trial2.mcpack
```
