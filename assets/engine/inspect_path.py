"""Mesh clearance on the rendered polyline with frame subdivision for fast sections."""
import route as r
from settings import *
import numpy as np
from scipy.spatial import cKDTree
import trimesh
def check():
    scale=float(cfg.get('metres_per_unit',1.))
    eyes=r.eyes*scale
    with np.load('campus.npz') as mesh:tri=mesh['xyz']*scale
    groups=json.loads(Path('groups.json').read_text('utf8'))
    clearance=float(cfg['clearance'])
    if not 0<clearance<5:raise ValueError('clearance 应在 0 到 5 米之间')
    # With segment spacing <= clearance, the nearest sampled distance minus
    # half the maximum spacing lower-bounds the swept centreline clearance.
    n=max(1,int(np.ceil(np.linalg.norm(np.diff(eyes,axis=0),axis=1).max()/clearance)))
    if n>32:raise ValueError('帧间位移过大，请检查坐标单位和时序')
    times=np.arange((r.frames-1)*n+1)/n
    q=np.array([np.interp(times,np.arange(r.frames),v) for v in eyes.T]).T
    tree=cKDTree(q)
    mi=tri.min(1);mx=tri.max(1);m=(mi+mx)*.5
    rad=np.linalg.norm(mx-mi,axis=1)*.5
    dist=np.full(len(q),6.);close=np.full(len(q),-1,int)
    for a,b in [(-1,5),(5,17),(17,60),(60,170),(170,400),(400,max(401,float(rad.max()+1)))]:
        ids=np.where((rad>a)&(rad<=b))[0]
        step=max(16,int(1100000/min(len(q),5*b+30)))
        for j in range(0,len(ids),step):
            ix=ids[j:j+step]
            hits=cKDTree(m[ix]).sparse_distance_matrix(tree,b+6,output_type='ndarray')
            x=ix[hits['i']];y=hits['j']
            valid=((mi[x]-6<q[y])&(mx[x]+6>q[y])).all(1)
            x=x[valid];y=y[valid]
            if not len(y):continue
            pts=trimesh.triangles.closest_point(tri[x],q[y])
            dd=np.linalg.norm(pts-q[y],axis=1)
            np.minimum.at(dist,y,dd)
            c=dd==dist[y];close[y[c]]=x[c]
    np.save('distance.npy',dist[::n])
    bad=np.where(dist<clearance)[0]
    gap=np.linalg.norm(np.diff(q,axis=0),axis=1).max()*.5
    report=dict(samples=len(q),frames=r.frames,nearest_capped_at_6m=round(float(dist.min()),4),
        guaranteed_min_for_linear_segments=round(float(dist.min()-gap),4),
        speed_percentiles=np.percentile(r.speeds,[0,10,50,90,100]).round(2).tolist(),
        max_deg_per_second=round(float(r.rates.max()),2),at_seconds=round(float(r.rates.argmax()/r.H),3),
        peak_view_error=round(float(r.err.max()),2),max_view_error_time=round(float(r.err.argmax()/r.H),3),
        closest=[],issues=[])
    hits=np.where(dist<max(3,clearance))[0]
    for part in np.split(hits,np.where(np.diff(hits)>n*2)[0]+1):
        if not len(part):continue
        j=part[dist[part].argmin()]
        name=next((k for k,i,count in groups if i<=close[j]<i+count),'')
        report['closest'].append([round(float(times[j]/r.H),3),round(float(dist[j]),3),name])
    if len(bad):report['issues'].append('净空不足，请检查 closest 对应时间及部件')
    if r.rates.max()>410:report['issues'].append('相机转速过快，请检查角度跳变或翻滚时长')
    forward=np.ones(r.frames,dtype=bool)
    for a,b in cfg.get('reverse_ranges',[]):
        if not 0<=a<b<=r.length:raise ValueError('Invalid reverse interval')
        forward[(r.t>a)&(r.t<b)]=False
    if not forward.any():raise ValueError('Missing forward flight')
    report['max_forward_error']=float(r.err[forward].max())
    if r.err[forward].max()>110:report['issues'].append('镜头与航向反向，核对破 S 及回望意图')
    if not np.allclose(r.axes@r.axes.transpose(0,2,1),np.eye(3),atol=1e-6) or np.linalg.det(r.axes).min()<.999:
        raise ValueError('相机基向量不正交')
    Path('test/check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
    print(json.dumps(report,ensure_ascii=False),flush=True)
    return report
if __name__=='__main__':
    if check()['issues']:raise SystemExit(1)

