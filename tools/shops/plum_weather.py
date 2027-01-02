"""Low-cost weathering of the plum convenience shop (#406).
Re-spends triangles from fully covered box faces on planar colour gradients.
No texture, shader, material, node, or silhouette changes.
Run: python3 tools/shops/plum_weather.py && python3 tools/bake.py styles/taiwan/lowpoly/street/store_front_plum.glb
"""
import math
import numpy as np
import convenience
from build import Mesh, lin

class TrackedMesh(Mesh):
    def __init__(self):
        super().__init__()
        self.boxes = []
    def box(self, x0, y0, z0, x1, y1, z1, col):
        start = len(self.p) // 3
        super().box(x0, y0, z0, x1, y1, z1, col)
        self.boxes.append((start, len(self.p)//3, np.minimum((x0,y0,z0),(x1,y1,z1)), np.maximum((x0,y0,z0),(x1,y1,z1))))

def mesh():
    # Track only boxes in store coordinates. Nested scooter geometry is transformed later.
    convenience.Mesh = TrackedMesh
    m = convenience.store(convenience.PLUM)
    pts = np.array(m.p).reshape(-1,3,3)
    norms = np.array(m.n).reshape(-1,3,3)
    colors = np.array(m.c).reshape(-1,3,3)
    keep = np.ones(len(pts), dtype=bool)
    # A face is safe to remove only when all three corners, moved immediately
    # outward, are inside another opaque box. No sample-based visibility guesses.
    for i,(p,n) in enumerate(zip(pts,norms)):
        q=p+n*.0001
        for start,end,lo,hi in m.boxes:
            if start<=i<end or np.any(hi-lo<.0002): continue
            if np.all(q>=lo-1e-7) and np.all(q<=hi+1e-7):
                keep[i]=False;break

    print('covered faces:',sum(~keep))
    out=Mesh()
    def push(p,n,c):
        out.p.extend(p);out.n.extend(n);out.c.extend(c)
    def weather(p,n,c):
        x,y,z=p; u, v = (z, y) if abs(n[0])>.9 else (x,y)
        # Long, irregular bands of weathering, not per-vertex random noise.
        wave=(math.sin(u*2.9+.7)+.40*math.sin(u*6.1-1.4)+.27*math.sin(u*.85+v*2.3))/1.67
        if abs(n[1])>.9 and y<.08 and y>0:
            t=.70+.16*math.sin(x*1.5+z*.9)+.10*math.sin(z*3.1-x*.8)
            if z>0: t-=.09*math.exp(-((abs(x)-2.1)/.8)**2)
            return np.clip(c*t*np.array([1.02,1.0,.97]),0,1)
        if abs(n[1])>.9 and 3.91<y<3.96:
            t=.65+.20*math.sin(x*1.7+z*1.2)+.10*math.cos(z*2.6-x*.7)
            return np.clip(c*t,0,1)
        if abs(n[1])<.1 and np.allclose(c,lin(convenience.WALL),atol=.002):
            damp=max(0,1-(y-.06)/1.1); runoff=max(0,wave)*(.22*max(0,(y-.5)/3.4))
            t=.94-.42*damp-1.65*runoff-.09*math.cos(y*2+u)
            return np.clip(c*t*np.array([1.02,1.0,.94+.06*(1-damp)]),0,1)
        if np.allclose(c,lin(convenience.PLUM['main']),atol=.002):
            t=.91+.17*math.sin(u*1.4+v*.9)-.14*max(0,wave)
            return np.clip(c*t,0,1)
        if np.allclose(c,lin(convenience.GLASS),atol=.002):
            t=.62+.40*min(1,max(0,(y-.25)/2.35))+.12*math.cos(x*2.3+z)
            return np.clip(c*t*np.array([.90,1.04,1.10]),0,1)
        if np.allclose(c,lin(convenience.PLY),atol=.002):
            return np.clip(c*(.83+.13*math.sin(x*3+z+2*y)),0,1)
        if np.allclose(c,lin(convenience.FRAME),atol=.002) or np.allclose(c,lin(convenience.METAL),atol=.002):
            return np.clip(c*(.78+.15*math.sin(x*2.1+y*3.1+z)),0,1)
        return c

    # Split only the original giant rectangular surfaces. Same plane and footprint.
    # Order is chosen from original normals and corrected to preserve winding.
    groups=[]
    for axis,coord,lo,hi,nu,nv in [
        (2,-4,(-3.9,.06),(3.9,3.9),8,4),
        (0,-3.9,(.06,-4),(3.9,0),4,5),
        (0,3.9,(.06,-4),(3.9,0),4,5),
        (1,.06,(-4.3,-4.2),(4.3,2.95),7,6),
        (1,3.94,(-3.95,-4),(3.95,1.05),6,4),
    ]:
        axes=[j for j in range(3) if j!=axis]
        hit=[]
        for i,p in enumerate(pts):
            if not keep[i]:continue
            if all(abs(p[:,axis]-coord)<1e-6) and np.allclose(p[:,axes].min(0),lo,atol=1e-6) and np.allclose(p[:,axes].max(0),hi,atol=1e-6):
                hit.append(i)
        if len(hit)!=2: raise RuntimeError(('unexpected planar surface',axis,coord,hit))
        groups.append((axis,coord,axes,lo,hi,nu,nv,hit))
    # Budget: reduce grid density instead of exceeding original geometry.
    while sum(2*nu*nv-2 for _,_,_,_,_,nu,nv,_ in groups)>sum(~keep):
        i=max(range(len(groups)),key=lambda i:groups[i][5]*groups[i][6])
        a,b,c,d,e,nu,nv,h=groups[i]
        if max(nu,nv)<=2: raise RuntimeError('insufficient removed faces')
        groups[i]=(a,b,c,d,e,nu-1 if nu>=nv else nu,nv-1 if nv>nu else nv,h)
    for axis,coord,axes,lo,hi,nu,nv,hit in groups:
        keep[hit]=False;n=norms[hit[0],0];c=colors[hit[0],0]
        def pos(i,j):
            p=np.zeros(3);p[axis]=coord;p[axes]=np.array(lo)+(np.array(hi)-lo)*[i/nu,j/nv];return p
        for i in range(nu):
            for j in range(nv):
                quad=[pos(i,j),pos(i+1,j),pos(i+1,j+1),pos(i,j+1)]
                if np.dot(np.cross(quad[1]-quad[0],quad[2]-quad[0]),n)<0:quad=quad[::-1]
                for inds in ((0,1,2),(0,2,3)):
                    p=[quad[k] for k in inds];push(p,[n]*3,[weather(t,n,c) for t in p])
        print('grid',axis,coord,nu,nv)
    for i in np.flatnonzero(keep):
        p,n,c=pts[i],norms[i],colors[i];push(p,n,[weather(*t) for t in zip(p,n,c)])
    # Painted moisture marks and tar cracks using a few reassigned triangles.
    # No alpha, no new material; a gradient to the surrounding vertex colour.
    def stain(normal, points, color):
        n=np.array(normal,float)
        center=np.mean(points,axis=0)
        c=np.array(color)
        base=np.array(lin(convenience.WALL))
        for a,b in zip(points,points[1:]+points[:1]):
            tri=[np.array(a),np.array(b),center]
            if np.dot(np.cross(tri[1]-tri[0],tri[2]-tri[0]),n)<0:tri[0],tri[1]=tri[1],tri[0]
            push(tri,[n]*3,[weather(tri[0],n,base),weather(tri[1],n,base),c])
    # Localised damp under the side band; mottled, tapered rather than solid black lines.
    for side in (-1,1):
        for z,h,w in [(-3.65,.95,.19),(-2.05,1.28,.22),(-.84,.82,.15)]:
            x=side*3.902
            stain((side,0,0),[(x,2.99,z-w),(x,2.99,z+w),(x,2.55,z+w*.5),(x,2.99-h,z+.025),(x,2.72,z-w*.5)],lin('#88877b'))
    for x,h,w in [(-2.9,1.2,.32),(-.85,1.5,.24),(1.65,.8,.23),(3.0,1.35,.28)]:
        z=-4.002
        stain((0,0,-1),[(x-w,3.88,z),(x+w,3.88,z),(x+w*.45,3.3,z),(x+.03,3.88-h,z),(x-w*.6,3.36,z)],lin('#858477'))
    def crack(points):
        for (x,z),(u,v) in zip(points,points[1:]):
            d=np.array([u-x,v-z]);d=d/np.linalg.norm(d);side=np.array([-d[1],d[0]])*.012
            q=[np.array([x+side[0],.061,z+side[1]]),np.array([u+side[0],.061,v+side[1]]),np.array([u-side[0],.061,v-side[1]]),np.array([x-side[0],.061,z-side[1]])]
            for tri in ([q[0],q[1],q[2]],[q[0],q[2],q[3]]):
                if np.cross(tri[1]-tri[0],tri[2]-tri[0])[1]<0:tri[1],tri[2]=tri[2],tri[1]
                push(tri,[(0,1,0)]*3,[lin('#716b60')]*3)
    for path in [[(-.68,2.92),(-.48,2.52),(-.58,2.08),(-.22,1.73)],[(.1,2.35),(.46,2.0),(.43,1.65),(.86,1.12)],[(-3.93,2.70),(-3.70,2.37),(-3.78,1.98)]]:
        crack(path)
    assert len(out.p)<=len(m.p)
    assert np.allclose(np.min(out.p,axis=0),np.min(m.p,axis=0))
    assert np.allclose(np.max(out.p,axis=0),np.max(m.p,axis=0))
    print('triangles:',len(m.p)//3,'->',len(out.p)//3)
    return out

if __name__=='__main__':
    print(mesh().save('street','store_front_plum'))
