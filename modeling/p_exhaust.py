from common import *
TX, TY, TZ = TURBO
EP = b2w(0, 25.2, 7.85)[1:]; ED = np.array([0, -C45, C45])
MX_X = [c + OFF for c in CX]; MX_L = [c - OFF for c in CX]; COL = (TX + 3.6, TY - 9.3, TZ - 6.35)     # 涡轮进气法兰
def man_paths(xs=MX_X):
    out = []
    for i, x_ in enumerate(xs):
        a = np.array([x_, EP[0], EP[1]]); b = a + ED * 2.4; s = 1 if x_ < COL[0] else -1
        c = np.array([x_ + s * 2.6, 8.3 + .3 * i, 29.6]); e = np.array([COL[0] - s * (6.5 - 1.2 * i if s > 0 else 2.2), 10.6 + .5 * i, 33.4]) if abs(x_ - COL[0]) > 9 else np.array([x_ * .55 + COL[0] * .45, 10.6, 33.2])
        out.append([a, b, c, e, np.array([COL[0] - s * .8, 15.2, 34.6]), np.array([COL[0], COL[1] - .8, COL[2]])])
    return out
def man_f(p, cut=False, xs=MX_X):
    x, y, z = p.unbind(-1); d = None
    for P in man_paths(xs): t = tube(p, P, [1.95, 1.95, 2.0, 2.05, 2.2, 2.35], 6); d = t if d is None else su(1.0, d, t)
    solid = d; q = toB(p); dx = q[..., 0]
    for x_ in xs:
        f = ext(U(circ(dx, q[..., 1], x_, 25.2, 2.5), seg2(dx, q[..., 1], (x_ - 3.1, 26.9), (x_ + 3.1, 23.5), .95)), q[..., 2] - 8.35, .5, .12); d = su(.45, d, f)
    d = su(.5, d, ext(rect(x, z, COL[0], COL[2], 3.7, 3.3, .8), y - (COL[1] - .6), .6, .15))
    d = S(d, solid + .35); 
    if cut: d = I(d, -I(cutter(p)))
    return d
def man_tag(c, n):
    m = np.zeros(len(c), np.int32); o = (c[:, 2] - c[:, 1]) * C45; m[np.abs(o - 7.85) < .04] = 1; m[(np.abs(c[:, 1] - COL[1]) < .04) & (n[:, 1] > .97)] = 1; return m
from p_block import cut_tag
MB = ((-19, 4.5, 21), (22.5, COL[1] + .3, 41))
@part('manifold', mats=['heat', 'mach', 'cut'])
def _(): return bake('manifold', man_f, *MB, .06, 60000, man_tag)
@part('manifold_cut', mats=['heat', 'mach', 'cut'])
def _(): return bake('manifold_cut', lambda p: man_f(p, True), *MB, .06, 60000, cut_tag(man_f, man_tag, cutter, 2))
@part('manifold_l', mats=['heat', 'mach', 'cut'])
def _(): return bake('manifold_l', lambda p: man_f(p, xs=MX_L), (-21, *MB[0][1:]), MB[1], .06, 60000, man_tag)
place('manifold', 'exhaust', 'exManifold', mode='full'); place('manifold_cut', 'exhaust', 'exManifold', mode='cut'); place('manifold_l', 'exhaust', 'exManifold', mir='z')
for x_ in CX: bank_bolts('N8', [(x_ + s * 3.1, 25.2 - s * 1.7, 8.85) for s in (1, -1)], (0, 0, 1), sides=(1,))
for x_ in MX_L: bolts(BOLTS, 'N8', [(x_ + s * 3.1, *(np.array(b2w(0, 25.2 - s * 1.7, 8.85)[1:]) * [1, -1])) for s in (1, -1)], (0, -C45, -C45))
EXTRA['exPaths'] = [[[[round(float(v), 3) for v in q] for q in P] for P in man_paths(xs)] for xs in (MX_L, MX_X)]; EXTRA['turbo'] = list(TURBO)

# ---------- 涡轮增压器（局部：轴 x，压气机 -x，原点 = TURBO） ----------
XC, XT = -4.6, 4.0
def scroll(p, xc, rin, r0, r1, start, sgn, g=0., flat=1.0):
    x, y, z = p.unbind(-1); a = torch.rad2deg(torch.atan2(z, y)); t = ((sgn * (a - start)) % 360) / 360; rt = r0 + (r1 - r0) * t; R = rin + rt * .92; r = torch.hypot(y, z)
    return (torch.hypot(r - R, (x - xc) / flat) - rt + g) * .93
