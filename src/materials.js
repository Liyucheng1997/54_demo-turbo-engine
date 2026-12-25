// 写实材质：贴图全部在启动时程序化生成（可平铺），另在着色器里注入 AO 体积与宏观脏污
import * as THREE from 'three';

/* ---------- 可平铺噪声 ---------- */
function rng(seed) { let s = seed >>> 0; return () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) + 0x9e3779b9 | 0), ((s ^ (s >>> 13)) >>> 0) / 4294967296); }
function vnoise(S, cells, seed) {
  const r = rng(seed), g = new Float32Array(cells * cells); for (let i = 0; i < g.length; i++) g[i] = r();
  const o = new Float32Array(S * S), k = cells / S;
  for (let y = 0; y < S; y++) { const fy = y * k, iy = fy | 0, ty = fy - iy, sy = ty * ty * (3 - 2 * ty), y0 = iy % cells * cells, y1 = (iy + 1) % cells * cells;
    for (let x = 0; x < S; x++) { const fx = x * k, ix = fx | 0, tx = fx - ix, sx = tx * tx * (3 - 2 * tx), x0 = ix % cells, x1 = (ix + 1) % cells;
      const a = g[y0 + x0] + (g[y0 + x1] - g[y0 + x0]) * sx, b = g[y1 + x0] + (g[y1 + x1] - g[y1 + x0]) * sx; o[y * S + x] = a + (b - a) * sy; } }
  return o;
}
function fbm(S, cells, oct, seed, gain = .5) { const o = new Float32Array(S * S); let a = 1, t = 0; for (let i = 0; i < oct && cells << i <= S; i++) { const n = vnoise(S, cells << i, seed + i * 17); for (let j = 0; j < o.length; j++) o[j] += n[j] * a; t += a; a *= gain; } for (let j = 0; j < o.length; j++) o[j] /= t; return o; }
function worley(S, cells, seed, warp, wAmp = 0) {
  const r = rng(seed), px = new Float32Array(cells * cells), py = new Float32Array(cells * cells); for (let i = 0; i < px.length; i++) { px[i] = r(); py[i] = r(); }
  const f1 = new Float32Array(S * S), f2 = new Float32Array(S * S), k = cells / S;
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    const j = y * S + x; let fx = x * k, fy = y * k; if (warp) { fx += (warp[j] - .5) * wAmp; fy += (warp[(j + S * 37 + 91) % (S * S)] - .5) * wAmp; }
    const ix = Math.floor(fx), iy = Math.floor(fy); let a = 9, b = 9;
    for (let v = -1; v < 2; v++) for (let u = -1; u < 2; u++) { const cx = ix + u, cy = iy + v, q = ((cy % cells + cells) % cells) * cells + (cx % cells + cells) % cells; const dx = cx + px[q] - fx, dy = cy + py[q] - fy, d = dx * dx + dy * dy; if (d < a) { b = a; a = d; } else if (d < b) b = d; }
    f1[j] = Math.sqrt(a); f2[j] = Math.sqrt(b);
  }
  return [f1, f2];
}
function tex(S, fn, srgb = false) {
  const d = new Uint8Array(S * S * 4); for (let i = 0; i < S * S; i++) { const c = fn(i); d[i * 4] = c[0]; d[i * 4 + 1] = c[1]; d[i * 4 + 2] = c[2]; d[i * 4 + 3] = 255; }
  const t = new THREE.DataTexture(d, S, S, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t;
}
function normalFrom(h, S, k) { return tex(S, i => { const x = i % S, y = i / S | 0; const dx = (h[y * S + (x + 1) % S] - h[y * S + (x + S - 1) % S]) * k, dy = (h[((y + 1) % S) * S + x] - h[((y + S - 1) % S) * S + x]) * k; const l = 1 / Math.hypot(dx, dy, 1); return [(-dx * l * .5 + .5) * 255, (-dy * l * .5 + .5) * 255, (l * .5 + .5) * 255]; }); }
const u8 = v => Math.max(0, Math.min(255, v * 255));
const roughFrom = (h, S, lo, hi) => tex(S, i => { const v = u8(lo + (hi - lo) * h[i]); return [255, v, 255]; });
const tint = (h, S, lo, hi) => tex(S, i => { const v = u8(lo + (hi - lo) * h[i]); return [v, v, v]; }, true);

export function makeMaterials(shared) {
  const S = 512, T = {};
  { // 砂铸铝
    const a = fbm(S, 64, 3, 1, .7), b = fbm(S, 8, 4, 5), h = a.map((v, i) => v * .8 + b[i] * .9); const [w] = worley(S, 70, 9); for (let i = 0; i < h.length; i++) h[i] -= Math.max(0, .28 - w[i]) * 1.1;
    T.castN = normalFrom(h, S, 2.6); T.castR = roughFrom(b.map((v, i) => v * .6 + a[i] * .4), S, .72, 1); T.castC = tint(b.map((v, i) => v * .7 + a[i] * .3), S, .86, 1);
  }
  { // 法拉利红色皱纹漆：密集圆粒 + 沟壑
    const wp = fbm(S, 24, 3, 21); const [f1, f2] = worley(S, 46, 22, wp, 1.1); const f = fbm(S, 96, 2, 31);
    const h = f1.map((v, i) => { const e = Math.min(1, (f2[i] - v) * 2.4); return Math.sqrt(e) * .8 + f[i] * .18; });
    T.wrN = normalFrom(h, S, 2.4); T.wrR = tex(S, i => [255, u8(.95 - h[i] * .32), 0]); T.wrC = tint(h, S, .52, 1.02);
  }
  { // 机加工刀纹
    const n = new Float32Array(S * S), r = rng(77), row = new Float32Array(S); for (let y = 0; y < S; y++) row[y] = r() * .6 + .4 * Math.sin(y / S * Math.PI * 2 * 48); const w = fbm(S, 8, 3, 41);
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) n[y * S + x] = row[y] * .5 + w[y * S + x] * .6;
    T.maN = normalFrom(n, S, .32); T.maR = roughFrom(n, S, .75, 1); T.maC = tint(w, S, .92, 1);
  }
  { // 拉丝 / 磨削（各向同性化）
    const n = fbm(S, 128, 2, 55), w = fbm(S, 6, 4, 56); T.stN = normalFrom(n, S, .35); T.stR = roughFrom(w.map((v, i) => v * .8 + n[i] * .2), S, .6, 1);
  }
  { // 缸壁网纹
    const h = new Float32Array(S * S).fill(.5); const r = rng(91); for (let k = 0; k < 90; k++) { const c = r() * S, sgn = k & 1 ? 1 : -1; for (let x = 0; x < S; x++) { const y = ((c + sgn * x) % S + S) % S | 0; h[y * S + x] -= .25; } }
    T.boN = normalFrom(h, S, .6); T.boR = roughFrom(h, S, .7, 1);
  }
  { // 塑料咬花 / 橡胶
    const n = fbm(S, 100, 2, 61, .8), w = fbm(S, 5, 4, 62); T.plN = normalFrom(n, S, 1.1); T.plR = roughFrom(w, S, .75, 1);
  }
  { // 铸铁 / 高温钢：粗颗粒 + 热斑
    const a = fbm(S, 40, 4, 71, .65), b = fbm(S, 4, 5, 72); T.irN = normalFrom(a, S, 4.2); T.irR = roughFrom(b, S, .7, 1);
    T.irC = tex(S, i => { const v = .66 + a[i] * .3, k = b[i]; return [u8(v * (1 + (k - .5) * .16)), u8(v), u8(v * (1 - (k - .5) * .16))]; }, true);
  }
  { // 碳纤维 2×2 斜纹
    const n = 16; const f = i => { const x = i % S, y = i / S | 0; const u = x / S * n, v = y / S * n; const cu = u | 0, cv = v | 0; const over = ((cu + cv) & 3) < 2; return [over, u - cu, v - cv]; };
    T.cfC = tex(S, i => { const [o, a, b] = f(i); const e = o ? b : a, v = (o ? .20 : .10) * (.55 + .45 * Math.sin(e * Math.PI)); return [u8(v), u8(v), u8(v * 1.05)]; }, true);
    T.cfN = tex(S, i => { const [o, a, b] = f(i); const e = ((o ? b : a) - .5) * .7; return o ? [128, u8(.5 + e * .5), 235] : [u8(.5 + e * .5), 128, 235]; });
  }
  const rep = (t, cm) => { const c = t.clone(); c.repeat.set(1 / cm, 1 / cm); c.needsUpdate = true; return c; };
  const R = {}; // 缩放后的贴图缓存
  const tx = (k, cm) => (R[k + cm] ||= rep(T[k], cm));
  const mk = (o, C = THREE.MeshPhysicalMaterial) => {
    const { n, ns = 1, r, c, cm = 4, dirt = 0, ...p } = o; const m = new C(p);
    if (n) { m.normalMap = tx(n, cm); m.normalScale.set(ns, ns); } if (r) m.roughnessMap = tx(r, cm); if (c) m.map = tx(c, cm);
    m.userData.dirt = dirt; inject(m, shared); return m;
  };
  const M = {
    cast:   mk({ color: 0xcfcfcc, metalness: .92, roughness: .52, n: 'castN', ns: .75, r: 'castR', c: 'castC', cm: 3.4, dirt: .28 }),
    castdk: mk({ color: 0x9a9b9a, metalness: .9, roughness: .6, n: 'castN', ns: .9, r: 'castR', c: 'castC', cm: 3.4, dirt: .45 }),
    mach:   mk({ color: 0xd3d4d5, metalness: 1, roughness: .3, n: 'maN', ns: .8, r: 'maR', c: 'maC', cm: 3, dirt: .12 }),
    bore:   mk({ color: 0xc4c6c8, metalness: 1, roughness: .27, n: 'boN', ns: .7, r: 'boR', cm: 2.2, dirt: .1 }),
    cut:    mk({ color: 0xe8b400, metalness: 0, roughness: .42, clearcoat: .5, clearcoatRoughness: .3, dirt: 0 }),
    redwrinkle: mk({ color: 0xb40812, metalness: 0, roughness: .62, n: 'wrN', ns: 1.0, r: 'wrR', c: 'wrC', cm: 4.2, dirt: .12, specularIntensity: .9 }),
    iron:   mk({ color: 0x7a716a, metalness: .86, roughness: .62, n: 'irN', ns: .8, r: 'irR', c: 'irC', cm: 4.5, dirt: .5 }),
    heat:   mk({ color: 0xa08f7d, metalness: .95, roughness: .44, n: 'irN', ns: .16, r: 'irR', c: 'irC', cm: 8, dirt: .5 }),
    steel:  mk({ color: 0xc8c9cb, metalness: 1, roughness: .26, n: 'stN', ns: .5, r: 'stR', cm: 4, dirt: .1 }),
    ground: mk({ color: 0xd9dadc, metalness: 1, roughness: .13, n: 'stN', ns: .2, r: 'stR', cm: 4, dirt: .06 }),
    forged: mk({ color: 0x8d8f93, metalness: .95, roughness: .5, n: 'castN', ns: .45, r: 'castR', cm: 5, dirt: .25 }),
    steeldk: mk({ color: 0x4a4b4e, metalness: .95, roughness: .42, n: 'stN', ns: .6, r: 'stR', cm: 4, dirt: .15 }),
    zinc:   mk({ color: 0xc9c2a4, metalness: 1, roughness: .3, n: 'stN', ns: .5, r: 'stR', cm: 5, dirt: .15, iridescence: .35, iridescenceIOR: 1.6, iridescenceThicknessMinimum: 200, iridescenceThicknessMaximum: 420 }),
    gold:   mk({ color: 0xc79a4a, metalness: 1, roughness: .3, n: 'stN', ns: .4, r: 'stR', cm: 5, dirt: .1 }),
    titan:  mk({ color: 0xa39c92, metalness: 1, roughness: .4, n: 'stN', ns: .6, r: 'stR', cm: 4, dirt: .12 }),
    pistonal: mk({ color: 0xcfcfcd, metalness: .97, roughness: .3, n: 'maN', ns: .7, r: 'maR', cm: 2.4, dirt: .08 }),
    copper: mk({ color: 0xa86a48, metalness: 1, roughness: .28, n: 'stN', ns: .4, r: 'stR', cm: 4, dirt: .1 }),
    black:  mk({ color: 0x17181a, metalness: 0, roughness: .5, n: 'plN', ns: .5, r: 'plR', cm: 2.6, dirt: .15 }),
    blackpaint: mk({ color: 0x121315, metalness: .1, roughness: .34, n: 'plN', ns: .18, r: 'plR', cm: 5, clearcoat: .35, clearcoatRoughness: .35, dirt: .15 }),
    rubber: mk({ color: 0x141414, metalness: 0, roughness: .78, n: 'plN', ns: .8, r: 'plR', cm: 3, dirt: .3 }),
    tire:   mk({ color: 0x161617, metalness: 0, roughness: .86, n: 'plN', ns: 1, r: 'plR', cm: 6, dirt: .35 }),
    ceramic: mk({ color: 0xf1efe8, metalness: 0, roughness: .22, clearcoat: .8, clearcoatRoughness: .08 }),
    carbon: mk({ color: 0xffffff, metalness: .1, roughness: .5, n: 'cfN', ns: .4, c: 'cfC', cm: 3.2, clearcoat: 1, clearcoatRoughness: .06 }),
    label:  mk({ color: 0xe9e9e6, metalness: 0, roughness: .5 }),
    yellow: mk({ color: 0xe6b012, metalness: 0, roughness: .45 }),
    blue:   mk({ color: 0x1c3fa8, metalness: .2, roughness: .4 }),
    rim:    mk({ color: 0x3a3c40, metalness: .85, roughness: .32, n: 'stN', ns: .3, r: 'stR', cm: 7, clearcoat: .6, clearcoatRoughness: .15, dirt: .12 }),
    friction: mk({ color: 0x57493c, metalness: .1, roughness: .9, n: 'castN', ns: .8, cm: 3 }),
    gearOn: mk({ color: 0xffc04a, metalness: 1, roughness: .25, emissive: 0x6b3a00, emissiveIntensity: .9 }),
    redcal: mk({ color: 0xb00a12, metalness: .1, roughness: .32, clearcoat: .8, clearcoatRoughness: .12, dirt: .05 }),
    chrome: mk({ color: 0xdfe1e4, metalness: 1, roughness: .07 }),
  };
  for (const k in M) M[k].name = k;
  // 高亮：克隆材质并加自发光
  const vars = new Map(); const variant = m => { if (vars.has(m)) return vars.get(m); const c = m.clone(); c.onBeforeCompile = m.onBeforeCompile; c.customProgramCacheKey = m.customProgramCacheKey; if (m.uniformsK) c.uniformsK = m.uniformsK; c.emissive = new THREE.Color(0xff3a10); c.emissiveIntensity = .16; vars.set(m, c); return c; };
  // 透视外壳：菲涅耳玻璃
  const gh = (color) => { const m = new THREE.MeshPhysicalMaterial({ color, metalness: .1, roughness: .25, transparent: true, opacity: 1, depthWrite: false, side: THREE.FrontSide }); m.uniformsK = { value: .15 };
    m.onBeforeCompile = s => { s.uniforms.uGK = m.uniformsK; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uGK;').replace('#include <opaque_fragment>', `float ndv = abs(dot(normal, normalize(vViewPosition))); diffuseColor.a = clamp(uGK * uGK * .75 + .012 + pow(1. - ndv, 2.6) * (.10 + uGK * .8), 0., 1.); outgoingLight = min(outgoingLight, vec3(1.2));
      #include <opaque_fragment>`); }; m.customProgramCacheKey = () => 'ghost'; return m; };
  const ghost = { cool: gh(0x9fb2c8), red: gh(0xd2202c), warm: gh(0xb98a68) };
  return { M, T, variant, ghost };
}

/* ---------- 着色器注入：AO 体积（L1 球谐可见度）+ 宏观脏污 ---------- */
function inject(m, sh) {
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, sh.uniforms); s.uniforms.uDirt = { value: this?.userData?.dirt ?? m.userData.dirt ?? 0 };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP; varying vec3 vWN;')
      .replace('#include <project_vertex>', `#include <project_vertex>
        vec4 wpA = vec4(transformed, 1.0); vec3 wnA = objectNormal;
        #ifdef USE_INSTANCING
          wpA = instanceMatrix * wpA; wnA = mat3(instanceMatrix) * wnA;
        #endif
        vWP = (modelMatrix * wpA).xyz; vWN = mat3(modelMatrix) * wnA;`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vWP; varying vec3 vWN; uniform highp sampler3D uAoVol; uniform vec3 uAoLo, uAoHi; uniform float uAoK, uDirt; uniform mat4 uAoMat;
      float h31(vec3 p){ p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
      float n3(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z); }
      vec4 aoSample(vec3 wp, vec3 n){ vec3 q = (wp + n * .75 - uAoLo) / (uAoHi - uAoLo); vec3 e = min(q, 1. - q); float in_ = smoothstep(-.005, .03, min(e.x, min(e.y, e.z)));
        vec4 v = texture(uAoVol, clamp(q, .002, .998)); v.yzw = v.yzw * 2. - 1.; v.yzw *= 1.5; return mix(vec4(1, 0, 0, 0), v, in_ * uAoK); }`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
        float grimeN = n3(vWP * .55) * .6 + n3(vWP * 1.7) * .4; vec4 aoV = aoSample(vWP, normalize(vWN) * (gl_FrontFacing ? 1. : -1.));
        float grime = uDirt * smoothstep(.35, .8, grimeN * .7 + (1. - aoV.x) * .55);
        roughnessFactor = clamp(roughnessFactor + grime * .22 + (n3(vWP * .23 + 7.) - .5) * .08, .04, 1.); diffuseColor.rgb *= mix(vec3(1), vec3(.55, .5, .44), grime);`)
      .replace('#include <aomap_fragment>', `#include <aomap_fragment>
        { vec3 nW = inverseTransformDirection(normal, viewMatrix); vec3 vW = inverseTransformDirection(normalize(vViewPosition), viewMatrix); vec3 rW = reflect(-vW, nW);
          float vd = clamp(aoV.x + .667 * dot(aoV.yzw, nW), 0., 1.); float vs = clamp(aoV.x + dot(aoV.yzw, mix(rW, nW, roughnessFactor * .6)), 0., 1.); vs = smoothstep(.0, .95, vs);
          reflectedLight.indirectDiffuse *= vd; reflectedLight.indirectSpecular *= mix(vec3(.10) + .16 * diffuseColor.rgb, vec3(1.), vs);
          #ifdef USE_CLEARCOAT
            clearcoatSpecularIndirect *= vs;
          #endif
        }`);
  };
  m.customProgramCacheKey = () => 'eng' ;
}
