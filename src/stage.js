// 摄影棚：HDR 软箱环境、主/轮廓光与柔和阴影、镜面展台、SSAO + 辉光 + 电影色调后期
import * as THREE from 'three';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { FullScreenQuad } from 'three/examples/jsm/postprocessing/Pass.js';

export const FLOOR_Y = -38;
export function studioEnv(renderer) {
  const sc = new THREE.Scene(); const col = v => new THREE.Color(v[0], v[1], v[2]);
  const room = new THREE.Mesh(new THREE.SphereGeometry(200, 48, 32), new THREE.ShaderMaterial({ side: THREE.BackSide, vertexShader: 'varying vec3 d; void main(){ d = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `varying vec3 d; void main(){ vec3 n = normalize(d); float h = n.y; vec3 c = mix(vec3(.16,.165,.18), vec3(.05,.055,.065), smoothstep(-.05,.9,h)); c = mix(c, vec3(.10,.095,.09), smoothstep(.0,-.25,h)); c += vec3(.10,.09,.08) * exp(-pow((h - .02) * 9., 2.)); gl_FragColor = vec4(c, 1.); }` }));
  sc.add(room);
  const add = (w, h, c, dir, dist, roll = 0) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: col(c), side: THREE.DoubleSide, toneMapped: false })); m.position.set(...dir).normalize().multiplyScalar(dist); m.lookAt(0, 0, 0); m.rotateZ(roll); sc.add(m); };
  add(90, 42, [7.5, 7.4, 7.2], [-.35, 1, .55], 95, .15);           // 顶部主软箱
  add(26, 95, [5.2, 5.4, 5.9], [-1, .32, .75], 100);               // 左前竖条
  add(18, 110, [4.6, 4.4, 4.1], [1, .25, .85], 110);               // 右前竖条
  add(120, 9, [5, 5.2, 5.8], [.1, .55, -1], 100);                  // 后方轮廓灯带
  add(14, 80, [3.6, 3.9, 4.6], [-.8, .2, -1], 110); add(14, 80, [4.4, 3.9, 3.3], [1, .15, -.7], 110);
  for (let i = 0; i < 7; i++) add(5, 5, [26, 25, 23], [-1.2 + i * .4, .95, -.25], 90);   // 射灯点阵
  for (let i = 0; i < 5; i++) add(4, 4, [20, 20, 21], [-.8 + i * .4, .8, 1.1], 92);
  add(110, 60, [.42, .40, .38], [0, -1, .3], 70);                  // 地面反光
  const pm = new THREE.PMREMGenerator(renderer); const rt = pm.fromScene(sc, 0, 1, 500); pm.dispose(); sc.updateMatrixWorld(true); return { tex: rt.texture, scene: sc };
}

