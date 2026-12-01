# VoidPE Chat Diagnostic (temporary)

**Not a fix.** Diagnostic copy of 1.0.42 that adds three yellow debug labels beneath HUD chat rows; only the manifest and `ui/hud_screen.json` differ. The rest (including scoreboard, open-chat UI, fonts, and images) is byte-for-byte identical. The config and plugin do not change. Pack version is 1.0.43; the same UUID means it replaces the old pack.

Ask a test player with OWNER prefix (U+E301) to send a short test message after restarting the client. Capture the HUD (not the open-chat screen). The visible `DBG` indicates the diagnostic control itself was created; `RAW=...` checks whether the source text is available and contains OWNER, and `RANK=... OK=... POS=...` attempts to read the ruler properties. The debug label accesses existing bindings only; no personal text is intentionally copied. Missing labels can indicate another binding/scope/rendering failure, not necessarily the absence of a prefix. Screenshot may still contain normal chat text, so test on a private server.

This pack renders debug labels for each HUD message and may overlap other lines. It does not fix the missing badge; never use on production. Preserve the old pack, remove this diagnostic after the screenshot, then restore the previous version. It is not tested in Bedrock; marker or data may fail to appear, which is also relevant diagnostic information.

Build: `python3 VoidPE-Chat-Binding-Diagnostic/build.py /path/to/1.0.42.mcpack /path/to/debug.mcpack`.
