"""CC0 original modular Taiwanese temple assets. Blender 4.3, +Z glTF front.
Run from repo root: blender -b -t 8 -P tools/temple/batch440.py -- [--render-only]
Reuse existing CC0 wood/clay/concrete/brick/metal surfaces and guest_2 head and hands_human hands.
No other assets are modified. Blender coordinates in assembly: X right, -Y front, Z up.
"""
import bpy, math, os, sys, json, struct, random
from mathutils import Vector
from pathlib import Path
from math import sin,cos,pi
ROOT=Path.cwd()
OUT=ROOT/'styles/taiwan/realistic/temple'
REF=ROOT/'ref'
TEX=ROOT/'base/textures'
TMP=ROOT/'temp440'
TMP.mkdir(exist_ok=True); OUT.mkdir(parents=True,exist_ok=True)
random.seed(440)
def source(rel): 
    orig=ROOT/rel
    return orig if orig.exists() else REF/Path(rel).name
# Material base maps are tinted in sRGB, derived from existing public-domain surfaces.
SURF={
 'stone':('facade/granite_wall_1024_c.webp','facade/granite_wall_1024_n.webp',(.79,.77,.71),.82,0,'granite_wall'),
 'granite':('facade/granite_wall_1024_c.webp','facade/granite_wall_1024_n.webp',(.82,.83,.82),.76,0,'granite_wall'),
 'brick':('facade/brick_tile_wall_1024_c.webp','facade/brick_tile_wall_1024_n.webp',(.72,.40,.30),.86,0,'brick_tile_wall'),
 'cream':('surface/concrete_c.jpg','surface/concrete_n.jpg',(1.20,1.16,1.02),.84,0,'concrete'),
 'redwood':('surface/wood_raw_1024_c.webp','surface/wood_raw_1024_n.webp',(.78,.35,.29),.67,0,'wood_raw'),
 'darkwood':('surface/wood_raw_1024_c.webp','surface/wood_raw_1024_n.webp',(.37,.28,.23),.66,0,'wood_raw'),
 'bamboo':('surface/wood_raw_1024_c.webp','surface/wood_raw_1024_n.webp',(1.12,.9,.57),.64,0,'wood_raw'),
 'tile':('surface/clay_1024_c.webp','surface/clay_1024_n.webp',(.85,.57,.38),.86,0,'clay'),
 'gold':('surface/metal_smooth_1024_c.webp','surface/metal_smooth_1024_n.webp',(.87,.61,.25),.46,.8,'metal_smooth'),
 'bronze':('surface/metal_smooth_1024_c.webp','surface/metal_smooth_1024_n.webp',(.55,.39,.19),.54,.8,'metal_smooth'),
 'redcup':('surface/wood_raw_1024_c.webp','surface/wood_raw_1024_n.webp',(.72,.21,.15),.64,0,'wood_raw'),
 'gilt':('surface/metal_smooth_1024_c.webp','surface/wood_raw_1024_n.webp',(.76,.63,.39),.57,.43,'gilded_wood'),
 'robe':('surface/wood_raw_1024_c.webp','surface/wood_raw_1024_n.webp',(.87,.75,.58),.68,.23,'wood_raw'),
 'cupwood':('surface/wood_raw_1024_c.webp','surface/wood_raw_1024_n.webp',(.65,.53,.38),.76,0,'wood_raw'),
 'rope':('surface/fabric_plain_1024_c.webp','surface/fabric_plain_1024_n.webp',(.62,.49,.34),.88,0,'fabric_plain'),
}
# Use bpy image IO for a self-contained Blender script, pixels are linear for sRGB textures.
M={}
def mat(key,lod=0):
    k=key,lod
    if k in M and M[k].name in bpy.data.materials: return M[k]
    c,n,tint,rough,metal,sid=SURF[key]
    m=bpy.data.materials.new(key); m.use_nodes=True
    m['surface_id']=sid; m['surface_mode']='PBR'; m['source']='base/textures/'+c
    nodes=m.node_tree.nodes; links=m.node_tree.links; p=nodes.get('Principled BSDF')
    p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    for role,file in [('c',c),('n',n)]:
        size=512 if key=='brick' and role=='c' and lod==0 else (256,128,64)[lod]
        # Color and normal maps are derived/resized from original CC0 textures.
        # Preprocessed by Blender via pixels; use JPEG for compact embedded images.
        dst=TMP/f'{key}_{lod}_{role}.jpg'
        if not dst.exists():
            orig=bpy.data.images.load(str(source('base/textures/'+file)),check_existing=False)
            if role=='n': orig.colorspace_settings.name='Non-Color'
            if key=='granite':
                # isolate a solid stone block (no mortar lines) for round column.
                import numpy as np
                ow,oh=orig.size[:];raw=np.empty(ow*oh*4,dtype=np.float32);orig.pixels.foreach_get(raw)
                raw=raw.reshape(oh,ow,4)[20:235,20:235,:].copy()
                crop=bpy.data.images.new('granite_cropped',width=215,height=215,alpha=False)
                crop.colorspace_settings.name=orig.colorspace_settings.name;crop.pixels.foreach_set(raw.ravel());bpy.data.images.remove(orig);orig=crop
            orig.scale(size,size)
            if role=='c':
                import numpy as np
                px=np.empty(size*size*4,dtype=np.float32);orig.pixels.foreach_get(px)
                px=px.reshape(-1,4);px[:,:3]*=np.array(tint)**2.2
                if key=='brick':
                    # Original masonry base map supplies joint mask; color body and grout separately.
                    # Source is pale masonry; retain its vein and grout contrast instead of tinting mortar red.
                    intensity=px[:,:3].mean(1)
                    # recover linear luminance prior to brick tint
                    intensity/=np.mean(np.array(tint)**2.2)
                    mortar=np.clip((.83-intensity)*7.6,0,1).reshape(-1,1)
                    brick=np.array((.63,.31,.21))*(.61+.48*intensity.reshape(-1,1))
                    joint=np.array((.61,.56,.48))*(.70+.30*intensity.reshape(-1,1))
                    px[:,:3]=brick*(1-mortar)+joint*mortar
                # Multiscale original procedural wear mask layered onto appropriate library surface.
                if key in ('redwood','redcup','gilt','robe','tile','brick'):
                    yy,xx=np.mgrid[:size,:size]/size
                    pat=(np.sin(xx*71.2+np.sin(yy*19)*2)+np.sin(yy*61.1+np.sin(xx*17)*2)+np.sin((xx+yy)*127))/3
                    noise=np.random.default_rng(440).random((size,size))
                    wear=np.clip((pat+.25*noise-.5)*2.2,0,1).reshape(-1,1)
                    target=np.array((.26,.19,.12) if key in ('gilt','robe') else (.32,.24,.16))
                    strength=.20 if key=='gilt' else (.63 if key in ('redcup','redwood') else .22)
                    px[:,:3]=px[:,:3]*(1-wear*strength)+target*wear*strength
                    px[:,:3]*=(.94+.11*noise.reshape(-1,1))
                px[:,:3]=np.clip(px[:,:3],0,1);orig.pixels.foreach_set(px.ravel())
            orig.filepath_raw=str(dst);orig.file_format='JPEG';orig.save();bpy.data.images.remove(orig)
        im=bpy.data.images.load(str(dst),check_existing=True)
        if role=='n': im.colorspace_settings.name='Non-Color'
        t=nodes.new('ShaderNodeTexImage');t.image=im
        if role=='c': links.new(t.outputs['Color'],p.inputs['Base Color'])
        else:
            b=nodes.new('ShaderNodeNormalMap');b.inputs['Strength'].default_value=.16 if key=='gilt' else .65
            links.new(t.outputs['Color'],b.inputs['Color']);links.new(b.outputs['Normal'],p.inputs['Normal'])
    M[k]=m;return m
