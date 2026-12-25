from common import *
BX = -30.2         # 皮带平面
#        名称        z     y     r    方向
PUL = [('damper', 0, 0, 8.1, 1), ('ac', 16.3, -.7, 5.9, 1), ('idlerB', 9.4, 5.7, 2.6, -1), ('pump', 0, 14.5, 5.5, 1), ('tens', -10, 12, 3.2, -1), ('alt', -17, -1, 2.7, 1)]
def belt_path(step=.35):
    n = len(PUL); th = []
    for i in range(n):
        _, z1, y1, r1, s1 = PUL[i]; _, z2, y2, r2, s2 = PUL[(i + 1) % n]; D = np.array([z2 - z1, y2 - y1]); th.append(math.atan2(D[1], D[0]) + math.asin((s1 * (r1 + .22 * s1) - s2 * (r2 + .22 * s2)) / np.linalg.norm(D)))
    P, N = [], []
    for i in range(n):
        _, z, y, r, s = PUL[i]; r = r + .22; a0, a1 = th[i - 1], th[i]; d = (a1 - a0) * s % (2 * math.pi)
        for t in np.linspace(0, 1, max(3, int(d * r / step))): a = a0 + s * d * t; R = np.array([math.sin(a), -math.cos(a)]); P.append(np.array([z, y]) + s * r * R); N.append(R)
        # 直线段
        z2, y2, r2, s2 = PUL[(i + 1) % n][1:]; R = np.array([math.sin(a1), -math.cos(a1)]); q = np.array([z2, y2]) + s2 * (r2 + .22) * R; k = max(2, int(np.linalg.norm(q - P[-1]) / 1.2)); p0 = P[-1]
        for t in np.linspace(0, 1, k + 1)[1:-1]: P.append(p0 + (q - p0) * t); N.append(R)
    return np.array(P), np.array(N)
