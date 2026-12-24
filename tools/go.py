"""사용: go.py ROM|k IN OUT PNG "명령;명령" — t x,y / d x1,y1,x2,y2 / k KEY / w N / s(캡처)"""
import sys; sys.path.insert(0,'work')
from emu import *
rom,i,o,png,cmd=sys.argv[1:6]
opn('work/endtest.nds' if rom=='e' else glob.glob('*Korean).nds' if rom=='k' else '*Japan).nds')[0])
run(10)
if i!='-': emu.savestate.load_file(f'work/{i}.dst'); run(5)
import time; T0=time.time()
ims=[]
for c in cmd.split(';'):
    if time.time()-T0>280: print('시간초과',c); break
    c=c.strip(); 
    if not c: continue
    a=c[1:].strip()
    if c[0]=='t': x,y=map(int,a.split(',')); touch(x,y,8,40)
    elif c[0]=='d':
        x,y,X,Y=map(int,a.split(','))
        for j in range(25):
            emu.input.touch_set_pos(x+(X-x)*min(j,18)//18,y+(Y-y)*min(j,18)//18); run(2)
        emu.input.touch_release(); run(40)
    elif c[0]=='k': press(a,6,30)
    elif c[0]=='w': run(int(a))
    elif c[0]=='p': exec(open('work/unlock.py',encoding='utf-8').read())
    elif c[0]=='o': exec(open('work/win.py',encoding='utf-8').read(),{'emu':emu})
    elif c[0]=='i':
        touch(128,30,8,0)
        for _ in range(120): emu.memory.write_long(0x21409c4,int(a)); run(1)
    elif c[0]=='m': 
        b,v=a.split(','); emu.memory.write_byte(0x21409c8+int(b,16),int(v,16))
    elif c[0]=='f': emu.memory.write_short(0x21409c8+0x2f4,99)
    elif c[0]=='s': ims.append(grab())
    elif c[0]=='r':
        n,k=a.split(',')
        for _ in range(int(n)): press(k,6,40); ims.append(grab())
if not ims: ims=[grab()]
if png!='-': sheet(ims,f'work/{png}.png',min(6,len(ims)))
if o!='-': emu.savestate.save_file(f'work/{o}.dst')
