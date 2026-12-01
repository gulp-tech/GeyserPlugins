# New TT and YT badge trial — 1.0.58

New user-selected TikTok and YouTube icons, no text, with UI sizes restored to 42x11 like other ranks in chat, HUD and scoreboard. New artwork is cropped, background-processed and resized to match the pack; font glyphs are regenerated in their previous 48x12 size. All other graphics, font tiles and UI properties are preserved from 1.0.57. Do not stack with old pack: same UUID. Keep a backup.

This does not resolve unverified HUD binding, dynamic clan positioning or all rank spacings. In particular TT/YT spacing may change again as their glyphs return to full size, while PLAYER 1.0.57 spacing is unverified. No Bedrock runtime test was performed. Config and LuckPerms are unchanged. Build with Pillow: `python3 build.py 1.0.57.mcpack out.mcpack`, then `python3 test_pack.py 1.0.57.mcpack out.mcpack`; structural checks only.
