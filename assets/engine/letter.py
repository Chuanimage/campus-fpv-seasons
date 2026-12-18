from geometry import *
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
class _Pen(BasePen):
    def __init__(self,gs):
        super().__init__(gs);self.polys=[]
    def _moveTo(self,p):self.path=[p]
    def _lineTo(self,p):self.path.append(p)
    def _qCurveToOne(self,p,q):
        a=self.path[-1]
        for t in (.33,.66,1):
            self.path.append(tuple((1-t)**2*a[j]+2*t*(1-t)*p[j]+t*t*q[j] for j in (0,1)))
    def _closePath(self):
        if len(self.path)>2:self.polys.append(Polygon(self.path).buffer(0))

@lru_cache(None)
def _font(name):
    f=TTFont(str(Path('C:/Windows/Fonts')/name),fontNumber=0)
    return f.getBestCmap(),f.getGlyphSet(),f['head'].unitsPerEm

@lru_cache(None)
def _glyph(ch,name):
    cm,gs,u=_font(name)
    pen=_Pen(gs);gs[cm[ord(ch)]].draw(pen);p=Polygon()
    for q in pen.polys:p=p.symmetric_difference(q)
    p=p.simplify(u*.0028)
    t=Scene();t.poly(p,0,'#000000')
    tri=np.concatenate([v for v,c in t.lst])[:,:,:2]/u
    ctr=(tri.max((0,1))+tri.min((0,1)))/2
    return tri-ctr

def label(txt,x,y,z,size,pitch,c,vertical=False,font='STXINGKA.TTF',thick=False):
    for i,ch in enumerate(txt):
        if ch==' ':continue
        off=(i-(len(txt)-1)*.5)*pitch
        v=_glyph(ch,font)
        X=x+v[:,:,0]*size+(0 if vertical else off)
        Z=z+v[:,:,1]*size-(off if vertical else 0)
        Y=np.full_like(Z,y)
        if thick:
            g.mesh(np.stack([X+.068,Y+.09,Z-.074],-1),'#4a3a2908')
            g.mesh(np.stack([X+.035,Y+.046,Z-.04],-1),'#694a2408')
        g.mesh(np.stack([X,Y,Z],-1),c)

