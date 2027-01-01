"""python3 -m unittest discover -s tools -p 'test_pbr_gate.py'"""
import json, os, struct, subprocess, sys, tempfile, unittest, zlib
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import pbr_gate as G

def png(seed, kind=2):
    def chunk(t,d): return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
    px=bytes([seed])*(3 if kind==2 else 1)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,kind,0,0,0))+chunk(b'IDAT',zlib.compress(b'\0'+px))+chunk(b'IEND',b'')

def glb(mats, uv=True, flat=False, shift=0.0):
    """mats: list of (name, {slot: png bytes}, extra material keys); one triangle per material"""
    blob=bytearray(); views=[]; acc=[]; images=[]; textures=[]; materials=[]; prims=[]
    def view(b):
        while len(blob)%4: blob.append(0)
        views.append({'buffer':0,'byteOffset':len(blob),'byteLength':len(b)}); blob.extend(b); return len(views)-1
    def accessor(vals,typ):
        acc.append({'bufferView':view(struct.pack(f'<{len(vals)}f',*vals)),'componentType':5126,'count':3,'type':typ}); return len(acc)-1
    for i,(name,tex,extra) in enumerate(mats):
        m={'name':name,'pbrMetallicRoughness':{'baseColorFactor':[1,1,1,1],'metallicFactor':0,'roughnessFactor':0.5}}
        for slot,data in tex.items():
            images.append({'bufferView':view(data),'mimeType':'image/png'}); textures.append({'source':len(images)-1})
            ref={'index':len(textures)-1}
            if slot in ('baseColor','metallicRoughness'): m['pbrMetallicRoughness'][slot+'Texture']=ref
            else: m[slot+'Texture']=ref
        m.update(extra); materials.append(m)
        attrs={'POSITION':accessor([shift,0,0,1,0,0,0,1,0],'VEC3')}
        if uv: attrs['TEXCOORD_0']=accessor([0,0,0,0,0,0] if flat else [0,0,1,0,0,1],'VEC2')
        prims.append({'attributes':attrs,'material':i})
    g={'asset':{'version':'2.0'},'buffers':[{'byteLength':len(blob)}],'bufferViews':views,'accessors':acc,
       'materials':materials,'images':images,'textures':textures,'meshes':[{'primitives':prims}],'nodes':[{'mesh':0}]}
    j=json.dumps(g).encode(); j+=b' '*(-len(j)%4); blob+=b'\0'*(-len(blob)%4)
    return struct.pack('<4sII',b'glTF',2,28+len(j)+len(blob))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(blob),b'BIN\0')+bytes(blob)

WOOD_C,WOOD_N,OTHER_C,STRAY=png(10),png(11),png(20),png(99)
def surface(i,modes,**tex):
    return {'surface_id':i,'class':'x','modes':modes,'requires':{'normal':bool(tex)},'textures':{v:k for k,v in tex.items()}}
REGISTRY={'surfaces':[surface('wood',['textured_pbr'],baseColor='base/wood_c.png',normal='base/wood_n.png'),
                      surface('brick',['textured_pbr'],baseColor='base/brick_c.png'),
                      surface('glass',['factor_only_pbr']), surface('far',['special_render'])]}
GLASS=('Glass',{},{}); WOOD=('Wood',{'baseColor':WOOD_C,'normal':WOOD_N},{}); PLAIN=('Thing',{},{})

