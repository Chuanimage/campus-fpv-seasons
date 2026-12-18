uniform mat4 back;
uniform sampler2D screenTex,depthTex,titleTex;
uniform float clipN, night, opacity, fade, lift, aspect;
in vec2 uv;out vec4 frag;
float D(vec2 v){return clipN/(1.-texture(depthTex,v).r*(1.-clipN/10000.));}
void main(){
 vec2 texel=1./vec2(textureSize(screenTex,0));
 vec4 q=back*vec4(uv*2.-1.,texture(depthTex,uv).r*2.-1.,1.);
 vec2 drift=clamp((uv-.5-q.xy/q.w*.5)*.48,vec2(-.039),vec2(.039));
 vec3 c=vec3(0.);
 for(int i=-9;i<=9;i++)c+=textureLod(screenTex,uv+drift*(float(i)/18.),.18).rgb;
 c*=1./19.;
 float d=D(uv);
 vec3 bloom=vec3(0);
 for(int i=2;i<=6;i++)bloom+=max(textureLod(screenTex,uv,float(i)).rgb-vec3(.74,.69,.6),vec3(0.));
 c+=bloom*(.046+night*.19);
 if(d<1550.){
    float oc=0.;
    vec2 dir=vec2(1.,0.);
    for(int i=1;i<=8;i++){
        dir=mat2(-.737,.676,-.676,-.737)*dir;
        vec2 delta=dir*texel*(2.+float(i)*min(2.35,364./d));
        float z0=D(uv+delta),z1=D(uv-delta);
        float rad=clamp(length(delta)*d, .25,15.);
        float a=(d-z0)/rad,b=(d-z1)/rad;
        oc+=max(0.,clamp(a,-1.,1.)*exp(-abs(a)*.23)+clamp(b,-1.,1.)*exp(-abs(b)*.23)-.045);
    }
    c*=1.-clamp(.032*oc,0.,.32);
 }
 c=((c-.45)*1.115+.445);
 c=mix(vec3(dot(c,vec3(.26,.62,.12))),c,1.015);
 vec3 positive=max(c-.67,vec3(0.));
 vec3 light=min(c,vec3(.67))+.37*(1.-exp(-positive*3.2));
 vec3 noir=vec3(1.)-exp(-max(c,vec3(0.))*1.36);
 c=mix(light,noir*(1.27-.18*noir),night);
 c=mix(c,vec3(.116,.169,.253),.036);
 c*=1.035-.268*dot(uv-.5,uv-.5);
 vec4 T=texture(titleTex,vec2(uv.x,1.-uv.y+lift));
 if(uv.y<lift)T=vec4(0.);
 c=mix(c,T.rgb,T.a*opacity);
 c=mix(vec3(.026,.04,.07),c,fade);
 frag=vec4(c,1.);
}
