// 照片级模式：把当前画面冻结成静态场景，交给 GPU 路径追踪逐帧累积（真实的多次反弹、软阴影、金属互映）
import * as THREE from 'three';
import { WebGLPathTracer, DenoiseMaterial } from 'three-gpu-pathtracer';
import { FLOOR_Y } from './stage.js';

export function createPhoto({ renderer, scene, camera, stage, engine, onState }) {
  let pt = null, ps = null, dn = null, drt = null, token = 0, shown = 0; 
  const S = { max: 1500, active: false, start, stop, frame, get samples() { return pt ? pt.samples : 0; } };
  // 摄影棚环境 → 浮点全景图（路径追踪需要在 CPU 侧建重要性采样表）
  function envEquirect() {
    const crt = new THREE.WebGLCubeRenderTarget(1024, { type: THREE.HalfFloatType, generateMipmaps: false }), cc = new THREE.CubeCamera(1, 500, crt); cc.update(renderer, stage.env.scene);
    const W = 1024, H = 512, rt = new THREE.WebGLRenderTarget(W, H, { type: THREE.FloatType }), m = new THREE.ShaderMaterial({ uniforms: { c: { value: crt.texture } }, vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: 'varying vec2 v; uniform samplerCube c; void main(){ float u = (v.x - .5) * 6.2831853, t = (v.y - .5) * 3.14159265; vec3 d = vec3(cos(t) * cos(u), sin(t), cos(t) * sin(u)); gl_FragColor = vec4(min(textureCube(c, vec3(-d.x, d.y, d.z)).rgb, vec3(40.)), 1.); }', depthTest: false, depthWrite: false });
    stage.draw(m, rt); const px = new Float32Array(W * H * 4); renderer.readRenderTargetPixels(rt, 0, 0, W, H, px); renderer.setRenderTarget(null); rt.dispose(); crt.dispose(); m.dispose();
    const t = new THREE.DataTexture(px, W, H, THREE.RGBAFormat, THREE.FloatType); t.mapping = THREE.EquirectangularReflectionMapping; t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = THREE.RepeatWrapping; t.needsUpdate = true; return t;
  }
  let envTex = null;
  function snapshot() {
    const out = new THREE.Scene(), seen = o => { while (o) { if (!o.visible) return false; o = o.parent; } return true; }, m4 = new THREE.Matrix4(), cache = new Map();
    // 路径追踪按标准材质读取参数；自定义着色注入（脏污 / AO 体积）不参与，由真实光线替代
    const conv = m => { if (cache.has(m)) return cache.get(m); const c = m.clone(); c.onBeforeCompile = () => {}; if (m.uniformsK) { c.opacity = .12 + m.uniformsK.value * .5; } cache.set(m, c); return c; };
    engine.root.updateMatrixWorld(true);
    // 按材质合并成世界坐标网格（每材质一个 Mesh），镜像件翻转绕序
    const bins = new Map(), nm = new THREE.Matrix3();
    const add = (g, mats, w) => {
      const P = g.attributes.position.array, N = g.attributes.normal.array, U = g.attributes.uv.array, I = g.index.array, flip = w.determinant() < 0, e = w.elements; nm.getNormalMatrix(w); const n = nm.elements;
      for (const gr of g.groups) { const m = mats[gr.materialIndex]; let B = bins.get(m); if (!B) bins.set(m, B = { items: [], v: 0, i: 0 }); const map = new Map(), used = [], idx = new Uint32Array(gr.count);
        for (let k = 0; k < gr.count; k++) { const v = I[gr.start + k]; let q = map.get(v); if (q === undefined) { q = used.length; map.set(v, q); used.push(v); } idx[k] = q; }
        if (flip) for (let k = 0; k < idx.length; k += 3) { const t = idx[k + 1]; idx[k + 1] = idx[k + 2]; idx[k + 2] = t; }
        const p = new Float32Array(used.length * 3), nn = new Float32Array(used.length * 3), u = new Float32Array(used.length * 2);
        used.forEach((v, k) => { const x = P[v * 3], y = P[v * 3 + 1], z = P[v * 3 + 2], a = N[v * 3], b = N[v * 3 + 1], c = N[v * 3 + 2]; p[k * 3] = e[0] * x + e[4] * y + e[8] * z + e[12]; p[k * 3 + 1] = e[1] * x + e[5] * y + e[9] * z + e[13]; p[k * 3 + 2] = e[2] * x + e[6] * y + e[10] * z + e[14];
          const X = n[0] * a + n[3] * b + n[6] * c, Y = n[1] * a + n[4] * b + n[7] * c, Z = n[2] * a + n[5] * b + n[8] * c, l = Math.hypot(X, Y, Z) || 1; nn[k * 3] = X / l; nn[k * 3 + 1] = Y / l; nn[k * 3 + 2] = Z / l; u[k * 2] = U[v * 2]; u[k * 2 + 1] = U[v * 2 + 1]; });
        B.items.push([p, nn, u, idx]); B.v += used.length; B.i += idx.length; }
    };
    for (const o of engine.all) { if (!seen(o) || !o.geometry) continue; const mats = o.material.map(conv); if (o.isInstancedMesh) for (let i = 0; i < o.count; i++) { o.getMatrixAt(i, m4); add(o.geometry, mats, m4.clone().premultiply(o.matrixWorld)); } else add(o.geometry, mats, o.matrixWorld); }
    for (const [m, B] of bins) { const p = new Float32Array(B.v * 3), n = new Float32Array(B.v * 3), u = new Float32Array(B.v * 2), ix = new Uint32Array(B.i); let v = 0, i = 0; for (const [a, b, c, d] of B.items) { p.set(a, v * 3); n.set(b, v * 3); u.set(c, v * 2); for (let k = 0; k < d.length; k++) ix[i + k] = d[k] + v; v += a.length / 3; i += d.length; }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.BufferAttribute(n, 3)); g.setAttribute('uv', new THREE.BufferAttribute(u, 2)); g.setIndex(new THREE.BufferAttribute(ix, 1)); if (m.normalMap) g.computeTangents(); out.add(new THREE.Mesh(g, m)); }
    const cv = document.createElement('canvas'); cv.width = cv.height = 512; const c2 = cv.getContext('2d'), gr = c2.createRadialGradient(256, 256, 0, 256, 256, 256); gr.addColorStop(0, '#fff'); gr.addColorStop(.12, '#fff'); gr.addColorStop(.42, '#555'); gr.addColorStop(.8, '#000'); gr.addColorStop(1, '#000'); c2.fillStyle = gr; c2.fillRect(0, 0, 512, 512);
    const fl = new THREE.Mesh(new THREE.PlaneGeometry(1600, 1600).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x2c2d30, roughness: .42, metalness: 0, transparent: true, alphaMap: new THREE.CanvasTexture(cv) })); fl.position.y = FLOOR_Y; out.add(fl);
    const key = new THREE.RectAreaLight(0xfff1de, 26, 60, 60); key.position.set(-78, 118, 92); key.lookAt(0, 10, 0); out.add(key); const rim = new THREE.RectAreaLight(0xe4ecff, 11, 40, 60); rim.position.set(95, 80, -105); rim.lookAt(0, 12, 0); out.add(rim);
    out.environment = envTex ||= envEquirect(); out.environmentIntensity = scene.environmentIntensity; out.background = new THREE.Color(.030, .032, .036); return out;
  }
  async function start() {
    if (S.active) return; S.active = true; const my = ++token; shown = 0; onState('build', 0); await new Promise(r => setTimeout(r, 60)); if (my !== token) return;
    if (!pt) { pt = new WebGLPathTracer(renderer); pt.renderToCanvas = false; pt.rasterizeScene = false; pt.dynamicLowRes = false; pt.renderDelay = 0; pt.minSamples = 1; pt.fadeDuration = 0; pt.bounces = 5; pt.transmissiveBounces = 6; pt.filterGlossyFactor = .6; pt.tiles.set(2, 2); pt.textureSize.set(512, 512); }
    ps = snapshot(); try { pt.setScene(ps, camera); } catch (e) { console.error(e); stop(); return; } if (my !== token) return; S.ready = true;
  }
  function stop() { if (!S.active) return; token++; S.active = false; S.ready = false; onState('off', 0); }
  function frame() {
    if (!S.ready) return; if (pt.samples < S.max) pt.renderSample(); const n = Math.floor(pt.samples); if (n < 1) return;
    // 采样少时降噪强，随采样数增加自动淡出
    const k = Math.max(0, 1 - n / 900); let src = pt.target.texture;
    if (k > 0) { const w = pt.target.width, h = pt.target.height; if (!dn) { dn = new DenoiseMaterial(); dn.toneMapped = false; dn.blending = THREE.NoBlending; } if (!drt || drt.width !== w || drt.height !== h) { drt?.dispose(); drt = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType }); } dn.map = src; dn.sigma = 1.4 + 2.2 * k; dn.kSigma = 1; dn.threshold = .02 + .05 * k; stage.draw(dn, drt); src = drt.texture; }
    const u = stage.outM.uniforms; u.t.value = src; u.uEx.value = stage.exposure * 1.2; const g = u.uGrain.value; u.uGrain.value = .006; stage.draw(stage.outM, null); u.uGrain.value = g; if (n !== shown) { shown = n; onState('run', n); }
  }
  return S;
}
