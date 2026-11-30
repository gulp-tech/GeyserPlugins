#!/usr/bin/env python3
"""Build a small Bedrock font atlas and LuckPerms commands. No server access."""
from pathlib import Path
from io import BytesIO
import json, zipfile
from PIL import Image, ImageDraw, ImageFont

# Names, labels, approximate theme colour, prefix priority, prompt colour in RU.
GROUPS=[
 ('owner','OWNER','#aa3333',1000,'красный'),('zam.owner','ЗАМ.ОУНЕРА','#c34545',990,'красный'),
 ('gl.admin','ГЛ.АДМИН','#bd3939',980,'красный'),('developer','ТЕХ.АДМИН','#b66a20',970,'оранжевый'),('admin','АДМИН','#c34545',960,'красный'),
 ('curator.sostava','КУР.СОСТАВА','#a83a9d',950,'розовый'),('curator.media','КУР.МЕДИА','#a83a9d',940,'розовый'),
 ('ct.moderator','СТ.МОДЕР','#66369a',930,'фиолетовый'),('media-special','МЕДИА','#66369a',920,'фиолетовый'),('moderator','МОДЕРАТОР','#66369a',910,'фиолетовый'),
 ('helper','ХЕЛПЕР','#308f46',900,'зелёный'),('builder','БИЛДЕР','#258064',890,'бирюзовый'),('ml.helper','МЛ.ХЕЛПЕР','#308f46',880,'зелёный'),
 ('ghost','GHOST','#657783',870,'серый'),('tt','TIKTOK','#a83a9d',860,'розовый'),('yt','YOUTUBE','#bd3939',850,'красный'),
 ('rocket','ROCKET','#b66a20',840,'оранжевый'),('magister','MAGISTER','#66369a',830,'фиолетовый'),('moon','MOON','#278da5',820,'голубой'),
 ('neo','NEO','#308f46',810,'зелёный'),('paladin','PALADIN','#988023',800,'золотой'),('guardian','GUARDIAN','#217d8d',790,'бирюзовый'),
 ('meteor','METEOR','#b66a20',780,'оранжевый'),('star','STAR','#988023',770,'золотой'),('default','ИГРОК','#657783',1,'серый')]

ROOT=Path(__file__).resolve().parent
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
REG='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
CELL=128; W=64; H=16; Y=56
HEADER_UUID='4ed5a94a-9996-4677-9107-520d949ebc34'
MODULE_UUID='f4686986-df6a-409a-b4f4-fb51ca99b49a'

def sprite(label, color):
 # Render at 4x and shrink to exactly 64x16 visible glyph pixels.
 scale=4;w,h=W*scale,H*scale
 image=Image.new('RGBA',(w,h),(0,0,0,0));d=ImageDraw.Draw(image)
 d.rounded_rectangle((1*scale,1*scale,63*scale,15*scale),radius=3*scale,fill='#141a23',outline=color,width=scale)
 font=None
 for size in range(39,20,-1):
  cand=ImageFont.truetype(FONT,size)
  box=d.textbbox((0,0),label,font=cand,stroke_width=1)
  if box[2]-box[0]<=57*scale and box[3]-box[1]<=11*scale:
   font=cand;break
 if font is None:raise ValueError(f'label too long: {label}')
 box=d.textbbox((0,0),label,font=font,stroke_width=1)
 x=(w-(box[2]-box[0]))//2-box[0];y=(h-(box[3]-box[1]))//2-box[1]
 d.text((x,y),label,font=font,fill='#ffffff',stroke_width=1,stroke_fill='#131313')
 return image.resize((W,H),Image.Resampling.LANCZOS)

def main():
 assert len(GROUPS)==25 and len({x[0] for x in GROUPS})==25
 atlas=Image.new('RGBA',(CELL*16,CELL*16),(0,0,0,0)); cmds=[];prompts=[];sprites=[]
 for i,(group,label,color,priority,colorname) in enumerate(GROUPS,1):
  cp=0xE300+i; tile=sprite(label,color);sprites.append(tile)
  atlas.alpha_composite(tile,((i%16)*CELL,(i//16)*CELL+Y))
  cmds.append(f'lp group {group} meta setprefix {priority} &f{chr(cp)}&r{{SPACE}}\n')
  prompts.append(f'{group}: Простая Minecraft-плашка «{label}», {colorname} контур, белый читаемый текст, прозрачный фон, без лишних деталей.\n')
 (ROOT/'commands-console.txt').write_text(''.join(cmds),encoding='utf-8')
 (ROOT/'prompts.txt').write_text(''.join(prompts),encoding='utf-8')
 manifest={'format_version':2,'header':{'name':'LavaMine Prefixes','description':'Simple rank glyphs for Bedrock','uuid':HEADER_UUID,'version':[1,0,0],'min_engine_version':[1,17,0]},'modules':[{'type':'resources','uuid':MODULE_UUID,'version':[1,0,0]}]}
 b=BytesIO();atlas.save(b,'PNG',optimize=True)
 with zipfile.ZipFile(ROOT/'LavaMine-Prefixes.mcpack','w',compression=zipfile.ZIP_DEFLATED) as z:
  z.writestr('manifest.json',json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
  z.writestr('font/glyph_E3.png',b.getvalue())
 # Enlarged approximation only. Doesn't simulate Bedrock rendering.
 preview=Image.new('RGB',(1100,1100),'#101622');d=ImageDraw.Draw(preview)
 d.text((28,22),'LavaMine — простые графические префиксы',font=ImageFont.truetype(REG,27),fill='white')
 d.text((28,59),'Увеличенный предпросмотр текстур; это не экран игры.',font=ImageFont.truetype(REG,18),fill='#a5b4c8')
 font=ImageFont.truetype(REG,17)
 for i,((group,label,_,_,_),img) in enumerate(zip(GROUPS,sprites)):
  col=i//13;row=i%13;x=28+col*542;y=100+row*75
  d.rounded_rectangle((x,y,x+520,y+66),radius=6,fill='#1b2533')
  d.text((x+12,y+22),group,font=font,fill='#b5c3d2')
  preview.paste(img.resize((320,80),Image.Resampling.NEAREST),(x+190,y-7),img.resize((320,80),Image.Resampling.NEAREST))
 preview.save(ROOT/'preview.png')
 print('Built 25 prefixes: U+E301..U+E319')
if __name__=='__main__':main()
