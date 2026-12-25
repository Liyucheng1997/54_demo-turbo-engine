from common import *
import p_misc
BOLT_MESH = p_misc.BOLT_MESH
@part('flywheel', mats=['steeldk', 'steel', 'steel'])
def _():   # 双质量飞轮，局部轴心
    def f(p):
        x, y, z = p.unbind(-1); r = torch.hypot(y, z); d = lathe(p, (0, 0, 0), 'x', [(-1.0, 0), (-1.0, 13.4), (1.25, 13.4), (1.25, 9.6), (.6, 9.2), (.6, 5.2), (1.2, 4.8), (1.2, 0)], .12); pp = polar(p, 12, 'x'); d = S(d, cyl(pp, (0, 7.3, 0), 'x', 1.05, 3)); p10 = polar(p, 10, 'x'); d = S(d, cyl(p10, (0, 3.35, 0), 'x', .5, 3), cyl(p10, (1.2, 3.35, 0), 'x', .95, .4)); p6 = polar(p, 8, 'x', 10); d = S(d, cyl(p6, (1.3, 11.9, 0), 'x', .42, 1)); return S(d, r - 1.8)
    a = bake('fly', f, (-1.2, -13.6, -13.6), (1.4, 13.6, 13.6), .07, 26000)
    def g(p): r = torch.hypot(p[..., 1], p[..., 2]); q = polar(p, 118, 'x'); d2 = I(r - 14.35, 13.35 - r); d2 = S(d2, I(13.85 - r, q[..., 2].abs() * -1 + .19 + (r - 13.85) * -.12)); return ext(d2, p[..., 0] + .3, .62, .06)
    b = bake('ring', g, (-1, -14.4, -14.4), (.4, 14.4, 14.4), .05, 40000); return merge(a, b, mats=[0, 1])
@part('clutch', mats=['steel', 'friction', 'castdk', 'copper'])
def _():   # 湿式双离合：外笼 + 片组
    def f(p):
        x, y, z = p.unbind(-1); r = torch.hypot(y, z); d = ext(I(r - 11.6, 11.1 - r), x, 3.1, .08); d = U(d, ext(I(r - 11.6, 2.2 - r), x + 3.0, .22, .08)); q = polar(p, 24, 'x'); d = S(d, ext(rect(q[..., 2], x, 0, .35, .75, 2.2, .3), r - 11.3, 1.2, 0)); d = su(.3, d, ext(I(r - 5.2, 2.2 - r), x + 3.2, .5, .1)); return d
    a = bake('clu', f, (-4, -11.8, -11.8), (3.3, 11.8, 11.8), .06, 24000); ms, mt = [a], [2]
    for k in range(9): x_ = -2.3 + k * .58; ms.append(revolve([(x_, 7.6), (x_, 10.95), (x_ + .3, 10.95), (x_ + .3, 7.6), (x_, 7.6)], 'x', 72)); mt.append(1 if k % 2 else 0)
    for k in range(9): x_ = -2.3 + k * .58; ms.append(revolve([(x_, 3.6), (x_, 6.6), (x_ + .3, 6.6), (x_ + .3, 3.6), (x_, 3.6)], 'x', 60)); mt.append(0 if k % 2 else 3)
    ms += [revolve([(-3, 7.0), (-3, 7.3), (3.2, 7.3), (3.2, 7.0), (-3, 7.0)], 'x', 72), revolve([(-3, 2.2), (-3, 3.4), (3.4, 3.4), (3.4, 2.2)], 'x', 48)]; mt += [2, 0]; return merge(*ms, mats=mt)
