import sys,re; sys.path.insert(0,'work'); sys.stdout.reconfigure(encoding='utf-8')
# 사용: lint.py 원문 번역 [bio]
def rd(f):
    r={};c=None
    for l in open(f,encoding='utf-8'):
        l=l.rstrip('\n')
        if not l or l[0]==';':continue
        if l[0]=='#': c=int(l[1:]);continue
        i,_,t=l.partition(' '); 
        if (c,int(i)) in r: print('중복',c,i)
        r[c,int(i)]=t
    return r
a,b=rd(sys.argv[1]),rd(sys.argv[2]); bio=len(sys.argv)>3; bad=0
for k in a:
    if k not in b: print('누락',k); bad+=1
for k in b:
    if k not in a: print('잉여',k); bad+=1
    t=b[k]
    m=re.search(r'[\u3040-\u30fa\u30fc-\u30ff\u4e00-\u9fff\uff01-\uff5e、。～|#~]',t)
    if m: print('금지 문자',k,m.group()); bad+=1
    if not t.strip(): print('빈 줄',k); bad+=1
    if bio:
        from build import wrap
        n=len(wrap('가'*14+' '+t,40))
        if n>6: print('6줄 초과',k,n,len(t)); bad+=1
print('항목',len(b),'문제',bad)
