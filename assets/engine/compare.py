'''Compare four seasons at a single original camera pose, under identical light.'''
import argparse
from settings import *
import route
from render import Render
from seasons import weather,S
from PIL import Image,ImageDraw
def compare(seconds):
    if not 0<=seconds<route.length:raise ValueError('Time outside shot')
    i=min(route.frames-1,round(seconds*route.H))
    before=weather[i].copy()
    r=Render(640,360,1.4,2048)
    sheet=Image.new('RGB',(1280,720))
    try:
        for k,(name,w) in enumerate(S.items()):
            weather[i,:3]=w
            frame=Image.frombytes('RGB',r.size,r.frame(i/route.H)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            pen=ImageDraw.Draw(frame)
            pen.rectangle((12,12,85,34),fill='#17202b')
            pen.text((23,17),name.upper(),fill='white')
            sheet.paste(frame,(640*(k%2),360*(k//2)))
    finally:weather[i]=before
    output=Path('test')/('seasons_%05d.jpg'%i)
    sheet.save(output,quality=93)
    print(output)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('seconds',type=float)
    compare(p.parse_args().seconds)
