// 装配与运动学：静态件按 extra.scene 摆放；曲柄连杆 / 配气 / 正时链 / 轮系 / 传动全部由曲轴角解析驱动
import * as THREE from 'three';
const D2R = Math.PI / 180, Y = new THREE.Vector3(0, 1, 0), X = new THREE.Vector3(1, 0, 0);
const DECK = 21.55, INNER = [1, -1];                       // INNER：列坐标里指向 V 内侧的 z 符号
const CASING = new Set(['block', 'block_cut', 'sump', 'frontcover', 'rearcase', 'rearcase_cut', 'head', 'head_cut', 'cover', 'cover_cut', 'plenum', 'plenum_cut', 'gearbox', 'gearbox_cut', 'compressor', 'compressor_cut', 'turbine', 'turbine_cut', 'manifold', 'manifold_l', 'manifold_cut', 'script']);
const CUT_HIDE = new Set([]);

export function createEngine({ parts, bolts, extra, ao }, mats, uniforms) {
  const { M, variant, ghost } = mats, S = window.SPEC, PH = window.PHYS;
  const root = new THREE.Group(), groups = {}, all = [], modal = [];
  const layer = n => groups[n] || (root.add(groups[n] = new THREE.Group()), groups[n].name = n, groups[n]);
  ['block', 'crank', 'piston', 'head', 'intake', 'exhaust', 'front', 'drive', 'pipes', 'flow', 'labels', 'stand'].forEach(layer);
  const matsOf = g => g.userData.mats.map(k => M[k] || M.steel);
  function mesh(name, part, parent) {
    const g = parts[name]; if (!g) { console.error('缺少零件', name); return new THREE.Mesh(); }
    const o = new THREE.Mesh(g, matsOf(g)); o.name = name; o.castShadow = o.receiveShadow = true; o.userData.part = part; o.userData.solid = o.material; all.push(o); parent && parent.add(o); return o;
  }
  function inst(name, n, part, parent) { const g = parts[name], o = new THREE.InstancedMesh(g, matsOf(g), n); o.name = name; o.castShadow = o.receiveShadow = true; o.userData.part = part; o.userData.solid = o.material; o.frustumCulled = false; all.push(o); parent && parent.add(o); return o; }

  /* ---------- 静态件 ---------- */
  for (const s of extra.scene) { const o = mesh(s.p, s.k, layer(s.l)); o.matrix.fromArray(s.m); o.matrixAutoUpdate = false; o.userData.bank = s.b; if (s.d !== 'both') { o.userData.mode = s.d; modal.push(o); } }
  { // 螺栓（剖切区内的单独成组，便于隐藏）
    const inCut = b => { const o = (b[3] - b[2]) * Math.SQRT1_2; return o > -.2 && b[3] > 0 && b[1] < 1.3 && b[1] > -20.7 && b[2] < 40 && b[3] < 34; }, inRear = b => b[1] > 25.5 && b[1] < 27 && b[3] > 3 && b[2] > 11;
    const by = {}; for (const b of bolts) { const k = b[0] + (inCut(b) || inRear(b) ? '|c' : ''); (by[k] ||= []).push(b); }
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion();
    for (const k in by) { const [kind, c] = k.split('|'), o = inst('bolt_' + kind, by[k].length, 'bolt', layer('bolts')); by[k].forEach((b, i) => { q.setFromUnitVectors(Y, new THREE.Vector3(b[4], b[5], b[6])).multiply(new THREE.Quaternion().setFromAxisAngle(Y, i * 1.7)); o.setMatrixAt(i, m4.compose(new THREE.Vector3(b[1], b[2], b[3]), q, new THREE.Vector3(1, 1, 1))); }); if (c) { o.userData.mode = 'full'; modal.push(o); } }
  }

  /* ---------- 列坐标 ---------- */
  const bankRot = [0, 1].map(b => new THREE.Euler((b ? 1 : -1) * 45 * D2R, 0, 0));
  const bankG = (b, parent) => { const g = new THREE.Group(); g.rotation.copy(bankRot[b]); parent.add(g); return g; };
  const toWorld = (b, x, y, z) => new THREE.Vector3(x, y, z).applyEuler(bankRot[b]);
  const journalX = j => (j - 1.5) * S.boreSpacing, OFF = [-1.15, 1.15], cylX = c => journalX(c.journal) + OFF[c.bank];

  /* ---------- 曲轴与前端轮系 ---------- */
  const crankG = new THREE.Group(); layer('crank').add(crankG); mesh('crank', 'crank', crankG); mesh('sprocket_crank', 'timing', crankG);
  const damper = mesh('damper', 'damper', layer('front')); damper.position.x = extra.damperX;
  const pulleys = extra.pulleys.map(p => { const o = mesh(p[0], ['waterpump', 'tensioner', 'tensioner', 'alternator', 'accomp'][extra.pulleys.indexOf(p)], layer('front')); o.position.set(p[1], p[2], p[3]); o.scale.set(1, p[5], p[5]); return { o, k: p[4] }; });

  /* ---------- 活塞连杆 + 缸内效果 ---------- */
  const cyls = [], LP = layer('piston'), fx = layer('flow');
  const glow = (c) => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { c: { value: new THREE.Color(c) }, a: { value: 0 }, t: { value: 0 } },
    vertexShader: 'varying vec3 n, v, o; void main(){ o = position; n = normalMatrix * normal; vec4 p = modelViewMatrix * vec4(position,1.); v = -p.xyz; gl_Position = projectionMatrix * p; }',
    fragmentShader: `varying vec3 n, v, o; uniform vec3 c; uniform float a, t; float h(vec3 p){ return fract(sin(dot(p, vec3(12.99,78.23,45.16))) * 43758.5); } float ns(vec3 p){ vec3 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z); }
      void main(){ float f = pow(max(dot(normalize(n), normalize(v)), 0.), 1.4); float k = ns(o * 3.2 + vec3(0, -t * 2.5, t)) * .65 + ns(o * 7. - t * 2.) * .45; gl_FragColor = vec4(mix(c, vec3(1., .85, .55), f * k) * f * k * a * 5.5, 1.); }` });
  for (const c of S.cylinders) {
    const b = c.bank, x = cylX(c), bg = bankG(b, LP), pg = new THREE.Group(); bg.add(pg); const p = mesh('piston', 'piston', pg); if (b === 0) p.rotation.y = Math.PI; mesh('wristpin', 'piston', pg);
    const rg = new THREE.Group(); LP.add(rg); mesh('rod', 'rod', rg);
    const eg = bankG(b, fx);
    const gas = new THREE.Mesh(new THREE.CylinderGeometry(4.24, 4.24, 1, 48, 1, true), new THREE.MeshBasicMaterial({ transparent: true, opacity: .1, depthWrite: false, side: THREE.DoubleSide })); eg.add(gas);
    const flame = new THREE.Mesh(new THREE.SphereGeometry(1, 40, 24), glow(0xff5a10)); eg.add(flame);
    const spark = new THREE.Mesh(new THREE.SphereGeometry(.55, 16, 12), glow(0x9ad0ff)); spark.position.set(x, DECK + 1.2, 0); eg.add(spark);
    const spray = new THREE.Mesh(new THREE.ConeGeometry(1.5, 4.6, 32, 1, true).translate(0, -2.3, 0), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { a: { value: 0 }, t: { value: 0 } }, vertexShader: 'varying vec3 o; void main(){ o = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }', fragmentShader: 'varying vec3 o; uniform float a, t; float h(vec2 p){ return fract(sin(dot(p, vec2(12.9,78.2))) * 43758.5); } void main(){ float k = -o.y / 4.6; float an = atan(o.z, o.x); float s = h(vec2(floor(an * 14.), floor(o.y * 5. + t * 40.))); gl_FragColor = vec4(vec3(1., .82, .45) * a * (.35 + s) * (1. - k) * .9, 1.); }' })); spray.position.set(x, 22.75, INNER[b] * 3.4); spray.rotation.x = INNER[b] * 58 * D2R; eg.add(spray);
    cyls.push({ c, b, x, pg, rg, gas, flame, spark, spray });
  }
  /* ---------- 配气 ---------- */
  const vt = extra.vt, LH = layer('head'), cams = [], N = 16; const LIFT = { in: S.valve.intake, ex: S.valve.exhaust };
  const vInst = { in: inst('valve_in', N, 'valveIn', LH), ex: inst('valve_ex', N, 'valveEx', LH) }, bkI = inst('bucket', N * 2, 'bucket', LH), spI = inst('spring', N * 2, 'spring', LH), valves = [];
  const bankQ = bankRot.map(e => new THREE.Quaternion().setFromEuler(e)); const cnt = { in: 0, ex: 0 };
  cyls.forEach((cy, i) => { for (const t of ['in', 'ex']) for (const dx of [-1.95, 1.95]) { const s = INNER[cy.b] * (t === 'in' ? 1 : -1); const q = bankQ[cy.b].clone().multiply(new THREE.Quaternion().setFromAxisAngle(X, s * vt.tilt * D2R)); valves.push({ i, t, k: cnt[t]++, q, p: toWorld(cy.b, cy.x + dx, vt.y, s * vt.o), ax: Y.clone().applyQuaternion(q) }); } });
  for (let b = 0; b < 2; b++) {
    const g = bankG(b, LH);
    for (const t of ['in', 'ex']) {
      const s = INNER[b] * (t === 'in' ? 1 : -1), part = t === 'in' ? 'camIn' : 'camEx', cg = new THREE.Group(); cg.position.set(0, extra.chain.camY, s * extra.chain.camO); g.add(cg);
      mesh('camshaft', part, cg).position.x = OFF[b]; const lb = inst('lobe_' + t, 8, part, cg); const ev = LIFT[t], ctr = (ev.open + ev.close) / 2; let k = 0; const m4 = new THREE.Matrix4();
      for (const cy of cyls) if (cy.b === b) { const fire = S.firingOrder.indexOf(cy.c.n) * 90; for (const dx of [-1.95, 1.95]) lb.setMatrixAt(k++, m4.makeRotationX(s * vt.tilt * D2R - (fire + ctr) / 2 * D2R).setPosition(cy.x + dx, 0, 0)); }
      const sp = mesh('sprocket_cam', 'timing', cg); sp.position.x = extra.chain.x[b]; cams.push({ g: cg, sp, b, s });
    }
    for (const cy of cyls) if (cy.b === b) mesh('plug', 'plug', g).position.set(cy.x, DECK + 1.28, 0);
  }
  const lift = (t, cyc) => { const ev = LIFT[t], c = (ev.open + ev.close) / 2; let d = PH.mod(cyc - c + 360, 720) - 360; d = d / 2 * D2R; if (Math.abs(d) > Math.PI / 2) return 0; return Math.max(0, (vt.rb + ev.lift - vt.rn) * Math.cos(d) + vt.rn - vt.rb); };
  /* ---------- 正时链：沿闭合路径逐节摆放 ---------- */
  const ch = extra.chain, nP = ch.pts.length, pitch = ch.len / ch.links, ds = ch.len / nP;
  const pathAt = s => { let u = PH.mod(s, ch.len) / ds; const i = u | 0, f = u - i, a = ch.pts[i % nP], b = ch.pts[(i + 1) % nP]; return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]; };
  const chains = [0, 1].map(b => ({ b, o: inst('link', ch.links / 2, 'timing', LH), i: inst('link2', ch.links / 2, 'timing', LH) }));
  for (const cm of cams) { // 链轮齿谷对准滚子
    const w = toWorld(cm.b, 0, ch.camY, cm.s * ch.camO), cz = Math.abs(w.z), cy = w.y; let best = 1e9, sb = 0; for (let k = 0; k < ch.links; k++) { const [z, y] = pathAt(k * pitch), d = Math.abs(Math.hypot(z - cz, y - cy) - 4.842); const far = Math.hypot(z, y); if (d < best - 1e-3 && far > 26) { best = d; sb = k; } }
    const [z, y] = pathAt(sb * pitch); let a = Math.atan2(z - cz, y - cy); if (cm.b === 0) a = -a; cm.sp.rotation.x = a - bankRot[cm.b].x;
  }
  /* ---------- 涡轮、节气门 ---------- */
  const LE = layer('exhaust'), T = extra.turbo, turbos = [1, -1].map(s => { const g = new THREE.Group(); g.position.set(T[0], T[1], T[2] * s); LE.add(g); mesh('wheel_c', 'compressor', g).position.x = extra.wheels[0]; mesh('wheel_t', 'turbine', g).position.x = extra.wheels[1]; return g; });
  const plates = extra.throttlePlates.map(q => { const o = mesh('throttleplate', 'throttle', layer('intake')); o.position.set(q[0], q[1], q[2]); o.userData.s = q[3]; return o; });
  /* ---------- 传动 ---------- */
  const LD = layer('drive'), D = extra.drive, Gx = extra.gears, drive = { pairs: [] }; const rg = (x, y = 0, z = 0) => { const g = new THREE.Group(); g.position.set(x, y, z); LD.add(g); return g; };
  drive.fly = rg(D.flyX); mesh('flywheel', 'flywheel', drive.fly); drive.clutch = rg(D.cluX); mesh('clutch', 'clutch', drive.clutch); drive.inS = rg(0, Gx.inY); mesh('shaft_in', 'gearIn', drive.inS); drive.outS = rg(0, Gx.inY - Gx.cd); mesh('shaft_out', 'gearOut', drive.outS);
  S.gears.forEach((r, i) => { const x = Gx.x0 + i * Gx.dx, a = mesh('gi' + i, 'gearPair', drive.inS), b = mesh('go' + i, 'gearPair', drive.outS); a.position.x = b.position.x = x; const [z1, z2] = Gx.z[i]; a.rotation.x = Math.PI; b.rotation.x = 0; a.rotation.x += Math.PI / z1 * ((z1 % 2) ? 1 : 0) + Math.PI / z1; drive.pairs.push({ a, b, k: z1 / z2 }); });
  drive.diff = rg(D.xd, D.yd); mesh('ringgear', 'diff', drive.diff); drive.wheels = [];
  for (const s of [1, -1]) { const g = rg(D.xd, D.yd); g.scale.z = s; const h = new THREE.Group(); g.add(h); mesh('halfshaft', 'halfshaft', h); const w = new THREE.Group(); w.position.z = D.wheelZ; g.add(w); mesh('tire', 'wheel', w); mesh('rim', 'wheel', w); const d = mesh('disc', 'brake', w); d.position.z = -5.5; const c = mesh('caliper', 'brake', g); c.position.z = D.wheelZ - 5.5; drive.wheels.push(h, w); }

  /* ---------- 气流粒子 ---------- */
  const dot = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'), r = g.createRadialGradient(32, 32, 0, 32, 32, 32); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(.35, 'rgba(255,255,255,.55)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c); })();
  const V3 = a => new THREE.Vector3(...a), flows = [];
  function mkFlow(pts, n, color, kind, cy, parent = fx, spread = 1.1) {
    const curve = new THREE.CatmullRomCurve3(pts), L = curve.getSpacedPoints(80), geo = new THREE.BufferGeometry(), pos = new Float32Array(n * 3), t = Float32Array.from({ length: n }, Math.random), off = Float32Array.from({ length: n * 3 }, () => (Math.random() - .5) * 2 * spread);
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); const p = new THREE.Points(geo, new THREE.PointsMaterial({ color, map: dot, size: 1.1, transparent: true, opacity: .9, depthWrite: false, blending: THREE.AdditiveBlending })); p.frustumCulled = false; parent.add(p); const f = { L, n, t, off, p, kind, cy }; flows.push(f); return f;
  }
  const pipeFx = new THREE.Group(); fx.add(pipeFx);
  for (const cy of cyls) {
    const s = cy.b ? 1 : -1, w = (x, y, o) => { const v = toWorld(1, x, y, o); v.z *= s; return v; }, x = cy.x; mkFlow([new THREE.Vector3(x - 1, 41, 9.5 * s), new THREE.Vector3(x, 36, 9 * s), new THREE.Vector3(x, 30, 9.3 * s), w(x, 26.9, -8), w(x, 25.4, -4.4), w(x, 23, -2.4)], 34, 0x6cb8ff, 'in', cyls.indexOf(cy));
    const P = extra.exPaths[cy.b][cy.c.journal].map(q => new THREE.Vector3(q[0], q[1], q[2] * s)); mkFlow([w(x, 23, 2.4), w(x, 24.9, 4.9), ...P], 44, 0xff6a34, 'ex', cyls.indexOf(cy));
  }
  for (const s of [1, -1]) { const m = a => a.map(q => new THREE.Vector3(q[0], q[1], q[2] * s)); mkFlow(m(extra.flow.A), 60, 0x74bdff, 'boost', 0, pipeFx, 1.6); mkFlow(m(extra.flow.B), 130, 0x8fd2ff, 'boost', 0, pipeFx, 1.6); mkFlow(m(extra.flow.F), 50, 0xb9e0ff, 'air', 0, pipeFx, 2); mkFlow(m(extra.flow.T), 110, 0xff8a58, 'out', 0, pipeFx, 2.2); }

  /* ---------- 显示模式：full 实体 / cut 剖切 / xray 透视 ---------- */
  const st = { mode: 'full', opacity: 1, hot: null };
  const fireLight = new THREE.PointLight(0xff7a2a, 0, 13, 1.8); root.add(fireLight);
  function apply() {
    const cut = st.mode === 'cut', x = st.mode === 'xray';
    for (const o of modal) o.visible = o.userData.mode === (cut ? 'cut' : 'full');
    uniforms.uAoVol.value = ao.vol[cut ? 1 : 0]; uniforms.uAoK.value = x ? .35 : 1;
    for (const o of all) {
      const isG = x && CASING.has(o.name); let m = o.userData.solid; if (isG) { const red = /cover|plenum/.test(o.name), ex = /turbine|manifold/.test(o.name); m = m.map((_, i) => o.name === 'script' ? m[i] : red ? ghost.red : ex ? ghost.warm : ghost.cool); }
      if (st.hot && st.hot.includes(o.userData.part)) m = (isG ? m : o.userData.solid).map(q => variant(q)); o.material = m; o.castShadow = !isG; o.renderOrder = isG ? 5 : 0;
    }
    groups.bolts.visible = !x && groups.block.visible && groups.head.visible;
  }
  const setMode = m => { st.mode = m; if (m === 'xray' && st.opacity > .9) st.opacity = .15; for (const g of Object.values(ghost)) g.uniformsK.value = st.opacity; apply(); };
  const setOpacity = v => { st.opacity = v; for (const g of Object.values(ghost)) g.uniformsK.value = v; const m = v >= .98 ? (st.mode === 'xray' ? 'full' : st.mode) : 'xray'; if (m !== st.mode) { st.mode = m; apply(); } return st.mode; };
  const highlight = p => { st.hot = p; apply(); };

  /* ---------- 逐帧 ---------- */
  const _q = new THREE.Quaternion(), _d = new THREE.Vector3(), _a = new THREE.Vector3(), _b = new THREE.Vector3(), _m = new THREE.Matrix4(), _s = new THREE.Vector3(1, 1, 1), one = new THREE.Vector3(1, 1, 1), COL = [0xff8a2a, 0x9aa3ad, 0x4d9dff, 0xd8e6ff].map(c => new THREE.Color(c)); let time = 0;
  function update(dt, s) {
    time += dt; const cr = s.crank * D2R, ca = s.crankAbs * D2R; crankG.rotation.x = -Math.PI / 4 + cr; damper.rotation.x = crankG.rotation.x; for (const p of pulleys) p.o.rotation.x = ca * p.k; for (const c of cams) c.g.rotation.x = cr / 2;
    let fire = 0, fi = -1; const inner = st.mode !== 'full';
    cyls.forEach((cy, i) => {
      const cs = s.cyl[i], d = PH.pistonDist(cs.cyc); cy.pg.position.set(cy.x, d, 0); const p = S.pinPhase[cy.c.journal] * D2R; _a.set(journalX(cy.c.journal) + OFF[cy.b], Math.cos(p) * S.r, Math.sin(p) * S.r).applyAxisAngle(X, crankG.rotation.x);
      _b.set(cy.x, d, 0).applyEuler(bankRot[cy.b]); _d.subVectors(_b, _a).normalize(); cy.rg.position.copy(_a); cy.rg.quaternion.setFromUnitVectors(Y, _d);
      const top = d + 3.0, h = Math.max(.05, DECK + .4 - top); cy.gas.visible = inner; cy.gas.position.set(cy.x, top + h / 2, 0); cy.gas.scale.y = h; cy.gas.material.color.copy(COL[cs.stroke]); cy.gas.material.opacity = .05 + .16 * Math.min(1, (cs.p - 1) / 40);
      const bn = cs.burn * (1 - Math.min(1, Math.max(0, (cs.cyc - 40) / 100))); const fr = .7 + bn * 3.5; cy.flame.visible = bn > .01; cy.flame.material.uniforms.a.value = bn; cy.flame.material.uniforms.t.value = time; cy.flame.position.set(cy.x, top + Math.min(h, 3.4) * .5, 0); cy.flame.scale.set(fr, Math.max(.4, Math.min(h * .62, fr * .85)), fr);
      const dsp = Math.min(Math.abs(cs.cyc - S.spark), 720 - Math.abs(cs.cyc - S.spark)); cy.spark.visible = dsp < 9; cy.spark.material.uniforms.a.value = (1 - dsp / 9) * 2.5; const inj = cs.cyc > S.injection.start && cs.cyc < S.injection.end; cy.spray.visible = inj; cy.spray.material.uniforms.a.value = .8; cy.spray.material.uniforms.t.value = time;
      if (cy.b === 1 && cy.c.journal < 2 && bn > fire) { fire = bn; fi = i; }
    });
    if (fi >= 0 && inner && fx.visible) { fireLight.position.copy(toWorld(1, cyls[fi].x, cyls[fi].flame.position.y, 0)); fireLight.intensity = fire * 420; } else fireLight.intensity = 0;
    for (const v of valves) { const L = lift(v.t, s.cyl[v.i].cyc), n = v.t === 'in' ? v.k : v.k + N; _a.copy(v.p).addScaledVector(v.ax, -L); _m.compose(_a, v.q, one); vInst[v.t].setMatrixAt(v.k, _m); bkI.setMatrixAt(n, _m); _a.copy(v.p).addScaledVector(v.ax, vt.sprY); _s.set(1, (vt.sprH - L) / vt.sprH, 1); _m.compose(_a, v.q, _s); spI.setMatrixAt(n, _m); }
    vInst.in.instanceMatrix.needsUpdate = vInst.ex.instanceMatrix.needsUpdate = bkI.instanceMatrix.needsUpdate = spI.instanceMatrix.needsUpdate = true;
    const sh = -cr * 19 * pitch / (2 * Math.PI); for (const c of chains) { for (let k = 0; k < ch.links; k++) { const a = pathAt(sh + k * pitch), b = pathAt(sh + (k + 1) * pitch), z = c.b ? 1 : -1; const ang = Math.atan2(-(b[1] - a[1]), (b[0] - a[0]) * z); _q.setFromAxisAngle(X, ang); _m.compose(_a.set(ch.x[c.b], a[1], a[0] * z), _q, one); (k & 1 ? c.i : c.o).setMatrixAt(k >> 1, _m); } c.o.instanceMatrix.needsUpdate = c.i.instanceMatrix.needsUpdate = true; }
    const tr = s.turboRPM / 60 * 2 * Math.PI * dt * s.timeScale * s.sim * 8; for (const t of turbos) t.rotation.x += s.running ? tr : 0; for (const p of plates) p.rotation.x = p.userData.s * (.08 + s.throttle * 1.42);
    drive.fly.rotation.x = drive.clutch.rotation.x = cr; drive.inS.rotation.x = ca; const pr = drive.pairs[s.gear - 1], out = -ca * pr.k; drive.outS.rotation.x = out; drive.pairs.forEach((p, i) => { const m = i === s.gear - 1 ? M.gearOn : M.ground; p.a.userData.solid = [m]; p.b.userData.solid = [m]; if (!st.hot) { p.a.material = p.a.userData.solid; p.b.material = p.b.userData.solid; } });
    const om = out / S.finalDrive; drive.diff.rotation.z = om; for (const w of drive.wheels) w.rotation.z = om;
    if (fx.visible) { pipeFx.visible = groups.pipes.visible; const load = .25 + .75 * s.throttle; for (const f of flows) { let r = f.kind === 'in' ? (s.cyl[f.cy].liftIn > .05 ? 2.2 * load : 0) : f.kind === 'ex' ? (s.cyl[f.cy].liftEx > .05 ? 2.4 * load : 0) : f.kind === 'boost' ? .4 + 1.2 * s.boost / S.maxBoost : .5 + s.rpm / S.redline; const pipe = f.p.parent === pipeFx; f.p.visible = r > 0 && (pipe ? st.mode === 'xray' || true : inner); if (!f.p.visible) continue; if (!s.running) r = 0; const a = f.p.geometry.attributes.position.array; for (let i = 0; i < f.n; i++) { f.t[i] = (f.t[i] + r * dt * .5) % 1; const u = f.t[i] * 79.99, k = u | 0, q = u - k, A = f.L[k], B = f.L[k + 1]; a[i * 3] = A.x + (B.x - A.x) * q + f.off[i * 3]; a[i * 3 + 1] = A.y + (B.y - A.y) * q + f.off[i * 3 + 1]; a[i * 3 + 2] = A.z + (B.z - A.z) * q + f.off[i * 3 + 2]; } f.p.geometry.attributes.position.needsUpdate = true; } }
  }
  apply();
  return { root, groups, all, cyls, drive, update, setMode, setOpacity, highlight, state: st, toWorld, DECK, lift, valves };
}
