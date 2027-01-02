"""python3 -m unittest discover -s tools -p 'test_*.py'   the size gate turns red when it should"""
import contextlib, io, json, math, os, struct, subprocess, tempfile, unittest, zlib
from unittest import mock
import budget, sockets, steering

def png(w,h):
    chunk=lambda t,d: struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b'\0'*(w*3+1)*h))+chunk(b'IEND',b'')

def glb(w,h):
    """one triangle with an embedded texture"""
    im=png(w,h); g={'accessors':[{'count':3}],'meshes':[{'primitives':[{'attributes':{'POSITION':0}}]}],'nodes':[{'mesh':0}],'materials':[{}],
        'images':[{'bufferView':0}],'bufferViews':[{'buffer':0,'byteLength':len(im)}]}
    j=json.dumps(g).encode(); j+=b' '*(-len(j)%4); im+=b'\0'*(-len(im)%4)
    return struct.pack('<4sII',b'glTF',2,28+len(j)+len(im))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(im),b'BIN\0')+im

class Gate(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=self.tmp.name
        os.makedirs(self.root+'/tools'); os.makedirs(self.root+'/base/textures')
    def write(self,path,data):
        with open(os.path.join(self.root,path),'wb') as f: f.write(data)
    def run_gate(self,*args):
        out=io.StringIO()
        with contextlib.redirect_stdout(out): code=budget.main(['--root',self.root,*args])
        return code,out.getvalue()
    def book(self,caps,files):
        budget.save(self.root+'/tools/budget.json',{'caps':caps,'files':files})
    def test_bigger_texture_is_red(self):
        for name,make in (('base/textures/a.png',png),('base/textures/a.glb',glb)):
            self.write(name,make(64,64))
            self.book({},{name:budget.measure(name,budget.disk(self.root))})
            self.assertEqual(self.run_gate()[0],0)
            self.write(name,make(128,128))
            code,out=self.run_gate()
            self.assertEqual(code,1); self.assertIn('貼圖像素 4096 → 16384',out)
            self.assertEqual(self.run_gate('--update','--why','test',name)[0],0)
            self.assertEqual(self.run_gate()[0],0)
            os.remove(os.path.join(self.root,name))
    def test_new_file_over_cap_is_red(self):
        self.write('base/textures/new.png',png(128,128))
        self.book({'base':[0,4096,0,0,0,10**6]},{})
        code,out=self.run_gate()
        self.assertEqual(code,1); self.assertIn('超過類別上限 4096',out)
    def test_base_copy_finds_textures_behind_a_link(self):
        g=json.dumps({'images':[{'uri':'../tex/a.png'}]}).encode(); linked=struct.pack('<4sII',b'glTF',2,20+len(g))+struct.pack('<I4s',len(g),b'JSON')+g
        os.makedirs(self.root+'/base/tex'); os.makedirs(self.root+'/base/nature/pots'); os.symlink('../tex',self.root+'/base/nature/tex')
        self.write('base/tex/a.png',png(64,64)); self.write('base/nature/pots/a.glb',linked); self.book({},{})
        git=lambda *a: subprocess.run(['git','-C',self.root,'-c','user.name=t','-c','user.email=t@t',*a],check=True,capture_output=True,text=True).stdout.strip()
        git('init'); git('add','-A'); git('commit','-m','a')
        with mock.patch.dict(os.environ,{'BASE':git('rev-parse','HEAD')}):
            self.assertEqual(self.run_gate(),(0,'budget ok\n'))
            self.write('base/tex/a.png',png(128,128))
            code,out=self.run_gate()
            self.assertEqual(code,1); self.assertIn('base/nature/pots/a.glb: 貼圖像素 4096 → 16384',out)

def wheel(tilt, turned, node=None, name='steering_wheel'):
    """a rim of 24 points, tilt degrees from level; turned: the top edge away from the driver, as it should be (nose +z)"""
    a=math.radians(tilt); z=1 if turned else -1; P=[(.19*math.cos(t),.19*math.sin(t)*math.sin(a),z*.19*math.sin(t)*math.cos(a)) for t in (i*math.pi/12 for i in range(24))]
    b=b''.join(struct.pack('<3f',*p) for p in P); g={'accessors':[{'bufferView':0,'componentType':5126,'count':24,'type':'VEC3'}],'bufferViews':[{'buffer':0,'byteLength':len(b)}],
        'meshes':[{'primitives':[{'attributes':{'POSITION':0}}]}],'nodes':[{'mesh':0,'name':name,'translation':[.36,1.1,.07],**(node or {})}]}
    j=json.dumps(g).encode(); j+=b' '*(-len(j)%4); return struct.pack('<4sII',b'glTF',2,28+len(j)+len(b))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(b),b'BIN\0')+b

