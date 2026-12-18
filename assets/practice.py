from kit import *
def build():
    ground()
    street([(0,-95),(0,74)],7,lanes=False)
    for i in range(18):
        for side in (-1,1):
            tree(side*(9+i%3),-55+7*i,7+i%4)
    for s in (-1,1):
        for y in (-30,12,54):
            block(32*s,y,18,34,5,angle=math.pi/2)
    block(0,86,75,18,5)
    g.group('阅览楼门廊')
    for x in [-10,-8,8,10]:
        g.box(x,75,6,1,4,11,'#e8dbc304')
    g.box(0,75,12,22,4,2.9,'#f2e6d304')
    label('阅览楼',0,72.95,12,1.65,2.1,'#905732')