GR = [3.08, 2.19, 1.63, 1.29, 1.03, .84, .69]; CD = 7.6; GX0, GDX = 44.0, 3.55
def helical(R, n, w, hand, name, hub=1.5):
    m = 2 * R / n; ro, ri = R + m * .9, R - m * 1.15
    def f(p):
        x, y, z = p.unbind(-1); r = torch.hypot(y, z); a = torch.atan2(z, y) + hand * x * .30 / R * 1.2; st = 2 * math.pi / n; a = a - st * torch.round(a / st); t = r * a.abs(); half = m * .80 - (r - R) * .42 ; d2 = U(r - ri, I(r - ro, (t - half) * .85)); d = ext(d2 * .9, x, w, .08)
        web = I((x.abs() * -1 + w * .55), I(r - ri + .55, hub + .55 - r)); d = ss(.15, d, web) if ri - hub > 1.6 else d
        if ri - hub > 2.4: q = polar(p, 6, 'x'); d = S(d, cyl(q, (0, (ri + hub) / 2, 0), 'x', (ri - hub) * .24, 4))
        return d
    return bake(name, f, (-w - .1, -ro - .1, -ro - .1), (w + .1, ro + .1, ro + .1), .055, int(4000 + n * 330))
EXTRA['gears'] = dict(cd=CD, x0=GX0, dx=GDX, inY=4.0, z=[])
for i, g in enumerate(GR):
    ri = CD / (1 + g); mod = .30 if i else .33; z1 = max(11, round(2 * ri / mod)); z2 = round(z1 * g); EXTRA['gears']['z'].append([z1, z2]); r1 = CD * z1 / (z1 + z2); r2 = CD - r1
    REG[f'gi{i}'] = ((lambda r1=r1, z1=z1, i=i: helical(r1, z1, 1.05, 1, f'gi{i}', 1.1)), dict(mats=['ground'])); REG[f'go{i}'] = ((lambda r2=r2, z2=z2, i=i: helical(r2, z2, 1.0, -1, f'go{i}', 1.4)), dict(mats=['ground']))
XD, YD = 76.0, 4.0 - CD                      # 差速器中心
@part('shaft_in', mats=['steel', 'ground'])
def _(): return merge(revolve([(28.4, .001), (28.4, .95), (39.5, .95), (39.6, 1.25), (69.6, 1.25), (69.7, .95), (71, .95), (71, .001)], 'x', 36), *[revolve([(x_ - .7, 1.2), (x_ - .7, 1.95), (x_ + .7, 1.95), (x_ + .7, 1.2)], 'x', 40) for x_ in (41.3, 69)], mats=[0, 1, 1])
@part('shaft_out', mats=['steel', 'ground', 'gold'])
def _():
    a = revolve([(40.3, .001), (40.3, 1.1), (41, 1.4), (69.5, 1.4), (69.5, .001)], 'x', 36); sy = [revolve([(x_ - .45, 1.4), (x_ - .45, 2.7), (x_ - .2, 2.95), (x_ + .2, 2.95), (x_ + .45, 2.7), (x_ + .45, 1.4)], 'x', 44) for x_ in [GX0 + GDX * (k + .5) for k in (0, 2, 4)]]
    def bev(p):   # 主动锥齿轮
        x, y, z = p.unbind(-1); r = torch.hypot(y, z); n = 9; R = 2.55 - (x - 70.2) * .28; a = torch.atan2(z, y) + (x - 70) * .22; st = 2 * math.pi / n; a = a - st * torch.round(a / st); return I(U(r - R * .72, I(r - R, r * a.abs() * .85 - .42)), (x - 71.6).abs() - 1.9) * .85
    return merge(a, *sy, bake('bevp', bev, (69.5, -2.9, -2.9), (73.7, 2.9, 2.9), .045, 8000), mats=[0, 2, 2, 2, 1])
