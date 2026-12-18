"""Run only inside an isolated job created by scripts/start.py."""
from settings import *
import argparse,subprocess,zipfile,hashlib
import numpy as np
import route as r
def model():
    if cfg.get('locked'):
        r.save()
        from inspect_path import check
        return check()
    from geometry import g
    import scene
    scene.build()
    if not any(g.groups.values()):raise ValueError('场景没有网格')
    for pieces in g.groups.values():
        for v,c in pieces:
            v[...,0]+=980
            v[...,1]=806-v[...,1]
            v[:,[1,2]]=v[:,[2,1]]
    g.pack()
    r.save()
    from inspect_path import check
    return check()
def run(*args):
    subprocess.run([sys.executable,*args],check=True)
def preview():
    from scout import scout
    times=np.unique(np.clip([*np.arange(.08,r.length,max(.5,r.length/36)),*[m[0] for m in r.markers],r.length-1/r.H],0,r.length-1/r.H))
    scout(times,'wide',False,358,5)
    scout(times,'tall',True,176,9)
def sourcezip():
    with zipfile.ZipFile(out/(title+'_工程源码.zip'),'w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        for f in here.iterdir():
            if f.is_file() and (f.suffix in {'.json','.py','.npz','.npy','.js','.html','.glsl','.txt','.md'} or f.name in {cfg['audio'],'mix.m4a','web.mp3'}):
                z.write(f,'work/'+here.name+'/'+f.name)
        if Path('assets').is_dir():
            for f in Path('assets').rglob('*'):
                if f.is_file():z.write(f,'work/'+here.name+'/'+f.as_posix())
        z.writestr('work/'+here.name+'/test/',b'')
    with zipfile.ZipFile(out/(title+'_工程源码.zip')) as z:
        if z.testzip() is not None:raise ValueError('工程压缩包校验失败')
def fingerprint():
    digest=hashlib.sha256()
    files=[f for f in here.iterdir() if f.is_file() and (f.suffix in {'.py','.glsl','.js','.html'} or f.name in {'job.json','campus.npz','basis.npy','camera.json','lights.json','metadata.json'})]
    for f in sorted(files):digest.update(f.read_bytes())
    return digest.hexdigest()
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('action',choices=['preview','build','finish','verify','extras'])
    ap.add_argument('--blender',default=r'blender.exe')
    args=ap.parse_args()
    Path('test').mkdir(exist_ok=True)
    stamp=Path('test/validated.sha256')
    if args.action in ('preview','build'):
        report=model()
        if args.action=='preview':preview()
        if report['issues']:raise SystemExit('请先修正 test/check.json 指出的问题')
        stamp.write_text(fingerprint(),'utf8')
        return
    if not stamp.exists() or stamp.read_text('utf8')!=fingerprint():raise SystemExit('工程有变动或尚未通过校验，请重新运行 preview')
    import film,web,sound,chart
    out.mkdir(parents=True,exist_ok=True)
    if args.action=='verify':
        if cfg.get('lock_audio') and Path('mix.m4a').read_bytes()!=Path(cfg['audio']).read_bytes():
            raise ValueError('Locked mix differs')
        for vertical in [True,False]:film.verify(vertical)
        if web.build(True)!=(out/(title+'.html')).read_bytes():raise ValueError('网页与当前模型/相机不同步')
        return
    if args.action=='finish':
        sound.make()
        run('film.py','--vertical')
        run('film.py')
    else:
        for vertical in [True,False]:film.verify(vertical)
    film.contact()
    chart.draw()
    web.build()
    run('export.py','--output',str(out),'--blender',args.blender)
    sourcezip()
    print('Verified exports',out)
if __name__=='__main__':main()

