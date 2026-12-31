// Executed inside Chromium by compare.py. Load both versions independently.
async ({ models, rounds, frames }) => {
  const T = await import('three');
  const { GLTFLoader } = await import('/examples/jsm/loaders/GLTFLoader.js');
  const loader = new GLTFLoader();
  const renderer = new T.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  const gl = renderer.getContext();
  const gpu = gl.getExtension('WEBGL_debug_renderer_info');
  const result = {
    three: T.REVISION, renderer: gpu ? gl.getParameter(gpu.UNMASKED_RENDERER_WEBGL) : 'unknown',
    samples: gl.getParameter(gl.SAMPLES), models: {}, frames, blocks: []
  };
  function stage() {
    const s = new T.Scene();
    s.background = new T.Color(0xe8edef);
    const sun = new T.DirectionalLight(0xfff4df, 2.25);
    sun.position.set(4, 6, 4);
    s.add(sun, new T.HemisphereLight(0xe8f3ff, 0xd4c5b6, 2));
    return s;
  }
  const scenes = [stage(), stage()];
  const shot = stage(), eye = new T.OrthographicCamera(-1, 1, 1, -1, .01, 20);
  const views = [[0, 0, 1], [.64, .42, 1], [1, 0, 0], [-.6, .5, -1], [.4, -1, -.6]];
  const sheet = document.createElement('canvas');
  sheet.width = 1480;
  sheet.height = 126 + models.length * 216;
  const ctx = sheet.getContext('2d');
  function fill(color, ...rect) { ctx.fillStyle = color; ctx.fillRect(...rect); }
  function label(msg, x, y, size, color = '#193442') {
    ctx.fillStyle = color;
    ctx.font = 'bold ' + size + 'px "Noto Sans CJK TC", sans-serif';
    ctx.fillText(msg, x, y);
  }
  fill('#f9fafb', 0, 0, sheet.width, sheet.height);
  fill('#132e3a', 0, 0, sheet.width, 112);
  label('MESHMOOR    /    A1       幾何優化比較', 26, 46, 29, '#ffffff');
  label('模型  /  三角形數', 26, 91, 19, '#b3ccd6');
  label('原版     正面  ·  斜上  ·  側面', 250, 91, 21, '#ffffff');
  label('輸出     正面  ·  斜上  ·  側面', 870, 91, 21, '#7be3cb');
  label('Three.js  r' + T.REVISION + '     /     WebGL 2     /     同機位、同光源', 968, 45, 20, '#b3ccd6');
  renderer.setSize(480, 480);
  for (const [i, model] of models.entries()) {
    const pair = await Promise.all(model.urls.map(async url => (await loader.loadAsync(url)).scene));
    const bounds = new T.Box3().setFromObject(pair[0], true);
    const center = bounds.getCenter(new T.Vector3());
    // Frame using the original's projected dimensions for both models.
    const y = 120 + i * 216;
    const entry = result.models[model.path] = { changedPixels: [], calls: [], triangles: [] };
    const pivot = pair.map(obj => {
      const g = new T.Group();
      obj.position.sub(center);
      g.add(obj);
      return g;
    });
    for (const [v, direction] of views.entries()) {
      eye.position.set(...direction).normalize().multiplyScalar(5);
      eye.lookAt(0, 0, 0);
      eye.updateMatrixWorld();
      const ext = bounds.clone().translate(center.clone().negate()).applyMatrix4(eye.matrixWorldInverse);
      const scale = 1.08 * Math.max(ext.max.x, ext.max.y);
      eye.near = .01;
      eye.far = 10 + bounds.getSize(new T.Vector3()).length() * 2;
      eye.position.set(...direction).normalize().multiplyScalar(eye.far / 2);
      eye.zoom = 1 / scale;
      eye.updateProjectionMatrix();
      const pixels = pivot.map((obj, j) => {
        shot.add(obj);
        renderer.render(shot, eye);
        if (!v) {
          entry.calls.push(renderer.info.render.calls);
          entry.triangles.push(renderer.info.render.triangles);
        }
        if (v < 3) ctx.drawImage(renderer.domElement, 245 + j*620 + v*202, y, 200, 200);
        const data = new Uint32Array(480*480);
        gl.readPixels(0, 0, 480, 480, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(data.buffer));
        shot.remove(obj);
        return data;
      });
      let diff = 0;
      for (let k = 0; k < pixels[0].length; k++) diff += pixels[0][k] !== pixels[1][k];
      entry.changedPixels.push(diff);
    }
    if (entry.triangles.some((n, j) => n !== model.tris[j])) throw Error('triangle mismatch ' + model.path);
    label(model.name, 26, y+51, 25);
    label(model.tris.join(' → '), 26, y+94, 20);
    const delta = (1-model.tris[1]/model.tris[0])*100;
    label(delta ? '減少 ' + delta.toFixed(2) + '%' : '沿用原版', 26, y+135, 19, delta ? '#00745f' : '#607580');
    fill('#d9e1e4', 26, y+207, 1438, 1);
    pivot.forEach((obj, j) => {
      obj.scale.setScalar(1.8 / bounds.getSize(new T.Vector3()).length());
      obj.position.set(2*(i%5-2), i<5 ? 1 : -1, 0);
      scenes[j].add(obj);
    });
  }

  renderer.setSize(960, 432);
  const camera = new T.OrthographicCamera(-5, 5, 2.25, -2.25, .1, 20);
  camera.position.z = 10;
  const pixel = new Uint8Array(4);
  function run(j, n) {
    const s = scenes[j];
    const start = performance.now();
    for (let k=0; k<n; k++) {
      for (const obj of s.children) if (obj.isGroup) obj.rotation.set(.24, .55 + k*.012, 0);
      renderer.render(s, camera);
      // Block until the frame is complete, avoiding GPU command queue timing.
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
    }
    const ms = performance.now() - start;
    if (gl.isContextLost() || gl.getError() !== gl.NO_ERROR) throw Error('WebGL error');
    return { version: j ? 'after' : 'before', ms, fps: n*1000/ms,
             calls: renderer.info.render.calls, triangles: renderer.info.render.triangles };
  }
  run(0, 12);
  run(1, 12);
  for (let r=0; r<rounds; r++) {
    for (const j of [r%2, 1-r%2]) result.blocks.push(run(j, frames));
  }
  result.sheet = sheet.toDataURL('image/jpeg', .68).split(',')[1];
  return result;
}
