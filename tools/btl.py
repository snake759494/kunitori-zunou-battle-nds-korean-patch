"""전투 화면 글자: 특기 이름 31장(13번 묶음), 공격/방어/전력/석고/금/방어도(604번, 512폭 4비트)"""
import sys,struct; sys.path.insert(0,'work')
import numpy as np, cv2
from PIL import Image,ImageFont,ImageDraw
from gl import dec,enc_
SK='삼단사격 결속 차륜진 기사 예측 가게무샤 동귀어진 복병 창방벽 공성계 수공 저격 개문 함정 치료 호로쿠 화공 일야성 혼란 후위 대포 단기돌격 연계 위장 축성 교섭술 분투 일갈 의용병 징수 도발'.split()
def bits(t,fn,sz,adv=None):
    F=ImageFont.truetype(fn,sz); w=int(F.getlength(t)) if adv is None else adv*len(t); im=Image.new('1',(w+8,sz*2),0); D=ImageDraw.Draw(im); D.fontmode='1'
    if adv is None: D.text((4,2),t,font=F,fill=1)
    else:
        for k,c in enumerate(t): D.text((4+k*adv,2),c,font=F,fill=1)
    a=np.array(im); ys,xs=np.where(a); return a[ys.min():ys.max()+1,xs.min():xs.max()+1]
def big(t,w,h,fn='SeoulHangangEB.ttf'):
    """w×h 안에 꼭 맞는 굵은 글자(4배로 그려 줄임)"""
    F=ImageFont.truetype(fn,96); b=F.getbbox(t); im=Image.new('L',(b[2]-b[0],b[3]-b[1]),0); ImageDraw.Draw(im).text((-b[0],-b[1]),t,font=F,fill=255)
    return np.array(im.resize((w,h),Image.LANCZOS))>118
def paste(z,box,m,rows,ow,wipe=0,out=1):
    x0,y0,x1,y1=box; H,W=y1-y0,x1-x0; h,w=m.shape; assert h+2*ow<=H and w<W,(box,m.shape)
    s=z[y0:y1,x0:x1]; s[:]=wipe; a=np.zeros((H,W),np.uint8); y=(H-h)//2; x=(W-w)//2; a[y:y+h,x:x+w]=m
    r=ow; yy,xx=np.mgrid[-r:r+1,-r:r+1]; k=((yy**2+xx**2)<=r*r+(1 if r>1 else 1)).astype(np.uint8); o=cv2.dilate(a,k)>0
    s[o]=out; idx=np.interp(np.arange(h),np.linspace(0,h-1,len(rows)),np.arange(len(rows))).round().astype(int)
    for j in range(h): s[y+j][a[y+j]>0]=rows[idx[j]]
def link_put(b,new):
    n,u,z=struct.unpack_from('<3I',b,4); b=bytearray(b)
    for i,x in new.items():
        o,s=struct.unpack_from('<2I',b,16+8*i); assert len(x)==s; b[o*u:o*u+s]=x
    return bytes(b)
def apply(res):
    from link import unlink
    new={}
    for i,t in enumerate(SK,1):
        m=bits(t,'work/Galmuri11-Bold.ttf',12)
        if m.shape[1]>47: raise ValueError(t)
        z=np.zeros((16,48),np.uint8); paste(z,(0,0,48,16),m,[15,15,15,15,14,15,15,14,14],1); new[i]=z.tobytes()
    res[13]=link_put(res[13],new)
    z=dec(res[604],4,512,'L'); R=[4,4,4,4,3,3,2,2,3,3,4]; B=[7,7,7,7,6,6,5,5,6,6,7]; G=[8,8,7,7,6,6,5,5,4]; g11='work/Galmuri11.ttf'
    for a,b,c,d in ((207,156,256,206),(264,83,300,121),(256,128,282,143),(256,144,299,160),(256,160,296,176)): z[b:d,a:c]=0
    paste(z,(208,157,254,180),big('공격',39,18),R,2); paste(z,(209,181,255,204),big('방어',39,18),B,2)
    paste(z,(264,84,298,100),big('공격',30,13),R,1); paste(z,(265,102,299,118),big('방어',30,13),B,1)
    paste(z,(256,129,281,142),bits('전력',g11,12),[15,15,15,14,14,13,13,13,12],1); paste(z,(256,146,282,159),bits('석고',g11,12),G,1)
    paste(z,(285,145,298,158),bits('금',g11,12),[15,15,15,14,14,14,13,13],1); paste(z,(256,161,294,175),bits('방어도',g11,12),G,1)
    res[604]=enc_(z,res[604],4,'L'); return z
if __name__=='__main__':
    exec(open('work/tbl.py',encoding='utf-8').read())
    from imgdump import pal
    old=dec(res[604],4,512,'L'); q=list(res); z=apply(q); s=unlink(q[13]); P=pal(s[0]); PP=pal(res[634]); print(PP.tolist())
    T=Image.new('RGB',(1560,1010))
    for i in range(1,32): T.paste(Image.fromarray(P[np.frombuffer(s[i],np.uint8).reshape(16,48)].astype(np.uint8)).resize((192,64),0),((i-1)%8*195,(i-1)//8*68))
    for k,a in enumerate((old,z)): T.paste(Image.fromarray(PP[a[80:178+30,204:304]].astype(np.uint8)).resize((700,896),0).crop((0,0,700,730)),(k*720,280))
    T.save('work/c0.png')
