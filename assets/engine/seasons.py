# All channels use the rendered frame clock. Asset IDs stay fixed during transitions.
import numpy as np
from settings import cfg
from route import frames
S={'spring':[1,0,0],'summer':[0,0,0],'autumn':[0,1,0],'winter':[0,0,1]}
L={'day':[0,0,-.58,.745,.662],'sunset':[1,0,-1.,.23,.175],
   'night':[0,1,-.25,.32,.84],'dawn':[.73,0,.94,.38,.19]}
def channel(mode,choices,default):
    keys=cfg.get(mode+'_keys') or (default if cfg.get(mode)=='cycle' else [[0,cfg.get(mode,'summer' if mode=='season' else 'day')]])
    x=np.array([float(k[0]) for k in keys])
    if not len(x) or not np.isfinite(x).all() or x[0]<0 or x[-1]>1 or np.any(np.diff(x)<=0):
        raise ValueError(mode+'_keys must increase strictly in [0,1]')
    values=np.asarray([choices[k[1]] for k in keys],float)
    t=np.linspace(0.,1.,frames)
    result=np.tile(values[0],(frames,1))
    for i in range(1,len(x)):
        u=np.clip((t-x[i-1])/(x[i]-x[i-1]),0.,1.)[:,None]
        result+=(values[i]-values[i-1])*u*u*(3.-2.*u)
    return result
seasons=channel('season',S,[[0,'spring'],[.17,'spring'],[.29,'summer'],[.42,'summer'],[.55,'autumn'],[.70,'autumn'],[.84,'winter']])
lights=channel('light',L,[[0,'day'],[.38,'day'],[.46,'sunset'],[.53,'sunset'],[.64,'night'],[.84,'night'],[.917,'dawn'],[1,'day']])
lights[:,2:]/=np.linalg.norm(lights[:,2:],axis=1)[:,None]
weather=np.c_[seasons,lights].round(7)
