"""Model in metres. Local +Y is forward along the entrance axis. pipeline.py changes basis for the renderer."""
import os,sys,math,random,json,struct
from pathlib import Path
os.chdir(Path(__file__).parent)
sys.path.insert(0,'deps')
from settings import cfg
import numpy as np, mapbox_earcut as ear
from shapely.geometry import Polygon, LineString, Point
from shapely import orient_polygons
from math import sin,cos,pi,sqrt,hypot,atan2
from functools import lru_cache
from scipy.spatial import ConvexHull
rng=random.Random(808)
F=np.float32
def rot(x,y,a):return (x*cos(a)-y*sin(a),x*sin(a)+y*cos(a))
def loop(x,y,r,n=40,ry=None,phase=0):return [(x+r*cos(phase+t*2*pi/n),y+(ry or r)*sin(phase+t*2*pi/n)) for t in range(n)]
def smooth(p,n=2,closed=True):
    for it in range(n):
        p=([p[0]] if not closed else [])+[(a[0]*(1-f)+b[0]*f,a[1]*(1-f)+b[1]*f) for a,b in zip(p,p[1:]+([p[0]] if closed else [])) for f in (.25,.75)]+([p[-1]] if not closed else [])
    return p
@lru_cache(None)
def rgb(c):
    h=c.lstrip('#')
    return np.array([int(h[i:i+2],16) for i in (0,2,4)]+[int(h[6:] or '0',16)],np.uint8)
def shade(c,f):return '#'+''.join('%02x'%min(255,int(int(v)*f)) for v in rgb(c)[:3])+c[7:]
# Faces stored clockwise in drawing coordinates as viewed from the exterior (negative xy signed area for +Z).
_cube=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],F)*.5
_idx=np.array([[0,1,2],[2,3,0],[4,7,6],[6,5,4],[0,4,5],[0,5,1],[1,5,6],[1,6,2],[2,6,7],[2,7,3],[3,7,4],[3,4,0]])
@lru_cache(None)
def ball(n):
    vs=np.array([(sqrt(1-t*t)*cos(i*2.39996),sqrt(1-t*t)*sin(i*2.39996),t) for i in range(n) for t in [1-2*(i+.5)/n]],F)
    f=ConvexHull(vs).simplices.copy()
    q=vs[f];s=(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])*q[:,0]).sum(1)>0
    f[s]=f[s,::-1]
    return vs,f
@lru_cache(None)
def rodmodel(n):
    a=np.array([i/n*2*pi for i in range(n)])
    ix=np.arange(n);j=(ix+1)%n
    fs=np.concatenate((np.array([ix,ix+n,j]).T,np.array([j,ix+n,j+n]).T,np.array([ix*0,ix,j]).T[1:-1],np.array([ix*0+n,j+n,ix+n]).T[1:-1]))
    return np.stack([np.cos(a),np.sin(a)],1),fs
class Scene:
    def __init__(self):
        self.groups={};self.group('场地')
    def group(self,name):
        self.name=name;self.lst=self.groups.setdefault(name,[])
    def mesh(self,p,c):
        self.lst.append((np.asarray(p,dtype=F).reshape(-1,3,3),c))
    def tri(self,p,q,r,c):self.mesh([p,q,r],c)
    def quad(self,p,q,r,s,c):self.mesh([p,q,r,r,s,p],c)
    def box(self,x,y,z,w,d,h,c,a=0):
        v=_cube*(w,d,h)
        if a:v[:,0],v[:,1]=rot(v[:,0],v[:,1],a)
        self.mesh((v+(x,y,z))[_idx],c)
    def rect(self,x,y,w,d,z,c,a=0):
        p=_cube[4:,:2]*(w,d)
        if a:p[:,0],p[:,1]=rot(p[:,0],p[:,1],a)
        v=np.column_stack((p+(x,y),np.full(4,z)))
        self.mesh(v[[0,3,2,2,1,0]],c)
    def poly(self,p,z,c):
        if isinstance(p,Polygon):P=p
        elif hasattr(p,'geoms'):
            for o in p.geoms:self.poly(o,z,c)
            return
        else:P=Polygon(p)
        if P.is_empty or P.area<1e-6:return
        A=[np.asarray(r.coords)[:-1] for r in [P.exterior,*P.interiors]]
        q=np.concatenate(A).astype('float64')
        ids=ear.triangulate_float64(q,np.cumsum([len(a) for a in A]).astype(np.uint32))
        self.mesh(np.column_stack([q,np.full(len(q),z)])[ids[::-1]],c)
    def path(self,p,width,z,c):
        if len(p)==2:
            (x,y),(u,v)=p
            self.rect((x+u)*.5,(y+v)*.5,hypot(u-x,v-y),width,z,c,atan2(v-y,u-x))
        else:self.poly(LineString(p).buffer(width*.5,quad_segs=3,join_style='round',cap_style='flat'),z,c)
    def prism(self,p,z,h,c):
        P=orient_polygons(Polygon(p))
        v=list(P.exterior.coords)
        self.poly(P,z+h,c)
        for a,b in zip(v,v[1:]):self.quad((*a,z),(*a,z+h),(*b,z+h),(*b,z),c)
    def ball(self,x,y,z,w,d,h,c,n=17,a=0):
        v,faces=ball(n)
        vs=v*(w,d,h)
        if a:vs[:,0],vs[:,1]=rot(vs[:,0],vs[:,1],a)
        self.mesh((vs+(x,y,z))[faces],c)
    def rod(self,p,q,r,c,n=8,r2=None):
        x,y,z=p;dx,dy,dz=q[0]-x,q[1]-y,q[2]-z
        l=sqrt(dx*dx+dy*dy+dz*dz)
        if l<.0001:return
        m=hypot(dx,dy);a,b=(-dy/m,dx/m) if m>1e-9 else (1.,0.)
        xy,ix=rodmodel(n)
        pp=xy @ np.array([[a,b,0],[-dz*b/l,dz*a/l,(dx*b-dy*a)/l]])
        self.mesh(np.vstack((pp*r+p,pp*(r if r2 is None else r2)+q))[ix],c)
    def pack(self):
        groups=[];xyz=[];rgba=[];k=0
        for group,lst in self.groups.items():
            if not lst:continue
            v=np.concatenate([a for a,c in lst])
            cols=np.repeat(np.array([rgb(c) for a,c in lst]),[len(a) for a,c in lst],0)
            area=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
            keep=(area*area).sum(1)>1.e-12
            v=v[keep];cols=cols[keep]
            assert np.isfinite(v).all()
            xyz.append(v);rgba.append(cols);groups.append([group,k,len(v)]);k+=len(v)
        print(k,'triangles',len(groups),'groups')
        np.savez('campus.npz',xyz=np.concatenate(xyz),rgba=np.concatenate(rgba))
        Path('groups.json').write_text(json.dumps(groups,ensure_ascii=False,indent=1),encoding='utf8')
g=Scene()
