# Smoother glyph test 1.0.47

A limited, unverified experiment based on the user's working 1.0.37 font/scoreboard pack, **not** the failed HUD overlay trials. Uses the same 24 original 512x128 sprites and resamples them directly into the existing 48x12 font glyph footprints with Pillow Lanczos, potentially reducing jagged edges. Glyphs U+E301–E318 occupy exactly the same bounding boxes as before, and other atlas cells, scoreboard UI, sprites and all other files are unchanged. Manifest version incremented; UUID is unchanged.

This does **not** add real resolution at the same small size; it may look softer or blurrier, and glyph alpha/width, chat and TAB/scoreboard appearance must be checked on the actual Bedrock client. Does not guarantee the clarity of a UI image. No changes to LP, ChatEx or TAB configuration. Prior full restored ChatEx config requires no changes. Keep a backup; replace rather than stack identical UUID packs and restart client/server. Restore 1.0.37 if worse.

Build/check with Pillow installed:
```
python3 build.py VoidPE-Scoreboard-Gap.mcpack result.mcpack
python3 test_pack.py VoidPE-Scoreboard-Gap.mcpack result.mcpack
```
Static tests check archive and unchanged assets only, not in-game behavior.
