"""그림 속 글자 한글화"""
import sys,os; sys.path.insert(0,'work')
import numpy as np, cv2, struct
from PIL import Image,ImageFont,ImageDraw
from scipy import ndimage as N
from gl import dec,enc_,SP,pal
from cells import ncer,ncgr
FN={'M':'SeoulHangangEB.ttf','B':'SeoulHangangB.ttf','N':'NanumSquareNeo-dEb.ttf','H':'NanumSquareNeo-eHv.ttf'}
_f={}
def font(k,s):
    if (k,s) not in _f: _f[k,s]=ImageFont.truetype(FN[k],s)
    return _f[k,s]
Q=4
def glyphs(text,w,h,ow,fk='M',skew=0,sq=.72,gap=0):
    """(채움, 테두리) 알파. 상자 w×h 안에 테두리까지 들어가는 가장 큰 크기"""
    lines=text.split('\n'); n=len(lines); lh=(h-gap*(n-1))/n; o=int(round(ow*Q)); best=None
    lo,hi=5*Q,80*Q
    def rend(s):
        F=font(fk,s); r=[]
        for l in lines:
            b=F.getbbox('가나다마'+l); bb=F.getbbox(l); r.append((l,bb,b))
        return F,r
    while lo<hi:
        s=(lo+hi+1)//2; F,r=rend(s)
        H=max(b[3]-b[1] for _,b,_ in r)+2*o; W=max(b[2]-b[0] for _,b,_ in r)
        ok=H<=lh*Q and W*sq+2*o+skew*H<=w*Q
        if ok: lo=s
        else: hi=s-1
    F,r=rend(lo); fa=np.zeros((int(h*Q),int(w*Q)),np.uint8); oa=fa.copy(); W0=0
    H=max(b[3]-b[1] for _,b,_ in r)
    top=min(b[1] for _,b,_ in r)
    mw=max(b[2]-b[0] for _,b,_ in r); av=w*Q-2*o-skew*(H+2*o); fx=min(1,av/mw)
    out=[]
    for k,(l,b,_) in enumerate(r):
        gw=b[2]-b[0]; T=Image.new('L',(gw+4,H+4),0); ImageDraw.Draw(T).text((2-b[0],2-top),l,font=F,fill=255)
        T=T.resize((max(1,int((gw+4)*fx)),H+4),Image.LANCZOS)
        if skew:
            e=int(skew*T.height)+1; T=T.transform((T.width+e,T.height),Image.AFFINE,(1,skew,-e,0,1,0),Image.BILINEAR)
        out.append(np.array(T))
    return out,o,lh+gap,H
