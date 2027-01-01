// Conservative offline screen-space guard, independent of Chromium. Project
// both sides of each primitive into the same frame and compare occupied pixels.
const size = 192;

function raster(points, ids) {
  const mask = new Uint8Array(size * size);
  for (let i = 0; i < ids.length; i += 3) {
    const a = points[ids[i]], b = points[ids[i+1]], c = points[ids[i+2]];
    const bottom = Math.ceil(Math.min(a[1], b[1], c[1]));
    const top = Math.max(a[1], b[1], c[1]);
    for (let y = bottom; y < top; y++) {
      let left = size, right = -1;
      for (let j = 0; j < 3; j++) {
        const p = j === 0 ? a : j === 1 ? b : c;
        const q = j === 0 ? b : j === 1 ? c : a;
        if ((p[1] > y) === (q[1] > y)) continue;
        const x = p[0] + (y - p[1]) * (q[0] - p[0]) / (q[1] - p[1]);
        left = Math.min(left, x);
        right = Math.max(right, x);
      }
      if (left < right) mask.fill(1, y*size + Math.ceil(left), y*size + Math.ceil(right));
    }
  }
  return mask;
}

export function silhouette(positions, source) {
  const views = [[0,0], [Math.PI/2,0], [0,Math.PI/2], [.6,.4], [-.9,.25]].map(([yaw, tilt]) => {
    const points = positions.map(([x,y,z]) => [
      x*Math.cos(yaw) - z*Math.sin(yaw),
      y*Math.cos(tilt) - (x*Math.sin(yaw) + z*Math.cos(yaw))*Math.sin(tilt)
    ]);
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (const i of source) {
      const [x,y] = points[i];
      x0 = Math.min(x0, x); x1 = Math.max(x1, x);
      y0 = Math.min(y0, y); y1 = Math.max(y1, y);
    }
    const scale = (size-3) / Math.max(x1-x0, y1-y0, 1e-12);
    for (const p of points) {
      p[0] = (p[0]-x0)*scale + 1.5;
      p[1] = (p[1]-y0)*scale + 1.5;
    }
    return { points, reference: raster(points, source) };
  });
  return (candidate, minimum) => views.every(({ points, reference }) => {
    const mask = raster(points, candidate);
    let union = 0, overlap = 0;
    for (let i=0; i<mask.length; i++) {
      union += mask[i] | reference[i];
      overlap += mask[i] & reference[i];
    }
    return union === 0 || overlap >= minimum*union;
  });
}