@part('belt', mats=['rubber'])
def _():
    P, N = belt_path(); w = 1.05; pr = [(-w, .2), (w, .2), (w, -.05)]     # (x, 朝外法向)
    for k in range(6): x_ = w - (k + .5) * w / 3; pr += [(x_ + w / 3 * .28, -.22), (x_ - w / 3 * .28, -.22), (x_ - w / 6, -.05)]
    pr = np.array(pr); m, k = len(P), len(pr)
    V = np.stack([np.tile(BX + pr[:, 0], (m, 1)), P[:, 1:2] + N[:, 1:2] * pr[None, :, 1], P[:, 0:1] + N[:, 0:1] * pr[None, :, 1]], -1).reshape(-1, 3)
    i = np.arange(m)[:, None]; j = np.arange(k)[None]; a = i * k + j; b = i * k + (j + 1) % k; c = ((i + 1) % m) * k + (j + 1) % k; d = ((i + 1) % m) * k + j
    Fc = np.vstack([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)]); g = finish(V, Fc, 40)
    tri = g['P'][g['F']]; vol = np.einsum('ij,ij->i', tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum()
    return g if vol > 0 else finish(V, Fc[:, ::-1], 40)
place('belt', 'front', 'belt')
def grooves(r, x, R, depth=.28, hw=1.05): return ext(r - R, x, hw + .28, .12), I(R - depth * (1 - (rep(x, hw / 3, -3, 3).abs() / (hw / 6))).clamp(0, 1) - r, x.abs() - hw)
@part('damper', mats=['blackpaint', 'mach', 'rubber', 'steel'])
def _():
    def f(p):
        x, y, z = p.unbind(-1); r = torch.hypot(y, z); d = ext(I(r - 8.1, 3.2 - r), x, 1.45, .15); a, g = grooves(r, x, 8.1); d = S(U(d, a), g)
        d = S(d, I(ext(I(r - 7.0, 4.3 - r), x + 1.45, .22, .08))); d = S(d, I(r - 3.2, -40 - x)); pp = polar(p, 3, 'x', 20); return S(d, cyl(pp, (-1.5, 5.6, 0), 'x', .35, .5))
    a = bake('damper', f, (-1.7, -8.2, -8.2), (1.7, 8.2, 8.2), .055, 26000)
    def h(p):
        x, y, z = p.unbind(-1); r = torch.hypot(y, z); d = lathe(p, (0, 0, 0), 'x', [(.2, 0), (.2, 3.35), (1.4, 3.35), (4.2, 3.2), (4.2, 0)], .05); return S(d, r - 1.3)
    b = bake('damper_h', h, (0, -3.5, -3.5), (4.4, 3.5, 3.5), .05, 5000); rg = revolve([(-1.24, 4.32), (-1.24, 6.98)], 'x', 96); rg = xform(rg)
    bs = [];
    for k in range(6): t = math.radians(60 * k); bs.append(xform(BOLT_MESH('M8'), Rm('z', 90), (.2, 2.35 * math.cos(t), 2.35 * math.sin(t))))
    return merge(a, b, *bs, mats=[0, 1] + [3] * 6)
def pulley(R, face, name, spokes=0, hub=1.6, hw=1.05, groove=True, seed=''):
    def f(p):
        x, y, z = p.unbind(-1); r = torch.hypot(y, z); d, g = grooves(r, x, R, hw=hw); d = S(d, g) if groove else ext(r - R, x, hw + .1, .15)
        d = S(d, ext(I(r - R + .55, hub - r), x + hw + .28, face, .15)); 
        if spokes: pp = polar(p, spokes, 'x'); d = S(d, ext(rect(pp[..., 1], pp[..., 2], (R + hub) / 2 - .1, 0, (R - hub) / 2 - .75, .62, .45), x, 4, 0))
        return S(d, ext(r - .55, x + hw + .3, .5, .05))
    return bake(name, f, (-hw - .5, -R - .1, -R - .1), (hw + .5, R + .1, R + .1), .045, int(4000 + R * 1800))
@part('pul_pump', mats=['blackpaint', 'steel'])
def _(): a = pulley(5.5, 1.5, 'pul_pump', 6, 1.9); return merge(a, *[xform(BOLT_MESH('M6'), Rm('z', 90), (-1.3, 1.25 * math.cos(t), 1.25 * math.sin(t))) for t in (0, 2.09, 4.19)], mats=[0, 1, 1, 1])
@part('pul_smooth', mats=['blackpaint', 'steel', 'mach'])
def _():
    a = pulley(3.2, .9, 'pul_sm', 0, 1.7, groove=False); b = revolve([(-.95, .001), (-.95, 1.62), (.9, 1.62)], 'x', 40); return merge(a, b, xform(BOLT_MESH('M10'), Rm('z', 90), (-.95, 0, 0)), mats=[0, 2, 1])
@part('pul_alt', mats=['blackpaint', 'steel'])
def _(): return merge(pulley(2.7, .5, 'pul_alt', 0, 1.5), revolve([(-2.6, .001), (-2.6, 1.5), (-2.4, 1.7), (-1.2, 1.7)], 'x', 40), mats=[0, 0])
@part('pul_ac', mats=['blackpaint', 'steel', 'chrome'])
def _():
    a = pulley(5.9, .7, 'pul_ac', 0, 4.4)
    def f(p): x, y, z = p.unbind(-1); r = torch.hypot(y, z); d = ext(r - 4.3, x + 1.35, .2, .08); pp = polar(p, 3, 'x'); d = S(d, ext(I((r - 3.1).abs() - .18, (torch.atan2(pp[..., 2], pp[..., 1]).abs() - .7) * r), x + 1.35, 1, 0)); return su(.2, d, ext(r - 1.3, x + 1.5, .3, .08))
    b = bake('ac_plate', f, (-2, -4.4, -4.4), (-1, 4.4, 4.4), .045, 6000); rv = [xform(revolve([(-.12, .001), (-.12, .42), (0, .48)], 'x', 16), t=(-1.52, 3.3 * math.cos(t), 3.3 * math.sin(t))) for t in (1.05, 3.14, 5.24)]
    return merge(a, b, xform(BOLT_MESH('M8'), Rm('z', 90), (-1.8, 0, 0)), *rv, mats=[0, 0, 1, 2, 2, 2])
EXTRA['pulleys'] = [['pul_pump', BX, 14.5, 0, 8.1 / 5.5, 1], ['pul_smooth', BX, 12, -10, -8.1 / 3.2, 1], ['pul_smooth', BX, 5.7, 9.4, -8.1 / 2.6, .8125], ['pul_alt', BX, -1, -17, 8.1 / 2.7, 1], ['pul_ac', BX, -.7, 16.3, 8.1 / 5.9, 1]]; EXTRA['damperX'] = BX
# ---- 发电机 ----
@part('alternator', mats=['cast', 'steel', 'copper', 'black'])
def _():
    def f(p):
        x, y, z = p.unbind(-1); r = torch.hypot(y, z); d = su(.8, ext(r - 5.9, x + 2.2, 1.6, .9), ext(r - 5.9, x - 5.4, 2.2, .9), ext(r - 5.4, x, 6, .4)); d = su(.6, d, cyl(p, (-4.4, 0, 0), 'x', 2.1, 1.3, .3))
        for a in (60, 190, 300): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); d = su(.7, d, cyl(p, (-1.6, 7.0 * c, 7.0 * s), 'x', 1.0, 2.0, .15), ); d = su(.6, d, cyl(p, (5.0, 6.4 * c, 6.4 * s), 'x', .8, 2.2, .15))
        pp = polar(p, 30, 'x'); d = S(d, ext(rect(pp[..., 1], x, 6.0, -2.2, 1.6, .95, .15), pp[..., 2], .2, .05), ext(rect(pp[..., 1], x, 6.0, 5.4, 1.6, 1.5, .15), pp[..., 2], .2, .05)); p12 = polar(p, 14, 'x', 5)
        d = S(d, ext(rect(p12[..., 1], p12[..., 2], 4.0, 0, 1.15, .42, .3), x + 4.2, 1.2, .0)); d = S(d, lathe(p, (0, 0, 0), 'x', [(-2.9, 2.3), (-2.9, 5.0), (6.6, 5.0), (6.6, 2.3)]))
        return S(d, ext((r - 5.6).abs() * 0 + (r - 3.9).abs() - 0, x, 0, 0) * 0 + 1)
    a = bake('alt', f, (-6, -8.2, -8.2), (8, 8.2, 8.2), .055, 60000); st = revolve([(-3.2, 3.1), (-3.2, 4.9), (6.4, 4.9), (6.4, 3.1)], 'x', 60); wind = [xform(sweep([(-2.6, 4.75, -.15), (-1.2, 4.95, .1), (.2, 4.75, .35)], .16, 6, 5), Rm('x', 10 * k)) for k in range(36)]
    c = revolve([(7.2, .001), (7.2, 4.6), (8.6, 4.4), (8.9, 3.6), (8.9, .001)], 'x', 48); c['F'] = c['F'][:, ::-1]; c['N'] *= -1; return merge(a, st, *wind, c, mats=[0, 1] + [2] * 36 + [3])
