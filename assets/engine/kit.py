from geometry import *
from contextlib import contextmanager
from letter import label
@contextmanager
def local(x,y,z,a=0):
    old=g.groups;name=g.name
    g.groups={};g.group(name)
    yield
    sub=g.groups;g.groups=old
    for key,lst in sub.items():
        if not lst:continue
        g.group(key)
        # one vectorised affine transformation per group
        m=np.concatenate([k[0] for k in lst]);p=m.reshape(-1,3)
        p[:,0],p[:,1]=rot(p[:,0],p[:,1],a)
        p+=[x,y,z];i=0
        for pts,c in lst:
            g.mesh(m[i:i+len(pts)],c);i+=len(pts)
    g.group(name)

import route
from scipy.spatial import cKDTree
from shapely.geometry import box as bounds
from shapely.ops import unary_union
_path=cKDTree(route.q)
def ground(extent=(-1400,-850,1400,1900),lakes=(),grass='#95b86a06'):
    """Lake rings use local XY, with real holes for reflections."""
    g.group('地形与水面')
    lakes=[Polygon(p).buffer(0) for p in lakes]
    g.poly(bounds(*extent).difference(unary_union(lakes)),.72,grass)
    for p in lakes:
        g.poly(p,.355,'#397b8302')
        g.poly(p.buffer(.8).difference(p),.79,'#c4b59404')
        for a,b in zip(list(p.exterior.coords),list(p.exterior.coords)[1:]):
            g.quad((*a,.23),(*a,.79),(*b,.79),(*b,.23),'#98876c04')
def street(points,width=9,z=.808,lanes=True):
    g.group('道路')
    g.path(points,width+3.8,z-.031,'#d9cfbe07')
    g.path(points,width+.41,z-.012,'#eee7da')
    g.path(points,width,z,'#707b81')
    if lanes:
        line=LineString(points)
        for i in np.arange(1,line.length-3,7):
            g.path([line.interpolate(j).coords[0] for j in [i,i+3]],.14,z+.015,'#f8e4a1')
def tree(x,y,h=10,z=.72,color='#59804005',detail=None):
    r=h*rng.uniform(.23,.38)
    pt=(x,y,z+h*.68);dist=_path.query(pt)[0]
    if dist<r*1.51+1.3 or _path.query([x,y,z+h*.24])[0]<.32*h+1.3:return
    if detail is None:detail=11 if dist<65 else 4 if dist<147 else 0
    g.group('林木')
    if detail or dist<207:g.rod((x,y,z-.21),pt,h*.021,'#6b5341',6,h*.012)
    g.ball(*pt,r*.85,r*.83,h*.31,color,16)
    if detail>=10:
        for j in range(7):
            a=j*2.4
            end=(x+.75*r*cos(a),y+.75*r*sin(a),z+h*(.55+.038*j))
            g.rod((x,y,z+.31*h),end,h*.012,'#6b5341',6,h*.004)
            for m in range(5):
                aa=m*2.4+a
                g.ball(end[0]+.28*r*cos(aa),end[1]+.28*r*sin(aa),end[2]+h*.031*m,
                       .218*r,.182*r,.215*r,shade(color[:7]+'0b',.81+.086*m),10,aa)
    for i in range(detail):
        a=i*2.4;dx,dy=rot(.7*r,0,a)
        g.ball(x+dx,y+dy,z+h*rng.uniform(.57,.89),r*.51,r*.54,r*.59,shade(color[:7]+'0b',rng.uniform(.89,1.19)),12,a)
def block(x,y,w,d,floors,paint='#ebe7dc04',z=.75,angle=0,name='背景建筑',roof='#ace0e2',windows='#34556801'):
    """Background massing. Construct the star buildings separately."""
    h=3.6*floors+1
    with local(x,y,z,angle):
        g.group(name)
        g.box(0,0,h/2,w,d,h,paint)
        for s in (-1,1):
            for i in range(floors):
                g.box(0,s*(d/2+.042),2.2+3.6*i,w-1.5,.116,2.04,windows)
                g.box(0,s*(d/2+.1),1.08+3.6*i,w-.48,.24,.19,'#efeade')
                g.box(s*(w/2+.036),0,2.2+3.6*i,.09,d*.53,2,windows)
            for u in np.linspace(-w/2+.77,w/2-.77,max(3,round(w/3.7))):
                g.box(u,s*(d/2+.115),h/2,.46,.22,h,paint)
        g.box(0,0,h+.21,w+.89,d+.89,.52,roof)
        g.box(0,0,h+.76,w*.28,d*.42,1.09,paint)
def track(x,y,r=36.5,half=42.195,lanes=8,z=.83,angle=0,surface='#c85337'):
    with local(x,y,z,angle):
        g.group('田径场')
        axis=LineString([(0,-half),(0,half)])
        g.poly(axis.buffer(r+lanes*1.22+1,quad_segs=60),0,surface)
        g.poly(axis.buffer(r,quad_segs=60),.05,'#68974406')
        for i in range(lanes+1):
            g.poly(axis.buffer(r+i*1.22,quad_segs=60).exterior.buffer(.063),.085,'#fff7e9')
        for i in range(-5,6):
            g.rect(0,i*9.46,60,9.46,.07,'#699c4b06' if i%2 else '#57904a06')
        for p in [bounds(-30,-52,30,52),Point(0,0).buffer(9.1),bounds(-30,35,30,52),bounds(-30,-52,30,-35)]:
            g.poly(p.exterior.buffer(.117),.118,'#fafcec')
        g.rect(0,0,60,.18,.125,'#f5f4e5')
        for s in (-1,1):
            for a in (-3.7,3.7):g.rod((a,52*s,.14),(a,52*s,2.62),.071,'#ffede8')
            g.rod((-3.7,52*s,2.62),(3.7,52*s,2.62),.071,'#ffede8')


