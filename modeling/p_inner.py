from common import *
import p_misc
BOLT_MESH = p_misc.BOLT_MESH
PH = [0, 180, 180, 0]
# ---------- 平面曲轴（曲柄 0° 时 1/4 缸曲柄销朝 +y） ----------
@part('crank', mats=['forged', 'ground', 'steel'])
def _():
    def f(p):
        x, y, z = p.unbind(-1); r0 = torch.hypot(y, z); d = None
        for j in range(4):
            s = 1 if PH[j] == 0 else -1; yy = y * s; u = x - CX[j]; au = u.abs()
            web = ext(su(.8, seg2(z, yy, (0, -.2), (0, STROKE_R), 3.25, 2.75), I(torch.hypot(z, yy) - 5.75, z.abs() * .80 + yy + 1.0, )), au - 3.13, .74, .28)
            web = ss(.3, web, I(cap(p * T([1, s, 1]), (CX[j] - 6, 5.6, 0), (CX[j] + 6, 5.6, 0), 1.1), 1 - yy))
            pin = ext(torch.hypot(z, yy - STROKE_R) - 2.12, u, 3.2, 0); w = su(.32, web, pin)
            w = S(w, I(torch.hypot(z, yy - STROKE_R) - .75, au - 9))            # 减重孔
            w = S(w, cylab(stack(u, yy, z), (0, STROKE_R, 0), (1.15, STROKE_R + 2.6, .4), .2), cylab(stack(u, yy, z), (0, STROKE_R, 0), (-1.15, STROKE_R + 2.6, .4), .2))
            d = w if d is None else U(d, w)
        m = I(r0 - 2.6, rep(x, SP, -2, 2).abs() - 1.95, x.abs() - 22.6); d = su(.32, d, m)
        for k in range(-2, 3): d = S(d, cylab(p, (k * SP, 0, 0), (k * SP, 3, 1), .2))
        d = U(d, lathe(p, (0, 0, 0), 'x', [(-30.0, 0), (-30.0, 1.9), (-26.8, 1.95), (-26.6, 3.3), (-22.9, 3.3), (-22.7, 2.6), (-22, 2.6), (-22, 0)], .04), lathe(p, (0, 0, 0), 'x', [(22, 0), (22, 2.6), (23.0, 2.6), (23.1, 3.0), (26, 3.0), (26.1, 4.55), (28.3, 4.55), (28.3, 0)], .04))
        p10 = polar(p, 10, 'x'); d = S(d, cyl(p10, (28.5, 3.35, 0), 'x', .55, 1.4)); return S(d, cyl(p, (28.6, 0, 0), 'x', 1.5, 1.5, .1))
    def tag(c, n):
        r = np.hypot(c[:, 1], c[:, 2]); nr = np.abs(n[:, 0]) < .3; m = np.zeros(len(c), np.int32); m[(np.abs(r - 2.6) < .05) & nr] = 1
        for j in range(4): s = 1 if PH[j] == 0 else -1; m[(np.abs(np.hypot(c[:, 1] - s * STROKE_R, c[:, 2]) - 2.12) < .05) & nr & (np.abs(c[:, 0] - CX[j]) < 2.45)] = 1
        m[(c[:, 0] > 23) | (c[:, 0] < -22.8)] = 2; return m
    return bake('crank', f, (-30.2, -7.2, -5.9), (28.5, 7.2, 5.9), .055, 90000, tag)