def comp_f(p, cut=False):
    x, y, z = p.unbind(-1); r = torch.hypot(y, z)
    def flow(g): return su(.6, scroll(p, XC, 4.0, .75, 2.25, 90, 1, g), tube(p, [(XC, 1.7, 5.75), (XC, 0, 6.07), (XC, -4, 6.1), (XC - .2, -8.6, 5.4), (XC - .4, -11.8, 4.4)], [2.2 - g, 2.25 - g, 2.3 - g, 2.35 - g, 2.4 - g], 6))
    d = su(.7, flow(0), ext(r - 5.4, x - (XC + 1.0), 1.6, .4)); d = su(1.4, d, lathe(p, (0, 0, 0), 'x', [(XC - 5.6, 0), (XC - 5.6, 4.3), (XC - 3.4, 4.45), (XC - 1.2, 5.2), (XC, 5.2), (XC, 0)], .1))
    # 进口六角法兰 + 凸台
    hx = polar(p, 3, 'x', 30); d = su(.5, d, ext(torch.maximum(r - 5.6, 0 * r - 1) , x - (XC - 5.0), .55, .15) if False else ext(su(.8, r - 4.55, circ(hx[..., 1], hx[..., 2], 5.3, 0, .9)), x - (XC - 5.05), .55, .12))
    p8 = polar(p, 8, 'x', 10); d = su(.4, d, cyl(p8, (XC + 2.0, 6.55, 0), 'x', .8, .75, .12))
    # 背板散射筋（轮毂侧）
    d = su(.4, d, ext(r - 6.2, x - (XC + 2.75), .3, .1)); pr = polar(p, 24, 'x'); d = su(.18, d, box(pr, (XC + 3.1, 4.4, 0), (.28, 1.6, .1), .05))
    fl = ext(U(circ(y * 0 + x, z, XC - .4, 4.35, 2.9), seg2(x, z, (XC - .4 - 3.0, 4.35 - 1.0), (XC - .4 + 3.0, 4.35 + 1.0), .95)), y + 11.7, .45, .12); d = su(.35, d, fl)
    d = su(.4, d, box(p, (XC - .5, 4.6, -4.4), (1.6, .2, .9), .1))
    d = S(d, flow(.32)); 
    d = S(d, lathe(p, (0, 0, 0), 'x', [(XC - 6, 0), (XC - 6, 3.55), (XC - 5.2, 3.4), (XC - 3.2, 2.72), (XC - 2.0, 2.72), (XC - 1.0, 3.1), (XC - .4, 4.2), (XC + .45, 4.3), (XC + .45, 5.0), (XC + 1.2, 5.0), (XC + 1.2, 0)]))
    d = S(d, r - .9); d = S(d, tube(p, [(XC - .4, -11, 4.35), (XC - .5, -13.5, 4.1)], 2.08, 2))
    if cut: d = I(d, -tcut(p))
    return d
def tcut(p): x, y, z = p.unbind(-1); return I(-z + .0, -(y + 1.0) )
def comp_tag(c, n):
    return plane_tag([('x', XC - 5.6), ('y', -12.15), ('x', XC + 1.25)])(c, n)
CMB = ((-10.8, -12.6, -8), (0, 8.5, 9.4))
@part('compressor', mats=['cast', 'mach', 'cut'])
def _(): return bake('compressor', comp_f, *CMB, .045, 60000, comp_tag)
@part('compressor_cut', mats=['cast', 'mach', 'cut'])
def _(): return bake('compressor_cut', lambda p: comp_f(p, True), *CMB, .045, 60000, cut_tag(comp_f, comp_tag, tcut, 2))
def turb_f(p, cut=False):
    x, y, z = p.unbind(-1); r = torch.hypot(y, z)
    def flow(g): return su(.5, scroll(p, XT, 3.6, .7, 2.35, 270, -1, g, 1.12), tube(p, [(XT - .3, .4, -5.76), (XT - .35, -4, -6.0), (XT - .4, -9.2, -6.35)], [2.35 - g, 2.4 - g, 2.5 - g], 5))
    d = su(1.0, flow(0), ext(r - 4.7, x - XT, 1.9, .4)); d = su(1.2, d, lathe(p, (0, 0, 0), 'x', [(XT, 0), (XT, 4.6), (XT + 3, 4.4), (XT + 6.6, 4.4), (XT + 6.6, 0)], .15)); d = su(.3, d, lathe(p, (0, 0, 0), 'x', [(XT + 6.0, 0), (XT + 6.0, 4.5), (XT + 6.35, 5.1), (XT + 7.0, 5.1), (XT + 7.0, 0)], 0))
    d = su(.4, d, ext(rect(x, z, XT - .4, -6.35, 3.7, 3.3, .8), y + 8.75, .5, .15))
    # 旁通阀壳体鼓包 + 筋 + 隔热罩柱
    d = su(1.4, d, cap(p, (XT + 3.4, -2.2, 4.0), (XT + 4.8, 2.2, 4.6), 1.9)); d = su(.4, d, cylab(p, (XT + 4.2, .2, 5.4), (XT + 4.2, .2, 7.3), 1.0, .12))
    for a in (20, 140, 200): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); d = su(.5, d, cylab(p, (XT + 2.2, 4.0 * c, 4.0 * s), (XT + 2.2, 6.2 * c, 6.2 * s), .6, .1))
    d = su(.4, d, box(rot(p, 'x', 35), (XT + 3.6, 4.6, 0), (2.4, .5, .16), .08), box(rot(p, 'x', -50), (XT + 3.6, 4.6, 0), (2.4, .5, .16), .08))
    d = S(d, flow(.42)); d = S(d, lathe(p, (0, 0, 0), 'x', [(XT - 2, 0), (XT - 2, 3.9), (XT - .5, 4.0), (XT + .5, 4.0), (XT + .7, 3.0), (XT + 2.4, 2.75), (XT + 3.4, 3.7), (XT + 7.2, 4.0), (XT + 7.2, 0)]))
    d = S(d, I(cap(p, (XT + 3.6, -1.2, 3.6), (XT + 4.6, 1.2, 4.2), 1.35), 2.6 - z))
    if cut: d = I(d, -tcut(p))
    return d
