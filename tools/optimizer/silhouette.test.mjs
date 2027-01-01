import { test } from 'node:test';
import assert from 'node:assert/strict';
import { silhouette } from './silhouette.mjs';

test('an interior gap fails even with unchanged outer dimensions', () => {
  const positions = [[0,0,0], [1,0,0], [1,1,0], [0,1,0], [.5,.5,0]];
  const ids = [0,1,4, 1,2,4, 2,3,4, 3,0,4];
  const fits = silhouette(positions, ids);
  assert.ok(fits([0,1,2, 2,3,0], .99));
  assert.ok(!fits(ids.slice(3), .95));
});
