// A single local meshoptimizer WASM instance processes both levels of a model.
import { silhouette } from './silhouette.mjs';
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const { MeshoptSimplifier: api } = await import(pathToFileURL(process.argv[2]).href);
await api.ready;
const { levels, groups } = JSON.parse(readFileSync(0, 'utf8'));

function reduce({ positions, indices, attributes, weights, locks }) {
  const vertices = Float32Array.from(positions.flat());
  const source = Uint32Array.from(indices);
  const channels = Float32Array.from(attributes.flat());
  const locked = Uint8Array.from(locks);
  const fits = silhouette(positions, source);
  return levels.map(([ratio, limit, minimum]) => {
    const target = Math.max(3, 3 * Math.floor(indices.length / 3 * ratio));
    for (let attempt = 0; attempt < 6; attempt++) {
      const [out, error] = api.simplifyWithAttributes(
        source, vertices, 3, channels, weights.length, weights, locked,
        target, limit / (2 ** attempt), ['Permissive', 'RegularizeLight']);
      if (out.length && fits(out, minimum)) return { indices: Array.from(out), error };
    }
    return { indices, error: 0 };
  });
}
process.stdout.write(JSON.stringify(groups.map(reduce)));
