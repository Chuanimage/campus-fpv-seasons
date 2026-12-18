from pathlib import Path
import os,sys,time,json,math,subprocess
os.chdir(Path(__file__).resolve().parent)
sys.path.insert(0,'deps')
from settings import cfg
import numpy as np
from PIL import Image
import moderngl as gl
import route
from seasons import weather
import imageio_ffmpeg
F=np.float32
def norm(a):return a/np.linalg.norm(a)
def basis(fw):
    r=norm(np.cross([0.,0.,1.],fw));u=np.cross(fw,r)
    return np.stack([r,u,fw])
def view(eye,table):
    v=np.eye(4);v[:3,:3]=table;v[:3,3]=-table@eye
    return v
def projection(C,A):
    eye=np.array(C[:3]);tgt=np.array(C[3:6])
    b=basis(norm(tgt-eye))
    a=math.radians(C[7] if len(C)>7 else 0)
    r,u=b[:2].copy();b[0]=r*math.cos(a)+u*math.sin(a);b[1]=u*math.cos(a)-r*math.sin(a)
    if len(C)>8:b=C[8]
    near=max(.15,eye[2]*.012)
    far=10000
    t=math.tan(C[6]*math.pi/360.)
    p=np.array([[1/(A*t),0,0,0],[0,1/t,0,0],[0,0,(far+near)/(far-near),-2*far*near/(far-near)],[0,0,1,0]])
    return p@view(eye,b),b.T@np.diag([A*t,t,1.]),near
def sunlight(k):
    s=norm(np.array(k))
    v=view(route.lamp,basis(-s))
    return s,np.diag([1/route.radius,1/route.radius,1/(route.radius*2.5),1])@v
def buffers():
    q=np.load('campus.npz')
    a=q['xyz'].reshape(-1,3)
    b=np.repeat(q['rgba'],3,0)
    buf=np.empty([len(a),4],F);buf[:,:3]=a;buf[:,3:4].view('u1')[:]=b
    return buf
def lights():
    l=np.zeros((2048,2048),F)
    for x,y,m in json.load(open('lights.json')):
        r=42;v,u=np.ogrid[-r:r,-r:r]
        a=np.exp(-(v*v+u*u)/211.)*.75+np.exp(-(v*v+u*u)/29.)*.2
        y=int(y);x=int(x)
        if y<r or x<r or x+r>2048 or y+r>2048:continue
        l[y-r:y+r,x-r:x+r]+=a*m
    return np.uint8(np.clip(l*232,0,255))
def noise():
    return np.random.default_rng(1567).integers(0,256,(512,512,2),dtype=np.uint8)
vert="""in vec3 pt; in vec4 col;uniform mat4 vp;out vec3 point;out vec4 paint;
uniform float seconds;
void main(){
    point=pt;paint=col;
    gl_Position=vp*vec4(point,1.);
}"""
quad="""out vec2 uv;out vec3 point; out vec4 paint; uniform mat3 rays;
void main(){vec2 xy=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));uv=xy;xy=xy*2.-1.;gl_Position=vec4(xy,1.,1.);paint=vec4(-1.);point=rays*vec3(xy,1.);}"""
depthV="""in vec3 pt;uniform mat4 vp;void main(){gl_Position=vp*vec4(pt,1.);}"""
depthF="""void main(){}"""
def setp(p,**args):
    for k,a in args.items():
        if k not in p:continue
        if isinstance(a,np.ndarray) and len(a.shape)>1:p[k].write(a.T.astype(F).tobytes())
        elif isinstance(a,np.ndarray):p[k].value=tuple(a.tolist())
        else:p[k].value=a
