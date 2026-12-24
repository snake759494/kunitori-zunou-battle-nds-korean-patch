for j in range(51): emu.memory.write_short(0x21409c8+0x256+2*j,1)
for j,v in ((1,1),(2,200),(3,300),(4,400)): emu.memory.write_short(0x21409c8+0x2be+2*j,v)
emu.memory.write_long(0x21409c8+0x54,0xfffff)
