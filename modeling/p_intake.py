from common import *
from p_block import cut_tag
# 进气箱（右侧为准；x 相对本列缸心，y/z 为世界坐标）
PORT = b2w(0, 26.9, -7.85)[1:]           # 缸盖进气口 (y,z)
def pl_cut(p): x, y, z = p.unbind(-1); return I(9.2 - z, x - 0.0, -10.4 - x)
TB = (-13.2, 40.2, 17.6)                  # 节气门法兰中心，朝 +z
def plen_f(p, cut=False, solid=False):
    x, y, z = p.unbind(-1); dx = rep(x - SP / 2, SP, -2, 1)
    def body(g):   # g: 向内收缩量
        t = cl((x + 17) / 38, 0, 1); hy = 5.2 - 2.2 * t; hz = 6.0 - 1.1 * t; cy_ = 39.8 + .9 * t; cz_ = 9.0 - .6 * t
        k = torch.stack([(y - cy_) / hy, (z - cz_) / hz], -1); q = ln(k); lobe = (q - 1) * torch.minimum(hy, hz) * .92 + g
        lobe = si(1.6, lobe, (x - 1.6).abs() - 19.4 + g)
        d = su(3.0, lobe, tube(p, [(-13.2, 40.2, 9), (-13.2, 40.2, 13), (-13.2, 40.2, 16.8)], 4.15 - g, 3))
        for cx_ in CX: d = su(2.2, d, tube(stack(x - cx_, y, z), [(0, PORT[0] + .1, PORT[1] - .1), (0, PORT[0] + 2.2, PORT[1] - 2.2), (0, PORT[0] + 6.5, 9.3), (0, 37.5, 9.0)], [2.15 - g, 2.2 - g, 2.35 - g, 3.1 - g], 6))
        return d
    d = body(0.)
    # 翼形顶板
    top = poly2(x, z, [(-19.6, 2.4), (-20.4, 9.5), (-18.4, 15.6), (-13, 17.6), (-6, 16.6), (6, 14.6), (15, 12.4), (22.6, 9.4), (23.4, 6.0), (21.6, 2.2)]) - .5
    yt = 45.4 - .075 * (z - 2) - .0016 * (x - 1) ** 2 - .02 * cl(z - 11, min=0) ** 2
    slab = ext(top, y - yt, .62, .35) * .95; d = su(2.6, d, slab)
    skirt = I(poly2(x, z, [(-18.6, 3.4), (-19.4, 9.5), (-17.4, 14.8), (-12, 16.2), (-5, 15.2), (6, 13.2), (14, 11.2), (20.6, 8.8), (21.6, 6), (20, 3.2)]), (y - yt + 1.8).abs() - 2.0); skirt = I(skirt, -(skirt + .7)) * .9; d = su(1.2, d, skirt)
    # 内缘对接耳
    for x_ in (-15, -9.6, -1.5, 9.5, 17): d = su(.35, d, box(p, (x_, 44.5, 1.55), (1.0, .42, .95), .12)); d = S(d, cyl(p, (x_, 44.5, 1.35), 'y', .32, 2))
    # 顶面压印的凹槽底
    # 进气口法兰
    q = toB(p); fl = ext(rect(q[..., 0], q[..., 1], 0, 26.9, 20.2, 2.45, .7), q[..., 2] + 8.25, .4, .12); fl = I(fl, ext(rect(rep(x - SP / 2, SP, -2, 1), q[..., 1], 0, 26.9, 3.6, 2.45, 1.0), q[..., 2] + 8.25, 2, 0)); d = su(.45, d, fl)
    for cx_ in CX:
        for s in (1, -1): d = su(.25, d, cylab(p, tuple(np.array(b2w(cx_ + s * 2.95, 26.9 + s * 1.3, -7.9))), tuple(np.array(b2w(cx_ + s * 2.95, 26.9 + s * 1.3, -9.3))), .78, .1))
    # 前端筋与凸台
    d = su(.5, d, box(p, (-9, 32.5, 9.1), (.2, 4.2, 2.8), .12), box(p, (0, 32.5, 9.1), (.2, 3.0, 2.6), .12), box(p, (9, 32.5, 9.1), (.2, 4.2, 2.6), .12))
    d = su(.5, d, I(ext(rect(x, y, 1, 32.3, 17.5, .22, .1), z - 9.1, 2.2, .1)))
    for x_, y_ in [(-15.6, 33.2), (-15.6, 30.2)]: d = su(.3, d, cyl(p, (x_, y_, 11.4), 'z', .62, .9, .1)); d = S(d, cyl(p, (x_, y_, 12.4), 'z', .3, .5))
    d = su(.5, d, cyl(p, (TB[0], TB[1], TB[2] - .2), 'z', 4.75, .55, .15))
    for a in (45, 135, 225, 315): d = su(.4, d, cyl(p, (TB[0] + 4.9 * math.cos(math.radians(a)), TB[1] + 4.9 * math.sin(math.radians(a)), TB[2] - .2), 'z', .85, .55, .12))
    d = S(d, body(.42), cyl(p, (TB[0], TB[1], TB[2]), 'z', 3.7, 3))
    if cut: d = I(d, -pl_cut(p))
    return d