class Render:
    def __init__(self,W=540,H=960,scale=1.,sh=6144):
        self.size=(W,H);self.aspect=W/H;self.sh=sh
        self.render=(int(W*scale),int(H*scale));self.half=(W//2,H//2)
        C=self.ctx=gl.create_standalone_context(require=330)
        print(C.info['GL_RENDERER'],flush=True)
        def program(v,f):return C.program(vertex_shader='#version 330\n'+v,fragment_shader='#version 330\n'+f)
        v=C.buffer(buffers().tobytes())
        self.vbo=v
        mats=Path('material.glsl').read_text()
        self.drift=program(Path('drift.glsl').read_text(),Path('drift_frag.glsl').read_text())
        self.flakes=C.vertex_array(self.drift,[])
        self.model=program(vert,mats);self.sky=program(quad,mats)
        self.post=program(quad,Path('post.glsl').read_text());self.dp=program(depthV,depthF)
        self.va=C.vertex_array(self.model,[(v,'3f 4f1','pt','col')])
        self.da=C.vertex_array(self.dp,[(v,'3f 4x','pt')])
        self.sa=C.vertex_array(self.sky,[]);self.pa=C.vertex_array(self.post,[])
        self.no=C.texture((512,512),2,noise().tobytes());self.no.build_mipmaps()
        self.li=C.texture((2048,2048),1,lights().tobytes());self.li.build_mipmaps()
        self.si=C.depth_texture((sh,sh));self.si.compare_func='<='
        self.si.repeat_x=self.si.repeat_y=False;self.sfb=C.framebuffer(depth_attachment=self.si)
        self.scolor=C.texture(self.render,4,dtype='f2');self.scolor.repeat_x=self.scolor.repeat_y=False
        self.sdepth=C.depth_texture(self.render);self.sdepth.compare_func='';self.sdepth.repeat_x=self.sdepth.repeat_y=False
        self.sdepth.filter=gl.NEAREST,gl.NEAREST
        self.main=C.framebuffer([self.scolor],self.sdepth)
        self.rcolor=C.texture(self.half,4,dtype='f2');self.rcolor.repeat_x=self.rcolor.repeat_y=False
        self.rfb=C.framebuffer([self.rcolor],C.depth_renderbuffer(self.half))
        self.output=C.simple_framebuffer(self.size,components=4)
        self.tex=C.texture(self.size,4,bytes(W*H*4));self.tex.repeat_x=self.tex.repeat_y=False
        self.k=-1
        self.lasttitle=-1
    def shot(self,cam,k,t=0,caption=None,opacity=0.,lift=0.,fade=1.,refl=False):
        C=self.ctx
        vp,rays,near=projection(cam,self.aspect)
        w=weather[int(np.clip(round(t*route.H),0,route.frames-1))]
        season=w[:3]
        dusk,night=w[3:5]
        k=tuple(w[5:])
        sun,light=sunlight(k)
        tm=max(0,t-1/route.H)
        back=projection(route.at(tm)[0],self.aspect)[0]@np.linalg.inv(vp)
        C.enable_only(gl.DEPTH_TEST);C.depth_func='<='
        if self.k!=k:
            self.sfb.use();self.sfb.clear(depth=1);setp(self.dp,vp=light);self.da.render();self.k=k
        self.no.use(0);self.si.use(1);self.li.use(2)
        for mir in ([True,False] if refl else [False]):
            eye=np.array(cam[:3]);v=vp.copy();b=rays.copy()
            if mir:
                v[:,3]+=.71*v[:,2];v[:,2]*=-1;b[2]*=-1;eye[2]=.71-eye[2];self.rfb.use();self.no.use(3)
            else:self.main.use();self.rcolor.use(3)
            C.clear(depth=1)
            for p in (self.model,self.sky):
                setp(p,vp=v,rays=b,lightVP=light,sun=sun,eye=eye,mirror=float(mir),seconds=t,noiseTex=0,shadowTex=1,lightTex=2,reflectTex=3,refl=float(refl and not mir),leafCards=float(cfg.get('leaf_cards',False)),seasons=season,dusk=dusk,night=night,shRes=float(self.sh),res=self.render)
            self.va.render();self.sa.render(vertices=3)
        if cfg.get('particles',True) and season.sum()>.001:
            C.enable(gl.BLEND)
            C.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA
            self.main.depth_mask=False
            setp(self.drift,vp=vp,eye=np.array(cam[:3]),sideAxis=cam[8][0],upAxis=cam[8][1],seasons=season,seconds=t,night=night)
            self.flakes.render(vertices=(10200 if season[2]>.001 else 1400)*6)
            self.main.depth_mask=True
            C.disable(gl.BLEND)
        C.disable(gl.DEPTH_TEST);self.output.use()
        self.scolor.build_mipmaps(max_level=6);self.scolor.use(4);self.sdepth.use(5)
        if caption is not None and self.lasttitle!=id(caption):self.tex.write(caption);self.lasttitle=id(caption)
        self.tex.use(6)
        setp(self.post,screenTex=4,depthTex=5,titleTex=6,back=back,clipN=near,night=night,opacity=opacity,lift=lift,fade=fade)
        self.pa.render(vertices=3)
        return self.output.read(components=3)
    def frame(self,t,cap=None):
        cam,k,i,dt,d=route.at(t)
        a=cap(t,i,dt,d) if cap else (None,0,0,1)
        return self.shot(cam,k,t,*a,refl=route.water(t))