# ---------- 活塞（原点 = 活塞销中心，顶面 y=3.0） ----------
@part('piston', mats=['pistonal', 'steeldk', 'black'])
def _():
    def f(p, cut=False):
        x, y, z = p.unbind(-1); r = torch.hypot(x, z); d = ext(r - 4.27, y - .35, 2.65, .06)
        for yy, h in ((2.42, .09), (1.92, .09), (1.38, .14)): d = S(d, I(ext((r - 4.3).abs() - .38, y - yy, h, .01)))
        # 裙部：两侧推力面保留（±z），销座侧收窄（±x）
        d = S(d, si(.8, 3.05 - x.abs() , y - .95)); d = S(d, si(.5, -(z.abs() - .2) - 0 + .0 * x, 1e-3 * y + (y + 1.35) * 1.0 + (1.6 - z.abs() * .55))) if False else d
        inner = si(.7, r - 3.55, y - 2.05); inner = I(inner, -(su(.7, I(x.abs() * -1 + 1.35, circ(y, z, 0, 0, 1.62)), I(x.abs() * -1 + 1.35, rect(y, z, 1.4, 0, 1.6, 1.0, .3))))); d = S(d, inner)
        d = S(d, circ(y, z, 0, 0, 1.12))
        # 裙底拱形
        d = S(d, I(y + 1.55 - .11 * z * z, 0 * x - 1))
        # 顶面：浅凹坑 + 4 个气门避让
        d = ss(.25, d, ell(p, (0, 3.75, 0), (2.7, 1.15, 2.4)))
        for s in (1, -1):
            q = rot(stack(x.abs() - 1.95, y - 3.02, z + s * 2.05), 'x', -s * VT); d = ss(.08, d, ext(torch.hypot(q[..., 0], q[..., 2]) - (1.72 if s > 0 else 1.5), q[..., 1] - .28, .42, .05))
        return d
    a = bake('piston', f, (-4.4, -2.6, -4.4), (4.4, 3.1, 4.4), .045, 24000)
    rs = [revolve([(yy - h, 4.0), (yy - h, 4.315), (yy + h, 4.315), (yy + h, 4.0)], 'y', 72) for yy, h in ((2.42, .07), (1.92, .07), (1.38, .12))]; return merge(a, *rs, mats=[0, 1, 1, 1])
@part('wristpin', mats=['ground'])
def _(): return revolve([(-2.9, .62), (-2.9, 1.02), (-2.82, 1.1), (2.82, 1.1), (2.9, 1.02), (2.9, .62), (-2.9, .62)], 'x', 40)
# ---------- 钛合金连杆（原点 = 大端中心，小端 y=14.4，厚度沿 x） ----------
@part('rod', mats=['titan', 'mach', 'steeldk'])
def _():
    def f(p):
        x, y, z = p.unbind(-1); ax = x.abs(); big = torch.hypot(y, z); sm = torch.hypot(y - ROD, z); hw = 1.55 - .55 * cl((y - 2) / 11, 0, 1)
        sh = ext(I(z.abs() - hw, (y - 7.2).abs() - 6.8), x, .82, .12); d = su(1.0, sh, ext(big - 2.72, x, 1.04, .1), ext(sm - 1.55, x, 1.0, .1)); d = su(.5, d, ext(rect(z, y, 0, -.35, 2.95, 1.35, .5), x, 1.0, .12))
        for s in (1, -1): d = su(.3, d, cylab(p, (0, -1.75, s * 2.45), (0, 1.55, s * 2.45), .72, .08))
        poc = ext(I(z.abs() - hw + .42, -(big - 3.3), -(sm - 1.95), (y - 7.5).abs() - 6), ax - .82, .47, .1); d = ss(.2, d, poc)
        d = S(d, big - 2.16, sm - 1.12); d = S(d, I((y - .0).abs() - .012, big - 5)); d = su(.2, d, I(cylab(p, (0, ROD + 1.3, 0), (0, ROD + 1.75, 0), .3, .05), sm * 0 - 1)); return d
    def tag(c, n): m = np.zeros(len(c), np.int32); m[(np.abs(np.abs(c[:, 0]) - 1.04) < .03) & (np.abs(n[:, 0]) > .97)] = 1; m[np.abs(np.hypot(c[:, 1], c[:, 2]) - 2.16) < .04] = 1; m[np.abs(np.hypot(c[:, 1] - ROD, c[:, 2]) - 1.12) < .04] = 1; return m
    a = bake('rod', f, (-1.2, -3.4, -3.4), (1.2, 16.3, 3.4), .045, 16000, tag); bs = [xform(BOLT_MESH('M8'), Rm('x', 180), (0, -1.75, s * 2.45)) for s in (1, -1)]
    for b in bs: b['M'][:] = 2
    return merge(a, *bs)