def mesh(name,vs,fs,material,uv=None,smooth=False):
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
    o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o)
    o.data.materials.append(material)
    u=me.uv_layers.new()
    for p in me.polygons:
        p.use_smooth=smooth
        for j in p.loop_indices:
            i=me.loops[j].vertex_index
            u.data[j].uv=uv[i] if uv else ((vs[i][0]+vs[i][1]*.3)*.55,vs[i][2]*.55+vs[i][1]*.23)
    return o
def activate(o):
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
def box(name,loc,dim,m,bevel=0,rot=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=dim;o.rotation_euler[2]=rot
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(m)
    # Project per face in physical units, rather than Blender cube's packed UV atlas.
    for poly in o.data.polygons:
        a=max(range(3),key=lambda j:abs(poly.normal[j]))
        u,v=((1,2) if a==0 else ((0,2) if a==1 else (0,1)))
        factor=.38 if m.name.startswith(('brick','stone','cream')) else (2.5 if m.name.startswith(('wood','redwood','darkwood','bamboo')) else 1.0)
        for li in poly.loop_indices:
            co=o.data.vertices[o.data.loops[li].vertex_index].co
            o.data.uv_layers.active.data[li].uv=(co[u]*factor,co[v]*factor)
    if bevel:
        mod=o.modifiers.new('soft_edges','BEVEL');mod.width=bevel;mod.segments=1
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return o
def cyl(name,a,b,r,m,n=12,r2=None):
    a,b=Vector(a),Vector(b);v=b-a
    bpy.ops.mesh.primitive_cone_add(vertices=n,radius1=r,radius2=r if r2 is None else r2, depth=v.length,location=(a+b)/2)
    o=bpy.context.object;o.name=name;o.rotation_euler=v.to_track_quat('Z','Y').to_euler();o.data.materials.append(m)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o
def ell(name,loc,sc,m,n=16,rings=8):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=n,ring_count=rings,location=loc);o=bpy.context.object;o.name=name;o.scale=sc;o.data.materials.append(m)
    for p in o.data.polygons:p.use_smooth=True
    return o
def loft(name,rings,m,n=24,folds=0,cap=True):
    # rings (cx,cy,z,rx,ry,amplitude) contour loft with angular drapery
    vs=[];uv=[]
    for j,(x,y,z,rx,ry,amp) in enumerate(rings):
        for i in range(n):
            a=2*pi*i/n
            d=1+amp*(sin(folds*a+.2*j)+.35*sin((folds+3)*a-.35*j)) if folds else 1
            vs.append((x+rx*d*cos(a),y+ry*d*sin(a),z));uv.append((i/n,j/(len(rings)-1)))
    fs=[]
    for j in range(len(rings)-1):
        for i in range(n):fs.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    if cap:fs += [tuple(range(n-1,-1,-1)),tuple((len(rings)-1)*n+i for i in range(n))]
    return mesh(name,vs,fs,m,uv,True)
