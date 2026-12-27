#!/usr/bin/env python3
"""Rebuild Taiwan street mailbox pair in metre / Y up / +Z front.
One primitive, vertex paint, no external textures or marks. CC0.
Usage: python mailbox_pair_geometry.py output.glb, then tools/bake.py.
"""
import math, json, struct, sys
import numpy as np

T=[]
def lin(h):
    a=[int(h[i:i+2],16)/255 for i in (1,3,5)]
    return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in a)+(1.,)

def poly(points, color, out):
    p=np.array(points,float); n=np.cross(p[1]-p[0],p[2]-p[0])
    if np.dot(n,out)<0: p=p[::-1]
    for i in range(1,len(p)-1):
        a,b,c=p[0],p[i],p[i+1]; n=np.cross(b-a,c-a); l=np.linalg.norm(n)
        if l>1e-9: T.append((np.array([a,b,c]),n/l,lin(color)))

def rect(x0,y0,x1,y1,z,c):
    poly([(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],c,(0,0,1))
def xy(points,z,x=0): return [(x+a,b,z) for a,b in points]
def ring(a,b,col,center):
    for i in range(len(a)):
        j=(i+1)%len(a); p=[a[i],a[j],b[j],b[i]]
        out=np.mean(p,axis=0)-center
        poly(p,col,out)
def bevel_box(x0,y0,z0,x1,y1,z1,b,col):
    # 8-corner horizontal polygon with chamfered vertical edges; top and bottom capped.
    corners=[(x0+b,z0),(x1-b,z0),(x1,z0+b),(x1,z1-b),(x1-b,z1),(x0+b,z1),(x0,z1-b),(x0,z0+b)]
    a=[(x,y0,z) for x,z in corners]; d=[(x,y1,z) for x,z in corners]
    center=np.array([(x0+x1)/2,(y0+y1)/2,(z0+z1)/2])
    ring(a,d,col,center);poly(d,col,(0,1,0)) # underground underside is invisible
def front_box(x0,y0,x1,y1,z0,z1,c):
    a=xy([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],z0)
    b=xy([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],z1)
    ring(a,b,c,np.mean(a+b,axis=0));poly(b,c,(0,0,1))
def surround(x,y0,y1,w0,w1,z0,z1,c,inside):
    # Outer face plate with visible folded perimeter; no back surfaces beneath plate.
    a=xy([(-w0,y0),(w0,y0),(w0,y1),(-w0,y1)],z0,x)
    b=xy([(-w1,y0+.009),(w1,y0+.009),(w1,y1-.009),(-w1,y1-.009)],z1,x)
    for i in range(4):
        k=(i+1)%4; poly([a[i],a[k],b[k],b[i]],c,(0,0,1))
    poly(b,inside,(0,0,1))

# Shared concrete plinth: bevel corners rather than flat rectangular block.
bevel_box(-.62,-.2,-.24,.62,.1,.24,.025,'#b4b1a8')
for x,col,deep,edge in [(-.3,'#2c6e4c','#1f5138','#347953'),(.3,'#b5352b','#86251e','#c14236')]:
    # Tapered pedestal retains original height and footprint.
    a=xy([(-.17,.1),(.17,.1),(.17,.32),(-.17,.32)],-.13,x)
    b=xy([(-.17,.1),(.17,.1),(.17,.32),(-.17,.32)],.13,x)
    for i in (1,3):
        j=(i+1)%4;poly([a[i],a[j],b[j],b[i]],deep,np.mean([a[i],a[j],b[j],b[i]],axis=0)-np.mean(a+b,axis=0))
    poly(b,deep,(0,0,1));poly(a,deep,(0,0,-1))
    # Pressed steel silhouette. 8 roof sectors; a small radius bevel on the front seam.
    def outline(w,base,roof):
        return [(-w,base),(w,base)]+[(w*math.cos(i*math.pi/8),1.22+roof*math.sin(i*math.pi/8)) for i in range(9)]
    outer=outline(.25,.32,.16); inner=outline(.238,.332,.148)
    rr=[xy(outer,-.2,x),xy(outer,.186,x),xy(inner,.2,x)]
    center=np.array([x,.8,0])
    # Smooth the cylindrical crown, while the rim/door folds retain hard normals.
    a,b=rr[0],rr[1]
    for i in range(len(a)):
        j=(i+1)%len(a);pts=[a[i],a[j],b[j],b[i]]
        n0=len(T);poly(pts,col,np.mean(pts,axis=0)-center)
        if 2<=i<=9:
            for k in range(n0,len(T)):
                p,n,c=T[k]
                ns=np.array([[(v[0]-x)/.25**2,(v[1]-1.22)/.16**2,0] for v in p])
                ns/=np.linalg.norm(ns,axis=1)[:,None]
                T[k]=(p,ns,c)
    ring(rr[1],rr[2],edge,center)
    poly(rr[0],col,(0,0,-1))
    # Actual rectangular opening in the front. The four skin panels leave the slot empty.
    l,r=x-.238,x+.238; sl,sr=x-.155,x+.155; y0,y1=1.095,1.154
    rect(l,.332,r,y0,.2,col);rect(l,y1,r,1.22,.2,col)
    rect(l,y0,sl,y1,.2,col);rect(sr,y0,r,y1,.2,col)
    poly(rr[-1][2:],col,(0,0,1))
    # Inset dark throat, with four folded interior walls (not a painted black rectangle).
    a=xy([(-.155,y0),(.155,y0),(.155,y1),(-.155,y1)],.2,x)
    b=xy([(-.145,y0+.008),(.145,y0+.008),(.145,y1-.008),(-.145,y1-.008)],.169,x)
    for i in range(4):
        j=(i+1)%4; p=[a[i],a[j],b[j],b[i]]
        poly(p,deep, np.array([x,(y0+y1)/2,.185])-np.mean(p,axis=0))
    poly(b,'#26282a',(0,0,1))
    # Rain lip: folded 3D hood with shaded underside; max depth remains inside .24m.
    front_box(x-.174,1.154,x+.174,1.181,.2,.237,deep)
    # Lower service door: inset seam + chamfered lid; offset hinges and lock.
    rect(x-.188,.415,x+.188,.805,.201,deep)
    surround(x,.427,.793,.176,.166,.203,.219,edge,col)
    for y in (.47,.721):
        front_box(x-.194,y,x-.175,y+.045,.201,.224,deep)
    # Lock is a raised, bevelled stamped tab, with two sloped sides.
    rect(x+.122,.586,x+.140,.633,.233,'#99a09f')
    poly([(x+.118,.586,.219),(x+.122,.586,.233),(x+.122,.633,.233),(x+.118,.633,.219)],'#99a09f',(-1,0,1))
    poly([(x+.140,.586,.233),(x+.144,.586,.219),(x+.144,.633,.219),(x+.140,.633,.233)],'#99a09f',(1,0,1))
    # Collection-time plate is a raised sheet, empty (no post office branding).
    surround(x,.875,1.032,.127,.117,.201,.213,deep,'#dcdad0')

# Flat triangle paint, original single material with no material parameters changed.
P=[]; N=[]; C=[]
for p,n,c in T:
    P.extend(p);N.extend(n if np.ndim(n)==2 else [n]*3);C.extend([c]*3)
P=np.asarray(P,dtype='<f4'); N=np.asarray(N,dtype='<f4'); C=np.asarray(C,dtype='<f4')
I=np.arange(len(P),dtype='<u2')
bb=bytearray(); views=[]; acc=[]
def add(a,typ,ct,mm=False):
    while len(bb)%4:bb.append(0)
    raw=a.tobytes(); views.append(dict(buffer=0,byteOffset=len(bb),byteLength=len(raw)));bb.extend(raw)
    d=dict(bufferView=len(views)-1,componentType=ct,count=len(a),type=typ)
    if mm:d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
    acc.append(d);return len(acc)-1
attrs={k:add(a,ty,ct,mm) for k,a,ty,ct,mm in [('POSITION',P,'VEC3',5126,True),('NORMAL',N,'VEC3',5126,False),('COLOR_0',C,'VEC4',5126,False)]}
idx=add(I,'SCALAR',5123)
g=dict(asset=dict(version='2.0',generator='meshmoor mailbox_pair_geometry'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0,name='mailbox_pair')],materials=[dict(name='paint',pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.85))],meshes=[dict(name='mailbox_pair',primitives=[dict(attributes=attrs,indices=idx,material=0)])],accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(bb))])
j=json.dumps(g,separators=(',',':')).encode();j+=b' '*(-len(j)%4);bb+=b'\x00'*(-len(bb)%4)
out=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(bb))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bb),b'BIN\0')+bb
open(sys.argv[1],'wb').write(out)
print(len(T),'triangles',len(out),'bytes',P.min(0),P.max(0))
