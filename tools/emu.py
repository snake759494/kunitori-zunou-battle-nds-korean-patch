import glob
from desmume.emulator import DeSmuME
from desmume.controls import Keys, keymask
from PIL import Image
emu=DeSmuME()
import os as _o, ctypes as _c
if not _o.environ.get('NOJIT'):   # libdesmume.dll 안의 CommonSettings.use_jit / jit_max_block_size
    _b=_c.windll.kernel32; _b.GetModuleHandleW.restype=_c.c_void_p; _h=_b.GetModuleHandleW('libdesmume.dll')
    _c.c_uint8.from_address(_h+0xf54ffc5).value=1; _c.c_uint32.from_address(_h+0xf54ffc8).value=24
_p=_c.windll.kernel32; _p.GetCurrentProcess.restype=_c.c_void_p; _p.SetPriorityClass(_c.c_void_p(_p.GetCurrentProcess()),0x8000)  # 보통 초과
KM={k:keymask(getattr(Keys,'KEY_'+k)) for k in ['A','B','X','Y','L','R','START','SELECT','UP','DOWN','LEFT','RIGHT']}
def opn(rom): emu.open(rom); emu.volume_set(0)
def run(n):
    for i in range(n):
        if i<n-2 and i%10: emu.lib.desmume_skip_next_frame() if hasattr(emu,'lib') else emu.skip_next_frame()
        emu.cycle(with_joystick=False)
def grab(): return emu.screenshot().convert('RGB')
def press(k,h=6,a=20):
    emu.input.keypad_add_key(KM[k]); run(h); emu.input.keypad_rm_key(KM[k]); run(a)
def touch(x,y,h=6,a=20):
    emu.input.touch_set_pos(x,y); run(h); emu.input.touch_release(); run(a)
def sheet(ims,name,cols=5):
    w,h=ims[0].size; r=(len(ims)+cols-1)//cols
    s=Image.new('RGB',(cols*(w+4),r*(h+4)),(255,0,255))
    for i,m in enumerate(ims): s.paste(m,((i%cols)*(w+4),(i//cols)*(h+4)))
    s.save(name)