PB = ((-21.4, 22, 0.3), (24.2, 47, 18.6))
def pl_tag(c, n):
    m = np.zeros(len(c), np.int32); m[(np.abs(c[:, 2] - (TB[2] + .35)) < .04) & (n[:, 2] > .97)] = 1; o = (c[:, 2] - c[:, 1]) * C45; m[np.abs(o + 7.85) < .04] = 1; return m
@part('plenum', mats=['redwrinkle', 'mach', 'cut'])
def _(): return bake('plenum', plen_f, *PB, .065, 110000, pl_tag)
@part('plenum_cut', mats=['redwrinkle', 'mach', 'cut'])
def _(): return bake('plenum_cut', lambda p: plen_f(p, True), *PB, .065, 110000, cut_tag(plen_f, pl_tag, pl_cut, 2))
place('plenum', 'intake', 'plenum', t=(OFF, 0, 0), mode='full'); place('plenum_cut', 'intake', 'plenum', t=(OFF, 0, 0), mode='cut'); place('plenum', 'intake', 'plenum', t=(-OFF, 0, 0), mir='z')
bank_bolts('M6', [(cx_ + s * 2.95, 26.9 + s * 1.3, -9.3) for cx_ in CX for s in (1, -1)], (0, 0, -1))
# 顶面铝质字标与三道饰条
@part('script', mats=['mach', 'redwrinkle'])
def _():
    def f(p):
        x, y, z = p.unbind(-1); h = plen_f(p)
        t = text2(x, -z, 'Ferrari', 2.0, 'C:/Windows/Fonts/georgiab.ttf', -6.2, -8.2, spacing=16)
        for k in range(3): t = U(t, rect(x, z, 9.6, 7.1 + k * 1.1, 7.6 - k * .5, .2, .08))
        return I(ext(t, h, .16, .05) * .95, 44 - y)
    return bake('script', f, (-16, 43.5, 4), (19, 48, 13), .03, 24000)
place('script', 'intake', 'plenum', t=(OFF, 0, 0)); place('script', 'intake', 'plenum', t=(-OFF, 0, 0), rot=[('y', 180)])

