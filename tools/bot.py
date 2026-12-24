"""사용: bot.py 초 이름 스테이지... — 스테이지마다 새 화면을 모아 work/bot_이름_스테이지.png"""
import sys,time; sys.path.insert(0,'work')
from emu import *
import numpy as np
LIM=int(sys.argv[1]); TAG=sys.argv[2]
SC=[(0,18),(18,30),(30,42),(42,51)]
opn(glob.glob('*Korean).nds')[0]); run(10); m=emu.memory
def small(im): return np.asarray(im.convert('L').resize((64,96)),float)
for N in map(int,sys.argv[3:]):
    s=[i for i,(a,b) in enumerate(SC) if a<=N<b][0]; k=N-SC[s][0]
    emu.savestate.load_file(f'work/sel{s}.dst'); run(5)
    for _ in range(k//6): touch(230,113,8,60)
    touch(128,32+22*(k%6),8,40); ims=[grab()]; touch(125,178,8,200); seen=[small(ims[0])]; T0=time.time(); i=0; mapn=0; end=0
    def flush(): sheet(ims,f'work/bot_{TAG}_{N}.png',8)
    while time.time()-T0<LIM and len(ims)<112:
        i+=1; im=grab(); q=small(im)
        if q.mean()>=6 and min(np.abs(q-p).mean() for p in seen[-60:])>4.0: ims.append(im); seen.append(q)
        if 0x2200000<m.unsigned.read_long(0x2135ac8)<0x2400000: mapn+=1
        if mapn>0 and i>70: exec(open('work/win.py',encoding='utf-8').read(),{'emu':emu})
        g=np.asarray(im)[192:]
        dlg=lambda x,y: g[y,x,1]>120 and int(g[y,x,1])-int(g[y,x,0])>30 and int(g[y,x,1])-int(g[y,x,2])>20   # 초록 '예' 단추
        yes=[(x,y) for y in range(60,150,4) for x in range(76,118,6) if dlg(x,y)]
        beige=(np.abs(g[40:150,20:236].astype(int)-[232,232,200]).sum(2)<40).mean()
        if len(yes)>8 and beige>.1: x,y=yes[len(yes)//2]; touch(x,y,6,30)
        elif i%4==1: touch(240,175,5,30)
        elif i%12==7: touch(127,178,5,30)
        else: press('A',4,22)
        if i%6==0:   # 스테이지를 마치고 선택 화면으로 돌아왔는지
            if i>90 and np.abs(q[:20]-seen[0][:20]).mean()<3: break
        if i%40==0: emu.savestate.save_file(f'work/bot_{TAG}.dst')
    flush(); print(N,len(ims),i,int(time.time()-T0),flush=True)
