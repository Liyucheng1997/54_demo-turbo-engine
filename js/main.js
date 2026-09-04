/* ============================================================
   场景 · 交互 · 图表
   ============================================================ */
(function () {
  const S = window.SPEC, PH = window.PHYS, MD = window.MODEL, P = window.PARTS;
  const st = PH.state;
  const $ = id => document.getElementById(id);
  const STROKE = ['做功', '排气', '进气', '压缩'];
  const STROKE_COL = ['#ff8a2a', '#9aa3ad', '#4d9dff', '#d8e6ff'];

  /* ---------- 渲染器 / 场景 ---------- */
  const app = $('app');
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.setSize(innerWidth, innerHeight);
  renderer.outputEncoding = THREE.sRGBEncoding; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 0.82;
  app.appendChild(renderer.domElement);
  const labelRenderer = new THREE.CSS2DRenderer(); labelRenderer.setSize(innerWidth, innerHeight); $('labels').appendChild(labelRenderer.domElement);

  const scene = new THREE.Scene(); scene.background = new THREE.Color(0x0a0d13);
  scene.fog = new THREE.Fog(0x0a0d13, 260, 520);
  const camera = new THREE.PerspectiveCamera(38, innerWidth / innerHeight, 1, 1200);
  const controls = new THREE.OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true; controls.dampingFactor = 0.08; controls.maxDistance = 500; controls.minDistance = 8;

  scene.add(new THREE.HemisphereLight(0xdfe8ff, 0x0d1016, 0.32));
  const key = new THREE.DirectionalLight(0xffffff, 0.85); key.position.set(40, 90, 70); scene.add(key);
  const fill = new THREE.DirectionalLight(0x8fb3ff, 0.45); fill.position.set(-70, 30, -60); scene.add(fill);
  const rim = new THREE.DirectionalLight(0xffb27a, 0.35); rim.position.set(20, -20, -80); scene.add(rim);

  // 环境贴图：程序化“摄影棚”
  (function env() {
    const pm = new THREE.PMREMGenerator(renderer); pm.compileEquirectangularShader();
    const sc = new THREE.Scene(); sc.background = new THREE.Color(0x11151c);
    const add = (w, h, c, pos, rot) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide })); m.position.set(...pos); m.rotation.set(...rot); sc.add(m); };
    add(60, 30, 0x9aa0a8, [0, 40, 0], [Math.PI / 2, 0, 0]);
    add(30, 20, 0x8e98ad, [-50, 15, 20], [0, Math.PI / 2, 0]);
    add(30, 20, 0xa08a78, [50, 5, -20], [0, -Math.PI / 2, 0]);
    add(40, 10, 0x6f83b0, [0, 5, -60], [0, 0, 0]);
    add(80, 80, 0x1a1f2a, [0, -30, 0], [Math.PI / 2, 0, 0]);
    scene.environment = pm.fromScene(sc, 0.035).texture; pm.dispose();
  })();

  const root = MD.build(); scene.add(root);
  MD.setOpacity(0.15);

  /* ---------- 视角预设 ---------- */
  const CAMS = {
    overview: [[-95, 62, 118], [14, 6, 0]],
    front:    [[-118, 30, 0], [0, 12, 0]],
    crank:    [[-30, -8, 70], [0, -2, 0]],
    head:     [[-20, 70, 55], [0, 26, -6]],
    turbo:    [[-42, 6, 62], [2, 4, 20]],
    drive:    [[125, 60, 95], [60, -4, 0]],
    top:      [[10, 160, 1], [10, 0, 0]],
  };
  let camAnim = null;
  function goCam(name) {
    const [p, t] = CAMS[name]; camAnim = { p0: camera.position.clone(), t0: controls.target.clone(), p1: new THREE.Vector3(...p), t1: new THREE.Vector3(...t), k: 0 };
  }
  camera.position.set(...CAMS.overview[0]); controls.target.set(...CAMS.overview[1]);
  document.querySelectorAll('[data-cam]').forEach(b => b.onclick = () => goCam(b.dataset.cam));
  window.APP = { camera, controls, goCam, scene, st, MD };

  /* ---------- 控件 ---------- */
  const thr = $('thr'); thr.oninput = () => { st.throttle = thr.value / 100; $('thrV').textContent = thr.value + '%'; };
  $('gear').onchange = e => { st.gear = +e.target.value; };
  const slow = $('slow');
  const slowMap = v => Math.round(Math.pow(10, 1.7 + v / 100 * 1.6));  // 50 ~ 2000
  slow.oninput = () => { const f = slowMap(+slow.value); st.timeScale = 1 / f; $('slowV').textContent = '1:' + f; };
  slow.oninput();
  $('play').onclick = () => { st.running = !st.running; $('play').textContent = st.running ? '⏸ 暂停' : '▶ 播放'; };
  $('step').onclick = () => { st.running = false; $('play').textContent = '▶ 播放'; stepDeg(10); };
  $('stepStroke').onclick = () => { st.running = false; $('play').textContent = '▶ 播放'; stepDeg(180 - (st.crank % 180) || 180); };
  function stepDeg(d) { st.crank = PH.mod(st.crank + d, 720); st.crankAbs += d; }
  const opa = $('opa'); opa.oninput = () => { const v = opa.value / 100; MD.setOpacity(v); $('opaV').textContent = v < 0.3 ? 'X 射线' : v < 0.7 ? '半透明' : '实体'; };
  document.querySelectorAll('[data-layer]').forEach(c => c.onchange = () => { const g = MD.groups[c.dataset.layer]; if (g) g.visible = c.checked; });
  $('autoRot').onchange = e => { controls.autoRotate = e.target.checked; controls.autoRotateSpeed = 0.6; };
  window.addEventListener('keydown', e => {
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT') return;
    if (e.code === 'Space') { e.preventDefault(); $('play').click(); }
    if (e.key === 'ArrowRight') $('step').click();
    if (e.key === 'ArrowUp') { thr.value = Math.min(100, +thr.value + 5); thr.oninput(); }
    if (e.key === 'ArrowDown') { thr.value = Math.max(0, +thr.value - 5); thr.oninput(); }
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
  const CHAIN = [
    ['燃油直喷', ['injector']], ['进气增压', ['compressor', 'intercooler', 'plenum', 'runner', 'valveIn']], ['压缩', ['piston', 'liner']], ['火花塞点火', ['plug', 'chamber']],
    ['燃烧膨胀', ['chamber', 'piston']], ['活塞下行', ['piston']], ['连杆', ['rod']], ['曲轴旋转', ['crank', 'crankpin', 'journal', 'counterweight']],
    ['废气→涡轮', ['valveEx', 'exManifold', 'turbine', 'turboShaft']], ['飞轮', ['flywheel']], ['双离合', ['clutch']], ['变速箱', ['gearIn', 'gearPair', 'gearOut']], ['差速器', ['diff', 'halfshaft']], ['车轮', ['wheel']],
  ];
  const chainEl = $('chain'); const chips = [];
  CHAIN.forEach(([name, parts], i) => {
    if (i) { const a = document.createElement('span'); a.className = 'a'; a.textContent = '›'; chainEl.appendChild(a); }
    const c = document.createElement('span'); c.className = 'c'; c.textContent = name; c.dataset.i = i; chainEl.appendChild(c); chips.push(c);
    c.onmouseenter = () => highlight(parts); c.onmouseleave = () => highlight(null);
    c.onclick = () => { showInfo(parts[0]); highlight(parts); };
  });

  /* ---------- 高亮 / 拾取 ---------- */
  const emissiveBackup = new Map();
  function highlight(parts) {
    for (const [m, e] of emissiveBackup) { m.emissive.setHex(e); } emissiveBackup.clear();
    if (!parts) return;
    for (const o of MD.pickables) if (parts.includes(o.userData.part) && o.material.emissive) {
      if (!emissiveBackup.has(o.material)) { emissiveBackup.set(o.material, o.material.emissive.getHex()); o.material.emissive.setHex(0x7a2a1a); }
    }
  }
  const ray = new THREE.Raycaster(); const mouse = new THREE.Vector2(-9, -9); const tip = $('tip');
  let hoverPart = null, mx = 0, my = 0;
  renderer.domElement.addEventListener('pointermove', e => { mx = e.clientX; my = e.clientY; mouse.set(e.clientX / innerWidth * 2 - 1, -(e.clientY / innerHeight) * 2 + 1); });
  renderer.domElement.addEventListener('pointerleave', () => { mouse.set(-9, -9); });
  let downAt = 0; renderer.domElement.addEventListener('pointerdown', () => downAt = performance.now());
  renderer.domElement.addEventListener('pointerup', () => { if (performance.now() - downAt < 220 && hoverPart) showInfo(hoverPart); });
  function pick() {
    ray.setFromCamera(mouse, camera);
    const hits = ray.intersectObjects(MD.pickables.filter(o => o.visible && isVisible(o)), false);
    const part = hits.length ? hits[0].object.userData.part : null;
    if (part !== hoverPart) { hoverPart = part; if (part && !emissiveBackup.size) { /* 仅悬停时轻微高亮 */ } }
    if (part) { const d = P[part]; tip.style.display = 'block'; tip.innerHTML = `<b>${d.name}</b>${d.desc}`; tip.style.left = Math.min(innerWidth - 320, mx + 16) + 'px'; tip.style.top = Math.min(innerHeight - 120, my + 16) + 'px'; renderer.domElement.style.cursor = 'pointer'; }
    else { tip.style.display = 'none'; renderer.domElement.style.cursor = ''; }
  }
  function isVisible(o) { let p = o; while (p) { if (!p.visible) return false; p = p.parent; } return true; }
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
  const clock = new THREE.Clock(); let frame = 0;
  // 调试：?tick 用定时器驱动（窗口被遮挡时 rAF 会暂停）
  const raf = /[?&]tick/.test(location.search) ? (f => setTimeout(f, 33)) : (f => requestAnimationFrame(f));
  function loop() {
    raf(loop);
    const dt = Math.min(clock.getDelta(), 0.05);
    PH.update(dt); MD.update(dt, st);
    if (camAnim) { camAnim.k = Math.min(1, camAnim.k + dt * 1.6); const k = PH.smooth(camAnim.k); camera.position.lerpVectors(camAnim.p0, camAnim.p1, k); controls.target.lerpVectors(camAnim.t0, camAnim.t1, k); if (camAnim.k >= 1) camAnim = null; }
    controls.update();
    if (frame % 2 === 0) pick();
    if (frame % 2 === 1) { updateHUD(); drawPV(); drawTorque(); drawVT(); }
    renderer.render(scene, camera); labelRenderer.render(scene, camera); frame++;
  }
  window.addEventListener('resize', () => { camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); renderer.setSize(innerWidth, innerHeight); labelRenderer.setSize(innerWidth, innerHeight); resizeCharts(); });
  $('loading').style.display = 'none';
  loop();
})();