def sweep(name,pts,radii,m,n=8):
    vs=[];uv=[]
    for j,p in enumerate(pts):
        pos=Vector(p);d=Vector(pts[min(j+1,len(pts)-1)])-Vector(pts[max(0,j-1)])
        d.normalize();q=d.cross(Vector((1,0,0)))
        if q.length<.05:q=d.cross(Vector((0,1,0)))
        q.normalize();s=d.cross(q)
        rad=radii[j];rx,ry=(rad,rad) if isinstance(rad,(int,float)) else rad
        for i in range(n):
            a=2*pi*i/n
            vs.append(tuple(pos+q*rx*cos(a)+s*ry*sin(a)));uv.append((i/n,j/(len(pts)-1)))
    fs=[]
    for j in range(len(pts)-1):
        for i in range(n):fs.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    fs.extend([tuple(range(n-1,-1,-1)),tuple((len(pts)-1)*n+i for i in range(n))])
    return mesh(name,vs,fs,m,uv,True)
def clear():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def plinth(l):
    s=mat('stone',l)
    box('foundation',(0,0,.18),(13.8,10,.36),s,.06)
    box('top_coping',(0,0,.45),(14.04,10.24,.18),s,.035)
    # Front stair, open full central bay, no blocking interior at threshold.
    for i in range(3):box('step',(0,-5.15-.28*(2-i),.09*(i+1)),(4.4,.60,.18*(i+1)),s,.015)
    for x in (-2.3,2.3):box('stair_border',(x,-5.45,.25),(.18,1.05,.50),s,.025)
def wall(l):
    s=mat('stone',l);b=mat('brick',l);w=mat('cream',l)
    box('stone_skirt',(0,0,.46),(4.55,.42,.92),s,.035)
    box('brick_field',(0,0,2.67),(4.55,.38,3.5),b,.025)
    box('upper_brick_gable_base',(0,0,5.42),(4.55,.4,1.99),b,.025)
    for z in (.94,6.42):box('trim',(0,0,z),(4.6,.49,.16),s,.015)
    for x in (-2.10,2.10):box('stone_corner',(x,0,2.66),(.27,.46,3.49),s)
    if l==0:
        for i in range(2):
            box('raised_entablature',(0,-.23,6.16+i*.09),(4.35,.07,.038),s)
def portal(l):
    w=mat('redwood',l);s=mat('stone',l);g=mat('gold',l)
    if l==2:
        for x in (-1.96,1.96):
            box('foot',(x,0,.18),(.50,.52,.36),s)
            box('post',(x,0,2.52),(.38,.38,4.32),w)
        for z,h,d in [(4.76,.34,.56),(5.09,.31,.71),(5.68,.85,.38),(6.20,.21,.52)]:
            box('transom',(0,0,z),(4.55,d,h),w)
        for side in (-1,1):
            box('door_panel',(side*1.55,-.05,1.05),(.48,.12,1.55),w)
            ang=side*1.19;box('open_door',(side*1.35-side*.60*cos(ang),.04+.60*abs(sin(ang)),2.1),(1.20,.115,3.8),w,rot=-ang)
        return
    for x in (-1.96,1.96):
        box('foot',(x,0,.18),(.50,.52,.36),s,.03)
        cyl('column',(x,0,.36),(x,0,4.63),.195,w,14 if l==0 else 8,r2=.165)
        box('capital',(x,0,4.61),(.54,.6,.23),w,.025)
    for z,h,d in [(4.76,.34,.56),(5.09,.31,.71)]:box('lintel',(0,0,z),(4.53,d,h),w,.045)
    box('plain_frieze',(0,-.37,4.94),(2.65,.05,.19),w,.012)
    # Two red door leaves folded against the bay interior, opening > 2m.
    for side in (-1,1):
        ang=side*1.19
        hinge=Vector((side*1.35,.04,0))
        # door width 1.20m, rotated inward around hinge
        for yy,z,dim in [(0,1.24,(1.20,.115,2.02)),(0,3.15,(1.20,.115,1.74))]:
            leafc=hinge+Vector((-side*.60*cos(ang),.60*abs(sin(ang)),z))
            box('open_door_leaf',leafc,dim,w,.025,-ang)
        p=hinge+Vector((-side*.05,.04,2.10))
        box('door_stile',p,(.10,.14,4.01),w,.012,-ang)
    # deep continuous transom connecting the roof beam with the facade
    box('upper_transom',(0,0,5.68),(4.55,.38,.85),w,.03)
    box('upper_transom_cap',(0,0,6.20),(4.55,.52,.21),w,.025)
    # Decorative permanently open side leaves, central clear width 2.8 m.
    for side in (-1,1):
        x=side*1.55
        box('door_panel',(x,-.05,1.05),(.48,.12,1.55),w,.025)
        for xx in (x-.24,x+.24):box('lattice_frame',(xx,-.05,2.82),(.07,.17,2.09),w,.009)
        for z in (1.86,2.22,2.60,3.02,3.46,3.87):
            box('lattice_crossbar',(x,-.05,z),(.52,.17,.075),w,.009)
        if l<2:
            for j in range(1,4):box('lattice_vertical',(x-.24+j*.12,-.05,2.86),(.036,.085,1.93),w)
        for z in (.77,1.18):ell('bronze_stud',(x,-.145,z),(.06,.025,.06),g,8,5)
