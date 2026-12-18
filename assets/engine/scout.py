from render import *
from PIL import ImageDraw
def scout(times,out='tour',vertical=False,W=410,cols=4):
    route.vertical=vertical
    H=int(W*16/9 if vertical else W*9/16)
    H+=H%2
    R=Render(W,H,1.63,4096)
    im=Image.new('RGB',(cols*W,math.ceil(len(times)/cols)*H),'white')
    draw=ImageDraw.Draw(im)
    for i,t in enumerate(times):
        raw=R.frame(t)
        frame=Image.frombytes('RGB',R.size,raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        p=(W*(i%cols),H*(i//cols))
        im.paste(frame,p)
        draw.rectangle((p[0],p[1],p[0]+35,p[1]+14),fill='black')
        draw.text(p,'%.2f'%t,fill='white')
    im.save('test/'+out+'.jpg',quality=92)