turb_tag = plane_tag([('x', XT + 6.95), ('x', XT + 7.0), ('y', -9.25)])
TBB = ((1.6, -9.8, -10.2), (11.4, 7.6, 8.2))
@part('turbine', mats=['iron', 'mach', 'cut'])
def _(): return bake('turbine', turb_f, *TBB, .045, 60000, turb_tag)
@part('turbine_cut', mats=['iron', 'mach', 'cut'])
def _(): return bake('turbine_cut', lambda p: turb_f(p, True), *TBB, .045, 60000, cut_tag(turb_f, turb_tag, tcut, 2))
@part('chra', mats=['cast', 'steel', 'zinc', 'gold'])
def _():
    def f(p):
        x, y, z = p.unbind(-1); r = torch.hypot(y, z); d = lathe(p, (0, 0, 0), 'x', [(-1.9, 0), (-1.9, 4.6), (-1.3, 4.6), (-.9, 2.7), (.7, 2.6), (1.3, 3.9), (1.9, 3.9), (1.9, 0)], .1)
        d = su(.5, d, cylab(p, (-.1, 1, 0), (-.1, 3.7, 0), 1.25, .15), cylab(p, (-.1, -1, 0), (-.1, -3.8, 0), 1.35, .15), cylab(p, (-.1, 0, 1), (-.1, .5, 3.7), .95, .1)); return S(d, r - .62)
    a = bake('chra', f, (-2, -4, -4.7), (2, 4.7, 4.7), .045, 12000)
    vb = revolve([(1.45, 4.9), (1.45, 5.35), (1.7, 5.5), (2.5, 5.5), (2.75, 5.35), (2.75, 4.9)], 'x', 72)             # V 型卡箍
    oil = sweep([(-.1, 3.7, 0), (-.1, 5.0, 0), (-.3, 5.8, 1.6), (-.2, 3.2, 6.8), (-1.5, -5, 7.6), (-6, -13, 0), (-10, -18.5, -11), (-11, -21.5, -17.5)], .42, 14, 10); wat = sweep([(-.1, .5, 3.7), (-.1, .5, 5.2), (0, -1.5, 6.6), (.2, -7, 6.2), (-1, -12, 2), (-3, -18, -8), (-4, -21.5, -17)], .7, 16, 10)
    drain = sweep([(-.1, -3.8, 0), (-.1, -6, 0), (-.6, -11, -3), (-2, -19, -12), (-3, -25, -24.5)], .85, 18, 10)
    bj = [revolve([(0, .001), (0, .78), (.5, .78), (.5, .001)], 'y', 6, 20)]; bj = [xform(b, t=(-.1, h, 0)) for b in bj for h in (3.7, 4.5)]
    return merge(a, vb, oil, wat, drain, *bj, mats=[0, 1, 1, 1, 1, 3, 3])
