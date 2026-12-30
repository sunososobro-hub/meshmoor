#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import os from 'node:os';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import chromium from '@sparticuz/chromium';
import {chromium as pw} from 'playwright-core';
import validator from 'gltf-validator';
import {supported,verdict,limits} from './policy.mjs';
const here=path.dirname(fileURLToPath(import.meta.url));
const args=Object.fromEntries(process.argv.slice(2).map((v,i,a)=>v.startsWith('--')?[v.slice(2),a[i+1]]:null).filter(Boolean));
if(!args.out||(!args.base&&!(args.before&&args.after&&args.paths)))throw Error('Usage: node run.mjs --base <git-ref> --out <dir> [--counts 100,1000] OR --before <dir> --after <dir> --paths <JSON array or A2 report> --out <dir>');
const out=path.resolve(args.out),counts=(args.counts||'100,1000').split(',').map(Number);
if(!counts.length||counts.some(n=>!Number.isInteger(n)||n<1||n>1000))throw Error('invalid stress counts');
fs.mkdirSync(out,{recursive:true});
const git=(...a)=>execFileSync('git',a,{encoding:'utf8',maxBuffer:128*1024*1024}).trim();
let before,after,paths,baseSHA=null,headSHA=null,tmp,server,browser;
const report={limits,baseSHA:null,headSHA:null,changed:[],added:[],deleted:[],sizes:[],review:[],validation:[],rows:[],stress:[],issues:[],status:'HOLD'};
const safe=(root,p)=>{if(typeof p!=='string'||p.includes('\0')||path.isAbsolute(p))throw Error('invalid path');const f=path.resolve(root,p);if(!f.startsWith(root+path.sep))throw Error('path outside root');return f;};
function glbJSON(file){const d=fs.readFileSync(file);if(d.length<20||d.toString('ascii',0,4)!=='glTF'||d.readUInt32LE(4)!==2||d.readUInt32LE(8)!==d.length)throw Error('invalid GLB header');return JSON.parse(d.subarray(20,20+d.readUInt32LE(12)).toString());}
function walk(root,rel){const f=path.join(root,rel);if(!fs.existsSync(f))return [];return fs.readdirSync(f,{withFileTypes:true}).flatMap(x=>x.isDirectory()?walk(root,rel+'/'+x.name):x.isFile()?[rel+'/'+x.name]:[]);}
const namedNodes=j=>(j.nodes||[]).filter(n=>n.name).map(n=>[n.name,n.translation||null,n.rotation||null,n.scale||null,n.matrix||null,n.extras||null]).sort((a,b)=>JSON.stringify(a).localeCompare(JSON.stringify(b)));
const semanticMaterials=j=>(j.materials||[]).map(x=>x.name).filter(n=>n&&!/^(Material_\d+|c_[0-9a-f]{6}|a2_batch_\d+)$/i.test(n)).sort();
async function validate(root,p){const f=safe(root,p),bytes=fs.readFileSync(f);const r=await validator.validateBytes(new Uint8Array(bytes),{uri:p,maxIssues:1000,externalResourceFunction:async uri=>{if(/^[a-z]+:/i.test(uri))throw Error('nonlocal URI');return new Uint8Array(fs.readFileSync(safe(root,path.relative(root,path.resolve(path.dirname(f),decodeURIComponent(uri))))));}});return {errors:r.issues.numErrors,warnings:r.issues.numWarnings,messages:r.issues.messages.filter(x=>x.severity<=1).slice(0,20)};}
function dependent(root,images){if(!images.size)return [];const hits=[];for(const p of ['base','styles','phone'].flatMap(d=>walk(root,d)).filter(p=>p.endsWith('.glb'))){try{const j=glbJSON(safe(root,p));if((j.images||[]).some(im=>im.uri&&!im.uri.startsWith('data:')&&images.has(path.posix.normalize(path.posix.join(path.posix.dirname(p),decodeURIComponent(im.uri))))))hits.push(p);}catch(e){report.review.push(p+': unable to scan texture references: '+e.message);}}return hits;}
try{
 if(args.base){baseSHA=git('rev-parse',args.base+'^{commit}');headSHA=git('rev-parse','HEAD');after=git('rev-parse','--show-toplevel');
  paths=execFileSync('git',['diff','--name-only','--no-renames','-z',baseSHA,headSHA],{cwd:after,encoding:'utf8'}).split('\0').filter(supported);
  if(paths.length){tmp=fs.mkdtempSync(path.join(os.tmpdir(),'asset-regression-'));before=path.join(tmp,'before');execFileSync('git',['worktree','add','--detach',before,baseSHA],{cwd:after,stdio:'inherit'});}
 }else{before=path.resolve(args.before);after=path.resolve(args.after);const j=JSON.parse(fs.readFileSync(args.paths));paths=Array.isArray(j)?j:Object.keys(j).filter(p=>j[p].status==='candidate');if(paths.some(p=>!supported(p)))throw Error('unsupported explicit asset path');}
 report.baseSHA=baseSHA;report.headSHA=headSHA;
 paths=[...new Set(paths)].sort();
 if(!paths.length&&args['require-changes']==='yes')report.issues.push('no changed assets in optimization gate');
 if(paths.length){
  const images=new Set(paths.filter(p=>!p.endsWith('.glb')));paths=[...new Set([...paths,...dependent(before,images),...dependent(after,images)])].sort();
  for(const p of paths){const a=fs.existsSync(safe(before,p)),b=fs.existsSync(safe(after,p));if(a&&b)report.changed.push(p);else if(b){report.added.push(p);report.review.push(p+': new asset, no baseline');}else{report.deleted.push(p);report.review.push(p+': removed asset');}}
  for(const p of [...report.changed,...report.added]){
   try{if(p.endsWith('.glb')){const v=await validate(after,p);const item={path:p,after:v};if(v.errors)report.issues.push(p+': glTF validator '+v.errors+' error(s)');
     if(report.changed.includes(p)){const a=glbJSON(safe(before,p)),b=glbJSON(safe(after,p));item.before=await validate(before,p);if(JSON.stringify(namedNodes(a))!==JSON.stringify(namedNodes(b)))report.issues.push(p+': named nodes/transforms/extras changed');if(JSON.stringify(semanticMaterials(a))!==JSON.stringify(semanticMaterials(b)))report.issues.push(p+': named semantic materials changed');}
     report.validation.push(item);}
    if(report.changed.includes(p)){const bytes=[fs.statSync(safe(before,p)).size,fs.statSync(safe(after,p)).size];report.sizes.push({path:p,bytes});if(bytes[1]>bytes[0])report.issues.push(p+': file size increased');}
   }catch(e){report.issues.push(p+': validation failed: '+e.message);}
  }
 }
 if(report.changed.length){
  const roots={before,after},deps=path.join(here,'node_modules');
  server=http.createServer((req,res)=>{
   try{const url=new URL(req.url,'http://127.0.0.1'),u=decodeURIComponent(url.pathname);if(u==='/'){res.setHeader('Content-Type','text/html');res.end('<!doctype html><script type="importmap">{"imports":{"three":"/deps/three/build/three.module.js"}}</script><script type="module" src="/harness.mjs"></script>');return;}
    let f;if(u==='/harness.mjs'||u==='/policy.mjs')f=path.join(here,u.slice(1));else if(u.startsWith('/deps/three/'))f=safe(deps,u.slice(6));else {const [side,...rest]=u.slice(1).split('/');if(!roots[side])throw Error('not found');f=safe(roots[side],rest.join('/'));}
    if(!fs.statSync(f).isFile())throw Error('not a file');res.setHeader('Content-Type',({'.mjs':'text/javascript','.js':'text/javascript','.glb':'model/gltf-binary','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp'})[path.extname(f)]||'application/octet-stream');fs.createReadStream(f).pipe(res);
   }catch{res.writeHead(404);res.end();}
  });
  await new Promise(r=>server.listen(0,'127.0.0.1',r));
  const executablePath=process.env.CHROME||await chromium.executablePath();
  browser=await pw.launch({executablePath,headless:true,args:[...chromium.args,'--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  const page=await browser.newPage({viewport:{width:800,height:600}}), errors=[];
  page.on('console',m=>{if(m.text().startsWith('checked ')||m.text().startsWith('stress '))console.log(m.text());});
  page.on('pageerror',e=>errors.push(e.message));
  page.on('requestfailed',q=>errors.push(q.url()+': '+q.failure()?.errorText));
  await page.goto('http://127.0.0.1:'+server.address().port);await page.waitForFunction(()=>window.runRegression,{},{timeout:30000});
  const r=await page.evaluate(async params=>window.runRegression(params),{paths:report.changed,counts});report.renderer=r.renderer;report.three=r.three;report.stress=r.stress;
  for(const [i,row] of r.rows.entries()){if(row.image){const f='compare-'+String(i+1).padStart(3,'0')+'.png';fs.writeFileSync(path.join(out,f),Buffer.from(row.image,'base64'));row.image=f;}report.rows.push(row);for(const issue of row.issues)report.issues.push(row.path+': '+issue);}
  report.issues.push(...errors.map(e=>'browser: '+e));
 }
 report.status=verdict(report);
}catch(e){report.issues.push(String(e.stack||e));report.status='HOLD';}
finally{if(browser)await browser.close();if(server)await new Promise(r=>server.close(r));if(tmp){try{execFileSync('git',['worktree','remove','--force',before],{cwd:after,stdio:'ignore'});}finally{fs.rmSync(tmp,{recursive:true,force:true});}}fs.writeFileSync(path.join(out,'report.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify({status:report.status,changed:report.changed.length,added:report.added.length,deleted:report.deleted.length,issues:report.issues,review:report.review,stress:report.stress.map(({blocks,...x})=>x)},null,2));}
process.exitCode=report.status==='PASS'?0:1;
