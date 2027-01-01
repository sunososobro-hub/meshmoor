import * as T from 'three';
import {GLTFLoader} from '/node_modules/three/examples/jsm/loaders/GLTFLoader.js';
const angles=[[0,10],[32,21],[90,10],[150,25],[-55,-18]],rad=x=>x*Math.PI/180;
const loader=new GLTFLoader(),S=256;
const lightScene=()=>{let s=new T.Scene(),h=new T.HemisphereLight(0xffffff,0x92836d,1.9),d=new T.DirectionalLight(0xffffff,2.1);d.position.set(3,5,4);s.add(h,d);return s};
const createscene=(object)=>{let s=lightScene();s.add(object);return s};
const bounds=o=>{o.updateMatrixWorld(true);const b=new T.Box3().setFromObject(o),c=b.getCenter(new T.Vector3()),r=b.getSize(new T.Vector3()).length()/2;return {c,r}};
function camFor(b,a,e){let c=new T.OrthographicCamera(-b.r*1.05,b.r*1.05,b.r*1.05,-b.r*1.05,Math.max(.00001,b.r*.001),b.r*8);c.position.set(Math.sin(rad(a))*Math.cos(rad(e)),Math.sin(rad(e)),Math.cos(rad(a))*Math.cos(rad(e))).multiplyScalar(b.r*3).add(b.c);c.lookAt(b.c);return c}
const timer=()=>performance.now();
function quantile(a,q){let s=[...a].sort((x,y)=>x-y);return s[Math.floor((s.length-1)*q)]}
async function measure(renderer,pairs,backend){
 const sizes=[960,768];renderer.setSize(...sizes,false);renderer.setRenderTarget(null);renderer.setScissorTest(true);
 const steps=12,rounds=12,blocks=[],samples=[[],[]],gl=backend==='webgl'?renderer.getContext():null;
 const cameras=Array.from({length:steps},(_,f)=>pairs.map(o=>camFor(o.b,15+f*2,19)));
 async function frame(version,n){for(let j=0;j<pairs.length;j++){let col=j%5,row=Math.floor(j/5),w=192,h=192;renderer.setViewport(col*w,row*h,w,h);renderer.setScissor(col*w,row*h,w,h);renderer.render(pairs[j].s[version],cameras[n][j]);}if(gl){gl.finish();gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array(4));}else if(renderer.backend?.device)await renderer.backend.device.queue.onSubmittedWorkDone();}
 for(let v of [0,1])for(let n=0;n<steps;n++)await frame(v,n);
 for(let k=0;k<rounds;k++){let raw=[[],[]];for(let v of [k%2,1-k%2])for(let n=0;n<steps;n++){let t=timer();await frame(v,n);raw[v].push(timer()-t)}for(let v=0;v<2;v++)samples[v].push(...raw[v]);blocks.push(raw.map(a=>1000*a.length/a.reduce((x,y)=>x+y,0)))}
 let delta=blocks.map(([a,b])=>(b/a-1)*100);
 return{backend,rounds,framesPerBlock:steps,fps:samples.map(a=>1000*a.length/a.reduce((x,y)=>x+y,0)),p95ms:samples.map(a=>quantile(a,.95)),pairedMedian:quantile(delta,.5),blocks}
}
window.testA2=async paths=>{
 const r=new T.WebGLRenderer({antialias:false,alpha:true,preserveDrawingBuffer:true});r.setPixelRatio(1);r.setSize(S,S,false);r.setClearColor(0x999999,0);r.outputColorSpace=T.SRGBColorSpace;
 const ctx=r.getContext(),ext=ctx.getExtension('WEBGL_debug_renderer_info'),renderer=ext?ctx.getParameter(ext.UNMASKED_RENDERER_WEBGL):ctx.getParameter(ctx.RENDERER);
 const rt=new T.WebGLRenderTarget(S,S,{format:T.RGBAFormat,type:T.UnsignedByteType,depthBuffer:true,stencilBuffer:false});
 let results=[],pairs=[];for(const p of paths){
  const models=await Promise.all(['/original/','/optimized/'].map(x=>loader.loadAsync(x+p)));
  let objects=models.map(x=>x.scene),b=bounds(objects[0]),scenes=objects.map(createscene);
  const b2=bounds(objects[1]);
  if(b.c.distanceTo(b2.c)>1e-4||Math.abs(b.r-b2.r)>1e-4)throw Error('bounds mismatch '+p);
  let maxDelta=0,meanDelta=0,maskDifferent=0,views=[],draws=[];
  for(const [a,e]of angles){
   let pixels=[],n=[];for(let s of scenes){r.setRenderTarget(rt);r.setClearColor(0x999999,0);r.clear();r.render(s,camFor(b,a,e));let data=new Uint8Array(S*S*4);r.readRenderTargetPixels(rt,0,0,S,S,data);pixels.push(data);n.push(r.info.render.calls)}
   let sum=0,count=0,m=0,mask=0;for(let i=0;i<pixels[0].length;i+=4){let x=pixels[0][i+3],y=pixels[1][i+3];if((x>0)!==(y>0))mask++;if(!x&&!y)continue;for(let j=0;j<4;j++){let d=Math.abs(pixels[0][i+j]-pixels[1][i+j]);sum+=d;count++;m=Math.max(m,d)}}
   if(!count)throw Error('empty render '+p);maxDelta=Math.max(maxDelta,m);meanDelta=Math.max(meanDelta,sum/count);maskDifferent=Math.max(maskDifferent,mask);views.push({maxDelta:m,meanDelta:sum/count,maskDifferent:mask});draws=n;
  }
  console.log('CHECK '+p+' delta '+maxDelta+' mean '+meanDelta+' mask '+maskDifferent+' draws '+draws)
  results.push({path:p,maxDelta,meanDelta,maskDifferent,draws,views});pairs.push({path:p,b,s:scenes})
 }
 let selected=pairs.slice().sort((a,b)=>Number(results.find(x=>x.path===a.path).draws[0]===results.find(x=>x.path===a.path).draws[1])-Number(results.find(x=>x.path===b.path).draws[0]===results.find(x=>x.path===b.path).draws[1])).slice(0,20);
 let timing={webgl:await measure(r,selected,'webgl'),selected:selected.map(x=>x.path)};
 let webgpu={available:!!navigator.gpu,adapter:false,reason:'separate run'};
 timing.staticOnly=await measure(r,selected.filter(p=>results.find(x=>x.path===p.path).draws[0]>results.find(x=>x.path===p.path).draws[1]),'webgl');
 r.dispose();return {three:T.REVISION,renderer,models:results,timing,webgpu};
};