@part('ringgear', mats=['ground', 'castdk', 'steel'])
def _():   # 差速器：原点中心，轴 z；锥齿面朝 -z，主动齿位于 -x
    def f(p):
        x, y, z = p.unbind(-1); r = torch.hypot(x, y); w = z - 2.9; n = 40; a = torch.atan2(y, x) + (r - 6) * .11; st = 2 * math.pi / n; a = a - st * torch.round(a / st); body = lathe(p, (0, 0, 0), 'z', [(2.2, 4.6), (1.75, 7.95), (3.7, 7.95), (3.7, 4.6)], .05); tooth = I(lathe(p, (0, 0, 0), 'z', [(1.6, 5.4), (1.1, 8.0), (2.4, 8.0), (2.4, 5.4)], .03), (r * a.abs() - .30 * r / 7) * .8); return U(body, tooth)
    a = bake('ringg', f, (-8.2, -8.2, .8), (8.2, 8.2, 3.9), .05, 26000)
    def c(p):
        x, y, z = p.unbind(-1); r = torch.hypot(x, y); d = su(1.0, ell(p, (0, 0, -.4), (4.5, 4.5, 4.3)), ext(r - 5.3, z - 3.9, .4, .1), ext(r - 2.6, z, 6.2, .2)); d = S(d, box(p, (0, 0, -.6), (2.2, 9, 1.9), .6)); return S(d, ell(p, (0, 0, -.4), (3.5, 3.5, 3.2)))
    b = bake('dcar', c, (-5.6, -5.6, -6.6), (5.6, 5.6, 6.6), .06, 14000)
    def sg(R, h, n): 
        def s(p): x, y, z = p.unbind(-1); r = torch.hypot(x, z); a = torch.atan2(z, x); st = 2 * math.pi / n; a = a - st * torch.round(a / st); RR = R - (y) * .75; return I(U(r - RR * .8, I(r - RR, r * a.abs() * .9 - .24)), (y - h / 2).abs() - h / 2) * .8
        return bake('sg', s, (-R - .1, -.1, -R - .1), (R + .1, h + .1, R + .1), .045, 4000)
    s1 = sg(2.0, 1.1, 12); ms = [xform(s1, Rm('x', d), t) for d, t in ((90, (0, 0, -3.1)), (-90, (0, 0, 2.3)))] + [xform(s1, None if k > 0 else Rm('x', 180), (0, -2.7 * k, -.4)) for k in (1, -1)]; bs = [xform(BOLT_MESH('M8'), Rm('x', 90), (4.85 * math.cos(t), 4.85 * math.sin(t), 4.3)) for t in np.arange(10) * np.pi / 5]; return merge(a, b, *ms, *bs, mats=[0, 1] + [0] * 4 + [2] * 10)
def cv(x0, s): 
    L = [(x0 + k * .62, 4.3 - k * .27 + (.32 if k % 2 else -.28)) for k in range(9)]; return revolve(L, 'z', 56, 40)
@part('halfshaft', mats=['steel', 'rubber', 'castdk'])
def _():   # +z 侧；原点差速器中心
    sh = revolve([(6, .001), (6, 1.45), (62, 1.45), (62, .001)], 'z', 32); j = [revolve([(6.2, .001), (6.2, 4.4), (6.6, 4.7), (9.4, 4.7), (9.6, 4.45), (9.6, 1.4)], 'z', 56), revolve([(57.0, 1.4), (57.2, 4.4), (57.4, 4.6), (61.0, 4.6), (61.4, 3.0), (64, 2.8), (64, .001)], 'z', 56)]; b1 = cv(9.5, 1); b2 = xform(cv(9.5, 1), mirror='z', t=(0, 0, 66.6)); cl_ = [revolve([(z_ - .3, r), (z_ - .3, r + .14), (z_ + .3, r + .14), (z_ + .3, r)], 'z', 40) for z_, r in ((14.5, 2.2), (52.1, 2.2))]; return merge(sh, *j, b1, b2, *cl_, mats=[0, 2, 2, 1, 1, 0, 0])