place('alternator', 'front', 'alternator', t=(-22.3, -1, -17.0))
# ---- 空调压缩机 ----
@part('accomp', mats=['cast', 'mach', 'mach', 'steeldk'])
def _():
    def f(p):
        x, y, z = p.unbind(-1); r = torch.hypot(y, z); d = su(.7, ext(r - 5.3, x - 1.0, 4.6, .7), ext(r - 5.5, x + 3.6, 1.2, .3), ext(r - 5.5, x - 5.0, .9, .3)); p5 = polar(p, 5, 'x', 12); d = su(.5, d, cyl(p5, (.8, 5.35, 0), 'x', .7, 5.1, .15)); d = su(.7, d, box(p, (3, 5.6, 1.4), (2.0, 1.2, 1.8), .4)); d = S(d, cyl(p, (2, 7, 1.4), 'y', .7, 1), cyl(p, (4, 7, 1.4), 'y', .55, 1))
        for y_ in (4.2, -4.2): d = su(.6, d, cylab(p, (-2.5, y_, -5.2), (-2.5, y_, -1), 1.0, .1), cylab(p, (3.6, y_, -5.2), (3.6, y_, -1), 1.0, .1))
        return U(d, ext(r - 4.2, x + 5.2, .8, .2))
    a = bake('ac', f, (-6.2, -6.8, -6.8), (7, 7.4, 6.8), .06, 24000)
    th = np.radians(np.linspace(65, 118, 24)); V = np.array([(x_, 5.34 * math.cos(t), 5.34 * math.sin(t)) for t in th for x_ in (-.6, 3.2)]); q = np.arange(23)[:, None] * 2; F1 = np.vstack([q + [0, 1, 3], q + [0, 3, 2]]); l = finish(V, F1); 
    if (l['N'][:, 2]).mean() < 0: l = finish(V, F1[:, ::-1])
    return merge(a, l, mats=[0, 2])
