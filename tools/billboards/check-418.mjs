// Visual acceptance for #418. Local software WebGL only, not game FPS.
// THREE_DIR=<three@0.128> PLAYWRIGHT=<playwright> CHROME=<chromium> node tools/billboards/check-418.mjs /tmp/418
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import {createRequire} from 'node:module'; import {fileURLToPath} from 'node:url';
const require=createRequire(import.meta.url), {chromium}=require(process.env.PLAYWRIGHT||'playwright'), ROOT=path.join(path.dirname(fileURLToPath(import.meta.url)),'../..'), OUT=process.argv[2]||'/tmp/418';
fs.mkdirSync(OUT,{recursive:true});
const folder='styles/modern/realistic/billboards', items=JSON.parse(fs.readFileSync(path.join(ROOT,folder,'index.json'))).items;
const srv=http.createServer((q,r)=>{const u=decodeURIComponent(q.url.split('?')[0]);if(u==='/'){r.writeHead(200,{'content-type':'text/html'});return r.end('<!doctype html>')}fs.readFile(u.startsWith('/three/')?path.join(process.env.THREE_DIR,u.slice(7)):path.join(ROOT,u),(e,b)=>{r.writeHead(e?404:200);r.end(b)})});
await new Promise(ok=>srv.listen(0,'127.0.0.1',ok));
const b=await chromium.launch({executablePath:process.env.CHROME||'/usr/bin/google-chrome',args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
try {
const p=await b.newPage();
await p.goto('http://127.0.0.1:'+srv.address().port+'/');
for(const f of ['build/three.min.js','examples/js/loaders/GLTFLoader.js'])await p.addScriptTag({url:'/three/'+f});
const metrics={};
for(const name of ['acacia','betel_palm']){
const result=await p.evaluate(async ({name,folder,entry})=>{
const S=240,R=new THREE.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true,premultipliedAlpha:false});
R.setSize(S,S);R.outputEncoding=THREE.sRGBEncoding;R.setClearColor(0,0);
const load=file=>new Promise((ok,no)=>new THREE.GLTFLoader().load('/'+file,x=>ok(x.scene),undefined,no));
const tiers=await Promise.all(['','.mid','.far'].map(k=>load(entry.from.replace('.glb',k.replace('.','_')+'.glb'))));
const box=new THREE.Box3().setFromObject(tiers[0]), h=box.max.y, w=h/entry.fill;
const loader=new THREE.TextureLoader();const tex=f=>new Promise((ok,no)=>loader.load('/'+folder+'/'+f,ok,undefined,no));
const [map,normalMap]=await Promise.all([tex(entry.color),tex(entry.normal)]);
map.encoding=THREE.sRGBEncoding;map.anisotropy=4;
const mat=new THREE.MeshStandardMaterial({map,normalMap,alphaTest:.45,transparent:false,side:THREE.DoubleSide,roughness:1,metalness:0});
// Pixel-space bounds on the same texture, plus 16px padding. Optional runtime
// crop: 2 strips per plane = 8 triangles in ONE draw, no extra shader or atlas.
const crop=name==='acacia'?[[46,0,459,230],[168,230,404,512]]:[[132,0,376,160],[230,160,282,512]];
const cross=(which=[0,1],rects=[[0,0,512,512]])=>{const pos=[],uv=[],idx=[];for(const k of which)for(const [l,t,r,b] of rects){
 const i=pos.length/3,L=(l/512-.5)*w,R=(r/512-.5)*w,B=(1-b/512)*w,T=(1-t/512)*w;
 const v=(x,y)=>k?[0,y,x]:[x,y,0];pos.push(...v(L,B),...v(R,B),...v(R,T),...v(L,T));uv.push(l/512,1-b/512,r/512,1-b/512,r/512,1-t/512,l/512,1-t/512);idx.push(i,i+1,i+2,i,i+2,i+3)
}const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));g.setIndex(idx);g.computeVertexNormals();return new THREE.Mesh(g,mat)};
const bb=cross(), a=cross([0]), c=cross([1]), q0=cross([0]),q1=cross([1]);q0.material=q1.material=new THREE.MeshBasicMaterial({color:0xffffff,side:THREE.DoubleSide});
const trimmed=cross([0,1],crop), tq0=cross([0],crop),tq1=cross([1],crop);tq0.material=tq1.material=q0.material;
const scene=new THREE.Scene(), hemi=new THREE.HemisphereLight(0xffffff,0x8c8c78,.95),sun=new THREE.DirectionalLight(0xffffff,.22);scene.add(hemi,sun);
const canvas=document.createElement('canvas');canvas.width=canvas.height=S;const g=canvas.getContext('2d',{willReadFrequently:true});
const images={}, rows=[];
function render(obj,deg,px,back=false,save=null,up=5){
  const ang=deg*Math.PI/180,e=up*Math.PI/180,scale=h*S/px,cam=new THREE.OrthographicCamera(-scale/2,scale/2,scale/2,-scale/2,.1,1000);
  const center=new THREE.Vector3(0,h/2,0);cam.position.set(Math.sin(ang)*Math.cos(e)*100,Math.sin(e)*100+h/2,Math.cos(ang)*Math.cos(e)*100);cam.lookAt(center);
  if(back){hemi.intensity=.55;sun.intensity=1.15;sun.position.set(-Math.sin(ang),.5,-Math.cos(ang))}else{hemi.intensity=.95;sun.intensity=.22;sun.position.set(0,1,.35)}
  scene.add(obj);R.render(scene,cam);const {triangles,calls}=R.info.render;g.clearRect(0,0,S,S);g.drawImage(R.domElement,0,0);let mask=new Uint8Array(S*S),data=g.getImageData(0,0,S,S).data;
  let pixels=0;for(let i=0;i<mask.length;i++){if(data[i*4+3]>=128){mask[i]=1;pixels++}}
  if(save)images[save]=canvas.toDataURL('image/png').split(',')[1];scene.remove(obj);return {mask,pixels,triangles,calls}
}
for(const [i,key,px] of [[0,'near',200],[1,'mid',120]])render(tiers[i],35,px,false,key);
for(const [deg,px,back] of [[0,180,false],[45,180,false],[90,180,false],[0,72,false],[45,72,false],[90,72,false],[0,48,false],[45,48,false],[90,48,false],[45,72,true],[45,180,true]]){
 const key=deg+'-'+px+(back?'-back':'');
 const old=render(tiers[2],deg,px,back,'old-'+key), now=render(bb,deg,px,back,'new-'+key);
 const p0=render(a,deg,px,back),p1=render(c,deg,px,back),full0=render(q0,deg,px,back),full1=render(q1,deg,px,back);
 const trimmedResult=render(trimmed,deg,px,back,'trim-'+key),f0=render(tq0,deg,px,back),f1=render(tq1,deg,px,back);
 let trimDiff=0;for(let i=0;i<now.mask.length;i++)trimDiff+=now.mask[i]^trimmedResult.mask[i];
 let intersection=0,union=0;for(let i=0;i<old.mask.length;i++){intersection+=old.mask[i]&now.mask[i];union+=old.mask[i]|now.mask[i]}
 rows.push({deg,px,back,old:{pixels:old.pixels,triangles:old.triangles,calls:old.calls},new:{pixels:now.pixels,triangles:now.triangles,calls:now.calls},iou:+(intersection/union).toFixed(3),quadPixels:full0.pixels+full1.pixels,passedAlphaPixels:p0.pixels+p1.pixels,overlapPixels:p0.pixels+p1.pixels-now.pixels,trimmed:{triangles:trimmedResult.triangles,calls:trimmedResult.calls,quadPixels:f0.pixels+f1.pixels,maskDiff:trimDiff}});
}
return {rows,images};
},{name,folder,entry:items[name]});
for(const [key,png] of Object.entries(result.images))fs.writeFileSync(path.join(OUT,name+'-'+key+'.png'),Buffer.from(png,'base64'));
metrics[name]=result.rows;
}
fs.writeFileSync(path.join(OUT,'metrics.json'),JSON.stringify(metrics,null,2)+'\n');console.log(JSON.stringify(metrics));
}finally{await b.close();srv.close()}