class Repo(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=self.tmp.name
        self.put('base/wood_c.png',WOOD_C); self.put('base/wood_n.png',WOOD_N); self.put('base/brick_c.png',OTHER_C)
        self.put(G.CONFIG[0],json.dumps(REGISTRY).encode()); self.reviews([])
    def put(self,path,data):
        p=os.path.join(self.root,path); os.makedirs(os.path.dirname(p),exist_ok=True)
        with open(p,'wb') as f: f.write(data)
    def reviews(self,records): self.put(G.CONFIG[1],json.dumps({'reviews':records}).encode())
    def commit(self):
        for a in (['init','-q'],['add','-A'],['-c','user.name=t','-c','user.email=t@t','commit','-qm','x','--allow-empty']):
            subprocess.run(['git','-C',self.root,*a],check=True,capture_output=True)
        return 'HEAD'
    def record(self,mat,surface_id,mode,**more):
        self.put('tmp.glb',glb([mat]))
        row=G.slots('tmp.glb',G.budget.disk(self.root))[0]; os.remove(os.path.join(self.root,'tmp.glb'))
        return {'material':row['name'],'signature':row['sig'],'surface_id':surface_id,'mode':mode,'reviewer':'art','date':'2026-12-31',
                'reason':'window pane, uniform smooth dielectric surface','evidence':'https://github.com/o/r/issues/1',
                'factors':{'metallic':0,'roughness':0.5},**more}
    def status(self,data,records=(),name='styles/a.glb'):
        self.reviews(list(records)); self.put(name,data); d=G.budget.disk(self.root)
        return [r['status'] for r in G.rows_of(name,d,G.load_policy(d))]
    def fails(self): return G.gate(self.root,'HEAD')[0]

class Judge(Repo):
    def test_reviewed_smooth_colour_and_far_billboard_are_exempt(self):
        self.assertEqual(self.status(glb([GLASS]),[self.record(GLASS,'glass','factor_only_pbr')]),['EXEMPT_FACTOR'])
        far=('Card',{'baseColor':STRAY},{'alphaMode':'MASK'})
        r=self.record(far,'far','special_render',special='far_lod')
        self.assertEqual(self.status(glb([far]),[r],'styles/t_far.glb'),['EXEMPT_SPECIAL'])
        self.assertEqual(self.status(glb([far]),[r],'styles/t.glb'),['REVIEW'])          # same material, not a far LOD
    def test_nothing_is_approved_without_a_record(self):
        self.assertEqual(self.status(glb([WOOD])),['UNCLASSIFIED'])
        claimed=('Wood',WOOD[1],{'extras':{'surface_id':'wood'}})
        self.assertEqual(self.status(glb([claimed])),['UNCLASSIFIED'])
    def test_textured_pass(self):
        self.assertEqual(self.status(glb([WOOD]),[self.record(WOOD,'wood','textured_pbr')]),['PASS'])
    def test_missing_texture_and_uv(self):
        self.assertEqual(self.status(glb([PLAIN]),[self.record(PLAIN,'wood','textured_pbr')]),['MISSING'])
        r=self.record(WOOD,'wood','textured_pbr')
        self.assertEqual(self.status(glb([WOOD],uv=False),[r]),['MISSING'])                # UV gone: the approval no longer applies
        self.assertEqual(self.status(glb([WOOD],flat=True)),['REVIEW'])
    def test_wrong_surface_id(self):
        self.assertEqual(self.status(glb([WOOD]),[self.record(WOOD,'nope','textured_pbr')]),['REVIEW'])
        self.assertEqual(self.status(glb([WOOD]),[self.record(WOOD,'brick','textured_pbr')]),['REVIEW'])
        self.assertEqual(self.status(glb([('W',{},{'extras':{'surface_id':'made_up'}})])),['REVIEW'])
    def test_unrelated_picture(self):
        junk=('Wood',{'baseColor':STRAY,'normal':WOOD_N},{})
        self.assertEqual(self.status(glb([junk]),[self.record(junk,'wood','textured_pbr')]),['REVIEW'])
    def test_wrong_channel(self):
        for tex in ({'baseColor':WOOD_C,'normal':WOOD_C},{'baseColor':WOOD_C,'normal':png(5,0)},{'baseColor':WOOD_N,'normal':WOOD_N}):
            self.assertEqual(self.status(glb([('Wood',tex,{})])),['REVIEW'],tex.keys())
    def test_exception_bypass(self):
        for bad in ({'reason':'為了效能'},{'reason':'不知道是什麼'},{'evidence':''},{'reviewer':''},{'factors':{}},{'mode':'special_render'}):
            r=self.record(GLASS,'glass','factor_only_pbr'); r.update(bad)
            self.assertEqual(self.status(glb([GLASS]),[r]),['REVIEW'],bad)
        tex=('Glass',{'baseColor':STRAY},{})
        self.assertEqual(self.status(glb([tex]),[self.record(tex,'glass','factor_only_pbr')]),['REVIEW'])

class Gate(Repo):
    def base(self,mats,records=()):
        self.reviews(list(records)); self.put('styles/a.glb',glb(mats)); self.commit()
    def test_legacy_debt_is_tolerated_and_geometry_edits_pass(self):
        self.base([PLAIN]); self.assertEqual(self.fails(),[])
        self.put('styles/a.glb',glb([PLAIN],shift=0.5)); self.assertEqual(self.fails(),[])
    def test_new_or_changed_bad_material_fails(self):
        self.base([PLAIN])
        self.put('styles/b.glb',glb([PLAIN],shift=0.1)); self.assertEqual(len(self.fails()),1)
        os.remove(os.path.join(self.root,'styles/b.glb'))
        self.put('styles/a.glb',glb([('Thing',{},{'doubleSided':True})])); self.assertEqual(len(self.fails()),1)
    def test_split_and_lod_do_not_slip_through(self):
        self.base([PLAIN])
        self.put('styles/a.glb',glb([PLAIN,('Thing.001',{},{})])); self.assertEqual(len(self.fails()),1)
        self.put('styles/a.glb',glb([PLAIN])); self.put('styles/a_far.glb',glb([PLAIN],shift=0.2)); self.assertEqual(len(self.fails()),1)
    def test_pure_move_passes(self):
        self.base([PLAIN])
        os.rename(os.path.join(self.root,'styles/a.glb'),os.path.join(self.root,'styles/moved.glb'))
        subprocess.run(['git','-C',self.root,'add','-A'],check=True)
        self.assertEqual(self.fails(),[])
    def test_approved_material_cannot_regress_and_lod_is_compliant(self):
        r=self.record(WOOD,'wood','textured_pbr'); self.base([WOOD],[r])
        self.put('styles/a_far.glb',glb([WOOD],shift=0.2)); self.assertEqual(self.fails(),[])
        self.put('styles/a.glb',glb([('Wood',{},{})])); self.assertEqual(len(self.fails()),1)
        self.put('styles/a.glb',glb([('Renamed',WOOD[1],{})])); self.assertEqual(len(self.fails()),1)
    def test_replaced_external_texture_is_noticed(self):
        data=glb([PLAIN]); n=struct.unpack('<I',data[12:16])[0]; g=json.loads(data[20:20+n])
        g['images']=[{'uri':'tex.png'}]; g['textures']=[{'source':0}]; g['materials'][0]['pbrMetallicRoughness']['baseColorTexture']={'index':0}
        j=json.dumps(g).encode(); j+=b' '*(-len(j)%4); rest=data[20+n:]
        self.put('styles/tex.png',STRAY)
        self.put('styles/a.glb',struct.pack('<4sII',b'glTF',2,20+len(j)+len(rest))+struct.pack('<I4s',len(j),b'JSON')+j+rest); self.commit()
        self.assertEqual(self.fails(),[])
        self.put('styles/tex.png',png(55)); self.assertEqual(len(self.fails()),1)
    def test_a_change_cannot_approve_itself(self):
        self.base([PLAIN])
        self.reviews([self.record(GLASS,'glass','factor_only_pbr')]); self.put('styles/g.glb',glb([GLASS]))
        got=self.fails(); self.assertEqual(len(got),2,got)
        os.remove(os.path.join(self.root,'styles/g.glb')); self.assertEqual(self.fails(),[])   # review alone is fine
        self.commit(); self.put('styles/g.glb',glb([GLASS])); self.assertEqual(self.fails(),[])
    def test_no_base_fails_closed(self):
        self.base([PLAIN])
        self.assertEqual(G.main(['--root',self.root,'--gate','--base','']),1)
        self.assertEqual(G.main(['--root',self.root,'--gate','--base','0'*39+'1']),1)

class Library(unittest.TestCase):
    def test_registry_and_reviews_load(self):
        G.load_policy(G.budget.disk(G.ROOT))

if __name__=='__main__': unittest.main()
