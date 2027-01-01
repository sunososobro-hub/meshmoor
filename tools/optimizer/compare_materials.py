"""Run the A2 ten-model test in a surfaceless OpenGL ES 3 context on Linux."""
import argparse
import ctypes as C
from io import BytesIO
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bake

SAMPLES = {
    'buildings/house_tin': '鐵皮屋', 'buildings/pavilion': '涼亭',
    'buildings/shop_noodle_2f': '雙層麵店', 'handheld/bowl': '湯碗',
    'lighting/hex_lantern_post': '六角燈柱', 'nature/cherry_tree': '櫻花樹',
    'outdoor/bench_stone': '石凳', 'outdoor/table_wood': '木桌',
    'temple/jinlu_furnace': '金爐', 'vehicles/scooter': '機車',
}
MODELS = {f'styles/taiwan/lowpoly/{k}.glb': v for k,v in SAMPLES.items()}
W, H = 960, 432

# ctypes avoids a Python OpenGL package. All handle-returning calls are pointer-sized.
P, I, F = C.c_void_p, C.c_int, C.c_float
egl = C.CDLL('libEGL.so.1')
gl = C.CDLL('libGLESv2.so.2')
for func in (egl.eglGetPlatformDisplay, egl.eglCreateContext, egl.eglCreatePbufferSurface):
    func.restype = P
gl.glGetString.restype = C.c_char_p


def ints(*values):
    return (I*len(values))(*values)


def context():
    display = P(egl.eglGetPlatformDisplay(0x31DD, None, None))
    if not egl.eglInitialize(display, None, None):
        raise RuntimeError('need EGL surfaceless support')
    config, n = P(), I()
    attributes = ints(0x3033,1,0x3040,64,0x3024,8,0x3023,8,0x3022,8,0x3021,8,0x3025,24,0x3038)
    if not egl.eglChooseConfig(display,attributes,C.byref(config),1,C.byref(n)) or not n.value:
        raise RuntimeError('need an ES 3 pbuffer')
    surface = P(egl.eglCreatePbufferSurface(display,config,ints(0x3057,W,0x3056,H,0x3038)))
    ctx = P(egl.eglCreateContext(display,config,None,ints(0x3098,3,0x3038)))
    if not egl.eglMakeCurrent(display,surface,surface,ctx):
        raise RuntimeError('EGL context creation failed')
    print(gl.glGetString(0x1F01),gl.glGetString(0x1F02),flush=True)


VS = b"""#version 300 es
layout(location=0) in vec3 pos;
layout(location=1) in vec3 normal;
layout(location=2) in vec4 color;
layout(location=3) in vec2 uv;
uniform mat4 model;
uniform vec2 tile;
out vec3 N;
out vec3 C;
out vec2 U;
void main(){
  gl_Position=model*vec4(pos,1.);
  N=normal; C=color.rgb; U=uv*tile;
}"""
FS = b"""#version 300 es
precision highp float;
in vec3 N;
in vec3 C;
in vec2 U;
uniform vec3 tint, glow, eye;
uniform vec2 mr;
uniform sampler2D base, orm, detail;
uniform bool mapped;
out vec4 frag;
void main(){
  vec3 normal=normalize(N)*(gl_FrontFacing?1.:-1.);
  if(mapped){
    vec3 t=normalize(cross(abs(normal.y)<.98?vec3(0.,1.,0.):vec3(1.,0.,0.),normal));
    vec3 b=cross(normal,t);
    vec3 d=texture(detail,U).rgb*2.-1.;
    normal=normalize(mat3(t,b,normal)*d);
  }
  vec3 c=tint*C*texture(base,U).rgb;
  vec2 params=mr*texture(orm,U).bg;
  vec3 l=normalize(vec3(.45,.86,.64));
  float dif=max(dot(normal,l),0.);
  float spec=pow(max(dot(normal,normalize(l+eye)),0.),mix(90.,5.,params.y));
  vec3 rgb=c*(vec3(.38,.42,.48)+vec3(.84,.79,.70)*dif)+glow+
           mix(vec3(.04),c,params.x)*spec*(1.-params.y*.8);
  frag=vec4(pow(clamp(rgb,0.,1.),vec3(1./2.2)),1.);
}"""


