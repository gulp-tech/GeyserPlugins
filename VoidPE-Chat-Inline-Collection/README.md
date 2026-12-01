# Inline chat collection test 1.0.45

Experimental, **not a verified working pack**. HUD 1.0.44 diagnostic screenshot shows `COL` followed by the message including OWNER; the collection binding successfully receives text in that diagnostic label. The screenshot does not establish that the ruler, positioning expressions, or images work; the debug `RANK` label was absent. Whether invisible controls evaluate these bindings is not established.

This build from 1.0.42 changes the HUD ruler's source to the same collection binding used by `COL`, removes the ruler's self-computed visibility gate in HUD and history, and limits badge visibility to the first 96 bytes. History continues to use the old parent view source: its raw binding is *not proven*. Diagnostic labels are not included. Other assets, including scoreboard and 24 sprites, are byte-for-byte unchanged from 1.0.42 (which preserved the user's original 1.0.39 assets).

Archive and structural checks only; no Bedrock 26.65 runtime, layout, animation, full chat/history, Java client, or performance test was performed. Expressions and scope can still fail. Long prefix position (>96 UTF-8 bytes), wrapping, multiple glyphs, or a player inserting a marker may give bad results. HUD and history may differ. Default players can have extra spaces; Java can see glyphs. Test with backups on a private server, replacing previous pack rather than stacking identical UUIDs, and use the same 1.0.42 config. Restore the previous pack and config if it fails. Do not treat as a production release until tested in the actual client.

Build and static check:
```
python3 VoidPE-Chat-Inline-Collection/build.py 1.0.42.mcpack output.mcpack
python3 VoidPE-Chat-Inline-Collection/test_pack.py 1.0.42.mcpack output.mcpack
```
