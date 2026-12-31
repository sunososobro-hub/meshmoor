"""#445: spatial, metre-scale UVs on the existing hard-edged steel models.
Run as: python site_uv.py INPUT.glb OUTPUT.glb
No vertices, normals, colours, indices, materials, nodes or images are replaced.
UVs have one unit per metre and may be outside 0..1 (REPEAT sampling).
"""
import json, struct, sys
from pathlib import Path
import numpy as np

def parse(p):
    b=Path(p).read_bytes()
    magic,version,length=struct.unpack_from('<III',b)
    assert magic==0x46546c67 and version==2 and length==len(b)
    n,typ=struct.unpack_from('<II',b,12)
    assert typ==0x4e4f534a
    g=json.loads(b[20:20+n])
    m,typ=struct.unpack_from('<II',b,20+n)
    assert typ==0x004e4942 and 28+n+m==len(b)
    return g,b[28+n:]
def write(p,g,b):
    j=json.dumps(g,separators=(',',':')).encode(); j+=b' '*(-len(j)%4)
    b+=b'\0'*(-len(b)%4)
    Path(p).write_bytes(struct.pack('<IIIII',0x46546c67,2,28+len(j)+len(b),len(j),0x4e4f534a)+j+struct.pack('<II',len(b),0x004e4942)+b)
def acc(g,b,i):
    a=g['accessors'][i]; v=g['bufferViews'][a['bufferView']]
    dt={5120:'i1',5121:'u1',5123:'<u2',5126:'<f4'}[a['componentType']]
    nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
    assert not v.get('byteStride')
    return np.frombuffer(b,dtype=dt,count=a['count']*nc,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,nc)
def make(src,dst):
    g,b=parse(src); assert len(g['meshes'])==1 and len(g['meshes'][0]['primitives'])==1
    p=g['meshes'][0]['primitives'][0]; a=p['attributes']; assert 'TEXCOORD_0' not in a
    pos=acc(g,b,a['POSITION']).astype(np.float64); normals=acc(g,b,a['NORMAL']).astype(np.float64)
    uv=np.empty((len(pos),2),dtype='<f4')
    # Same frame for all vertices of a face: tangent in world metres,
    # V goes down in glTF UV space. No dominant-axis squashing of diagonals.
    for normal in np.unique(normals,axis=0):
        sel=np.all(normals==normal,axis=1)
        n=normal/np.linalg.norm(normal)
        ref=np.eye(3)[np.argmin(np.abs(n))]
        u=ref-n*np.dot(ref,n);u/=np.linalg.norm(u)
        v=np.cross(u,n)
        uv[sel]=np.column_stack((pos[sel]@u,pos[sel]@v))
    assert np.isfinite(uv).all()
    b=b[:g['buffers'][0]['byteLength']];b+=b'\0'*(-len(b)%4)
    ai=len(g['accessors']); bv=len(g['bufferViews']);raw=uv.tobytes()
    g['bufferViews'].append(dict(buffer=0,byteOffset=len(b),byteLength=len(raw),target=34962))
    g['accessors'].append(dict(bufferView=bv,componentType=5126,count=len(uv),type='VEC2'))
    a['TEXCOORD_0']=ai; b+=raw;g['buffers'][0]['byteLength']=len(b)
    write(dst,g,b)
def validate(src,dst):
    og,ob=parse(src);g,b=parse(dst)
    p=g['meshes'][0]['primitives'][0];oa=og['meshes'][0]['primitives'][0]['attributes']
    for name,i in oa.items(): assert np.array_equal(acc(og,ob,i),acc(g,b,p['attributes'][name])),name
    idx=acc(g,b,p['indices']).ravel(); assert np.array_equal(idx,acc(og,ob,og['meshes'][0]['primitives'][0]['indices']).ravel())
    assert g['nodes']==og['nodes'] and g['materials']==og['materials'] and g['scenes']==og['scenes']
    pos=acc(g,b,p['attributes']['POSITION']).astype(float); uv=acc(g,b,p['attributes']['TEXCOORD_0']).astype(float)
    minr=1e3;maxr=0;areas=[]
    for t in idx.reshape(-1,3):
        pp=pos[t]; uu=uv[t]
        d=pp[1:]-pp[0]; q=uu[1:]-uu[0]; gram=d@d.T
        # ratio of lengths of each triangle edge in UV metres vs real metres
        for i,j in [(0,1),(1,2),(2,0)]:
            length=np.linalg.norm(pp[i]-pp[j]); assert length>0
            r=np.linalg.norm(uu[i]-uu[j])/length;minr=min(minr,r);maxr=max(maxr,r)
        area=abs(np.linalg.det(q))/np.linalg.norm(np.cross(d[0],d[1]));areas.append(area)
    assert min(areas)>.999 and minr>.999 and maxr<1.001
    print(Path(src).name,'vertices',len(pos),'triangles',len(idx)//3,'draws 1->1','bytes',Path(src).stat().st_size,'->',Path(dst).stat().st_size,'edge ratio',minr,maxr,'area ratio',min(areas),max(areas),'UV range',uv.min(0),uv.max(0))
if __name__=='__main__':
    make(*sys.argv[1:]);validate(*sys.argv[1:])
