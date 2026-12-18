(async function(){
"use strict";
const data=/*DATA*/;
const canvas=document.getElementById("scene");
const g=canvas.getContext("webgl2",{alpha:false,antialias:true,powerPreference:"high-performance"});
if(!g)throw Error("请在 Chrome 或 Edge 中启用硬件加速后重新打开。此漫游需要 WebGL 2。");
const mobile=matchMedia("(pointer:coarse)").matches;
async function inflate(text){
  const binary=atob(text),buf=new Uint8Array(binary.length);
  for(let i=0;i<buf.length;i++)buf[i]=binary.charCodeAt(i);
  return new Uint8Array(await new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer());
}
const header="#version 300 es\nprecision highp float;\nprecision highp int;\nprecision highp sampler2D;\nprecision highp sampler2DShadow;\n";
function program(v,f){
  const p=g.createProgram();
  for(const [type,src] of [[g.VERTEX_SHADER,v],[g.FRAGMENT_SHADER,f]]){
    const sh=g.createShader(type);g.shaderSource(sh,header+src);
    g.compileShader(sh);
    if(!g.getShaderParameter(sh,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(sh));
    g.attachShader(p,sh);
  }
  g.bindAttribLocation(p,0,"pt");g.bindAttribLocation(p,1,"col");g.linkProgram(p);
  if(!g.getProgramParameter(p,g.LINK_STATUS))throw Error(g.getProgramInfoLog(p));
  return {p,u:{}};
}
const dp=program(data.depthV,data.depthF),model=program(data.vert,data.material),sky=program(data.quad,data.material);
const unit={noiseTex:0,shadowTex:1,lightTex:2,reflectTex:3,screenTex:4,depthTex:5,trailTex:6};
function use(p,vals){
  g.useProgram(p.p);
  for(const [k,v] of Object.entries(vals)){
    if(!(k in p.u))p.u[k]=g.getUniformLocation(p.p,k);
    let u=p.u[k];if(u===null)continue;
    if(k in unit)g.uniform1i(u,v);
    else if(typeof v==="number")g.uniform1f(u,v);
    else if(v.length===16)g.uniformMatrix4fv(u,false,v);
    else if(v.length===9)g.uniformMatrix3fv(u,false,v);
    else if(v.length===3)g.uniform3fv(u,v);
    else g.uniform2fv(u,v);
  }
}
const N=data.length;
async function upload(){
  const b=await inflate(data.geometry),packed=new ArrayBuffer(N*16),pos=new Float32Array(packed),col=new Uint8Array(packed);
  for(let j=0;j<3;j++){
    const start=j*4*N;
    let acc=0;
    for(let i=0;i<N;i++){
      const p=start+i;
      acc+=b[p]|b[p+N]<<8|b[p+N*2]<<16|b[p+N*3]<<24;
      pos[4*i+j]=acc/256;
    }
  }
  for(let i=0;i<N;i++){
    let j=Math.floor(i/3);
    for(let k=0;k<4;k++)col[16*i+12+k]=b[N*12+k*(N/3)+j];
  }
  const v=g.createBuffer();g.bindBuffer(g.ARRAY_BUFFER,v);g.bufferData(g.ARRAY_BUFFER,new Uint8Array(packed),g.STATIC_DRAW);
  g.enableVertexAttribArray(0);g.enableVertexAttribArray(1);
  g.vertexAttribPointer(0,3,g.FLOAT,false,16,0);g.vertexAttribPointer(1,4,g.UNSIGNED_BYTE,true,16,12);
  data.geometry=null;
}
const [packedAxes]=await Promise.all([inflate(data.axes),upload()]);
const axes=new Float32Array(packedAxes.buffer,packedAxes.byteOffset,packedAxes.byteLength/4);
data.axes=null;
function tex(i,w,h,internal,fmt,data,depth=false){
  const t=g.createTexture();g.activeTexture(g.TEXTURE0+i);g.bindTexture(g.TEXTURE_2D,t);
  const type=depth?g.UNSIGNED_INT:internal===g.RGBA16F?g.HALF_FLOAT:g.UNSIGNED_BYTE;
  g.texImage2D(g.TEXTURE_2D,0,internal,w,h,0,fmt,type,data);
  const wrap=i===0?g.REPEAT:g.CLAMP_TO_EDGE;
  g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_S,wrap);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_T,wrap);
  g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,data?g.LINEAR_MIPMAP_LINEAR:g.LINEAR);
  g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.LINEAR);
  if(data)g.generateMipmap(g.TEXTURE_2D);
  if(depth&&i===1)g.texParameteri(g.TEXTURE_2D,g.TEXTURE_COMPARE_MODE,g.COMPARE_REF_TO_TEXTURE);
  else if(depth){
    g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.NEAREST);
    g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.NEAREST);
  }
  return t;
}
let seed=714117;
const noise=Uint8Array.from({length:512*512*2},()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed>>>24;});
tex(0,512,512,g.RG8,g.RG,noise);
const shRes=Math.min(g.getParameter(g.MAX_TEXTURE_SIZE),mobile?2048:4096);
const shadow=tex(1,shRes,shRes,g.DEPTH_COMPONENT24,g.DEPTH_COMPONENT,null,true);
const sF=g.createFramebuffer();g.bindFramebuffer(g.FRAMEBUFFER,sF);
g.framebufferTexture2D(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,g.TEXTURE_2D,shadow,0);g.drawBuffers([g.NONE]);g.readBuffer(g.NONE);
if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)throw Error("显卡未能建立光照缓冲。请尝试更新浏览器。");
tex(2,2048,2048,g.R8,g.RED,await inflate(data.tLight));data.tLight=null;
const reflection=tex(3,640,480,g.RGBA8,g.RGBA,null);
const rF=g.createFramebuffer();g.bindFramebuffer(g.FRAMEBUFFER,rF);
g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,reflection,0);
const rDepth=g.createRenderbuffer();g.bindRenderbuffer(g.RENDERBUFFER,rDepth);g.renderbufferStorage(g.RENDERBUFFER,g.DEPTH_COMPONENT24,640,480);
g.framebufferRenderbuffer(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,g.RENDERBUFFER,rDepth);
const reflectionReady=g.checkFramebufferStatus(g.FRAMEBUFFER)===g.FRAMEBUFFER_COMPLETE;
g.enable(g.DEPTH_TEST);g.depthFunc(g.LEQUAL);
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],mul=(a,s)=>a.map(x=>x*s),norm=a=>mul(a,1/Math.hypot(...a));
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const basis=f=>{let r=norm([-f[1],f[0],0]);return [r,cross(f,r),f]};
const tr=rows=>rows[0].flatMap((_,i)=>rows.map(r=>r[i]));
function translate(v,p,z=0){return [...v,z-dot(v,p)]}
const rad=Math.PI/180,clamp=(x,a,b)=>Math.max(a,Math.min(x,b));
let previousSun=null,lightVP;
const drift=program(data.drift,data.driftF);
function updateSun(sun){
if(previousSun && sun.every((s,i)=>s===previousSun[i]))return;
previousSun=sun;
const lightAxes=basis(mul(sun,-1)).map((v,i)=>translate(mul(v,1/[data.radius,data.radius,2.5*data.radius][i]),data.center));
lightVP=tr([...lightAxes,[0,0,0,1]]);
g.bindFramebuffer(g.FRAMEBUFFER,sF);
g.viewport(0,0,shRes,shRes);
g.clear(g.DEPTH_BUFFER_BIT);
use(dp,{vp:lightVP});
g.drawArrays(g.TRIANGLES,0,N);
}

