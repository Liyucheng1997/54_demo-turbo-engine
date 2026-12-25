// 解包 assets/engine-model.js（量化 + 差分 + gzip + base64）→ BufferGeometry，并生成盒式投影 UV
import * as THREE from 'three';

async function inflate(b64) {
  const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
  const ds = new Blob([bin]).stream().pipeThrough(new DecompressionStream('gzip'));
  return new Uint8Array(await new Response(ds).arrayBuffer());
}
export async function loadModel() {
  const src = window.ENGINE_MODEL; const raw = await inflate(src.data); src.data = null;
  const parts = {};
  for (const [name, m] of Object.entries(src.parts)) parts[name] = decode(raw, m);
  let ao = null;
  if (src.ao) { // 四通道平面差分 → full / cut 两份 RGBA 体积
    const { o, n, dim } = src.ao, q = n / 4, d = new Uint8Array(n); for (let c = 0; c < 4; c++) { let a = 0; for (let i = 0; i < q; i++) { a = (a + raw[o + c * q + i]) & 255; d[i * 4 + c] = a; } }
    ao = { ...src.ao, vol: [d.subarray(0, n / 2), d.subarray(n / 2)].map(v => { const t = new THREE.Data3DTexture(v, ...dim); t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = t.wrapR = THREE.ClampToEdgeWrapping; t.unpackAlignment = 1; t.needsUpdate = true; return t; }) };
  }
  return { parts, bolts: src.bolts, extra: src.extra, ao };
}
function decode(raw, m) {
  let o = m.o; const V = m.v, I = m.i, s = m.ex / 16383;
  const P = new Float32Array(V * 3), oc = [new Uint16Array(V), new Uint16Array(V)];
  for (let k = 0; k < 3; k++) { let a = 0; for (let i = 0; i < V; i++) { const z = raw[o + i] | (raw[o + V + i] << 8); a = (a + ((z >> 1) ^ -(z & 1))) & 65535; P[i * 3 + k] = m.lo[k] + a * s; } o += V * 2; }
  for (let k = 0; k < 2; k++) { let a = 0; for (let i = 0; i < V; i++) { const z = raw[o + i] | (raw[o + V + i] << 8); a += (z >> 1) ^ -(z & 1); oc[k][i] = a; } o += V * 2; }
  const N = new Float32Array(V * 3);
  for (let i = 0; i < V; i++) {
    let x = oc[0][i] / 1023 * 2 - 1, y = oc[1][i] / 1023 * 2 - 1, z = 1 - Math.abs(x) - Math.abs(y);
    if (z < 0) { const t = x; x = (1 - Math.abs(y)) * (t >= 0 ? 1 : -1); y = (1 - Math.abs(t)) * (y >= 0 ? 1 : -1); }
    const l = Math.hypot(x, y, z); N[i * 3] = x / l; N[i * 3 + 1] = y / l; N[i * 3 + 2] = z / l;
  }
  const idx = new Uint32Array(I); let hw = 0;
  for (let i = 0; i < I; i++) { const c = raw[o + i] | (raw[o + I + i] << 8) | (raw[o + 2 * I + i] << 16); const v = hw - c; idx[i] = v; if (v === hw) hw++; }
  return boxUV(P, N, idx, m);
}
// 逐面选主轴做平面投影；同一顶点被不同主轴共用时拆分。UV 单位 = cm（材质里再缩放）
function boxUV(P, N, idx, m) {
  const V = P.length / 3; const map = new Int32Array(V * 3).fill(-1); const p = [], n = [], uv = []; let c = 0; const out = new Uint32Array(idx.length);
  for (let f = 0; f < idx.length; f += 3) {
    const a = idx[f] * 3, b = idx[f + 1] * 3, d = idx[f + 2] * 3;
    const ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[d] - P[a], vy = P[d + 1] - P[a + 1], vz = P[d + 2] - P[a + 2];
    const nx = Math.abs(uy * vz - uz * vy), ny = Math.abs(uz * vx - ux * vz), nz = Math.abs(ux * vy - uy * vx);
    const ax = nx > ny && nx > nz ? 0 : ny > nz ? 1 : 2;
    for (let k = 0; k < 3; k++) {
      const v = idx[f + k]; let q = map[v * 3 + ax];
      if (q < 0) {
        q = map[v * 3 + ax] = c++; const x = P[v * 3], y = P[v * 3 + 1], z = P[v * 3 + 2];
        p.push(x, y, z); n.push(N[v * 3], N[v * 3 + 1], N[v * 3 + 2]);
        ax === 0 ? uv.push(z, y) : ax === 1 ? uv.push(x, z) : uv.push(x, y);
      }
      out[f + k] = q;
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(p), 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(n), 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(uv), 2));
  g.setIndex(new THREE.BufferAttribute(out, 1)); let s = 0; const mats = [];
  for (const [mi, cnt] of m.g) { g.addGroup(s, cnt * 3, mats.length); mats.push(m.mats[mi]); s += cnt * 3; }
  g.userData.mats = mats; g.computeBoundingSphere(); g.computeBoundingBox(); return g;
}