# ---------- 变速箱壳体 ----------
def gb_f(p, cut=False):
    x, y, z = p.unbind(-1); za = z.abs(); r = torch.hypot(y, z)
    def outer(g):
        bell = lathe(p, (0, 0, 0), 'x', [(33.6, 0), (33.6, 16.4 - g), (35.6, 16.4 - g), (41.5, 12.4 - g), (41.5, 0)], .2); body = ext(su(3.0, rect(z, y, 0, 2.0, 7.6 - g, 6.4 - g, 3), circ(z, y, 0, YD + .6, 9.0 - g)), x - 55.5, 16.5 - g, 1.0)
        diff = su(2.5, cyl(p, (XD, YD, 0), 'z', 10.6 - g, 5.8 - g, 1.6), cyl(p, (XD, YD, 0), 'z', 5.6 - g, 9.4 - g * .5, .6)); return su(2.6, bell, body, diff)
    d = outer(0.); d = su(.5, d, ext(I(r - 17.6, 14.4 - r, -y - 15.6), x - 34.4, .8, .2))
    for x_ in np.arange(43.5, 71, 4.2): d = su(.5, d, I(ext(su(3.0, rect(z, y, 0, 2.0, 8.3, 7.1, 3), circ(z, y, 0, YD + .6, 9.7)), x - x_, .2, .1)))
    d = su(.5, d, I(box(p, (55, 0, 0), (17, 9.6, .22), .1)), I(ext(rect(x, y, 55, 2.4, 16.5, .2, .1), za - 7.6, .75, .1)), I(ext(rect(x, y, 55, -5.4, 16.5, .2, .1), za - 8.6, .8, .1)))
    pp = polar(tr(p, (XD, YD, 0)), 12, 'z', 15); d = su(.5, d, I(ext(rect(pp[..., 0], pp[..., 1], 7.8, 0, 2.7, .18, .1), za - 5.9, .8, .1))); pb = polar(p, 16, 'x', 11.25)
    for a in (0,): d = S(d, I(cyl(pb, (34.4, 15.75, 0), 'x', .5, 1.4), -y - 14))
    # 中缝法兰 + 放油螺塞 + 换挡执行机构阀体
    d = su(.4, d, ext(su(3.0, rect(z, y, 0, 2.0, 8.8, 7.6, 3), circ(z, y, 0, YD + .6, 10.2)), x - 58.6, .55, .15)); d = su(.8, d, box(p, (52, 9.6, 0), (6.5, 2.4, 4.6), .5), box(p, (52, 12.4, 0), (5.6, .9, 3.8), .3)); 
    for x_ in (46.5, 50.2, 53.8, 57.4): d = su(.3, d, cyl(p, (x_, 13.4, 1.6), 'y', .95, 1.6, .15), cyl(p, (x_, 13.4, -1.6), 'y', .95, 1.6, .15))
    d = S(d, outer(.65)); d = S(d, I(r - 15.3, (x - 34).abs() - 2.4), cyl(p, (XD, YD, 0), 'z', 3.4, 20), cyl(p, (72, 4, 0), 'x', 1.0, 3) * 0 + 1)
    if cut: d = I(d, -gcut(p))
    return d
def gcut(p): x, y, z = p.unbind(-1); return I(-z + .0, 35.4 - x, -y - 12.5 + 0 * x)
gb_tag = plane_tag([('x', 33.4), ('x', 33.6), ('z', 9.4), ('z', -9.4)])
from p_block import cut_tag
GB = ((33, -18, -18), (88, 16.4, 18))
@part('gearbox', mats=['castdk', 'mach', 'cut'])
def _(): return bake('gearbox', gb_f, *GB, .1, 100000, gb_tag)
@part('gearbox_cut', mats=['castdk', 'mach', 'cut'])
def _(): return bake('gearbox_cut', lambda p: gb_f(p, True), *GB, .1, 90000, cut_tag(gb_f, gb_tag, gcut, 2))
place('gearbox', 'drive', 'gearbox', mode='full'); place('gearbox_cut', 'drive', 'gearbox', mode='cut')
EXTRA['drive'] = dict(xd=XD, yd=YD, wheelZ=74.0, flyX=29.6, cluX=34.4)
# ---------- 车轮（轴 z，外侧 +z） ----------
@part('tire', mats=['tire'])
def _():
    def f(p):
        x, y, z = p.unbind(-1); r = torch.hypot(x, y); sec = rect(z, r, 0, 30.2, 15.0, 4.4, 2.6); sec = su(1.5, sec, rect(z, r, 0, 28, 14.2, 2.8, 1.0)); cr = r - (34.5 - .0035 * z * z - .000015 * z ** 4); d = si(1.0, sec, cr); a = torch.atan2(y, x)
        for zg in (-7.4, -2.5, 2.5, 7.4): d = ss(.12, d, I((z - zg).abs() - .55, 33.6 - r))
        n = 64; for_ = [(9.4, 14, .10), (4.9, 7.0, .07)]
        for lo_, hi_, sl in for_: b = a * 1.0 + (z.abs() - lo_) * sl * torch.sign(z) * .5; st = 2 * math.pi / n; b = b - st * torch.round(b / st); d = ss(.1, d, I(r * b.abs() - .2, lo_ - z.abs(), z.abs() - hi_, 33.75 - r))
        d = S(d, I(r - 25.9, z.abs() - 14)); q = text2(torch.remainder(a + math.pi / 2 + math.pi, 2 * math.pi) * 29.3 - math.pi * 29.3, r, '305/30 ZR20     P  ZERO', 1.4, 'C:/Windows/Fonts/arialbd.ttf', 0, 29.5); return su(.06, d, I(q, (z - 14.55).abs() - .68, 26.5 - r))
    return bake('tire', f, (-34.8, -34.8, -15.4), (34.8, 34.8, 15.6), .16, 90000)