// Render color and sampleable depth at native size, then integrate motion at half size.
let post=null,targets=null;
const hdr=!mobile&&!!g.getExtension("EXT_color_buffer_float");
try{post=program(data.quad,data.webPost)}
catch(err){console.warn("运动模糊不可用，改用直接绘制。",err)}
function freeTargets(){
  if(!targets)return;
  g.bindFramebuffer(g.FRAMEBUFFER,null);
  for(const f of targets.buffers)g.deleteFramebuffer(f);
  for(const t of targets.textures)g.deleteTexture(t);
  targets=null;
}
function resizeTargets(){
  if(!post)return;
  const W=canvas.width,H=canvas.height;
  if(targets&&targets.W===W&&targets.H===H)return;
  freeTargets();
  for(const format of hdr?[g.RGBA16F,g.RGBA8]:[g.RGBA8]){
    try{
      const w=Math.ceil(W/2),h=Math.ceil(H/2);
      targets={W,H,w,h,textures:[],buffers:[]};
      function makeTexture(...args){
        const t=tex(...args);
        if(!t)throw Error("纹理分配失败");
        targets.textures.push(t);
        return t;
      }
      function framebuffer(color,depth){
        const f=g.createFramebuffer();
        if(!f)throw Error("缓冲分配失败");
        targets.buffers.push(f);
        g.bindFramebuffer(g.FRAMEBUFFER,f);
        const attach=(point,t)=>g.framebufferTexture2D(g.FRAMEBUFFER,point,g.TEXTURE_2D,t,0);
        attach(g.COLOR_ATTACHMENT0,color);
        if(depth)attach(g.DEPTH_ATTACHMENT,depth);
        if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)throw Error("不支持后处理缓冲");
        return f;
      }
      const color=makeTexture(4,W,H,format,g.RGBA,null);
      const depth=makeTexture(5,W,H,g.DEPTH_COMPONENT24,g.DEPTH_COMPONENT,null,true);
      targets.main=framebuffer(color,depth);
      targets.blur=framebuffer(makeTexture(6,w,h,format,g.RGBA,null));
      g.bindFramebuffer(g.FRAMEBUFFER,null);
      return;
    }catch(err){
      freeTargets();
      if(format===g.RGBA8){
        post=null;
        console.warn("运动模糊不可用，改用直接绘制。",err);
      }
    }
  }
}

