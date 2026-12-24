import sys; sys.path.insert(0,'work')
exec(open('work/tbl.py',encoding='utf-8').read())
import numpy as np
from PIL import Image,ImageDraw
from imgdump import pal
def isp(i): return len(res[i]) in (32,512,256) and i not in(705,)
def rend(i,bpp,W=256):
    a=np.frombuffer(res[i],np.uint8)
    if bpp==4: a=np.stack([a&15,a>>4],1).reshape(-1)
    n=len(a)//64*64; a=a[:n]
    if n//64<W//8: W=n//64*8
    h=n//(W*8)*8; a=a[:W*h]
    lin=a.reshape(h,W); t=a.reshape(h//8,W//8,8,8).transpose(0,2,1,3).reshape(h,W)
    f=lambda z:(np.diff(z.astype(int),axis=0)!=0).mean()+(np.diff(z.astype(int),axis=1)!=0).mean()
    return (lin,'L') if f(lin)<f(t) else (t,'T')
def pick(i):
    for d in range(1,4):
        for j in (i-d,i+d):
            if 0<=j<len(res) and isp(j): return j
if __name__=='__main__':
    lo,hi=int(sys.argv[1]),int(sys.argv[2]); ims=[]
    for i in range(lo,hi):
        if isp(i) or len(res[i])<768 or res[i][:4] in(b'RECN',b'RLCN',b'RGCN',b'LINK') or i in(1,2,17,18,481) or 80<=i<185: continue
        j=pick(i)
        if j is None: continue
        P=pal(res[j]); b=8 if len(P)>16 else 4
        z,k=rend(i,b); 
        if z.max()>=len(P): P=np.vstack([P,np.zeros((256-len(P),3),np.uint8)])
        ims.append((f'{i} p{j} {b}{k}',Image.fromarray(P[z])))
    C=6; x=y=0; rowh=0; pos=[]
    for n,m in ims:
        if x+260>C*260: x=0; y+=rowh; rowh=0
        pos.append((x,y)); rowh=max(rowh,min(m.height,256)+12); x+=260
    S=Image.new('RGB',(C*260,y+rowh),(90,0,90)); D=ImageDraw.Draw(S)
    for (n,m),(x,y) in zip(ims,pos): S.paste(m.crop((0,0,m.width,256)) if m.height>256 else m,(x,y+11)); D.text((x,y),n,fill=(255,255,0))
    S.save(f'work/v{lo}.png'); print(lo,S.size,len(ims))
