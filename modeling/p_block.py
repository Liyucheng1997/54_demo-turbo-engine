from common import *

RAIL_X = [-21.6, -15.6, -10.4, -5.2, 0, 5.2, 10.4, 15.6, 21.6]
def block_f(p, cut=False):
    x, y, z = p.unbind(-1); d = None
    # 两列缸筒
    for sg in (1, -1):
        q = toB(stack(x, y, z * sg)); bx, by, bo = q.unbind(-1); bx = bx - sg * OFF
        body = ext(rect(bo, by, 0, 12.5, 5.0, 9.05, .8), bx, 21.9, .35)
        dx = rep(bx - SP / 2, SP, -2, 1)                      # 以缸心为周期
        barrel = I(torch.hypot(dx, bo) - 5.95, (by - 13).abs() - 8.2, bx.abs() - 21.9)
        body = su(1.1, body, barrel)
        mx = rep(bx, SP, -2, 2)
        boss = I(torch.hypot(mx, bo.abs() - 5.75) - 1.1, 7.5 - by, by - 21.55, bx.abs() - 21.9)
        body = su(.7, body, boss)
        deck = ext(rect(bo, by, 0, 20.85, 7.15, .7, .35), bx, 21.9, .3)
        body = su(.8, body, deck)
        # 外侧水平筋与油道管
        ribs = I(box(stack(bx, by, bo), (0, 16.9, 5.6), (21.7, .16, .95), .12))
        ribs = U(ribs, box(stack(bx, by, bo), (0, 12.4, 5.6), (21.7, .16, .95), .12))
        body = su(.35, body, ribs)
        gal = cyl(stack(bx, by, bo), (0, 8.9, 6.0), 'x', 1.25, 21.6, .3)
        body = su(.9, body, gal)
        # 闷头：每缸外侧
        rimp = I(torch.hypot(dx, by - 14.6) - 2.15, (bo - 6.15).abs() - .3)
        body = su(.3, body, rimp); body = S(body, I(torch.hypot(dx, by - 14.6) - 1.7, 5.75 - bo))
        body = su(.15, body, I(torch.hypot(dx, by - 14.6) - 1.68, (bo - 5.65).abs() - .22 - .02 * torch.hypot(dx, by - 14.6)))
        d = body if d is None else su(1.4, d, body)
    # 曲轴箱（深裙）
    za = z.abs()
    prof = poly2(z, y, [(-9.0, 9.6), (9.0, 9.6), (10.9, 3), (11.1, -8.6), (-11.1, -8.6), (-10.9, 3)], 0)
    cc = ext(prof, x, 23.1, .5); d = su(1.8, d, cc)
    # 主轴承处竖筋 + 斜撑
    mx = rep(x, SP, -2, 2)
    rib = I(ext(rect(za, y, 11.2, -1.5, .85, 7.0, .3), mx, .34, .2)); d = su(.7, d, rib)
    for s in (1, -1):
        u = rep(x - SP / 2, SP, -2, 1); dr = I(ext(seg2(u, y, (-5.2 * s, -7.4), (5.2 * s, 4.4), .16), za - 11.05, .55, .1)); d = su(.45, d, dr)
    flange = ext(rect(z, y, 0, -7.95, 12.1, .65, .25), x, 23.1, .25); d = su(.6, d, flange)
    for zx in RAIL_X: d = su(.4, d, I(torch.hypot(x - zx * .985, za - 11.75) - .95, (y + 7.6).abs() - 1.0))
    # V 谷：谷底筋、爆震传感器座、水道盖
    d = su(.4, d, box(p, (0, 9.7, 0), (22, .5, .22), .15)); d = su(.4, d, box(stack(rep(x, SP / 2, -4, 4), y, z), (0, 9.7, 0), (.2, .45, 7), .15))
    for bx_ in (-8, 6): d = su(.4, d, cyl(p, (bx_, 10.3, 3.2), 'y', 1.2, 1.0, .1))
    # 前后端面法兰唇边
    lip = I(d - .55, (x.abs() - 22.55).abs() - .5); d = su(.3, d, lip)
    # ---- 内腔 ----
    for sg in (1, -1):
        q = toB(stack(x, y, z * sg)); bx, by, bo = q.unbind(-1); bx = bx - sg * OFF; dx = rep(bx - SP / 2, SP, -2, 1); r = torch.hypot(dx, bo)
        d = S(d, I(r - BORE_R, 5.5 - by))
        jac = I(si(.5, r - 5.6, 4.95 - r), (by - 15.4).abs() - 5.2, -(bx.abs() - 40)); jac = I(jac, bx.abs() - 21.2)
        d = S(d, jac)
        d = S(d, I(torch.hypot(rep(bx, SP, -2, 2), bo.abs() - 5.75) - .5, 19.2 - by))
    bay = I(torch.hypot(y, z) - 7.9, rep(x - SP / 2, SP, -2, 1).abs() - 4.0)
    low = I(y - .02, za - 9.7, x.abs() - 21.7); d = S(d, si(.4, bay, x.abs() - 22), low)
    d = S(d, torch.hypot(y, z) - 2.75)
    if cut: d = I(d, -cutter(p))
    return d
