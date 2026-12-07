"""Synthetic isolated glyph classifier. No card images are used for training.
Requires Python, torch, Pillow, numpy, opencv-python; pass a folder of fonts as argument.
Fonts are not included in the exported model or archive.
"""
import sys,glob,json,random
from pathlib import Path
import numpy as np, cv2, torch
from PIL import Image,ImageDraw,ImageFont
from torch import nn
random.seed(42); np.random.seed(42); torch.manual_seed(42);torch.set_num_threads(3)
base=sys.argv[1] if len(sys.argv)>1 else '/usr/share/fonts/truetype'
fonts=[p for p in glob.glob(base+'/**/*',recursive=True) if p.lower().endswith(('.ttf','.otf')) and any(x in Path(p).name for x in ('DejaVuSans','LiberationSans','Lato','NotoSans-','NotoSerif-'))];random.shuffle(fonts);fonts=fonts[:65]; assert len(fonts)>15
trainfonts,testfonts=fonts[:-10],fonts[-10:]
def normalize(a):
 ys,xs=np.where(a>40)
 if not len(xs):return np.zeros((28,20),np.float32)
 a=a[ys.min():ys.max()+1,xs.min():xs.max()+1];h,w=a.shape;s=min(16/w,24/h);w2=max(1,round(w*s));h2=max(1,round(h*s));a=cv2.resize(a,(w2,h2),interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_LINEAR);out=np.zeros((28,20),np.float32);y=(28-h2)//2;x=(20-w2)//2;out[y:y+h2,x:x+w2]=a/255.;return out

def data(fonts,n):
 X=[];Y=[]
 for i in range(n):
  k=i%12;ch='0123456789/'[k] if k<11 else random.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ+*●◆%&()#');font=ImageFont.truetype(random.choice(fonts),random.randint(30,57));im=Image.new('L',(90,90));ImageDraw.Draw(im).text((45,45),ch,font=font,fill=255,anchor='mm');a=np.array(im);m=cv2.getRotationMatrix2D((45,45),random.uniform(-12,12),random.uniform(.9,1.10));m[0,1]+=random.uniform(-.12,.12);a=cv2.warpAffine(a,m,(90,90));mode=random.randrange(5)
  if mode==1:a=cv2.erode(a,np.ones((2,2),np.uint8))
  elif mode==2:a=cv2.dilate(a,np.ones((2,2),np.uint8))
  size=random.randint(20,65);a=cv2.resize(a,(size,size),interpolation=cv2.INTER_AREA);a=cv2.GaussianBlur(a,(3,3),random.uniform(.2,.8));a=(a>random.randint(70,170)).astype(np.uint8)*255;X.append(normalize(a).flatten());Y.append(k)
 return torch.tensor(np.asarray(X)),torch.tensor(Y)
X,Y=data(trainfonts,10800);V,W=data(testfonts,1800);model=nn.Sequential(nn.Linear(560,96),nn.ReLU(),nn.Linear(96,48),nn.ReLU(),nn.Linear(48,12));opt=torch.optim.AdamW(model.parameters(),lr=.002);loss=nn.CrossEntropyLoss()
for epoch in range(16):
 for ids in torch.randperm(len(Y)).split(256):
  opt.zero_grad();l=loss(model(X[ids]),Y[ids]);l.backward();opt.step()
 with torch.no_grad():acc=(model(V).argmax(1)==W).float().mean().item()
 print(epoch+1,round(acc,4),flush=True)
weights=[]
for m in model:
 if isinstance(m,nn.Linear):weights.append({'in':m.in_features,'out':m.out_features,'w':[[round(float(v),5) for v in row] for row in m.weight.detach().numpy()],'b':[round(float(v),5) for v in m.bias.detach().numpy()]})
out=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).resolve().parents[1]/'www/assets/digit-model-v10.json';out.write_text(json.dumps({'version':1,'classes':'0123456789/?','testAccuracy':acc,'trainingSamples':len(Y),'testSamples':len(W),'layers':weights},separators=(',',':')))
