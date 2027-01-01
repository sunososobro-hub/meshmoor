export const limits = Object.freeze({silhouette: 0.001, maxChannel: 12, meanChannel: 0.6, timingPct: 5});
export const supported = p => /^(base|styles|phone)\/.*\.(glb|png|jpe?g|webp)$/i.test(p);
export const median = values => {const s=[...values].sort((a,b)=>a-b);return s.length%2?s[(s.length-1)/2]:(s[s.length/2-1]+s[s.length/2])/2;};
export const percentile = (values,q) => [...values].sort((a,b)=>a-b)[Math.max(0,Math.ceil(values.length*q)-1)];
export const percent = (a,b) => a>0?(b/a-1)*100:(b===0?0:Infinity);
export function viewIssues(v) {
  if (!v || !v.union) return ['empty render'];
  return [
    v.mask/v.union>limits.silhouette?'silhouette changed':null,
    v.max>limits.maxChannel?'large pixel difference':null,
    v.mean>limits.meanChannel?'mean pixel difference':null
  ].filter(Boolean);
}
export function stressVerdict(blocks) {
  if (blocks.length<5 || blocks.some(b=>b.some(a=>!a.length||a.some(x=>!Number.isFinite(x)||x<=0)))) return {status:'HOLD',reason:'insufficient timing data'};
  const all=[0,1].map(i=>blocks.flatMap(b=>b[i]));
  const average=a=>a.reduce((x,y)=>x+y,0)/a.length;
  const paired=blocks.map(([a,b])=>percent(average(a),average(b)));
  const fps=all.map(a=>1000/average(a)), p95ms=all.map(a=>percentile(a,.95));
  const medianDelta=median(paired), p95Delta=percent(...p95ms);
  return {status:medianDelta>limits.timingPct||p95Delta>limits.timingPct?'HOLD':'PASS',fps,p95ms,medianDelta,p95Delta,paired,blocks};
}
export function resourceIssues(before,after) {
  return Object.keys(before).filter(k=>Number.isFinite(before[k])&&Number.isFinite(after[k])&&after[k]>before[k]).map(k=>k+' increased');
}
export function verdict({issues=[],review=[],stress=[]}) {
  return issues.length||review.length||stress.some(s=>s.status!=='PASS')?'HOLD':'PASS';
}
