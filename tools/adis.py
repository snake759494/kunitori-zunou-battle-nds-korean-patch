import capstone,struct
d=open('work/arm9d.bin','rb').read(); B=0x2000000
md=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_ARM); mt=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB)
md.detail=False
def dis(a,n=60,t=False,data=d,base=B):
    m=mt if t else md; p=a; out=[]
    end=a+n*(2 if t else 4)
    while p<end:
        got=False
        for i in m.disasm(data[p-base:end-base],p):
            s=f'{i.address:08x} {i.mnemonic} {i.op_str}'
            if 'pc, #' in i.op_str and i.mnemonic.startswith('ldr'):
                import re
                x=re.search(r'pc, #(-?0x[0-9a-f]+|-?\d+)',i.op_str)
                if x:
                    q=(i.address+(4 if t else 8)&~3)+int(x.group(1),0)
                    s+=f'   ; ={struct.unpack_from("<I",data,q-base)[0]:08x}'
            out.append(s); p=i.address+i.size; got=True
        if p<end: out.append(f'{p:08x} .word {struct.unpack_from("<I",data,p-base)[0]:08x}'); p+=2 if t else 4
    return '\n'.join(out)