window.testGPU=async paths=>{
 const out={available:!!navigator.gpu,adapter:false,rendered:0};
 try{
   const adapter=await navigator.gpu.requestAdapter({forceFallbackAdapter:true})||await navigator.gpu.requestAdapter();if(!adapter)return out;
   out.adapter=true;out.info=Object.fromEntries(['vendor','architecture','device','description'].map(k=>[k,adapter.info[k]]));
   const device=await adapter.requestDevice();device.lost.then(x=>console.log('GPU lost '+x.reason+' '+x.message));
   const G=await import('three/webgpu');
   const gpu=new G.WebGPURenderer({device,antialias:false,alpha:true});await gpu.init();out.backend=gpu.backend.isWebGPUBackend?'webgpu':'fallback';gpu.setSize(256,256,false);
   let pairs=[];for(let p of paths){let models=await Promise.all(['/original/','/optimized/'].map(x=>loader.loadAsync(x+p)));
    let scenes=models.map(x=>createscene(x.scene)),b=bounds(models[0].scene);
    for(let s of scenes){await gpu.renderAsync(s,camFor(b,32,21));await device.queue.onSubmittedWorkDone();out.rendered++;}
    pairs.push({path:p,b,s:scenes});console.log('CHECK WebGPU '+p)}
   out.timing=await measure(gpu,pairs.slice(0,20),'webgpu');gpu.dispose();
 }catch(e){out.error=String(e)}
 return out
}
