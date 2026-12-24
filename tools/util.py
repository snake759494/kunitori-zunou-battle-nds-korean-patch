"""dwc/utility.bin : 안에 들어 있는 공식 한국어 자료를 일본어 자리에 연결"""
import struct,ndspy.fnt
def unpack(b):
    fnto,fnts,fato,fats=struct.unpack_from('<4I',b,0); root=ndspy.fnt.load(b[fnto:fnto+fnts]); fat=[struct.unpack_from('<II',b,fato+i*8) for i in range(fats//8)]; names={}
    def walk(f,p=''):
        for i,n in enumerate(f.files): names[p+n]=f.firstID+i
        for n,s in f.folders: walk(s,p+n+'/')
    walk(root); return names,[b[s:e] for s,e in fat],fat,fato
def patch(b):
    N,F,fat,fato=unpack(b); G=list(F); n_=0
    for n in N:
        k=n.replace('char/j','char/k') if n.startswith('char/j') else {'msg/jap.bmg.l':'msg/kor.bmg.l','msg/lc_m.NFTR.l':'msg/kc_m.NFTR.l'}.get(n)
        if k and k in N and k!=n: G[N[n]]=F[N[k]]; n_+=1
    out=bytearray(b[:min(s for s,e in fat)])
    for i,d in enumerate(G):
        out+=bytes(-len(out)%4); s=len(out); out+=d; struct.pack_into('<II',out,fato+i*8,s,s+len(d))
    return bytes(out),n_
