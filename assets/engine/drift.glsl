// Procedural world space particles. Wrap far from the camera, with depth testing.
uniform mat4 vp;
uniform vec3 eye, seasons, sideAxis, upAxis;
uniform float seconds, night;
out vec4 tint;
out vec2 st;
float rnd(float a){return fract(sin(a*.73+1.131)*2817.164);}
void main(){
    int j=gl_VertexID%6;
    float i=float(gl_VertexID/6);
    vec2 uv=vec2((j==1||j==2||j==4)?1.:-1.,(j==2||j==4||j==5)?1.:-1.);
    float k=rnd(i+8.),a=rnd(i+8813.),b=rnd(i+16893.);
    bool snow=i>=1400.;
    float activeWeight=snow?seasons.z:seasons.x+seasons.y;
    vec3 p=vec3(k,a,b)*48.;
    p+=seconds*vec3(.52+.46*b,.11+.25*k,-.67-.8*a);
    p+=vec3(.72*sin(seconds*1.24+i),.17*cos(i+seconds),.19*sin(seconds+3.*i));
    vec3 off=mod(p-eye+24.,48.)-24.;
    vec3 world=eye+off;
    float d=length(off);
    float sz=(snow?.021:.061)*(.7+.8*k);
    float spin=seconds*(1.+2.*b)+i;
    vec2 ray=uv*vec2(1.,snow?1.:.36+.31*abs(sin(spin*1.31)));
    ray=mat2(cos(spin),sin(spin),-sin(spin),cos(spin))*ray;
    world+=sz*(sideAxis*ray.x+upAxis*ray.y);
    gl_Position=vp*vec4(world,1.);
    vec3 col=snow?vec3(.92,.97,1.):mix(vec3(1.,.736,.817),vec3(.99,.42,.048),seasons.y/max(.001,activeWeight));
    float alpha=activeWeight*(1.-smoothstep(15.,23.,d))*smoothstep(.7,2.4,d)*smoothstep(.79,1.3,world.z);
    tint=vec4(col*(1.-.38*night),alpha*.79);
    st=uv;
}