def layers(text,w,h,ow,align='c',**k):
    out,o,step,H=glyphs(text,w,h,ow,**k); fa=np.zeros((h*Q+8*Q,w*Q+8*Q),np.float32); tot=step*Q*len(out)
    for i,g in enumerate(out):
        y=int(4*Q+(i+.5)*(h*Q/len(out))-g.shape[0]/2); y=(y+Q//2)//Q*Q
        x={'c':(w*Q-g.shape[1])//2,'l':o-2,'r':w*Q-g.shape[1]-o+2}[align]+4*Q; x=max(0,x)
        x1=min(fa.shape[1],x+g.shape[1]); fa[y:y+g.shape[0],x:x1]=np.maximum(fa[y:y+g.shape[0],x:x1],g[:, :x1-x])
    d=np.float32(fa>110)
    if o>0:
        yy,xx=np.mgrid[-o:o+1,-o:o+1]; ker=((yy**2+xx**2)<=o*o+.5).astype(np.uint8); oa=cv2.dilate(d,ker)
    else: oa=d*0
    dn=lambda a:a.reshape(h+8,Q,w+8,Q).mean((1,3))[4:-4,4:-4]
    return np.clip(dn(fa/255.)*1.15,0,1),dn(oa)
def lum(c): return (c@np.array([.3,.59,.11]))
def disk(r): 
    y,x=np.mgrid[-r:r+1,-r:r+1]; return ((y*y+x*x)<=r*r+1).astype(np.uint8)
def nearest(P,ids,col):
    p=P[ids].astype(float); d=((col[...,None,:]-p)**2*np.array([.3,.59,.11])).sum(-1); return np.array(ids)[d.argmin(-1)]
def redraw(z,P,box,text,mode='clr',bg=0,pol=None,ow=1.6,r=2,fill=None,out=None,sh=None,snap=True,ids=None,align='c',tb=None,**k):
    """box 안의 글자를 한글로 바꿔 그림. mode clr=투명 바탕, inp=그림 위 글자, flat=그대로 덧그림"""
    x0,y0,x1,y1=box; P=P.astype(float); s=z[y0:y1,x0:x1]; used=np.unique(z)
    ids=[int(i) for i in (used if ids is None else ids) if i!=bg and i<len(P)]
    if mode=='clr':
        m=s!=bg
        if not m.any(): raise ValueError(('빈 상자',text,box))
        if snap:
            ys,xs=np.where(m); y1=y0+ys.max()+1; x1=x0+xs.max()+1; y0+=ys.min(); x0+=xs.min(); s=z[y0:y1,x0:x1]; m=s!=bg
        C=P[np.minimum(s,len(P)-1)]; L=lum(C); d=N.distance_transform_cdt(np.pad(m,1),'chessboard')[1:-1,1:-1]
        ed=C[(d==1)]; oc=np.median(ed,0) if out is None else np.array(out,float)
        df=np.abs(L-lum(oc))*(d>1); t=np.percentile(df[d>1],92) if (d>1).any() else 0; core=df>=.6*t
    elif mode=='flat':
        core=np.zeros(s.shape,bool); C=P[s]; oc=np.array(out,float)
    elif mode=='btn':
        C=P[s]; L=lum(C); h_,w_=s.shape; l=np.median(C[:,:2],1); rr=np.median(C[:,-2:],1); l=N.median_filter(l,(5,1),mode='nearest'); rr=N.median_filter(rr,(5,1),mode='nearest')
        t=np.linspace(0,1,w_)[None,:,None]; BG=l[:,None]*(1-t)+rr[:,None]*t; dv=L-lum(BG); sg=-1 if pol=='d' else 1
        q=np.percentile(sg*dv,97); core=sg*dv>=.55*q; oc=np.percentile(C.reshape(-1,3),97 if pol=='d' else 5,axis=0) if out is None else np.array(out,float)
        s=nearest(P,ids,BG); 
    elif mode=='dia':
        m=s!=bg; ys,xs=np.where(m); a,b=xs.min(),ys.min(); C=P[s]; L=lum(C); core=(L<=np.percentile(L[m],30))&m; sat=C.max(-1)-C.min(-1)
        w4=[y0,x0]; Wd,Hd=52,28; yy,xx=np.mgrid[0:s.shape[0],0:s.shape[1]]
        ins=lambda dx,dy,e=0:(np.abs(xx-a-dx-26)/(26+e)+np.abs(yy-b-dy-14)/(14+e*.54))<=1
        M0=ins(0,0); M1=ins(0,0,-2.2); tm=cv2.dilate(((L>232)&(sat<30)|(L<70)).astype(np.uint8),disk(1))>0; vis_=M1&~tm&m
        cx=[(x,np.median(C[:,x][vis_[:,x]],0)) for x in range(s.shape[1]) if vis_[:,x].sum()>=2]
        G=np.stack([np.interp(range(s.shape[1]),[x for x,_ in cx],[c[k_] for _,c in cx]) for k_ in range(3)],1); G=N.uniform_filter1d(G,7,axis=0)
        core=(np.abs(L-np.median(L[m&M1]))>0)&(L<130)&M1 if fill is None else core
        shd=C[min(b+30,s.shape[0]-1),a+26]*0+np.array(k.pop('navy',(8,40,104)),float); s=np.full(s.shape,bg,z.dtype); sd=k.pop('sd',(2,3)); 
        s[ins(*sd)]=nearest(P,ids,shd[None])[0]; s[M0]=nearest(P,ids,np.array(k.pop('edge',(24,8,8)),float)[None])[0]; gi=nearest(P,ids,G); s=np.where(M1,gi[None],s); oc=np.array(out or (248,248,248),float)
        tb=(x0+a+2,y0+b+1,x0+a+50,y0+b+28)
    else:
        C=P[np.minimum(s,len(P)-1)]; tr=s==bg; L=lum(C)
        v=L[~tr]; t,_=cv2.threshold(v.astype(np.uint8).reshape(-1,1),0,255,cv2.THRESH_OTSU) if pol in ('d','l') else (0,0)
        if pol=='l': core=(L>t)&~tr
        elif pol=='d': core=(L<=t)&~tr
        elif pol=='b': core=(C[...,2]>C[...,0]+38)&(C[...,2]>C[...,1]+18)&~tr
        elif callable(pol): core=pol(C,L)&~tr
        ms=cv2.dilate(core.astype(np.uint8),disk(r)); ring=(ms>0)&~core&~tr
        q=np.abs(L-L[core].mean()); 
        oc=np.array(out,float) if out is not None else C[ring&(q>=np.percentile(q[ring],60))].mean(0)
        # 넓은 영역으로 메우기
        X0,Y0,X1,Y1=max(0,x0-10),max(0,y0-10),min(z.shape[1],x1+10),min(z.shape[0],y1+10)
        S=z[Y0:Y1,X0:X1]; T=(S==bg); CC=P[np.minimum(S,len(P)-1)].astype(np.uint8); M=np.zeros(S.shape,np.uint8); M[y0-Y0:y1-Y0,x0-X0:x1-X0]=ms
        al=np.where(T,0,255).astype(np.uint8)
        if T.any():
            idx=N.distance_transform_edt(T|(M>0),return_indices=True)[1]; fillc=CC[idx[0],idx[1]]; CC=np.where((T)[...,None],fillc,CC)
            op=((~T)&(M==0)).astype(np.uint8); pd=np.pad(op,12); al2=np.where(M>0,cv2.morphologyEx(pd,cv2.MORPH_CLOSE,disk(9))[12:-12,12:-12]*255,al)
        else: al2=al
        I=cv2.inpaint(CC,M,3,cv2.INPAINT_TELEA).astype(float)
        if k.pop('hf',0):
            A=P[np.minimum(S,len(P)-1)]
            for r_ in range(len(S)):
                g=np.where((M[r_]==0))[0]
                if len(g)>4 and (M[r_]>0).any():
                    A2=np.stack([N.median_filter(A[r_][g][:,c],5) for c in range(3)],1)
                    I[r_]=np.where((M[r_]>0)[:,None],np.stack([np.interp(range(S.shape[1]),g,A2[:,c]) for c in range(3)],1),I[r_])
        if k.pop('opq',0): al2=np.full(al.shape,255,np.uint8)
        nz=nearest(P,ids,I); nz=np.where(al2>=128,nz,bg); S2=np.where(M>0,nz,S); z[Y0:Y1,X0:X1]=S2; s=z[y0:y1,x0:x1]
    k.pop('hf',0); k.pop('opq',0)
    h,w=s.shape
    if fill is None:
        df=np.abs(L-lum(oc)); core=core&(df>=np.median(df[core]))
        rows=[C[i][core[i]].mean(0) if core[i].sum()>=2 else None for i in range(h)]; ok=[i for i in range(h) if rows[i] is not None]
        F=np.stack([np.interp(range(h),ok,[rows[i][c] for i in ok]) for c in range(3)],1); F=N.uniform_filter1d(F,3,axis=0)
    else:
        fl=np.array(fill,float).reshape(-1,3); F=np.stack([np.interp(np.linspace(0,1,h),np.linspace(0,1,len(fl)),fl[:,c]) for c in range(3)],1)
    if mode in('btn','dia'): z[y0:y1,x0:x1]=s
    if mode=='clr': base=np.full(s.shape,bg,z.dtype)
    else: base=s.copy()
    tx0,ty0,tx1,ty1=(0,0,w,h) if tb is None else (tb[0]-x0,tb[1]-y0,tb[2]-x0,tb[3]-y0)
    fa=np.zeros((h,w)); oa=fa.copy(); a,b=layers(text,tx1-tx0-(2 if sh is not None else 0),ty1-ty0-(2 if sh is not None else 0),ow,align,**k)
    fa[ty0:ty0+a.shape[0],tx0:tx0+a.shape[1]]=a; oa[ty0:ty0+a.shape[0],tx0:tx0+a.shape[1]]=b
    T=base==bg; B=P[np.minimum(base,len(P)-1)]
    if sh is not None:
        sa=np.zeros((h,w)); sa[2:,2:]=oa[:-2,:-2]; sm=(sa>=.5); base=np.where(sm,nearest(P,ids,np.array(sh,float)[None]).item(),base); T=base==bg; B=P[np.minimum(base,len(P)-1)]
    B2=np.where(T[...,None],oc,B); oa=np.maximum(oa,fa); col=B2*(1-oa[...,None])+oc*oa[...,None]; col=col*(1-fa[...,None])+F[:,None]*fa[...,None]
    vis=np.where(T,oa>=.45,oa>.08); idx=nearest(P,ids,col); z[y0:y1,x0:x1]=np.where(vis,idx,base)
    return (x0,y0,x1,y1)
SPR=[]; ORIG={}
def S(i,box,t,mode='clr',**k): SPR.append((i,box,t,mode,k))
# --- 전투
for i,o in ((5,0),(3,128)):
    S(i,(0,66+o,74,97+o),'낙성!!',ow=2,skew=.15); S(i,(0,98+o,74,127+o),'격파!!',ow=2,skew=.15); S(i,(86,65+o,128,107+o),'대',ow=2.6)
S(57,(66,6,117,28),'사전종료','inp',pol='d',tb=(66,7,117,27)); S(57,(67,40,118,61),'사전종료','inp',pol='d',tb=(67,41,118,61))
S(213,(0,0,55,32),'전송','inp',pol='d',ow=2,r=3); S(213,(0,33,55,64),'전송','inp',pol='d',ow=2,r=3)
for i,t in ((219,'진군'),(221,'명령'),(225,'패배'),(231,'승리')): S(i,(0,0,128,64),t,ow=2,skew=.12,sh='auto')
S(227,(80,0,128,16),'턴',ow=2,skew=.15,tb='c22'); S(227,(0,16,24,40),'남',ow=2); S(227,(0,40,24,63),'은',ow=2)
S(235,(49,114,78,126),'스킵','inp',pol=lambda C,L:L>=L.max()-4,ow=1,r=1,fk='N')
S(237,(8,109,37,125),'성안','inp',pol='l',ow=1)
for x in (0,57): S(314,(x,32,x+55,64),'뒤로','inp',pol='d',ow=2,r=3); S(314,(x,64,x+55,97),'결정','inp',pol='d',ow=2,r=3)
S(402,(0,0,128,40),'경험치 상승!',ow=2,skew=.15); S(404,(0,0,128,40),'명성 획득!',ow=2,skew=.15); S(406,(0,0,128,31),'레벨 업!',ow=2,skew=.15)
S(436,(16,41,37,61),'완','inp',pol='d',ow=0,r=1)
# --- 공통 단추
for x in (43,87):
    S(19,(x,3,x+36,20),'아니요','inp',pol='d',pp=27,ow=1.5); S(19,(x,27,x+36,45),'예','inp',pol='d',pp=30,ow=1.5)
for x in (19,75):
    S(19,(x,72,x+48,93),'뒤로','inp',pol='d',pp=27,r=3,ow=2); S(19,(x,104,x+48,125),'결정','inp',pol='d',pp=30,r=3,ow=2)
for x,t in ((59,'자동'),(108,'자동'),(155,'해산'),(204,'해산')): S(64,(x,39,x+34,61),t,'inp',pol='d',r=3,ow=2)
# --- 평정
for y in (0,57):
    S(196,(2,y+1,54,y+27),'전력',ow=2); S(196,(2,y+28,54,y+55),'증강',ow=2); S(196,(66,y+1,100,y+27),'성',ow=2,tb='c30'); S(196,(57,y+28,110,y+55),'증강',ow=2); S(196,(113,y+14,166,y+43),'동맹',ow=2)
S(196,(6,124,48,148),'확정','inp',pol='d',r=2,ow=1.5); S(196,(62,124,104,148),'확정','inp',pol='l',r=2,ow=1.5,out=(120,160,180))
S(196,(115,125,162,147),'다음 성','inp',pol='d',ow=1.5); S(196,(172,125,219,147),'다음 성','inp',pol='l',ow=1.5,out=(120,160,180))
for b,t in (((144,152,191,168),'소지금'),((192,152,219,168),'전력'),((226,152,254,168),'석고'),((177,169,191,185),'금'),((226,169,254,185),'동맹'),((226,185,254,201),'만 석')): S(196,b,t,ow=1.2)
S(233,(0,0,127,66),'진군',ow=3,skew=.1,sq=.9); S(233,(0,66,142,134),'명령',ow=3,skew=.1,sq=.9)
# --- 모드 선택
for i,a,b,ax,bx in ((276,'시나리오','전란',(26,125),(66,128)),(278,'대규모 맵','각 지방 맵',(7,154),(17,164))):
    for y,g in ((0,0),(64,1)):
        FL=dict(ow=2,out=(8,8,8),fill=[(232,232,232),(200,200,200),(160,160,160)] if not g else [(200,232,104),(152,200,40),(112,160,8)]); S(i,(ax[0],y+4,ax[1],y+30),a,'flat',**FL); S(i,(bx[0],y+36,bx[1],y+62),b,'flat',**FL)
    S(i,(168,0,224,32),'뒤로','inp',pol='d',ow=2,r=3); S(i,(168,32,224,64),'뒤로','inp',pol='d',ow=2,r=3)
W1=[('도호쿠',0,39),('주부',40,80),('간토',80,119),('긴키',120,160),('규슈',160,200)]
for y in (1,25):
    for t,a,b in W1: S(280,(a,y,b,y+23),t,ow=2)
S(280,(200,1,240,27),'주고쿠',ow=2); S(280,(200,27,240,48),'시코쿠',ow=2); S(280,(208,49,248,73),'주고쿠',ow=2); S(280,(208,73,248,97),'시코쿠',ow=2)
for y in (49,74):
    for t,a,b in (('전국',0,39),('대전',40,80),('동일본',81,142),('서일본',145,206)): S(280,(a,y,b,y+23),t,ow=2)
S(280,(0,98,39,121),'쟁패',ow=2); S(280,(40,98,80,121),'쟁패',ow=2)
for y in (122,146):
    for t,a,b in (('일반',0,40),('랜덤',42,120),('도전',121,201),('역사',201,240)): S(280,(a,y,b,y+24),t,ow=2)
S(280,(1,170,63,194),'간편',ow=2); S(280,(65,170,128,194),'간편',ow=2); S(280,(143,170,240,194),'규칙 설정',ow=2); S(280,(143,194,256,217),'각 지방 맵',ow=2); S(280,(143,218,256,241),'대규모 맵',ow=2)
for b,t in (((4,194,57,209),'승리 조건'),((73,194,102,209),'만 석'),((4,210,69,225),'제한 턴'),((71,210,105,225),'턴'),((4,226,57,242),'제한 시간'),((78,226,95,242),'초')): S(280,b,t,ow=1)
S(280,(104,194,143,216),'배치',ow=2); S(280,(104,220,143,242),'제한',ow=2)
# --- Wi-Fi
for dx,x in ((0,156),(1,213)):
    S(320,(x,7+dx,x+38,29+dx),'시작','inp',pol='d',r=3,ow=2); S(320,(x,71+dx,x+38,93+dx),'삭제','inp',pol='d',r=3,ow=2)
    S(320,(x,102,x+40,127),'게임\n만들기','inp',pol='d',r=2,ow=1.5); S(320,(x,134,x+40,159),'게임\n참가','inp',pol='d',r=2,ow=1.5)
    X=x-5; S(320,(X,167+dx,X+42,190+dx),'계속','inp',pol='d',r=3,ow=2); S(320,(X-4,199+dx,X+46,221+dx),'대전종료','inp',pol='d',r=2,ow=1.5); S(320,(X,231+dx,X+42,254),'전적','inp',pol='d',r=3,ow=2)
S(320,(94,103,136,125),'중지','inp',pol='d',r=3,ow=2); S(320,(95,136,137,158),'중지','inp',pol='d',r=3,ow=2)
S(320,(0,162,101,186),'자유 대전',ow=2); S(320,(0,187,101,209),'자유 대전',ow=2); S(320,(0,209,105,234),'랭킹',ow=2); S(320,(0,234,107,256),'랭킹',ow=2)
for i,x,y in ((320,3,97),(320,3,114),(408,99,1),(408,99,17)): S(i,(x,y,x+54,y+14),'라이벌 등록','inp',pol='l',ow=1,r=2,fk='N',out=(16,16,16))
for b,t in (((0,2,104,24),'Wi-Fi 대전'),((106,2,210,24),'Wi-Fi 대전'),((0,25,140,48),'친구 코드'),((146,25,250,48),'Wi-Fi 설정'),((0,50,141,73),'친구 코드'),((146,50,250,73),'Wi-Fi 설정'),((0,73,170,97),'친구 코드 확인'),((0,98,171,121),'친구 코드 확인'),((0,121,111,145),'친구 등록'),((112,121,226,145),'친구 등록'),((38,145,170,168),'친구 목록'),((40,170,172,193),'친구 목록'),((28,194,164,217),'친구와 대전'),((30,218,165,242),'친구와 대전')): S(322,b,t,ow=2)
S(388,(1,229,31,247),'명성','inp',pol='l',ow=1.5,out=(30,30,40))
S(397,(4,1,38,20),'확인','inp',pol='d',ow=1.5); S(397,(49,2,83,21),'확인','inp',pol='d',ow=1.5); S(397,(91,1,127,20),'중지','inp',pol='d',ow=1.5); S(397,(93,27,128,46),'중지','inp',pol='d',ow=1.5)
S(397,(150,8,192,29),'확인','inp',pol='d',ow=2,r=3); S(397,(208,9,250,30),'확인','inp',pol='d',ow=2,r=3); S(397,(155,40,195,60),'연동','inp',pol='d',ow=2,r=3); S(397,(212,40,252,60),'연동','inp',pol='d',ow=2,r=3)
S(408,(7,40,49,60),'확인','inp',pol='d',ow=2,r=3); S(408,(64,41,106,61),'확인','inp',pol='d',ow=2,r=3); S(408,(119,40,161,60),'전적','inp',pol='d',ow=2,r=3); S(408,(176,41,218,61),'전적','inp',pol='d',ow=2,r=3)
# --- 시나리오
for x,t in ((0,'결정'),(57,'결정'),(112,'뒤로'),(168,'뒤로')): S(419,(x,0,x+55,32),t,'inp',pol='d',ow=2,r=3)
for y in (31,81):
    for a,b,t in ((0,96,'오다 노부나가'),(96,192,'다케다 신겐')): S(419,(a,y,b,y+25),t,ow=2,sq=.6)
    for a,b,t in ((0,96,'우에스기 겐신'),(96,192,'다테 마사무네')): S(419,(a,y+25,b,y+48),t,ow=2,sq=.6)
for y in (0,64):
    for k,t in enumerate(('노부나가','신겐','겐신','모토나리','우지야스','마사무네','요시히사','모토치카')): S(448,(k*24+1,y,k*24+22,y+63),'\n'.join(t),ow=1.8,snap=False)
S(490,(5,40,75,63),'게임','inp',pol='b',ow=2,r=3); S(490,(87,34,157,64),'플레이어\n정보','inp',pol='b',ow=1.6,r=2); S(490,(180,51,240,69),'무장 사전','inp',pol='b',ow=1.6,r=2)
S(490,(14,99,67,117),'환경 설정','inp',pol='b',ow=1.6,r=2); S(490,(83,109,153,131),'혼자서','inp',pol='b',ow=2,r=3); S(490,(109,127,157,145),'놀기','inp',pol='b',ow=2,r=3); S(490,(160,105,229,128),'다 함께','inp',pol='b',ow=2,r=3); S(490,(188,125,235,143),'놀기','inp',pol='b',ow=2,r=3); S(490,(145,183,198,201),'무장 획득','inp',pol='b',ow=1.6,r=2)
S(490,(0,216,134,240),'무선 대전',ow=2); S(490,(137,200,223,225),'전란 전적',ow=2); S(490,(137,225,224,251),'전란 전적',ow=2)
for b,t in (((0,0,131,24),'즐겨찾기 편집'),((0,25,132,49),'즐겨찾기 편집'),((0,49,152,72),'다운로드 대전'),((0,73,153,97),'다운로드 대전'),((0,97,136,122),'무선 대전')): S(492,b,t,ow=2)
S(223,(0,0,72,24),'승리 조건',ow=2,skew=.12); S(229,(0,0,104,32),'공략 개시',ow=2,skew=.12)
SP[492]=(491,8,256,'L'); SP[223]=(222,8,72,'L'); SP[229]=(228,8,104,'L'); SP[3]=(4,8,256,'L')
def green(C,L): return ((L>105)&((C[...,1]>C[...,2]+30)|(np.abs(C[...,0]-C[...,2])<30)))
def specks(z,bg,orig):
    L,n=N.label(z!=bg,np.ones((3,3)))
    for q,sl in enumerate(N.find_objects(L)):
        h,w=sl[0].stop-sl[0].start,sl[1].stop-sl[1].start
        if min(h,w)<=3 and (L[sl]==q+1).sum()<130: a=z[sl]; a[L[sl]==q+1]=bg
def brush(z,P):
    '''276·278 붓자국 복원'''
    ref=dec(run_sprites.res[276],8,256,'L'); r0=ref[0:32,3:166].copy(); r1=ref[32:64,3:166][:,::-1].copy()
    def tm(r): C=P0[r]; L=lum(C); c=((L>120)&(np.abs(C[...,0]-C[...,2])<26)).astype(np.uint8); return c
    P0=pal(run_sprites.res[275]).astype(float)
    m0=np.zeros(r0.shape,bool); m0[:,24:122]=True; m1=np.zeros(r0.shape,bool); m1[:,44:94]=True
    A0=(r0!=0); A1=(r1!=0); best=min(((A0[4:-4,120:]^np.roll(A1,d,0)[4:-4,120:]).sum()+(A0[4:-4,:24]^np.roll(A1,d,0)[4:-4,:24]).sum(),d) for d in range(-4,5))[1]
    r1=np.roll(r1,best,0); q=np.where(m0&~m1,r1,r0); hole=m0&m1; C=P0[q].astype(np.uint8); al=(q!=0)
    for x in range(44,94): # 가운데는 양쪽을 섞어 메움
        t=(x-44)/50; src=43-(x-44)%14 if t<.5 else 94+(93-x)%14; q[:,x]=q[:,src]
    out={}
    a=q; b=np.roll(q,-best,0)[:,::-1]
    return a,b
STY={}
def fringe(z,i,box):
    own=np.zeros(z.shape,bool)
    for j,b,*_ in SPR:
        if j==i: own[b[1]:b[3],b[0]:b[2]]=True
    if i==280: own[241:]=True; own[118:156,240:]=True
    if i==320: own[:160]=True; own[:,107:]=True
    if i==419: own[:31]=True; own[:,192:]=True
    if i==448: own[:,190:]=True
    x0,y0,x1,y1=box; y0=max(0,y0-3); x0=max(0,x0-3); a=z[y0:y1+3,x0:x1+3]; a[~own[y0:y1+3,x0:x1+3]]=0
def run_sprites(res,warn,only=None):
    run_sprites.res=ORIG if ORIG else res
    Z={}
    for i,box,t,mode,k in SPR:
        if only and i not in only: continue
        k=dict(k); p,b,W,ly=SP[i]
        if i not in Z:
            Z[i]=dec(res[i],b,W,ly)
            if i in(276,278):
                a_,b_=brush(Z[i],None); O=Z[i]; 
                Cn=pal(res[p]).astype(float); src=pal(res[275]).astype(float); ids_=[int(v) for v in np.unique(O) if v]
                STY[i]=[int(v) for v in np.unique(O) if v]
                for y,q in ((0,a_),(32,b_),(64,a_),(96,b_)): Z[i][y:y+32,3:166]=np.where(q==0,0,nearest(Cn,ids_,src[q]))
        P=pal(res[k.pop('pp',p)]); z=Z[i]
        if len(P)<256: P=np.vstack([P,np.zeros((256-len(P),3),np.uint8)])
        bg=int(z[-1,-1]) if i in(219,221,225,231,402,404,406,233,223,229) else 0
        if i==233: bg=int(z[200,200])
        if k.get('pol')=='t': k['pol']=green
        if k.get('sh')=='auto': k['sh']={219:(48,112,128),221:(48,112,128),225:(0,72,96),231:(160,80,40)}[i]
        tb=k.pop('tb',None)
        if isinstance(tb,str): # 가운데 좁은 폭
            w=int(tb[1:]); c=(box[0]+box[2])//2; s=z[box[1]:box[3],box[0]:box[2]]; ys,_=np.where(s!=bg); k['tb']=(c-w//2,box[1]+ys.min(),c+w//2,box[1]+ys.max()+1); k['snap']=False
        elif tb: k['tb']=tb
        if (i in(57,64,320,397,408) or i==19 or (i==196 and mode=='inp')) and mode=='inp' and '라이벌' not in t: mode='btn'
        if t in('전송',) or (i in(314,276,278,419) and mode=='inp'): mode='dia'
        ids=range(1,16) if b==4 else (STY.get(i) if mode=='flat' else None)
        try:
            redraw(z,P,box,t,mode,bg=bg,ids=ids,**k)
            if mode=='clr' and i in(280,322,448,419,320): fringe(z,i,box)
        except Exception as e: warn.append(('그림',i,t,repr(e)))
    for i,z in Z.items():
        if i in(280,322,448,419,5,3,320): specks(z,0,None)
    for i,z in Z.items(): res[i]=enc_(z,res[i],SP[i][1],SP[i][3])
    return Z

# ---------------------------------------------------------------- 배경 그림
BLIN={66:65,68:67,410:409,438:437,380:379,384:383,386:385}
BG=[]
def B(i,box,t,kind,**k): BG.append((i,box,t,kind,k))
KIND={'t':dict(pol='l',r=3,ow=2,out=(8,8,8)),            # 흰 글자·검은 테두리
      'b':dict(pol='b',r=3,ow=1.8),                       # 남색 글자·흰 테두리
      'c':dict(pol='l',r=2,ow=1.2,out=(24,40,40))}        # 크림색 글자
for i,b,t in ((60,(4,1,82,22),'무장 사전'),(72,(4,3,81,26),'군단 편성'),(74,(4,3,136,26),'즐겨찾기 편집'),(381,(2,3,78,26),'전란 전적'),(259,(4,1,74,24),'지배 칸'),(273,(4,3,170,26),'다운로드 플레이'),
  (301,(4,3,99,27),'모드 선택',),(305,(4,3,44,27),'전란'),(309,(4,3,82,28),'다이묘 선택'),(479,(4,3,82,28),'다이묘 선택'),(399,(4,3,81,26),'무장 획득'),(416,(4,3,46,27),'전적'),(433,(4,3,118,27),'시나리오 선택'),
  (439,(4,3,117,26),'스테이지 선택'),(441,(4,3,117,26),'스테이지 선택'),(443,(4,3,117,26),'스테이지 선택'),(445,(4,3,117,26),'스테이지 선택')): B(i,b,t,'t',align='l',opq=i==301,hf=i in(60,72,74,381,259,273,416))
B(438,(158,4,197,21),'난이도','t',r=2,ow=1.5)
for b,t in (((4,37,38,55),'전력'),((87,37,121,55),'지행'),((4,55,38,73),'특기'),((4,72,38,90),'비책')): B(60,b,t,'b')
for i in (72,74): B(i,(10,28,47,49),'비책','b'); B(i,(10,82,47,103),'특기','b')
B(381,(99,38,157,56),'대전 통산','b'); B(381,(83,84,169,103),'최근 10전 성적','b')
for i,y in ((381,57),(332,64)): B(i,(107,y,124,y+16),'전','c'); B(i,(159,y,176,y+16),'승','c')
for k,(a,b) in enumerate(((7,36),(54,94),(107,142),(157,192),(211,246))): B(381,(a,103,b,119),('직전','2전 전','3전 전','4전 전','5전 전')[k],'c')
for k,(a,b) in enumerate(((4,38),(56,91),(107,142),(158,193),(208,250))): B(381,(a,144,b,161),'%d전 전'%(k+6),'c')
B(66,(149,148,209,166),'지행 합계','b',r=2,skew=.15); B(68,(1,148,61,166),'지행 합계','b',r=2,skew=.15)
for i in list(range(241,258,2))+[309,479]: B(i,(3,68,48,88),'목표','c',skew=.15,out=(0,72,88),r=3)
B(259,(80,25,113,42),'석고','b'); B(259,(178,25,197,42),'금','b'); B(259,(147,25,173,40),'만 석','c',out=(120,72,8))
for i in range(261,268,2): B(i,(67,3,123,21),'승리 조건','c',skew=.15,out=(0,112,128),r=3)
B(307,(4,5,152,28),'선택 가능한 다이묘 가문','b',align='l')
B(332,(75,44,180,63),'플레이어 데이터','b')
for a,b,t in ((28,58,'무위'),(113,145,'관위'),(200,230,'역직')): B(332,(a,84,b,103),t,'b')
B(332,(63,126,194,145),'온라인 친구','b')
B(380,(80,3,178,23),'종속시킨 횟수','b'); B(380,(87,43,171,63),'종속된 횟수','b'); B(380,(94,83,165,103),'주력 세력','b'); B(380,(115,123,146,143),'계급','b')
B(380,(137,23,153,40),'회','c'); B(380,(137,63,153,80),'회','c')
B(384,(2,3,37,24),'명성','c',ow=1); B(384,(2,121,42,138),'획득 수','c',ow=1)
for x in (62,142,222): B(384,(x,136,x+16,152),'명','c',ow=1)
for a,t,u in ((78,'전력','특기'),(154,'지행','비책')): B(386,(a,25,a+34,42),t,'b'); B(386,(a,41,a+34,58),u,'b')
B(410,(3,68,17,140),'항\n목\n별\n점\n수','c',out=(24,40,72)); B(410,(34,151,82,168),'턴 수','c',out=(24,40,72))
for k,t in enumerate(('다이묘','성','석고','격파','패주','멸망','평가')): B(416,(0,64+18*k,28,82+18*k),t,'c',out=(24,40,72))
def run_bg(res,warn,only=None):
    Z={}
    for i,box,t,kind,k in BG:
        if only and i not in only: continue
        if i not in Z:
            b=res[i]; ng=b[:4]==b'RGCN'
            if ng: *_,body=ncgr(b); P=pal(res[i+1][0x28:]); ly='T'; off=0x18+struct.unpack_from('<HHIIIII',b,0x18)[-1]
            else: body=b; ly='L' if i in BLIN else 'T'; P=pal(res[BLIN.get(i,i+1)]); off=0
            if len(P)<256: P=np.vstack([P,np.zeros((256-len(P),3),np.uint8)])
            Z[i]=[dec(body,8,128 if i==315 else 256,ly).copy(),P,ly,off,body]
        z,P,*_=Z[i]; kk=dict(KIND[kind]); kk.update(k)
        if i in(332,380,381,410,416) or t=='목표': kk['hf']=1
        try: redraw(z,P,box,t,'inp',bg=0 if i==301 else -1,**kk)
        except Exception as e: warn.append(('배경',i,t,repr(e)))
    for i,(z,P,ly,off,body) in Z.items():
        n=enc_(z,body,8,ly); res[i]=res[i][:off]+bytes(n)+res[i][off+len(n):]
    return Z
for y,t in ((32,'Wi-Fi 대전'),(64,'랭킹'),(96,'친구 코드')): B(325,(4,y+3,140,y+32),t,'t',align='l',tb=(8,y+8,138,y+30),hf=1)
B(315,(3,4,84,32),'환경 설정','t',align='l',hf=1,tb=(5,8,82,30))
from celled import Cells
GP=np.repeat((np.arange(256)[:,None]*17)%256,3,1).astype(np.uint8)
def cells(res,warn):
    def do(e,L):
        C=Cells(res[e],res[e+1],res[e+2])
        for c,t,mode,box,k in L:
            z,P=C.get(c); h,w=z.shape
            try: redraw(z,P,box or (0,0,w,h),t,mode,bg=0,ids=range(1,16),**k); C.put(c,z)
            except Exception as x: warn.append(('셀',e,c,t,repr(x)))
        res[e+1]=C.bytes(res[e+1]); return C
    a=dict(pol='l',ow=1.8,r=2,out=(16,24,32),fill=[(240,240,240),(192,184,184)],align='l',opq=1)
    r=[do(209,[(14,'평정','inp',(4,5,46,25),a),(15,'전력 증강','inp',(5,5,82,25),a)])]
    r.append(do(238,[(27+i,t,'clr',None,dict(ow=2,skew=.1)) for i,t in enumerate('봄여름'[:1])]+[(28,'여름','clr',None,dict(ow=1.5)),(29,'가을','clr',None,dict(ow=1.5)),(30,'겨울','clr',None,dict(ow=1.5))]+[(c,t,'clr',None,dict(ow=1)) for c,t in ((79,'성'),(80,'만'),(81,'성'),(82,'만'))]))
    r.append(do(327,[(i,t,'clr',None,dict(ow=2)) for i,t in enumerate('역사 랜덤 대전 규슈 주부 주고쿠·시코쿠 동일본 도호쿠 서일본 긴키 간토 일반 간편 도전 전국 쟁패'.split())]))
    return r
def pk(a): return (a[0::2]|(a[1::2]<<4)).astype(np.uint8).tobytes()
def titles(res,warn):
    T=[l.strip().split('|')[1] for l in open('work/tr/stage.txt',encoding='utf-8') if '|' in l]; assert len(T)==51; T.append('제10장 이야기'); out=[]
    for i,t in enumerate(T):
        z=np.zeros((32,128),np.uint8); z[:]=1; redraw(z,GP,(3,6,125,28),t,'flat',bg=1,out=(40,40,40),fill=[(255,)*3,(200,)*3],ids=range(2,16),ow=1.8,align='l'); z[z==1]=0
        res[80+i if i<51 else 131]=pk(np.concatenate([z[:,k:k+64].reshape(4,8,8,8).transpose(0,2,1,3).reshape(-1) for k in (0,64)])); out.append(z)
        z=np.zeros((24,128),np.uint8); z[:]=1; redraw(z,GP,(1,1,127,23),t,'flat',bg=1,out=(40,40,40),fill=[(255,)*3,(170,)*3],ids=range(2,16),ow=1.8,skew=.18); z[z==1]=0
        tl=lambda q:q.reshape(q.shape[0]//8,8,4,8).transpose(0,2,1,3).reshape(-1)
        res[133+i]=pk(np.concatenate([tl(z[:16,k:k+32]) for k in range(0,128,32)]+[tl(z[16:,k:k+32]) for k in range(0,128,32)])); out.append(z)
    return out
def cap(z,P,x,y,t,fg,ol,center=True):
    f=ImageFont.truetype("work/Galmuri11.ttf",12)
    w=int(f.getlength(t)); m=Image.new('1',(w+4,16),0); ImageDraw.Draw(m).text((2,0),t,font=f,fill=1); m=np.array(m); o=cv2.dilate(m.astype(np.uint8),np.ones((3,3),np.uint8))>0
    if center: x-=(w+4)//2
    ids=[int(v) for v in np.unique(z)]; r=z[y:y+16,x:x+w+4]; o=o[:len(r)]; m=m[:len(r)]; r[o]=nearest(P,ids,np.array(ol,float)[None])[0]; r[m]=nearest(P,ids,np.array(fg,float)[None])[0]
def captions(res):
    out=[]
    for i,x,y,t in ((498,112,6,'쿠니토리 두뇌싸움 노부나가의 야망'),(439,128,174,'오다 노부나가'),(441,128,174,'다케다 신겐'),(443,128,174,'우에스기 겐신'),(445,128,174,'다테 마사무네')):
        z=dec(res[i],8,256,'T').copy(); P=pal(res[i+1]).astype(float); P=np.vstack([P,np.zeros((256-len(P),3))]); cap(z,P,x,y,t,(248,248,248),(8,16,48) if i==498 else (8,8,8)); res[i]=enc_(z,res[i],8,'T'); out.append((z,P.astype(np.uint8)))
    return out
def apply(rom,res,a9,E,warn):
    if not ORIG: ORIG.update(enumerate(list(res)))
    run_sprites(res,warn); run_bg(res,warn); cells(res,warn); titles(res,warn); captions(res)