# ---------- 气门组（局部：y=0 密封面，沿 +y 为杆） ----------
def valve(R): return revolve([(-.12, .001), (-.12, R - .12), (-.02, R), (.12, R), (.3, R - .2), (.55, R * .62), (.95, R * .38), (1.5, .36), (2.2, .3), (V_LEN - .5, .3), (V_LEN - .45, .24), (V_LEN - .3, .24), (V_LEN - .25, .3), (V_LEN - .04, .3), (V_LEN, .25), (V_LEN, .001)], 'y', 48, 25)
@part('valve_in', mats=['steel'])
def _(): return valve(1.62)
@part('valve_ex', mats=['heat'])
def _(): return valve(1.38)
@part('bucket', mats=['ground', 'steeldk'])
def _():
    a = revolve([(V_LEN - .75, 1.28), (V_LEN - .75, 1.42), (V_LEN + BUCKET - .06, 1.42), (V_LEN + BUCKET, 1.36), (V_LEN + BUCKET, .001)], 'y', 48); b = revolve([(V_LEN - 1.05, .32), (V_LEN - 1.0, 1.05), (V_LEN - .85, 1.22), (V_LEN - .7, 1.22), (V_LEN - .45, .85), (V_LEN - .4, .3)], 'y', 40); return merge(a, b, mats=[0, 1])
SPR_H = V_LEN - 1.05 - 4.25
@part('spring', mats=['steel'])
def _():
    def h(r, n, w, s=1): t = np.linspace(0, 1, int(n * 18)); e = np.clip(np.minimum(t, 1 - t) * n / .9, 0, 1); k = np.cumsum(.25 + .75 * e); k = (k - k[0]) / (k[-1] - k[0]); a = s * t * n * 2 * np.pi; return sweep(np.stack([r * np.cos(a), w + k * (SPR_H - 2 * w), r * np.sin(a)], 1), w, 10, 1)
    return merge(h(1.08, 6.5, .155), h(.72, 7.5, .11, -1))
# ---------- 凸轮（支撑函数轮廓：基圆 + 桃尖圆的凸包） ----------
def lobe(L):
    rn = .6; D_ = CAM_RB + L - rn
    def f(p): x, y, z = p.unbind(-1); a = math.acos((CAM_RB - rn) / D_); d2 = seg2(z, y, (0, 0), (0, -D_), CAM_RB, rn)
        # 圆锥胶囊近似凸包
    b = math.acos((CAM_RB - rn) / D_); th = np.linspace(0, 2 * np.pi, 121)[:-1]; pts = []
    for t in th:      # t: 与桃尖(-y)方向夹角
        tt = (t + np.pi) % (2 * np.pi) - np.pi
        c, r = ((0, D_), rn) if abs(tt) < b else ((0, 0), CAM_RB); pts.append((c[0] + r * math.sin(tt), -(c[1] + r * math.cos(tt))))
    P = np.array(pts); w = .72; k = len(P); bev = .06; ring = []
    for x_, g in ((-w, bev), (-w + bev, 0), (w - bev, 0), (w, bev)): n = P / np.linalg.norm(P, axis=1, keepdims=True); q = P - n * g; ring.append(np.stack([np.full(k, x_), q[:, 1], q[:, 0]], 1))
    V = np.vstack(ring + [[[-w, 0, 0]], [[w, 0, 0]]]); F_ = []; j = np.arange(k); jj = (j + 1) % k
    for i in range(3): a = i * k; F_ += [np.stack([a + j, a + jj, a + k + jj], 1), np.stack([a + j, a + k + jj, a + k + j], 1)]
    F_ += [np.stack([np.full(k, 4 * k), jj, j], 1), np.stack([np.full(k, 4 * k + 1), 3 * k + j, 3 * k + jj], 1)]; F_ = np.vstack(F_); g = finish(V, F_, 30); t = g['P'][g['F']]
    return g if np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() > 0 else finish(V, F_[:, ::-1], 30)
@part('lobe_in', mats=['ground'])
def _(): return lobe(1.05)
@part('lobe_ex', mats=['ground'])
def _(): return lobe(.95)
@part('camshaft', mats=['forged', 'ground', 'steel'])
def _():
    sh = revolve([(-21.6, .55), (-21.6, .98), (22.6, .98)], 'x', 40); jr = [revolve([(c - .95, .98), (c - .95, 1.24), (c + .95, 1.24), (c + .95, .98)], 'x', 48) for c in CX]; hx = [revolve([(c - .5, .98), (c - .5, 1.3), (c + .5, 1.3), (c + .5, .98)], 'x', 6, 20) for c in (-10.4, 10.4)]; return merge(sh, *jr, *hx, mats=[0] + [1] * 4 + [2] * 2)
