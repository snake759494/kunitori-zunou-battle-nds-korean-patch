"""low.py 출력 시트들… : 아래 화면만, 대사·창이 있는 것만 모음"""
import sys; from PIL import Image; import numpy as np
T=[]
for n in sys.argv[2:]:
    im=Image.open(f'work/bot_{n}.png').convert('RGB'); last=None
    for r in range(im.height//388):
        for c in range(8):
            t=im.crop((c*260,r*388+192,c*260+256,r*388+384)); a=np.asarray(t).astype(int)
            if (abs(a-[255,0,255]).sum(2)<9).mean()>.9 or a.mean()<40: continue
            b=((a.min(2)>190)&((a.max(2)-a.min(2))<60)).mean(1)
            if (b>.5).sum()<18: continue       # 밝은 글상자
            k=a[:,:,:].astype(float)
            if last is not None and np.abs(k-last).mean()<2.5: continue
            last=k; T.append(t)
C=8; S=Image.new('RGB',(C*260,(len(T)+C-1)//C*196),(60,0,60))
for i,t in enumerate(T): S.paste(t,(i%C*260,i//C*196))
S.save(f'work/{sys.argv[1]}.png'); print(len(T),S.size)
