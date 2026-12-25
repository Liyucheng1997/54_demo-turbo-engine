from common import *
from p_block import cut_tag
tv = math.tan(math.radians(VT)); sv, cv_ = math.sin(math.radians(VT)), math.cos(math.radians(VT))
def bx_cut(p): return I(-p[..., 2], p[..., 0] - (1.15 - OFF), -20.6 - OFF - p[..., 0])     # 列局部坐标下的剖切体
IN_PORT = [(1.9, 22.7, -2.25), (1.7, 24.2, -3.0), (.85, 25.8, -4.9), (0, 26.9, -8.4)]
EX_PORT = [(1.9, 22.6, 2.2), (1.7, 23.9, 2.9), (.85, 24.9, 4.9), (0, 25.2, 8.4)]
def ports(dx, by, bo, which, grow=0.):
    q = stack(dx.abs(), by, bo); pts, r = (IN_PORT, [1.4, 1.4, 1.5, 1.95]) if which == 'in' else (EX_PORT, [1.2, 1.2, 1.35, 1.7])
    return tube(q, pts, [v + grow for v in r], 5)
HB = [(x_, o_) for x_ in (-20.8, -10.4, 0, 10.4, 20.8) for o_ in (-7.0, 7.0)]
def head_f(p, cut=False):
    bx, by, bo = p.unbind(-1); dx = rep(bx - SP / 2, SP, -2, 1); mx = rep(bx, SP, -2, 2)
    d = ext(rect(bo, by, 0, 26.55, 6.7, 5.02, .7), bx, 21.9, .35)
    d = su(.7, d, ext(rect(bo, by, 0, 22.3, 7.3, .75, .3), bx, 21.9, .3), ext(rect(bo, by, 0, 30.95, 7.75, .65, .25), bx, 21.9, .25))
    # 排气口凸缘
    d = su(.7, d, ext(U(circ(dx, by, 0, 25.2, 2.55), seg2(dx, by, (-3.1, 26.9), (3.1, 23.5), 1.0)), bo - 6.9, .95, .15))
    # 进气口安装面
    d = su(.6, d, ext(rect(bx, by, 0, 26.9, 21.6, 2.75, .6), bo + 6.9, .95, .15))
    # 竖向螺栓柱 + 加强筋
    d = su(.6, d, I(torch.hypot(mx, bo.abs() - 6.75) - 1.0, (by - 26.5).abs() - 4.9))
    d = su(.35, d, ext(rect(bo, by, 0, 26.5, 7.35, 4.5, .4), rep(bx - 2.6, 5.2, -4, 3), .16, .1))
    d = su(.5, d, cyl(p, (0, 28.9, 6.7), 'x', .9, 21.3, .2))
    # 前端面凸台与堵头（朝前 -x）
    for y_, o_, r in [(28.8, 4.4, 1.9), (28.8, -4.4, 1.9), (24.6, 0, 1.6), (24.4, 5, 1.1), (24.4, -5, 1.1)]:
        d = su(.4, d, cyl(p, (-21.9, y_, o_), 'x', r, .55, .12)); d = S(d, cyl(p, (-22.6, y_, o_), 'x', r * .55, .45, .05))
    # ---- 内腔 ----
    r = torch.hypot(dx, bo)
    d = S(d, I(r - 4.28, by - 21.6 - (1.42 - bo.abs() * tv)))
    d = S(d, ports(dx, by, bo, 'in'), ports(dx, by, bo, 'ex'))
    for s in (-1, 1):
        q = rot(stack(dx.abs() - 1.95, by - V_Y, bo - s * V_O), 'x', s * VT)
        rr = torch.hypot(q[..., 0], q[..., 2]); d = S(d, I(rr - 1.5, 4.2 - q[..., 1]), I(rr - .3, -1 - q[..., 1]))
        d = S(d, I(rr - (1.55 if s < 0 else 1.33), q[..., 1].abs() - .6))
    d = S(d, I(r - 1.3, 25.6 - by), r - .62)
    # 水套
    jac = si(.6, ext(rect(bo, by, 0, 24.3, 5.9, .75, .4), bx, 21, 0), 1.9 - r); jac = I(jac, -(ports(dx, by, bo, 'in', .5)), -(ports(dx, by, bo, 'ex', .5)))
    for s in (-1, 1):
        q = rot(stack(dx.abs() - 1.95, by - V_Y, bo - s * V_O), 'x', s * VT); jac = I(jac, -(torch.hypot(q[..., 0], q[..., 2]) - 1.95))
    d = S(d, jac)
    # 上腔与凸轮轴承座
    top = I(28.9 - by, bo.abs() - 6.9, bx.abs() - 21.3)
    cap_ = I(dx.abs() - .95, 40 * 0 + (torch.minimum(circ(bo, by, CAM_O, 30.4, 2.7), circ(bo, by, -CAM_O, 30.4, 2.7))))
    top = I(top, -cap_, -(r - 1.75)); d = S(d, top)
    for s in (-1, 1): d = S(d, torch.hypot(bo - s * CAM_O, by - CAM_Y) - 1.28)
    # 凸轮轴穿出的后端开口
    if cut: d = I(d, -bx_cut(p))
    return d