# ---------- 正时：链轮 / VVT 相位器 / 滚子链节 / 导轨 ----------
PITCH = .8; NCR, NCAM = 19, 38; rP = lambda n: PITCH / (2 * math.sin(math.pi / n))
def sprocket(n, hub, holes=0, w=.27, name=''):
    R = rP(n)
    def f(p):
        x, y, z = p.unbind(-1); r = torch.hypot(y, z); pp = polar(p, n, 'x', 180 / n); d2 = r - R - .3; ro = circ(polar(p, n, 'x')[..., 1], polar(p, n, 'x')[..., 2], R, 0, .265); d2 = ss(.06, d2, ro); q = polar(p, n, 'x', 180 / n); d2 = I(d2, (q[..., 2].abs() - .24) + (q[..., 1] - R) * .45); d = ext(d2, x, w, .05); d = U(d, ext(r - hub, x, w + .35, .1)) if hub else d
        if holes: hq = polar(p, holes, 'x'); d = S(d, cyl(hq, (0, (R + hub) / 2, 0), 'x', (R - hub) * .30, 2))
        return S(d, r - 1.0)
    return bake(name, f, (-w - .5, -R - .5, -R - .5), (w + .5, R + .5, R + .5), .04, n * 260)
@part('sprocket_crank', mats=['steeldk'])
def _(): a = sprocket(NCR, 0, w=.25, name='spr_c'); return merge(xform(a, t=(CHAIN_X[0], 0, 0)), xform(a, t=(CHAIN_X[1], 0, 0)))
@part('sprocket_cam', mats=['steeldk', 'castdk', 'steel'])
def _():
    a = sprocket(NCAM, 3.6, 0, name='spr_k')
    def f(p): x, y, z = p.unbind(-1); r = torch.hypot(y, z); d = ext(r - 3.75, x - 1.05, .75, .2); d5 = polar(p, 5, 'x'); d = su(.3, d, cyl(d5, (1.5, 2.8, 0), 'x', .62, .45, .1)); d = ss(.15, d, ext(I(r - 2.1, 1.5 - r), x - 1.9, .25, .05)); return S(d, r - .8)
    b = bake('vvt', f, (.2, -4, -4), (2.2, 4, 4), .045, 8000); bs = [xform(BOLT_MESH('M6'), Rm('z', -90), (1.95, 2.8 * math.cos(t), 2.8 * math.sin(t))) for t in np.arange(5) * 2 * np.pi / 5] + [xform(BOLT_MESH('M10'), Rm('z', -90), (1.75, 0, 0))]; return merge(a, b, *bs, mats=[0, 1] + [2] * 6)
@part('link', mats=['steel', 'steeldk'])
def _():      # 一个节距：外片 + 滚子（沿 +z 方向长度 PITCH，轴 x）
    def pl(p, w): x, y, z = p.unbind(-1); d = su(.18, circ(z, y, 0, 0, .33), circ(z, y, PITCH, 0, .33), rect(z, y, PITCH / 2, 0, .4, .2, .05)); return ext(d, x.abs() - w, .055, .02)
    a = bake('lnk', lambda p: pl(p, .42), (-.55, -.4, -.4), (.55, .4, 1.2), .03, 420); r = revolve([(-.3, .001), (-.3, .25), (.3, .25), (.3, .001)], 'x', 14); pn = revolve([(-.52, .001), (-.52, .13), (.52, .13), (.52, .001)], 'x', 10); return merge(a, r, pn, mats=[0, 1, 1])
@part('link2', mats=['steeldk'])
def _():
    def pl(p, w): x, y, z = p.unbind(-1); d = su(.18, circ(z, y, 0, 0, .33), circ(z, y, PITCH, 0, .33), rect(z, y, PITCH / 2, 0, .4, .2, .05)); return ext(d, x.abs() - w, .05, .02)
    a = bake('lnk2', lambda p: pl(p, .33), (-.45, -.4, -.4), (.45, .4, 1.2), .03, 420); r = revolve([(-.28, .001), (-.28, .25), (.28, .25), (.28, .001)], 'x', 14); return merge(a, r)
