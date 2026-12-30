import test from 'node:test';
import assert from 'node:assert/strict';
import {supported,viewIssues,stressVerdict,resourceIssues,verdict} from './policy.mjs';
test('select assets only, not version pointer',()=>{assert(supported('styles/taiwan/a.glb'));assert(supported('base/tex/x.PNG'));assert(!supported('games/tiecuo/version.json'));});
test('view accepts quantization noise but rejects visible damage',()=>{assert.deepEqual(viewIssues({union:1000,mask:0,max:4,mean:.1}),[]);assert(viewIssues({union:1000,mask:5,max:4,mean:.1}).includes('silhouette changed'));assert(viewIssues({union:1000,mask:0,max:40,mean:3}).length===2);assert(viewIssues({union:0}).length);});
test('5 percent limit uses paired times and tail',()=>{const b=x=>Array.from({length:5},()=>[[10,10],[x,x]]);assert.equal(stressVerdict(b(10.4)).status,'PASS');assert.equal(stressVerdict(b(10.6)).status,'HOLD');assert.equal(stressVerdict(b(8).slice(0,3)).status,'HOLD');});
test('resource regressions and uncertainty cannot pass',()=>{assert.deepEqual(resourceIssues({draws:4,triangles:10},{draws:5,triangles:10}),['draws increased']);assert.equal(verdict({review:['new asset']}),'HOLD');assert.equal(verdict({stress:[{status:'HOLD'}]}),'HOLD');assert.equal(verdict({}),'PASS');});