// Interpolate the authored local frame, including through vertical dives and flips.
// Re-orthogonalize around the look direction using both side and up hints.
let aspect,portrait;
function cameraAt(index){
  const frames=data.tourFrames,count=frames.length;
  const n=Math.min(count-1,Math.max(0,index)),i=Math.floor(n),j=Math.min(i+1,count-1),t=n-i;
  const mix=(a,b)=>a+t*(b-a);
  const sample=k=>mix(frames[i][k],frames[j][k]);
  const eye=[sample(0),sample(1),sample(2)];
  const axis=k=>mix(axes[9*i+k],axes[9*j+k]);
  const w=norm([axis(6),axis(7),axis(8)]);
  const hint=cross([axis(3),axis(4),axis(5)],w).map((v,k)=>v+axis(k));
  const proj=dot(hint,w);
  const r=norm(hint.map((v,k)=>v-proj*w[k])),u=cross(w,r);
  const vertical=sample(6),fov=mixFov(vertical,portrait);
  const half=Math.tan(fov*rad*.5),near=Math.max(.15,.012*eye[2]),far=10000;
  const a=(far+near)/(far-near),b=-2*far*near/(far-near);
  const vp=tr([translate(mul(r,1/(half*aspect)),eye),translate(mul(u,1/half),eye),
    translate(mul(w,a),eye,b),translate(w,eye)]);
  const X=mul(r,half*aspect),Y=mul(u,half);
  // Analytic inverse of the positive-forward perspective matrix, column major.
  const inv=[...X,0,...Y,0,...mul(eye,1/b),1/b,...w.map((v,k)=>v-eye[k]*a/b),-a/b];
  return {eye,vp,rays:[...X,...Y,...w],inv};
}
function mixFov(fov,p){return fov+(data.verticalFov-fov)*p}
function multiply(A,B){
  const C=new Array(16);
  for(let j=0;j<16;j+=4)for(let i=0;i<4;i++)
    C[j+i]=A[i]*B[j]+A[i+4]*B[j+1]+A[i+8]*B[j+2]+A[i+12]*B[j+3];
  return C;
}
const identity=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1];
function composite(back){
  const {W,H,w,h,blur}=targets;
  g.disable(g.DEPTH_TEST);
  g.bindFramebuffer(g.FRAMEBUFFER,blur);
  g.viewport(0,0,w,h);
  // Do not sample texture 6 while writing to it.
  use(post,{screenTex:4,depthTex:5,trailTex:4,back,blurPass:1});
  g.drawArrays(g.TRIANGLES,0,3);
  g.bindFramebuffer(g.FRAMEBUFFER,null);
  g.viewport(0,0,W,H);
  use(post,{screenTex:4,depthTex:5,trailTex:6,back,blurPass:0});
  g.drawArrays(g.TRIANGLES,0,3);
  g.enable(g.DEPTH_TEST);
}
function draw(seconds){
  const index=seconds>=data.duration?data.tourFrames.length-1:seconds*data.fps;
  const {eye,vp,rays,inv}=cameraAt(index);
  const w=data.weather[Math.min(data.weather.length-1,Math.max(0,Math.round(index)))];
  const seasons=w.slice(0,3),dusk=w[3],night=w[4],sun=w.slice(5);
  updateSun(sun);
  const water=reflectionReady&&data.water.some(([a,b])=>seconds>=a&&seconds<=b);
  function pass(m){
    const V=vp.slice(),B=rays.slice(),E=eye.slice();
    if(m){
      for(let j=0;j<4;j++){V[12+j]+=.71*V[8+j];V[8+j]*=-1}
      for(let j=2;j<9;j+=3)B[j]*=-1;
      E[2]=.71-E[2];
    }
    g.activeTexture(g.TEXTURE3);g.bindTexture(g.TEXTURE_2D,m?null:reflection);
    g.bindFramebuffer(g.FRAMEBUFFER,m?rF:targets?targets.main:null);
    const width=m?640:canvas.width,height=m?480:canvas.height;
    g.viewport(0,0,width,height);
    g.clear(g.COLOR_BUFFER_BIT|g.DEPTH_BUFFER_BIT);
    const vals={...unit,reflectTex:m?0:3,seconds,eye:E,lightVP,sun,shRes,seasons,dusk,night,leafCards:data.leafCards,
      mirror:+m,refl:+(water&&!m),res:[width,height],vp:V,rays:B};
    use(model,vals);g.drawArrays(g.TRIANGLES,0,N);
    use(sky,vals);g.drawArrays(g.TRIANGLES,0,3);
  }
  if(water)pass(true);
  pass(false);
  if(data.particles && seasons[0]+seasons[1]+seasons[2]>.001){
    g.enable(g.BLEND);g.blendFunc(g.SRC_ALPHA,g.ONE_MINUS_SRC_ALPHA);g.depthMask(false);
    use(drift,{vp,eye,sideAxis:norm(rays.slice(0,3)),upAxis:norm(rays.slice(3,6)),seasons,seconds,night});
    g.drawArrays(g.TRIANGLES,0,(seasons[2]>.001?10200:1400)*6);
    g.depthMask(true);g.disable(g.BLEND);
  }
  if(targets){
    // Track time, not the previous display refresh. Seeking never smears across the jump.
    const back=playing&&!dragging?multiply(cameraAt(index-1).vp,inv):identity;
    composite(back);
  }
}