export function createStage({ renderer, scene, camera }) {
  const env = studioEnv(renderer); scene.environment = env.tex; scene.environmentIntensity = 1.12; scene.background = new THREE.Color(0x0c0d10);
  const key = new THREE.SpotLight(0xfff1de, 92000, 420, .42, .7, 2); key.position.set(-78, 118, 92); key.target.position.set(0, 12, 0); key.castShadow = true;
  key.shadow.mapSize.set(4096, 4096); key.shadow.camera.near = 60; key.shadow.camera.far = 300; key.shadow.bias = -.00025; key.shadow.normalBias = .05; key.shadow.radius = 3.5;
  const rim = new THREE.SpotLight(0xdfe8ff, 62000, 420, .5, .8, 2); rim.position.set(95, 80, -105); rim.target.position.set(0, 12, 0);
  const fill = new THREE.DirectionalLight(0xfff0e0, .35); fill.position.set(60, 30, 120);
  scene.add(key, key.target, rim, rim.target, fill);
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;

  /* ---- 地面：深灰环氧地坪 + 模糊镜面反射 ---- */
  const rfl = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, samples: 0 });
  const fu = { tR: { value: rfl.texture }, uRes: { value: new THREE.Vector2() }, uRK: { value: 1 } };
  const fm = new THREE.MeshStandardMaterial({ color: 0x34363a, metalness: 0, roughness: .5, envMapIntensity: .25 });
  fm.onBeforeCompile = s => {
    Object.assign(s.uniforms, fu); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP;').replace('#include <project_vertex>', '#include <project_vertex>\n vWP = (modelMatrix * vec4(transformed,1.)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vWP; uniform sampler2D tR; uniform vec2 uRes; uniform float uRK; float hf(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233))) * 43758.5453); }`)
      .replace('#include <opaque_fragment>', `
        float R = length(vWP.xz); vec2 suv = gl_FragCoord.xy / uRes; suv.y = 1. - suv.y; vec3 rc = vec3(0); float a0 = hf(gl_FragCoord.xy) * 6.283;
        for (int i = 0; i < 12; i++) { float a = a0 + float(i) * 2.4, r = sqrt((float(i) + .5) / 12.) * .011; rc += textureLod(tR, suv + vec2(cos(a), sin(a) * 1.6) * r, 2.2).rgb; } rc /= 12.;
        float fr = .055 + .75 * pow(1. - max(dot(normalize(vViewPosition), normal), 0.), 4.); outgoingLight += rc * fr * uRK;
        outgoingLight *= 1. - .62 * exp(-(vWP.x * vWP.x / 900. + vWP.z * vWP.z / 700.)) ; float fade = smoothstep(430., 60., R); fade *= fade; outgoingLight = mix(vec3(.030, .032, .036), outgoingLight, fade);
        #include <opaque_fragment>`);
  };
  const floor = new THREE.Mesh(new THREE.CircleGeometry(460, 96), fm); floor.rotation.x = -Math.PI / 2; floor.position.y = FLOOR_Y; floor.receiveShadow = true; scene.add(floor);
  // 背景渐变穹顶
  const dome = new THREE.Mesh(new THREE.SphereGeometry(900, 48, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, vertexShader: 'varying vec3 d; void main(){ d = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: 'varying vec3 d; float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233))) * 43758.5453); } void main(){ vec3 n = normalize(d); vec3 c = mix(vec3(.030,.032,.036), vec3(.010,.011,.013), smoothstep(-.05, .75, n.y)); c += vec3(.020,.022,.026) * exp(-pow((n.y - .10) * 4.5, 2.)); c += (h(gl_FragCoord.xy) - .5) * .0016; gl_FragColor = vec4(c, 1.); }' }));
  dome.renderOrder = -10; scene.add(dome);

  /* ---- 后期 ---- */
  let W = 1, H = 1, pr = 1; const hf = { type: THREE.HalfFloatType };
  let rtMain, rtAO, rtAO2, rtBloom; const bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), .10, .45, 2.2);
  const vs = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }';
  const aoM = new THREE.ShaderMaterial({ uniforms: { tD: { value: null }, uP: { value: new THREE.Matrix4() }, uPi: { value: new THREE.Matrix4() }, uR: { value: 2.2 }, uRes: { value: new THREE.Vector2() } }, vertexShader: vs, depthTest: false, depthWrite: false,
    fragmentShader: `varying vec2 vUv; uniform sampler2D tD; uniform mat4 uP, uPi; uniform float uR; uniform vec2 uRes;
      vec3 vp(vec2 u){ float d = textureLod(tD, u, 0.).x; vec4 q = uPi * vec4(vec3(u, d) * 2. - 1., 1.); return q.xyz / q.w; }
      float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
      void main(){ float d0 = textureLod(tD, vUv, 0.).x; if (d0 >= 1.) { gl_FragColor = vec4(1); return; } vec3 P = vp(vUv); vec2 px = 1. / uRes;
        vec3 l = P - vp(vUv - vec2(px.x, 0)), r = vp(vUv + vec2(px.x, 0)) - P, b = P - vp(vUv - vec2(0, px.y)), t = vp(vUv + vec2(0, px.y)) - P;
        vec3 N = normalize(cross(abs(l.z) < abs(r.z) ? l : r, abs(b.z) < abs(t.z) ? b : t)); float rad = uR * uP[1][1] / -P.z * .5; float a0 = ign(gl_FragCoord.xy) * 6.283, occ = 0.; const int ND = 5, NS = 5;
        for (int i = 0; i < ND; i++) { float a = a0 + float(i) * 6.283 / float(ND); vec2 dir = vec2(cos(a) * uP[0][0] / uP[1][1], sin(a)); float h = .12, j = fract(a0 * 7.13 + float(i) * .37);
          for (int k = 0; k < NS; k++) { vec2 u = vUv + dir * rad * (float(k) + .25 + j * .75) / float(NS); vec3 D = vp(u) - P; float L = length(D); float s = dot(D, N) / max(L, 1e-4); float w = clamp(1. - L * L / (uR * uR), 0., 1.); if (s > h) { occ += (s - h) * w; h = mix(h, s, w); } } }
        gl_FragColor = vec4(clamp(1. - occ / float(ND) * 1.25, 0., 1.), -P.z, 0, 1); }` });
  const blM = new THREE.ShaderMaterial({ uniforms: { t: { value: null }, d: { value: new THREE.Vector2() } }, vertexShader: vs, depthTest: false, depthWrite: false,
    fragmentShader: `varying vec2 vUv; uniform sampler2D t; uniform vec2 d; void main(){ vec2 c = textureLod(t, vUv, 0.).xy; float s = c.x, w = 1.; for (int i = -3; i <= 3; i++) { if (i == 0) continue; vec2 q = textureLod(t, vUv + d * float(i), 0.).xy; float k = exp(-float(i * i) * .12) * max(0., 1. - abs(q.y - c.y) * 1.6); s += q.x * k; w += k; } gl_FragColor = vec4(s / w, c.y, 0, 1); }` });
  const outM = new THREE.ShaderMaterial({ uniforms: { t: { value: null }, ao: { value: null }, uAO: { value: 1 }, uEx: { value: 1 }, uT: { value: 0 }, uGrain: { value: .012 } }, vertexShader: vs, depthTest: false, depthWrite: false,
    fragmentShader: `varying vec2 vUv; uniform sampler2D t, ao; uniform float uAO, uEx, uT, uGrain; float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)) + uT) * 43758.5453); }
      vec3 aces(vec3 c){ mat3 a = mat3(.59719,.07600,.02840,.35458,.90834,.13383,.04823,.01566,.83777), b = mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602); c = a * c; c = (c * (c + .0245786) - .000090537) / (c * (.983729 * c + .4329510) + .238081); return clamp(b * c, 0., 1.); }
      void main(){ vec3 c = textureLod(t, vUv, 0.).rgb; vec2 q = vUv - .5; c *= uEx * (1. - dot(q, q) * .55); c = aces(c); c = mix(c * 12.92, 1.055 * pow(c, vec3(1. / 2.4)) - .055, step(.0031308, c)); c += (h(gl_FragCoord.xy) - .5) * uGrain; gl_FragColor = vec4(c, 1.); }` });
  const mulM = new THREE.ShaderMaterial({ uniforms: { t: { value: null }, ao: { value: null }, uAO: { value: .85 } }, vertexShader: vs, depthTest: false, depthWrite: false,
    fragmentShader: 'varying vec2 vUv; uniform sampler2D t, ao; uniform float uAO; void main(){ vec3 c = textureLod(t, vUv, 0.).rgb; float a = mix(1., texture2D(ao, vUv).x, uAO); vec3 k = c / (max(max(c.r, c.g), max(c.b, 1e-4))); c *= mix(vec3(a), vec3(1.), (1. - a) * .35 * k); gl_FragColor = vec4(min(c, vec3(60.)), 1.); }' });
  const q = new FullScreenQuad(); const draw = (m, rt) => { q.material = m; renderer.setRenderTarget(rt); q.render(renderer); };
  const Q = { ao: true, reflect: true, bloom: true };
  function resize(w, h, dpr) {
    W = w; H = h; pr = dpr; renderer.setPixelRatio(dpr); renderer.setSize(w, h); const x = Math.floor(w * dpr), y = Math.floor(h * dpr);
    [rtMain, rtAO, rtAO2, rtBloom].forEach(r => r && r.dispose());
    rtMain = new THREE.WebGLRenderTarget(x, y, { ...hf, samples: 4 }); rtMain.depthTexture = new THREE.DepthTexture(x, y, THREE.FloatType);
    rtBloom = new THREE.WebGLRenderTarget(x, y, hf); rtAO = new THREE.WebGLRenderTarget(x, y, { type: THREE.HalfFloatType, format: THREE.RGBAFormat }); rtAO2 = rtAO.clone();
    bloom.setSize(x, y); rfl.setSize(x >> 1, y >> 1); fu.uRes.value.set(x, y); aoM.uniforms.uRes.value.set(x, y);
  }
  const rc = new THREE.PerspectiveCamera(), mir = new THREE.Matrix4().makeScale(1, -1, 1); const clip = new THREE.Plane(new THREE.Vector3(0, 1, 0), -FLOOR_Y);
  function reflect() {
    camera.updateMatrixWorld(); const m = new THREE.Matrix4().makeTranslation(0, 2 * FLOOR_Y, 0).multiply(mir);
    rc.matrixAutoUpdate = false; rc.matrixWorldAutoUpdate = false;
    // 镜像场景：视图矩阵 = V·M，绕序翻转由投影矩阵 Y 翻转抵消
    rc.matrixWorldInverse.copy(camera.matrixWorldInverse).multiply(m); rc.matrixWorld.copy(rc.matrixWorldInverse).invert(); rc.projectionMatrix.copy(camera.projectionMatrix); rc.projectionMatrixInverse.copy(camera.projectionMatrixInverse);
    const e = rc.projectionMatrix.elements; e[1] *= -1; e[5] *= -1; e[9] *= -1; e[13] *= -1; rc.projectionMatrixInverse.copy(rc.projectionMatrix).invert();
    floor.visible = false; const cp = renderer.clippingPlanes, sm = renderer.shadowMap.autoUpdate; renderer.clippingPlanes = [clip]; renderer.shadowMap.autoUpdate = false; const upd = rc.updateMatrixWorld; rc.updateMatrixWorld = () => {};
    renderer.setRenderTarget(rfl); renderer.clear(); renderer.render(scene, rc); rc.updateMatrixWorld = upd; renderer.clippingPlanes = cp; renderer.shadowMap.autoUpdate = sm; floor.visible = true;
  }
  const S = { key, rim, fill, floor, dome, env, bloom, Q, resize, exposure: 1, rfl, fu,
    render(t = 0) {
      if (Q.reflect && camera.position.y > FLOOR_Y + 1) { reflect(); fu.uRK.value = 1; } else fu.uRK.value = 0;
      renderer.setRenderTarget(rtMain); renderer.clear(); renderer.render(scene, camera);
      let src = rtMain;
      if (Q.ao) { aoM.uniforms.tD.value = rtMain.depthTexture; aoM.uniforms.uP.value.copy(camera.projectionMatrix); aoM.uniforms.uPi.value.copy(camera.projectionMatrixInverse); draw(aoM, rtAO); blM.uniforms.t.value = rtAO.texture; blM.uniforms.d.value.set(1 / rtAO.width, 0); draw(blM, rtAO2); blM.uniforms.t.value = rtAO2.texture; blM.uniforms.d.value.set(0, 1 / rtAO.height); draw(blM, rtAO); }
      mulM.uniforms.t.value = rtMain.texture; mulM.uniforms.ao.value = rtAO.texture; mulM.uniforms.uAO.value = Q.ao ? .9 : 0; draw(mulM, rtBloom); src = rtBloom;
      if (Q.bloom) bloom.render(renderer, null, src, 0, false);
      outM.uniforms.t.value = src.texture; outM.uniforms.uEx.value = S.exposure; outM.uniforms.uT.value = t % 10; draw(outM, null);
    },
    outM, draw,
  };
  return S;
}
