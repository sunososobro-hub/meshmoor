// Optional game-level A/B, same already-built Tin checkout, two immutable Meshmoor worktrees.
// Uses Tin's existing local fake-map preview runner; never deploys or edits either repo.
import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {percent,limits} from './policy.mjs';
const a=Object.fromEntries(process.argv.slice(2).flatMap((s,i,v)=>s.startsWith('--')?[[s.slice(2),v[i+1]]]:[]));
if(!a.tin||!a.before||!a.after||!a.report||!a.out)throw Error('Usage: node tin-scenes.mjs --tin <built Tin checkout> --before <Meshmoor worktree> --after <worktree> --report <asset report.json> --out <dir>');
const root=path.resolve(a.tin),out=path.resolve(a.out),probe=fileURLToPath(new URL('./tin-probe.js',import.meta.url));
const views=['street=24.912878,121.143494,14,0,45','air=24.912380,121.144043,24,60,130','far=24.912131,121.144318,22,45,1500'];
const paths=JSON.parse(fs.readFileSync(a.report)).changed, results={},problems=[],coverage=new Set();
fs.mkdirSync(out,{recursive:true});
const build=path.resolve(process.env.BUILD||path.join(root,'build'));
if(!fs.existsSync(build))throw Error('Tin build not found');
for(const side of ['before','after']){
 const library=path.resolve(a[side]);
 const tracked=execFileSync('git',['-C',library,'ls-files'],{encoding:'utf8',maxBuffer:10e6}).split('\n');if(!tracked.some(p=>p.endsWith('.glb')))throw Error('Meshmoor worktree has no tracked assets');
 const text=execFileSync(process.execPath,[path.join(root,'tools/preview.mjs'),path.join(out,side),...views],{cwd:root,encoding:'utf8',maxBuffer:64e6,timeout:600000,env:{...process.env,BUILD:build,MESHMOOR:library,LIBRARY:'',NODRAW:'1',ENGINE:'old',PROBE:probe,EVAL:'assetScene()',TIME:'2026-12-26T04:00Z',SIZE:'932x381',WAIT:'12000',PHONE:'1',STORE:'{"quality":{"statusValue":"0"}}',QUERY:'nostats=1'}});
 fs.writeFileSync(path.join(out,side+'.log'),text);results[side]={};
 for(const v of views){const name=v.split('=')[0],line=text.split('\n').find(l=>l.startsWith(name+' ASSET_SCENE '));if(!line){problems.push(side+' '+name+': no measurement');continue;}const r=JSON.parse(line.slice(name.length+13));results[side][name]=r;if(!r.stable||!r.draws||!r.assets.length||r.failed.length)problems.push(side+' '+name+': unstable/empty/fallback requests');}
}
for(const v of views){let n=v.split('=')[0],x=results.before[n],y=results.after[n];if(!x||!y)continue;for(const p of paths)if(x.assets.includes(p)&&y.assets.includes(p))coverage.add(p);for(const k of ['draws','triangles'])if(percent(x[k],y[k])>limits.timingPct)problems.push(n+' '+k+' increased '+percent(x[k],y[k]).toFixed(2)+'%');}
if(!coverage.size)problems.push('none of the changed assets were observed in both runs');
const report={status:problems.length?'HOLD':'PASS',method:'Tin fixed synthetic map, WebGL2 draw submissions only (not FPS)',tinCommit:execFileSync('git',['-C',root,'rev-parse','HEAD'],{encoding:'utf8'}).trim(),coverage:[...coverage],totalChanged:paths.length,problems,results};
fs.writeFileSync(path.join(out,'report.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify({status:report.status,coverage:report.coverage,problems},null,2));process.exitCode=report.status==='PASS'?0:1;