def round_column(l):
    m=mat('granite',l)
    n=(20,12,8)[l]
    loft('carved_granite_column',[(0,0,0,.36,.36,0),(0,0,.16,.36,.36,0),(0,0,.22,.30,.30,0),(0,0,.33,.28,.28,0),(0,0,.45,.23,.23,0),(0,0,4.72,.20,.20,0),(0,0,4.95,.22,.22,0),(0,0,5.02,.28,.28,0),(0,0,5.29,.31,.31,0)],m,n)
def bracket(l):
    w=mat('redwood',l);g=mat('gold',l)
    box('bearing',(0,0,.11),(.51,.56,.22),w,.025)
    for j,(z,span) in enumerate(((.29,.68),(.53,.98),(.79,1.34))):
        box('cross_arm',(0,0,z),(span,.28,.15),w,.025)
        box('outward_arm',(0,-(.15+j*.085),z),(.30,span*.95,.16),w,.025)
        for a in (-1,1):
            box('bearing_block',(a*span*.35,0,z+.135),(.22,.31,.14),w,.025)
            if l<2:box('inset_gold',(a*span*.35,-.17,z+.14),(.15,.024,.054),g)
    box('top_plate',(0,-.13,1.02),(1.39,.80,.19),w,.03)
def roof(l):
    t=mat('tile',l);w=mat('redwood',l);c=mat('brick',l)
    # 15.2m width, 11.6m depth; peaked curved profile and upturned corners.
    W,D=7.6,5.8
    def z(x,y): 
        u=abs(y)/D; v=abs(x)/W
        return .29+2.88*(1-u)**1.38+.63*v**9*(.65+.35*u)
    nx,ny=(28,8) if l==0 else ((22,7) if l==1 else (12,5))
    vs=[];uv=[]
    for j in range(2*ny+1):
        y=D*(j/ny-1)
        for i in range(nx+1):
            x=W*(2*i/nx-1);vs.append((x,y,z(x,y)));uv.append((x*1.5,y*1.5))
    fs=[]
    for j in range(2*ny):
        for i in range(nx):
            k=j*(nx+1)+i;fs.append((k,k+1,k+nx+2,k+nx+1))
    mesh('curved_tile_bed',vs,fs,t,uv,True)
    # Rounded barrel tiles along water flow; far mesh keeps silhouette, no individual tile ends.
    N=(40,29,13)[l];seg=(5,5,3)[l]; cross=(4,4,3)[l]
    V=[];F=[];U=[]
    for side in (-1,1):
        for i in range(N):
            x=-W+.14+(2*W-.28)*i/(N-1)
            start=len(V)
            for j in range(seg+1):
                y=side*(.06+(D-.06)*j/seg)
                for k in range(cross+1):
                    a=pi*k/cross; xx=x+.11*cos(a)
                    V.append((xx,y,z(xx,y)+.11*sin(a)+.014));U.append((k/cross,j/seg*6))
            for j in range(seg):
                for k in range(cross):
                    b=start+j*(cross+1)+k;face=(b,b+1,b+cross+2,b+cross+1)
                    F.append(face if side>0 else tuple(reversed(face)))
    mesh('barrel_tiles',V,F,t,U,True)
    # continuous eaves, ridge; swallowtail rises at gable ends.
    for side in (-1,1):
        pts=[(W*(2*i/16-1),side*D,z(W*(2*i/16-1),side*D)-.07) for i in range(17)]
        sweep('eave_rail',pts,[.16]*17,w,8 if l<2 else 5)
        pts=[(W*(2*i/15-1),side*D,z(W*(2*i/15-1),side*D)+.025) for i in range(16)]
        sweep('tile_edge',pts,[.115]*16,t,8 if l==0 else 5)
    pts=[(W*(2*i/20-1),0,z(W*(2*i/20-1),0)+.09) for i in range(21)]
    sweep('ridge_base',pts,[.18]*21,t,8 if l<2 else 5)
    for side in (-1,1):
        pts=[(side*x,0,3.21+.42*(x/W)**7) for x in (0,2,4,5.6,6.7,7.18,7.59)]
        sweep('swallowtail_ridge',pts,[.18,.18,.18,.19,.20,.17,.075],t,9 if l==0 else 6)
        for sg in (-1,1):
            tip=[(side*7.0,0,3.53),(side*7.35,sg*.10,3.67),(side*7.58,sg*.17,3.91),(side*7.65,sg*.25,4.13)]
            sweep('forked_tail',tip,[.16,.13,.09,.018],t,8 if l==0 else 5)
    pts=[(W*(2*i/20-1),0,z(W*(2*i/20-1),0)+.26+.31*abs(2*i/20-1)**6) for i in range(21)]
    sweep('ridge_crest',pts,[.12]*21,t,7 if l==0 else 5)
    # Support beams bridge the tile underside and four porch columns.
    for y in (-4.48,4.48):
        box('eave_support_beam',(0,y,.26),(13.72,.31,.52),w,.02)
    # Interior exposed timber purlins/rafters visible from the doorway.
    for y in (-4.0,-2.1,0,2.1,4.0):
        box('purlin',(0,y,z(0,y)-.22),(13.65,.22,.23),w,.017)
    for x in ((-5.9,-3.9,-1.95,0,1.95,3.9,5.9) if l<2 else (-5.9,0,5.9)):
        for sg in (-1,1):
            pts=[(x,sg*5.5*i/6,z(x,sg*5.5*i/6)-.18) for i in range(7)]
            sweep('rafter',pts,[.075]*7,w,4)
    # closed gable profile, open on underside; separate removable roof module.
    for x in (-6.88,6.88):
        V=[(x,-D+.55,.04),(x,D-.55,.04)]+[(x,D*(1-2*i/ny),z(x,D*(1-2*i/ny))-.12) for i in range(ny+1)]
        mesh('gable',V,[tuple(range(len(V))) if x>0 else tuple(reversed(range(len(V))))],c)
        for sg in (-1,1):
            pts=[(x,sg*D*i/7,z(x,sg*D*i/7)-.10) for i in range(8)]
            sweep('gable_trim',pts,[.11]*8,w,6)
