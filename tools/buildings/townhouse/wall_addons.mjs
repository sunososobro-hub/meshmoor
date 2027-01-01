// Pictures of the parts made by wall_addons.py on flat walls: THREE_DIR=<npm three 0.170> node tools/buildings/townhouse/wall_addons.mjs <out folder> [picture …]. Needs playwright and Chrome.
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module'; import { fileURLToPath } from 'node:url';
const require = createRequire(import.meta.url), ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '../../..'), THREE_DIR = process.env.THREE_DIR, [OUT, ...ONLY] = process.argv.slice(2);
const { chromium } = (() => { for (const p of [process.env.PLAYWRIGHT, 'playwright', '/opt/npm-tools/node_modules/playwright'].filter(Boolean)) try { return require(p) } catch (e) { } throw new Error('playwright not found') })();
const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.webp': 'image/webp' };
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]), f = u.startsWith('/three/') ? path.join(THREE_DIR, u.slice(7)) : path.join(ROOT, u); fs.readFile(f, (e, b) => { r.writeHead(e ? 404 : 200, { 'content-type': TYPE[path.extname(f)] || 'application/octet-stream' }); r.end(b) }) }); await new Promise(y => srv.listen(0, '127.0.0.1', y));
const WALL = '#e9e4da', Y = .12;                // Y: foot of the balcony door above the floor, as in front_balcony
const front = x => [['front_balcony', '', x, 3.6, 0, 0, WALL], ['door_balcony', '', x, 3.6 + Y, -1.3], ['ac_split', '', x - 1.4, 3.7, -1.05, 90]];
const mine = (x, y, lv = '', ac = true) => [['balcony', lv, x, y, 0, 0, WALL], ['door_balcony', '', x, y, 0], ...(ac ? [['ac_split', '', x - 1.35, y + .34, .54, 90]] : [])];
const door = (x, y) => [x - 1.2, y, x + 1.2, y + 2.2];
const y = 3.6 + Y, pair = { walls: [{ x0: -6.75, x1: -2.25, h: 3.6, tint: WALL }, { x0: -2.25, x1: 2.25, h: 6.9, tint: WALL, holes: [door(0, y)] }], put: [...front(-4.5), ...mine(0, y)] };
const lods = { walls: [{ x0: -6.5, x1: 6.5, h: 6.9, tint: WALL, holes: [door(-4, y), door(0, y), door(4, y)] }], put: [...mine(-4, y, '', false), ...mine(0, y, '_mid', false), ...mine(4, y, '_far', false)] };
const VIEWS = {
  balcony_street: [pair, [1.6, 1.7, 8.5], [-2.1, 4.9, 0], 48, 1600, 900], balcony_front: [pair, [-2.25, 4.9, 11], [-2.25, 5.1, 0], 30, 1600, 900], balcony_above: [pair, [1.9, 7.6, 4.6], [-.4, 4.5, .2], 52, 1600, 900], balcony_side: [pair, [4.6, 5.3, 1.9], [0, 4.7, .4], 44, 1600, 900], balcony_below: [pair, [-1.6, 1.6, 3.2], [0, 4.1, .4], 52, 1600, 900], balcony_lod: [lods, [0, 2.2, 13.5], [0, 4.9, 0], 40, 1600, 900]
};
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'], ...(process.env.CHROME ? { executablePath: process.env.CHROME } : {}) }), p = await b.newPage(); p.on('console', m => /error/i.test(m.type()) && console.log(m.text())); p.on('pageerror', e => console.log('ERROR', e.message)); p.setDefaultTimeout(600000);
await p.goto(`http://127.0.0.1:${srv.address().port}/tools/buildings/townhouse/wall_addons.html`); await p.waitForFunction('window.ready', null, { timeout: 600000 }); fs.mkdirSync(OUT, { recursive: true });
for (const [n, v] of Object.entries(VIEWS)) if (!ONLY.length || ONLY.some(o => n.startsWith(o))) { fs.writeFileSync(path.join(OUT, n + '.png'), Buffer.from((await p.evaluate(v => shot(...v), v)).split(',')[1], 'base64')); console.log(n) }
await b.close(); srv.close();