# ---------- 电子节气门（轴向 +z，原点在法兰面） ----------
@part('throttle', mats=['mach', 'black', 'castdk'])
def _():
    def al(p):
        x, y, z = p.unbind(-1); r = torch.hypot(x, y); d = ext(r - 4.15, z - 2.6, 2.6, .25)
        for a in (45, 135, 225, 315): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); d = su(.7, d, cyl(p, (4.9 * c, 4.9 * s, 1.6), 'z', .85, 1.6, .15))
        d = su(.4, d, ext(r - 4.45, z - 4.7, .45, .12)); d = su(.6, d, cyl(p, (0, 0, 2.5), 'x', 1.25, 5.1, .3)); d = su(.9, d, cyl(p, (.6, -5.1, 2.7), 'x', 2.2, 3.2, .4)); d = su(.6, d, ext(rect(x, y, 5.0, -2.2, .5, 4.6, .8), z - 2.7, 2.2, .3))
        return S(d, r - 3.5)
    def bk(p):
        x, y, z = p.unbind(-1); d = ext(poly2(z, y, [(.4, 3.2), (4.9, 3.2), (5.4, -5.6), (3.6, -8.0), (.9, -8.0), (0, -5.5)]) - .3, x - 6.3, .85, .3)
        d = su(.2, d, ext(I(rect(z, y, 2.7, -2.4, 1.9, .1, .05).abs() * 0 + rect(z, rep(y + 2.4, 1.1, -3, 3), 0 + 2.7, 0, 1.7, .14, .05)), x - 7.2, .14, .05)); d = su(.3, d, box(p, (6.2, -8.8, 2.6), (.8, 1.0, 1.5), .15)); return S(d, box(p, (6.2, -9.7, 2.6), (.5, .7, 1.2), .1))
    a = bake('thr_a', al, (-6, -8, -.2), (6, 6, 5.4), .045, 22000); b = bake('thr_b', bk, (5.2, -10.2, -.8), (7.8, 4, 6), .04, 9000); return merge(a, b, mats=[0, 1])
@part('throttleplate', mats=['steel'])
def _():
    def f(p): x, y, z = p.unbind(-1); d = U(cyl(p, (0, 0, 0), 'z', 3.47, .1, .04), cyl(p, (0, 0, 0), 'x', .45, 3.6, .05)); return U(d, cyl(p, (1.2, 0, .3), 'z', .32, .3, .08), cyl(p, (-1.2, 0, .3), 'z', .32, .3, .08))
    return bake('tplate', f, (-3.7, -3.6, -.6), (3.7, 3.6, .7), .03, 9000)
TBP = [(TB[0] + OFF, TB[1], TB[2] + .35), (TB[0] - OFF, TB[1], -TB[2] - .35)]
place('throttle', 'intake', 'throttle', t=TBP[0]); place('throttle', 'intake', 'throttle', t=TBP[1], mir='z')
EXTRA['throttlePlates'] = [[TBP[0][0], TBP[0][1], TBP[0][2] + 2.5, 1], [TBP[1][0], TBP[1][1], TBP[1][2] - 2.5, -1]]
for a in (45, 135, 225, 315):
    c, s = 4.9 * math.cos(math.radians(a)), 4.9 * math.sin(math.radians(a))
    for P_, sg in zip(TBP, (1, -1)): bolts(BOLTS, 'M6', [(P_[0] + c, P_[1] + s, P_[2] + sg * 3.2)], (0, 0, sg))

# ---------- 点火线圈（原点在线圈座顶面，+y 朝外） ----------
@part('coil', mats=['black', 'black', 'steel'])
def _():
    def f(p):
        x, y, z = p.unbind(-1); d = ext(U(circ(x, z, 0, 0, 1.75), rect(x, z, 0, .9, 1.6, 2.3, .5)), y - .9, .95, .25)
        d = su(.4, d, box(p, (0, 1.7, .9), (1.25, .7, 1.7), .3)); d = su(.3, d, cap(p, (0, .35, 0), (1.6, .35, 2.7), .75)); d = I(d, y * -1 - .02)
        for k in range(4): d = S(d, box(p, (0, 2.45, -.1 + .62 * k), (.95, .12, .15), .04))
        con = box(p, (-.1, 1.15, 4.0), (1.0, .72, 1.5), .18); con = S(con, box(p, (-.1, 1.15, 5.5), (.78, .5, .6), .08)); con = U(con, box(p, (-.1, 2.0, 4.1), (.35, .18, .9), .06)); d = su(.25, d, con)
        d = U(d, box(p, (-.1, 1.15, 5.6), (.92, .62, 1.0), .16)); return U(d, cyl(p, (0, -4, 0), 'y', 1.12, 4.1, .1))
    return bake('coil', f, (-2.6, -8.4, -2.4), (2.8, 3, 7), .045, 14000)
