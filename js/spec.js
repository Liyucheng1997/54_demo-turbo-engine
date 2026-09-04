/* ============================================================
   规格参数：以 Ferrari F154 CB（488 GTB / F8 Tributo）为原型
   3.9 L 90° V8 · 平面曲轴 · 双 IHI 涡轮 · DOHC 32V · 缸内直喷
   几何单位：1 = 1 cm（几何尺寸按真实值/10 建模）
   ============================================================ */
window.SPEC = (function () {
  const bore = 8.65;       // 缸径 86.5 mm
  const stroke = 8.30;     // 行程 83 mm
  const r = stroke / 2;    // 曲柄半径
  const rod = 14.4;        // 连杆长度（约 144 mm，估计值）
  const boreSpacing = 10.4;// 缸心距 104 mm
  const bankAngle = 90;    // V 夹角
  const CR = 9.4;          // 压缩比 9.4:1
  const A = Math.PI / 4 * bore * bore;                 // 活塞面积 cm²
  const Vd = A * stroke;                               // 单缸排量 cc
  const Vc = Vd / (CR - 1);                            // 余隙容积 cc
  return {
    name: 'Ferrari F154 CB · 3.9 L V8 Twin-Turbo',
    bore, stroke, r, rod, boreSpacing, bankAngle, CR, A, Vd, Vc,
    displacement: Vd * 8,                              // ≈ 3902 cc
    lambda: r / rod,                                   // 曲柄连杆比
    idle: 1000, redline: 8000,
    maxPowerCV: 720, maxPowerRPM: 8000,                // F8: 720 cv @ 8000
    maxTorque: 770, maxTorqueRPM: 3250,                // 770 Nm @ 3250
    maxBoost: 1.5,                                     // 表压 bar（近似）
    pistonCompH: 3.0,                                  // 活塞压缩高度（销中心到顶）cm
    rodWidth: 2.2,                                     // 连杆大端宽度
    // 平面曲轴：4 个连杆轴颈的相位 0/180/180/0
    pinPhase: [0, 180, 180, 0],
    // 气缸编号：1-4 左列（前→后），5-8 右列；同轴颈配对 (1,5)(2,6)(3,7)(4,8)
    cylinders: [
      { n: 1, bank: 0, journal: 0 }, { n: 2, bank: 0, journal: 1 },
      { n: 3, bank: 0, journal: 2 }, { n: 4, bank: 0, journal: 3 },
      { n: 5, bank: 1, journal: 0 }, { n: 6, bank: 1, journal: 1 },
      { n: 7, bank: 1, journal: 2 }, { n: 8, bank: 1, journal: 3 },
    ],
    // 点火顺序（Ferrari 360 / F430 / 458 / 488 平面曲轴 V8 通用）每 90° 一缸
    firingOrder: [1, 8, 3, 6, 4, 5, 2, 7],
    // 配气相位（相对做功上止点 0°，单位：曲轴角）
    valve: {
      intake:  { open: 350, close: 585, lift: 1.05 },  // IVO 10° BTDC · IVC 45° ABDC
      exhaust: { open: 125, close: 372, lift: 0.95 },  // EVO 55° BBDC · EVC 12° ATDC
    },
    spark: 705,          // 点火提前 15° BTDC（满负荷、增压工况下的典型值）
    burnDuration: 55,    // 燃烧持续角
    injection: { start: 380, end: 470 },  // 直喷：进气冲程中喷射
    // 传动系（7 速双离合，比值为近似值）
    gears: [3.08, 2.19, 1.63, 1.29, 1.03, 0.84, 0.69],
    finalDrive: 4.44,
    tireDiameter: 0.69,  // m（305/30 R20）
    // 外特性扭矩曲线（Nm）——按公开数据插值
    torqueCurve: [[1000, 320], [1500, 430], [2000, 560], [2500, 700], [3250, 770], [4500, 770], [5500, 740], [6500, 700], [7500, 650], [8000, 620]],
  };
})();

