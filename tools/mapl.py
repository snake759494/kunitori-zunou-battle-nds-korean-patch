# 지도 바탕의 지방 이름(한자)을 지우고 같은 자리·같은 농도의 한글로 다시 그림
import sys; sys.path.insert(0,'work')
import numpy as np, cv2
from PIL import Image,ImageDraw,ImageFont
from imgdump import pal
MW={671:1080,673:800,675:840,677:560,679:560,681:560,683:680,685:656,687:544,689:400,691:448,693:472,695:488,697:1000,699:568}
L={}
for l in open('work/tr/maplabel.txt',encoding='utf-8'):
    p=l.strip().split('|'); L[int(p[0])]=[(q.split()[0],tuple(map(int,q.split()[1:]))) for q in p[1:]]
def glyph(ls,z,stag):
    Q=4; f=ImageFont.truetype('SeoulHangangEB.ttf',int(z*Q)); W=[f.getlength(t)/Q for t in ls]; sh=z*0.36 if stag else 0
    w=int(max(W)+2*sh)+3; h=int(z*0.98*len(ls))+2; im=Image.new('L',(w*Q,h*Q)); D=ImageDraw.Draw(im); b=f.getbbox('가나'); y=0
    for i,t in enumerate(ls):
        x=(w-W[i])/2+((-sh if i==0 else sh) if stag else 0); D.text((x*Q,y*Q-b[1]+(z*0.98*Q-(b[3]-b[1]))/2),t,255,font=f); y+=z*0.98
    return np.asarray(im.resize((w,h),Image.BOX)).astype(float)/255
