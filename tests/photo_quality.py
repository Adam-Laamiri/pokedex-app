from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image,ImageDraw,ImageFilter
import base64,io,json,sys
root=Path(__file__).resolve().parents[1]/'www/js'; photo_dir=Path(sys.argv[1])
geometry=(root/'geometry.js').read_text().replace('export ','');vision=(root/'vision.js').read_text();quality=vision[vision.index('export function quality'):].replace('export ','');quality=quality[:quality.index('\n')] if '\n' in quality else quality
# define helpers for quality, actual code
helpers=vision[vision.index('export function crop'):vision.index('function region')].replace('export ','')+vision[vision.index('function canvasOf'):vision.index('// Aligned')]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page();page.set_content('<html></html>');page.evaluate(geometry+'\n'+helpers+'\n'+quality+';window.q={detectCard,rectify,quality};')
 def data(im):
  buf=io.BytesIO();im.save(buf,format='PNG');return 'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()
 def calc(im):return page.evaluate('''async u=>{let i=new Image();i.src=u;await i.decode();let d=q.detectCard(i);if(!d)return null;let f=q.rectify(i,d);let pixels=Math.min(...d.points.map((p,j)=>Math.hypot(p.x-d.points[(j+1)%4].x,p.y-d.points[(j+1)%4].y)));return {geometry:d.score,pixels,...q.quality(f)}}''',data(im))
 im=Image.new('RGB',(800,1000),'#1c2430');d=ImageDraw.Draw(im);d.rounded_rectangle((183,155,617,762),radius=12,fill='#dedbd0');d.rectangle((200,205,600,490),fill='#9ab3a4');d.ellipse((300,255,490,430),fill='#af684a');d.text((220,177),'TAUROS 130 HP',fill='black');d.text((220,530),'Raging Horns',fill='black');d.text((220,730),'077/103',fill='black');print('fixture',calc(im))
 for f in sorted(photo_dir.glob('IMG_*.webp'))+list(photo_dir.glob('0517*.jpg')):
  im=Image.open(f).convert('RGB');print(f.name,calc(im),'blur',calc(im.filter(ImageFilter.GaussianBlur(radius=5))))
 b.close()
