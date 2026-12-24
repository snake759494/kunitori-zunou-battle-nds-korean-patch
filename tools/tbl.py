import sys; sys.path.insert(0,'work')
from link import unlink
import struct
res=unlink(open('work/res.bin','rb').read())
def table(d):
    n=struct.unpack_from('<I',d)[0]; o=list(struct.unpack_from(f'<{n}I',d,4)); return o