def program():
    prog = gl.glCreateProgram()
    for stage,src in [(0x8B31,VS),(0x8B30,FS)]:
        s = gl.glCreateShader(stage)
        gl.glShaderSource(s,1,C.byref(C.c_char_p(src)),None)
        gl.glCompileShader(s)
        ok = I()
        gl.glGetShaderiv(s,0x8B81,C.byref(ok))
        if not ok.value:
            buf = C.create_string_buffer(2048)
            gl.glGetShaderInfoLog(s,len(buf),None,buf)
            raise RuntimeError(buf.value)
        gl.glAttachShader(prog,s)
    gl.glLinkProgram(prog)
    gl.glGetProgramiv(prog,0x8B82,C.byref(ok))
    if not ok.value:
        raise RuntimeError('link failed')
    gl.glUseProgram(prog)
    gl.glEnable(0x0B71)
    gl.glClearColor(F(.91),F(.92),F(.93),F(0))
    loc = {k:gl.glGetUniformLocation(prog,k.encode()) for k in
           'model tile tint glow mr eye base orm detail mapped'.split()}
    for i,k in enumerate(('base','orm','detail')):
        gl.glUniform1i(loc[k],i)
    return loc


def gen(fn):
    handle = I()
    fn(1,C.byref(handle))
    return handle.value


def texture(im, sampler, srgb):
    tex = gen(gl.glGenTextures)
    gl.glBindTexture(3553,tex)
    for key,enum,default in [('wrapS',10242,10497),('wrapT',10243,10497),
                             ('minFilter',10241,9987),('magFilter',10240,9729)]:
        gl.glTexParameteri(3553,enum,sampler.get(key,default))
    gl.glTexImage2D(3553,0,0x8C43 if srgb else 0x8058,*im.size,0,6408,5121,im.convert('RGBA').tobytes())
    gl.glGenerateMipmap(3553)
    return tex


def upload(path, white):
    g,b = bake.parse(path)
    buffers, textures, items, cloud = {}, {}, [], []
    def bind(index,target):
        a = g['accessors'][index]
        index = a['bufferView']
        v = g['bufferViews'][index]
        if index not in buffers:
            buffers[index] = gen(gl.glGenBuffers)
            gl.glBindBuffer(target,buffers[index])
            start = v.get('byteOffset',0)
            data = b[start:start+v['byteLength']]
            gl.glBufferData(target,C.c_ssize_t(len(data)),data,35044)
        else:
            gl.glBindBuffer(target,buffers[index])
        return a,v.get('byteStride',0),P(a.get('byteOffset',0))

    def picture(slot, srgb=False):
        if not slot:
            return white
        key = (slot['index'],srgb)
        if key not in textures:
            t = g['textures'][key[0]]
            im = g['images'][t['source']]
            v = g['bufferViews'][im['bufferView']]
            i = v.get('byteOffset',0)
            img = Image.open(BytesIO(b[i:i+v['byteLength']]))
            sampler = g['samplers'][t['sampler']] if 'sampler' in t else {}
            textures[key] = texture(img,sampler,srgb)
        return textures[key]

    for node in g['nodes']:
        if set(node) - {'name','mesh','children'}:
            raise ValueError('fixture requires identity node transforms')
        if 'mesh' not in node:
            continue
        for p in g['meshes'][node['mesh']]['primitives']:
            va = gen(gl.glGenVertexArrays)
            gl.glBindVertexArray(va)
            attrs = p['attributes']
            cloud.extend(bake.read_acc(g,b,attrs['POSITION'])[0])
            for j,key in enumerate(['POSITION','NORMAL','COLOR_0','TEXCOORD_0']):
                if key in attrs:
                    a,stride,ptr = bind(attrs[key],34962)
                    gl.glEnableVertexAttribArray(j)
                    gl.glVertexAttribPointer(j,bake.NC[a['type']],a['componentType'],
                                             int(a.get('normalized',False)),stride,ptr)
            a,_,ptr = bind(p['indices'],34963)
            mat = g['materials'][p['material']]
            props = mat['pbrMetallicRoughness']
            color = props.get('baseColorTexture',{})
            tile = color.get('extensions',{}).get('KHR_texture_transform',{}).get('scale',[1,1])
            maps = [picture(color, True),picture(props.get('metallicRoughnessTexture')),
                    picture(mat.get('normalTexture'))]
            items.append((va,a['count'],a['componentType'],ptr,mat.get('doubleSided',False),
                          list(map(F,props.get('baseColorFactor',[1]*4)[:3])),
                          list(map(F,mat.get('emissiveFactor',[0]*3))),list(map(F,tile)),
                          F(props.get('metallicFactor',1)),F(props.get('roughnessFactor',1)),
                          maps, 'normalTexture' in mat))
    return items,np.array(cloud)