def glb_raw(path):
    b=Path(path).read_bytes();length=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+length]);bb=b[28+length:]
    def acc(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];count={'VEC3':3,'VEC2':2,'SCALAR':1,'VEC4':4}[a['type']];fmt={5126:'f',5125:'I',5123:'H',5121:'B',5120:'b',5122:'h'}[a['componentType']]
        st=v.get('byteOffset',0)+a.get('byteOffset',0);step=v.get('byteStride',struct.calcsize('<'+fmt*count))
        return [struct.unpack_from('<'+fmt*count,bb,st+j*step) for j in range(a['count'])]
    return g,acc
def cropped_head(gold,hair,robe,l):
    g,acc=glb_raw(source('styles/modern/realistic/characters/guest_2.glb'))
    p=g['meshes'][0]['primitives'][0];pos=acc(p['attributes']['POSITION']);uv=acc(p['attributes']['TEXCOORD_0']);idx=[i[0] for i in acc(p['indices'])]
    fs=[]
    for i in range(0,len(idx),3):
        f=tuple(idx[i:i+3])
        # Guest 2's UV islands: face and head at top right; hair on lower left.
        if min(pos[j][1] for j in f)<1.455 or min(uv[j][0] for j in f)<.65:continue
        fs.append(f)
    used=sorted(set(j for f in fs for j in f));mp={j:i for i,j in enumerate(used)}
    V=[(pos[j][0]*2.85,-pos[j][2]*2.85+.075,1.78+(pos[j][1]-1.455)*2.85) for j in used]
    o=mesh('adapted_cc0_face',V,[tuple(mp[j] for j in f) for f in fs],gold,smooth=True)
    if l:
        activate(o);mod=o.modifiers.new('face_lod','DECIMATE');mod.ratio=(1,.58,.28)[l];bpy.ops.object.modifier_apply(modifier=mod.name)
    # The closed-eye engraving is fitted to the existing face surface, not floating.
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update();bv=BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get())
    for sg in (-1,1):
        pts=[]
        for i in range(9):
            t=i/8;x=sg*(.108+.055*(2*t-1));z=2.268-.016*sin(pi*t)
            loc,_,_,_=bv.ray_cast(Vector((x,-2,z)),Vector((0,1,0)))
            if loc is not None:pts.append((loc.x,loc.y-.005,loc.z))
        if len(pts)>3:sweep('closed_eye_engraving',pts,[.006]*len(pts),robe,5)
    # Carved skull/hair cap: behind the original facial geometry, thick gold earlobes and neck.
    ell('sculpted_back_hair',(0,-.075,2.21),(.247,.27,.35),hair,24 if l==0 else 14,14 if l==0 else 8)
    cyl('gilded_neck',(0,-.09,1.63),(0,-.09,1.91),.143,gold,16 if l==0 else 10,r2=.15)
def hands(g,l):
    raw,acc=glb_raw(source('styles/modern/realistic/characters/hands_human.glb'))
    p=raw['meshes'][0]['primitives'][0];pos=acc(p['attributes']['POSITION']);idx=[x[0] for x in acc(p['indices'])]
    fs=[tuple(idx[i:i+3]) for i in range(0,len(idx),3) if max(pos[j][2] for j in idx[i:i+3])<.035]
    used=sorted(set(j for f in fs for j in f));mp={j:i for i,j in enumerate(used)}
    # anatomical right (viewer left) upright palm, anatomical left upturned beneath vase.
    for hand in ('raised_right','vase_left'):
        if hand=='raised_right':
            V=[(-.59+pos[j][0]*1.60,-.38+pos[j][1]*1.60,1.42-pos[j][2]*1.60) for j in used]
        else:
            V=[(.40+pos[j][2]*1.53,-.55+pos[j][0]*1.53,.88-pos[j][1]*1.53) for j in used]
        o=mesh(hand,V,[tuple(mp[j] for j in f) for f in fs],g,smooth=True)
        activate(o);mod=o.modifiers.new('sculpture_hand_lod','DECIMATE');mod.ratio=(.53,.27,.12)[l];bpy.ops.object.modifier_apply(modifier=mod.name)