for cx_ in CX: place('coil', 'head', 'coil', 'bb', t=(cx_, 36.42, 0))
bank_bolts('M6', [(cx_ + 1.6, 37.5, 2.7) for cx_ in CX], (0, 1, 0))

# ---------- 直喷喷油器（原点喷嘴尖，+y 轴向外） ----------
@part('injector', mats=['steel', 'black', 'gold'])
def _():
    st = revolve([(0, .001), (0, .3), (2.2, .32), (2.3, .5), (3.4, .52), (3.5, .85), (5.2, .88), (5.3, .7), (6.4, .7), (6.5, .95), (7.2, .95), (7.3, .55), (8.6, .55), (8.6, .001)], 'y', 28)
    def f(p): d = box(p, (0, 5.8, 1.4), (.55, .5, 1.1), .12); return S(d, box(p, (0, 5.8, 2.4), (.38, .33, .4), .05))
    b = bake('inj_c', f, (-.7, 5.2, .2), (.7, 6.4, 2.7), .035, 900); g = revolve([(1.7, .3), (1.7, .38), (1.95, .38), (1.95, .3)], 'y', 24); return merge(st, b, g, mats=[0, 1, 2])
INJ = dict(y=22.75, o=-3.4, tilt=64)      # 喷嘴位置（列坐标），轴线倾角
for cx_ in CX: place('injector', 'head', 'injector', 'bb', t=(cx_, INJ['y'], INJ['o']), rot=[('x', -INJ['tilt'])])
_e = (INJ['y'] + 8.4 * math.cos(math.radians(INJ['tilt'])), INJ['o'] - 8.4 * math.sin(math.radians(INJ['tilt'])))
@part('fuelrail', mats=['steel', 'mach'])
def _():
    a = sweep([(-19.6, _e[0], _e[1] - .3), (0, _e[0], _e[1] - .3), (19.6, _e[0], _e[1] - .3)], .95, 24, 2)
    fs = [revolve([(x_ - 1.0, .001), (x_ - 1.0, 1.25), (x_ + 1.0, 1.25), (x_ + 1.0, .001)], 'x', 28) for x_ in CX]; fs = [xform(f, t=(0, _e[0], _e[1] - .3)) for f in fs]
    pipe = sweep([(-19.6, _e[0], _e[1] - .3), (-21.2, _e[0] + .4, _e[1] - .3), (-21.8, _e[0] + 3, _e[1] - .2), (-20, _e[0] + 8, _e[1] + 1.2), (-12, 36.4, -9.2), (-7.2, 38.2, -6.4)], .34, 14, 10); return merge(a, *fs, pipe, mats=[0] + [1] * len(fs) + [0])
place('fuelrail', 'head', 'fuelrail', 'bb')
# 高压油泵（装在进气凸轮盖上）
@part('hpfp', mats=['steel', 'mach', 'black'])
def _():
    a = revolve([(0, .001), (0, 2.3), (.7, 2.3), (.75, 1.9), (2.4, 1.85), (2.5, 2.25), (3.9, 2.25), (4.05, 2.05), (4.1, 1.5), (4.3, 1.3), (4.3, .001)], 'y', 48)
    b = xform(revolve([(0, .001), (0, .75), (1.6, .75), (1.7, .95), (2.7, .95), (2.7, .4), (3.4, .4), (3.4, .001)], 'x', 20), t=(1.7, 3.1, 0)); c = xform(b, mirror='x')
    def f(p): return S(box(p, (0, 2.2, 3.0), (.8, .65, 1.4), .15), box(p, (0, 2.2, 4.3), (.55, .42, .5), .06))
    return merge(a, b, c, bake('hp', f, (-1, 1.4, 1.4), (1, 3, 4.6), .04, 900), mats=[1, 0, 0, 2])
place('hpfp', 'head', 'hpfp', 'bb', t=(-5.2, 37.0, -CAM_O))
