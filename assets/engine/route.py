"""Metres. +Y forward from the main entrance. Seconds are edit time, not spline indices."""
from settings import *
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d as gf
H=int(cfg['fps'])
frames=round(float(cfg['seconds'])*H)
length=frames/H
vertical=False
t=np.arange(frames)/H
def ease(x):
    x=np.clip(x,0.,1.)
    return x**3*(10+x*(-15+6*x))
def ramp(a,b):
    if not 0<=a<b<=length+.001:raise ValueError(f'动作时间不合规 {a}, {b}')
    return ease((t-a)/(b-a))
def smooth(a,s):return gf(a,max(.1,s*H),axis=0,mode='nearest')
def world(p):return np.asarray(p)*[1,-1,1]+[980,806,0]
def wrap(d):return (d+180)%360-180
keys=np.array(cfg['waypoints'],float)
if (keys.ndim!=2 or keys.shape[1]!=4 or len(keys)<3 or not np.isfinite(keys).all()
    or keys[0,0]!=0 or keys[-1,0]<length-.00001 or np.any(np.diff(keys[:,0])<=0)):
    raise ValueError('job.json 的 waypoints 需要覆盖全片的递增 [秒,x,y,z]，起点为 0 秒')
spline=CubicSpline(keys[:,0],keys[:,1:],bc_type='natural')
a=np.linspace(0,length,frames*4+1)
distance=np.r_[0,np.cumsum(np.linalg.norm(np.diff(spline(a),axis=0),axis=1))]
if np.any(np.diff(distance)<1e-9):raise ValueError('机位停滞，请检查重复航点')
sm=gf(distance,.21*4*H,mode='nearest')
d=distance+.74*ease(np.minimum(a,length-a)*2)*(sm-distance)
u=np.interp(d[::4][:-1],distance,a)
q=spline(u)
eyes=world(q)
lamp=(eyes.max(0)+eyes.min(0))*.5
radius=float(np.linalg.norm(np.ptp(eyes,axis=0))*.53+140)
vel=np.gradient(q,axis=0)*H
speeds=np.linalg.norm(vel,axis=1)
if speeds.min()<.08:raise ValueError('相机几乎停转，检查路径切线和转弯半径')
def basis(y,p,b):
    yaw,pitch,bank=np.deg2rad([y,p,b])
    z=np.zeros(len(yaw))
    fw=np.c_[np.sin(yaw),-np.cos(yaw),z]
    right=np.c_[np.cos(yaw),np.sin(yaw),z]
    sky=np.c_[z,z,z+1]
    f=fw*np.cos(pitch[:,None])+sky*np.sin(pitch[:,None])
    up=sky*np.cos(pitch[:,None])-fw*np.sin(pitch[:,None])
    c,s=np.cos(bank[:,None]),np.sin(bank[:,None])
    return np.stack([right*c+up*s,up*c-right*s,f],axis=1)
def ypr():
    v=spline(np.minimum(u+.10,length),1)
    yaw=np.rad2deg(np.unwrap(np.arctan2(v[:,0],v[:,1])))
    yaw=smooth(yaw,.116)
    pitch=smooth(np.degrees(np.arctan2(v[:,2],np.linalg.norm(v[:,:2],axis=1))),.103)*.72-.6
    bank=smooth(34*np.tanh(np.gradient(yaw)*H/40),.124)
    for start,hold,end,finish,x,y,z in cfg['look']:
        w=ramp(start,hold)-ramp(end,finish)
        vec=np.array([x,y,z])-q
        target=np.rad2deg(np.arctan2(vec[:,0],vec[:,1]))
        yaw+=w*wrap(target-yaw)
        pitch+=w*(np.rad2deg(np.arctan2(vec[:,2],np.linalg.norm(vec[:,:2],axis=1)))-pitch)
    # A Split S is a half roll followed by a descending half loop with reversed travel.
    # Keep equivalent, unwrapped camera coordinates after each inversion.
    sign=1
    for start,invert,mid,finish,side in cfg['splits']:
        if not start<invert<mid<finish or abs(side)!=1:raise ValueError('破 S 时序或滚转方向错误')
        j,k=np.rint([start*H,finish*H]).astype(int).clip(0,frames-1)
        enter=yaw[j];offset=180*round((yaw[k]-enter)/180)
        if abs(offset)!=180 or abs(yaw[k]-enter-offset)>42:
            raise ValueError('破 S 的位置轨迹必须在俯冲时回头，进出航向应近似相反')
        yaw[t>=mid]-=offset
        base=0 if sign==1 else -180
        pitch[t>=mid]=-180-pitch[t>=mid]
        w=ramp(start,invert)-ramp(mid,finish)
        yaw+=w*(enter-yaw)
        pitch+=w*((base-180*sign*ramp(invert,finish))-pitch)
        bank=bank*(1-w)
        sign=-sign
    for start,invert,mid,finish,side in cfg['splits']:bank+=side*180*ramp(start,invert)
    for start,end,angle in cfg['rolls']:bank+=angle*ramp(start,end)
    return smooth(np.c_[yaw,pitch,bank],.07)
angles=ypr()
axes=basis(*angles.T)
cams=np.c_[eyes,eyes+30*axes[:,2],np.full(frames,cfg['horizontal_fov_y']),angles[:,2]]
err=np.degrees(np.arccos(np.clip(((vel*[1,-1,1])*axes[:,2]).sum(1)/speeds,-1,1)))
rates=np.degrees(np.arccos(np.clip(((axes[1:]*axes[:-1]).sum((1,2))-1)/2,-1,1)))*H
markers=sorted(cfg['markers']) or [[0,cfg['school']]]
if any(not 0<=i<length for i,_ in markers):raise ValueError('章节时间需在成片内')
jumps=cfg['jumps'] or [round(length*x,3) for x in (.24,.58,.82)]
if len(jumps)!=3 or not all(0<=i<length for i in jumps):raise ValueError('jumps 需三个片内时间')
reflections=cfg['reflections']
def water(s):return any(a<=s<=b for a,b in reflections)
def at(tm):
    i=int(np.clip(round(tm*H),0,frames-1));c=cams[i].tolist()
    if vertical:c[6]=cfg['vertical_fov']
    return c+[axes[i]],0,0,tm,length
def phase(tm):return 0.,0.
def save():
    np.save('basis.npy',axes)
    Path('camera.json').write_text(json.dumps(cams.tolist()),'utf8')
    Path('metadata.json').write_text(json.dumps(dict(title=title,markers=markers,fps=H),ensure_ascii=False),'utf8')