def chain_loop(b):
    """闭合链条中心线（世界 z,y）：曲轴链轮 → 排气凸轮 → 进气凸轮；返回每节位置"""
    c = [(0., 0., rP(NCR))] + [(b2w(0, CAM_Y, o)[2], b2w(0, CAM_Y, o)[1], rP(NCAM)) for o in (CAM_O, -CAM_O)]; n = 3; P = []; th = []
    for i in range(n): a, q = c[i], c[(i + 1) % n]; D = np.array([q[0] - a[0], q[1] - a[1]]); th.append(math.atan2(D[1], D[0]) + math.asin((a[2] - q[2]) / np.linalg.norm(D)))
    for i in range(n):
        z, y, r = c[i]; a0, a1 = th[i - 1], th[i]; d = (a1 - a0) % (2 * math.pi)
        for t in np.linspace(0, 1, 60): a = a0 + d * t; P.append((z + r * math.sin(a), y - r * math.cos(a)))
        q = c[(i + 1) % n]; e = (q[0] + q[2] * math.sin(a1), q[1] - q[2] * math.cos(a1)); s0 = P[-1]
        for t in np.linspace(0, 1, 60)[1:-1]:      # 长边轻微外鼓（导轨 / 张紧器）
            bow = .55 * math.sin(math.pi * t) * (1 if i != 1 else 0); P.append((s0[0] + (e[0] - s0[0]) * t + bow * math.sin(a1), s0[1] + (e[1] - s0[1]) * t - bow * math.cos(a1)))
    P = np.array(P); P = np.vstack([P, P[:1]]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; k = int(round(L[-1] / PITCH / 2) * 2); s = np.linspace(0, L[-1], k * 4, endpoint=False); return np.stack([np.interp(s, L, P[:, i]) for i in (0, 1)], 1), k, float(L[-1])
_c, _k, _L = chain_loop(1); EXTRA['chain'] = dict(pts=[[round(float(a), 3), round(float(b), 3)] for a, b in _c], links=_k, len=round(_L, 3), x=CHAIN_X, camO=round(CAM_O, 4), camY=round(CAM_Y, 4), rc=round(rP(NCR), 4))
@part('chainguide', mats=['black', 'steel'])
def _():   # 右列外侧张紧导轨 + 内侧固定导轨（世界坐标）
    n = len(_c); L = _L; out = []
    def off(i0, i1, o): P = _c[np.arange(i0, i1) % n]; t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); N = np.stack([t[:, 1], -t[:, 0]], 1); return P + N * o
    segs = []; dd = np.linalg.norm(_c, axis=1); straight = [i for i in range(n) if 6 < dd[i] < 24]; br = np.where(np.diff(straight) > 1)[0]; g = np.split(np.array(straight), br + 1)
    for s in g:
        if len(s) < 40: continue
        P = off(s[0], s[-1], .72)[::6]; f = lambda p, P=P: (lambda d: ext(d, p[..., 0] - CHAIN_X[1], .42, .1))(U(*[seg2(p[..., 2], p[..., 1], P[i], P[i + 1], .32) for i in range(len(P) - 1)])); lo = (CHAIN_X[1] - .6, P[:, 1].min() - .5, P[:, 0].min() - .5); hi = (CHAIN_X[1] + .6, P[:, 1].max() + .5, P[:, 0].max() + .5); out.append(bake('guide', f, lo, hi, .06, 3000))
    return merge(*out)
place('chainguide', 'head', 'timing', mode='both')
# ---------- 火花塞（y=0 端面，朝 +y） ----------
@part('plug', mats=['steel', 'ceramic', 'gold', 'steeldk'])
def _():
    th = [(0, .001), (0, .58)] + [q for k in range(14) for q in ((.08 + k * .125, .5), (.14 + k * .125, .585))] + [(1.9, .5), (1.95, .8), (2.15, .8)]; a = revolve(th + [(2.15, .78)], 'y', 28, 20); hx = revolve([(2.15, .001), (2.15, .92), (3.2, .92), (3.2, .001)], 'y', 6, 20); c = revolve([(3.2, .62), (3.7, .56), (5.2, .5)] + [q for k in range(4) for q in ((5.3 + k * .28, .42), (5.45 + k * .28, .5))] + [(6.5, .4), (6.5, .001)], 'y', 28); t = revolve([(6.5, .001), (6.5, .3), (7.3, .3), (7.4, .001)], 'y', 20); e = revolve([(-.28, .001), (-.28, .13), (0, .14)], 'y', 16); g = sweep([(.45, 0, 0), (.45, -.3, 0), (.25, -.42, 0), (-.12, -.42, 0)], .1, 10, 8); i = revolve([(-.1, .001), (-.1, .24), (0, .3)], 'y', 20); return merge(a, hx, c, t, e, g, i, mats=[0, 0, 1, 0, 2, 3, 1])
EXTRA['vt'] = dict(tilt=VT, o=V_O, y=V_Y, len=V_LEN, bucket=BUCKET, rb=CAM_RB, sprY=4.25, sprH=round(SPR_H, 4), rn=.6)
