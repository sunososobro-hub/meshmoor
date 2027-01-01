"""python3 -m unittest discover -s tools -p 'test_*.py'   the size gate turns red when it should"""
import contextlib, io, json, os, struct, subprocess, tempfile, unittest, zlib
from unittest import mock
import budget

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

if __name__=='__main__': unittest.main()
