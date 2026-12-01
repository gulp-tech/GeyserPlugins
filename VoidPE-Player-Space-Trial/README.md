# PLAYER spacing trial 1.0.56

1.0.55 screenshot showed PLAYER badge but a large blank space before the nickname, while YT looked closer. The cause is unknown. This trial reduces the alpha bounding width of the nearly transparent PLAYER U+E319 font bitmap from 48 to 12 pixels, hoping to reduce glyph advance, without changing sprites, UI JSON, other font tiles, or config. Bedrock's glyph advance calculation and alpha threshold are not verified; the spacing might be unchanged, too small, overlap the name, or the badge may disappear. Screenshots are needed in Bedrock 26.65. Does not address unknown spacing problems in other ranks or dynamic clan widths.

Same UUID as earlier packs: replace, do not stack; retain 1.0.55 backup. Config and LuckPerms commands unchanged. Build and test with Pillow using `python3 build.py v1.0.55.mcpack result.mcpack` then `python3 test_pack.py v1.0.55.mcpack result.mcpack`. Tests cover file contents, not Minecraft rendering.