def cut_tag(f0, planes_fn, cutfn, cutmat):
    def t(c, n):
        m = planes_fn(c, n); q = T(c); a = cutfn(q).abs().cpu().numpy() < .03; b = ev(f0, q).cpu().numpy() < -.03
        m[a & b] = cutmat; return m
    return t
def bank_plane_tag(c, n):
    m = np.zeros(len(c), np.int32)
    for sg in (1, -1):
        by = (c[:, 1] + sg * c[:, 2]) * C45; nb = (n[:, 1] + sg * n[:, 2]) * C45; m[(np.abs(by - 21.55) < .04) & (nb > .97)] = 1
        bo = (sg * c[:, 2] - c[:, 1]) * C45; bx = c[:, 0] - sg * OFF; dx = (bx - SP / 2) - SP * np.clip(np.round((bx - SP / 2) / SP), -2, 1)
        m[(np.abs(np.hypot(dx, bo) - BORE_R) < .04) & (by > 5.5) & (by < 21.6)] = 2
    m[(np.abs(np.abs(c[:, 0]) - 23.1) < .04) & (np.abs(n[:, 0]) > .97)] = 1
    m[(np.abs(c[:, 1] + 8.6) < .04) & (np.abs(n[:, 1]) > .97)] = 1
    m[(np.abs(np.hypot(c[:, 1], c[:, 2]) - 2.75) < .04)] = 1
    return m
BB = ((-23.7, -9.2, -23.5), (23.7, 22.6, 23.5))
@part('block', mats=['cast', 'mach', 'bore', 'cut'])
def _(): return bake('block', block_f, *BB, .075, 230000, bank_plane_tag)
@part('block_cut', mats=['cast', 'mach', 'bore', 'cut'])
def _(): return bake('block_cut', lambda p: block_f(p, True), *BB, .075, 230000, cut_tag(block_f, bank_plane_tag, cutter, 3))

@part('caps', mats=['iron', 'mach'])
def _():
    def f(p):
        x, y, z = p.unbind(-1); mx = rep(x, SP, -2, 2); d = ext(U(I(rect(z, y, 0, -1.9, 5.4, 1.88, .4)), circ(z, y, 0, 0, 3.9) + 0), mx, 1.12, .18)
        d = I(d, y + .02); d = S(d, torch.hypot(y, z) - 2.74); d = S(d, I(ext(rect(z.abs(), y, 6.2, -4.2, 1.6, 1.2, .4), mx, 3, 0)))
        return d
    return bake('caps', f, (-22.2, -4.2, -5.7), (22.2, .1, 5.7), .06, 20000, plane_tag([('y', -.02), ('y', -3.78)]))
for mx_ in MX: bolts(BOLTS, 'M10', [(mx_, -3.78, s * 3.75) for s in (1, -1)], (0, -1, 0))

