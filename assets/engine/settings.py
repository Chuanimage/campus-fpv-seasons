import sys,os,json,re
from pathlib import Path
here=Path(__file__).resolve().parent
os.chdir(here)
if (here/'deps').is_dir():sys.path.insert(1,str(here/'deps'))
cfg=json.loads((here/'job.json').read_text('utf-8-sig'))
title=cfg['title']
if not title.strip(' .') or re.search(r'[\\/:*?"<>|\x00-\x1f]',title):raise ValueError('title 必须是安全的文件名')
out=here.parents[1]/'outputs'/here.name