@part('rim', mats=['rim', 'mach', 'yellow', 'steel'])
def _():
    def f(p):
        x, y, z = p.unbind(-1); r = torch.hypot(x, y); d = lathe(p, (0, 0, 0), 'z', [(-14, 24.4), (-14, 26.6), (-12.8, 26.6), (-12.2, 25.4), (-6, 25.0), (6, 24.6), (11.6, 25.4), (12.4, 26.8), (13.8, 26.8), (13.8, 25.4), (12.6, 24.2), (6, 23.6), (-6, 24.2)], .12); q = polar(stack(z, x, y), 5, 'x', 90); u, w = q[..., 1], q[..., 2].abs(); zz = z - (10.8 + .0045 * (r - 12) ** 2 * -1); arm = seg2(u, w, (4.5, 1.0), (24.6, 4.6), 1.75, 1.35); sp = ext(arm, zz, 1.5, .5); sp = ss(.5, sp, ext(seg2(u, w, (9, 1.6), (22.5, 4.2), .55), zz - 1.3, .7, .2)); d = su(1.2, d, I(sp, r - 25)); d = su(1.0, d, ext(r - 7.4, z - 9.4, 1.9, .5)); p5 = polar(stack(z, x, y), 5, 'x', 54); d = S(d, cyl(p5, (11, 5.3, 0), 'x', 1.25, 1.6, .1)); return S(d, ext(r - 3.1, z - 11.6, .8, .1))
    a = bake('rim', f, (-14.3, -27, -27)[1:] + (-14.3,), (27, 27, 14), .12, 60000)
    def cp(p): x, y, z = p.unbind(-1); r = torch.hypot(x, y); return ext(r - 3.0, z - 11.2, .35, .15)
    c = bake('cap', cp, (-3.2, -3.2, 10.6), (3.2, 3.2, 11.8), .08, 1500); nuts = [xform(BOLT_MESH('M14'), Rm('x', 90) @ np.eye(3), (5.3 * math.cos(t), 5.3 * math.sin(t), 9.7)) for t in math.pi / 2 + math.pi / 5 + np.arange(5) * 2 * np.pi / 5]; return merge(a, c, *nuts, mats=[0, 2] + [3] * 5)
@part('disc', mats=['steel', 'castdk'])
def _():
    def f(p):
        x, y, z = p.unbind(-1); r = torch.hypot(x, y); d = ext(I(r - 19.5, 11.5 - r), z, 1.6, .1); d = S(d, I(z.abs() - .5, 12.5 - r, polar(stack(z, x, y), 48, 'x')[..., 2].abs() * -1 + .28)); th = torch.atan2(y, x)
        for k in range(4): R = 13.2 + k * 1.75; n = 24; b = th - k * .09; st = 2 * math.pi / n; b = b - st * torch.round(b / st); d = S(d, torch.hypot(r - R, r * b) - .32)
        return d
    a = bake('disc', f, (-19.7, -19.7, -1.8), (19.7, 19.7, 1.8), .1, 50000); h = revolve([(1.0, 11.8), (1.6, 11.8), (4.6, 9.4), (7.6, 9.0), (7.6, .001)], 'z', 64); h2 = revolve([(-3, .001), (-3, 7), (1.0, 7), (1.0, 11.8)], 'z', 64); return merge(a, h, h2, mats=[0, 1, 1])