def guanyin(l):
    g=mat('gilt',l);b=mat('robe',l);h=mat('darkwood',l)
    n=(36,24,14)[l]
    # Anatomically seated robe silhouette, lower crossed legs and asymmetrical layered fabric.
    loft('seated_robe',[(0,.06,.01,1.13,.65,.05),(0,.04,.12,1.23,.77,.07),(0,.00,.30,1.24,.79,.09),(0,.08,.50,1.11,.70,.08),(0,.13,.68,.85,.53,.08),(0,.13,.88,.54,.36,.04)],b,n,8)
    for sg in (-1,1):
        ell('folded_knee',(sg*.61,-.21,.37),(.60,.58,.32),b,20 if l==0 else 12,10 if l==0 else 6)
        # Raised flowing folds in lap, continuous U-shaped ridges.
        for j in range((5,3,1)[l]):
            rr=.46-j*.058
            pts=[(sg*.61+rr*cos(pi*(.10+i*.8/10)),-.68-.095*sin(pi*i/10)+j*.02,.31+.16*sin(pi*i/10)+j*.041) for i in range(11)]
            sweep('carved_lap_fold',pts,[.026 if j%2 else .032]*11,b,5 if l<2 else 4)
    loft('torso_robe',[(0,.12,.55,.63,.35,.07),(0,.14,.81,.49,.32,.055),(0,.16,1.17,.41,.27,.045),(0,.15,1.48,.54,.25,.045),(0,.12,1.66,.34,.21,.02),(0,.10,1.91,.18,.15,0)],b,n,7)
    ell('chest',(0,-.07,1.47),(.30,.145,.31),g,18 if l==0 else 10,10 if l==0 else 6)
    # Right sleeve bends up, left sleeve gently crosses lap beneath vase.
    sweep('right_sleeve',[(-.40,.10,1.58),(-.57,.03,1.42),(-.74,-.09,1.11),(-.67,-.29,1.27),(-.60,-.36,1.42)],[(.24,.23),(.26,.20),(.22,.19),(.17,.16),(.13,.12)],b,14 if l==0 else 8)
    sweep('left_sleeve',[(.43,.08,1.58),(.64,-.02,1.34),(.70,-.19,1.05),(.54,-.42,.89),(.40,-.55,.88)],[(.24,.23),(.25,.21),(.24,.21),(.18,.17),(.12,.11)],b,14 if l==0 else 8)
    for sg in (-1,1):
        sweep('shoulder_mantle',[(sg*.10,.06,1.78),(sg*.31,.06,1.67),(sg*.46,.06,1.56),(sg*.56,.05,1.44)],[(.13,.18),(.19,.23),(.18,.26),(.10,.20)],b,12 if l==0 else 8)
    hands(g,l)
    loft('water_vase',[(.18,-.58,.94,.09,.09,0),(.18,-.58,.99,.15,.13,0),(.18,-.58,1.14,.16,.14,0),(.18,-.58,1.24,.085,.08,0),(.18,-.58,1.42,.055,.055,0),(.18,-.58,1.46,.09,.08,0)],g,16 if l==0 else 10)
    cropped_head(g,h,b,l)
    # topknot and sculpted ear extensions with original crown.
    ell('topknot',(0,.025,2.69),(.17,.17,.25),h,18 if l==0 else 12,8)
    for sg in (-1,1):ell('long_earlobe',(sg*.22,-.11,2.06),(.05,.055,.15),g,10,6)
    loft('hair_band',[(0,-.075,2.34,.25,.23,0),(0,-.075,2.40,.28,.25,0),(0,-.075,2.47,.29,.25,0)],h,n)
    loft('crown_band',[(0,-.075,2.44,.285,.245,0),(0,-.075,2.49,.31,.26,.04),(0,-.075,2.55,.29,.24,.04)],g,n,6)
    for i in range(-3,4):
        a=i*.43;x=.27*sin(a);y=-.075-.23*cos(a);hh=.30-.05*abs(i)
        # Rounded lotus-shaped crown petals, lightly raised central lobes.
        V=[(x-.055,y,2.52),(x-.074,y-.014,2.58),(x-.045,y-.025,2.52+hh*.73),(x,y-.012,2.52+hh),(x+.045,y-.025,2.52+hh*.73),(x+.074,y-.014,2.58),(x+.055,y,2.52),(x,y-.049,2.52+hh*.46),(x,y+.035,2.57)]
        F=[(j,(j+1)%7,7) for j in range(7)]+[(j,8,(j+1)%7) for j in range(7)]
        mesh('crown_lotus_leaf',V,F,g,smooth=True)
    ell('central_crown_cartouche',(0,-.31,2.66),(.082,.042,.13),g,14,8)
    for sg in (-1,1):
        sweep('temple_hair',[(sg*.14,-.30,2.42),(sg*.22,-.28,2.32),(sg*.24,-.25,2.19),(sg*.22,-.22,2.08)],[.038,.037,.03,.021],h,8 if l==0 else 5)
    # Necklace and layered robe hems; asymmetric sweep across back.
    pts=[(.29*cos(pi*i/16),-.18-.13*sin(pi*i/16),1.73-.24*sin(pi*i/16)) for i in range(17)]
    sweep('necklace',pts,[.018]*17,g,7 if l==0 else 5)
    for j in range(2 if l==0 else 1):
        pts=[(-.34+j*.09,-.13,1.66),(-.24+j*.10,-.25,1.43),(.03+j*.10,-.26,1.16),(.26+j*.08,-.24,.90)]
        sweep('front_draped_hem',pts,[.020]*4,b,7)
        pts=[(-.36,.30,1.57),(-.20,.43,1.28-j*.09),(.15,.47,1.09-j*.075),(.37,.35,.96-j*.08)]
        sweep('rear_folds',pts,[.035]*4,b,6)
    ell('pendant',(0,-.32,1.48),(.04,.023,.055),g,10,6)