class Steering(unittest.TestCase):
    """a steering wheel that faces the nose is refused (#581)"""
    def look(self,data):
        with tempfile.TemporaryDirectory() as d:
            f=d+'/car.glb'
            with open(f,'wb') as o: o.write(data)
            out=io.StringIO()
            with contextlib.redirect_stdout(out): code=steering.main([f])
            return code,out.getvalue()
    def test_right_way_round(self):
        for tilt in (14,28,62,66): self.assertEqual(self.look(wheel(tilt,True))[0],0,tilt)
    def test_back_to_front(self):
        for tilt in (14,28,62,66):
            code,out=self.look(wheel(tilt,False)); self.assertEqual(code,1,tilt); self.assertIn('car.glb',out)
    def test_upright(self): self.assertEqual(self.look(wheel(88,True))[0],1)
    def test_node_turned(self):
        self.assertEqual(self.look(wheel(62,True,{'rotation':[0,1,0,0]}))[0],1)        # half a turn about y
        self.assertEqual(self.look(wheel(62,False,{'rotation':[0,1,0,0]}))[0],0)
    def test_other_nodes_do_not_count(self): self.assertEqual(self.look(wheel(62,False,name='spare_wheel'))[0],0)
    def test_library(self):
        bad,n=steering.wrong(steering.library(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); self.assertEqual(bad,[]); self.assertGreater(n,60)

def cockpit(tilt=62, lean=None, node=None, nodes=(), name='steering_wheel', **change):
    """a car's inside: the rim of wheel() and its sockets; lean: the axis says another tilt than the rim has; change: another socket, None takes it away"""
    data=wheel(tilt,True,node,name); n=struct.unpack_from('<I',data,12)[0]; g=json.loads(data[20:20+n]); a=math.radians(lean or tilt); at=[.36,1.1,.07]
    own={'view_driver':[[.36,1.4,-.6],[.36,1.4,.4]],'steer_axis':[at,[at[0],at[1]-math.cos(a),at[2]+math.sin(a)]],'vehicle_footprint':[[-.9,0,-2],[.9,0,2]],**change}
    g['nodes'][0]['extras']={'sockets':{k:v for k,v in own.items() if v}}; g['nodes']+=nodes
    j=json.dumps(g).encode(); j+=b' '*(-len(j)%4); return struct.pack('<4sII',b'glTF',2,20+len(j)+len(data)-20-n)+struct.pack('<I4s',len(j),b'JSON')+j+data[20+n:]

class Cockpits(unittest.TestCase):
    """the inside of a vehicle without the sockets a game hangs it by is refused (tiecuo #1467)"""
    def faults(self,data):
        with tempfile.TemporaryDirectory() as d:
            with open(d+'/a_cockpit.glb','wb') as o: o.write(data)
            return '; '.join(sockets.cockpit_faults(d+'/a_cockpit.glb'))
    def test_whole(self):
        for tilt in (28,45,62): self.assertEqual(self.faults(cockpit(tilt)),'',tilt)
    def test_one_missing(self):
        for name in ('view_driver','steer_axis','vehicle_footprint'): self.assertEqual(self.faults(cockpit(**{name:None})),f'no socket {name}')
    def test_wheel_changed_and_axis_not(self):
        self.assertIn('not the axis of the rim',self.faults(cockpit(62,lean=40)))
        self.assertIn('steer_axis does not start at the origin',self.faults(cockpit(node={'translation':[.36,1.0,.07]})))
    def test_wiper(self):
        arm={'name':'wiper_l','translation':[.4,1.2,.6]}
        self.assertEqual(self.faults(cockpit(nodes=[arm])),'no socket wiper_l_axis')
        self.assertEqual(self.faults(cockpit(nodes=[arm],wiper_l_axis=[[.4,1.2,.6],[.4,.8,-.3]])),'')
        self.assertIn('wiper_l_axis does not start',self.faults(cockpit(nodes=[arm],wiper_l_axis=[[.5,1.2,.6],[.4,.8,-.3]])))
    def test_broken_points(self):
        self.assertIn('view_driver is not two points',self.faults(cockpit(view_driver=[[0,1,0],[0,1,0]])))
        self.assertIn('min, then max',self.faults(cockpit(vehicle_footprint=[[.9,0,-2],[-.9,0,2]])))
    def test_handlebar(self):
        self.assertEqual(self.faults(cockpit(name='handlebar',vehicle_footprint=None)),'')
        self.assertIn('no node',self.faults(cockpit(name='something')))
    def test_library(self):
        out=io.StringIO()
        with contextlib.redirect_stdout(out): self.assertEqual(sockets.check_cockpits(),0,out.getvalue())
        self.assertNotIn('cockpits: 0',out.getvalue())

if __name__=='__main__': unittest.main()
