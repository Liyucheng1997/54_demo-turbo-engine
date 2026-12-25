/* ============================================================
   物理模型：曲柄连杆运动学 · 简化缸压模型 · 扭矩 · 发动机动态
   角度单位：度（内部换算）。cycle 角：0 = 该缸做功上止点，范围 [0,720)
   ============================================================ */
window.PHYS = (function () {
  const S = window.SPEC;
  const D2R = Math.PI / 180;
  const mod = (a, m) => ((a % m) + m) % m;
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const smooth = t => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };

  /* ---------- 运动学 ---------- */
  // 活塞销到曲轴中心距离（沿气缸轴线），phi = 曲柄相对该缸轴线的角度（度）
  function pistonDist(phi) {
    const a = phi * D2R, r = S.r, l = S.rod;
    return r * Math.cos(a) + Math.sqrt(l * l - r * r * Math.sin(a) * Math.sin(a));
  }
  const distTDC = S.r + S.rod;
  // 气缸瞬时容积 cc
  function volume(phi) { return S.Vc + S.A * (distTDC - pistonDist(phi)); }
  // 扭矩传递系数：T = F * r * f(phi)
  function torqueFactor(phi) {
    const a = phi * D2R, lam = S.lambda, s = Math.sin(a), c = Math.cos(a);
    return Math.sin(a) + lam * s * c / Math.sqrt(1 - lam * lam * s * s);
  }

  /* ---------- 配气 ---------- */
  function liftProfile(cyc, ev) {
    const c = mod(cyc, 720);
    let t;
    if (ev.open < ev.close) {
      if (c < ev.open || c > ev.close) return 0;
      t = (c - ev.open) / (ev.close - ev.open);
    } else {
      // 跨 720
      const d = (ev.close + 720 - ev.open);
      const x = c >= ev.open ? c - ev.open : c + 720 - ev.open;
      if (x > d) return 0; t = x / d;
    }
    return ev.lift * 0.5 * (1 - Math.cos(2 * Math.PI * t));
  }
  const intakeLift = cyc => liftProfile(cyc, S.valve.intake);
  const exhaustLift = cyc => liftProfile(cyc, S.valve.exhaust);

  /* ---------- 燃烧（Wiebe 函数） ---------- */
  function burnFraction(cyc) {
    // 燃烧从 spark 开始，持续 burnDuration
    let x = mod(cyc - S.spark, 720);
    if (x > S.burnDuration) return x < 360 ? 1 : 0;   // 燃烧完成后直到排气门开都视作 1
    return 1 - Math.exp(-5 * Math.pow(x / S.burnDuration, 3));
  }

  /* ---------- 缸压（bar 绝对压力） ----------
     pm: 进气歧管压力(abs)，pex: 排气背压(abs)，Q: 燃烧放热强度（标定） */
  const IVC = S.valve.intake.close, EVO = S.valve.exhaust.open, SPK = S.spark;
  function pressure(cyc, pm, pex, Q) {
    const c = mod(cyc, 720);
    const V = volume(c);
    const Vivc = volume(IVC);
    const pMot = pm * Math.pow(Vivc / V, 1.32);       // 压缩/膨胀多变过程
    if (c >= IVC || c < EVO) {
      // 压缩 → 燃烧 → 膨胀（闭阀期）
      const xb = burnFraction(c);
      const heat = xb * Q * pm / V * 1000;               // Δp ∝ 放热量 / 容积
      let p = pMot + heat;
      if (c < EVO && c > EVO - 1) p = p;               // no-op, 保持结构清晰
      return p;
    }
    if (c < EVO + 35) {
      // 排气门开启：泄压（blowdown）
      const pEnd = pMot + burnFraction(EVO) * Q * pm / volume(EVO) * 1000;
      return lerp(pEnd, pex, smooth((c - EVO) / 35));
    }
    if (c < 350) return pex + 0.05 * Math.sin((c - 160) / 190 * Math.PI);   // 排气
    if (c < 380) return lerp(pex, pm, smooth((c - 350) / 30));            // 气门重叠
    return pm - 0.03 * Math.sin((c - 380) / 205 * Math.PI);                // 进气
  }

  /* 单缸对曲轴的瞬时扭矩 Nm（p bar, A cm², r cm）
     F = (p - 1) * 1e5 Pa * A*1e-4 m² ; T = F * r*1e-2 * f(phi) */
  function cylTorque(cyc, p) {
    const F = (p - 1) * 10 * S.A;          // N
    return F * S.r * 0.01 * torqueFactor(cyc);
  }

  /* 外特性目标扭矩 */
  function targetTorque(rpm) {
    const c = S.torqueCurve;
    if (rpm <= c[0][0]) return c[0][1];
    for (let i = 1; i < c.length; i++) {
      if (rpm <= c[i][0]) { const t = (rpm - c[i - 1][0]) / (c[i][0] - c[i - 1][0]); return lerp(c[i - 1][1], c[i][1], t); }
    }
    return c[c.length - 1][1];
  }

  /* ---------- 发动机状态 ---------- */
  const cylState = S.cylinders.map((c, i) => ({
    n: c.n, bank: c.bank, journal: c.journal,
    fireAngle: S.firingOrder.indexOf(c.n) * 90,   // 该缸做功上止点对应的曲轴角（0..630）
    cyc: 0, p: 1, V: 0, torque: 0, stroke: 0, liftIn: 0, liftEx: 0, burn: 0,
  }));

  const state = {
    crank: 0,            // 曲轴角 0..720（用于所有缸循环判断）
    crankAbs: 0,         // 累计角度（用于旋转显示）
    rpm: S.idle, throttle: 0.15, boost: 0, turboRPM: 0,
    pm: 1, pex: 1.1, Q: 1,
    torque: 0, torqueMean: 0, power: 0,
    gear: 3, speed: 0, wheelRPM: 0,
    running: true, timeScale: 1 / 400, sim: 1,
    cyl: cylState, torqueHist: new Float32Array(720), histIdx: 0,
    calScale: 1,
  };

  // 标定：使模型平均指示扭矩 ≈ 目标扭矩 × 1.12（12% 机械+泵气损失）
  function calibrate() {
    let sum = 0;
    for (let a = 0; a < 720; a += 2) sum += cylTorque(a, pressure(a, state.pm, state.pex, 1));
    const meanPerCyl = sum / 360;
    const target = targetTorque(state.rpm) * (0.15 + 0.85 * state.throttle) * 1.12;
    state.Q = clamp(target / 8 / Math.max(meanPerCyl, 1e-3), 0.05, 40);
  }

  function frictionTorque(rpm) { return 25 + 0.007 * rpm + 8e-7 * rpm * rpm; }

  function update(dt) {
    dt = Math.min(dt, 0.05);
    // --- 转速动态（自由加速模型 + 惯性） ---
    const rpmTarget = lerp(S.idle, S.redline, Math.pow(state.throttle, 0.85));
    const tau = state.rpm < rpmTarget ? 0.9 : 1.4;
    state.rpm += (rpmTarget - state.rpm) * (1 - Math.exp(-dt / tau));
    // --- 涡轮迟滞：增压滞后于油门与转速 ---
    const boostTarget = S.maxBoost * state.throttle * smooth((state.rpm - 1400) / 2200);
    const tauT = boostTarget > state.boost ? 1.1 : 0.5;
    state.boost += (boostTarget - state.boost) * (1 - Math.exp(-dt / tauT));
    state.turboRPM = 20000 + 130000 * Math.sqrt(state.boost / S.maxBoost) * (0.6 + 0.4 * state.rpm / S.redline);
    state.pm = lerp(0.45, 1.0, state.throttle) + state.boost;
    state.pex = 1.15 + 0.7 * state.boost;
    calibrate();

    // --- 曲轴转动 ---
    if (state.running) {
      const dAng = state.rpm / 60 * 360 * dt * state.timeScale * state.sim;
      state.crank = mod(state.crank + dAng, 720);
      state.crankAbs += dAng;
    }
    // --- 各缸 ---
    let T = 0;
    for (const c of state.cyl) {
      c.cyc = mod(state.crank - c.fireAngle, 720);
      c.p = pressure(c.cyc, state.pm, state.pex, state.Q);
      c.V = volume(c.cyc);
      c.torque = cylTorque(c.cyc, c.p);
      c.stroke = Math.floor(c.cyc / 180);          // 0 做功 1 排气 2 进气 3 压缩
      c.liftIn = intakeLift(c.cyc); c.liftEx = exhaustLift(c.cyc);
      c.burn = (c.cyc >= SPK || c.cyc < EVO) ? burnFraction(c.cyc) : 0;
      T += c.torque;
    }
    state.torque = T - frictionTorque(state.rpm);
    state.torqueMean = targetTorque(state.rpm) * (0.15 + 0.85 * state.throttle);
    state.power = state.torqueMean * state.rpm * 2 * Math.PI / 60 / 1000; // kW
    // 扭矩历史（按曲轴角记录）
    // 一帧可能跨过多度：把中间的角度线性补齐，曲线才连续
    const idx = Math.floor(state.crank) % 720, gap = mod(idx - state.histIdx, 720), t0 = state.torqueHist[state.histIdx];
    if (gap > 0 && gap < 60) for (let k = 1; k < gap; k++) state.torqueHist[(state.histIdx + k) % 720] = lerp(t0, state.torque, k / gap);
    state.torqueHist[idx] = state.torque; state.histIdx = idx;
    // --- 传动 ---
    const ratio = S.gears[state.gear - 1] * S.finalDrive;
    state.wheelRPM = state.rpm / ratio;
    state.speed = state.wheelRPM * Math.PI * S.tireDiameter * 60 / 1000;  // km/h
  }

  // 生成 p-V 图数据（当前工况）
  function pvCurve(n = 240) {
    const out = [];
    for (let i = 0; i <= n; i++) { const a = i / n * 720; out.push([volume(a), pressure(a, state.pm, state.pex, state.Q)]); }
    return out;
  }

  return { state, update, pistonDist, volume, pressure, intakeLift, exhaustLift, burnFraction, pvCurve, targetTorque, mod, clamp, lerp, smooth, D2R };
})();
