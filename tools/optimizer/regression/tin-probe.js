// Injected into Tin's local preview runner, not shipped in the game.
(() => {
  let seed=744;Math.random=()=> (seed=seed*16807%2147483647)/2147483647;
  const reads=new Map(),failed=new Set(),plain=window.fetch;
  window.fetch=async function(...args){
    const url=String(args[0]?.url??args[0]);
    const prefix='https://models.jovenven.com/o/';
    if(!url.startsWith(prefix))return plain.apply(this,args);
    const p=decodeURIComponent(url.slice(prefix.length).split('?')[0]);
    try{const r=await plain.apply(this,args);if(r.ok)reads.set(p,(reads.get(p)||0)+1);else failed.add(p);return r;}
    catch(e){failed.add(p);throw e;}
  };
  const P=window.WebGL2RenderingContext?.prototype;
  if(!P)return;
  let draw=0,tri=0,last={draws:0,triangles:0};
  const wrap=(key,vertices,instances)=>{const old=P[key];if(!old)return;P[key]=function(...a){draw++;if(a[0]===4)tri+=Math.floor(a[vertices]/3)*(instances===undefined?1:a[instances]);return old.apply(this,a);};};
  wrap('drawArrays',2);wrap('drawElements',1);wrap('drawRangeElements',3);wrap('drawArraysInstanced',2,3);wrap('drawElementsInstanced',1,4);
  const tick=()=>{last={draws:draw,triangles:tri};draw=tri=0;requestAnimationFrame(tick);};requestAnimationFrame(tick);
  const sample=()=>new Promise(resolve=>{let n=0,draws=0,triangles=0;const f=()=>{draws=Math.max(draws,last.draws);triangles=Math.max(triangles,last.triangles);if(++n===30)resolve({draws,triangles});else requestAnimationFrame(f);};requestAnimationFrame(f);});
  window.assetScene=async()=>{let prev='',stable=0,current;for(let i=0;i<15;i++){current=await sample();const t=JSON.stringify(current);stable=t===prev?stable+1:0;prev=t;if(stable>=3&&current.draws>0)break;await new Promise(r=>setTimeout(r,500));}return 'ASSET_SCENE '+JSON.stringify({...current,stable:stable>=3,assets:[...reads.keys()].sort(),failed:[...failed]});};
})();