place('accomp', 'front', 'accomp', t=(-22.6, -.7, 16.3))
# ---- 张紧器臂 / 减震弹簧 ----
@part('tensarm', mats=['cast', 'black', 'steel'])
def _():
    def f(p): x, y, z = p.unbind(-1); d = su(.8, ext(seg2(z, y, (-10, 12), (-6.4, 7.6), 1.5, 1.9), x + 28.3, .55, .2), ext(seg2(z, y, (-6.4, 7.6), (-9.2, 4.6), 1.5, 1.0), x + 28.2, .5, .2), cyl(p, (-27.6, 7.6, -6.4), 'x', 1.7, 1.6, .2)); return d
    a = bake('tens', f, (-29.4, 3, -12), (-25.8, 14, -4), .05, 6000); L = lambda s: .85 + .32 * np.sin(s * 2 * np.pi / .72)
    s = sweep([(-28.2, 4.6, -9.2), (-28.2, -4.4, -9.6)], .9, 24, 2, rfun=L, resample=.06); c = [xform(revolve([(-.5, .001), (-.5, .75), (.5, .75), (.5, .001)], 'x', 24), t=(-28.3, *q)) for q in ((4.7, -9.2), (-4.6, -9.6))]
    return merge(a, s, *c, mats=[0, 1, 2, 2])
place('tensarm', 'front', 'tensioner')
# ---- 凸轮前端圆罐（镀锌）与二次空气阀 ----
@part('camcan', mats=['zinc', 'cast'])
def _():
    c = revolve([(-5.2, .001), (-5.2, 3.75), (-5.0, 4.05), (-4.7, 4.2), (-1.4, 4.2), (-1.3, 4.45), (-.9, 4.45), (-.9, .001)], 'x', 80)
    def f(p): pp = polar(p, 3, 'x', 25); r = torch.hypot(p[..., 1], p[..., 2]); d = ext(su(1.2, r - 4.7, circ(pp[..., 1], pp[..., 2], 5.5, 0, .85)), p[..., 0] + .5, .5, .12); return su(.4, d, cyl(pp, (-.8, 5.5, 0), 'x', .8, .8, .1))
    return merge(c, bake('camcan', f, (-1.7, -6.5, -6.5), (.1, 6.5, 6.5), .05, 8000), mats=[0, 1])
