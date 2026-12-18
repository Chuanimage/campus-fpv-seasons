"""Use the selected local track. If absent, generate a short original instrumental cue."""
from settings import *
import subprocess, wave, shutil
import imageio_ffmpeg
import numpy as np
import route
FF=imageio_ffmpeg.get_ffmpeg_exe()
def synth(path):
    sr=48000
    t=np.arange(round(route.length*sr))/sr
    outp=np.zeros_like(t)
    # 80 BPM, 6 s phrases. Soft broken triads, slow pad, kick and hat.
    rng=np.random.default_rng(33)
    chords=[[50,57,62,65,69],[46,53,58,62,65],[41,48,57,60,65],[48,55,60,64,67]]
    for i,start in enumerate(np.arange(0,route.length,.375)):
        ch=chords[(i//8)%4]
        off=round(start*sr);end=min(len(t),off+3*sr)
        u=t[off:end]-start
        def osc(n):return np.sin(2*np.pi*440*2**((n-69)/12)*u)
        cur=outp[off:end]
        cur+=.092*osc(ch[[2,3,4,3,2,4,3,1][i%8]]+12)*(1-np.exp(-u*145))*np.exp(-u*3.8)
        if i%8==0:
            cur+=np.sin(np.pi*u/3)**.64*(.10*osc(ch[0]-12)+.056*sum(osc(j) for j in ch[1:]))
        if i%2==0:
            cur+=.24*np.sin(2*np.pi*(54*u+2.4*(1-np.exp(-u*37))))*np.exp(-u*10)
        else:cur+=.038*rng.normal(size=len(u))*np.exp(-u*39)
    outp*=np.clip((route.length-t)/.35,0,1)
    with wave.open(str(path),'wb') as w:
        w.setparams((1,2,sr,0,'NONE','not compressed'))
        w.writeframes(np.int16(np.clip(outp,-.93,.93)*32767).tobytes())
def make():
    source=cfg['audio']
    if source:
        if not Path(source).is_file():raise FileNotFoundError(source)
    else:
        source='original.wav'
        synth(source)
    dst=Path('mix.m4a')
    if cfg.get('lock_audio'):
        shutil.copyfile(source,dst)
    else:
        subprocess.run([FF,'-loglevel','error','-y','-ss',str(cfg['offset']),'-i',str(source),'-vn','-t',str(route.length),'-ar','48000','-ac','2','-af','volume=-1.25dB','-c:a','aac','-b:a','256k',str(dst)],check=True)
    audio=subprocess.check_output([FF,'-v','error','-i',str(dst),'-ac','1','-ar','16000','-f','f32le','-'])
    if abs(len(audio)/64000-route.length)>.05 or not len(audio) or np.max(np.abs(np.frombuffer(audio,dtype='<f4')))<.0001:
        raise ValueError('音频时长不足或无声，调整 offset 或音源后重试')
    subprocess.run([FF,'-loglevel','error','-y','-i',str(dst),'-c:a','libmp3lame','-b:a','192k','web.mp3'],check=True)

