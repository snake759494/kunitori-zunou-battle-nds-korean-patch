import sys,glob,struct,os,re
sys.path.insert(0,'work')
import ndspy.rom, numpy as np
from PIL import Image,ImageFont,ImageDraw
from script import *; from script import table as T
from fontlib import codetab,glyph,enc
import keystone
OUT='Kunitori Zunou Battle - Nobunaga no Yabou (Korean).nds'
B=0x2000000
VOW=[]  # 채워짐
JOSA={'\ue000':('을','를'),'\ue001':('이','가'),'\ue002':('은','는'),'\ue003':('과','와'),'\ue004':('아','야')}
JTOK={'{을}':'\ue000','{이}':'\ue001','{은}':'\ue002','{과}':'\ue003','{아}':'\ue004'}
JCODE={c:0xEAA0+i for i,c in enumerate(JOSA)}
def link(f):
    n,u,z=struct.unpack_from('<3I',f,4)
    return u,z,[f[o*u:o*u+s] for o,s in (struct.unpack_from('<2I',f,16+8*i) for i in range(n))]
def relink(u,z,es,orig):
    n=len(es); h=bytearray(struct.pack('<4sIII',b'LINK',n,u,z)); pos=16+8*n
    fo=struct.unpack_from('<I',orig,16)[0]*u; body=b''
    pos=fo; tab=b''
    for e in es:
        while (fo+len(body))%u: body+=b'\0'
        tab+=struct.pack('<II',(fo+len(body))//u,len(e)); body+=e
    return bytes(h)+tab+b'\0'*(fo-16-len(tab))+body
class Enc:
    def __init__(s,texts,hanja):
        hang=sorted({c for t in texts for c in t if '가'<=c<='힣'}|set('을를이가은는과와아야'))
        V=[c for c in hang if (ord(c)-0xac00)%28==0]; W=[c for c in hang if (ord(c)-0xac00)%28]
        keep=set()
        for c in hanja:
            b=c.encode('cp932'); 
            if len(b)==2: keep.add(b[0]<<8|b[1])
        codes=[]
        for hi in list(range(0x98,0xa0))+list(range(0xe0,0xea)):
            for lo in range(0x40,0xfd):
                k=hi<<8|lo
                if lo==0x7f or k<0x989f or k in keep: continue
                codes.append(k)
        assert len(hang)<=len(codes),len(hang)
        s.map={}
        for c,k in zip(V+W,codes): s.map[c]=k
        s.first=codes[0]; s.thr=s.map[W[0]]; s.last=s.map[W[-1]]; s.n=len(hang)
        for c,k in JCODE.items(): s.map[c]=k
        s.bad={}
    def __call__(s,t):
        for a,b in JTOK.items(): t=t.replace(a,b)
        o=bytearray(); i=0
        while i<len(t):
            c=t[i]
            m=re.match(r'\{([0-9A-F]{2})\}',t[i:])
            if m: o+=bytes([1,int(m.group(1),16)]); i+=4; continue
            if c=='~': c='\n'
            if c=='·': c='・'
            if c=='—': c='―'
            if c in s.map: k=s.map[c]; o+=bytes([k>>8,k&255])
            else:
                try: o+=c.encode('cp932')
                except UnicodeEncodeError: s.bad[c]=t[:30]; o+=b'?'
            i+=1
        return bytes(o)
def cells(t): return sum(0 if False else (1 if ord(c)<0x100 and c!='·' else 2) for c in t)
def wrap(t,W):
    """어절 단위 줄바꿈. ~ 는 강제 줄바꿈"""
    out=[]
    for para in t.split('~'):
        cur=''
        for w in para.split(' '):
            x=cur+(' ' if cur else '')+w
            v=re.sub(r'\{[^}]*\}','',x) if False else re.sub(r'\{[0-9A-F]{2}\}','',re.sub(r'\{[을이은과아]\}','가',x))
            if cells(v)<=W or not cur: cur=x
            else: out.append(cur); cur=w
        out.append(cur)
    return out
def balance(p,W,H):
    """넘치는 글은 문장 끝·쉼표를 골라 쪽을 고르게 나눔(마지막 쪽에 한 낱말만 남는 일 방지)"""
    n=len(wrap(p,W)); k=-(-n//H)
    if k<2: return [p]
    best=None
    for m in re.finditer(r'[ ~]',p):
        a,b=p[:m.start()].rstrip(),p[m.end():].lstrip(); la=len(wrap(a,W))
        if la>H or -(-len(wrap(b,W))//H)>k-1 or not b or not a: continue
        c=re.sub(r'\{[0-9A-F]{2}\}|[」』)”]','',a)[-1:]; e=0 if c in '.!?…' else (14 if c==',' else 26)
        x=abs(cells(a)-cells(p)/k)+e
        if best is None or x<best[0]: best=(x,a,b)
    if not best: return [p]
    return [best[1]]+balance(best[2],W,H)
def page(t,W,H):
    """/ 는 새 페이지. 넘치면 다음 페이지로"""
    pg=[]; L=[]
    for q in t.split('/'): pg+=balance(q.strip(),W,H) if W==EVW else [q]
    for i,p in enumerate(pg):
        ls=wrap(p.strip(),W); L+=ls
        if i<len(pg)-1:
            while len(L)%H: L.append('')
    return L
def simple(t): 
    s=t+b'\0'; return b'\x01\x00\x02\x06\x00\x18'+s
def load(fn):
    r={};cur=None
    for l in open(fn,encoding='utf-8'):
        l=l.rstrip('\n')
        if not l or l.startswith(';'): continue
        if l.startswith('#'): cur=int(l[1:]); continue
        i,t=(l.split(' ',1)+[''])[:2]; r[(cur,int(i)) if cur is not None else int(i)]=t
    return r
EVW,EVH=30,3
def iscolor(s): return re.fullmatch(rb'(\x01.)+',s,re.S) is not None or s==b''
def make_font(r17,r18,E):
    t=codetab(r18); f=bytearray(r17); F=ImageFont.truetype('work/Galmuri11.ttf',12)
    for c,k in E.map.items():
        if not '가'<=c<='힣': continue
        im=Image.new('1',(12,14),0); D=ImageDraw.Draw(im); D.fontmode='1'; D.text((0,-1),c,font=F,fill=1)
        a=np.array(im).astype(np.uint8)[:12]
        assert not a[11].any() and not a[:,11].any(),c
        g=np.zeros((12,12),np.uint8); g[1:,1:]=a[:-1,:-1]*2; g[a>0]=1
        o=t[k]; f[o:o+36]=enc(g)
    return bytes(f)
def banner(a):
    """좁은 이름 칸: 성+이름이 8글자 이상이면 이름만, 7글자면 글자 간격을 11픽셀로 좁힘(pairs 의 FB77 코드)"""
    def put(C,asm,room):
        b=bytes(keystone.Ks(keystone.KS_ARCH_ARM,keystone.KS_MODE_ARM).asm(asm,C)[0]); q=C-B
        assert len(b)<=room and not any(a[q:q+room]),len(b); a[q:q+len(b)]=b
    def call(at,old,new):
        w=lambda t:0xeb000000|((t-at-8>>2)&0xffffff)
        assert struct.unpack_from('<I',a,at-B)[0]==w(old); struct.pack_into('<I',a,at-B,w(new))
    C=0x212bd30; D=0x212bcd0
    put(C,f'''
    push {{r4-r7,lr}}
    sub sp, sp, #12
    sub r4, r3, #12
    mov r5, #0
    mov r6, r3
la:
    ldrb r7, [r6], #1
    cmp r7, #0
    addne r5, r5, #1
    bne la
    mov r6, r4
lb:
    ldrb r7, [r6], #1
    cmp r7, #0
    addne r5, r5, #1
    bne lb
    cmp r5, #15
    movhs r3, r4
    subhs r4, r6, #1
    str r4, [sp]
    cmp r5, #14
    bne lx
    cmp r1, #0x20
    blo lx
    mov r6, #0xfb
    strb r6, [r0], #1
    mov r6, #0x77
    strb r6, [r0], #1
    sub r1, r1, #2
lx:
    bl {0x2004450}
    add sp, sp, #12
    pop {{r4-r7,pc}}
    ''',128)
    put(D,f'''
    push {{r3-r5,lr}}
    mov r4, r0
    mov r5, r1
    bl {0x201b270}
    mov r2, #0
la:
    ldrb r3, [r5, r2]
    cmp r3, #0
    addne r2, r2, #1
    bne la
    cmp r2, #14
    blo dn
lc:
    ldrb r3, [r4], #1
    strb r3, [r5], #1
    cmp r3, #0
    bne lc
dn:
    pop {{r3-r5,pc}}
    ''',92)
    call(0x20390c0,0x2004450,C)
    for at in (0x2072f98,0x2067e40,0x206ff18,0x20eb308): call(at,0x2004450,C)
    F=0x212bbc0   # 지도 대사 띠: 성+이름을 이어 붙인 뒤 7글자면 좁게, 8글자부터 이름만
    put(F,f'''
    push {{r3-r5,lr}}
    mov r4, r0
    mov r5, r1
    bl {0x201b270}
    mov r2, #0
la:
    ldrb r3, [r5, r2]
    cmp r3, #0
    addne r2, r2, #1
    bne la
    cmp r2, #14
    blo dn
    bne lc
lm:
    ldrb r3, [r5, r2]
    add r0, r5, r2
    strb r3, [r0, #2]
    subs r2, r2, #1
    bpl lm
    mov r3, #0xfb
    strb r3, [r5]
    mov r3, #0x77
    strb r3, [r5, #1]
    pop {{r3-r5,pc}}
lc:
    ldrb r3, [r4], #1
    strb r3, [r5], #1
    cmp r3, #0
    bne lc
dn:
    pop {{r3-r5,pc}}
    ''',144); call(0x202e9a8,0x201b270,F)
    G=0x212bc90   # 전투 이름판 '○○군': 가문이 4글자 이상이면 '군'을 뺌(초상화에 걸리지 않게)
    fs=a.index(b'\0%s\0',0xf5000)+1+B
    put(G,f'''
    push {{r4,lr}}
    mov r4, #0
la:
    ldrb ip, [r3, r4]
    add r4, r4, #1
    cmp ip, #0
    bne la
    cmp r4, #9
    ldrhs r2, ={fs}
    pop {{r4,lr}}
    b {0x2004450}
    ''',48)
    for at in (0x203a41c,0x203a448): call(at,0x2004450,G)
    # '선택 칸' 창: 6글자 지명(44~116)에 닿지 않게 문장·가문 이름을 5, 4픽셀 오른쪽으로 (원래 114,111 / 132,114)
    H=0x212bcc0; put(H,f'''
    add r3, pc, #0
    b {0x20167ac}
    .word {111<<16|119}
    ''',16); call(0x20251e8,0x20167ac,H)
    assert struct.unpack_from('<I',a,0x24ab0)[0]==0xe3a0a084; a[0x24ab0]=136
    call(0x2024f1c,0x201b270,D); x=struct.unpack_from('<h',a,0x10bf80)[0]; print('이름칸 x',x); struct.pack_into('<h',a,0x10bf80,x-3)
def clan(a,E):
    """전적 표: 가문 이름 끝의 '군'을 떼어 칸(56픽셀)에 맞춤"""
    C=0x212bdb0; k=E('군'); assert len(k)==2
    asm=f'''
    ldr r2, ={C+96}
    mov r3, #0
lp:
    ldrb ip, [r1,r3]
    strb ip, [r2,r3]
    add r3, r3, #1
    cmp ip, #0
    cmpne r3, #15
    bne lp
    subs r3, r3, #3
    ble dn
    add r2, r2, r3
    ldrb ip, [r2]
    cmp ip, #{k[0]}
    ldrbeq ip, [r2,#1]
    cmpeq ip, #{k[1]}
    moveq ip, #0
    strbeq ip, [r2]
    sub r2, r2, r3
dn:
    mov r5, r2
    mov r1, r2
    b {0x2013b8c}
    '''
    b=bytes(keystone.Ks(keystone.KS_ARCH_ARM,keystone.KS_MODE_ARM).asm(asm,C)[0]); q=C-B; assert len(b)<=96,len(b)
    assert not any(a[q:q+112]) and struct.unpack_from('<I',a,0x58ce0)[0]==0xeb000000|((0x2013b8c-0x2058ce8>>2)&0xffffff)
    a[q:q+len(b)]=b; struct.pack_into('<I',a,0x58ce0,0xeb000000|((C-0x2058ce8>>2)&0xffffff))
PAIR=[]; PC=0x212b710; PT=0x212bc50; LIMIT=0x212bbc0   # 지명 칸(12바이트, 끝 표시 없음)용 두 글자 묶음 코드 FB40+n
def pair(E,t):
    """끝 두 글자를 코드 하나로"""
    p=t[-2:]
    if p not in PAIR: PAIR.append(p)
    return E(t[:-2])+bytes([0xfb,0x40+PAIR.index(p)])
def pairs(a,E):
    assert len(PAIR)<=32,PAIR
    tab=b''.join(E(p) for p in PAIR); assert len(tab)==4*len(PAIR)
    ks=keystone.Ks(keystone.KS_ARCH_ARM,keystone.KS_MODE_ARM)
    ST=0x212b7fc   # +0 묶음 순서, +1 좁게 그릴 남은 글자 수 (코드 FB70+n: 뒤의 n글자를 11픽셀 간격으로. 폭은 2n 줄여 알려 가운데 맞춤이 오른쪽으로 조금 가게 함(왼쪽 문장을 피함))
    asm=f'''
    ldrb ip, [sb], #1
    ldr r3, ={ST}
    cmp r2, #0xfb
    bne nc
    cmp ip, #0x70
    blo pr
    and r0, ip, #15
    strb r0, [r3, #1]
    ldrb r2, [sb], #1
    ldrb ip, [sb], #1
    b nc
pr:
    ldr r1, ={PT-0x100}
    add r1, r1, ip, lsl #2
    ldrb r0, [r3]
    eors r0, r0, #1
    strb r0, [r3]
    subne sb, sb, #2
    addeq r1, r1, #2
    ldrb r2, [r1]
    ldrb ip, [r1, #1]
nc:
    ldrb r0, [r3, #1]
    cmp r0, #0
    bxeq lr
    sub r0, r0, #1
    strb r0, [r3, #1]
    ldr r0, [sp, #0x14]
    sub r0, r0, #1
    str r0, [sp, #0x14]
    bx lr
    '''
    wd=f'''
    cmp r2, #0xfb
    bne a
    ldrb r2, [r1, #-1]
    cmp r2, #0x70
    andhs r2, r2, #15
    subhs ip, ip, r2, lsl #1
    subhs ip, ip, #0xc
    addlo ip, ip, #0xc
a:
    add ip, ip, #0xc
    b {0x2013bf0}
    '''
    b=bytes(ks.asm(asm,PC)[0]); W=PC+len(b); b+=bytes(ks.asm(wd,W)[0]); q=PC-B; assert len(b)<=ST-PC and not any(a[q:HOOK-B]) and not any(a[PT-B:PT-B+64]),len(b); a[q:q+len(b)]=b
    a[PT-B:PT-B+len(tab)]=tab; assert len(tab)<=64 and POOL[0]<=LIMIT
    for at,old,new in ((0x2013b34,0xe4d9c001,0xeb000000|((PC-0x2013b34-8>>2)&0xffffff)),(0x2013bec,0xe28cc00c,0xea000000|((W-0x2013bec-8>>2)&0xffffff))):
        assert struct.unpack_from('<I',a,at-B)[0]==old,hex(at); struct.pack_into('<I',a,at-B,new)
HOOK=0x212b800; POOL=[0x212b900]
def patch_arm9(a,E):
    ks=keystone.Ks(keystone.KS_ARCH_ARM,keystone.KS_MODE_ARM)
    dg=[1,1,0,1,0,0,1,1,1,0]  # 영일이삼사오육칠팔구 받침
    j=[]
    for c,(x,y) in JOSA.items(): j+=[E.map[y],E.map[x]]  # [받침없음, 받침있음]
    st=HOOK; dig=HOOK+4; jt=HOOK+16; code=HOOK+40
    data=struct.pack('<I',0)+bytes(dg)+b'\0\0'+struct.pack('<10H',*j)+b'\0'*4
    asm=f'''
    push {{r2,r3,lr}}
    ldr r2, ={st}
    sub r3, r1, #0x30
    cmp r3, #10
    addlo r3, r3, r2
    ldrblo r3, [r3,#4]
    strblo r3, [r2]
    blo out
    ldr r3, ={E.first}
    cmp r1, r3
    blo out
    ldr r3, ={0xEAA0}
    cmp r1, r3
    bhs josa
    ldr r3, ={E.last}
    cmp r1, r3
    bhi out
    ldr r3, ={E.thr}
    cmp r1, r3
    mov r3, #0
    movhs r3, #1
    strb r3, [r2]
    b out
josa:
    sub r3, r1, r3
    cmp r3, #{len(JOSA)}
    bhs out
    lsl r3, r3, #2
    ldrb r1, [r2]
    add r3, r3, r1, lsl #1
    add r3, r3, r2
    ldrh r1, [r3, #16]
out:
    pop {{r2,r3,lr}}
    b {0x2013d18}
    '''
    b,_=ks.asm(asm,code); blob=data+bytes(b)
    o=HOOK-B; assert a[o:o+len(blob)]==b'\0'*len(blob)
    a[o:o+len(blob)]=blob
    b,_=ks.asm(f'bl {code}',0x2013db4); a[0x2013db4-B:0x2013db4-B+4]=bytes(b)
def main():
    rom=ndspy.rom.NintendoDSRom.fromFile(glob.glob('*(Japan).nds')[0])
    orig=bytes(rom.files[1]); u,z,res=link(orig)
    ev={}
    for f in sorted(glob.glob('work/tr/ev*.txt')): ev.update(load(f))
    ui={}
    for f in sorted(glob.glob('work/tr/ui*.txt')): ui.update(load(f))
    bio=load('work/tr/bio.txt') if os.path.exists('work/tr/bio.txt') else {}
    for f in sorted(glob.glob('work/tr/bio_*.txt')): bio.update(load(f))
    names={}
    if os.path.exists('work/tr/names.txt'):
        for l in open('work/tr/names.txt',encoding='utf-8'):
            p=l.strip().split('|')
            if len(p)==3: names[int(p[0])]=(p[1],p[2])
    arm={}
    if os.path.exists('work/tr/arm9.txt'):
        for l in open('work/tr/arm9.txt',encoding='utf-8'):
            if '\t' in l and not l.startswith(';'): x,y=l.rstrip('\n').split('\t',1); arm[int(x,16)]=y
    stage=[l.rstrip('\n').split('|') for l in open('work/tr/stage.txt',encoding='utf-8')]
    place=dict(l.rstrip('\n').split(' ',1) for l in open('work/tr/place.txt',encoding='utf-8')); place.update({'港':'항구','長宗我部軍':'조소카베군'})
    vs_={'日本全国':'일본 전국','東日本':'동일본','西日本':'서일본','東北':'도호쿠','関東':'간토','中部':'주부','近畿':'긴키','中国四国':'주고쿠·시코쿠','九州':'규슈','尾張':'오와리','甲斐':'가이','奥州':'오슈','全国':'전국','争覇の章':'쟁패의 장'}
    vsn={'対戦：'+k:'대전: '+v for k,v in vs_.items()}; vsn['ダウンロード']='다운로드'; place.update(vsn)
    n1=res[1]; g=lambda b:b.split(b'\0')[0]
    hj=[(g(n1[i*44+12:i*44+24]).decode('cp932','replace'),g(n1[i*44:i*44+12]).decode('cp932','replace')) for i in range(255)]
    E=Enc(list(ev.values())+list(ui.values())+list(bio.values())+[x for v in names.values() for x in v]+list(arm.values())+list(place.values())+[x for y in stage for x in y],''.join(a+b for a,b in hj) if bio else '')
    warn=[]; miss=0
    # 이름
    n=bytearray(n1)
    for i,(s,m) in names.items():
        for o,t in ((12,s),(0,m)):
            b=E(t); assert len(b)<=11,(i,t); n[i*44+o:i*44+o+12]=b.ljust(12,b'\0')
    # 가나다 순번과 사전 색인
    ko={i:(names[i][0]+' '+names[i][1]).strip() for i in names}; order=sorted(ko,key=lambda i:(ko[i],i))
    for r_,i in enumerate(order): struct.pack_into('<H',n,i*44+0x1a,r_)
    ROW='가나다라마바사아자하'; RI='ㄱ0 ㄲ0 ㄴ1 ㄷ2 ㄸ2 ㄹ3 ㅁ4 ㅂ5 ㅃ5 ㅅ6 ㅆ6 ㅇ7 ㅈ8 ㅉ8 ㅊ9 ㅋ9 ㅌ9 ㅍ9 ㅎ9'.split()
    cnt=[0]*10
    for i in order: cnt[int(RI[(ord(ko[i][0])-0xac00)//588][1])]+=1
    INDEX=(ROW,cnt)
    res[1]=bytes(n)
    # 열전
    es=T(res[703]); ne=[]
    for k,e in enumerate(es):
        if k<256 and k in bio:
            ss=strs(e); yr=ss[1][1].decode('cp932')
            y=yr.replace('（','(').replace('）',')').replace('不詳','미상').replace('～','~').replace('~','～')
            han=(hj[k][0]+' '+hj[k][1]).strip() if k<255 else ''
            col='{04}'+(han+' ' if han and '\ufffd' not in han else '')+y+'{FF} '
            pre=cells(re.sub(r'\{..\}','',col))
            ls=wrap('가'*0+'\x02'*pre+bio[k],BIOW); ls[0]=col+ls[0][pre:]
            if len(ls)>6: warn.append(('bio',k,len(ls)))
            ne.append(simple(E('~'.join(ls))))
        elif k>=256 and bio: ne.append(simple(b''))
        else: ne.append(e)
    res[703]=pack(ne)
    es=T(res[704]); ne=[]
    for k,e in enumerate(es):
        ss=strs(e)
        if k in ui:
            tl=ui[k].split('|'); it=iter(tl); out=[]
            need=[s for _,s in ss if not iscolor(s)]
            if len(need)!=len(tl): warn.append(('ui개수',k,len(need),len(tl))); ne.append(e); continue
            for _,s in ss: out.append(s if iscolor(s) else E(next(it)))
            ne.append(rebuild(e,out))
            # 줄 길이 비교
            ow=max(len(x) for _,s in ss for x in re.sub(rb'\x01.',b'',s,flags=re.S).split(b'\n')) if ss else 0
            for t,s in zip(tl,need):
                nl=max(cells(re.sub(r'\{[0-9A-F]{2}\}','',re.sub(r'\{[을이은과아]\}','가',x))) for x in t.split('~'))
                if nl>max(LIM,max(len(x) for x in s.split(b'\n'))): warn.append(('ui길이',k,nl,t))
        else:
            ne.append(e)
            if any(re.search(rb'[\x81-\x9f\xe0-\xea]',s) for _,s in ss): miss+=1
    res[704]=pack(ne)
    evmiss=0
    for i in range(773,1043,2):
        es=T(res[i]); ne=[]
        for k,e in enumerate(es):
            t=ev.get((i,k)); 
            if t is None and 877<=i<=905: t=ev.get((773,k))
            if t is None and i in(1013,1015): t=ev.get((1011,k))
            if t is None and 1017<=i<=1041: t=ev.get((907,k))
            if t is None: ne.append(e); evmiss+=1; MISS.append((i,k)); continue
            ss=strs(e)
            if '[v' in t:
                ops=dis(e)[1]; slot=[[]]; n_=0
                for p_,c_,a_ in ops:
                    if c_==2: slot[-1].append(n_); n_+=1
                    elif c_ in (3,9): slot.append([])
                vs=re.findall(r'\[v[^\]]*\]',t); assert len(vs)==len(slot)-1,(i,k,len(slot)-1,t)
                ls='~'.join(page(re.sub(r'\[v[^\]]*\]','\ue110',t),EVW,EVH)); pc=ls.split('\ue110'); out=[b'']*n_
                for q,w in zip(slot,pc):
                    if q: out[q[0]]=E(w)
                    else: assert not w,(i,k,t)
                ne.append(rebuild(e,out)); continue
            if '|' in t:
                tl=t.split('|'); it=iter(tl); ne.append(rebuild(e,[s if iscolor(s) else E(next(it)) for _,s in ss])); continue
            ls=page(t,EVW,EVH); on=sum(s.count(b'\n') for _,s in ss)+1
            for x in ls:
                if cells(re.sub(r'\{.\}','가',x))>EVW: warn.append(('ev길이',i,k,x))
            ne.append(simple(E('~'.join(ls))))
        res[i]=pack(ne)
    a=bytearray(rom.arm9)
    # 스테이지·지명
    d=bytearray(res[1111]); norm=lambda t:re.sub(r'[\s\u3000]','',re.sub(r'^(序章|最終章|番外編|特別編|第\d+章)','',t)).replace('人取橋','人取り橋')
    tt={}
    for i,(c,t) in enumerate(stage):
        o=0x38+i*0x38; j=d[o:o+24].split(b'\0')[0].decode('cp932'); tt[norm(j)]=t; tt[t]=t
        b=E(c+' '+t)
        if len(b)>23: warn.append(('stage',c,t,len(b))); b=E(c+' '+t.replace(' ',''))
        d[o:o+24]=b[:23].ljust(24,b'\0')
    res[1111]=bytes(d)
    for i in range(1043,1111):
        d=bytearray(res[i])
        for m in re.finditer(rb'(?:[\x81-\x9f\xe0-\xfc][\x40-\xfc])+',res[i]):
            try: j=m.group().decode('cp932')
            except UnicodeDecodeError: continue
            if not re.search('[ぁ-んァ-ヶ一-龥]',j): continue
            j=re.sub('[\ue000-\uf8ff]+','長宗我部',j); t=place.get(j) or tt.get(norm(j))
            if not t:
                if len(j)>1 or j=='港': warn.append(('지명',i,j))
                continue
            b=E(t); e=m.end()
            while e<len(d) and e-m.start()<(20 if j[-1]=='軍' else 24 if j in vsn or norm(j) in tt else 14) and d[e]==0: e+=1
            cap=e-m.start()
            if len(b)>=cap: b=E(t.replace(' ',''))
            if cap<=14 and len(b)>=12: b=pair(E,t.replace(' ','')); assert len(b)<12,t
            if len(b)>=cap: warn.append(('지명길이',i,j,t,len(b),cap)); continue
            d[m.start():e]=b.ljust(cap,b'\0')
        res[i]=bytes(d)
    if os.path.exists('work/gfx.py'):
        import gfx,mapl; gfx.apply(rom,res,a,E,warn); mapl.apply(res)
        import btl; btl.apply(res)
    res[17]=make_font(res[17],res[18],E)
    patch_arm9(a,E)
    st=0
    for k in range(10):
        q=struct.unpack_from('<I',a,0x12c954+k*4)[0]-B; a[q:q+4]=bytes([st,INDEX[1][k],0,0]); st+=INDEX[1][k]
        q=struct.unpack_from('<I',a,0x12c92c+k*4)[0]-B; b=E(INDEX[0][k]); assert len(b)==2; a[q:q+2]=b
    for o_,w_ in ((0xf1804,0xe1d971ba),(0xf181c,0xe5d01001),(0xf1820,0xe5d00000),(0xf1824,0xe1a00000),(0xf1828,0xe1a00000)): struct.pack_into('<I',a,o_,w_)
    for off,t in arm.items():
        o=off; end=a.index(0,o); cap=end
        while cap<len(a) and a[cap]==0: cap+=1
        cap=o+((cap-o)//4*4) if (cap-o)>=4 else cap
        cap=min(cap,(end+4)&~3)
        b=E(t)
        if len(b)>=cap-o:
            ref=[i for i in range(0,len(a)-3,4) if a[i:i+4]==struct.pack('<I',B+o)]
            if ref and POOL[0]+len(b)+1<=LIMIT:
                q=POOL[0]-B; assert not any(a[q:q+len(b)+1]); a[q:q+len(b)]=b
                for i in ref: a[i:i+4]=struct.pack('<I',POOL[0])
                POOL[0]=(POOL[0]+len(b)+4)&~3; continue
            warn.append(('arm9길이',hex(o),len(b),cap-o-1,t)); continue
        a[o:cap]=b.ljust(cap-o,b'\0')
    clan(a,E); banner(a); pairs(a,E); print('묶음',len(PAIR),PAIR)
    import subs; rom.files[13],sn=subs.patch(a,bytes(rom.files[13])); print('자막코드',sn,'풀',hex(POOL[0]))
    import util; rom.files[0],nu=util.patch(rom.files[0])
    rom.arm9=bytes(a); rom.files[1]=relink(u,z,res,orig)
    if E.bad: print('인코딩 불가',E.bad)
    open('work/warn.txt','w',encoding='utf-8').write('\n'.join(map(str,warn)))
    print(MISS)
    print('한글',E.n,'경고',len(warn),'UI 미번역',miss,'이벤트 미번역',evmiss)
    d=rom.save(); open(OUT,'wb').write(d); print(len(d))
MISS=[]; BIOW=40; LIM=30
if __name__=='__main__': main()
