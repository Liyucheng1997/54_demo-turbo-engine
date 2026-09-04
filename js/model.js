/* ============================================================
   3D 模型：所有几何按 SPEC 尺寸参数化构建（1 单位 = 1 cm）
   世界坐标：X = 曲轴轴线（-X 前端/正时，+X 飞轮端），Y 向上
   列坐标系（bank frame）：+Y 沿气缸轴线向外，+Z 指向 V 型内侧
   ============================================================ */
window.MODEL = (function () {
  const S = window.SPEC, P = window.PARTS;
  const D2R = Math.PI / 180;
  const DECK = S.r + S.rod + S.pistonCompH;    // 缸体上平面到曲轴中心距离 ≈ 21.55
  const LINER_LEN = 13.6;
  const HEAD_H = 11.0;
  const VALVE_TILT = 11;                        // 气门相对缸轴倾角（度）
  const VALVE_LEN = 9.2;
  const CAM_BASE = 1.55;
  const BANK_X_OFF = [-S.rodWidth / 2 - 0.05, S.rodWidth / 2 + 0.05]; // 两列沿曲轴错开
  const journalX = j => (j - 1.5) * S.boreSpacing;
  const cylX = c => journalX(c.journal) + BANK_X_OFF[c.bank];

  /* ---------- 材质 ---------- */
  function mat(color, o = {}) {
    return new THREE.MeshStandardMaterial(Object.assign({ color, metalness: 0.75, roughness: 0.38 }, o));
  }
  const M = {
    alu:      mat(0x6f7c8f, { metalness: 0.25, roughness: 0.65, transparent: true, opacity: 0.2, depthWrite: false }),
    aluHead:  mat(0x78859a, { metalness: 0.25, roughness: 0.65, transparent: true, opacity: 0.22, depthWrite: false }),
    liner:    mat(0xc7d2e0, { metalness: 0.3, roughness: 0.2, transparent: true, opacity: 0.16, depthWrite: false, side: THREE.DoubleSide }),
    steel:    mat(0x9ea4ad, { metalness: 0.9, roughness: 0.3 }),
    steelDk:  mat(0x5c626c, { metalness: 0.85, roughness: 0.45 }),
    crank:    mat(0x6a7079, { metalness: 0.9, roughness: 0.32 }),
    pin:      mat(0xb9bec6, { metalness: 0.95, roughness: 0.18 }),
    piston:   mat(0xcfcfcb, { metalness: 0.7, roughness: 0.35 }),
    ring:     mat(0x555a63, { metalness: 0.9, roughness: 0.3 }),
    rod:      mat(0x9d968a, { metalness: 0.8, roughness: 0.4 }),
    red:      mat(0xb2121d, { metalness: 0.15, roughness: 0.62 }),
    cover:    mat(0xb2121d, { metalness: 0.15, roughness: 0.62, transparent: true, opacity: 0.45 }),
    redDk:    mat(0x7f0d15, { metalness: 0.15, roughness: 0.7 }),
    black:    mat(0x1f232a, { metalness: 0.4, roughness: 0.7 }),
    rubber:   mat(0x15171b, { metalness: 0.05, roughness: 0.95 }),
    valveIn:  mat(0xb7bcc4, { metalness: 0.9, roughness: 0.25 }),
    valveEx:  mat(0x8f6d5a, { metalness: 0.85, roughness: 0.35 }),
    spring:   mat(0x9aa0a8, { metalness: 0.85, roughness: 0.4 }),
    cam:      mat(0x8f959e, { metalness: 0.9, roughness: 0.25 }),
    lobe:     mat(0xc4c8ce, { metalness: 0.9, roughness: 0.2 }),
    ceramic:  mat(0xf3f1e8, { metalness: 0.0, roughness: 0.5 }),
    copper:   mat(0xc47a3c, { metalness: 0.9, roughness: 0.3 }),
    plenum:   mat(0x2b3140, { metalness: 0.5, roughness: 0.55, transparent: true, opacity: 0.55 }),
    intake:   mat(0x3b5fa0, { metalness: 0.5, roughness: 0.45, transparent: true, opacity: 0.6 }),
    exhaust:  mat(0x7a5a4a, { metalness: 0.6, roughness: 0.5, transparent: true, opacity: 0.62 }),
    housing:  mat(0x5f6b7d, { metalness: 0.2, roughness: 0.6, transparent: true, opacity: 0.22, depthWrite: false }),
    turbine:  mat(0xd9b27a, { metalness: 0.95, roughness: 0.25 }),
    compr:    mat(0xc2c7cf, { metalness: 0.95, roughness: 0.2 }),
    ic:       mat(0x6e7885, { metalness: 0.8, roughness: 0.35 }),
    gearbox:  mat(0x6f7c8f, { metalness: 0.25, roughness: 0.65, transparent: true, opacity: 0.14, depthWrite: false }),
    gear:     mat(0xa2a8b1, { metalness: 0.9, roughness: 0.3 }),
    gearOn:   mat(0xffc857, { metalness: 0.8, roughness: 0.3, emissive: 0x6b4a00 }),
    rim:      mat(0x2a2d33, { metalness: 0.9, roughness: 0.3 }),
    fuel:     new THREE.MeshBasicMaterial({ color: 0xffd23f, transparent: true, opacity: 0.55, depthWrite: false }),
    flame:    new THREE.MeshBasicMaterial({ color: 0xff7a1a, transparent: true, opacity: 0.0, depthWrite: false, blending: THREE.AdditiveBlending }),
    gas:      new THREE.MeshBasicMaterial({ color: 0x4d9dff, transparent: true, opacity: 0.12, depthWrite: false, side: THREE.DoubleSide }),
    spark:    new THREE.MeshBasicMaterial({ color: 0x9ad7ff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }),
  };

  /* ---------- 几何助手 ---------- */
  const G = {
    cyl: (rt, rb, h, seg = 32, open = false) => new THREE.CylinderGeometry(rt, rb, h, seg, 1, open),
    box: (w, h, d) => new THREE.BoxGeometry(w, h, d),
    tor: (r, t, rs = 12, ts = 48) => new THREE.TorusGeometry(r, t, rs, ts),
  };
  function mesh(geo, m, part) {
    const o = new THREE.Mesh(geo, m);
    if (part) { o.userData.part = part; pickables.push(o); }
    return o;
  }
  // 沿 X 轴的圆柱（默认 CylinderGeometry 沿 Y）
  function rodX(r, h, m, part, seg = 32) { const o = mesh(G.cyl(r, r, h, seg), m, part); o.rotation.z = Math.PI / 2; return o; }
  function cylZ(r, h, m, part, seg = 32) { const o = mesh(G.cyl(r, r, h, seg), m, part); o.rotation.x = Math.PI / 2; return o; }
  function tube(points, radius, m, part, seg = 48, closed = false) {
    const curve = new THREE.CatmullRomCurve3(points.map(p => new THREE.Vector3(...p)), closed, 'catmullrom', 0.3);
    const o = mesh(new THREE.TubeGeometry(curve, seg, radius, 14, false), m, part);
    o.userData.curve = curve; return o;
  }
  // 带齿齿轮（Shape 挤出，轴向 X）
  function gearGeo(r, teeth, thick) {
    const s = new THREE.Shape(); const n = teeth * 4;
    for (let i = 0; i <= n; i++) {
      const a = i / n * Math.PI * 2; const k = i % 4; const rr = (k === 1 || k === 2) ? r : r - 0.5;
      const x = Math.cos(a) * rr, y = Math.sin(a) * rr; i === 0 ? s.moveTo(x, y) : s.lineTo(x, y);
    }
    const hole = new THREE.Path(); hole.absarc(0, 0, Math.max(r * 0.25, 0.9), 0, Math.PI * 2, true); s.holes.push(hole);
    const g = new THREE.ExtrudeGeometry(s, { depth: thick, bevelEnabled: false }); g.rotateY(Math.PI / 2); g.translate(-thick / 2, 0, 0);
    return g;
  }
  // 扇形平衡块（轴向 X，扇形中心指向 +Y）
  function sectorGeo(r, angle, thick, rIn = 1.2) {
    const s = new THREE.Shape(); const a0 = Math.PI / 2 - angle / 2, a1 = Math.PI / 2 + angle / 2;
    s.moveTo(Math.cos(a0) * rIn, Math.sin(a0) * rIn); s.absarc(0, 0, r, a0, a1, false); s.lineTo(Math.cos(a1) * rIn, Math.sin(a1) * rIn); s.absarc(0, 0, rIn, a1, a0, true);
    const g = new THREE.ExtrudeGeometry(s, { depth: thick, bevelEnabled: false }); g.rotateY(Math.PI / 2); g.translate(-thick / 2, 0, 0); return g;
  }
  // 螺旋弹簧（沿 +Y）
  function helixGeo(r, h, turns, tubeR) {
    const pts = []; const n = turns * 16;
    for (let i = 0; i <= n; i++) { const a = i / n * turns * Math.PI * 2; pts.push(new THREE.Vector3(Math.cos(a) * r, i / n * h, Math.sin(a) * r)); }
    return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), n * 2, tubeR, 6, false);
  }
  // 凸轮桃（基圆 + 桃尖），桃尖指向 -Y；挤出后轴向 X
  function lobeGeo(base, lift, thick) {
    const s = new THREE.Shape();
    for (let i = 0; i <= 96; i++) {
      const a = i / 96 * Math.PI * 2;
      const d = Math.abs(((a + Math.PI / 2 + Math.PI) % (Math.PI * 2)) - Math.PI); // 与 -Y 方向夹角
      const bump = d < 1.05 ? Math.pow(0.5 * (1 + Math.cos(d / 1.05 * Math.PI)), 1.4) : 0;
      const rr = base + lift * bump; const x = Math.cos(a) * rr, y = Math.sin(a) * rr;
      i === 0 ? s.moveTo(x, y) : s.lineTo(x, y);
    }
    const g = new THREE.ExtrudeGeometry(s, { depth: thick, bevelEnabled: false }); g.rotateY(Math.PI / 2); g.translate(-thick / 2, 0, 0);
    return g;
  }
  // 叶轮
  function impeller(rHub, rTip, len, blades, m, part, twist = 0.9) {
    const g = new THREE.Group();
    g.add(mesh(G.cyl(rHub * 0.55, rHub, len, 24), m, part).rotateZ(Math.PI / 2));
    for (let i = 0; i < blades; i++) {
      const b = mesh(G.box(len * 0.9, rTip - rHub * 0.6, 0.12), m, part);
      b.position.set(0, (rTip + rHub * 0.6) / 2, 0); b.rotation.x = twist * 0.35;
      const piv = new THREE.Group(); piv.rotation.x = i / blades * Math.PI * 2; piv.add(b); g.add(piv);
    }
    return g;
  }

  /* ---------- 状态容器 ---------- */
  const pickables = [];
  const groups = {};              // 图层组
  const cyls = [];                // 每缸动态对象
  const flows = [];               // 气流粒子路径
  const labels = [];              // CSS2D 标签
  const root = new THREE.Group();
  const layer = n => (groups[n] = groups[n] || (root.add(groups[n] = new THREE.Group()), groups[n]), groups[n]);

  /* ---------- 列坐标系 → 世界 ---------- */
  const bankGroup = [0, 1].map(b => { const g = new THREE.Group(); g.rotation.x = (b === 0 ? -1 : 1) * S.bankAngle / 2 * D2R; return g; });
  // 列坐标系里"指向 V 内侧"的 z 符号：左列 +Z，右列 -Z（绕 X 轴反向旋转不是镜像，需手动翻转）
  const INNER = [1, -1];
  const bz = (b, z) => z * INNER[b];
  const toWorld = (b, x, y, z) => new THREE.Vector3(x, y, z).applyEuler(bankGroup[b].rotation);

  /* ======================= 缸体 / 油底壳 ======================= */
  function buildBlock() {
    const L = layer('block');
    for (let b = 0; b < 2; b++) {
      const g = new THREE.Group(); g.rotation.copy(bankGroup[b].rotation);
      const h = DECK - 5; const blk = mesh(G.box(S.boreSpacing * 4 + 4, h, 13), M.alu, 'block'); blk.position.set(0, 5 + h / 2, 0); g.add(blk);
      // 缸套
      for (const c of S.cylinders.filter(c => c.bank === b)) {
        const ln = mesh(G.cyl(S.bore / 2 + 0.25, S.bore / 2 + 0.25, LINER_LEN, 48, true), M.liner, 'liner');
        ln.position.set(cylX(c), DECK - LINER_LEN / 2, 0); g.add(ln);
      }
      L.add(g);
    }
    const cc = mesh(G.box(S.boreSpacing * 4 + 6, 12, 19), M.alu, 'block'); cc.position.set(0, -1, 0); L.add(cc);
    const pan = mesh(G.box(S.boreSpacing * 4 + 2, 5.5, 15), M.black, 'block'); pan.position.set(0, -9.5, 0); L.add(pan);
    // 主轴承盖
    for (let j = 0; j < 5; j++) { const cap = mesh(G.box(2.6, 4, 9), M.steelDk, 'journal'); cap.position.set((j - 2) * S.boreSpacing, -4, 0); L.add(cap); }
  }

  /* ======================= 曲轴 ======================= */
  const crankG = new THREE.Group();
  function buildCrank() {
    const L = layer('crank'); L.add(crankG);
    for (let j = 0; j < 5; j++) { const mj = rodX(2.6, 3.0, M.crank, 'journal'); mj.position.x = (j - 2) * S.boreSpacing; crankG.add(mj); }
    for (let j = 0; j < 4; j++) {
      const p = S.pinPhase[j] * D2R, x = journalX(j);
      const py = Math.cos(p) * S.r, pz = Math.sin(p) * S.r;
      const pin = rodX(2.15, S.rodWidth * 2 + 0.9, M.pin, 'crankpin'); pin.position.set(x, py, pz); crankG.add(pin);
      for (const side of [-1, 1]) {
        const wx = x + side * (S.rodWidth + 1.25);
        const web = mesh(G.box(1.7, S.r + 3.2, 5.2), M.crank, 'crank'); web.position.set(wx, py / 2, pz / 2); web.rotation.x = p; crankG.add(web);
        const cw = mesh(sectorGeo(5.8, Math.PI * 0.8, 1.7), M.crank, 'counterweight');
        cw.rotation.x = p + Math.PI; cw.position.set(wx, 0, 0); crankG.add(cw);
      }
    }
    // 前端：正时链轮 + 皮带轮；后端：法兰
    const spk = mesh(gearGeo(2.5, 18, 1.2), M.steel, 'timing'); spk.position.x = -24.2; crankG.add(spk);
    const pul = rodX(5.2, 2.2, M.black, 'crank'); pul.position.x = -27; crankG.add(pul);
    const nose = rodX(1.8, 6, M.crank, 'crank'); nose.position.x = -25; crankG.add(nose);
    const fl = rodX(4.5, 2, M.crank, 'crank'); fl.position.x = 23.5; crankG.add(fl);
  }

  /* ======================= 活塞 / 连杆 ======================= */
  function buildPistons() {
    const L = layer('piston');
    for (const c of S.cylinders) {
      const b = c.bank, x = cylX(c);
      const bg = new THREE.Group(); bg.rotation.copy(bankGroup[b].rotation); L.add(bg);
      // 活塞
      const pg = new THREE.Group(); bg.add(pg);
      const body = mesh(G.cyl(S.bore / 2 - 0.05, S.bore / 2 - 0.15, 5.4, 48), M.piston, 'piston'); body.position.y = 0.3; pg.add(body);
      for (const ry of [2.5, 1.9, 1.1]) { const rg = mesh(G.cyl(S.bore / 2 + 0.02, S.bore / 2 + 0.02, 0.28, 48, true), M.ring, 'piston'); rg.position.y = ry; pg.add(rg); }
      const pinm = rodX(0.9, 5.2, M.pin, 'piston'); pg.add(pinm);
      // 气体柱（活塞顶 → 缸盖）
      const gas = mesh(G.cyl(S.bore / 2 - 0.1, S.bore / 2 - 0.1, 1, 32, true), M.gas.clone()); gas.userData.noPick = true; bg.add(gas);
      // 火焰 / 点火 / 燃油喷雾
      const flame = mesh(new THREE.SphereGeometry(1, 20, 14), M.flame.clone()); bg.add(flame);
      const spark = mesh(new THREE.SphereGeometry(0.7, 12, 8), M.spark.clone()); spark.position.set(x, DECK - 0.4, 0); bg.add(spark);
      const spray = mesh(new THREE.ConeGeometry(1.6, 4.2, 18, 1, true), M.fuel.clone()); spray.position.set(x, DECK - 1.6, bz(b, 1.2)); spray.rotation.x = bz(b, 0.98); bg.add(spray);
      // 连杆（世界坐标）
      const rg = new THREE.Group(); L.add(rg);
      const shank = mesh(G.box(0.9, S.rod - 2.4, 1.9), M.rod, 'rod'); shank.position.y = S.rod / 2; rg.add(shank);
      const big = rodX(2.75, S.rodWidth, M.rod, 'rod'); rg.add(big);
      const small = rodX(1.45, S.rodWidth * 0.9, M.rod, 'rod'); small.position.y = S.rod; rg.add(small);
      const capBolts = [-1.6, 1.6].map(z => { const bb = mesh(G.box(0.6, 3.6, 0.6), M.steelDk, 'rod'); bb.position.set(0, -0.6, z); rg.add(bb); return bb; });
      cyls.push({ c, x, b, pg, gas, flame, spark, spray, rg, valves: [], buckets: [] });
    }
  }

  /* ======================= 缸盖 / 配气 ======================= */
  const cams = [];  // {g, bank, type}
  function buildHeads() {
    const L = layer('head');
    for (let b = 0; b < 2; b++) {
      const g = new THREE.Group(); g.rotation.copy(bankGroup[b].rotation); L.add(g);
      const head = mesh(G.box(S.boreSpacing * 4 + 4, HEAD_H, 14.5), M.aluHead, 'head'); head.position.set(0, DECK + HEAD_H / 2, 0); g.add(head);
      const cover = mesh(G.box(S.boreSpacing * 4 + 4.4, 2.8, 13.2), M.cover, 'head'); cover.position.set(0, DECK + HEAD_H + 1.4, 0); g.add(cover);
      const ribs = mesh(G.box(S.boreSpacing * 4 + 2, 0.6, 9), M.cover, 'head'); ribs.position.set(0, DECK + HEAD_H + 3.0, 0); g.add(ribs);
      // 凸轮轴 ×2
      for (const t of ['in', 'ex']) {
        const inner = bz(b, t === 'in' ? 1 : -1);
        const cg = new THREE.Group(); cg.position.set(0, DECK + VALVE_LEN + CAM_BASE + 0.6, inner * 3.75); g.add(cg);
        const shaft = rodX(1.0, S.boreSpacing * 4 + 5, M.cam, t === 'in' ? 'camIn' : 'camEx'); cg.add(shaft);
        const sp = mesh(gearGeo(5.0, 36, 1.0), M.steel, 'timing'); sp.position.x = -24.2; cg.add(sp);
        // 凸轮桃：每缸 2 个（对应 2 个气门）
        for (const c of S.cylinders.filter(c => c.bank === b)) {
          const ev = t === 'in' ? S.valve.intake : S.valve.exhaust;
          const center = (ev.open + ev.close) / 2;
          const fire = S.firingOrder.indexOf(c.n) * 90;
          const off = ((fire + center) / 2) * D2R;
          for (const dx of [-1.95, 1.95]) {
            const lobe = mesh(lobeGeo(CAM_BASE, ev.lift, 1.1), M.lobe, t === 'in' ? 'camIn' : 'camEx');
            lobe.rotation.x = -off; lobe.position.x = cylX(c) + dx; cg.add(lobe);
          }
        }
        cams.push({ g: cg, bank: b, type: t });
      }
      // 气门、弹簧、火花塞、喷油器
      for (const cy of cyls.filter(o => o.b === b)) {
        const x = cy.x;
        for (const t of ['in', 'ex']) {
          const inner = bz(b, t === 'in' ? 1 : -1); const ev = t === 'in' ? S.valve.intake : S.valve.exhaust;
          for (const dx of [-1.95, 1.95]) {
            const vg = new THREE.Group(); vg.position.set(x + dx, DECK + 0.15, inner * 1.75); vg.rotation.x = inner * VALVE_TILT * D2R; g.add(vg);
            const mv = t === 'in' ? M.valveIn : M.valveEx, part = t === 'in' ? 'valveIn' : 'valveEx';
            const stem = mesh(G.cyl(0.27, 0.27, VALVE_LEN, 12), mv, part); stem.position.y = VALVE_LEN / 2; vg.add(stem);
            const hd = mesh(G.cyl(t === 'in' ? 1.7 : 1.45, 0.9, 0.5, 32), mv, part); hd.position.y = 0.1; vg.add(hd);
            const spr = mesh(helixGeo(0.85, 4.4, 6, 0.16), M.spring, 'spring'); spr.position.y = VALVE_LEN * 0.52; vg.add(spr);
            const bucket = mesh(G.cyl(1.35, 1.35, 1.0, 24), M.steelDk, 'spring'); bucket.position.y = VALVE_LEN + 0.2; vg.add(bucket);
            cy.valves.push({ g: vg, t });
          }
        }
        const plug = new THREE.Group(); plug.position.set(x, DECK - 0.2, 0); g.add(plug);
        const at = (o, y) => { o.position.y = y; plug.add(o); };
        at(mesh(G.cyl(0.55, 0.55, 3, 12), M.steelDk, 'plug'), 1.5); at(mesh(G.cyl(0.75, 0.75, 4.5, 12), M.ceramic, 'plug'), 5.2); at(mesh(G.cyl(0.35, 0.35, 3, 8), M.copper, 'plug'), 8.9);
        const inj = mesh(G.cyl(0.45, 0.7, 4.2, 12), M.steel, 'injector'); inj.position.set(x, DECK + 0.6, bz(b, 4.6)); inj.rotation.x = bz(b, -0.95); g.add(inj);
        const chamber = mesh(new THREE.SphereGeometry(S.bore / 2 - 0.4, 24, 8, 0, Math.PI * 2, 0, Math.PI / 2), M.liner, 'chamber');
        chamber.position.set(x, DECK - 0.35, 0); chamber.scale.y = 0.32; g.add(chamber);
        // 进/排气道（缸盖内）
        const ip = tube([[x, DECK + 3.2, bz(b, 3.6)], [x, DECK + 3.8, bz(b, 5.4)], [x, DECK + 4.4, bz(b, 7.3)]], 1.35, M.intake, 'runner'); g.add(ip);
        const ep = tube([[x, DECK + 3.0, bz(b, -3.6)], [x, DECK + 3.4, bz(b, -5.4)], [x, DECK + 3.6, bz(b, -7.3)]], 1.25, M.exhaust, 'exManifold'); g.add(ep);
      }
      // 正时链（示意：曲轴链轮 → 两根凸轮轴链轮的闭合环）
      const camY = DECK + VALVE_LEN + CAM_BASE + 0.6;
      const chain = tube([[-24.2, -3.2, 0.3], [-24.2, 3.0, 3.6], [-24.2, camY, 8.8], [-24.2, camY + 5.2, 3.75], [-24.2, camY + 5.2, -3.75], [-24.2, camY, -8.8], [-24.2, 3.0, -3.6]], 0.35, M.steelDk, 'timing', 96, true);
      g.add(chain);
    }
  }

  /* ======================= 进气系统 ======================= */
  function buildIntake() {
    const L = layer('intake');
    const plenum = mesh(G.box(44, 5.5, 10), M.plenum, 'plenum'); plenum.position.set(0, DECK + 6.5, 0); L.add(plenum);
    const plenumTop = mesh(G.box(40, 1.2, 8.4), M.red, 'plenum'); plenumTop.position.set(0, DECK + 9.8, 0); L.add(plenumTop);
    // 节气门体（前端）
    const tb = rodX(3.2, 5, M.housing, 'throttle'); tb.position.set(-24.5, DECK + 6.5, 0); L.add(tb);
    const plate = mesh(G.cyl(2.9, 2.9, 0.25, 32), M.steel, 'throttle'); plate.rotation.z = Math.PI / 2; plate.position.copy(tb.position); L.add(plate);
    groups.throttlePlate = plate;
    // 进气道：稳压腔 → 各缸进气口
    for (const cy of cyls) {
      const port = toWorld(cy.b, cy.x, DECK + 4.4, bz(cy.b, 7.3));
      const sgn = cy.b === 0 ? -1 : 1;
      const p0 = new THREE.Vector3(cy.x, DECK + 4.2, sgn * 3.6);
      const p1 = new THREE.Vector3(cy.x, DECK + 2.4, sgn * 5.2);
      const pts = [[p0.x, p0.y, p0.z], [p1.x, p1.y, p1.z], [port.x, port.y, port.z]];
      const rn = tube(pts, 1.4, M.intake, 'runner', 24); L.add(rn);
      cy.runnerCurve = rn.userData.curve;
    }
    // 两侧中冷器 + 管路
    for (const sgn of [-1, 1]) {
      const z = sgn * 30;
      const ic = new THREE.Group(); ic.position.set(12, 12, z); L.add(ic);
      const core = mesh(G.box(18, 15, 3.4), M.ic, 'intercooler'); ic.add(core);
      for (let i = 0; i < 14; i++) { const fin = mesh(G.box(18.2, 0.25, 4.4), M.steelDk, 'intercooler'); fin.position.y = -7 + i * 1.077; ic.add(fin); }
      const tankT = mesh(G.box(18.6, 2.2, 4.2), M.black, 'intercooler'); tankT.position.y = 8.6; ic.add(tankT);
      const tankB = mesh(G.box(18.6, 2.2, 4.2), M.black, 'intercooler'); tankB.position.y = -8.6; ic.add(tankB);
      // 压气机出口（前侧、切向向上）→ 中冷器上水室
      const pipeA = tube([[-3.7, 8.5, sgn * 19.5], [-3.7, 14, sgn * 22], [2, 20, sgn * 28], [8, 21.5, sgn * 30], [12, 21.5, sgn * 30]], 1.5, M.intake, 'compressor', 40); L.add(pipeA);
      // 中冷器下水室 → 绕过前端 → 节气门
      const pipeB = tube([[12, 2.6, sgn * 30], [4, -2, sgn * 31], [-14, -4, sgn * 28], [-33, 6, sgn * 16], [-33, DECK + 6.5, sgn * 3], [-27.5, DECK + 6.5, 0]], 1.5, M.intake, 'throttle', 72); L.add(pipeB);
      flows.push(mkFlow(pipeA.userData.curve, 40, 0x62b6ff, 'boost'), mkFlow(pipeB.userData.curve, 90, 0x7fd0ff, 'boost'));
      // 进气滤清器 → 压气机入口
      const filt = mesh(G.cyl(4.5, 4.5, 6, 32), M.black, 'compressor'); filt.rotation.z = Math.PI / 2; filt.position.set(-13, 3.6, sgn * 19.5); L.add(filt);
      const pipeF = tube([[-10, 3.6, sgn * 19.5], [-7.2, 3.6, sgn * 19.5]], 2.2, M.intake, 'compressor', 6); L.add(pipeF);
      flows.push(mkFlow(new THREE.CatmullRomCurve3([new THREE.Vector3(-16, 3.6, sgn * 19.5), new THREE.Vector3(-8, 3.6, sgn * 19.5)]), 25, 0xa9d9ff, 'air'));
    }
    for (const cy of cyls) flows.push(cy.flowIn = mkFlow(cy.runnerCurve, 14, 0x62b6ff, 'in', cy));
  }

  /* ======================= 排气 / 涡轮 ======================= */
  const turbos = [];
  function buildExhaust() {
    const L = layer('exhaust');
    for (let b = 0; b < 2; b++) {
      const sgn = b === 0 ? -1 : 1; const z = sgn * 19.5;
      // 涡轮增压器：轴沿 X；涡轮在后(+X)，压气机在前(-X)
      const tg = new THREE.Group(); tg.position.set(-2, 3.6, z); L.add(tg);
      const center = rodX(1.8, 5, M.steelDk, 'turboShaft'); center.position.x = 1.5; tg.add(center);
      const shaftG = new THREE.Group(); shaftG.position.x = 1.5; tg.add(shaftG);
      const sh = rodX(0.5, 12, M.steel, 'turboShaft'); shaftG.add(sh);
      const tw = impeller(1.3, 3.6, 3.2, 11, M.turbine, 'turbine'); tw.position.x = 4.4; shaftG.add(tw);
      const cw = impeller(1.2, 4.0, 3.2, 12, M.compr, 'compressor', -0.9); cw.position.x = -3.2; shaftG.add(cw);
      const th = mesh(G.tor(4.6, 2.0, 14, 40), M.housing, 'turbine'); th.rotation.y = Math.PI / 2; th.position.x = 5.9; tg.add(th);
      const thc = rodX(4.1, 3.6, M.housing, 'turbine'); thc.position.x = 5.9; tg.add(thc);
      const ch = mesh(G.tor(5.2, 2.2, 14, 40), M.housing, 'compressor'); ch.rotation.y = Math.PI / 2; ch.position.x = -1.7; tg.add(ch);
      const chc = rodX(4.6, 3.8, M.housing, 'compressor'); chc.position.x = -1.7; tg.add(chc);
      const wg = mesh(G.cyl(1.4, 1.4, 3, 16), M.steel, 'wastegate'); wg.position.set(6.5, 4.8, -sgn * 2.5); tg.add(wg);
      turbos.push({ g: tg, shaftG, bank: b });
      // 排气歧管：各缸排气口 → 涡轮蜗壳入口
      const inlet = [3.9, 9.4, z - sgn * 1.0];
      for (const cy of cyls.filter(o => o.b === b)) {
        const port = toWorld(b, cy.x, DECK + 3.6, bz(b, -7.3));
        const mid = toWorld(b, cy.x, DECK + 1.2, bz(b, -10.5));
        const pts = [[port.x, port.y, port.z], [mid.x, mid.y, mid.z], [cy.x * 0.45 + 2.5, 12.5, z - sgn * 2.0], inlet];
        const ep = tube(pts, 1.2, M.exhaust, 'exManifold', 36); L.add(ep);
        cy.exCurve = ep.userData.curve;
        flows.push(cy.flowEx = mkFlow(ep.userData.curve, 22, 0xff5a3c, 'ex', cy));
      }
      // 涡轮出口 → 排气管
      const tail = tube([[8, 3.6, z], [12, 2.0, z], [22, 0.5, z + sgn * 1.5], [40, -1.0, z + sgn * 2.5]], 1.6, M.exhaust, 'tailpipe', 40); L.add(tail);
      const cat = rodX(3.0, 8, M.steelDk, 'tailpipe'); cat.position.set(21, 0.7, z + sgn * 1.4); L.add(cat);
      flows.push(mkFlow(tail.userData.curve, 50, 0xff8c5a, 'exhaustOut'));
    }
  }

  /* ======================= 传动系 ======================= */
  const drive = {};
  function buildDriveline() {
    const L = layer('drive');
    drive.flywheel = new THREE.Group(); drive.flywheel.position.x = 25.6; L.add(drive.flywheel);
    drive.flywheel.add(rodX(15.5, 2.2, M.steel, 'flywheel'));
    const rg = mesh(gearGeo(16.2, 100, 1.0), M.steelDk, 'flywheel'); drive.flywheel.add(rg);
    for (let i = 0; i < 8; i++) { const h = mesh(G.cyl(1.6, 1.6, 2.4, 12), M.black, 'flywheel'); h.rotation.z = Math.PI / 2; h.position.set(0, Math.cos(i / 8 * Math.PI * 2) * 11, Math.sin(i / 8 * Math.PI * 2) * 11); drive.flywheel.add(h); }
    // 双离合：两组摩擦片
    drive.clutch = [];
    [28.2, 30.4].forEach((x, i) => { const g = new THREE.Group(); g.position.x = x; L.add(g); const d = rodX(10.5 - i * 1.5, 1.2, i ? M.copper : M.steelDk, 'clutch'); g.add(d); const s = rodX(6, 1.4, M.black, 'clutch'); g.add(s); drive.clutch.push(g); });
    const bell = rodX(16.8, 8, M.gearbox, 'clutch'); bell.position.x = 29.5; L.add(bell);
    // 变速箱壳
    const gb = mesh(G.box(30, 21, 17), M.gearbox, 'gearIn'); gb.position.set(48.5, -1, 0); L.add(gb);
    // 输入轴/输出轴各自绕自身轴线旋转：组原点放在轴线上
    drive.inShaft = new THREE.Group(); drive.inShaft.position.set(0, 4, 0); L.add(drive.inShaft);
    const inS = rodX(1.1, 30, M.steel, 'gearIn'); inS.position.x = 47; drive.inShaft.add(inS);
    drive.outShaft = new THREE.Group(); drive.outShaft.position.set(0, -3.2, 0); L.add(drive.outShaft);
    const outS = rodX(1.2, 30, M.steel, 'gearOut'); outS.position.x = 49; drive.outShaft.add(outS);
    drive.pairs = [];
    S.gears.forEach((ratio, i) => {
      const cd = 7.2, ri = cd / (1 + ratio), ro = cd * ratio / (1 + ratio); const x = 35.5 + i * 3.8;
      const gi = mesh(gearGeo(ri, Math.max(9, Math.round(ri * 4.5)), 1.6), M.gear, 'gearPair'); gi.position.set(x, 0, 0); drive.inShaft.add(gi);
      const go = mesh(gearGeo(ro, Math.max(9, Math.round(ro * 4.5)), 1.6), M.gear, 'gearPair'); go.position.set(x, 0, 0); drive.outShaft.add(go);
      drive.pairs.push({ gi, go, ratio });
    });
    // 主减速器 + 差速器（锥齿轮示意）
    const pin = mesh(G.cyl(2.4, 1.4, 3, 20), M.gear, 'diff'); pin.rotation.z = -Math.PI / 2; pin.position.set(63.5, 0, 0); drive.outShaft.add(pin);
    drive.ring = new THREE.Group(); drive.ring.position.set(66.5, -3.2, 0); L.add(drive.ring);
    const ring = mesh(gearGeo(8.5, 38, 1.8).rotateY(-Math.PI / 2), M.gear, 'diff'); drive.ring.add(ring);   // 轴向 Z
    const carrier = cylZ(4.2, 8, M.steelDk, 'diff'); drive.ring.add(carrier);
    const dh = cylZ(10.5, 6, M.gearbox, 'diff'); dh.position.set(66.5, -3.2, 0); L.add(dh);
    // 半轴 + 车轮
    drive.wheels = [];
    for (const sgn of [-1, 1]) {
      const hs = cylZ(1.3, 62, M.steel, 'halfshaft'); hs.position.set(66.5, -3.2, sgn * 36); drive.ring.attach(hs);  // 与差速器同转
      const wg = new THREE.Group(); wg.position.set(66.5, -3.2, sgn * 74); L.add(wg);
      const tire = mesh(G.tor(28.5, 6.5, 18, 60), M.rubber, 'wheel'); wg.add(tire);
      const rim = cylZ(23.5, 11, M.rim, 'wheel'); wg.add(rim);
      for (let i = 0; i < 5; i++) { const sp = mesh(G.box(5, 40, 2.2), M.steel, 'wheel'); sp.rotation.z = i / 5 * Math.PI * 2; sp.position.z = sgn * 5; wg.add(sp); }
      drive.wheels.push(wg);
    }
    // 地面
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), new THREE.MeshBasicMaterial({ color: 0x0b0f17 }));
    ground.rotation.x = -Math.PI / 2; ground.position.y = -3.2 - 35; ground.userData.noPick = true; L.add(ground);
    const grid = new THREE.GridHelper(400, 40, 0x223049, 0x1a2434); grid.position.y = ground.position.y + 0.05; L.add(grid);
  }

  /* ======================= 气流粒子 ======================= */
  function mkFlow(curve, n, color, kind, cy) {
    const geo = new THREE.BufferGeometry(); const pos = new Float32Array(n * 3);
    const t = new Float32Array(n); for (let i = 0; i < n; i++) t[i] = Math.random();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const m = new THREE.PointsMaterial({ color, size: 0.9, transparent: true, opacity: 0.9, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true });
    const pts = new THREE.Points(geo, m); pts.frustumCulled = false; pts.userData.noPick = true;
    const f = { curve, n, t, pts, kind, cy, rate: 0 }; layer('flow').add(pts); return f;
  }
  const _v = new THREE.Vector3();
  function updateFlows(dt, st) {
    for (const f of flows) {
      let rate = 0;
      const load = 0.25 + 0.75 * st.throttle;
      if (f.kind === 'in') rate = f.cy && st.cyl[cyls.indexOf(f.cy)].liftIn > 0.05 ? 2.2 * load : 0;
      else if (f.kind === 'ex') rate = f.cy && st.cyl[cyls.indexOf(f.cy)].liftEx > 0.05 ? 2.4 * load : 0;
      else if (f.kind === 'boost') rate = 0.4 + 1.2 * st.boost / S.maxBoost;
      else if (f.kind === 'air') rate = 0.5 + st.rpm / S.redline;
      else rate = 0.5 + st.rpm / S.redline;
      f.pts.visible = rate > 0;
      if (!f.pts.visible) continue;
      const arr = f.pts.geometry.attributes.position.array;
      for (let i = 0; i < f.n; i++) {
        f.t[i] = (f.t[i] + rate * dt * 0.5) % 1;
        f.curve.getPointAt(f.t[i], _v); arr[i * 3] = _v.x; arr[i * 3 + 1] = _v.y; arr[i * 3 + 2] = _v.z;
      }
      f.pts.geometry.attributes.position.needsUpdate = true;
      f.pts.material.opacity = Math.min(1, 0.35 + rate * 0.3);
    }
  }

  /* ======================= 标签 ======================= */
  function buildLabels() {
    const add = (text, pos, cls = '') => {
      const div = document.createElement('div'); div.className = 'lbl ' + cls; div.textContent = text;
      const o = new THREE.CSS2DObject(div); o.position.copy(pos); layer('labels').add(o); labels.push(o);
    };
    add('平面曲轴', new THREE.Vector3(-14, -6, 8));
    add('进气稳压腔', new THREE.Vector3(0, DECK + 12, 0));
    add('涡轮增压器 (左)', new THREE.Vector3(2, -5, -22)); add('涡轮增压器 (右)', new THREE.Vector3(2, -5, 22));
    add('中冷器', new THREE.Vector3(12, 22.5, -30)); add('中冷器', new THREE.Vector3(12, 22.5, 30));
    add('飞轮', new THREE.Vector3(25.6, 18, 0)); add('双离合', new THREE.Vector3(30, -20, 0));
    add('7 速双离合变速箱', new THREE.Vector3(48, 12, 0)); add('差速器', new THREE.Vector3(66.5, -16, 0));
    add('后轮', new THREE.Vector3(66.5, 30, -74)); add('后轮', new THREE.Vector3(66.5, 30, 74));
    for (const cy of cyls) add('#' + cy.c.n, toWorld(cy.b, cy.x, DECK + HEAD_H + 4.2, 0), 'num');
  }

  /* ======================= 逐帧更新 ======================= */
  const Y = new THREE.Vector3(0, 1, 0), _q = new THREE.Quaternion(), _d = new THREE.Vector3(), _pin = new THREE.Vector3(), _pp = new THREE.Vector3();
  function update(dt, st) {
    const crankRad = st.crank * D2R;
    crankG.rotation.x = -S.bankAngle / 2 * D2R + crankRad;
    for (const cm of cams) cm.g.rotation.x = crankRad / 2;
    for (let i = 0; i < cyls.length; i++) {
      const cy = cyls[i], cs = st.cyl[i];
      const d = window.PHYS.pistonDist(cs.cyc);
      cy.pg.position.set(cy.x, d, 0);
      // 连杆：曲柄销世界坐标 → 活塞销世界坐标
      const p = S.pinPhase[cy.c.journal] * D2R;
      _pin.set(journalX(cy.c.journal) + BANK_X_OFF[cy.b], Math.cos(p) * S.r, Math.sin(p) * S.r).applyAxisAngle(new THREE.Vector3(1, 0, 0), crankG.rotation.x);
      _pp.copy(toWorld(cy.b, cy.x, d, 0));
      _d.subVectors(_pp, _pin).normalize();
      cy.rg.position.copy(_pin); cy.rg.quaternion.setFromUnitVectors(Y, _d);
      // 气体柱
      const top = d + S.pistonCompH, h = Math.max(0.05, DECK - top);
      cy.gas.position.set(cy.x, top + h / 2, 0); cy.gas.scale.set(1, h, 1);
      const col = [0xff8a2a, 0x9aa3ad, 0x4d9dff, 0xd8e6ff][cs.stroke];
      cy.gas.material.color.setHex(col);
      cy.gas.material.opacity = 0.08 + 0.22 * Math.min(1, (cs.p - 1) / 40);
      // 火焰
      const fl = cy.flame; const burn = cs.burn * (1 - Math.min(1, Math.max(0, (cs.cyc - 40) / 100)));
      fl.material.opacity = burn * 0.9; fl.position.set(cy.x, top + Math.min(h, 3) * 0.5, 0);
      const fr = 0.6 + burn * 3.6; fl.scale.set(fr, Math.max(0.4, Math.min(h * 0.6, fr * 0.8)), fr);
      // 点火闪光：spark 前后 8°
      const ds = Math.min(Math.abs(cs.cyc - S.spark), 720 - Math.abs(cs.cyc - S.spark));
      cy.spark.material.opacity = ds < 8 ? (1 - ds / 8) : 0;
      // 喷油
      const injOn = cs.cyc > S.injection.start && cs.cyc < S.injection.end;
      cy.spray.visible = injOn; if (injOn) cy.spray.material.opacity = 0.35 + 0.3 * Math.random();
      // 气门
      for (const v of cy.valves) v.g.position.y = DECK + 0.15 - (v.t === 'in' ? cs.liftIn : cs.liftEx);
    }
    // 涡轮
    const tRad = st.turboRPM / 60 * 2 * Math.PI * dt * st.timeScale * st.sim * 8;   // 视觉放慢
    for (const t of turbos) t.shaftG.rotation.x += tRad;
    if (groups.throttlePlate) groups.throttlePlate.rotation.x = st.throttle * Math.PI / 2 * 0.95;
    // 传动
    drive.flywheel.rotation.x = crankRad; drive.clutch.forEach(c => c.rotation.x = crankRad);
    drive.inShaft.rotation.x = crankRad;
    const ratio = S.gears[st.gear - 1];
    const outRad = st.crankAbs * D2R / ratio; drive.outShaft.rotation.x = -outRad;
    drive.ring.rotation.z = outRad / S.finalDrive;
    drive.wheels.forEach(w => w.rotation.z = outRad / S.finalDrive);
    drive.pairs.forEach((p, i) => { const on = i === st.gear - 1; p.gi.material = on ? M.gearOn : M.gear; p.go.material = on ? M.gearOn : M.gear; });
    updateFlows(dt, st);
  }

  function setOpacity(v) {
    M.alu.opacity = 0.06 + v * 0.9; M.aluHead.opacity = 0.06 + v * 0.9; M.gearbox.opacity = 0.05 + v * 0.7; M.housing.opacity = 0.08 + v * 0.8;
    const met = 0.25 + v * 0.5; M.alu.metalness = M.aluHead.metalness = M.housing.metalness = M.gearbox.metalness = met;
    M.plenum.opacity = 0.3 + v * 0.65; M.cover.opacity = 0.35 + v * 0.65; M.intake.opacity = 0.35 + v * 0.6; M.exhaust.opacity = 0.35 + v * 0.6;
    const solid = v > 0.7; for (const m of [M.alu, M.aluHead, M.gearbox, M.housing]) m.depthWrite = solid;
  }

  function build() {
    buildBlock(); buildCrank(); buildPistons(); buildHeads(); buildIntake(); buildExhaust(); buildDriveline(); buildLabels();
    return root;
  }
  return { build, update, setOpacity, root, groups, pickables, cyls, drive, labels, M, DECK, toWorld };
})();
