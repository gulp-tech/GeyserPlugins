# HUD visibility and alignment trial (1.0.51) — UNVERIFIED

The user reported 1.0.50 showed the sharp image in the open chat but not on the HUD. The exact cause is unknown. This trial changes HUD badge controls into direct children of the chat label, each reading `chat_text_grid/#chat_text` with a collection binding and checking the marker and its glyph with a local view binding. The 1.0.44 `COL` diagnostic separately demonstrated that a label could read this collection on the user's client, not that image controls or the current scope will work. The open-chat structure is unchanged. Both screens' image offsets move one UI unit left and one UI unit down; that adjustment is only an estimate based on the screenshot.

**Textures, font atlases, scoreboard, images and all other pack entries are byte-for-byte identical to 1.0.50.** Matching config is exactly `VoidPE-Chat-Exact-Trial/config.yml`; no config change is needed if 1.0.48/1.0.50's config is already installed. Archive/structure checks plus 75 string-presence simulations passed, but Bedrock client rendering, HUD fade, nested collection scope, performance, Java clients and long/wrapped chat are untested.

This is still a fixed x-position test for no clan, not a complete dynamic solution. It will not follow clan width and can overlap clan text; extra spaces for default, markers/glyphs typed by players causing false positives, and U+E400 showing as a square on Java/clients without the pack remain risks. Test only on a private server with backups; do not stack packs with identical UUID; restore previous pack and config as needed.

Build: `python3 build.py 1.0.50.mcpack out.mcpack`; test: `python3 test_pack.py 1.0.50.mcpack out.mcpack`.
