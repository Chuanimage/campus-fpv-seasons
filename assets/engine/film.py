from settings import *
from sound import FF
import route as r
import subprocess,re
def movie(vertical):
    return out/(title+('_竖屏.mp4' if vertical else '_横屏.mp4'))
def dimensions(vertical):
    h=int(cfg['short_edge']);w=round(h*16/9)
    if h%2 or w%2:raise ValueError('视频宽高须为偶数')
    return (h,w) if vertical else (w,h)
def render(vertical):
    from render import Render
    r.vertical=vertical
    w,h=dimensions(vertical)
    dest=movie(vertical)
    part=Path('test')/dest.name
    renderer=Render(w,h,cfg['ss'],int(cfg['shadow']))
    cmd=[FF,'-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-r',str(r.H),'-s',f'{w}x{h}','-i','-','-i','mix.m4a','-map','0:v','-map','1:a',
         '-vf','vflip,scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
         '-c:v','libx264','-preset','fast','-threads','10','-crf','16.5','-g',str(r.H*2),'-c:a','copy','-movflags','+faststart',
         '-metadata','title='+title,'-metadata','comment=虚拟穿越机 · 校园艺术化近似建模',str(part)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        try:
            for i in range(r.frames):
                p.stdin.write(renderer.frame(i/r.H))
                if (i+1)%(r.H*4)==0: print(dest.name,i+1,r.frames,flush=True)
        finally:p.stdin.close()
    if p.returncode:raise RuntimeError('FFmpeg 编码失败')
    verify(vertical,part)
    out.mkdir(exist_ok=True,parents=True)
    part.replace(dest)
    print(dest)
def verify(vertical,file=None):
    w,h=dimensions(vertical)
    file=file or movie(vertical)
    log=subprocess.run([FF,'-hide_banner','-nostats','-i',str(file),'-vf','blackdetect=d=0.075,freezedetect=n=-45dB:d=0.15','-af','volumedetect','-f','null','-'],capture_output=True,check=True).stderr.decode('utf8','replace')
    Path('test',file.stem+'.log').write_text(log,'utf8')
    dur=re.search(r'Duration: (\d+):(\d+):([\d.]+)',log)
    if not dur:raise ValueError('未识别视频时长')
    total=3600*int(dur[1])+60*int(dur[2])+float(dur[3])
    count=re.findall(r'frame=\s*(\d+)',log)
    if (not count or int(count[-1])!=r.frames or abs(total-r.length)>.05
        or not all(x in log for x in [f'{w}x{h}',f'{r.H} fps','Audio: aac','Video: h264','max_volume:'])
        or any(x in log for x in ['black_start','freeze_start','max_volume: -inf'])):
        raise ValueError('成片检查失败，见 test 下的 FFmpeg 日志')
    def sound(f):
        return subprocess.check_output([FF,'-loglevel','error','-i',str(f),'-map','0:a:0','-ac','1','-ar','16000','-f','f32le','-'])
    if sound(file)!=sound('mix.m4a'):raise ValueError('音轨与选定混音不同')
    print(f'OK {w}×{h} / {r.frames} frames / {r.H} fps / {total:g}s / AAC')
def contact():
    import numpy as np
    seconds=cfg.get('cover_times') or np.linspace(.025,.973,9)*r.length
    idx=sorted({min(r.frames-1,max(0,round(s*r.H))) for s in seconds})
    if len(idx)!=9:raise ValueError('cover_times 需指定九个不同画面')
    select='+'.join('eq(n\\,%d)'%k for k in idx)
    subprocess.run([FF,'-v','error','-y','-i',str(movie(False)),'-vf','select='+select+',scale=540:304:flags=lanczos,tile=3x3:padding=6:color=white','-frames:v','1','-q:v','2',str(out/(title+'_预览.jpg'))],check=True)
if __name__=='__main__':render('--vertical' in sys.argv)