def head_tag(c, n):
    m = plane_tag([('y', 21.55), ('y', 31.6), ('z', 7.85), ('z', -7.85), ('x', 21.9), ('x', -22.45)])(c, n)
    return m
HBB = ((-22.8, 21.3, -8.2), (22.1, 32, 8.2))
@part('head', mats=['cast', 'mach', 'cut'])
def _(): return bake('head', head_f, *HBB, .06, 170000, head_tag)
@part('head_cut', mats=['cast', 'mach', 'cut'])
def _(): return bake('head_cut', lambda p: head_f(p, True), *HBB, .06, 170000, cut_tag(head_f, head_tag, bx_cut, 2))

CB = [(x_, o_) for x_ in (-20.6, -13.0, -7.8, -2.6, 2.6, 7.8, 13.0, 20.6) for o_ in (-7.35, 7.35)] + [(x_, 0) for x_ in (-20.6, -10.4, 0, 10.4, 20.6)]
def cover_f(p, cut=False):
    bx, by, bo = p.unbind(-1); dx = rep(bx - SP / 2, SP, -2, 1); ao = bo.abs()
    hump = torch.hypot(ao - CAM_O, by - 32.7) - 3.35
    mid = rect(bo, by, 0, 32.8, 5.2, 1.7, .5)
    prof = I(su(1.6, hump, mid), 31.6 - by)
    # 每缸局部隆起，形成波浪状铸件
    wave = I(torch.hypot(ao - CAM_O, by - 32.7) - 3.62, dx.abs() - 1.6)
    d = si(.8, prof, bx.abs() - 21.9); d = su(.8, d, I(wave, 31.6 - by, bx.abs() - 21.7))
    d = su(.4, d, ext(rect(bo, by, 0, 32.15, 7.85, .55, .2), bx, 21.9, .2))
    # 点火线圈座
    cb = I(U(ext(torch.hypot(dx, bo) - 2.05, by - 34.2, 2.2, .3), ext(seg2(dx, bo, (0, 0), (1.5, 2.6), 1.0), by - 34.2, 2.2, .25))); d = su(.7, d, cb)
    # 横筋
    d = su(.4, d, I(ext(rect(bo, by, 0, 33.6, 6.0, 1.9, .5), rep(bx, SP, -2, 2), .3, .15), hump * 0 - 1))
    d = su(.35, d, box(p, (0, 36.25, CAM_O), (20.5, .28, .22), .12), box(p, (0, 36.25, -CAM_O), (20.5, .28, .22), .12))
    for x_, o_ in CB: h = 1.0 if o_ else 1.95; d = su(.45, d, cyl(p, (x_, 31.6 + h, o_), 'y', .92, h, .15))
    # 加油口 / 高压油泵座 / 传感器座
    d = su(.6, d, cyl(p, (-5.2, 36.0, -CAM_O), 'y', 2.0, 1.0, .2), cyl(p, (10.4, 35.8, CAM_O), 'y', 1.4, .9, .2), cyl(p, (-10.4, 35.8, CAM_O), 'y', 1.2, .9, .2))
    d = S(d, I(I(su(1.6, hump, mid) + .5, bx.abs() - 21.4), -(torch.hypot(dx, bo) - 1.75))); d = S(d, torch.hypot(dx, bo) - 1.3)
    if cut: d = I(d, -bx_cut(p))
    return d
CVB = ((-22.2, 31.4, -8.6), (22.2, 37.4, 8.6))
@part('cover', mats=['redwrinkle', 'cut'])
def _(): return bake('cover', cover_f, *CVB, .055, 110000)
@part('cover_cut', mats=['redwrinkle', 'cut'])
def _():
    return bake('cover_cut', lambda p: cover_f(p, True), *CVB, .055, 110000, cut_tag(cover_f, lambda c, n: np.zeros(len(c), np.int32), bx_cut, 1))
place('head', 'head', 'head', 'b0', 'both'); place('head', 'head', 'head', 'b1', 'full'); place('head_cut', 'head', 'head', 'b1', 'cut')
place('cover', 'head', 'cover', 'b0', 'both'); place('cover', 'head', 'cover', 'b1', 'full'); place('cover_cut', 'head', 'cover', 'b1', 'cut')
bank_bolts('M6', [(x_, 33.6 if o_ else 35.5, o_) for x_, o_ in CB], (0, 1, 0))
