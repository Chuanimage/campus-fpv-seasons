'''Freeze an exported campus-fpv work directory. Read data only, never import old code.'''
from pathlib import Path
import argparse, shutil, hashlib, json, re, datetime
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('source',type=Path)
p.add_argument('--workspace',type=Path,default=Path.cwd())
p.add_argument('--season',choices=['cycle','spring','summer','autumn','winter'],default='cycle')
p.add_argument('--light',choices=['day','cycle','sunset','night','dawn'],default='day')
a=p.parse_args()
src=a.source.resolve(strict=True)
root=a.workspace.resolve()
if root.is_relative_to(src):p.error('工作区不能位于旧工作副本中')
cfg=json.loads((src/'job.json').read_text('utf-8-sig'))
files=['camera.json','basis.npy','campus.npz','groups.json','lights.json','mix.m4a']
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
hashes={n:digest(src/n) for n in files}
blue=hashes['camera.json']=='21b2755ab252fe1e003adaf5ff7f409f5889a1614da49d043f963cfff1114a1a' and hashes['basis.npy']=='0d3f8742368ea327851e0670efb14957448acaf93c405c51a5e8f5fb7166adef'
title=re.sub(r'[^\w.-]+','_',cfg['title']).strip(' .')[:64]+'_'+a.season+'_'+a.light
tag=title+'_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
job=root/'work'/tag
assets=Path(__file__).resolve().parents[1]/'assets'
shutil.copytree(assets/'engine',job,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
(job/'test').mkdir()
shutil.copyfile(assets/'locked_route.py',job/'route.py')
for key in files:
    dst='track.m4a' if key=='mix.m4a' else key
    shutil.copyfile(src/key,job/dst)
    if digest(job/dst)!=hashes[key]:raise RuntimeError('源文件发生变化，请重新创建工作副本')
cfg.update(title=title,locked=hashes,season=a.season,light=a.light,lock_audio=True,source='locked',offset=0,audio='track.m4a')
for k in ['light_keys','season_keys']:cfg.pop(k,None)
if blue:
    cfg.update(metres_per_unit=.57,leaf_cards=True,reverse_ranges=[[16.2,17.55],[27.7,29.2]])
    if a.light=='cycle':
        cfg['light_keys']=[[t/42,kind] for t,kind in [(16.14,'day'),(19.65,'sunset'),(26.22,'sunset'),(30.65,'night'),(34.84,'night'),(38.12,'dawn'),(41.86,'day')]]
(job/'job.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2),'utf8')
print('PROJECT',job)
print('OUTPUT',root/'outputs'/tag)
print('Locked camera, basis, model and audio. Gongqing blue-hour track:',blue)
