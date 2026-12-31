import * as T from 'three';
import {GLTFLoader} from '/deps/three/examples/jsm/loaders/GLTFLoader.js';
import {clone} from '/deps/three/examples/jsm/utils/SkeletonUtils.js';
import {viewIssues,stressVerdict,resourceIssues} from '/policy.mjs';
const S=256, angles=[[0,10],[32,21],[90,10],[150,25],[-55,-18]], rad=x=>x*Math.PI/180;
const loader=new GLTFLoader();
const sceneFor=o=>{const s=new T.Scene(),h=new T.HemisphereLight(0xffffff,0x92836d,1.9),d=new T.DirectionalLight(0xffffff,2.1);d.position.set(3,5,4);s.add(h,d,o);return s;};
function bounds(o){o.updateMatrixWorld(true);const b=new T.Box3().setFromObject(o);return {min:b.min.toArray(),max:b.max.toArray(),c:b.getCenter(new T.Vector3()),r:b.getSize(new T.Vector3()).length()/2};}
function camera(b,a,e,aspect=1){const r=b.r*1.12,c=new T.OrthographicCamera(-r*aspect,r*aspect,r,-r,Math.max(.00001,b.r*.001),b.r*12);c.position.set(Math.sin(rad(a))*Math.cos(rad(e)),Math.sin(rad(e)),Math.cos(rad(a))*Math.cos(rad(e))).multiplyScalar(b.r*3).add(b.c);c.lookAt(b.c);return c;}
function memory(o){
 const buffers=new Set(), images=new Set(), geometries=new Set(), materials=new Set();
 o.traverse(n=>{if(!n.isMesh)return;let g=n.geometry;geometries.add(g);for(let a of [...Object.values(g.attributes),g.index].filter(Boolean)){let v=a.array||a.data?.array;if(v)buffers.add(v.buffer);}
 for(let m of Array.isArray(n.material)?n.material:[n.material]){materials.add(m);for(let t of Object.values(m))if(t?.isTexture&&t.source?.data)images.add(t.source.data);}});
 return {geometryBytes:[...buffers].reduce((n,x)=>n+x.byteLength,0),textureRGBABytes:[...images].reduce((n,x)=>n+(x.width||0)*(x.height||0)*4,0),geometries:geometries.size,materials:materials.size};
}
function compare(a,b){let union=0,mask=0,max=0,sum=0;for(let i=0;i<a.length;i+=4){let aa=a[i+3]>10,bb=b[i+3]>10;if(aa!==bb)mask++;if(!aa&&!bb)continue;union++;for(let j=0;j<4;j++){let d=Math.abs(a[i+j]-b[i+j]);sum+=d;max=Math.max(max,d);}}return {union,mask,max,mean:union?sum/(union*4):0};}
function panel(a,b,flip=true){const c=document.createElement('canvas');c.width=S*3;c.height=S;const ctx=c.getContext('2d');for(let n=0;n<3;n++){const data=ctx.createImageData(S,S);for(let y=0;y<S;y++)for(let x=0;x<S;x++){let j=((flip?S-1-y:y)*S+x)*4,k=(y*S+x)*4;for(let ch=0;ch<4;ch++)data.data[k+ch]=n===2?(ch===3?255:Math.min(255,Math.abs(a[j+ch]-b[j+ch])*8)):(n===0?a:b)[j+ch];}ctx.putImageData(data,n*S,0);}return c.toDataURL('image/png').split(',')[1];}
const assetURL=(side,p)=>'/'+side+'/'+p.split('/').map(encodeURIComponent).join('/');
async function pixelsImage(side,p){const im=await new Promise((res,rej)=>{const x=new Image();x.onload=()=>res(x);x.onerror=()=>rej(Error('image load '+p));x.src=assetURL(side,p);});const c=document.createElement('canvas');c.width=im.width;c.height=im.height;const ctx=c.getContext('2d',{willReadFrequently:true});ctx.drawImage(im,0,0);return {size:[im.width,im.height],pixels:ctx.getImageData(0,0,im.width,im.height).data};}
function render(r,rt,s,c){r.setRenderTarget(rt);r.setClearColor(0x999999,0);r.clear();r.render(s,c);const p=new Uint8Array(S*S*4);r.readRenderTargetPixels(rt,0,0,S,S,p);return [p,{draws:r.info.render.calls,triangles:r.info.render.triangles}];}
function grid(pairs,count,side){const g=new T.Group(),size=Math.ceil(Math.sqrt(count));for(let i=0;i<count;i++){const p=pairs[i%pairs.length],o=clone(p.objects[side]),b=p.b;const wrapper=new T.Group();wrapper.add(o);o.position.sub(b.c);wrapper.scale.setScalar(.44/b.r);wrapper.rotation.y=(i%8)*Math.PI/4;wrapper.position.set((i%size)-(size-1)/2,0,Math.floor(i/size)-(size-1)/2);g.add(wrapper);}return sceneFor(g);}
async function measure(r,pairs,count){
 const scenes=[0,1].map(v=>grid(pairs,count,v)), gl=r.getContext();
 const size=Math.ceil(Math.sqrt(count)), b={c:new T.Vector3(),r:size*.77};
 r.setRenderTarget(null);r.setSize(640,480,false);r.setClearColor(0x999999,1);
 // A single world scene with every model visible. Fixed camera trajectory, no instancing assumptions.
 const cameras=[camera(b,0,72,640/480),camera(b,9,74,640/480)];
 const rows=[], counts=[null,null], sync=new Uint8Array(4);
 function frame(v,i){const t=performance.now();r.render(scenes[v],cameras[i%2]);gl.finish();gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,sync);const elapsed=performance.now()-t;counts[v]={draws:r.info.render.calls,triangles:r.info.render.triangles};return Math.max(elapsed,.001);}
 for(let v=0;v<2;v++)for(let i=0;i<2;i++)frame(v,i);
 for(let k=0;k<5;k++){const block=[[],[]];for(const v of [k%2,1-k%2])for(let i=0;i<2;i++)block[v].push(frame(v,i));rows.push(block);await new Promise(resolve=>setTimeout(resolve,0));}
 const m=stressVerdict(rows), issues=resourceIssues(counts[0],counts[1]);for(const s of scenes)s.clear();
 return {count,...m,counts,issues,status:issues.length?'HOLD':m.status};
}
window.runRegression=async ({paths,counts})=>{
 const r=new T.WebGLRenderer({antialias:false,alpha:true,preserveDrawingBuffer:true});r.setPixelRatio(1);r.setSize(S,S,false);r.outputColorSpace=T.SRGBColorSpace;
 const gl=r.getContext(),ext=gl.getExtension('WEBGL_debug_renderer_info'),renderer=ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER);
 const rt=new T.WebGLRenderTarget(S,S,{format:T.RGBAFormat,type:T.UnsignedByteType,depthBuffer:true});
 const rows=[],pairs=[];
 for(const p of paths){
  try{
   if(!p.endsWith('.glb')){const [a,b]=await Promise.all(['before','after'].map(side=>pixelsImage(side,p)));const issues=[];if(a.size.join()!=b.size.join())issues.push('image dimensions changed');let diff=null;if(!issues.length){diff=compare(a.pixels,b.pixels);if(diff.mask||diff.max)issues.push('standalone texture pixels changed');}rows.push({path:p,issues,diff,before:a.size,after:b.size});continue;}
   const models=await Promise.all(['before','after'].map(side=>loader.loadAsync(assetURL(side,p))));
   const objects=models.map(x=>x.scene),bs=objects.map(bounds),b=bs[0],s=objects.map(sceneFor),issues=[],views=[];
   if(!Number.isFinite(b.r)||b.r<=0||!Number.isFinite(bs[1].r)||bs[1].r<=0)throw Error('invalid bounds');
   const epsilon=Math.max(1e-6,b.r*1e-4);
   if([...b.min,...b.max].some((v,i)=>Math.abs(v-[...bs[1].min,...bs[1].max][i])>epsilon))issues.push('world bounds changed');
   const mem=objects.map(memory);
   issues.push(...resourceIssues({geometryBytes:mem[0].geometryBytes,textureRGBABytes:mem[0].textureRGBABytes},{geometryBytes:mem[1].geometryBytes,textureRGBABytes:mem[1].textureRGBABytes}));
   let image,resources;
   for(const [a,e] of angles){const c=camera(b,a,e),[left,right]=s.map(one=>render(r,rt,one,c)),v=compare(left[0],right[0]);let damage=viewIssues(v);damage.push(...resourceIssues(left[1],right[1]));views.push({azimuth:a,elevation:e,...v,damage,resources:[left[1],right[1]]});if(!image||damage.length)image=panel(left[0],right[0]);issues.push(...damage);resources=[left[1],right[1]];}
   const review=models.some(m=>m.animations.length)||objects.some(o=>{let x=false;o.traverse(n=>{if(n.isSkinnedMesh||Object.keys(n.geometry?.morphAttributes||{}).length)x=true});return x;});
   if(review)issues.push('animated/skinned/morph asset requires animation review');
   rows.push({path:p,bounds:bs.map(v=>({min:v.min,max:v.max})),resources,mem,views,issues:[...new Set(issues)],image});
   if(!review)pairs.push({objects,b});
   console.log('checked '+p+' issues '+issues.length);
  }catch(e){rows.push({path:p,issues:[String(e)]});}
 }
 const stress=[];
 if(pairs.length)for(const count of counts){console.log('stress '+count);stress.push(await measure(r,pairs,count));}
 else if(paths.some(p=>p.endsWith('.glb')))stress.push({status:'HOLD',reason:'no valid static models to measure'});
 rt.dispose();r.dispose();
 return {renderer,three:T.REVISION,rows,stress};
};
