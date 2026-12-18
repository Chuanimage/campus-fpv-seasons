from settings import *
import hashlib
import numpy as np
for name,checksum in cfg['locked'].items():
    if name not in ['camera.json','basis.npy','campus.npz','groups.json','lights.json','mix.m4a']: raise ValueError('Unexpected lock target')
    file='track.m4a' if name=='mix.m4a' else name
    if hashlib.sha256(Path(file).read_bytes()).hexdigest()!=checksum: raise ValueError('Locked file changed: '+file)
H=int(cfg['fps'])
frames=round(cfg['seconds']*H)
length=frames/H
vertical=False
t=np.arange(frames)/H
cams=np.asarray(json.loads(Path('camera.json').read_text('utf8')),float)
axes=np.load('basis.npy',allow_pickle=False)
if cams.shape!=(frames,8) or axes.shape!=(frames,3,3) or not np.isfinite(cams).all() or not np.isfinite(axes).all():raise ValueError('Invalid camera arrays')
eyes=cams[:,:3]
scale=cfg.get('metres_per_unit',1.)
q=(eyes-[980,806,0])*[1,-1,1]*scale
lamp=(eyes.max(0)+eyes.min(0))*.5
radius=float(np.linalg.norm(np.ptp(eyes,axis=0))*.53+140)
vel=np.gradient(eyes,axis=0)*H
speeds=np.linalg.norm(vel,axis=1)*scale
if speeds.min()<.01:raise ValueError('Stationary frame in original track')
err=np.degrees(np.arccos(np.clip((vel*axes[:,2]).sum(1)*scale/speeds,-1,1)))
rates=np.degrees(np.arccos(np.clip(((axes[1:]*axes[:-1]).sum((1,2))-1)/2,-1,1)))*H
markers=cfg['markers'] or [[0,cfg['school']]]
jumps=cfg['jumps'] or [length*x for x in (.24,.58,.82)]
reflections=cfg['reflections']
def water(s):return any(a<=s<=b for a,b in reflections)
def at(tm):
    i=int(np.clip(round(tm*H),0,frames-1));c=cams[i].tolist()
    if vertical:c[6]=cfg['vertical_fov']
    return c+[axes[i]],0,0,tm,length
def save():
    Path('metadata.json').write_text(json.dumps(dict(title=title,markers=markers,fps=H),ensure_ascii=False),'utf8')