def sump_f(p, cut=False):
    x, y, z = p.unbind(-1); za = z.abs()
    fl = ext(rect(z, y, 0, -9.2, 12.1, .6, .2), x, 23.1, .3)
    w = 10.6 + (y + 9.5) * .33; pan = I(za - w, x.abs() - (22.2 + (y + 9.5) * .25), -13.9 - y, y + 9.0); pan = pan * .93
    pan = si(1.6, za - w, x.abs() - (22.2 + (y + 9.5) * .25), -13.9 - y); pan = I(pan, y + 9.0) * .93
    d = su(.7, fl, pan)
    r = I(ext(rect(z, y, 0, -11.9, 11.4, 2.7, .6), rep(x, 2.6, -8, 8), .17, .12), za - (w + .55)); d = su(.45, d, r)
    d = su(.5, d, box(p, (0, -13.8, 0), (21.5, .45, .2), .15), box(p, (0, -13.8, 5), (21.0, .4, .2), .15), box(p, (0, -13.8, -5), (21.0, .4, .2), .15))
    for zx in RAIL_X: d = su(.35, d, I(torch.hypot(x - zx * .985, za - 11.75) - .92, (y + 9.45).abs() - .95))
    d = su(.4, d, cyl(p, (14, -13.9, 4.2), 'y', 1.7, .5, .15), cyl(p, (-9, -13.9, -4.2), 'y', 1.7, .5, .15))
    # 油泵壳（左侧）与回油接头
    d = su(.8, d, cyl(p, (-6, -11, 11.2), 'x', 2.1, 5, .5), cyl(p, (10, -11.3, -11.2), 'x', 2.3, 4.5, .5))
    inn = si(1.2, za - w + .55, x.abs() - (21.6 + (y + 9.5) * .25), -13.3 - y); d = S(d, inn)
    if cut: d = I(d, -I(cutter(p), -11.5 - y))
    return d
@part('sump', mats=['cast', 'mach', 'cut'])
def _(): return bake('sump', sump_f, (-23.6, -14.8, -14.5), (23.6, -8.4, 14.5), .07, 90000, plane_tag([('y', -8.6), ('y', -14.4), ('x', 23.1), ('x', -23.1)]))
for zx in RAIL_X: bolts(BOLTS, 'M6', [(zx * .985, -10.4, s * 11.75) for s in (1, -1)], (0, -1, 0))
bolts(BOLTS, 'M14', [(14, -14.4, 4.2), (-9, -14.4, -4.2)], (0, -1, 0))

# ---------- 前盖 ----------
def front_out(z, y):
    d = rect(z, y, 0, -.6, 9.8, 8.0, 2.0)
    for s in (1, -1): d = su(3.0, d, seg2(z, y, (s * 5.0, 6.0), (s * 13.2, 14.2), 6.0))
    return su(3.0, d, circ(z, y, 0, 14.0, 6.2))
