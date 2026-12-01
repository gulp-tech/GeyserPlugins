# VoidPE Chat Collection Diagnostic (1.0.44)

**Temporary test; not a finished fix.** User's 1.0.43 screenshot showed `DBG RANK=0 OK=0 POS=-2`, with no `RAW` label. This is consistent with the ruler failing to read original chat text through its `chat_text` parent, but does not prove that is the only issue.

This test changes only HUD UI and manifest from the diagnostic 1.0.43 pack. It replaces the ruler's first binding with a direct `chat_text_grid/#chat_text` collection binding, the mechanism used by the vanilla HUD label. It also displays a separate `COL` line showing the raw collection text, including the message, for diagnosis. The old `DBG/RANK/OK/POS` labels remain. Scoreboard, images, fonts, open-chat UI and ChatEx config remain unchanged.

Do not use on a production server: debug labels can overlap other messages and reveal the content of your test chat. HUD binding, image placement, open-chat history, compatibility with Bedrock 26.65, and performance remain unverified. `RAW` may still be absent because it retains the previous parent-view test. User should send a short OWNER message on a private server and capture the HUD lines showing `DBG`, `RANK`, `OK`, `POS`, and `COL`. Remove this pack after the test.

Static archive checks passed. Direct collection and expression bindings were also exercised against 72 sample messages using a third-party evaluator modified locally to slice UTF-8 bytes; this is not Minecraft, does not prove collection scoping/rendering or performance, and must not be called a client test.

Rebuild from 1.0.43: `python3 VoidPE-Chat-Collection-Diagnostic/build.py diagnostic-1.0.43.mcpack result.mcpack`.
