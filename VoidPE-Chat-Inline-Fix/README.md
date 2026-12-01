# VoidPE inline chat 1.0.42 — unverified test

This is a follow-up to 1.0.41, which the user reported did not show chat badges. Based on the exact user-uploaded 1.0.39 pack (SHA-256 `403a130baa6d0dd8b4b711f00603b8708048a33606eb61af2eb9f6335296beb7`). Scoreboard, font atlas, and all badge PNGs remain byte-for-byte unchanged. Configuration is exactly identical to the previously supplied 1.0.41 config.

The earlier code tried to retrieve a glyph using an expression that constructs the property name `#vpe_glyph_N`. An independent, third-party expression evaluator instead evaluates that expression to the literal name, not the glyph. This could explain the missing badge, but the exact cause in the real 26.65 client is unknown. The trial now constructs the actual glyph directly using conditional string formatting. The positional scan and layout approach are otherwise unchanged.

Validation: `test_pack.py` checks the archive and emulates position calculations. Additionally, generated expressions were run on 100 ASCII/Cyrillic/Chinese/no-prefix samples through `smell-of-curry/go-test-bds` viewer commit `65a92925db6fce737916278279ae25036647cdb0`, with its string-slicing implementation locally adapted to count UTF-8 bytes rather than JavaScript characters (as documented by Bedrock Wiki). This is a third-party approximation, not Minecraft; scope resolution, layout, animations, behavior and performance on Bedrock have NOT been verified.

**Risks:** chat badges may still be absent or overlap text. Prefix glyph must occur within first 96 UTF-8 bytes; multiple glyphs and glyphs typed elsewhere can be misidentified or hidden. Default players may retain spaces. Long chat, clan names, scale, touch mode, history, animation and mobile performance are untested. The scan runs many expressions per message, which may cause lag. Java clients do not use Bedrock UI and can see PUA glyphs.

Test only with backups on a private test server. Replace the 1.0.41 pack, do not stack. Use the same 1.0.41 ChatEx config with `voidpe-bedrock-badges: false`. ChatEx JAR and LP/TAB do not change. Restart server/client and test messages with no clan and with clans, local/global and unranked users, open chat and HUD. If anything goes wrong, restore both prior config and pack; avoid production until verified.

Build from the user-uploaded 1.0.39 input, then static check:

```
python3 VoidPE-Chat-Inline-Fix/build.py user-1.0.39.mcpack result.mcpack
python3 VoidPE-Chat-Inline-Fix/test_pack.py user-1.0.39.mcpack result.mcpack
```