/* 零件说明（悬停 / 点击显示） */
window.PARTS = {
  block:     { name: '缸体 (Cylinder Block)', desc: '铝合金压铸，90° V 型布置两列各 4 缸。承载曲轴主轴承、缸套和冷却水套，是所有零件的骨架。' },
  liner:     { name: '缸套 / 气缸', desc: '缸径 86.5 mm，活塞在其中往复。内壁经珩磨形成储油网纹，减少活塞环磨损。' },
  piston:    { name: '活塞 (Piston)', desc: '锻铝活塞，行程 83 mm。承受燃烧压力（峰值 > 100 bar），把气体压力变成向下的推力，经活塞销传给连杆。' },
  rod:       { name: '连杆 (Connecting Rod)', desc: '钛合金锻件，小端连活塞销、大端抱曲柄销。把活塞的直线往复运动转换成曲轴的旋转运动。' },
  crank:     { name: '平面曲轴 (Flat-plane Crankshaft)', desc: '4 个曲柄销相位 0°/180°/180°/0°，像两根直列四缸的曲轴。每 90° 就有一缸做功、左右列交替，进排气脉冲均匀，可转到 8000 rpm。代价是二阶振动大，法拉利以轻量化和刚性缸体来化解。' },
  journal:   { name: '主轴颈 (Main Journal)', desc: '5 个主轴颈支撑在缸体主轴承座上，曲轴绕这条轴线旋转。' },
  crankpin:  { name: '曲柄销 (Crankpin)', desc: '每个曲柄销同时被左右列各一根连杆抱住（1&5、2&6、3&7、4&8），因此两列气缸沿曲轴方向错开一个连杆宽度。' },
  counterweight: { name: '平衡块 (Counterweight)', desc: '平衡曲柄销与连杆大端的旋转惯性力。平面曲轴的平衡块比十字曲轴轻很多，转动惯量小，响应快。' },
  head:      { name: '缸盖 (Cylinder Head)', desc: '铝合金缸盖，内含屋脊形燃烧室、4 气门/缸、双顶置凸轮轴与直喷喷油器。' },
  camIn:     { name: '进气凸轮轴 (Intake Camshaft)', desc: '由曲轴经正时链驱动，转速为曲轴的一半。凸轮桃尖顶开进气门；带可变气门正时（VVT）可提前或延后开启时刻。' },
  camEx:     { name: '排气凸轮轴 (Exhaust Camshaft)', desc: '转速同为曲轴一半。排气门在做功冲程尚未结束（BBDC 55°）就提前开启，利用剩余压力"泄压"驱动涡轮。' },
  valveIn:   { name: '进气门 (Intake Valve)', desc: '每缸 2 个，位于 V 型内侧。开启时增压后的新鲜空气从进气歧管涌入气缸。' },
  valveEx:   { name: '排气门 (Exhaust Valve)', desc: '每缸 2 个，位于 V 型外侧，通向排气歧管与涡轮。承受高温废气，常用钠冷空心气门。' },
  spring:    { name: '气门弹簧', desc: '把气门压回座圈保持密封；凸轮离开后依靠弹簧关闭气门。' },
  plug:      { name: '火花塞 (Spark Plug)', desc: '位于燃烧室正中，在压缩上止点前约 15° 点火。火焰核心以 20~40 m/s 传播，把混合气在约 50° 曲轴角内烧完。' },
  injector:  { name: '缸内直喷喷油器 (GDI Injector)', desc: '200 bar 高压直接把汽油喷入缸内，雾化冷却混合气、抑制爆震，允许增压发动机使用 9.4:1 的较高压缩比。' },
  chamber:   { name: '燃烧室 (Combustion Chamber)', desc: '余隙容积约 58 cc，压缩比 9.4:1。这里发生化学能 → 热能 → 压力能的转换。' },
  timing:    { name: '正时链 / 链轮', desc: '曲轴链轮 → 凸轮轴链轮，传动比 2:1，保证气门与活塞的配合时刻精确。' },
  plenum:    { name: '进气歧管 / 稳压腔 (Intake Plenum)', desc: '位于 V 型中央。中冷后的压缩空气在此稳压，再经 8 根等长进气道分配到各缸。' },
  runner:    { name: '进气道 (Intake Runner)', desc: '等长设计利用气柱惯性与压力波在进气门关闭前多"塞"进一点空气（惯性增压）。' },
  throttle:  { name: '电子节气门 (Throttle Body)', desc: '控制进入稳压腔的空气量。你拖动油门滑块就是在改变它的开度。' },
  intercooler: { name: '中冷器 (Intercooler)', desc: '空-空中冷。压缩后空气温度可达 150 °C，冷却后密度更高、更多氧气进缸，也降低爆震倾向。' },
  exManifold:{ name: '排气歧管 (Exhaust Manifold)', desc: '每列 4 根等长排气管汇入涡轮壳。高温高压脉冲废气（~900 °C）在此奔向涡轮叶轮。' },
  turbine:   { name: '涡轮 (Turbine)', desc: '废气冲击叶轮膨胀做功，转速可达 150,000 rpm 以上。回收本会白白排掉的废气能量。' },
  compressor:{ name: '压气机 (Compressor)', desc: '与涡轮同轴，离心叶轮把新鲜空气压缩到约 1.5 bar 表压，再送往中冷器。' },
  turboShaft:{ name: '涡轮轴 / 中心壳', desc: '连接涡轮与压气机的轴，滚珠轴承 + 机油冷却润滑，是涡轮迟滞（惯量）的主要来源。' },
  tailpipe:  { name: '涡轮出口 / 排气管', desc: '做完功的废气经三元催化器排出。' },
  wastegate: { name: '废气旁通阀 (Wastegate)', desc: '增压达到目标时打开，让部分废气绕过涡轮，防止超压。' },
  flywheel:  { name: '飞轮 (Flywheel)', desc: '曲轴末端的惯性盘，平滑 8 缸依次做功产生的扭矩脉动，并作为离合器的摩擦面。' },
  clutch:    { name: '双离合器 (Dual Clutch)', desc: '两组离合器分别接奇数挡和偶数挡，换挡时一个断开、另一个同时接合，动力不中断。' },
  gearIn:    { name: '变速箱输入轴', desc: '来自离合器的转速 = 发动机转速。' },
  gearPair:  { name: '齿轮副 (Gear Pair)', desc: '改变转速与扭矩的比值：低挡大齿比 → 低转速大扭矩，高挡小齿比 → 高车速。' },
  gearOut:   { name: '变速箱输出轴', desc: '转速 = 发动机转速 ÷ 挡位齿比。' },
  diff:      { name: '差速器 (Differential)', desc: '主减速器锥齿轮把动力转 90° 分给左右半轴，并允许两侧车轮转速不同。E-Diff 电控限滑。' },
  halfshaft: { name: '半轴 (Half Shaft)', desc: '把差速器的输出传给车轮。' },
  wheel:     { name: '后轮 (Rear Wheel)', desc: '305/30 R20，直径约 0.69 m。轮胎与地面之间的摩擦力最终把扭矩变成推动整车的驱动力。' },
};
