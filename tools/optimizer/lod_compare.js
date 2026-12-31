// Run by lod_compare.py. All resources are fulfilled locally.
async ({ models, rounds, frames, audit }) => {
  const T = await import('three');
  const { GLTFLoader } = await import('/examples/jsm/loaders/GLTFLoader.js');
  const loader = new GLTFLoader();
  const r = new T.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  const gl = r.getContext(), gpu = gl.getExtension('WEBGL_debug_renderer_info');
  const result = { three: T.REVISION, samples: gl.getParameter(gl.SAMPLES), frames,
    renderer: gpu ? gl.getParameter(gpu.UNMASKED_RENDERER_WEBGL) : 'unknown',
    models: {}, runs: {}, summary: {} };
  const scene = new T.Scene(), sun = new T.DirectionalLight(0xfff4df, 2.25);
  sun.position.set(4, 6, 4);
  scene.add(sun, new T.HemisphereLight(0xe8f3ff, 0xd4c5b6, 2));
  const eye = new T.OrthographicCamera(-1, 1, 1, -1, .01, 20);
  const views = [[.62, .37, 1], [0, 0, 1], [1, 0, 0], [-.7, .42, -1], [-1, .1, .4]];
  const sheet = document.createElement('canvas');
  sheet.width = 2400;
  sheet.height = 2*(140+models.length*260);
  const ctx = sheet.getContext('2d');
  ctx.scale(2, 2);
  function fill(color, ...rect) { ctx.fillStyle = color; ctx.fillRect(...rect); }
  function label(msg, x, y, size, color = '#163440') {
    ctx.fillStyle = color;
    ctx.font = 'bold ' + size + 'px "Noto Sans CJK TC", sans-serif';
    ctx.fillText(msg, x, y);
  }
  fill('#f8fafb', 0, 0, 1200, sheet.height);
  fill('#123442', 0, 0, 1200, 126);
  label('MESHMOOR    /    A' + (audit ? 4 : 3) + '     近中遠景模型比較', 26, 45, 28, '#fff');
  label('同角度、同光源、等比例放大檢視    •    數字為三角形數', 620, 44, 18, '#c3dce4');
  label('模型', 26, 100, 20, '#b6ced7');
  ['近景   /   原版', '中景   /   MID', '遠景   /   FAR'].forEach((name, j) =>
    label(name, 274+j*336, 100, 21, j ? '#76e0cb' : '#fff'));

  function shot(obj, size) {
    if (r.domElement.width !== size) r.setSize(size, size);
    scene.add(obj);
    r.render(scene, eye);
    scene.remove(obj);
  }
  function read(obj, size) {
    shot(obj, size);
    const pixels = new Uint8Array(size*size*4);
    gl.readPixels(0, 0, size, size, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
    return pixels;
  }
  function compare(a, b) {
    let union = 0, overlap = 0, diff = 0;
    for (let k=0; k<a.length; k+=4) {
      union += Math.max(a[k+3], b[k+3]);
      overlap += Math.min(a[k+3], b[k+3]);
      for (let c=0; c<3; c++) diff += Math.abs(a[k+c]-b[k+c]);
    }
    if (!overlap) throw Error('empty view');
    return { iou: overlap/union, mae: diff/(3*union) };
  }
  const all = [];
  for (const [i, model] of models.entries()) {
    const trio = await Promise.all(model.urls.map(async u => (await loader.loadAsync(u)).scene));
    const bounds = trio.map(o => new T.Box3().setFromObject(o, true));
    if (bounds.some(b => !b.equals(bounds[0]))) throw Error('bounds: '+model.path);
    const center = bounds[0].getCenter(new T.Vector3());
    const diameter = bounds[0].getSize(new T.Vector3()).length();
    const objects = trio.map(obj => {
      const g = new T.Group();
      obj.position.sub(center);
      g.add(obj);
      g.scale.setScalar(2/diameter);
      return g;
    });
    all.push(objects);
    const row = result.models[model.path] = { triangles: [], calls: [], views: [[], []] };
    const y = 138+i*260;
    label(String(i+1).padStart(2, '0'), 26, y+80, 17, '#467683');
    label(model.name, 26, y+117, 23);
    fill('#cfdbdf', 26, y+252, 1152, 1);
    for (const [v, direction] of views.entries()) {
      eye.position.set(...direction).normalize().multiplyScalar(5);
      eye.lookAt(0, 0, 0);
      eye.updateMatrixWorld();
      const ext = bounds[0].clone().translate(center.clone().negate()).applyMatrix4(eye.matrixWorldInverse);
      eye.zoom = diameter/(2.14*Math.max(ext.max.x, ext.max.y));
      eye.updateProjectionMatrix();
      if (!v) objects.forEach((obj, j) => {
        shot(obj, 512);
        row.triangles.push(r.info.render.triangles);
        row.calls.push(r.info.render.calls);
        if (row.triangles[j] !== model.tris[j] || row.calls[j] !== row.calls[0])
          throw Error('draw mismatch: '+model.path);
        const x = 177 + j*336;
        fill('#e8edef', x, y, 330, 211);
        ctx.drawImage(r.domElement, x+60, y, 210, 210);
        const pct = Math.round(100*(1-model.tris[j]/model.tris[0]));
        label(model.tris[j].toLocaleString('en-US') + (j ? '    −'+pct+'%' : ''),
              x+(j ? 106 : 137), y+238, 18, j ? '#006e60' : '#153545');
      });
      [128, 56].forEach((size, k) => {
        row.views[k].push(compare(read(objects[0], size), read(objects[k+1], size)));
      });
    }
  }
  result.sheet = sheet.toDataURL('image/jpeg', .94).split(',')[1];
  const small = document.createElement('canvas');
  small.width = sheet.width/2;
  small.height = sheet.height/2;
  small.getContext('2d').drawImage(sheet, 0, 0, small.width, small.height);
  result.preview = small.toDataURL('image/jpeg', .76).split(',')[1];

  // Benchmark at matched screen sizes, with only one version drawn per object.
  if (rounds) {
    r.setSize(960, 432);
    scene.background = new T.Color(0xe8edef);
    const camera = new T.OrthographicCamera(-480, 480, 216, -216, .1, 1000);
    camera.position.z = 500;
    const pixel = new Uint8Array(4);
    const layouts = {
      near: Array(10).fill(0), mid: Array(10).fill(1), far: Array(10).fill(2), mixed: [0,1,2,2,1,2,0,2,1,2]
    };
    function run(layout, useLOD, n) {
      const group = all.map((levels, i) => {
        const obj = levels[useLOD ? layout[i] : 0];
        obj.position.set(190*(i%5-2), i<5 ? 103 : -103, 0);
        obj.scale.setScalar([90, 64, 28][layout[i]]);
        scene.add(obj);
        return obj;
      });
      const start = performance.now();
      for (let k=0; k<n; k++) {
        for (const obj of group) obj.rotation.set(.22, .35 + k*.015, 0);
        r.render(scene, camera);
        gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
      }
      const ms = performance.now() - start;
      group.forEach(o => scene.remove(o));
      if (gl.isContextLost() || gl.getError() !== gl.NO_ERROR) throw Error('WebGL failure');
      return { ms, fps: n*1000/ms, calls: r.info.render.calls, triangles: r.info.render.triangles };
    }
    for (const [key, layout] of Object.entries(layouts)) {
      result.runs[key] = [];
      run(layout, false, 8);
      run(layout, true, 8);
    }
    for (let i=0; i<rounds; i++) {
      for (const [name, layout] of Object.entries(layouts)) {
        // Rotate distance assignments. With ten rounds each model appears
        // twice near, three times in the middle and five times in the far row.
        const placement = layout.slice(i%10).concat(layout.slice(0, i%10));
        const pair = {};
        for (const key of i%2 ? ['lod','original'] : ['original','lod'])
          pair[key] = run(placement, key === 'lod', frames);
        result.runs[name].push(pair);
      }
    }
  }
  return result;
}
