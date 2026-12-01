# PLAYER overlap experiment, 1.0.55

User screenshot of 1.0.54 shows a grey fragment to the right of the PLAYER sprite. Hypothesis: PLAYER's bitmap font glyph is visible behind the UI sprite; root cause not verified. Only the U+E319 glyph tile alpha is reduced to 1/255, maintaining its alpha bounding box, while the full-resolution PLAYER UI image and all UI JSON remain unchanged. Minecraft may ignore near-transparent pixels when computing glyph advance, render nothing, alter spacing, or the actual issue may be elsewhere; test with the client. Java and clients without pack may show U+E319 as a box. HUD visibility and variable clan width are still unverified/broken. Keep a backup of 1.0.54 and avoid stacking the two packs; same UUID. No LuckPerms or configuration changes needed.

Build with Pillow: `python3 build.py 1.0.54.mcpack out.mcpack`; validate with `python3 test_pack.py 1.0.54.mcpack out.mcpack`. These are structural tests only, not a Minecraft runtime test.