def place(s,box,bad,other):
    """box 안(조금 벗어나도 됨)에서 길·바다를 피해 가장 큰 자리를 찾음"""
    x0,y0,x1,y1=box; H,W=bad.shape; w,h=x1-x0,y1-y0; best=None; n=len(s); k=n//2+n%2
    bi=bad.astype(np.float32); oi=other.astype(np.float32)
    for ls,st in (([s],0),([s[:k],s[k:]],n==2),(list(s),0)):
        if n>3 and len(ls)==n: continue
        a=max(map(len,ls))+(0.72 if st else 0); z0=min(32,min(w*1.08/(a*0.9),h*1.05/(len(ls)*0.98)))
        for q in (1,.9,.8,.7,.6):
            z=max(11,round(z0*q)); m=glyph(ls,z,st); mh,mw=m.shape
            if mh>H or mw>W: continue
            mm=cv2.dilate((m>.2).astype(np.uint8),np.ones((3,3),np.uint8)).astype(np.float32); A=mm.sum()
            c=cv2.matchTemplate(bi,mm,cv2.TM_CCORR)/A*9+cv2.matchTemplate(oi,mm,cv2.TM_CCORR)/A*1.2
            yy,xx=np.mgrid[0:c.shape[0],0:c.shape[1]]; d=np.hypot(xx+mw/2-(x0+x1)/2,yy+mh/2-(y0+y1)/2); c=c+d/28-z/15
            i=int(c.argmin()); v=c.flat[i]
            if best is None or v<best[0]: best=(v,m,i%c.shape[1],i//c.shape[1])
            if z==11: break
    _,m,x,y=best; M=np.zeros((H,W)); M[y:y+m.shape[0],x:x+m.shape[1]]=m; return M
def one(b,palb,i,seed=1):
    W=MW[i]; z=np.frombuffer(b,np.uint8).reshape(-1,W).copy(); P=np.asarray(pal(palb)).reshape(4,256,3).astype(float); rgb=P[0][z]; F=P.transpose(1,0,2).reshape(256,12)
    rng=np.random.default_rng(seed); occ=np.zeros(z.shape,bool)
    for s,(x0,y0,x1,y1) in L[i]:
        g=18; X0,Y0,X1,Y1=max(0,x0-g),max(0,y0-g),min(W,x1+g),min(z.shape[0],y1+g)
        a=rgb[Y0:Y1,X0:X1].copy(); hh,ww=a.shape[:2]; bx=np.zeros((hh,ww),bool); bx[y0-Y0:y1-Y0,x0-X0:x1-X0]=1
        r,gg,bl=a[...,0],a[...,1],a[...,2]; lum=a.mean(2)
        road=(lum>185)&(r>gg)&(gg>bl); dark=lum<78; sea=(bl>gg-2)&(r<gg)&(r<bl)
        keep=cv2.dilate((road|dark|sea).astype(np.uint8),np.ones((5,5),np.uint8))>0
        # 땅 색(분홍/초록)별로 바탕 밝기를 어림
        pink=r>gg; sm=cv2.GaussianBlur(a,(0,0),0.8).mean(2); bg=np.zeros((hh,ww))
        lg=np.log(np.maximum(sm,1))
        for m in (pink,~pink):
            m2=m&~keep
            if m2.sum()<20: continue
            v=np.where(m2,sm,0).astype(np.float32); q=np.zeros((hh,ww),np.float32); R=11
            pad=np.pad(np.where(m2,sm,np.nan),R,constant_values=np.nan)
            w_=np.lib.stride_tricks.sliding_window_view(pad,(2*R+1,2*R+1))[:, :, ::2, ::2].reshape(hh,ww,-1)
            with np.errstate(all='ignore'):
                import warnings; warnings.simplefilter('ignore'); q=np.nanpercentile(w_,72,axis=2)
            bg[m]=np.nan_to_num(q)[m]
        t=(sm<bg*0.945)&~keep&bx
        n,lab,st,_=cv2.connectedComponentsWithStats(t.astype(np.uint8),connectivity=8)
        for k in range(1,n):
            if st[k][4]<10: t[lab==k]=0
        ratio=np.median((sm/np.maximum(bg,1))[t]) if t.any() else .84
        er=cv2.dilate(t.astype(np.uint8),np.ones((3,3),np.uint8)); er=(er>0)&bx&~(road|dark|sea)
        f=cv2.inpaint(a.astype(np.uint8),er.astype(np.uint8)*255,3,cv2.INPAINT_TELEA).astype(float)
        lo=cv2.GaussianBlur(a,(0,0),2); no=(a-lo)[~er&~keep]; 
        if len(no): f[er]+=np.clip(no[rng.integers(0,len(no),er.sum())],-9,9)*0.8
        pk=pink[y0-Y0:y1-Y0,x0-X0:x1-X0]; kp=keep[y0-Y0:y1-Y0,x0-X0:x1-X0]; mj=pk[~kp].mean()>.5 if (~kp).any() else True
        M=place(s,(x0-X0,y0-Y0,x1-X0,y1-Y0),keep|occ[Y0:Y1,X0:X1],(pink!=mj)&~keep); occ[Y0:Y1,X0:X1]|=cv2.dilate((M>.2).astype(np.uint8),np.ones((3,3),np.uint8))>0; M[cv2.dilate((road|dark).astype(np.uint8),np.ones((3,3),np.uint8))>0]*=0; M[sea]=0
        k=min(.80,max(.68,ratio*0.93)); new=f*(1-M[...,None]*(1-k))
        ch=er|(M>0.06)
        # 네 팔레트 모두에서 어울리도록: 그 주변에서 실제 쓰인 색 가운데 가장 가까운 것
        used=np.unique(z[Y0:Y1,X0:X1]); C=P[0][used]; px=new[ch]; d=((px[:,None]-C[None])**2).sum(2); sub=z[Y0:Y1,X0:X1]; sub[ch]=used[d.argmin(1)]
        rgb=P[0][z]
    return z.tobytes()
def _w(a): return one(*a)
def apply(res):
    import hashlib,pickle,os
    from concurrent.futures import ProcessPoolExecutor
    c='work/mapl.cache'; D=pickle.load(open(c,'rb')) if os.path.exists(c) else {}; code=open('work/mapl.py','rb').read(); N={}
    K={i:hashlib.md5(code+repr(L[i]).encode()+bytes(res[i])).hexdigest() for i in MW}; T=[i for i in MW if K[i] not in D]
    if T:
        with ProcessPoolExecutor(4) as ex: D.update(zip([K[i] for i in T],ex.map(_w,[(bytes(res[i]),bytes(res[i-1]),i) for i in T])))
    for i in MW: N[K[i]]=res[i]=D[K[i]]
    pickle.dump(N,open(c,'wb'))
if __name__=='__main__':
    exec(open('work/tbl.py',encoding='utf-8').read())
    for i in map(int,sys.argv[1:]):
        o=one(bytes(res[i]),bytes(res[i-1]),i); q=np.asarray(pal(bytes(res[i-1]))).reshape(4,256,3).astype(np.uint8); Image.fromarray(q[0][np.frombuffer(o,np.uint8).reshape(-1,MW[i])]).save(f'work/N{i}.png')
