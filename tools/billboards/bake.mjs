// Flat pictures of our own trees for far views and maps: colour + normal map, 512 px, transparent. The tree stands on the bottom edge.
//   THREE_DIR=<three@0.128> PLAYWRIGHT=<playwright> node tools/billboards/bake.mjs        writes styles/modern/realistic/billboards/ and its index.json
// Optional BILLBOARD_ONLY=acacia,betel_palm limits the bake and preserves other index entries.
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module'; import { fileURLToPath } from 'node:url';
const require = createRequire(import.meta.url), ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '../..'), OUT = 'styles/modern/realistic/billboards', { chromium } = require(process.env.PLAYWRIGHT || 'playwright');
const N = 'styles/modern/realistic/nature/', T = 'styles/taiwan/lowpoly/nature/';
const TREES = [['tree_broadleaf_tall', '高闊葉樹', N + 'forest/tree_broadleaf_tall.glb'], ['tree_broadleaf_wide', '寬闊葉樹', N + 'forest/tree_broadleaf_wide.glb'], ['cedar', '杉樹', T + 'cedar.glb'], ['banyan', '榕樹', T + 'banyan.glb'], ['court_tree', '庭院樹', T + 'court_tree.glb'], ['palm', '椰子樹', T + 'palm.glb'], ['acacia', '相思樹', T + 'acacia.glb'], ['betel_palm', '檳榔樹', T + 'betel_palm.glb'],
  // the leafy ones of nature/farm/; those above stay for games that draw the simple models
  ['farm_acacia', '相思樹（寫實）', N + 'farm/acacia.glb'], ['farm_betel_palm', '檳榔樹（寫實）', N + 'farm/betel_palm.glb']];
