// Render final baked files, including their authored material sides and textures.
async models => {
  const T = await import('three');
  const { GLTFLoader } = await import('/examples/jsm/loaders/GLTFLoader.js');
  const r = new T.WebGLRenderer({alpha:true, antialias:true, preserveDrawingBuffer:true});
  const size = 144, gl = r.getContext();
  r.setSize(size, size);
  const scene = new T.Scene(), sun = new T.DirectionalLight(0xfff4df, 2.25);
  sun.position.set(4, 6, 4);
  scene.add(sun, new T.HemisphereLight(0xe8f3ff, 0xd4c5b6, 2));
  const camera = new T.OrthographicCamera(-1, 1, 1, -1, .01, 20);
  const directions = [[.62,.37,1], [0,0,1], [1,0,0], [-1,.2,.3], [-.5,.4,-1], [.4,-1,-.6]];
  function draw(obj) {
    scene.add(obj);
    r.render(scene, camera);
    scene.remove(obj);
    const data = new Uint8Array(size*size*4);
    gl.readPixels(0, 0, size, size, gl.RGBA, gl.UNSIGNED_BYTE, data);
    if (gl.isContextLost() || gl.getError() !== gl.NO_ERROR) throw Error('WebGL error');
    return data;
  }
  function compare(a, b) {
    let union = 0, overlap = 0, diff = 0, holes = 0;
    for (let k=0; k<a.length; k+=4) {
      union += Math.max(a[k+3], b[k+3]);
      overlap += Math.min(a[k+3], b[k+3]);
      for (let c=0; c<3; c++) diff += Math.abs(a[k+c]-b[k+c]);
      // A fully lost pixel surrounded by solid source coverage suggests a
      // hole or a flipped face. Exclude the silhouette's one-pixel fringe.
      if (a[k+3] === 255 && b[k+3] === 0) {
        let solid = true;
        for (let x=-1; x<=1; x++) for (let y=-1; y<=1; y++)
          if (a[k+3+4*(x+y*size)] !== 255) solid = false;
        if (solid) holes++;
      }
    }
    return {pixels: union/255, iou: union ? overlap/union : 1,
            mae: union ? diff/(3*union) : 0, holes};
  }
  const results = {};
  for (const {path, urls} of models) {
    const objects = {}, manager = new T.LoadingManager(), loader = new GLTFLoader(manager);
    let failed = false;
    manager.onError = () => { failed = true; };
    try {
      for (const [key,url] of Object.entries(urls)) objects[key] = (await loader.loadAsync(url)).scene;
      if (failed) throw Error('texture unavailable');
      const bounds = new T.Box3().setFromObject(objects.near, true);
      const center = bounds.getCenter(new T.Vector3());
      const diameter = bounds.getSize(new T.Vector3()).length();
      if (!diameter) throw Error('empty scene');
      const rows = {};
      for (const [key, obj] of Object.entries(objects)) {
        if (!new T.Box3().setFromObject(obj, true).equals(bounds)) throw Error('world bounds');
        obj.position.sub(center).multiplyScalar(2/diameter);
        obj.scale.multiplyScalar(2/diameter);
        rows[key] = [];
      }
      for (const direction of directions) {
        camera.position.set(...direction).normalize().multiplyScalar(5);
        camera.lookAt(0,0,0);
        camera.updateMatrixWorld();
        const ext = bounds.clone().translate(center.clone().negate()).applyMatrix4(camera.matrixWorldInverse);
        camera.zoom = diameter / (2.14*Math.max(ext.max.x, ext.max.y, diameter*.001));
        camera.updateProjectionMatrix();
        const reference = draw(objects.near);
        const calls = r.info.render.calls;
        for (const [key,obj] of Object.entries(objects)) if (key !== 'near') {
          rows[key].push(compare(reference, draw(obj)));
          if (r.info.render.calls !== calls) throw Error('draw calls changed');
        }
      }
      delete rows.near;
      results[path] = rows;
    } catch(e) {
      results[path] = {error: String(e)};
    } finally {
      for (const obj of Object.values(objects)) obj.traverse(o => {
        o.geometry?.dispose();
        for (const m of [].concat(o.material || [])) {
          for (const v of Object.values(m)) if (v?.isTexture) v.dispose();
          m.dispose();
        }
      });
    }
  }
  r.dispose();
  return results;
}
