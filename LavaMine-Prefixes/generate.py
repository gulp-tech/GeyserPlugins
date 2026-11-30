#!/usr/bin/env python3
"""Build text-prefix commands and preview; does not connect to a server."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# ID, label, legacy color, prefix priority. Rank precedence is deliberately
# separate from the LuckPerms group weights shown in the original screenshot.
GROUPS = [
 ('owner','OWNER','4',1000),('zam.owner','ЗАМ.ОУНЕРА','c',990),
 ('gl.admin','ГЛ.АДМИН','c',980),('developer','ТЕХ.АДМИН','6',970),('admin','АДМИН','c',960),
 ('curator.sostava','КУР.СОСТАВА','d',950),('curator.media','КУР.МЕДИА','d',940),
 ('ct.moderator','СТ.МОДЕР','5',930),('media-special','МЕДИА','5',920),
 ('moderator','МОДЕРАТОР','5',910),('helper','ХЕЛПЕР','a',900),
 ('builder','БИЛДЕР','2',890),('ml.helper','МЛ.ХЕЛПЕР','a',880),
 ('ghost','GHOST','7',870),('tt','TIKTOK','d',860),('yt','YOUTUBE','c',850),
 ('rocket','ROCKET','6',840),('magister','MAGISTER','5',830),('moon','MOON','b',820),
 ('neo','NEO','a',810),('paladin','PALADIN','e',800),('guardian','GUARDIAN','3',790),
 ('meteor','METEOR','6',780),('star','STAR','e',770),('default','ИГРОК','7',1)
]
COLORS={'4':'#aa0000','c':'#ff5555','6':'#ffaa00','d':'#ff55ff','5':'#aa00aa','a':'#55ff55','2':'#00aa00','7':'#aaaaaa','b':'#55ffff','e':'#ffff55','3':'#00aaaa'}
root=Path(__file__).resolve().parent
assert len(GROUPS)==len({x[0] for x in GROUPS})==25
assert len({x[3] for x in GROUPS})==25
(root/'commands-console.txt').write_text(''.join(f'lp group {group} meta setprefix {priority} &8[&{color}&l{label}&8]&r{{SPACE}}\n' for group,label,color,priority in GROUPS),encoding='utf-8')
image=Image.new('RGB',(1200,1050),'#101622'); d=ImageDraw.Draw(image)
font_path='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
regular=ImageFont.truetype(font_path,20);bold=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',19);title=ImageFont.truetype(font_path,28)
d.text((34,20),'LavaMine — текстовые префиксы LuckPerms',font=title,fill='#ffffff')
d.text((34,63),'Предпросмотр цветов. Это не скриншот Minecraft.',font=regular,fill='#9fb2c9')
for i,(group,label,color,priority) in enumerate(GROUPS):
 col=i//13;row=i%13;x=30+col*590;y=106+row*68
 d.rounded_rectangle((x,y,x+560,y+56),radius=8,fill='#1c2534')
 d.text((x+12,y+16),group,font=regular,fill='#b5c3d2')
 d.text((x+268,y+17),'[',font=bold,fill='#555555')
 d.text((x+280,y+17),label,font=bold,fill=COLORS[color])
 length=d.textlength(label,font=bold); d.text((x+280+length,y+17),']',font=bold,fill='#555555')
image.save(root/'prefix-preview.png')
