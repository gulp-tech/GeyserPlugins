# VoidPE Inline Chat — 1.0.41 (UNVERIFIED)

This is a **high-risk experiment**, NOT a verified solution. Input is the exact 1.0.39 pack uploaded by the user (SHA-256 `403a130baa6d0dd8b4b711f00603b8708048a33606eb61af2eb9f6335296beb7`). Only manifest and HUD/chat label overlays change; scoreboard, font atlas and all 24 original PNGs are byte-for-byte the same.

Instead of a fixed image offset, an invisible text label attempts to measure the leading text before the E301–E318 rank glyph and anchors the existing 42×11 image to its right. The visible label attempts to remove only rank glyphs; the accompanying config reserves eleven spaces after `%prefix` in both chat formats. Their other contents remain the uploaded ChatEx config; `voidpe-bedrock-badges` is disabled. Use the original ChatEx, or the modified JAR with that flag disabled. Do not rerun LuckPerms commands. `default` still has no image, but will have the reserved spaces.

**Limitations:** Bedrock expression arithmetic, dynamic property lookup, string formatting, text measurement, text visibility, alpha, z-order, TTS, wrap, chat font scale, HUD animation, other plugins, and client performance have NOT been tested. The dynamic scan evaluates many string expressions per message; older/mobile devices may lag. The glyph must end within the first 96 UTF-8 bytes of a message. Rank glyphs elsewhere in chat can be misidentified or hidden; messages with multiple rank glyphs are not supported. Default players may see an empty gap. Images can overlap text with scaling, wrapping, long clans, or other packs. Java clients will not see the Bedrock UI. 26.65 compatibility is unverified.

Test only on a private test server, with backups. Replace, don't stack the pack. Do not change LP or TAB. Back up `plugins/ChatEx/config.yml`, then copy the included config, restart the server and fully restart the client. Test local/global, with and without a clan, ranked and unranked, long messages, open chat and HUD. If text disappears, overlaps, or there is lag, restore BOTH previous pack and config and restart. Avoid use on a production server until tested.

Rebuild and test with Python 3:

```
python3 VoidPE-Chat-Inline-Trial/build.py user-1.0.39.mcpack trial.mcpack
python3 VoidPE-Chat-Inline-Trial/test_pack.py user-1.0.39.mcpack trial.mcpack
```
Static tests emulate UTF-8 prefix detection and check archive contents; they cannot evaluate Minecraft's UI runtime.
