# VoidPE Chat Overlay — trial 1.0.39

This is an **unverified in-game test**. It is not the old ChatEx 1.0.38 UI experiment.
The original scoreboard pack 1.0.37 is unchanged apart from manifest metadata, and two chat UI modifications are added. They insert images as children of the existing vanilla chat labels, without replacing chat rows, backgrounds, or text, and are hidden by default. They use exactly the same 24 PNGs as the scoreboard, at the same 42×11 UI-pixel size. No E4 marker is used.

A view binding tests for the 24 existing E301–E318 LP glyphs, and displays the matching image at the start of the text label. The normal glyph stays behind the image: this is an overlay, not true inline images. If a rank glyph occurs elsewhere in an ordinary message, it may also trigger an overlay. Multiple glyphs may overlap. Chat scaling, wrapping, HUD animation and the message-history binding are not validated in a Bedrock client. Bedrock UI versions and other packs may conflict; have backups and test on a non-production server. This is a trial, not a claim of an already working fix.

Install instead of the old pack, not alongside it. Keep `voidpe-bedrock-badges: false` if the experimental ChatEx is installed (or use the original ChatEx). It uses the original LuckPerms prefixes. In both ChatEx message formats move `%prefix` to the start and put four spaces after it to reserve image width. Leave the rest of the existing format unchanged. Normal players without a prefix will have these leading spaces. Restart server and Bedrock client, clear stale copies if needed, and test both HUD and open chat, ordinary/unranked messages and long messages. Java clients do not get Bedrock UI images and may see the underlying private-use glyph.

To roll back, restore the old resource pack and ChatEx config. No LuckPerms or TAB changes required.

Build and static verification (Python 3):
```
python3 VoidPE-ChatOverlay/build.py path/to/VoidPE-Scoreboard-Gap.mcpack output.mcpack
python3 VoidPE-ChatOverlay/test_pack.py path/to/VoidPE-Scoreboard-Gap.mcpack output.mcpack
```