F_BOLT = [(9.0, -7.2), (3.2, -7.9), (-3.2, -7.9), (-9.0, -7.2), (10.2, -1.5), (-10.2, -1.5), (11.8, 4.6), (-11.8, 4.6), (17.4, 8.6), (-17.4, 8.6), (19.2, 14.4), (-19.2, 14.4), (15.0, 20.0), (-15.0, 20.0), (8.6, 19.5), (-8.6, 19.5)]
def front_f(p):
    x, y, z = p.unbind(-1); o = front_out(z, y); w = x - FRONT      # w<0 朝前
    d = ext(o, w + .9, .9, .3)
    d = su(.35, d, ext(I(o - .15, -(o + .65)), w + 1.15, 1.15, .25))     # 周边凸缘
    d = su(.9, d, cyl(p, (FRONT - 1.6, 0, 0), 'x', 5.2, 1.8, .5))          # 曲轴油封座
    # 水泵蜗壳
    a = torch.atan2(y - 14, z); vol = torch.hypot(z, y - 14) - (5.2 + .22 * (a + math.pi)); d = su(.8, d, ext(vol, w + 2.1, 1.9, .9))
    d = su(.9, d, cylab(p, (FRONT - 2.2, 15, 5), (FRONT - 2.2, 21.5, 7.5), 2.2, .4))
    q1 = toB(p); d = su(.3, d, ext(rect(q1[..., 2], q1[..., 1], 0, 14, 5.9, 7.4, .6), x + 21.95, 1.2, .1))
    # 放射筋
    for a, b in [((5, 4), (14, 14)), ((-5, 4), (-14, 14)), ((8, 1), (17.5, 9.5)), ((-8, 1), (-17.5, 9.5)), ((7, 9), (12.5, 19.5)), ((-7, 9), (-12.5, 19.5)), ((6, -3), (9.4, -6.6)), ((-6, -3), (-9.4, -6.6)), ((0, -5), (0, -7.6)), ((4.6, -2.4), (9.8, -1.5)), ((-4.6, -2.4), (-9.8, -1.5))]:
        d = su(.45, d, ext(seg2(z, y, a, b, .2), w + 1.3, 1.25, .15))
    for z_, y_ in F_BOLT: d = su(.4, d, cyl(p, (FRONT - 1.3, y_, z_), 'x', .95, 1.32, .12))
    # 张紧轮 / 惰轮 / 附件座
    for z_, y_, r, h in [(-10, 12, 1.7, 2.6), (9.4, 5.7, 1.6, 2.6), (-12.5, 1.5, 1.5, 1.8), (12.5, 1.5, 1.5, 1.8), (-13.5, -4.5, 1.4, 1.8), (13.2, -5.5, 1.4, 1.8)]:
        d = su(1.0, d, cyl(p, (FRONT - h, y_, z_), 'x', r, h, .15))
    # 油道凸管
    d = su(.7, d, tube(p, [(FRONT - 1.6, -5.5, -6), (FRONT - 1.9, 1, -8), (FRONT - 1.9, 7, -7.2), (FRONT - 1.6, 13, -8)], .85))
    for z_, y_ in F_BOLT: d = S(d, cyl(p, (FRONT - 2.6, y_, z_), 'x', .38, .9))
    # 铸造编号
    ph = rot(stack(z, y, x), 'z', -45); u = ph[..., 0]; v = ph[..., 1]
    d = su(.05, d, ext(text2(-z, y, '2315753 CB', .75, 'C:/Windows/Fonts/arialbd.ttf', -8.4, 1.0), w + 1.84, .1, .04))
    d = S(d, torch.hypot(y, z) - 3.4)
    return d
@part('frontcover', mats=['cast', 'mach'])
def _(): return bake('frontcover', front_f, (-28.8, -9.2, -20.8), (-20.6, 24, 20.8), .06, 110000, plane_tag([('x', FRONT - 2.62), ('x', FRONT - 5.2), ('x', FRONT - 3.6), ('x', FRONT - 3.4), ('x', FRONT)]))
bolts(BOLTS, 'M8', [(FRONT - 2.62, y_, z_) for z_, y_ in F_BOLT], (-1, 0, 0))

# ---------- 后端正时罩 + 离合器钟壳 ----------
CZ = [b2w(0, CAM_Y, o)[1:] for o in (CAM_O, -CAM_O)]    # (y,z) 排气凸轮、进气凸轮
def rear_out(z, y):
    za = z.abs(); d = circ(z, y, 0, 0, 16.6)
    d = su(4.0, d, rect(z, y, 0, 12, 9.5, 9, 2))
    for (cy_, cz_) in CZ: d = su(3.2, d, circ(za, y, cz_, cy_, 6.1))
    d = su(3.0, d, seg2(za, y, (12, 9), (20, 18), 5.2))
    # 必须把正时链的整条走向包进去（曲轴链轮 → 两凸轮，含导轨外鼓量）
    (ye, ze), (yi, zi) = CZ; h = U(seg2(za, y, (0, 0), (ze, ye), 4.5, 6.9), seg2(za, y, (0, 0), (zi, yi), 4.5, 6.9)); d = su(2.4, d, h)
    return d