def cup(l):
    w=mat('cupwood',l);r=mat('rope',l);slip=mat('bamboo',l)
    n=(32,20,12)[l]
    # Hollow wooden stave cylinder; exposed inner cavity and wrapped fiber bands.
    rings=[(0,0,.003,.065,.065,0),(0,0,.012,.074,.074,0),(0,0,.282,.078,.078,0),(0,0,.290,.079,.079,0),(0,0,.290,.069,.069,0),(0,0,.031,.064,.064,0)]
    loft('hollow_stave_cylinder',rings,w,n,folds=12)
    for z in (.036,.15,.265):
        for turn in range(2 if l==0 else 1):
            pts=[(.079*cos(2*pi*i/20),.079*sin(2*pi*i/20),z+turn*.004+.003*i/20) for i in range(21)]
            sweep('wrapped_fiber',pts,[.0032]*21,r,5 if l==0 else 4)
    if l==0:
        for i in range(16):
            a=2*pi*i/16
            pts=[(.0755*cos(a),.0755*sin(a),j*.252/3+.020) for j in range(4)]
            sweep('stave_seam',pts,[.00085]*4,r,4)
    count=(22,12,6)[l]
    for i in range(count):
        a=i*2.39996;rr=.057*math.sqrt((i+.5)/count)
        x,y=rr*cos(a),rr*sin(a);h=.31+.022*sin(i*2.38);o=box('bamboo_slip',(x,y,.06+h/2),(.012,.004,h),slip,.001 if l==0 else 0,a)
        o.rotation_euler[0]=.14*sin(a);o.rotation_euler[1]=.14*cos(a)
def blocks(l):
    r=mat('redcup',l)
    for j,(cx,cy,th) in enumerate([(-.023,0,-.25),(.025,.016,.40)]):
        N=(20,13,8)[l];R=(5,3,2)[l];V=[];uv=[]
        for k in range(R+1):
            t=k/R
            for i in range(N+1):
                a=pi*i/N;x=.045*cos(a);outer=.031*sin(a);inner=.010*sin(a)
                y=inner+(outer-inner)*t
                z=.020*(max(0,sin(pi*t)*sin(a)))**.7
                if j==1:z=.020-z
                V.append((cx+x*cos(th)-y*sin(th),cy+x*sin(th)+y*cos(th),z));uv.append((i/N,t))
        F=[]
        for k in range(R):
            for i in range(N):
                ii=k*(N+1)+i;F.append((ii,ii+1,ii+N+2,ii+N+1))
        outline=list(range(N+1))+list(range(R*(N+1)+N,R*(N+1)-1,-1));low=[]
        for idx in outline:
            x,y,z=V[idx];low.append(len(V));V.append((x,y,0 if j==0 else .020));uv.append(uv[idx])
        F.append(tuple(reversed(low)))
        for i in range(len(outline)):F.append((outline[i],low[i],low[(i+1)%len(low)],outline[(i+1)%len(low)]))
        mesh('jiaobei_'+str(j),V,F,r,uv,True)
MODELS={'hall_plinth':plinth,'hall_wall':wall,'hall_portal':portal,'hall_eave_bracket':bracket,'hall_roof':roof,'hall_round_column':round_column,'guanyin_statue':guanyin,'fortune_stick_cup':cup,'moon_blocks':blocks}
def combine(name,l):
    if name.startswith('hall_'):
        for o in bpy.context.scene.objects:
            if o.type=='MESH':
                o.location*=.72;o.scale*=.72
    elif name=='guanyin_statue':
        bpy.context.view_layer.update()
        vs=[o.matrix_world@Vector(v) for o in bpy.context.scene.objects if o.type=='MESH' for v in o.bound_box]
        lo=min(v.z for v in vs);hi=max(v.z for v in vs);k=1.6/(hi-lo)
        for o in bpy.context.scene.objects:
            if o.type=='MESH':o.location.z-=lo;o.location*=k;o.scale*=k;o.location.x*=.84;o.scale.x*=.84
    elif name=='fortune_stick_cup':
        bpy.context.view_layer.update()
        hi=max((o.matrix_world@Vector(v)).z for o in bpy.context.scene.objects if o.type=='MESH' for v in o.bound_box)
        for o in bpy.context.scene.objects:
            if o.type=='MESH':o.location*=.4/hi;o.scale*=.4/hi

    # one render mesh per material; transformations baked, origins identical.
    mats={}
    for o in list(bpy.context.scene.objects):
        if o.type=='MESH':mats.setdefault(o.data.materials[0].name,[]).append(o)
    for material,objs in mats.items():
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs:o.select_set(True)
        bpy.context.view_layer.objects.active=objs[0]
        bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
        bpy.ops.object.join()
        o=bpy.context.object;o.name=name+'_'+material
        if name=='guanyin_statue':
            ratio=({'robe':.70,'gilt':.52,'darkwood':.65}.get(material.split('.')[0],.60) if l==0 else (.58 if l==1 else .36))
            mod=o.modifiers.new('sculpture_budget_lod','DECIMATE');mod.ratio=ratio;bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.context.scene.cursor.location=(0,0,0);bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
        # Recalculate face normals; remove degenerate duplicate vertices only if coincident.
        bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT')
