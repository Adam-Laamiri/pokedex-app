"""Train a tiny field-localization CNN on synthetic, non-Pokémon card layouts.
Outputs weights for dependency-free JS inference. Real labelled photos are required before relying on it.
"""
import argparse,json,random,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import torch
from torch import nn
W,H=64,88
BASE=Path(__file__).resolve().parents[1]
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
try: fonts={i:ImageFont.truetype(FONT,i) for i in [9,11,13,16,19,23,26]}
except OSError: fonts={i:ImageFont.load_default() for i in [9,11,13,16,19,23,26]}

def sample(r):
    w,h=256,352
    palette=[(235,211,119),(181,215,214),(217,171,166),(173,190,224),(222,223,220),(69,74,90)]
    bg=r.choice(palette);ink=(28,29,33) if sum(bg)>350 else (235,235,235)
    im=Image.new('RGB',(w,h),bg);d=ImageDraw.Draw(im)
    d.rounded_rectangle((4,4,w-5,h-5),radius=10,outline=r.choice([(42,45,48),(240,231,173),(151,154,158)]),width=4)
    y=r.randint(9,43); head=(r.randint(9,18),y,w-r.randint(8,18),y+r.randint(22,31))
    if r.random()<.6:d.text((head[0],max(3,y-9)),'BASIC',font=fonts[9],fill=ink)
    d.text((head[0]+2,y+2),r.choice(['Flarefin','Moonjaw','Leafling','Voltwing','Pebblemoth','AQUA EX','Spirit V','Cloud Drake']),font=fonts[r.choice([16,19,23])],fill=ink)
    d.text((w-r.randint(67,78),y+5),r.choice(['HP 70','120 HP','HP 330','40 HP']),font=fonts[16],fill=ink)
    ay=head[3]+r.randint(3,10);ab=r.randint(163,221);d.rectangle((12,ay,w-12,ab),fill=tuple(r.randint(45,180) for _ in range(3)))
    for _ in range(20):
        x=r.randrange(15,w-20);yy=r.randrange(ay,max(ay+1,ab-5));rr=r.randint(5,48);d.ellipse((x-rr,yy-rr,x+rr,yy+rr),fill=tuple(r.randint(45,220) for _ in range(3)))
    # Repaint top/footer to prevent synthetic artwork bleeding across labels.
    d.rectangle((6,6,w-6,head[3]),fill=bg);d.text((head[0]+2,y+2),r.choice(['Flarefin','Moonjaw','Leafling','Voltwing','AQUA EX','Spirit V','Cloud Drake']),font=fonts[r.choice([16,19,23])],fill=ink);d.text((w-74,y+5),r.choice(['HP 70','120 HP','HP 330','40 HP']),font=fonts[16],fill=ink)
    for yy in range(ab+9,300,23):
        d.text((16,yy),r.choice(['Energy strike','Wing attack','Evolve','Shield power','Draw two cards']),font=fonts[r.choice([11,13,16])],fill=ink);d.text((215,yy),str(r.choice([20,30,50,100])),font=fonts[11],fill=ink)
    fy=r.randint(294,330);fx=r.choice([r.randint(8,30),r.randint(135,180)]);fw=r.randint(57,69);footer=(fx,fy,min(w-5,fx+fw),min(h-4,fy+17));d.rectangle(footer,fill=bg);d.text((fx+1,fy+1),r.choice(['058/102','123/198','TG05/TG30','4/102','SV01/SV94']),font=fonts[11],fill=ink)
    if r.random()<.5:d.text((12,338),'© 2026 SAMPLE CARD',font=fonts[9],fill=ink)
    if r.random()<.6:im=im.filter(ImageFilter.GaussianBlur(r.uniform(.1,1.5)))
    a=np.asarray(im.convert('L').resize((W,H),Image.Resampling.BILINEAR),dtype=np.float32)/255
    a=np.clip(a*r.uniform(.65,1.25)+r.uniform(-.12,.12)+np.random.default_rng(r.randrange(2**32)).normal(0,r.uniform(0,.035),(H,W)),0,1).astype('float32')
    target=np.array([head[0]/w,head[1]/h,head[2]/w,head[3]/h,footer[0]/w,footer[1]/h,footer[2]/w,footer[3]/h],dtype=np.float32)
    return a[None],target

