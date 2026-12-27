// Offline finishing pass for the freshly generated Concrete048 terrain set.
// Run once after ground.py. Requires Node and ImageMagick with WebP support.
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const root = fileURLToPath(new URL('../../base/textures/terrain/', import.meta.url));
const file = kind => root + 'concrete_' + kind + '.webp';
const read = kind => execFileSync('convert', [file(kind), '-depth', '8', 'rgb:-']);
const c = read('c'), n = read('n'), mask = read('mask');
const size = 512, count = size ** 2;
if ([c,n,mask].some(m => m.length !== count*3)) throw Error('Expected 512px terrain set');
const clip = x => Math.max(0,Math.min(1,x));
const byte = x => Math.round(255*clip(x/255));
const smooth = t => t*t*(3-2*t);
const index = (x,y) => (x&511) + (y&511)*size;
let seed = 827;
function field(step) {
    const side = size/step;
    const grid = Float32Array.from({length:side*side}, () => {
        seed = (Math.imul(seed,1664525)+1013904223)>>>0;
        return seed/2147483648-1;
    });
    const get = (x,y) => grid[(x&(side-1))+side*(y&(side-1))];
    return (x,y) => {
        x/=step; y/=step;
        const i=Math.floor(x), j=Math.floor(y), u=smooth(x-i), v=smooth(y-j);
        const row = k => get(i,k)*(1-u)+get(i+1,k)*u;
        return row(j)*(1-v)+row(j+1)*v;
    };
}
const layers = [128,64,32,16,8,4,2,1].map(field);
const height = new Float32Array(count);
const pixel = fn => {
    for(let y=0;y<size;y++) for(let x=0;x<size;x++) fn(x,y,index(x,y));
};
pixel((x,y,i) => {
    const [a,b,d,e,f,g,h,s] = layers.map(sample=>sample(x,y));
    const j=3*i;
    // Broken edges of worn cement paste, with fine mineral deposits.
    const wear = a*.48+b*.45+d*.34+e*.24+f*.18+g*.14+h*.11+s*.07;
    const exposed = smooth(clip((wear-.08)*3.4));
    const salt = Math.exp(-(((wear-.22)*19)**2));
    const pore = clip((136-c[j]+6*h+3*s)/19);
    const tone = 5.5-19*exposed+5*salt+3*e+2*f+2*g-10*pore;
    for(let k=0;k<3;k++) c[j+k]=byte(c[j+k]+tone+(c[j+k]-139)*.32-k*exposed*1.6);
    mask[j]=byte(176+.56*(mask[j]-200)+51*exposed+16*pore+9*d+7*f);
    mask[j+1]=mask[j+2]=0;
    height[i]=-.16*exposed-.11*pore+.027*f+.016*g+.01*h;
});
pixel((x,y,i) => {
    const j=3*i;
    const u=(n[j]-127.5)/127.5+(height[index(x-1,y)]-height[index(x+1,y)])*.5;
    const v=(n[j+1]-127.5)/127.5+(height[index(x,y+1)]-height[index(x,y-1)])*.5;
    const z=(n[j+2]-127.5)/127.5, scale=127.5/Math.hypot(u,v,z);
    [u,v,z].forEach((value,k)=>n[j+k]=byte(127.5+scale*value));
});
for(const [kind,input,quality] of [['c',c,85],['n',n,90],['mask',mask,82]]) {
    execFileSync('convert',['-size','512x512','-depth','8','rgb:-','-define','webp:method=6',
        '-quality',String(quality),file(kind)],{input});
}
