// 场景 · 交互 · 图表
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { CSS2DRenderer, CSS2DObject } from 'three/examples/jsm/renderers/CSS2DRenderer.js';
import { computeBoundsTree, acceleratedRaycast } from 'three-mesh-bvh';
import { loadModel } from './loader.js';
import { makeMaterials } from './materials.js';
import { createStage, FLOOR_Y } from './stage.js';
import { createEngine } from './engine.js';
import { createPhoto } from './photo.js';
THREE.BufferGeometry.prototype.computeBoundsTree = computeBoundsTree; THREE.Mesh.prototype.raycast = acceleratedRaycast;

(async function () {
  const S = window.SPEC, PH = window.PHYS, P = window.PARTS;
  const st = PH.state;
  const $ = id => document.getElementById(id);
  const STROKE = ['做功', '排气', '进气', '压缩'];
  const STROKE_COL = ['#ff8a2a', '#9aa3ad', '#4d9dff', '#d8e6ff'];

  /* ---------- 渲染器 / 场景 ---------- */
  const app = $('app');
  const renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance' });
  renderer.toneMapping = THREE.NoToneMapping; app.appendChild(renderer.domElement);
  const labelRenderer = new CSS2DRenderer(); $('labels').appendChild(labelRenderer.domElement);
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, innerWidth / innerHeight, 4, 2400);
  const controls = new OrbitControls(camera, renderer.domElement); controls.enableDamping = true; controls.dampingFactor = .07; controls.maxDistance = 620; controls.minDistance = 14;
  const stage = createStage({ renderer, scene, camera });
  const model = await loadModel(); $('loadT').textContent = '正在生成材质与装配…'; await new Promise(r => setTimeout(r, 20));
  const uniforms = { uAoVol: { value: model.ao.vol[0] }, uAoLo: { value: new THREE.Vector3(...model.ao.lo) }, uAoHi: { value: new THREE.Vector3(...model.ao.hi) }, uAoK: { value: 1 } };
  const mats = makeMaterials({ uniforms }); const E = createEngine(model, mats, uniforms); scene.add(E.root);
  const G = E.groups; G.drive.visible = G.pipes.visible = G.labels.visible = false;

  /* ---------- 标注 ---------- */
  { const DK = E.DECK, add = (t, p, c = '') => { const d = document.createElement('div'); d.className = 'lbl ' + c; d.textContent = t; const o = new CSS2DObject(d); o.position.copy(p); G.labels.add(o); return o; }, v = (x, y, z) => new THREE.Vector3(x, y, z);
    add('进气稳压腔', v(3, 49, 9)); add('涡轮增压器（左）', v(9, 43, -41)); add('涡轮增压器（右）', v(9, 43, 41)); add('曲轴减振皮带轮', v(-33, -9, 0)); add('机油滤清器', v(15.6, 38, 0)); add('发电机', v(-26, -10, -20)); add('空调压缩机', v(-26, -9, 20)); add('正时罩 / 钟壳', v(34, 12, 0));
    const dl = [['飞轮', 29.6, 17, 0], ['双离合', 36, -16, 0], ['7 速双离合变速箱', 55, 19, 0], ['差速器', 76, -17, 0], ['后轮', 76, 34, -74], ['后轮', 76, 34, 74]].map(a => add(a[0], v(a[1], a[2], a[3]))), pl = [['中冷器', -6, 19, 62], ['中冷器', -6, 19, -62], ['空气滤清器', -28, 36, 47], ['空气滤清器', -28, 36, -47]].map(a => add(a[0], v(a[1], a[2], a[3])));
    G.labels.userData.sync = () => { dl.forEach(o => o.visible = G.drive.visible); pl.forEach(o => o.visible = G.pipes.visible); };
    for (const cy of E.cyls) add('#' + cy.c.n, E.toWorld(cy.b, cy.x, DK + 18.5, 0), 'num'); }

  /* ---------- 视角预设 ---------- */
  const CAMS = {
    overview: [[-122, 50, 112], [2, 12, 0]], front: [[-190, 26, 0], [0, 13, 0]], rear: [[140, 52, -98], [4, 13, 0]],
    crank:    [[-58, 8, 74], [-6, 2, 4]], head: [[-46, 56, 58], [-8, 24, 18]], turbo: [[-34, 44, 100], [7, 29, 38]],
    drive:    [[128, 128, 150], [48, -6, 4]], top: [[-18, 200, 1], [0, 0, 0]], cut: [[-52, 40, 98], [-7, 16, 10]], detail: [[-62, 60, 58], [-7, 32, 12]],
  };
  // 按可视区宽高比拉远，窄屏也能看全
  let camAnim = null;
  function goCam(name, dur = 1.5) {
    let [p, t] = CAMS[name]; if (name === 'overview' && G.drive.visible) [p, t] = [[-150, 84, 205], [26, 2, 0]]; else if (name === 'overview' && G.pipes.visible) [p, t] = [[-165, 66, 165], [4, 10, 0]];
    const T = new THREE.Vector3(...t), o = new THREE.Vector3(...p).sub(T); const [pl, pr_, pb] = pads(); o.multiplyScalar(Math.max(1, (['overview', 'front', 'rear', 'top', 'drive', 'cut'].includes(name) ? 1.22 : 1.1) / ((innerWidth - pl - pr_) / innerHeight), innerHeight / (innerHeight - pb)));
    const a = new THREE.Spherical().setFromVector3(camera.position.clone().sub(controls.target)), b = new THREE.Spherical().setFromVector3(o); let dt = b.theta - a.theta; dt = ((dt + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
    camAnim = { a, b, dt, t0: controls.target.clone(), t1: T, k: 0, dur };
  }
  controls.addEventListener('start', () => { camAnim = null; photo.stop(); });
  camera.position.set(-210, 92, 60); controls.target.set(2, 12, 0);

  /* ---------- 显示模式 ---------- */
  const opa = $('opa');
  function setMode(m, fly = true) { photo.stop(); E.setMode(m); if (m === 'xray') { opa.value = Math.round(E.state.opacity * 100); } else opa.value = 100; syncMode(); if (fly) goCam(m === 'cut' ? 'cut' : 'overview'); }
  function syncMode() { document.querySelectorAll('[data-mode]').forEach(b => b.classList.toggle('on', b.dataset.mode === E.state.mode)); const v = +opa.value; $('opaV').textContent = E.state.mode === 'cut' ? '剖切' : v >= 98 ? '实体' : v < 30 ? 'X 射线' : '半透明'; }
  document.querySelectorAll('[data-mode]').forEach(b => b.onclick = () => setMode(b.dataset.mode));
  opa.oninput = () => { photo.stop(); if (+opa.value < 98 && E.state.mode === 'cut') E.setMode('full'); E.setOpacity(opa.value / 100); syncMode(); };
  function setLayer(n, on) { const g = G[n]; if (!g) return; g.visible = on; const c = document.querySelector(`[data-layer="${n}"]`); if (c) c.checked = on; if (n === 'block' || n === 'head') G.bolts.visible = E.state.mode !== 'xray' && G.block.visible && G.head.visible; if (n === 'drive' && G.stand) { stage.floor.position.y = FLOOR_Y; } G.labels.userData.sync(); photo.stop(); }
  const photo = createPhoto({ renderer, scene, camera, stage, engine: E, onState: (s, n) => { $('photo').classList.toggle('on', s !== 'off'); $('photoS').style.display = s === 'off' ? 'none' : 'block'; $('photoS').textContent = s === 'build' ? '正在构建光线追踪加速结构…' : `照片级光线追踪 · 采样 ${n}`; document.body.classList.toggle('shoot', s !== 'off'); } });
  $('photo').onclick = () => { if (photo.active) photo.stop(); else { if (st.running) $('play').click(); photo.start(); } };
  $('hide').onclick = () => { document.body.classList.toggle('clean'); photo.stop(); };
  $('save').onclick = () => { photo.active ? photo.frame() : stage.render(); renderer.domElement.toBlob(b => { const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'F154-V8.png'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); }); };

  /* ---------- 控件 ---------- */
  document.querySelectorAll('[data-cam]').forEach(b => b.onclick = () => { if (b.dataset.cam === 'drive') setLayer('drive', true); goCam(b.dataset.cam); });
  const thr = $('thr'); thr.oninput = () => { st.throttle = thr.value / 100; $('thrV').textContent = thr.value + '%'; };
  $('gear').onchange = e => { st.gear = +e.target.value; };
  const slow = $('slow'); const slowMap = v => Math.round(Math.pow(10, 1.7 + v / 100 * 1.6));  // 50 ~ 2000
  slow.oninput = () => { const f = slowMap(+slow.value); st.timeScale = 1 / f; $('slowV').textContent = '1:' + f; }; slow.oninput();
  $('play').onclick = () => { st.running = !st.running; $('play').textContent = st.running ? '⏸ 暂停' : '▶ 播放'; if (st.running) photo.stop(); };
  const halt = () => { photo.stop(); st.running = false; $('play').textContent = '▶ 播放'; };
  $('step').onclick = () => { halt(); stepDeg(10); }; $('stepStroke').onclick = () => { halt(); stepDeg(180 - (st.crank % 180) || 180); };
  function stepDeg(d) { st.crank = PH.mod(st.crank + d, 720); st.crankAbs += d; }
  document.querySelectorAll('[data-layer]').forEach(c => c.onchange = () => { setLayer(c.dataset.layer, c.checked); if (c.checked && (c.dataset.layer === 'drive' || c.dataset.layer === 'pipes')) goCam(c.dataset.layer === 'drive' ? 'drive' : 'overview'); });
  $('autoRot').onchange = e => { controls.autoRotate = e.target.checked; controls.autoRotateSpeed = .6; photo.stop(); };
  window.addEventListener('keydown', e => {
    if (e.target.tagName === 'INPUT' && e.target.type !== 'range' && e.target.type !== 'checkbox' || e.target.tagName === 'SELECT') return;
    if (e.code === 'Space') { e.preventDefault(); $('play').click(); } if (e.key === 'ArrowRight') $('step').click();
    if (e.key === 'ArrowUp') { thr.value = Math.min(100, +thr.value + 5); thr.oninput(); } if (e.key === 'ArrowDown') { thr.value = Math.max(0, +thr.value - 5); thr.oninput(); }
    if (e.key === 'h' || e.key === 'H') $('hide').click(); if (e.key === 'p' || e.key === 'P') $('photo').click(); if (e.key === 'Escape') { document.body.classList.remove('clean'); photo.stop(); }
    if ('123'.includes(e.key) && e.key) setMode(['full', 'cut', 'xray'][e.key - 1]);
  });

  /* ---------- 右侧：各缸表 / 点火顺序 ---------- */
  const cylBody = $('cylBody'); const rows = [];
  let selCyl = 0;
  st.cyl.forEach((c, i) => {
    const tr = document.createElement('tr'); tr.innerHTML = `<td><b>${c.n}</b></td><td>${c.bank ? '右' : '左'}</td><td class="st"></td><td></td><td></td><td></td>`;
    tr.onclick = () => { selCyl = i; $('pvSel').value = i; }; cylBody.appendChild(tr); rows.push(tr.children);
  });
  const foEl = $('fo'); const foSpans = S.firingOrder.map(n => { const s = document.createElement('span'); s.textContent = n; foEl.appendChild(s); return s; });
  const pvSel = $('pvSel'); st.cyl.forEach((c, i) => { const o = document.createElement('option'); o.value = i; o.textContent = '#' + c.n + ' 缸'; pvSel.appendChild(o); });
  pvSel.onchange = () => { selCyl = +pvSel.value; };

  /* ---------- 能量传递链 ---------- */
  // [名称, 零件, 需要的模式, 视角, 需要的图层]
  const CHAIN = [
    ['燃油直喷', ['injector', 'fuelrail', 'hpfp'], 'cut', 'head'], ['进气增压', ['compressor', 'intercooler', 'boostpipe', 'plenum', 'valveIn'], null, 'overview', 'pipes'], ['压缩', ['piston'], 'cut', 'cut'], ['火花塞点火', ['plug', 'coil'], 'cut', 'cut'],
    ['燃烧膨胀', ['piston', 'chamber'], 'cut', 'cut'], ['活塞下行', ['piston'], 'cut', 'cut'], ['连杆', ['rod'], 'cut', 'crank'], ['曲轴旋转', ['crank', 'damper'], 'cut', 'crank'],
    ['废气→涡轮', ['valveEx', 'exManifold', 'turbine', 'turboShaft'], null, 'turbo'], ['飞轮', ['flywheel'], 'cut', 'drive', 'drive'], ['双离合', ['clutch'], 'cut', 'drive', 'drive'], ['变速箱', ['gearIn', 'gearPair', 'gearOut'], 'cut', 'drive', 'drive'], ['差速器', ['diff', 'halfshaft'], 'cut', 'drive', 'drive'], ['车轮', ['wheel'], null, 'drive', 'drive'],
  ];
  const chainEl = $('chain'), chips = [];
  CHAIN.forEach(([name, parts, mode, cam, lay], i) => {
    if (i) { const a = document.createElement('span'); a.className = 'a'; a.textContent = '›'; chainEl.appendChild(a); }
    const c = document.createElement('span'); c.className = 'c'; c.textContent = name; c.dataset.i = i; chainEl.appendChild(c); chips.push(c);
    c.onmouseenter = () => highlight(parts); c.onmouseleave = () => highlight(null);
    c.onclick = () => { photo.stop(); if (lay) setLayer(lay, true); if (mode && E.state.mode === 'full') setMode(mode, false); goCam(cam); showInfo(parts[0]); highlight(parts); };
  });

  /* ---------- 高亮 / 拾取 ---------- */
  function highlight(parts) { E.highlight(parts); }
  const ray = new THREE.Raycaster(); ray.firstHitOnly = true; const mouse = new THREE.Vector2(-9, -9); const tip = $('tip');
  let hoverPart = null, mx = 0, my = 0, moved = false;
  renderer.domElement.addEventListener('pointermove', e => { mx = e.clientX; my = e.clientY; moved = true; mouse.set(e.clientX / innerWidth * 2 - 1, -(e.clientY / innerHeight) * 2 + 1); });
  renderer.domElement.addEventListener('pointerleave', () => { mouse.set(-9, -9); moved = true; });
  let downAt = 0, dx0 = 0, dy0 = 0; renderer.domElement.addEventListener('pointerdown', e => { downAt = performance.now(); dx0 = e.clientX; dy0 = e.clientY; });
  renderer.domElement.addEventListener('pointerup', e => { if (performance.now() - downAt < 300 && Math.hypot(e.clientX - dx0, e.clientY - dy0) < 5 && hoverPart) showInfo(hoverPart); });
  const seen = o => { while (o) { if (!o.visible) return false; o = o.parent; } return true; };
  let bvhReady = false; { const gs = [...new Set(E.all.map(o => o.geometry))]; const next = () => { const t = performance.now(); while (gs.length && performance.now() - t < 12) { const g = gs.pop(); if (!g.boundsTree) g.computeBoundsTree({ indirect: true }); } gs.length ? setTimeout(next, 30) : bvhReady = true; }; setTimeout(next, 1500); }
  function pick() {
    if (!moved || !bvhReady || photo.active) return; moved = false;
    ray.setFromCamera(mouse, camera); let hits = Math.abs(mouse.x) > 1 ? [] : ray.intersectObjects(E.all.filter(o => o.userData.part && seen(o)), false);
    if (E.state.mode === 'xray') { const solid = hits.filter(h => h.object.renderOrder === 0); if (solid.length) hits = solid; }
    const part = hits.length ? hits[0].object.userData.part : null; hoverPart = part && P[part] ? part : null;
    if (hoverPart) { const d = P[part]; tip.style.display = 'block'; tip.innerHTML = `<b>${d.name}</b>${d.desc}`; tip.style.left = Math.min(innerWidth - 320, mx + 16) + 'px'; tip.style.top = Math.min(innerHeight - 130, my + 16) + 'px'; renderer.domElement.style.cursor = 'pointer'; }
    else { tip.style.display = 'none'; renderer.domElement.style.cursor = ''; }
  }
  function showInfo(part) { const d = P[part]; if (!d) return; $('infoT').textContent = d.name; $('infoD').textContent = d.desc; $('info').style.display = 'block'; }
  $('infoX').onclick = () => { $('info').style.display = 'none'; highlight(null); };

  /* ---------- 图表 ---------- */
  function setupCanvas(c) { const r = c.getBoundingClientRect(); const dpr = Math.min(devicePixelRatio, 2); c.width = r.width * dpr; c.height = r.height * dpr; const ctx = c.getContext('2d'); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); return [ctx, r.width, r.height]; }
  const pvC = $('pvChart'), tqC = $('tqChart'), vtC = $('vtChart');
  let pvCtx, tqCtx, vtCtx, pvW, pvH, tqW, tqH, vtW, vtH;
  function resizeCharts() { [pvCtx, pvW, pvH] = setupCanvas(pvC); [tqCtx, tqW, tqH] = setupCanvas(tqC); [vtCtx, vtW, vtH] = setupCanvas(vtC); }
  resizeCharts();

  function drawPV() {
    const ctx = pvCtx, W = pvW, H = pvH; ctx.clearRect(0, 0, W, H);
    const data = PH.pvCurve(240); const pad = { l: 34, r: 8, t: 8, b: 20 };
    const Vmax = S.Vc + S.Vd, pMax = Math.max(40, Math.ceil(Math.max(...data.map(d => d[1])) / 20) * 20);
    const X = v => pad.l + v / Vmax * (W - pad.l - pad.r), Y = p => H - pad.b - p / pMax * (H - pad.t - pad.b);
    ctx.strokeStyle = '#1b2433'; ctx.lineWidth = 1; ctx.fillStyle = '#5b6779'; ctx.font = '9px sans-serif';
    for (let p = 0; p <= pMax; p += pMax / 4) { ctx.beginPath(); ctx.moveTo(pad.l, Y(p)); ctx.lineTo(W - pad.r, Y(p)); ctx.stroke(); ctx.fillText(p.toFixed(0), 4, Y(p) + 3); }
    ctx.fillText('bar', 4, pad.t + 6); ctx.fillText('V (cc)', W - 36, H - 6);
    for (const v of [S.Vc, Vmax]) { ctx.beginPath(); ctx.moveTo(X(v), pad.t); ctx.lineTo(X(v), H - pad.b); ctx.stroke(); ctx.fillText(v.toFixed(0), X(v) - 8, H - 6); }
    // 曲线，按冲程着色
    for (let i = 1; i < data.length; i++) {
      const a = (i - 1) / 240 * 720; ctx.strokeStyle = STROKE_COL[Math.floor(a / 180)]; ctx.lineWidth = 1.6;
      ctx.beginPath(); ctx.moveTo(X(data[i - 1][0]), Y(data[i - 1][1])); ctx.lineTo(X(data[i][0]), Y(data[i][1])); ctx.stroke();
    }
    const c = st.cyl[selCyl]; ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(X(c.V), Y(c.p), 3.5, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#ffc857'; ctx.font = '10px sans-serif'; ctx.fillText(`#${c.n}  ${c.p.toFixed(1)} bar  ${c.V.toFixed(0)} cc  ${STROKE[c.stroke]}`, pad.l + 4, pad.t + 10);
    ctx.fillStyle = '#5b6779'; ctx.font = '9px sans-serif'; ctx.fillText('面积 = 单缸每循环做功', pad.l + 4, pad.t + 22);
  }
  function drawTorque() {
    const ctx = tqCtx, W = tqW, H = tqH; ctx.clearRect(0, 0, W, H);
    const pad = { l: 34, r: 8, t: 8, b: 18 }; const h = st.torqueHist; let mx = 400, mn = -100;
    for (let i = 0; i < 720; i++) { mx = Math.max(mx, h[i]); mn = Math.min(mn, h[i]); }
    mx = Math.ceil(mx / 200) * 200; mn = Math.floor(mn / 100) * 100;
    const X = a => pad.l + a / 720 * (W - pad.l - pad.r), Y = t => H - pad.b - (t - mn) / (mx - mn) * (H - pad.t - pad.b);
    ctx.strokeStyle = '#1b2433'; ctx.lineWidth = 1; ctx.fillStyle = '#5b6779'; ctx.font = '9px sans-serif';
    for (let a = 0; a <= 720; a += 90) { ctx.beginPath(); ctx.moveTo(X(a), pad.t); ctx.lineTo(X(a), H - pad.b); ctx.stroke(); if (a % 180 === 0) ctx.fillText(a + '°', X(a) - 8, H - 5); }
    for (const t of [0, mx]) { ctx.beginPath(); ctx.moveTo(pad.l, Y(t)); ctx.lineTo(W - pad.r, Y(t)); ctx.stroke(); ctx.fillText(t, 4, Y(t) + 3); }
    // 平均线
    ctx.strokeStyle = '#ffc857'; ctx.setLineDash([3, 3]); ctx.beginPath(); ctx.moveTo(pad.l, Y(st.torqueMean)); ctx.lineTo(W - pad.r, Y(st.torqueMean)); ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = '#ffc857'; ctx.fillText('平均 ' + st.torqueMean.toFixed(0) + ' Nm', W - 90, Y(st.torqueMean) - 3);
    // 曲线
    ctx.strokeStyle = '#4d9dff'; ctx.lineWidth = 1.4; ctx.beginPath(); let started = false;
    for (let a = 0; a < 720; a++) { const v = h[a]; if (v === 0 && !started) continue; started ? ctx.lineTo(X(a), Y(v)) : ctx.moveTo(X(a), Y(v)); started = true; }
    ctx.stroke();
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(X(st.crank), Y(st.torque), 3, 0, Math.PI * 2); ctx.fill();
    // 点火标记
    ctx.fillStyle = '#ff5262'; for (let i = 0; i < 8; i++) { ctx.fillRect(X(i * 90) - 1, pad.t, 2, 5); }
    $('tqStat').textContent = `峰值 ${mx} Nm`;
  }
  function drawVT() {
    const ctx = vtCtx, W = vtW, H = vtH; ctx.clearRect(0, 0, W, H);
    const cx = W / 2, cy = H / 2 + 4, R = Math.min(W, H) / 2 - 14; if (R < 10) return;
    const ang = a => (a - 90) * Math.PI / 180;  // 0° 在正上（上止点）
    const ringArc = (r, a0, a1, col, w) => { ctx.strokeStyle = col; ctx.lineWidth = w; ctx.beginPath(); ctx.arc(cx, cy, r, ang(a0), ang(a1)); ctx.stroke(); };
    ctx.strokeStyle = '#1b2433'; ctx.lineWidth = 1;
    for (const r of [R, R - 14]) { ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.stroke(); }
    // 四冲程扇区（内圈以 720° 折成两圈：外环第一圈 0-360，内环第二圈 360-720）
    ctx.fillStyle = '#5b6779'; ctx.font = '9px sans-serif'; ctx.textAlign = 'center';
    ctx.fillText('TDC', cx, cy - R - 4); ctx.fillText('BDC', cx, cy + R + 11);
    const iv = S.valve.intake, ev = S.valve.exhaust;
    // 进气（外环）：350 → 585  ；排气（内环）：125 → 372
    ringArc(R, iv.open, iv.close, '#4d9dff', 6);
    ringArc(R - 14, ev.open, ev.close, '#ff8a5a', 6);
    // 点火 / 喷油
    ringArc(R - 28, S.spark, S.spark + S.burnDuration, '#ffc857', 4);
    ringArc(R - 28, S.injection.start, S.injection.end, '#ffe27a', 2);
    // 当前曲轴指针（所选缸循环角）
    const c = st.cyl[selCyl]; const a = ang(c.cyc);
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx + Math.cos(a) * (R + 4), cy + Math.sin(a) * (R + 4)); ctx.stroke();
    ctx.fillStyle = '#c9d3e3'; ctx.font = '10px sans-serif';
    ctx.fillText(`#${c.n}  ${STROKE[c.stroke]}  ${c.cyc.toFixed(0)}°`, cx, cy + 4);
    ctx.font = '9px sans-serif'; ctx.fillStyle = '#4d9dff'; ctx.textAlign = 'left';
    ctx.fillText(`进气 ${iv.open - 360 > 0 ? '' : ''}开 ${360 - iv.open}° BTDC · 关 ${iv.close - 540}° ABDC`, 4, 12);
    ctx.fillStyle = '#ff8a5a'; ctx.fillText(`排气 开 ${180 - ev.open}° BBDC · 关 ${ev.close - 360}° ATDC`, 4, 24);
    ctx.fillStyle = '#ffc857'; ctx.fillText(`点火 ${720 - S.spark}° BTDC · 燃烧 ${S.burnDuration}°`, 4, H - 6);
    ctx.textAlign = 'left';
  }

  /* ---------- HUD 更新 ---------- */
  const f0 = v => v.toFixed(0);
  function updateHUD() {
    $('rpmV').textContent = f0(st.rpm); $('rpmF').style.width = st.rpm / S.redline * 100 + '%';
    $('tqV').textContent = f0(st.torqueMean); $('tqiV').textContent = f0(st.torque); $('tqF').style.width = Math.min(100, st.torqueMean / 800 * 100) + '%';
    $('pwV').textContent = f0(st.power); $('cvV').textContent = f0(st.power * 1.35962); $('pwF').style.width = Math.min(100, st.power / 530 * 100) + '%';
    $('bstV').textContent = st.boost.toFixed(2); $('bstF').style.width = st.boost / S.maxBoost * 100 + '%'; $('trpmV').textContent = f0(st.turboRPM / 1000) + 'k';
    $('spdV').textContent = f0(st.speed); $('spdF').style.width = Math.min(100, st.speed / 340 * 100) + '%'; $('gearV').textContent = st.gear; $('wrpmV').textContent = f0(st.wheelRPM);
    $('angV').textContent = f0(st.crank);
    st.cyl.forEach((c, i) => {
      const r = rows[i]; r[2].textContent = STROKE[c.stroke]; r[2].style.color = STROKE_COL[c.stroke]; r[2].style.background = STROKE_COL[c.stroke] + '1f';
      r[3].textContent = f0(c.cyc) + '°'; r[4].textContent = c.p.toFixed(1) + ' bar';
      r[5].textContent = (c.liftIn > 0.02 ? '进' : '') + (c.liftEx > 0.02 ? '排' : '') || '—';
      cylBody.children[i].className = i === selCyl ? 'sel' : '';
    });
    const fi = Math.floor(st.crank / 90) % 8; foSpans.forEach((s, i) => s.classList.toggle('on', i === fi));
    // 传递链活跃提示：按所选缸循环阶段
    const cyc = st.cyl[selCyl].cyc; let act = -1;
    if (cyc >= S.injection.start && cyc < S.injection.end) act = 0; else if (cyc >= 360 && cyc < 540) act = 1; else if (cyc >= 540 && cyc < S.spark) act = 2;
    else if (cyc >= S.spark || cyc < 8) act = 3; else if (cyc < 60) act = 4; else if (cyc < 180) act = 5; else if (cyc < 372) act = 8;
    chips.forEach((c, i) => c.classList.toggle('act', i === act || (act >= 3 && act <= 5 && (i === 6 || i === 7))));
  }

  /* ---------- 主循环 ---------- */
  let frame = 0, last = performance.now(), pr = Math.min(devicePixelRatio, 2), slowN = 0, inset = { x: 0, y: 0 };
  function layout() { stage.resize(innerWidth, innerHeight, pr); camera.aspect = innerWidth / innerHeight; labelRenderer.setSize(innerWidth, innerHeight); view(); }
  // 模型居中于面板之间的可视区
  function pads() { const clean = document.body.classList.contains('clean'); return clean ? [0, 0, 0] : innerWidth < 900 ? [0, 0, innerHeight * .46] : [320, innerWidth < 1100 ? 0 : 316, 60]; }
  function view() { const [l, r, b] = pads(); const tx = (l - r) / 2, ty = -b / 2; inset.x += (tx - inset.x) * .12; inset.y += (ty - inset.y) * .12; camera.setViewOffset(innerWidth, innerHeight, -inset.x, -inset.y, innerWidth, innerHeight); }
  function adapt(ms) { if (ms > 200 || document.hidden) return; slowN = ms > 30 ? slowN + 1 : Math.max(0, slowN - 1); if (slowN > 50) { slowN = 0; if (pr > 1) pr = Math.max(1, pr - .5); else if (stage.Q.reflect) stage.Q.reflect = false; else if (stage.Q.ao) stage.Q.ao = false; else if (pr > .7) pr -= .15; else return; layout(); } }
  // 调试：?tick 用定时器驱动（窗口被遮挡时 rAF 会暂停）
  const raf = /[?&]tick/.test(location.search) ? (f => setTimeout(f, 33)) : (f => requestAnimationFrame(f));
  function step(dt) {
    PH.update(dt); E.update(dt, st);
    if (camAnim) { const c = camAnim; c.k = Math.min(1, c.k + dt / c.dur); const k = PH.smooth(PH.smooth(c.k) * .5 + c.k * .5); controls.target.lerpVectors(c.t0, c.t1, k); camera.position.setFromSphericalCoords(THREE.MathUtils.lerp(c.a.radius, c.b.radius, k), THREE.MathUtils.lerp(c.a.phi, c.b.phi, k), c.a.theta + c.dt * k).add(controls.target); if (c.k >= 1) camAnim = null; }
    controls.update(); if (camera.position.y < FLOOR_Y + 3) camera.position.y = FLOOR_Y + 3; view();
  }
  function loop() {
    raf(loop); const now = performance.now(), ms = now - last; last = now; const dt = Math.min(ms / 1000, .05);
    if (photo.active) { photo.frame(); return; }
    step(dt); if (frame % 2 === 0) pick(); if (frame % 2 === 1) { updateHUD(); drawPV(); drawTorque(); drawVT(); }
    stage.render(now / 1000); if (G.labels.visible) labelRenderer.render(scene, camera); $('labels').style.display = G.labels.visible ? '' : 'none'; frame++; if (window.__noAdapt !== true) adapt(ms);
  }
  window.addEventListener('resize', () => { photo.stop(); layout(); resizeCharts(); });
  window.MODEL = { groups: G, setOpacity: E.setOpacity, M: mats.M, DECK: E.DECK }; window.APP = { camera, controls, goCam, scene, st, MD: window.MODEL, stage, engine: E, setMode, setLayer, photo, step, mats, renderer };
  layout(); step(0); stage.render(0); syncMode(); goCam('overview', 2.6); $('loading').classList.add('off'); setTimeout(() => $('loading').remove(), 900); window.READY = true;
  loop();
})().catch(e => { console.error(e); const l = document.getElementById('loading'); if (l) l.innerHTML = '<div>加载失败：' + e.message + '</div>'; });