def matrix(points,azimuth,elevation):
    az,el = np.radians([azimuth,elevation])
    eye = np.array([np.sin(az)*np.cos(el),np.sin(el),np.cos(az)*np.cos(el)])
    right = np.array([np.cos(az),0,-np.sin(az)])
    rot = np.array([right,np.cross(eye,right),-eye])
    xyz = points @ rot.T
    lo,hi = xyz.min(0),xyz.max(0)
    scale = 1.79/max(hi[:2]-lo[:2])
    m = np.eye(4)
    m[:3,:3] = rot
    m[:3,3] = -(lo+hi)/2
    m[:2] *= scale
    m[2] *= 1.8/max(hi-lo)
    return m.T.copy().astype('f'), list(map(F,eye))


def draw(items, transform):
    m,eye = transform
    gl.glUniformMatrix4fv(U['model'],1,0,P(m.ctypes.data))
    gl.glUniform3f(U['eye'],*eye)
    for va,count,kind,ptr,two,tint,glow,tile,metal,rough,maps,mapped in items:
        (gl.glDisable if two else gl.glEnable)(2884)
        gl.glBindVertexArray(va)
        gl.glVertexAttrib4f(2,F(1),F(1),F(1),F(1))
        gl.glUniform3f(U['tint'],*tint)
        gl.glUniform3f(U['glow'],*glow)
        gl.glUniform2f(U['tile'],*tile)
        gl.glUniform2f(U['mr'],metal,rough)
        gl.glUniform1i(U['mapped'],int(mapped))
        for i,t in enumerate(maps):
            gl.glActiveTexture(33984+i)
            gl.glBindTexture(3553,t)
        gl.glDrawElements(4,count,kind,ptr)


def read(w,h):
    pixels = np.empty((h,w,4),dtype=np.uint8)
    gl.glReadPixels(0,0,w,h,6408,5121,P(pixels.ctypes.data))
    err = gl.glGetError()
    if err:
        raise RuntimeError(f'GL error {err}')
    return pixels[::-1].copy()


def render(items,transform,size=384):
    gl.glClear(0x4100)
    gl.glViewport(0,0,size,size)
    draw(items,transform)
    return read(size,size)


VIEWS = [(0,10),(32,21),(90,10),(150,25),(-55,-18)]


def compare(out, white):
    report = json.loads((out/'report.json').read_text())
    pairs, rows, previews = [], {}, []
    for path, name in MODELS.items():
        record = report[path]
        target = out/path if record['status'] == 'candidate' else Path(path)
        if bake.tri_positions(path) != bake.tri_positions(target):
            raise ValueError(f'geometry changed in {path}')
        a, points = upload(path, white)
        b, _ = upload(target, white)
        pairs.append((a,b,points))
        row = rows[path] = dict(status=record['status'], draws=[len(a),len(b)], views=[])
        for k in ('triangles','vertices','file_bytes','geometry_bytes','image_bytes','materials'):
            row[k] = [record[version][k] for version in ('before','after')]
        for az, el in VIEWS:
            transform = matrix(points,az,el)
            before, after = [render(items,transform) for items in (a,b)]
            mask = (before[:,:,3] | after[:,:,3]) != 0
            diff = np.abs(before[:,:,:3].astype('i2') - after[:,:,:3])[mask]
            mismatch = int(np.count_nonzero(before[:,:,3] != after[:,:,3]))
            if not diff.size or mismatch or diff.mean() > 1:
                raise RuntimeError((path,az,el,mismatch,diff.size,float(diff.mean())))
            row['views'].append(dict(mask_delta=mismatch,mae=round(float(diff.mean()),6),
                                     max_delta=int(diff.max())))
            if az == 32:
                previews.append((name,row,[Image.fromarray(i[:,:,:3]) for i in (before,after)]))
    return rows, previews, pairs


