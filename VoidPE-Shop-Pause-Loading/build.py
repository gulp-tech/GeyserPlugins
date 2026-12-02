#!/usr/bin/env python3
"""Build the 1.0.63 test pack from 1.0.62 and the user-provided Spark pack."""
import io,json,sys,zipfile
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parent
base=Path(sys.argv[1]); source=Path(sys.argv[2]); out=root/'Geyser/packs/VoidPE-Shop-UI-1.0.63.mcpack'
with zipfile.ZipFile(base) as z: files={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
with zipfile.ZipFile(source) as z:
    name=next(n for n in z.namelist() if n.endswith('/textures/gui/arrow_back.png'))
    raw=z.read(name)
files['textures/items/voidpe_shop/back.png']=raw
im=Image.open(io.BytesIO(raw)).convert('RGBA').transpose(Image.Transpose.FLIP_LEFT_RIGHT)
b=io.BytesIO(); im.save(b,format='PNG');files['textures/items/voidpe_shop/forward.png']=b.getvalue()
atlas=json.loads(files['textures/item_texture.json']);atlas['texture_data'].update({'voidpe_shop_back':{'textures':'textures/items/voidpe_shop/back'},'voidpe_shop_forward':{'textures':'textures/items/voidpe_shop/forward'}})
files['textures/item_texture.json']=json.dumps(atlas,ensure_ascii=False,indent=2).encode()
manifest=json.loads(files['manifest.json']);manifest['header']['name']='VoidPE Shop and UI Test';manifest['header']['description']='Shop arrows, pause links and loading logo — test';manifest['header']['version']=[1,0,63]
for m in manifest['modules']:m['version']=[1,0,63]
files['manifest.json']=json.dumps(manifest,ensure_ascii=False,indent=2).encode()
# Insert only our own overlay; leave the vanilla pause menu intact.
def label(text,offset,color,scale=1):
    return {'type':'label','text':text,'localize':False,'color':color,'shadow':True,'font_scale_factor':scale,'anchor_from':'top_middle','anchor_to':'top_middle','offset':offset}
pause={'namespace':'pause','pause_screen_content':{'modifications':[{'array_name':'controls','operation':'insert_back','value':[{'voidpe_links':{'type':'panel','size':[280,34],'anchor_from':'bottom_middle','anchor_to':'bottom_middle','offset':[0,-3],'layer':10,'controls':[
 {'background':{'type':'image','texture':'textures/ui/Black','size':['100%','100%'],'alpha':0.75}},
 {'site_title':label('САЙТ',[-75,3],[0.24,0.89,0.62])},
 {'site_url':label('voidepe.millida.trade',[-75,18],[1,1,1],0.82)},
 {'telegram_title':label('TELEGRAM',[75,3],[0.24,0.89,0.62])},
 {'telegram_url':label('t.me/voidpe_bedrock',[75,18],[1,1,1],0.82)}]}}]}]}}
# Specific to the world-loading screen. Hide the inherited title control, keeping
# the progress panel, buttons and background unchanged.
progress={'namespace':'progress','world_convert_modal_progress_screen_content/title_panel_content':{'ignored':True},'world_convert_modal_progress_screen_content':{'modifications':[{'array_name':'controls','operation':'insert_back','value':[{'voidpe_loading_logo':{'type':'image','texture':'textures/ui/voidpe_scoreboard_logo','size':[200,56],'anchor_from':'top_middle','anchor_to':'top_middle','offset':[0,'10%'],'layer':-2}}]}]}}
for n,obj in [('ui/pause_screen.json',pause),('ui/progress_screen.json',progress)]: files[n]=json.dumps(obj,ensure_ascii=False,indent=2).encode()
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
    for n,data in files.items(): z.writestr(n,data)
print(out)