class Model(nn.Module):
    def __init__(self):
        super().__init__();self.c1=nn.Conv2d(1,8,3,stride=2,padding=1);self.c2=nn.Conv2d(8,12,3,stride=2,padding=1);self.c3=nn.Conv2d(12,12,3,stride=2,padding=1);self.fc=nn.Linear(12*11*8,3)
    def forward(self,x):
        x=torch.relu(self.c1(x));x=torch.relu(self.c2(x));x=torch.relu(self.c3(x));return torch.sigmoid(self.fc(x.flatten(1)))

def make(n,seed):
    r=random.Random(seed);a,b=zip(*(sample(r) for _ in range(n)));return torch.from_numpy(np.stack(a)),torch.from_numpy(np.stack(b))
def iou(pred,target):
    p=pred.reshape(-1,2,4);t=target.reshape(-1,2,4);lo=torch.maximum(p[...,:2],t[...,:2]);hi=torch.minimum(p[...,2:],t[...,2:]);inter=(hi-lo).clamp(min=0).prod(-1);pa=(p[...,2:]-p[...,:2]).clamp(min=0).prod(-1);ta=(t[...,2:]-t[...,:2]).clamp(min=0).prod(-1);return (inter/(pa+ta-inter+1e-8)).mean(0).tolist()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--train',type=int,default=1400);ap.add_argument('--test',type=int,default=300);ap.add_argument('--epochs',type=int,default=18);args=ap.parse_args();torch.manual_seed(73);torch.set_num_threads(3)
    x,y=make(args.train,73);tx,ty=make(args.test,171);m=Model();o=torch.optim.Adam(m.parameters(),lr=.002);loss=nn.BCELoss();
    def target(b):return torch.stack([(b[:,1]-.02)/.11,(b[:,5]-.82)/.13,(b[:,4]>.4).float()],dim=1).clamp(0,1)
    def boxes(p):
        hy=.02+.11*p[:,0];fy=.82+.13*p[:,1];left=(p[:,2]>.5).float();fx=.025+.48*left;return torch.stack([hy*0+.025,hy,hy*0+.975,hy+.09,fx,fy,(fx+.36).clamp(max=.99),fy+.055],dim=1)
    for epoch in range(args.epochs):
        for ids in torch.randperm(len(x)).split(64):
            o.zero_grad();pred=m(x[ids]);t=target(y[ids]);l=((pred[:,:2]-t[:,:2])**2).mean()*3+loss(pred[:,2],t[:,2]);l.backward();o.step()
    m.eval();
    with torch.no_grad():
        pred=m(tx);p=boxes(pred);score=iou(p,ty);mae=(p-ty).abs().mean().item();baseline=iou(boxes(target(y).mean(0).expand(len(ty),3)),ty);side_acc=((pred[:,2]>.5)==(target(ty)[:,2]>.5)).float().mean().item()
    weights={k:v.detach().numpy().reshape(-1).round(6).tolist() for k,v in m.state_dict().items()};metrics={'dataset':'synthetic only, not real card photographs','train_count':args.train,'held_out_count':args.test,'epochs':args.epochs,'mean_absolute_normalized_coordinate_error':round(mae,4),'header_iou':round(score[0],4),'collector_iou':round(score[1],4),'footer_side_accuracy':round(side_acc,4),'mean_box_baseline_header_iou':round(baseline[0],4),'mean_box_baseline_collector_iou':round(baseline[1],4)}
    (BASE/'www/assets/layout-model.json').write_text(json.dumps({'version':2,'width':W,'height':H,'weights':weights,'metrics':metrics},separators=(',',':')));(BASE/'tools/layout-evaluation.json').write_text(json.dumps(metrics,indent=2));print(json.dumps(metrics,indent=2))
if __name__=='__main__':main()