R_BOLT = []
def _rb(n=26):
    """轮廓线上最远点采样放螺栓座"""
    g = torch.stack(torch.meshgrid(torch.linspace(-34, 34, 1400, device=DEV), torch.linspace(7.5, 34, 560, device=DEV), indexing='ij'), -1).view(-1, 2)
    v = rear_out(g[:, 0], g[:, 1]); P = g[(v.abs() < .05)].cpu().numpy(); P = P[(P[:, 1] > 9)]
    out = [P[np.argmin(np.abs(P[:, 0]) + np.abs(P[:, 1] - 21))]]; d = np.full(len(P), 1e9)
    for _ in range(n - 1): d = np.minimum(d, np.linalg.norm(P - out[-1], axis=1)); out.append(P[np.argmax(d)])
    return [tuple(float(t) for t in q) for q in out]
BELL_R = 16.6; BELL_X = 33.6
BELL_A = [12, 34, 56, 78, 102, 124, 146, 168, 192, 214, 236, 258, 282, 304, 326, 348]
def rear_f(p, cut=False):
    x, y, z = p.unbind(-1); za = z.abs(); o = rear_out(z, y); w = x - REAR; r = torch.hypot(y, z)
    d = ext(o, w - 1.95, 1.95, .5)
    d = su(.4, d, ext(I(o - .2, -(o + .9)), w - .6, .6, .2))
    # 凸轮相位器圆顶
    for (cy_, cz_) in CZ:
        rc = torch.hypot(za - cz_, y - cy_); d = su(1.0, d, ext(rc - 5.35, w - 2.6, 2.6, .8)); d = su(.5, d, ext(rc - 2.5, w - 3.0, 2.9, .35))
        d = ss(.25, d, ext(rc - 1.6, w - 6.2, .55, .1))
        for k in range(4): a = math.radians(45 + 90 * k); d = su(.2, d, cyl(stack(w, y, za), (5.1, cy_ + 4 * math.cos(a), cz_ + 4 * math.sin(a)), 'x', .42, .28, .08))
    # 左列缸盖/缸体后端与正时罩之间的过渡段
    q0 = toB(stack(x, y, -z)); d = su(.3, d, ext(U(rect(q0[..., 2], q0[..., 1], 0, 22, 6.9, 10.0, .6), torch.hypot(q0[..., 2].abs() - CAM_O, q0[..., 1] - 32.7) - 3.2, rect(q0[..., 2], q0[..., 1], 0, 32.8, 5.2, 1.5, .5)), x - 21.95, 1.22, .1))
    # 三角筋网
    for a, b in [((3, 15.5), (11, 20)), ((11, 20), (13.5, 11.5)), ((3, 15.5), (13.5, 11.5)), ((0, 21), (6, 14)), ((9, 13.5), (17.5, 22)), ((16.2, 6.5), (24.5, 14.5)), ((13.6, 9), (21.5, 17.5)), ((1.2, 14.8), (1.2, 21)), ((7, 20.8), (7, 14.5)), ((25, 14), (22, 22)), ((17, 24), (22.5, 19))]:
        d = su(.5, d, ext(seg2(za, y, a, b, .2), w - 2.2, 2.35, .15))
    for z_, y_ in R_BOLT: d = su(.35, d, cyl(p, (REAR + 1.5, y_, z_), 'x', .95, 1.5, .12))
    # 链仓
    d = S(d, I(o + .75, (w - 1.65).abs() - 1.72)); 
    for (cy_, cz_) in CZ: d = S(d, ext(torch.hypot(za - cz_, y - cy_) - 4.98, w - 2.4, 2.3, .4))
    # 钟壳
    lob = r - (BELL_R + .55 * cl(torch.cos(torch.atan2(z, y) * 16) - .1, min=0))
    bell = ext(I(lob, -(r - 14.6)), x - 29.4, 4.2, .25)
    bell = I(bell, -box(p, (31, -19.8, 0), (4, 4.6, 9), .5))
    d = su(.9, d, bell); d = su(.5, d, ext(I(r - 17.6, -(r - 14.3), -y - 15.6), x - 32.8, .8, .2))
    # 钟壳法兰上的减重孔与螺孔
    for a in range(0, 360, 1):
        pass
    ang = torch.rad2deg(torch.atan2(z, y)) % 360
    pk = I(ext((torch.hypot(rep(ang, 22.5, 0, 16) * math.pi / 180 * 15.9 , (r - 15.75))) - .82, x - 33, 1.6, .1)); d = S(d, pk)
    # 内腔放射筋
    inner = I(r - 14.55, (x - 28.6).abs() - 1.55); d = S(d, inner)
    pp = polar(p, 22, 'x'); d = su(.35, d, I(ext(rect(pp[..., 1], x, 9.6, 27.1, 4.7, .35 + 0, .1), pp[..., 2], .16, .1)))
    d = su(.5, d, I(ext(I(r - 6.3, -(r - 5.0)), x - 27.4, .9, .2)))
    for k, (rr, aa) in enumerate([(9.5, 210), (9.5, 150), (11.5, 95), (11.5, 265), (8.6, 30), (10.8, -38)]):
        a = math.radians(aa); c = (27.6, rr * math.cos(a), rr * math.sin(a)); d = su(.4, d, cyl(p, c, 'x', 1.1, .9, .12)); d = S(d, cyl(p, (28.4, c[1], c[2]), 'x', .5, .8))
    # 起动机窗
    d = su(.5, d, cyl(p, (27.6, -8.2, -9.6), 'x', 3.0, .9, .2)); d = S(d, cyl(p, (27, -8.2, -9.6), 'x', 2.35, 3))
    d = S(d, r - 4.75)
    d = I(d, 14.9 - 0 + -y - 31.4 + 0 * y)                       # 底部削平 y>-16.5
    if cut: d = S(d, I(25.95 - x, 3.2 - z, 11.2 - y, -(o + 1.0) * 0 - 1))
    return d
