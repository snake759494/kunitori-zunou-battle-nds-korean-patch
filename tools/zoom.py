import sys; from PIL import Image
im=Image.open(f'work/{sys.argv[1]}.png'); L=[tuple(map(int,a.split(','))) for a in sys.argv[2:]]
T=Image.new('RGB',(4*520,((len(L)+3)//4)*772))
for i,(r,c) in enumerate(L): T.paste(im.crop((c*260,r*388,c*260+256,r*388+384)).resize((512,768),0),(i%4*520,i//4*772))
T.save('work/c0.png')
