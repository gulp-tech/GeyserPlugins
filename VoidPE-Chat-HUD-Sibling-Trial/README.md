# 1.0.53 HUD sibling-label trial — NOT client tested

1.0.52 displayed STAR on all HUD lines, including system messages. It removed the false default visibility while trying direct collection/view bindings. The observed result is consistent with the visibility bindings not being applied: all sprites may be visible with the last (STAR) on top, but the precise engine cause is unknown.

This trial restores default `visible: false`, adds a transparent HUD label using the collection-to-#text route confirmed visible in diagnostic 1.0.44, and references that sibling's #text using `resolve_sibling_scope` for each sprite. Visibility requires both the U+E400 marker and the specific rank glyph. The sibling binding and initialization are unverified in Bedrock; this could hide all badges or still behave incorrectly. If it fails, return to 1.0.51 to avoid 1.0.52's STAR overlay.

Open chat, scoreboard, PNGs, glyphs and every other asset are byte-identical to 1.0.52. Config from 1.0.48 is unchanged. Fixed offset still does not track variable clan width. False matches remain possible if a message contains the marker and a rank glyph; Java and no-pack clients may display U+E400. Use a private test, don't stack duplicate pack UUIDs.

Build: `python3 build.py 1.0.52.mcpack output.mcpack`; verify: `python3 test_pack.py 1.0.52.mcpack output.mcpack`. These tests check archive structure and asset preservation, not rendering.
