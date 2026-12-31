import fs from 'node:fs';import http from 'node:http';import path from 'node:path';
import {createRequire} from 'node:module';import {fileURLToPath,pathToFileURL} from 'node:url';
const root=process.cwd(),output=path.resolve(process.argv[2]),tools=path.resolve(process.env.A2_TOOLS||'node_modules/..');
const req=createRequire(path.join(tools,'package.json'));
const {default:chromium}=await import(pathToFileURL(req.resolve('@sparticuz/chromium')));
const {chromium:pw}=req('playwright-core');
const rows=JSON.parse(fs.readFileSync(path.join(output,'report.json')));
const deps=path.join(tools,'node_modules');
const accepted=Object.keys(rows).filter(k=>rows[k].status==='candidate');
const srv=http.createServer((req,res)=>{
 const u=decodeURIComponent(req.url.split('?')[0]);let p;
 if(u==='/'){res.setHeader('Content-Type','text/html');res.end(`<!doctype html><meta charset="utf-8"><script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js","three/webgpu":"/node_modules/three/build/three.webgpu.js","three/tsl":"/node_modules/three/build/three.tsl.js"}}</script><script type="module" src="/harness.mjs"></script>`);return}
 if(u==='/harness.mjs')p=fileURLToPath(new URL('./a2_browser_harness.mjs',import.meta.url));
 else if(u.startsWith('/original/')&&accepted.includes(u.slice(10)))p=path.join(root,u.slice(10));
 else if(u.startsWith('/optimized/')&&accepted.includes(u.slice(11)))p=path.join(output,'assets',u.slice(11));
 else if(u.startsWith('/node_modules/three/')) {const f=path.resolve(deps,u.slice('/node_modules/'.length));if(f.startsWith(path.join(deps,'three')+path.sep))p=f;}
 if(!p||!fs.existsSync(p)){res.writeHead(404);res.end();return}
 res.setHeader('Content-Type',p.endsWith('.js')||p.endsWith('.mjs')?'text/javascript':p.endsWith('.glb')?'model/gltf-binary':'application/octet-stream');fs.createReadStream(p).pipe(res);
});
await new Promise(r=>srv.listen(0,'127.0.0.1',r));
let browser;try{
 const exe=await chromium.executablePath();browser=await pw.launch({executablePath:exe,headless:true,args:[...chromium.args,'--enable-unsafe-webgpu','--enable-unsafe-swiftshader']});
 const page=await browser.newPage({viewport:{width:980,height:800}});
 page.on('console',m=>{if(m.type()==='error'||m.type()==='warning'||m.text().startsWith('CHECK'))console.log(m.type(),m.text().slice(0,300))});
 page.on('pageerror',m=>console.log('pageerror',m.message));
 await page.goto('http://127.0.0.1:'+srv.address().port);await page.waitForFunction(()=>window.testA2);
 const mode=process.env.A2_GPU?'gpu':'gl';const r=await page.evaluate(async ([mode,paths])=>mode==='gpu'?await window.testGPU(paths):await window.testA2(paths),[mode,accepted]);
 fs.writeFileSync(path.join(output,process.env.A2_GPU?'webgpu-validation.json':'browser-validation.json'),JSON.stringify(r,null,2));console.log(JSON.stringify({gpu:r.adapter?r:undefined,renderer:r.renderer,webgpu:r.webgpu,render:r.models?.map(x=>[x.path,x.maxDelta,x.meanDelta,x.maskDifferent]),timing:r.timing},null,2))
}finally{if(browser)await browser.close();srv.close()}