place('camcan', 'front', 'phaser', 'b1', t=(-21.85, CAM_Y - .6, -CAM_O + .6)); place('camcan', 'front', 'phaser', 'b0', t=(-21.85, CAM_Y - .6, -CAM_O + .6))
for a in (25, 145, 265): c, s = 5.5 * math.cos(math.radians(a)), 5.5 * math.sin(math.radians(a)); bank_bolts('M6', [(-23.45, CAM_Y - .6 + c, -CAM_O + .6 + s)], (-1, 0, 0))
@part('airvalve', mats=['steel', 'cast', 'black'])
def _():
    c = revolve([(0, .001), (0, 1.5), (.4, 1.9), (2.2, 2.0), (2.4, 2.9), (2.7, 3.15), (3.1, 3.15), (3.4, 2.9), (4.1, 2.3), (4.4, 1.2), (4.5, .001)], 'y', 56); n = xform(revolve([(1.2, 1.05), (3.6, 1.05), (3.7, 1.25), (4.0, 1.25), (4.1, 1.05), (4.1, .8), (1.2, .8)], 'x', 32), Rm('y', 180), (0, 1.2, 0))
    def f(p): return su(.7, cyl(p, (0, -1.4, 0), 'y', 1.5, 1.5, .2), box(p, (1.6, -2.4, 0), (2.2, .5, 1.4), .3), cyl(p, (0, -.1, 0), 'y', 2.1, .25, .1))
    return merge(c, n, bake('airv', f, (-2.4, -3.2, -2.4), (4, .4, 2.4), .05, 3000), mats=[0, 0, 1])
for s in (1, -1): place('airvalve', 'front', 'airvalve', t=(-26.4, 22.2, 11.6 * s), **({} if s > 0 else dict(mir='z')))
# ---- 节温器壳 / 出水管 ----
@part('thermostat', mats=['cast', 'mach', 'black', 'steel'])
def _():
    A = [(-21, 15.5, 1), (-22.5, 20.5, 1.6), (-23.8, 24.4, 2.4), (-27.6, 25.2, 2.6)]; B = [(-23.6, 23.6, 1.4), (-25.0, 24.0, -2.6), (-27.2, 21.8, -5.8), (-29.4, 19.0, -8.0)]; C_ = [(-22, 17, 1), (-19, 24, -1.6), (-18.6, 29, -2)]
    def f(p, g=0.):
        x, y, z = p.unbind(-1); d = su(1.2, tube(p, A, [2.6, 2.7, 3.0, 2.95], 6, flat=True), tube(p, B, [2.2, 2.0, 1.95, 1.95], 6, flat=True), tube(p, C_, 1.5, 6, flat=True)); sol = d
        d = su(.4, d, ext(su(.8, circ(z, y, 2.6, 25.2, 3.35), circ(polar(tr(p, (0, 25.2, 2.6)), 3, 'x', 20)[..., 1], polar(tr(p, (0, 25.2, 2.6)), 3, 'x', 20)[..., 2], 3.9, 0, .8)), x + 27.3, .4, .1))
        d = su(.2, d, tor(rot(tr(p, (-28.9, 19.4, -7.6)), 'z', 0), (0, 0, 0), 'x', 0.01, .01)); d = su(.5, d, box(p, (-23.4, 27.8, 2.2), (1.4, .8, 1.2), .3), cyl(p, (-23.4, 28.8, 2.2), 'y', .6, .8, .08), box(p, (-22, 15.2, 1), (3, .5, 3.6), .2)); return S(d, tube(p, A, 2.25, 6), tube(p, B, 1.65, 6))
    a = bake('thermo', f, (-30.6, 14, -10), (-16, 31, 7), .055, 34000, lambda c, n: ((np.abs(c[:, 0] + 27.7) < .04) & (n[:, 0] < -.97)).astype(np.int32))
    s = xform(revolve([(0, .001), (0, .9), (.8, .9), (.9, .65), (2.4, .6), (2.5, .8), (4.2, .75), (4.2, .001)], 'y', 24), t=(-23.4, 29.3, 2.2)); s2 = xform(s, Rm('x', -100), (-25.0, 24.6 - 0, -5.0 + 29.3 * 0)); m = merge(a, s, mats=None); m['M'] = np.r_[a['M'], np.full(len(s['F']), 2)]; return m
place('thermostat', 'front', 'thermostat')
