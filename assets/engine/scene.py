"""School-specific geometry is authored in this working copy, or in landmarks.py."""
from kit import *

def build():
    layout=cfg.get('layout',{})
    if layout:
        ground(layout.get('extent',[-1400,-850,1400,1900]),layout.get('lakes',[]))
        for method,fn in [('streets',street),('blocks',block),('tracks',track),('trees',tree)]:
            for item in layout.get(method,[]):fn(**item)
    if Path('landmarks.py').exists():
        import landmarks
        landmarks.build()
    else:
        raise ValueError('请按该校地图与实景创建 landmarks.py 的 build()，建造可辨认的主体地标。')