const el=id=>document.getElementById(id);
const fly=el("fly"),dock=el("dock"),toggle=el("flyPause"),seek=el("seek");
const volume=el("flySound"),full=el("fullscreen");
const sound=new Audio();
sound.preload="auto";
sound.loop=false;
sound.volume=.82;
const duration=data.duration;
// Account for encoder padding on browsers that include it in the MP3 duration.
const audioScale=()=>Number.isFinite(sound.duration)&&sound.duration>0?sound.duration/duration:1;
seek.max=duration;
let position=0,playing=false,started=false,dragging=false,silent=false;
let offset=0,anim=0,hideTimer=0,failed=false;
const label=(button,text,key)=>{
  button.title=text+(key?"（"+key+"）":"");
  button.setAttribute("aria-label",text);
};
function wake(){
  clearTimeout(hideTimer);
  document.body.classList.remove("idle");
  if(playing&&!dragging){
    hideTimer=setTimeout(()=>document.body.classList.add("idle"),1600);
  }
}
function buttons(){
  const end=!playing&&!dragging&&position>=duration;
  const icon=playing?"#pause":end?"#replay":"#start";
  const name=playing?"暂停":end?"重播":"播放";
  fly.hidden=started&&!end;
  dock.hidden=!started;
  for(const btn of [fly,toggle]){
    label(btn,name,"空格");
    btn.querySelector("use").setAttribute("href",icon);
  }
  wake();
}
function volumeIcon(){
  const muted=sound.muted||silent;
  label(volume,silent?"音频不可用":muted?"开启声音":"静音","M");
  volume.disabled=silent;
  el("volumeMark").setAttribute("d",muted?"M16 9l6 6M22 9l-6 6":"M16 8q4 4 0 8M19 5q7 7 0 14");
}
function silentMode(){
  if(silent)return;
  silent=true;
  sound.pause();
  offset=performance.now()-position*1000;
  volumeIcon();
}
sound.addEventListener("error",silentMode);
sound.src="data:audio/mpeg;base64,"+data.audio;
data.audio=null;
function resumeSound(){
  offset=performance.now()-position*1000;
  if(silent)return;
  sound.currentTime=position*audioScale();
  sound.play().catch(err=>{if(err.name!=="AbortError")silentMode()});
}
function requestDraw(){
  if(!anim&&!failed)anim=requestAnimationFrame(tick);
}
function setPlaying(on){
  if(failed)return;
  started=true;
  if(on&&position>=duration)position=0;
  playing=on;
  if(playing&&!dragging)resumeSound();
  else sound.pause();
  buttons();
  requestDraw();
}
function seekTo(seconds){
  started=true;
  position=clamp(seconds,0,duration);
  if(playing&&!dragging&&position>=duration)setPlaying(false);
  offset=performance.now()-position*1000;
  if(!dragging&&!silent)sound.currentTime=position*audioScale();
  buttons();
  requestDraw();
}
function paint(){
  draw(position);
  if(!dragging)seek.value=position;
  seek.style.setProperty("--pct",(100*position/duration)+"%");
  const text=Math.floor(position)+" 秒，共 "+duration+" 秒";
  if(seek.getAttribute("aria-valuetext")!==text)seek.setAttribute("aria-valuetext",text);
}
function tick(){
  anim=0;
  if(playing&&!dragging){
    const clock=silent?(performance.now()-offset)/1000:sound.currentTime/audioScale();
    // Finish within one display refresh of the final sample. Some media backends reset
    // currentTime to zero before delivering the ended event.
    if(clock>=duration-.012 || (position>duration-1&&clock<.65)){
      position=duration;
      setPlaying(false);
    }else{
      position=clamp(clock,0,duration);
      requestDraw();
    }
  }
  paint();
}
function resize(){
  const width=Math.max(1,canvas.clientWidth),height=Math.max(1,canvas.clientHeight);
  const s=Math.min(window.devicePixelRatio||1,Math.sqrt((mobile?1550000:2900000)/(width*height)));
  canvas.width=Math.max(1,Math.round(width*s));
  canvas.height=Math.max(1,Math.round(height*s));
  aspect=canvas.width/canvas.height;
  portrait=clamp((16/9-aspect)/(16/9-9/16),0,1);
  resizeTargets();
}
window.addEventListener("resize",()=>{resize();requestDraw()});
sound.addEventListener("ended",()=>{
  if(playing&&!dragging&&!silent&&sound.ended){position=duration;setPlaying(false)}
});
fly.onclick=()=>setPlaying(true);
toggle.onclick=()=>setPlaying(!playing);
volume.onclick=()=>{sound.muted=!sound.muted;volumeIcon();wake()};
let revealOnly=false;
canvas.onpointerdown=e=>{
  revealOnly=e.pointerType==="touch"&&document.body.classList.contains("idle");
};
canvas.onclick=()=>{
  if(!revealOnly)setPlaying(!playing);
  revealOnly=false;
  wake();
};
seek.onpointerdown=e=>{
  if(!e.isPrimary||e.button!==0)return;
  dragging=true;
  seek.setPointerCapture(e.pointerId);
  sound.pause();
  wake();
};
seek.oninput=()=>seekTo(+seek.value);
function endDrag(){
  if(!dragging)return;
  dragging=false;
  setPlaying(playing&&position<duration);
}
seek.onlostpointercapture=endDrag;
seek.onpointercancel=endDrag;
seek.onpointerup=endDrag;
window.addEventListener("pointerdown",wake);
window.addEventListener("pointermove",wake,{passive:true});
document.addEventListener("focusin",wake);
document.addEventListener("visibilitychange",()=>{
  if(document.hidden&&playing)setPlaying(false);
});
function fullscreenIcon(){
  const active=!!document.fullscreenElement;
  label(full,active?"退出全屏":"全屏","F");
  full.querySelector("use").setAttribute("href",active?"#shrink":"#expand");
  wake();
}
if(document.fullscreenEnabled&&document.documentElement.requestFullscreen){
  full.hidden=false;
  full.onclick=async()=>{
    try{
      if(document.fullscreenElement)await document.exitFullscreen();
      else await document.documentElement.requestFullscreen();
    }catch{full.hidden=true}
  };
  document.addEventListener("fullscreenchange",fullscreenIcon);
  fullscreenIcon();
}
window.addEventListener("keydown",e=>{
  if(e.ctrlKey||e.metaKey||e.altKey||e.isComposing||dragging||failed)return;
  if(e.key==="Tab"){wake();return}
  if(e.code==="Space"||e.key===" "){if(!e.repeat)setPlaying(!playing)}
  else if(e.key==="ArrowRight"||e.key==="ArrowLeft"){
    const next=position+(e.key==="ArrowRight"?2:-2);
    seekTo(clamp(next,0,duration));
  }
  else if(["1","2","3"].includes(e.key)){
    if(!e.repeat){
      seekTo(data.jumps[Number(e.key)-1]);
      if(!playing)setPlaying(true);
    }
  }
  else if(e.key==="Home")seekTo(0);
  else if(e.key==="End")seekTo(duration);
  else if(e.key.toLowerCase()==="m"){if(!e.repeat)volume.click()}
  else if(e.key.toLowerCase()==="f"&&!full.hidden){if(!e.repeat)full.click()}
  else return;
  e.preventDefault();
  wake();
});
canvas.addEventListener("webglcontextlost",e=>{
  e.preventDefault();
  failed=true;
  playing=false;
  sound.pause();
  cancelAnimationFrame(anim);
  wake();
  window.fail("图形设备暂时不可用，请重新载入。");
});
resize();
paint();
volumeIcon();
buttons();
el("loader").hidden=true;
})().catch(err=>{
  console.error(err);
  window.fail("场景载入失败。"+String(err.message||err).slice(0,280));
});
