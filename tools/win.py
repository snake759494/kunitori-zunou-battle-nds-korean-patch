w_=emu.memory.unsigned; q=w_.read_long(0x2135ac8)
if 0x2200000<q<0x2400000:
    for j in range(6):
        if w_.read_long(q+8*j)>3 or w_.read_long(q+8*j+4)>2000: break
        emu.memory.write_long(q+8*j,0); emu.memory.write_long(q+8*j+4,0)
