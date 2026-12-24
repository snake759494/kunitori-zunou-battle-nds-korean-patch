import struct
def unlink(f):
    assert f[:4]==b'LINK'
    n,u,z=struct.unpack_from('<3I',f,4)
    return [f[o*u:o*u+s] for o,s in (struct.unpack_from('<2I',f,16+8*i) for i in range(n))]
