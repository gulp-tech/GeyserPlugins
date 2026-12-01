# Fixed-offset chat experiment (1.0.50)

Temporary, unverified test for the no-clan chat line in the user's 1.0.48 screenshot. From the same 1.0.48 pack, changes only the image controls' anchor from top-right to top-left of their existing parent ruler, with an x-offset of 27 UI pixels. This is a rough estimate based on one screenshot; game scaling, screen, font, binding and animation may make it incorrect or hide the image. The ChatEx 1.0.48 config is unchanged and required.

**This is not the requested final dynamic solution.** The fixed position cannot correctly follow clans of different widths and may obscure text or be out of place. Do not use with real players or production; test only without a clan and restore both earlier config and pack afterwards. The added marker U+E400 can be visible to Java players or clients without the pack. HUD and chat history behavior are not verified.

All textures and scoreboard resources are byte-for-byte identical to 1.0.48. Structural test verifies each UI change is exactly the intended anchor/offset and compares all other files; no Minecraft client test was performed.

Build: `python3 build.py 1.0.48.mcpack out.mcpack`. Verify: `python3 test_pack.py 1.0.48.mcpack out.mcpack`.