const only = process.env.BILLBOARD_ONLY?.split(',').filter(Boolean);
if (only && (!only.length || only.some(n => !TREES.some(t => t[0] === n)))) throw new Error('Unknown BILLBOARD_ONLY tree');
const selected = only ? TREES.filter(t => only.includes(t[0])) : TREES;
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]); if (u === '/') { r.writeHead(200, { 'content-type': 'text/html' }); return r.end('<!doctype html>') } fs.readFile(u.startsWith('/three/') ? path.join(process.env.THREE_DIR, u.slice(7)) : path.join(ROOT, u), (e, b) => { r.writeHead(e ? 404 : 200); r.end(b) }) }); await new Promise(y => srv.listen(0, '127.0.0.1', y));
const b = await chromium.launch({ executablePath: process.env.CHROME || '/usr/bin/google-chrome', args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage(), items = {};
await p.goto(`http://127.0.0.1:${srv.address().port}/`); for (const f of ['build/three.min.js', 'examples/js/loaders/GLTFLoader.js']) await p.addScriptTag({ url: '/three/' + f });
for (const [name, zh, file] of selected) {
  const r = await p.evaluate(async ({ file, name }) => {
    const S = 512, K = 2, R = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true, premultipliedAlpha: false }); R.setSize(S * K, S * K); R.outputEncoding = THREE.sRGBEncoding; R.setClearColor(0, 0);
    const m = (await new Promise((ok, no) => new THREE.GLTFLoader().load('/' + file, ok, undefined, no))).scene, s = new THREE.Scene(); s.add(m); m.updateMatrixWorld(true); const x = new THREE.Box3().setFromObject(m), h = x.max.y, w = Math.max(h, 2.04 * Math.max(-x.min.x, x.max.x)), cx = 0;   // the trunk stays in the middle: games cross two of these pictures
    const cam = new THREE.OrthographicCamera(cx - w / 2, cx + w / 2, w, 0, .1, 1000); cam.position.z = 100; const hemi = new THREE.HemisphereLight(0xffffff, 0x8c8c78, .95), sun = new THREE.DirectionalLight(0xffffff, .22); sun.position.set(0, 1, .35); s.add(hemi, sun);
    m.traverse(o => { if (o.isMesh) { const M = o.material = o.material.clone(); M.side = THREE.DoubleSide; M.metalness = 0; if (M.transparent || M.alphaTest) { M.alphaTest = .45; M.transparent = false } } });
    const shot = () => { R.render(s, cam); const c = document.createElement('canvas'); c.width = c.height = S; const g = c.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(R.domElement, 0, 0, S, S); return g.getImageData(0, 0, S, S) }, col = shot();
    R.outputEncoding = THREE.LinearEncoding; m.traverse(o => { if (o.isMesh) { const M = o.material; o.material = new THREE.MeshNormalMaterial({ side: THREE.DoubleSide, flatShading: M.flatShading }); if (M.map && M.alphaTest) o.material = new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { t: { value: M.map } }, vertexShader: 'varying vec2 u;varying vec3 n;void main(){u=uv;n=normalMatrix*normal;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'uniform sampler2D t;varying vec2 u;varying vec3 n;void main(){if(texture2D(t,u).a<.45)discard;vec3 k=normalize(n);if(k.z<0.)k=-k;gl_FragColor=vec4(k*.5+.5,1.);}' }) } }); const nor = shot();
    // spread the edge colour outwards, so mipmaps do not turn dark at the outline
    const spread = (I, fill) => { const D = I.data, A = new Uint8Array(S * S); for (let i = 0; i < S * S; i++) A[i] = D[i * 4 + 3] > 100 ? 1 : 0; let on = A; for (let k = 0; k < 24; k++) { const nx = on.slice(); for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) { const i = y * S + x; if (on[i]) continue; let a = [0, 0, 0], n = 0; for (const [u, v] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const X = x + u, Y = y + v, j = Y * S + X; if (X >= 0 && Y >= 0 && X < S && Y < S && on[j]) { a = a.map((q, c) => q + D[j * 4 + c]); n++ } } if (n) { a.forEach((q, c) => D[i * 4 + c] = q / n); nx[i] = 1 } } on = nx } for (let i = 0; i < S * S; i++) if (!on[i]) fill.forEach((q, c) => D[i * 4 + c] = q) };
    let sum = [0, 0, 0], n = 0; for (let i = 0; i < S * S; i++) if (col.data[i * 4 + 3] > 200) { for (let c = 0; c < 3; c++) sum[c] += col.data[i * 4 + c]; n++ } spread(col, sum.map(q => q / n)); spread(nor, [128, 128, 255]);
    // Thin palm leaflets disappear in far mips. Extend the alpha edge by at most
    // one 512px texel, using the already padded colour/normal, not a new layer.
    if (name.endsWith('betel_palm')) {
      const alpha = Uint8Array.from({ length: S * S }, (_, i) => col.data[i * 4 + 3]);
      for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
        let a = alpha[y * S + x];
        for (const [u, v] of [[1,0],[-1,0],[0,1],[0,-1]]) {
          const X = x + u, Y = y + v;
          if (X >= 0 && Y >= 0 && X < S && Y < S) a = Math.max(a, Math.round(alpha[Y * S + X] * .85));
        }
        col.data[(y * S + x) * 4 + 3] = a;
      }
    }
    for (let i = 0; i < S * S; i++) nor.data[i * 4 + 3] = 255;
    const b64 = I => { let t = ''; for (let i = 0; i < I.data.length; i += 8192) t += String.fromCharCode(...I.data.subarray(i, i + 8192)); return btoa(t) }; return { c: b64(col), n: b64(nor), fill: h / w, height: h }
  }, { file, name });
  for (const k of ['c', 'n']) fs.writeFileSync(`/tmp/${name}_${k}.rgba`, Buffer.from(r[k], 'base64')); items[name] = { zh, color: `${name}_c.webp`, normal: `${name}_n.webp`, from: file, height: +r.height.toFixed(2), fill: +r.fill.toFixed(3) }; console.log(name, items[name].fill)
}
await b.close(); srv.close(); fs.mkdirSync(path.join(ROOT, OUT), { recursive: true });
const { execFileSync } = await import('node:child_process');
// Alpha is stored without loss, and ragged leaf edges in 256 steps of it weigh more than the colours: these keep fewer steps,
// and a pixel is made solid where the 3x3 around it is on average more than `solid` (pin holes within the crown). [steps of alpha, colour quality, solid]
const LIGHT = { farm_acacia: [8, 65, .7], farm_betel_palm: [16, 88, 1] };
execFileSync('python3', ['-c', `import sys,json
from PIL import Image,ImageChops,ImageFilter
light=json.loads(sys.argv[2])
for n in sys.argv[3:]:
  steps,quality,solid=light.get(n,(256,88,1))
  for k,q in(('c',quality),('n',90)):
    im=Image.frombytes('RGBA',(512,512),open(f'/tmp/{n}_{k}.rgba','rb').read())
    if k=='c' and steps<256:
      a=im.getchannel('A'); im.putalpha(ImageChops.lighter(a,a.filter(ImageFilter.BoxBlur(1)).point(lambda m:255*(m>255*solid))).point([round(round(a/255*(steps-1))*255/(steps-1)) for a in range(256)]))
    (im if k=='c' else im.convert('RGB')).save(f'{sys.argv[1]}/{n}_{k}.webp',quality=q,method=6,exact=True)`, path.join(ROOT, OUT), JSON.stringify(LIGHT), ...Object.keys(items)]);
const indexPath = path.join(ROOT, OUT, 'index.json');
const previous = only ? JSON.parse(fs.readFileSync(indexPath, 'utf8')).items : {};
fs.writeFileSync(indexPath, JSON.stringify({ about: 'Flat tree pictures, 512 px, made by tools/billboards/bake.mjs from our own models. fill = part of the picture height the tree takes: draw the square at height / fill.', items: { ...previous, ...items } }, null, 1) + '\n');
