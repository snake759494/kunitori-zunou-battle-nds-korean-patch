"""오프닝 동영상 자막 : 영상은 그대로 두고, 비어 있는 위 화면에 프레임 번호에 맞춰 띄움"""
import struct,os,keystone,numpy as np
from PIL import Image,ImageDraw,ImageFont
B=0x2000000; ADDR=0x212be20; END=0x212c0a4; TILE=4096
def lines():
    r=[]
    for l in open('work/tr/opening.txt',encoding='utf-8'):
        l=l.rstrip('\n')
        if l and l[0].isdigit(): a,b,t=l.split('\t'); r.append((int(a),int(b),t))
    return r
def image(t):
    """256x32 4bpp 타일. 두 줄은 | 로 나눔, 첫 줄이 '*'면 별명+이름"""
    Q=4; im=Image.new('L',(256*Q,32*Q),0); D=ImageDraw.Draw(im); L=t.lstrip('*').split('|'); big=t[0]=='*'
    for i,s in enumerate(L):
        sz=(12,17)[i] if big else 13
        f=ImageFont.truetype('SeoulHangangEB.ttf' if big else 'NanumSquareNeo-cBd.ttf',sz*Q); w=f.getlength(s); b=f.getbbox('가나')
        cy=((6.5,22)[i] if big else (8,24)[i] if len(L)==2 else 16)*Q
        D.text((128*Q-w/2,cy-(b[1]+b[3])/2),s,font=f,fill=255)
    a=np.array(im).reshape(32,Q,256,Q).mean((1,3)); a=np.round(np.clip(a*1.1,0,255)/17).astype(np.uint8)
    p=a.reshape(4,8,32,8).transpose(0,2,1,3).reshape(-1); return (p[0::2]|(p[1::2]<<4)).tobytes()
def patch(a,vx):
    S=lines(); assert len(S)<=60
    tail=bytearray(vx)+bytes(-len(vx)%512); off=len(tail)
    for _,_,t in S: tail+=image(t)
    n=len(S); st=ADDR; tab=ADDR+4+0x20; path=0x210e490
    frames=struct.unpack_from('<I',vx,4)[0]
    data=struct.pack('<HBB',0xff,0,0)+bytes(0x20)
    asm=f'''
hook:
    push {{r4-r8,lr}}
    mov r4, r0
    bl 0x2050178
    ldr r0, [r4,#0x90]
    ldr r1, ={frames}
    cmp r0, r1
    popne {{r4-r8,pc}}
    ldr r5, ={st}
    ldr r6, [r4,#0xa0]
    ldrb r0, [r5,#2]
    cmp r0, #0
    bne ready
    mov r0, #1
    strb r0, [r5,#2]
    mov r0, #0xff
    strb r0, [r5]
    ldr r0, =0x4001008
    ldrh r1, [r0]
    strh r1, [r5,#4]
    ldr r1, =0x604
    strh r1, [r0]
    ldr r0, =0x50005e0
    mov r1, #0
    ldr r3, =0x421
pal:
    mul r2, r1, r3
    mov r2, r2, lsl #1
    orr r2, r2, r3
    mov r7, r1, lsl #1
    strh r2, [r0,r7]
    add r1, r1, #1
    cmp r1, #16
    blt pal
    ldr r0, =0x6203280
    mov r1, #0
    ldr r2, =0xf001
map:
    add r3, r2, r1
    mov r7, r1, lsl #1
    strh r3, [r0,r7]
    add r1, r1, #1
    cmp r1, #128
    blt map
ready:
    ldr r7, ={{TAB}}
    mov r8, #0
find:
    ldrh r0, [r7]
    ldrh r1, [r7,#2]
    cmp r6, r0
    cmphs r1, r6
    bhi found
    add r7, r7, #4
    add r8, r8, #1
    cmp r8, #{n}
    blt find
    mov r8, #0xff
found:
    ldrb r0, [r5]
    cmp r0, r8
    beq done
    strb r8, [r5]
    ldr r0, =0x6204020
    bl clear
    cmp r8, #0xff
    beq done
    mov r0, #{TILE}
    bl 0x200f97c
    movs r7, r0
    beq done
    sub sp, sp, #0x50
    mov r0, sp
    blx 0x20d9eec
    mov r0, sp
    ldr r1, ={path}
    blx 0x20da0c0
    cmp r0, #0
    beq nofile
    ldr r1, ={off}
    add r1, r1, r8, lsl #12
    mov r0, sp
    mov r2, #0
    blx 0x20da1c4
    mov r0, sp
    mov r1, r7
    mov r2, #{TILE}
    blx 0x20da1b8
    mov r0, sp
    blx 0x20da0ec
    ldr r0, =0x6204020
    mov r1, #0
copy:
    ldr r2, [r7,r1]
    str r2, [r0,r1]
    add r1, r1, #4
    cmp r1, #{TILE}
    blt copy
nofile:
    add sp, sp, #0x50
    mov r0, r7
    bl 0x200f9ec
done:
    pop {{r4-r8,pc}}
clear:
    mov r1, #0
    mov r2, #0
clr:
    str r2, [r0,r1]
    add r1, r1, #4
    cmp r1, #{TILE}
    blt clr
    bx lr
close:
    push {{r0,r5,lr}}
    ldr r5, ={st}
    ldrb r0, [r5,#2]
    cmp r0, #0
    beq cend
    mov r0, #0
    strb r0, [r5,#2]
    ldr r0, =0x6204020
    bl clear
    ldr r0, =0x6203280
    mov r1, #0
    mov r2, #0
cmap:
    str r2, [r0,r1]
    add r1, r1, #4
    cmp r1, #256
    blt cmap
    ldr r0, =0x4001008
    ldrh r1, [r5,#4]
    strh r1, [r0]
cend:
    pop {{r0,r5,lr}}
    b 0x20e5974
'''
    ks=keystone.Ks(keystone.KS_ARCH_ARM,keystone.KS_MODE_ARM)
    base=ADDR+8+4*n; T=b''.join(struct.pack('<HH',x,y) for x,y,_ in S)
    asm=asm.replace('{TAB}',str(ADDR+8)); code=bytearray(ks.asm(asm.replace('blx 0x','bl 0x'),base)[0])
    for i in range(0,len(code)-3,4):
        w=struct.unpack_from('<I',code,i)[0]
        if w>>24==0xeb and ((base+i+8+((((w&0xffffff)^0x800000)-0x800000)<<2))&0xffffffff) in (0x20d9eec,0x20da0c0,0x20da1c4,0x20da1b8,0x20da0ec): struct.pack_into('<I',code,i,0xfa000000|(w&0xffffff))
    code=bytes(code); blob=struct.pack('<HBB',0xff,0,0)+bytes(4)+T+code
    assert ADDR+len(blob)<=END,(hex(ADDR+len(blob)),hex(END)); assert not any(a[ADDR-B:END-B])
    a[ADDR-B:ADDR-B+len(blob)]=blob
    cl=bytes(ks.asm('push {r0,r5,lr}',0)[0]); ca=base+code.rindex(cl)
    bl=lambda s,d:struct.pack('<I',0xeb000000|((d-s-8)>>2&0xffffff))
    a[0x4ffd4:0x4ffd8]=bl(0x204ffd4,base); a[0x4fbf0:0x4fbf4]=bl(0x204fbf0,ca)
    return bytes(tail),len(blob)