@part('caliper', mats=['redcal', 'label', 'steeldk'])
def _():
    def f(p):
        x, y, z = p.unbind(-1); r = torch.hypot(x, y); a = torch.atan2(y, -x); d = ext(I((r - 17.6).abs() - 3.6, (a.abs() - .52) * 17), z, 4.6, .8); d = S(d, I(r - 20.0, z.abs() - 1.9)); d = S(d, ext(I((r - 18.5).abs() - 3, (a.abs() - .2) * 17), z, 1.9, 0));
        for s in (-.3, 0, .3): c = (-17 * math.cos(s), 17 * math.sin(s), 3.8); d = su(.5, d, cyl(p, c, 'z', 2.1, 1.3, .3))
        return d
    return bake('cal', f, (-22, -12, -5.4), (-10, 12, 5.6), .09, 12000)
# ---------- 中冷器与增压管路、尾管（独立图层） ----------
TX, TY, TZ = TURBO
@part('intercooler', mats=['mach', 'castdk', 'steel'])
def _():   # +z 侧（世界）
    c = np.array([-6, 4, 62.]); ms, mt = [], []
    for k in range(17):
        y_ = c[1] - 11.2 + k * 1.4; ms.append(xform(revolve([(0, 0), (0, 1)], 'x', 4) if False else sweep([(c[0] - 13, y_, c[2]), (c[0] + 13, y_, c[2])], .4, 8, 1))); ms[-1]['P'][:, 2] = (ms[-1]['P'][:, 2] - c[2]) * 6 + c[2]; mt.append(0)
        if k < 16: n = 130; X = np.linspace(-13, 13, n); zig = np.where(np.arange(n) % 2, .5, -.5); V = np.array([(c[0] + X[i], y_ + .7 + zig[i], c[2] + s * 2.2) for i in range(n) for s in (-1, 1)]); q = np.arange(n - 1)[:, None] * 2; a = finish(V, np.vstack([q + [0, 1, 3], q + [0, 3, 2]]), 10); b = finish(V, np.vstack([q + [0, 3, 1], q + [0, 2, 3]]), 10); ms += [a, b]; mt += [2, 2]
    def tk(p):
        x, y, z = p.unbind(-1); xx = (x - c[0]).abs(); d = si(1.0, box(stack(xx, y, z), (14.6, c[1], c[2]), (1.9, 12.6, 2.9), 1.0), 13.0 - xx); d = su(.8, d, cylab(p, (c[0] + 14.8, c[1] + 8.4, c[2] - 1), (c[0] + 14.8, c[1] + 8.4, c[2] - 6.4), 2.5, .15), cylab(p, (c[0] - 14.8, c[1] + 8.4, c[2] - 1), (c[0] - 14.8, c[1] + 8.4, c[2] - 6.4), 2.5, .15)); d = su(.3, d, box(stack(rep(xx - 14.6, 10, 0, 0), rep(y - c[1], 2.4, -4, 4), z - c[2]), (0, 0, 0), (1.95, .12, 3.0), .08)); return S(d, cylab(p, (c[0] + 14.8, c[1] + 8.4, c[2] - 3), (c[0] + 14.8, c[1] + 8.4, c[2] - 7), 2.15), cylab(p, (c[0] - 14.8, c[1] + 8.4, c[2] - 3), (c[0] - 14.8, c[1] + 8.4, c[2] - 7), 2.15))
    ms.append(bake('ictank', tk, (-24, -9.4, 55), (12, 17.6, 66), .08, 24000)); mt.append(1); return merge(*ms, mats=mt)
