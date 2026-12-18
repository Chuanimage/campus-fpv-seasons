"""Create a private, school-specific working copy. Never update an old film in place."""
import argparse, json, re, shutil, sys
from pathlib import Path
from datetime import datetime
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('school')
p.add_argument('--campus',default='')
p.add_argument('--workspace',type=Path,default=Path.cwd())
p.add_argument('--audio',type=Path)
p.add_argument('--seconds',type=float,default=42)
p.add_argument('--fps',type=int,default=60)
p.add_argument('--offset',type=float,default=0.)
p.add_argument('--season',choices=['cycle','spring','summer','autumn','winter'],default='cycle')
p.add_argument('--light',choices=['day','cycle','sunset','night','dawn'],default='day')
p.add_argument('--lock-audio',action='store_true',help='Reuse an exact-duration prepared AAC .m4a')
p.add_argument('--demo', action='store_true',help='Isolated synthetic test course')
a=p.parse_args()
if a.lock_audio and (not a.audio or a.audio.suffix.lower()!='.m4a' or a.offset!=0):
    p.error('锁定音轨需提供等长的 AAC .m4a 且 offset 为 0')
def clean(s):
    return re.sub(r'[\x00-\x1f<>:"/\\|?*]','_',s.strip()).strip(' .')[:86]
school=clean(a.school)
campus=clean(a.campus)
if not school or a.seconds<=0 or a.fps<=0 or a.offset<0: p.error('校名、时长、帧率或音频起始时间无效')
if a.audio is not None and not a.audio.is_file():p.error('无法读取指定的配乐')
root=a.workspace.resolve()
title=clean('_'.join(filter(None,[school,campus,'FPV'])))
tag=title+'_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')
job=root/'work'/tag
out=root/'outputs'/tag
if out.exists() or job.exists():raise FileExistsError(tag)
shutil.copytree(Path(__file__).resolve().parents[1]/'assets'/'engine',job,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
(job/'test').mkdir()
(job/'refs').mkdir()
music=a.audio
filename=''
if music:
    filename='track'+music.suffix.lower()
    shutil.copyfile(music,job/filename)
cfg=dict(school=school,campus=campus,title=title,seconds=a.seconds,fps=a.fps,short_edge=1080,
         horizontal_fov_y=69,vertical_fov=99,ss=1.75,shadow=8192,
         audio=filename,offset=a.offset,source='custom' if a.audio else 'synth',
         clearance=.65,markers=[],jumps=[],reflections=[],rolls=[],splits=[],look=[],waypoints=[],
         sources=[],notes='',particles=True,season=a.season,light=a.light,lock_audio=a.lock_audio)
if a.demo:
    shutil.copyfile(Path(__file__).resolve().parents[1]/'assets'/'practice.py',job/'landmarks.py')
    cfg.update(short_edge=288,ss=1.2,shadow=1024,
        waypoints=[[a.seconds*i/8,0.,-62+i*15,2.9] for i in range(9)],
        markers=[[0,'练习场入口'],[a.seconds*.48,'花树步道'],[a.seconds*.87,'阅览楼']],
        notes='合成练习场，仅作引擎验证')
(job/'job.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2),'utf8')
print('PROJECT',job)
print('OUTPUT',out)
print('AUDIO',cfg['source'])
print('Next: research campus, complete job.json and landmarks.py, then run python pipeline.py preview.')

