uniform vec3 eye, sun;
uniform mat4 lightVP;
uniform sampler2D noiseTex, lightTex, reflectTex;
uniform sampler2DShadow shadowTex;
uniform float night, seconds, mirror, refl, shRes;
uniform float dusk, leafCards;
uniform vec3 seasons; // blossom, autumn, snow. Summer is the complement.
float stable(vec2 xy){return textureLod(noiseTex,(floor(xy)+.5)/512.,0.).r;}
uniform vec2 res;
in vec3 point;
in vec4 paint;
out vec4 frag;
float noise2(vec2 p){return texture(noiseTex,p/512.).r;}
float fb(vec2 p){
  return .48*noise2(p)+.26*noise2(p*2.13)+.14*noise2(p*4.16)+.08*noise2(p*8.82)+.04*noise2(p*17.3);
}
vec3 sky(vec3 rd){
  float h=clamp(rd.z,0.,1.);
  float x=clamp(dot(rd,sun),0.,1.);
  float k=smoothstep(.0,1.,pow(h,.52));
  vec3 hor=mix(vec3(.94,.941,.884),vec3(1.,.69,.44),dusk);
  vec3 top=mix(vec3(.103,.462,.778),vec3(.233,.155,.464),dusk);
  vec3 col=mix(hor,top,k);
  col=mix(col,mix(vec3(.93,.93,.96),vec3(.35,.56,.73),k),.7*seasons.z);
  col+=seasons.x*vec3(.044,.006,.034)*(1.-k);
  col+=dusk*vec3(.22,.027,.08)*exp(-abs(h-.2)*5.);
  col=mix(col,mix(vec3(.185,.30,.43),vec3(.009,.023,.054),k),night);
  vec2 uv=vec2(rd.x,rd.y)/(h+.055)*1.58+vec2(33.73+.193*sin(seconds*.130899694),115.46-.119*cos(seconds*.130899694));
  float f=fb(uv);
  float d=smoothstep(.426,.69,f)*smoothstep(.008,.2,h);
  vec3 cloud=mix(vec3(1.,1.,.99),mix(vec3(1.,.578,.34),vec3(.67,.421,.567),smoothstep(.12,.62,h)),dusk);
  cloud=mix(cloud,vec3(.082,.116,.19),night);
  col=mix(col,cloud*(1.06-.23*smoothstep(.54,.83,f)),d*.94);
  float r=1.-x;
  float glow=.13*exp(-r*5.)+.37*exp(-r*47.)+.64*exp(-r*550.);
  col+=mix(vec3(1.,.96,.82),vec3(1.,.61,.21),dusk)*(1.-night)*glow*(1.-d*.76);
  col+=(1.-night)*vec3(1.,.87,.63)*(1.-smoothstep(.00022,.00029,r))*1.15;
  vec2 stars=rd.xy/(h+.5)*395.;
  float star=textureLod(noiseTex,(floor(stars)+.5)/512.,0.).g;
  col+=night*smoothstep(.04,.4,h)*smoothstep(.996,1.,star)*max(0.,1.-length(fract(stars)-.5)*2.)*.8;
  return col;
}
float shadowAt(vec3 P,vec3 n){
 vec3 uv=(lightVP*vec4(P+n*max(.056,545./shRes),1.)).xyz*.5+.5;
 if(max(abs(uv.x-.5),abs(uv.y-.5))>.498)return 1.;
 float t=1.03/shRes;
 float nd=max(.05,abs(dot(n,sun)));
 uv.z-=.00002+1.36*sqrt(max(0.,1.-nd*nd))/nd/shRes;
 float s=0.;
 for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)s+=texture(shadowTex,uv+vec3(vec2(float(i),float(j))*t,.0));
 return s/9.;
}
float seam(vec2 p,float edge){
 vec2 w=fwidth(p);vec2 a=abs(fract(p-.5)-.5)/max(w,vec2(.0001));
 vec2 f=1.-smoothstep(vec2(0.),vec2(1.),a-edge/max(w,vec2(.0001)));
 return max(f.x*(1.-smoothstep(.31,1.,w.x)),f.y*(1.-smoothstep(.31,1.,w.y)));
}
void main(){
 vec3 pos=point;
 vec3 rd=normalize(pos-eye);
 if(paint.a<-.5){frag=vec4(sky(normalize(point)),1.);return;}
 int id=int(round(paint.a*255.));
 if(id==12 && leafCards>.5)id=11;
 if(mirror>.5&&(point.z<.36||id==2))discard;
 float dist=length(pos-eye);
 vec3 n=normalize(cross(dFdx(pos),dFdy(pos)));
 if(dot(n,rd)>0.)n*=-1.;
 float up=clamp(n.z,0.,1.);
 float sh=shadowAt(point,n);
 float df=max(0.,dot(n,sun));
 vec3 c=paint.rgb;
 // World projection for roughness. Scales are fixed in model coordinates.
 vec2 proj=pos.xy+pos.z*vec2(.46,.84);
 if(id==5||id==11){
    float v=fb(proj*1.68);
    float leaf=noise2(proj*10.58);
    float distanceFade=1.-smoothstep(32.,106.,dist);
    if(id==11 && v*.59+leaf*.41<.41*distanceFade)discard;
    c*=vec3(.937,.978,.975)*(.68+.51*v+.28*leaf);
    c+=vec3(.095,.095,.024)*max(0.,leaf-.6);
 }
 if(id==12){float kf=1.-smoothstep(292.,850.,dist);vec2 p=vec2(abs(n.x)>.6?pos.y:pos.x,pos.z);vec2 q=fract(p/vec2(3.2,3.65));if(q.x<.72&&q.y<.62&&up<.3)c=mix(c,mix(vec3(.19,.33,.39),vec3(.68,.78,.8),.65*noise2(floor(p/vec2(3.2,3.65)))),.31+.69*kf);} if(id==6){
    float grain=noise2(pos.xy*9.74);
    float grassPatch=fb(pos.xy*.08);
    c*=vec3(.98,.99,.95)*(.62+.56*grassPatch+.32*grain);
 }
 if(id==0&&up>.92&&pos.z<1.35) {
    float grain=noise2(pos.xy*8.82);
    float stain=fb(pos.xy*.283);
    c*=.725+.32*grain+.233*stain;
    c*=1.-.06*smoothstep(.72,.93,noise2(proj*.023));
 }
 if(id==7||id==4) {
    c*=.933+.098*noise2(proj*6.49)+.036*noise2(proj*.096);
 }
 vec3 ss=mix(vec3(.54,.595,.693),vec3(.488,.426,.58),dusk);
 vec3 ls=mix(vec3(.91,.819,.682),vec3(.882,.457,.155),dusk);
 ss=mix(ss,vec3(.69,.76,.87),seasons.z*.68);
 ls=mix(ls,vec3(.78,.74,.64),seasons.z*.58);
 vec3 skyamb=ss*(.82+.22*up+.05*n.x);
 vec3 illum=skyamb+ls*sh*df;
 illum=mix(illum,vec3(.184,.253,.407)*(.74+up*.39)+.121*df*sh,night);
 float haze=1.-exp(-max(0.,dist-90.)*(.00054+dusk*.00004+night*.000085));
 float local=texture(lightTex,pos.xy/2048.).r*exp(-.086*max(0.,pos.z-1.));
 vec3 amber=vec3(1.,.678,.316);
 float lit=max(night,.0);
 if(id==6)c*=vec3(.98,.94,1.03)*(.85+.238*noise2(pos.xy*.047));
 if(id==7){c*=1.-.185*seam(pos.xy/2.6,.02);}
 if(id==4){
    vec2 tile=abs(n.z)>.6?pos.xy:vec2(abs(n.x)>.6?pos.y:pos.x,pos.z);
    c*=1.-.16*seam(tile/vec2(2.5,1.67),.014);
    c*=.966+.06*noise2(floor(tile/vec2(2.5,1.67))+.5);
 }
 if(id==5||id==11){
     c=mix(c,vec3(dot(c,vec3(.26,.61,.13)))*vec3(.95,1.04,.97),.27);
     float grace=.48+.32*n.z+.20*dot(n,sun);
     illum=mix(illum,vec3(.52,.63,.65)+ls*sh*grace,.58);
     illum+=vec3(.18,.203,.05)*pow(max(0.,dot(rd,sun)),3.)*sh;
 }
 // Weight the palettes, without changing topology or alpha across frames.
 float spring=seasons.x, autumn=seasons.y, winter=seasons.z;
 float summer=max(0.,1.-spring-autumn-winter);
 if(id==5||id==11){
    float patchiness=fb(pos.xy*.116+pos.z*.038);
    float v=smoothstep(.16,.68,c.g);
    vec3 bud=mix(vec3(.23,.48,.112),vec3(.62,.81,.22),v);
    float bloom=smoothstep(.46,.618,patchiness+.085*n.z+.052*noise2(proj*5.));
    bud=mix(bud,mix(vec3(.755,.32,.38),vec3(1.,.847,.855),v),bloom);
    float rust=smoothstep(.36,.68,patchiness);
    vec3 red=mix(vec3(.68,.156,.04),vec3(.99,.677,.12),rust)*(.61+.73*v);
    vec3 frost=mix(vec3(.085,.196,.19),vec3(.96,.974,1.),smoothstep(.21,.69,.63*up+.42*patchiness));
    c=summer*c+spring*bud+autumn*red+winter*frost;
    illum=mix(illum,vec3(.115,.191,.213)*(.78+up*.25),night);
 }
 if(id==6){
    float g=fb(proj*.19);
    vec3 field=c*(summer+spring*vec3(1.07,1.09,.94))+autumn*mix(c,vec3(.68,.498,.198),.53);
    c=field+winter*mix(vec3(.545,.628,.63),vec3(.94,.966,.99),smoothstep(.13,.64,g));
 }
 if(up>.72&&(id==0||id==4||id==7)){
    float lay=clamp(smoothstep(.72,.97,up)*(.68+.46*fb(pos.xy*.36)),0.,1.);
    float roof=smoothstep(1.1,2.9,pos.z);
    c=mix(c,vec3(.932,.961,.993),winter*lay*(.26+.73*roof));
 }
 if(id==7||id==0){
    float fleck=stable(proj*5.)*smoothstep(.65,.86,fb(proj*.39));
    c=mix(c,vec3(.879,.31,.057),autumn*fleck);
    c=mix(c,vec3(1.,.74,.8),spring*fleck);
 }
 vec3 col=c*illum;
 col+=local*lit*amber*(.19+c*.89);
 if(id==1||id==9){
    vec3 rr=reflect(rd,n);
    vec3 ref=sky(rr);
    vec2 wall=vec2(dot(pos.xy,vec2(.74,.92)),pos.z);
    float cell=noise2(floor(wall/vec2(2.33,3.15))+.5);
    col*=.77+.36*cell;
    ref*=.90+.09*cell;
    if(abs(rd.z)<.76) {
       float line=.095+.23*noise2(vec2(13.,floor(89.*atan(rr.x,rr.y))));
       ref=mix(ref,vec3(.245,.302,.316),.68*(1.-smoothstep(line-.024,line,rr.z)));
    }
    float f=pow(1.-abs(dot(rd,n)),2.);
    col=mix(col,ref,.141+.33*f+.20*smoothstep(-.14,.14,rr.z));
    float ran=noise2(floor(vec2((pos.x+pos.y)/4.8,pos.z/5.9))+.5);
    vec2 panel=vec2(abs(n.x)>.65?pos.y:pos.x,pos.z)/vec2(3.7,3.6);
    float chosen=stable(panel+vec2(141.,79.));
    float on=smoothstep(.697,.735,chosen);
    float lamp=length((fract(panel)-vec2(.5,.78))*vec2(1.,1.45));
    vec3 temp=mix(vec3(1.,.749,.416),vec3(.63,.814,1.),smoothstep(.46,.61,stable(panel)));
    col+=lit*on*temp*(.164+.73*exp(-lamp*7.)+2.92*exp(-lamp*lamp*583.));
 }
 if(id==14||id==15)col=mix(col,(id==14?vec3(1.,.7,.38):vec3(.6,.81,1.))*3.86,lit);
 if(id==3)col=mix(vec3(.99,.939,.83),vec3(2.46,1.724,.7),lit);
 if(id==8||id==10)col+=max(night,dusk*.0)*vec3(1.36,.88,.36);
 if(id==2){
   vec2 u=pos.xy*vec2(.32,1.62)+vec2(2.7*sin(seconds*.261799),1.44*cos(seconds*.261799));
   vec2 rip=vec2(fb(u),fb(u*1.2+43.4))-.5;
   vec3 wn=normalize(vec3(rip*.19,1.));
   vec3 reflected=reflect(rd,wn);
   vec3 env=sky(reflected);
   if(refl>.5){
      vec2 rUV=gl_FragCoord.xy/res+vec2(.021,.048)*rip;
      env=texture(reflectTex,clamp(rUV,vec2(.001),vec2(.999))).rgb;
   }
   col=mix(col,env,.29+.47*pow(1.-abs(rd.z),2.));
   col+=(1.-night)*vec3(1.,.738,.435)*pow(max(0.,dot(reflected,sun)),720.)*2.68;
   col+=vec3(.6,.94,1.)*smoothstep(.24,.36,rip.x)*.19;
 }
 haze=1.-(1.-haze)*exp(-winter*.0011*max(0.,dist-42.));
 vec3 air=mix(vec3(.817,.889,.92),vec3(1.,.634,.472),dusk);
 air=mix(air,vec3(.137,.204,.359),night);
 if(dist>730.)haze=mix(haze,1.,smoothstep(730.,2000.,dist)*.88);
 if(pos.z<-.5&&dist>1800.)air=sky(rd);
 col=mix(col,air,min(.99,haze));
 frag=vec4(max(col,vec3(0.)),1.);
}