def rcut(p):
    x, y, z = p.unbind(-1); return I(25.95 - x, 3.2 - z, 11.2 - y)
R_BOLT = _rb()
R_BOLT = [(z, y) for z, y in R_BOLT]
def _pull():   # 螺栓座向内缩 0.35 让凸台半露在轮廓外
    out = []
    for z, y in R_BOLT:
        q = torch.tensor([[z, y]], device=DEV); e = .05
        g = [float(rear_out(q[:, 0] + e, q[:, 1]) - rear_out(q[:, 0] - e, q[:, 1])), float(rear_out(q[:, 0], q[:, 1] + e) - rear_out(q[:, 0], q[:, 1] - e))]; n = math.hypot(*g); out.append((z - g[0] / n * .1, y - g[1] / n * .1))
    return out
R_BOLT = _pull()
rear_tag = plane_tag([('x', 33.6), ('x', REAR + 3.0), ('x', REAR), ('x', 28.5), ('x', 28.3)])
RB = ((20.6, -17, -34.8), (34, 34.8, 34.8))
@part('rearcase', mats=['cast', 'mach', 'cut'])
def _(): return bake('rearcase', rear_f, *RB, .065, 190000, rear_tag)
@part('rearcase_cut', mats=['cast', 'mach', 'cut'])
def _(): return bake('rearcase_cut', lambda p: rear_f(p, True), *RB, .065, 180000, cut_tag(rear_f, rear_tag, rcut, 2))
bolts(BOLTS, 'M8', [(REAR + 3.0, y_, z_) for z_, y_ in R_BOLT], (1, 0, 0))
place('block', 'block', 'block', mode='full'); place('block_cut', 'block', 'block', mode='cut'); place('caps', 'block', 'journal'); place('sump', 'block', 'sump')
place('frontcover', 'block', 'frontcover'); place('rearcase', 'block', 'timingcase', mode='full'); place('rearcase_cut', 'block', 'timingcase', mode='cut')