def sheet(out, previews):
    # Generate a contact sheet directly from the ES colour buffers.
    page = Image.new('RGB',(1440,2080),'#f2f5f7')
    pen = ImageDraw.Draw(page)
    def label(x,y,s,size,fill='#172f40',bold=False):
        weight = 'Bold' if bold else 'Regular'
        font = ImageFont.truetype(f'/usr/share/fonts/opentype/noto/NotoSansCJK-{weight}.ttc',size,index=3)
        pen.text((x,y),s,font=font,fill=fill,anchor='lt')
    pen.rectangle((0,0,1440,111),fill='#142d3b')
    label(34,24,'MESHMOOR   /   A2     材質合併與貼圖壓縮',36,'white',True)
    label(35,76,'10 個靜態模型  ·  同鏡位、同光源  ·  每組左為原版，右為測試結果',21,'#b8cfd8')
    counts = [sum(r['draws'][i] for _,r,_ in previews) for i in (0,1)]
    label(1117,28,f'{counts[0]}  →  {counts[1]}',36,'#86e4c8',True)
    label(1117,76,'每幀繪製次數合計',20,'#b8cfd8')
    for j,(name,row,images) in enumerate(previews):
        x, y = 26 + j%2*704, 132 + j//2*380
        a,b = row['draws']
        mode = '合併材質' if b<a else ('壓縮貼圖' if row['status']=='candidate' else '保留原檔')
        pen.rounded_rectangle((x,y,x+683,y+362),radius=12,fill='white')
        label(x+15,y+15,name,24,bold=True)
        label(x+185,y+18,mode,19,'#08735e' if row['status']=='candidate' else '#68747d')
        label(x+412,y+17,f'繪製  {a} → {b} 次',21,bold=True)
        for k,img in enumerate(images):
            dx = x+12+333*k
            pen.rectangle((dx,y+54,dx+325,y+317),fill=img.getpixel((0,0)))
            page.paste(img.resize((264,264),Image.Resampling.LANCZOS),(dx+31,y+54))
            label(dx+55,y+327,('原版' if not k else '測試')+f"    {row['file_bytes'][k]:,} B",19)
    total = sum(row['triangles'][0] for _,row,_ in previews)
    label(32,2042,f'離線 OpenGL ES 3 測試場景    /    簡化光照    /    原始三角形數維持 {total:,}',20,'#385566')
    for quality in range(90,49,-4):
        page.save(out/'comparison.jpg',quality=quality,optimize=True)
        if (out/'comparison.jpg').stat().st_size <= 300000:
            break


def measure(pairs, rounds=64, frames=24):
    transforms = [[matrix(points,15+angle,21) for _,_,points in pairs] for angle in range(frames)]
    def frame(version,trans):
        gl.glClear(0x4100)
        for j,pair in enumerate(pairs):
            gl.glViewport(j%5*192,12+j//5*216,192,192)
            draw(pair[version],trans[j])
        gl.glFinish()

    for t in transforms:
        for v in (0,1):
            frame(v,t)
    timings = [[],[]]
    blocks = []
    for r in range(rounds):
        block = [0,0]
        for version in (r%2,1-r%2):
            data = []
            for t in transforms:
                start = perf_counter()
                frame(version,t)
                data.append((perf_counter()-start)*1000)
            timings[version].extend(data)
            block[version] = round(1000/np.mean(data),3)
        blocks.append(block)
    if gl.glGetError():
        raise RuntimeError('invalid GL benchmark')
    changes = [(b/a-1)*100 for a,b in blocks]
    return dict(renderer=gl.glGetString(0x1F01).decode(),api=gl.glGetString(0x1F02).decode(),
                viewport=[W,H],warmup=frames,frames_per_block=frames,ab_ba_fps=blocks,
                fps=[round(1000/np.mean(d),3) for d in timings],
                p95_ms=[round(float(np.percentile(d,95)),3) for d in timings],
                median_paired_percent=round(float(np.median(changes)),3),
                wins=int(sum(v>0 for v in changes)),
                p10_p90_delta_percent=np.round(np.percentile(changes,[10,90]),3).tolist())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    args = parser.parse_args()
    context()
    U = program()
    white = texture(Image.new('RGB',(1,1),'white'),{},False)
    rows, previews, pairs = compare(args.out,white)
    sheet(args.out,previews)
    timing = measure(pairs)
    print(timing)
    (args.out/'benchmark.json').write_text(json.dumps(
        dict(timing=timing,angles=VIEWS,models=rows),indent=2)+'\n')
