"""res.bin 문자열 표(스택형 바이트코드) 해석/재조립"""
import struct
LEN={2:3,3:3,4:1,5:5,6:3,7:3,8:3,9:5,0x0a:3,0x0b:1,0x0c:1,0x0d:1,0x0e:1,0x0f:1,0x10:1,0x11:1,0x12:1,0x13:1,0x14:1,0x15:1,0x16:1,0x17:1,0x18:1,1:3}
def table(d):
    n=struct.unpack_from('<I',d)[0]; o=list(struct.unpack_from(f'<{n}I',d,4))+[len(d)]
    return [d[o[i]:o[i+1]] for i in range(n)]
def pack(es):
    o=4+4*len(es); h=struct.pack('<I',len(es))
    for e in es: h+=struct.pack('<I',o); o+=len(e)
    return h+b''.join(es)
def dis(e):
    """-> (code길이, [(위치,op,인자)])"""
    p=2; end=len(e); ops=[]
    while p<end:
        c=e[p]
        if c not in LEN: raise ValueError((hex(p),hex(c),ops[-3:]))
        L=LEN[c]; a=int.from_bytes(e[p+1:p+L],'little') if L>1 else None
        ops.append((p,c,a))
        if c==2: end=min(end,a)
        p+=L
    return p,ops
def strs(e):
    n,ops=dis(e); r=[]
    for p,c,a in ops:
        if c==2: r.append((p,e[a:e.index(b'\0',a)]))
    return r
def rebuild(e,new):
    """new: 02 op 순서대로의 바이트열 목록"""
    n,ops=dis(e); b=bytearray(e[:n]); t=b''; k=0
    for p,c,a in ops:
        if c==2:
            struct.pack_into('<H',b,p+1,n+len(t)); t+=new[k]+b'\0'; k+=1
    assert k==len(new)
    return bytes(b)+t