# 旁通阀执行器：双碟形膜盒 + 支架 + 拉杆
@part('actuator', mats=['zinc', 'steel', 'castdk', 'steel'])
def _():
    c = revolve([(0, .001), (0, 1.6), (.3, 2.3), (1.3, 2.75), (1.5, 3.05), (1.75, 3.05), (1.95, 2.75), (3.0, 2.5), (3.5, 1.7), (3.6, .8), (4.0, .7), (4.0, .001)], 'y', 64)
    R = Rm('z', -8) @ Rm('x', 14); o = np.array([XC + .4, 9.3, 3.2]); c = xform(c, R, o); lab = xform(revolve([(1.98, 2.77), (2.9, 2.55)], 'y', 64), R, o)
    def br(p): d = cap(p, (XC + .2, 5.8, 2.6), tuple(o + [0, -.2, 0]), .75); d = su(.6, d, cylab(p, tuple(o + [0, -.3, 0]), tuple(o + [0, .05, 0]), 2.0, .1)); return su(.5, d, cyl(p, (XC + .6, 5.6, 2.2), 'x', 1.0, .6, .1))
    b = bake('act_br', br, (XC - 2.5, 4, .5), (XC + 3, 9.7, 5.5), .05, 3000)
    e = (XT + 4.2, 2.6, 7.9); rod = sweep([tuple(o + [0, -.2, 0]), tuple((o + e) / 2), e], .2, 12, 2); nut = sweep([tuple(o * .45 + np.array(e) * .55), tuple(o * .35 + np.array(e) * .65)], .42, 6, 1)
    lev = bake('act_l', lambda p: U(ext(seg2(p[..., 0], p[..., 1], (XT + 4.2, .2), (e[0], e[1]), .5, .42), p[..., 2] - 7.5, .16, .05), cyl(p, e, 'z', .28, .5, .05)), (XT + 3, -.6, 7), (XT + 5, 3.3, 8.6), .035, 900)
    return merge(c, b, rod, nut, lev, lab, mats=[0, 2, 1, 1, 1, 3])
for sg in (1, -1):
    k = dict(t=(TX, TY, TZ * sg)); k.update({} if sg > 0 else dict(mir='z'))
    for n, pk in (('compressor', 'compressor'), ('turbine', 'turbine')):
        if sg > 0: place(n, 'exhaust', pk, mode='full', **k); place(n + '_cut', 'exhaust', pk, mode='cut', **k)
        else: place(n, 'exhaust', pk, **k)
    place('chra', 'exhaust', 'turboShaft', **k); place('actuator', 'exhaust', 'wastegate', **k)
    for a in range(8): t = math.radians(10 + 45 * a); bolts(BOLTS, 'M6', [(TX + XC + 2.75 + .3, TY + 6.55 * math.cos(t), sg * (TZ + 6.55 * math.sin(t)))], (1, 0, 0))
# 叶轮：叶片 = 子午面区域 ∩ 扭曲角薄片
def wheel(kind):
    if kind == 'c':   # 压气机：进口 -x
        hub = [(-2.6, 0), (-2.6, .75), (-1.6, .95), (-.6, 1.5), (.3, 2.6), (.75, 4.05), (1.05, 4.1), (1.05, 0)]; mer = [(-2.2, .3), (-2.2, 2.6), (-1.0, 2.62), (-.1, 3.0), (.45, 4.05), (1.0, 4.05), (1.0, .3)]
        spl = [(-1.1, .3), (-1.1, 2.62), (-.1, 3.0), (.45, 4.05), (1.0, 4.05), (1.0, .3)]
        def th(x, r): return 1.15 * (cl(1.0 - x, min=0) / 3.2) ** 1.6 * -1 + .32 * (r - 1.5) / 2.5 * cl(x + 1, 0, 1)
        n, tk = 6, .055
    else:             # 涡轮：出口 +x
        hub = [(-1.0, 0), (-1.0, 3.0), (-.7, 3.1), (-.2, 2.1), (.8, 1.35), (2.4, 1.0), (2.9, .8), (2.9, 0)]; mer = [(-.75, .3), (-.75, 3.75), (.35, 3.75), (.75, 2.95), (2.2, 2.65), (2.35, 2.6), (2.35, .3)]; spl = None
        def th(x, r): return .95 * (cl(x - .2, min=0) / 2.2) ** 1.5
        n, tk = 11, .085
    def f(p):
        x, y, z = p.unbind(-1); r = torch.hypot(y, z); a = torch.atan2(z, y); d = poly2(x, r, hub) - .04
        def bl(m, ph): b = a - th(x, r) - ph; st = 2 * math.pi / n; b = b - st * torch.round(b / st); return I(poly2(x, r, m), (r * b.abs()) * .72 - tk) * .8
        d = su(.12, d, bl(mer, 0))
        if spl: d = su(.12, d, bl(spl, math.pi / n))
        return U(d, cyl(p, (-2.9 if kind == 'c' else 2.9, 0, 0), 'x', .55, .35, .08))
    return bake('wheel_' + kind, f, (-3.4, -4.2, -4.2), (3.4, 4.2, 4.2), .032, 26000)
@part('wheel_c', mats=['pistonal'])
def _(): return wheel('c')
@part('wheel_t', mats=['titan'])
def _(): return wheel('t')
EXTRA['wheels'] = [XC, XT]
