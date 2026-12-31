"""CC0 glass/curtain artwork for a shared three-style facade pane atlas.
Run from anywhere: python3 tools/surfaces/window_pane_variants.py.
RGB sRGB; no alpha. Each 128x128 slot has a 4px duplicated guard.
No logo, photo or external asset. No engine code.
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT=Path(__file__).resolve().parents[2]
F=ROOT/'base/textures/facade'
N=120
Y,X=np.mgrid[0:N,0:N]/(N-1)
rng=np.random.default_rng(427)

def noise(k):
    a=rng.random((k,k)).astype(np.float32)
    return np.asarray(Image.fromarray(a).resize((N,N),Image.Resampling.BICUBIC))-.5

def rgb(g,c):
    return g[...,None]+np.array(c)
def blend(a,b,t):
    return a*(1-t[...,None])+b*t[...,None]
def smooth(a,b,q):
    t=np.clip((q-a)/(b-a),0,1)
    return t*t*(3-2*t)
def grain(a):
    return a+noise(35)[...,None]*3+noise(N)[...,None]*1.5
def bars(a):
    # Same five iron grille bars and lower crossbar as the existing window.
    # Central sash stays slightly wider and darker. All are baked into RGB.
    for pos in (1/6,2/6,3/6,4/6,5/6):
        dist=np.abs(X-pos)
        s=smooth(.019,.005,dist)
        a=blend(a,np.zeros_like(a)+(112,115,112),s*.85)
        dark=smooth(.019,.004,np.abs(X-pos-.014))
        a=blend(a,np.zeros_like(a)+(43,47,45),dark*.72)
    s=smooth(.018,.005,abs(Y-.75))
    a=blend(a,np.zeros_like(a)+(117,119,113),s*.86)
    return a

# Cloth behind glass: irregular folds and gathering along edge.
fold=np.cos((X*16.0+.16*np.sin(Y*4))*np.pi)*.5+.5
cloth=rgb(122 -38*fold + 12*(1-Y) + noise(5)*14,(37,31,20))
cloth=blend(cloth,rgb(42+12*(1-Y),(5,10,12)),smooth(.88,.97,X)*.75)
cloth=blend(cloth,np.zeros_like(cloth)+(37,43,46),smooth(.1,0,Y)*.25)
# Sky reflection: cool, muted, vertically soft silhouettes from an imaginary street.
sky=rgb(111-58*Y +noise(6)*10,(0,15,23))
cloud=np.maximum(0,noise(7)+.1)*16
sky+=cloud[...,None]*(1-Y[...,None])
roof=np.zeros_like(X)
for i,h in enumerate((.63,.51,.68,.33,.59,.44,.61)):
    m=(X>=i/7)&(X<(i+1)/7)
    roof[m]=h
shadow=smooth(-.017,.028,Y-roof)
sky=blend(sky,rgb(45+17*(1-Y)+noise(10)*7,(5,8,10)),shadow*.82)
# Partly slid open: left pane retains reflection, right reveals a dark room.
room=rgb(30-13*Y+noise(5)*9,(6,5,0))
room+=smooth(.12,.26,Y)[...,None]*smooth(.67,.50,Y)[...,None]*8
opening=smooth(.51,.55,X)
half=blend(sky,room,opening)
sash=smooth(.026,.008,abs(X-.54))
half=blend(half,np.zeros_like(half)+(125,124,109),sash)
neutral=rgb(102-39*Y+noise(5)*9,(0,1,2))
tiles=[bars(grain(t)) for t in (cloth,sky,half,neutral)]
atlas=Image.new('RGB',(512,128))
for i,t in enumerate(tiles):
    u=np.pad(np.clip(t,0,255).astype(np.uint8),((4,4),(4,4),(0,0)),mode='edge')
    atlas.paste(Image.fromarray(u),(i*128,0))
out=F/'window_pane_variants_c.webp'
atlas.save(out,quality=88,method=6)
# Reopen final bytes at native resolution; no transparent pixels.
atlas=Image.open(out)
assert atlas.size==(512,128) and atlas.mode=='RGB'
assert out.stat().st_size<=40000
print(out.name, atlas.size, atlas.mode, out.stat().st_size,'bytes')

# Preview using the actual existing near facade C/mask textures, not game
# rendering. Keep all non-glass pixels identical; simulate RGB replacement.
def preview(family,variant):
    src=Image.open(F/f'{family}_window_1024_c.webp').convert('RGB')
    a=np.asarray(src).copy()
    m=np.asarray(Image.open(F/f'{family}_window_1024_mask.webp').convert('RGB'))
    g=(m[:,:,1]>150)&(m[:,:,0]<65)
    yy,xx=np.where(g)
    l,r,t,b=xx.min(),xx.max()+1,yy.min(),yy.max()+1
    if variant is not None:
        pane=atlas.crop((variant*128+4,4,variant*128+124,124)).resize((r-l,b-t),Image.Resampling.LANCZOS)
        q=a[t:b,l:r]
        mask=g[t:b,l:r]
        q[mask]=np.asarray(pane)[mask]
        assert np.array_equal(a[~g],np.asarray(src)[~g])
    # Show facade with identical simulated base shading to approximate in-game
    # color multiplication (not a real reflected-sky/lighting render).
    a[g]=(a[g].astype(np.float32)*.68).astype(np.uint8)
    return Image.fromarray(a).resize((224,224),Image.Resampling.LANCZOS)
W,H=1450,710
sheet=Image.new('RGB',(W,H),'#e9edea'); d=ImageDraw.Draw(sheet)
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
try: f=ImageFont.truetype(font,23); title=ImageFont.truetype(font,32); small=ImageFont.truetype(font,18)
except OSError: f=ImageFont.truetype('DejaVuSans.ttf',23); title=ImageFont.truetype('DejaVuSans.ttf',30);small=ImageFont.truetype('DejaVuSans.ttf',18)
d.text((18,12),'Window pane variants / #427',font=title,fill='#192924')
d.text((18,56),'Original texture                         |   Three distinct window treatments',font=f,fill='#34443d')
for j,family in enumerate(('tile','stone')):
    y=118+j*275
    d.text((18,y),family.upper(),font=f,fill='#192924')
    for i,v in enumerate((None,None,None,0,1,2)):
        x=12+i*238
        sheet.paste(preview(family,v),(x,y+33))
        d.text((x+8,y+4),('BEFORE' if i==1 else '' if i<3 else ('CURTAIN','REFLECTION','HALF OPEN')[i-3]),font=small,fill='#31443d') if i!=0 else None
    d.line((723,y+25,723,y+258),fill='#53695c',width=3)
d.text((18,675),'Texture composite, not an in-game render. No geometry or material-mask changes.',font=small,fill='#45534b')
sheet.save(ROOT/'docs/shots/refine/427.jpg',quality=86,optimize=True)
