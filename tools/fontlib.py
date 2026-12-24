import struct,sys
sys.path.insert(0,'work')
import numpy as np
from PIL import Image,ImageFont,ImageDraw
def codetab(r18): return {struct.unpack_from('<H',r18,i)[0]:struct.unpack_from('<I',r18,i+2)[0] for i in range(0,len(r18),6)}
def glyph(r17,off,w):
    n=w*12*2//8; b=r17[off:off+n]; a=np.array([(b[k>>2]>>(2*(k&3)))&3 for k in range(w*12)],np.uint8); return a.reshape(12,w)
def enc(g):
    v=g.reshape(-1); b=bytearray(len(v)//4)
    for k,x in enumerate(v): b[k>>2]|=int(x)<<(2*(k&3))
    return bytes(b)
