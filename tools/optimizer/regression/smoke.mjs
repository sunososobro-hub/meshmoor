import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const temp=fs.mkdtempSync(path.join(os.tmpdir(),'asset-gate-smoke-'));
const dir=path.dirname(fileURLToPath(import.meta.url)),p='base/texture.png';
try {
 const colors=['iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAYAAABytg0kAAAAEUlEQVR4nGP4z8DwH4QZYAwAR8oH+WdZbrcAAAAASUVORK5CYII=','iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAYAAABytg0kAAAAEElEQVR4nGNgYPj/H4KhDAA/0gf5tBJPzQAAAABJRU5ErkJggg=='];
 const before=path.join(temp,'before'),after=path.join(temp,'after');
 for(const side of [before,after]){fs.mkdirSync(path.join(side,'base'),{recursive:true});fs.writeFileSync(path.join(side,p),Buffer.from(colors[0],'base64'));}
 const paths=path.join(temp,'paths.json');fs.writeFileSync(paths,JSON.stringify([p]));
 function run(name){const out=path.join(temp,name);const x=spawnSync(process.execPath,[path.join(dir,'run.mjs'),'--before',before,'--after',after,'--paths',paths,'--out',out],{stdio:'inherit',timeout:120000});return {code:x.status,report:JSON.parse(fs.readFileSync(path.join(out,'report.json')))};}
 const good=run('same');assert.equal(good.code,0);assert.equal(good.report.status,'PASS');
 fs.writeFileSync(path.join(after,p),Buffer.from(colors[1],'base64'));
 const bad=run('damage');assert.equal(bad.code,1);assert.equal(bad.report.status,'HOLD');assert(bad.report.issues.some(x=>x.includes('pixels changed')));
 console.log('browser smoke: unchanged image PASS; altered image HOLD');
}finally{fs.rmSync(temp,{recursive:true,force:true});}
