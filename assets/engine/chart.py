"""Draw a route and height diagram from exported coordinates and camera markers."""
from settings import *
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import route as r
def draw():
    ink='#173842';muted='#486468';cream='#fbfbf6'
    colours=['#c44e23','#007961','#265caa','#792f83']
    im=Image.new('RGB',(1920,1260),cream)
    pen=ImageDraw.Draw(im)
    def text(x,y,s,sz=23,c=ink,anchor='lm',bold=False,maxw=1600):
        while True:
            font=ImageFont.truetype('C:/Windows/Fonts/'+('msyhbd.ttc' if bold else 'msyh.ttc'),sz)
            if pen.textlength(s,font=font)<=maxw or sz<=13:break
            sz-=1
        pen.text((x,y),s,font=font,anchor=anchor,fill=c)
    text(55,67,cfg['school']+'  '+cfg['campus'],43,bold=True,maxw=1230)
    text(1860,70,f'虚拟航线    /    {r.length:g} 秒    /    {r.H} FPS',25,muted,'rm')
    pen.rounded_rectangle((52,136,1382,881),16,'#e3eddf')
    p=r.q[:,:2]*[1,-1]
    switch=np.ptp(p[:,1])>np.ptp(p[:,0])*1.2
    if switch:p=p[:,::-1]*[-1,1]
    scale=min(1190/max(1,np.ptp(p[:,0])),610/max(1,np.ptp(p[:,1])))
    centre=(p.min(0)+p.max(0))/2
    xy=(p-centre)*scale+[717,509]
    # Project roofs, water and hardscape into the same coordinate frame.
    mesh=np.load('campus.npz')
    v=mesh['xyz'];col=mesh['rgba']
    xy0=v[:,:,:2]-[980,806]
    if switch:xy0=xy0[:,:,::-1]*[-1,1]
    pts=(xy0-centre)*scale+[717,509]
    a,b=(pts[:,1:]-pts[:,:1]).transpose(1,0,2)
    area=np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])
    for mask,fill in [(col[:,3]==2,'#91cfd9'),((col[:,3]!=6)&(v[:,:,2].mean(1)<1.3)&(col[:,3]!=2),'#f9f9f3'),((v[:,:,2].mean(1)>2)&~np.isin(col[:,3],[5,6,11])&(np.ptp(v[:,:,2],axis=1)<1.8),'#bbcfc9')]:
        ok=mask&(area>8)&(pts[:,:,0].min(1)>52)&(pts[:,:,0].max(1)<1382)&(pts[:,:,1].min(1)>136)&(pts[:,:,1].max(1)<881)
        for j in np.flatnonzero(ok):pen.polygon(list(map(tuple,pts[j])),fill)
    pen.line(list(map(tuple,xy)),fill=cream,width=17,joint='curve')
    z=r.q[:,2]-.72
    lo=min(0.,np.floor(z.min()/10)*10)
    hi=max(10.,np.ceil(z.max()/10)*10)
    heights=np.c_[127+1710*r.t/r.length,1147-177*(z-lo)/(hi-lo)]
    text(55,925,'相机高度  /  米',26,bold=True)
    text(1855,926,'相对模型地面基准  ·  仅供动画预览',21,muted,'rm')
    for h in np.linspace(lo,hi,3):
        y=1147-177*(h-lo)/(hi-lo);pen.line((127,y,1837,y),fill='#ccd7cf',width=2)
        text(106,y,f'{h:g}',19,muted,'rm')
    for s in np.linspace(0,r.length,8):text(127+s*1710/r.length,1185,f'{s:.1f} s',19,muted,'mm')
    for k in range(4):
        a,b=int(k*r.frames/4),int((k+1)*r.frames/4)+1
        for arr,thick in [(xy,8),(heights,5)]:pen.line(list(map(tuple,arr[a:b])),fill=colours[k],width=thick,joint='curve')
    text(1430,181,'镜头时间表',29,bold=True)
    occupied=[]
    marks=r.markers
    if len(marks)>13:marks=[marks[i] for i in np.linspace(0,len(marks)-1,13).round().astype(int)]
    for j,(s,desc) in enumerate(marks):
        i=min(r.frames-1,round(s*r.H));u,v=xy[i];c=colours[min(3,int(4*s/r.length))]
        x,y=u,v
        for ring in range(1,6):
            if all(np.hypot(x-a,y-b)>42 for a,b in occupied):break
            x,y=min(((u+ring*46*np.cos(w),v+ring*46*np.sin(w)) for w in np.arange(0,6.28,.5)),key=lambda q:sum(np.hypot(q[0]-a,q[1]-b)<44 for a,b in occupied)+100*(not(81<q[0]<1352 and 158<q[1]<858)))
        occupied.append((x,y))
        pen.line((u,v,x,y),fill=c,width=3)
        for xx,yy in [(x,y),(1452,249+j*min(70,591/max(1,len(marks)-1)))]:
            pen.ellipse((xx-20,yy-20,xx+20,yy+20),fill=c,outline=cream,width=3)
            text(xx,yy,str(j+1),18,'white','mm',True)
        text(1488,yy,f'{s:04.1f}s',20,c)
        text(1575,yy,str(desc),23,ink,bold=True,maxw=292)
    im.save(out/(title+'_路线与高度.png'))
if __name__=='__main__':draw()