A_ = [(TX - 5, TY - 12.4, TZ + 4.3), (TX - 5, TY - 17.5, TZ + 6.0), (TX - 2.5, 12.6, TZ + 9.5), (8.8, 12.4, 53), (8.8, 12.4, 56)]
B_ = [(-20.8, 12.4, 56), (-20.8, 12.6, 52), (-21.5, 17, 46), (-19, 30, 40), (-13.5, 39, 33), (-12.05, 40.2, 27.5), (-12.05, 40.2, 23)]
F_ = [(TX - 10.2, TY, TZ), (TX - 14, TY, TZ), (TX - 20, TY - .5, TZ + 1.5), (-20, 28, 46)]
@part('boostpipes', mats=['black', 'steel', 'blue'])
def _():
    ms, mt = [], []
    for P in (A_, B_): C_ = cat(P, 12); ms.append(sweep(P, 2.45, 32, 12)); mt.append(0); L = len(C_); ms += [sweep([C_[1], C_[2 + 2]], 2.62, 32, 1), sweep([C_[-5], C_[-2]], 2.62, 32, 1), sweep([C_[2], C_[3]], 2.74, 32, 1), sweep([C_[-4], C_[-3]], 2.74, 32, 1)]; mt += [2, 2, 1, 1]
    ms.append(sweep(F_, 3.5, 36, 12, rfun=lambda s: 3.45 + .14 * np.sin(s * 2 * np.pi / 1.0), resample=.08)); mt.append(0); return merge(*ms, mats=mt)
@part('airfilter', mats=['redcal', 'black', 'steel'])
def _():
    c = np.array([-28., 27.2, 47.4]); n = 60; th = np.linspace(0, 2 * np.pi, n * 2, endpoint=False); R = np.where(np.arange(n * 2) % 2, 6.4, 5.4); V = np.array([(x_, r * k * math.cos(t), r * k * math.sin(t)) for x_, k in ((-7, .86), (7, 1.)) for r, t in zip(R, th)]); m = n * 2; j = np.arange(m); jj = (j + 1) % m; Fc = np.vstack([np.stack([j, jj, m + jj], 1), np.stack([j, m + jj, m + j], 1)]); g = finish(V, Fc, 20); d = np.einsum('ij,ij->i', g['P'][:, 1:], g['N'][:, 1:]).mean()
    if d < 0: g = finish(V, Fc[:, ::-1], 20)
    e = [revolve([(-8, .001), (-8, 4.4), (-7.6, 5.6), (-6.6, 5.7)], 'x', 56), revolve([(6.6, 6.7), (7.4, 6.7), (8.0, 5.6), (8.4, 4.0), (10.5, 3.9)], 'x', 56)]; return xform(merge(g, *e, mats=[0, 1, 1]), Rm('y', 0), tuple(c))
@part('tailpipe', mats=['heat', 'steel', 'steel'])
def _():
    P = [(TX + 11, TY, TZ), (TX + 14.5, TY - .4, TZ), (TX + 19, TY - 5, TZ + .4), (TX + 23, TY - 13, TZ + 1.5), (TX + 29, TY - 18.4, TZ + 2.5), (TX + 36, TY - 19, TZ + 3)]; a = sweep(P, 3.6, 40, 12); vb = revolve([(TX + 10.6, 4.9), (TX + 10.6, 5.5), (TX + 11.6, 5.5), (TX + 11.6, 3.6)], 'x', 64); vb = xform(vb, t=(0, TY, TZ)); cat_ = xform(revolve([(TX + 35, 3.6), (TX + 38.5, 6.2), (TX + 39, 6.5), (TX + 52, 6.5), (TX + 52.5, 6.2), (TX + 56, 3.6), (TX + 66, 3.6)], 'x', 64), t=(0, TY - 19, TZ + 3)); return merge(a, vb, cat_, mats=[0, 1, 0])
for n, k in (('intercooler', 'intercooler'), ('boostpipes', 'boostpipe'), ('airfilter', 'airfilter'), ('tailpipe', 'tailpipe')): place(n, 'pipes', k); place(n, 'pipes', k, mir='z')
EXTRA['flow'] = dict(A=A_, B=B_, F=[tuple(v) for v in F_[::-1]], T=[(TX + 7, TY, TZ), (TX + 14.5, TY - .4, TZ), (TX + 19, TY - 5, TZ + .4), (TX + 23, TY - 13, TZ + 1.5), (TX + 29, TY - 18.4, TZ + 2.5), (TX + 66, TY - 19, TZ + 3)])