def build():
    for name,fn in MODELS.items():
        if '--only' in sys.argv and name not in sys.argv[sys.argv.index('--only')+1].split(','):continue
        for l,suffix in enumerate(('','_mid','_far')):
            clear();fn(l);combine(name,l)
            path=OUT/(name+suffix+'.glb')
            bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_extras=True,export_yup=True,export_image_format='JPEG',export_jpeg_quality=86,export_apply=True)
def import_at(path,pos=(0,0,0),rot=0,scale=1):
    before=set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    objs=set(bpy.context.scene.objects)-before
    root=bpy.data.objects.new('placement',None);bpy.context.collection.objects.link(root)
    for o in objs:
        if o.parent not in objs:o.parent=root
    root.location=pos;root.rotation_euler[2]=rot;root.scale=(scale,)*3
    return root
def render():
    clear()
    def add(n,p=(0,0,0),r=0):
        return import_at(OUT/(n+'.glb'),p,r)
    S=.72
    def arch(n,p=(0,0,0),r=0):
        return add(n,tuple(x*S for x in p),r)
    arch('hall_plinth')
    for i in (-1,0,1):arch('hall_wall',(i*4.55,4.78,.54))
    for side in (-1,1):
        for y in (-2.28,2.28):arch('hall_wall',(side*6.74,y,.54),pi/2)
    for i in (-1,0,1):arch('hall_portal',(i*4.55,-3.1,.54))
    # The four round granite columns are distinct reusable assets supporting the porch.
    for x in (-6.43,-2.15,2.15,6.43):
        arch('hall_round_column',(x,-4.48,.54))
        arch('hall_eave_bracket',(x,-4.48,5.83))
    arch('hall_roof',(0,0,6.95))
    # Preview assembly (placement only; existing lotus is scaled, model untouched).
    import_at(source('styles/taiwan/realistic/temple/lotus_throne.glb'),(0,1.57,.54*S),scale=.45)
    add('guanyin_statue',(0,1.57,.54*S+1.55285*.45))
    # Existing shrine/table model retained, plus simple preview stand for small objects.
    import_at(source('styles/taiwan/realistic/furniture/altar_table.glb'),(0,3.15,.54*S),scale=1.10)
    box('render_ground',(0,0,-.10),(60,60,.20),mat('cream'))
    box('preview_table',(0,-.4,.93),(2.1,.57,.12),mat('darkwood'),.018)
    for x in (-.90,.90):
        for y in (-.62,-.18):box('preview_table_leg',(x,y,.64),(.1,.1,.5),mat('darkwood'))
    add('fortune_stick_cup',(-.42,-.48,.99))
    add('moon_blocks',(.32,-.48,.99))
    scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=28;scene.cycles.use_denoising=False
    scene.render.resolution_x=1100;scene.render.resolution_y=760;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=88
    scene.world.color=(.50,.50,.50)
    def area(name,pos,power,size,target):
        data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size
        o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=pos;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    area('sun',(-8,-11,16),4800,8,(0,0,3))
    area('fill',(10,-10,12),2200,7,(0,0,3))
    area('inside',(0,-1.5,4.1),180,3,(0,2,1.8))
    area('back',(0,10,16),2200,8,(0,0,4))
    bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam
    dst=ROOT/'docs/shots/refine';dst.mkdir(parents=True,exist_ok=True)
    for name,pos,target,lens in [('440-front',(0,-22,7.3),(0,0,3.8),47),('440-side',(18,-8,7.3),(0,0,3.8),47),('440-interior',(0,-2.05,1.47),(0,2.0,2.10),14)]:
        if '--interior-only' in sys.argv and name!='440-interior':continue
        cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
        scene.render.filepath=str(dst/(name+'.jpg'));bpy.ops.render.render(write_still=True)
    if '--interior-only' in sys.argv:return
    # Isolated statue, exact-size review front and side.
    clear();add('guanyin_statue')
    box('display_plane',(0,0,-.025),(8,8,.05),mat('cream'))
    area('statue_key',(-2,-3,4),290,3,(0,0,.8));area('statue_fill',(2,-2,2.5),150,2,(0,0,.8));area('statue_rim',(1,2,3),170,2,(0,0,.8))
    bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam
    for name,pos in [('440-statue',(0,-5.2,1.35)),('440-statue-side',(5.2,-.12,1.35))]:
        cam.location=pos;cam.rotation_euler=(Vector((0,0,.80))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=54
        scene.render.filepath=str(dst/(name+'.jpg'));bpy.ops.render.render(write_still=True)
    # Small ritual objects, close view.
    clear();add('fortune_stick_cup',(-.14,0,0));add('moon_blocks',(.12,-.08,0))
    box('display_plane',(0,0,-.021),(2,2,.04),mat('cream'))
    area('small_softbox',(-.6,-.7,1.2),40,.8,(0,0,.14));area('small_fill',(.5,.25,1),20,.6,(0,0,.14))
    bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.location=(.22,-1.3,.83);cam.rotation_euler=(Vector((0,0,.19))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=51
    scene.render.filepath=str(dst/'440-props.jpg');bpy.ops.render.render(write_still=True)
if '--render-only' not in sys.argv:build()
if '--build-only' not in sys.argv:render()
