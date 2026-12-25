from common import *
# 螺栓：原点 = 座面中心，+y = 头部方向
SPEC_ = dict(M6=(.5, .72, .55, .16), M8=(.65, .92, .7, .2), M10=(.8, 1.15, .85, .24), M14=(1.1, 1.6, .9, .3))
_bm = {}
def BOLT_MESH(k):
    if k not in _bm:
        if k == 'N8':
            def f(p): h = polar(p, 6, 'y', 30); r = torch.hypot(p[..., 0], p[..., 2]); d = I(h[..., 2] - .6, (p[..., 1] - .42).abs() - .4, r - .69 + .35 * cl(p[..., 1] - .72, min=0)); d = U(d, ext(r - .85, p[..., 1] - .08, .08, .03)); return U(d, ext(r - .36 - .025 * torch.sin(p[..., 1] * 60), p[..., 1] - .7, .75, .06) * .8)
            _bm[k] = bake('b' + k, f, (-.9, 0, -.9), (.9, 1.5, .9), .028, 1100)
        elif k in ('M6', 'M8', 'M10', 'M14'):
            a, w, h, t = SPEC_[k]; sock = k in ('M8', 'M10')
            def f(p):
                x, y, z = p.unbind(-1); r = torch.hypot(x, z); d = ext(r - w, y - t / 2, t / 2, .04); fl = lathe(p, (0, 0, 0), 'y', [(0, 0), (0, w), (t * .5, w), (t * 1.5, a * .95), (t * 1.5, 0)], 0)
                if sock: b = ext(r - a * .98, y - (t + h * .5), h * .5, .07); i = polar(p, 6, 'y', 0); star = torch.minimum(r - a * .46, circ(i[..., 2], i[..., 0], a * .5, 0, a * .13)); return S(U(fl, b), I(star, t + h * .35 - y))
                hx = polar(p, 6, 'y', 30); b = I(ext(hx[..., 2] - a * .98, y - (t + h * .5), h * .5, .03), r - a * 1.09 + .45 * cl(y - t - h * .8, min=0)); d = U(fl, b); return S(d, ext(r - a * .55, y - (t + h), .05, .02))
            _bm[k] = bake('b' + k, f, (-w, 0, -w), (w, t + h + .1, w), .03 * w / .72, 900)
    return _bm[k]
import p_front as _pf; _pf.BOLT_MESH = BOLT_MESH
for k_ in ('M6', 'M8', 'M10', 'M14', 'N8'):
    REG['bolt_' + k_] = ((lambda k_=k_: BOLT_MESH(k_)), dict(mats=['copper' if k_ == 'N8' else 'steel']))
# ---- 机油滤清器塔 ----
FX = 15.6
@part('oilfilter', mats=['mach', 'black', 'cast'])
def _():
    c = revolve([(18.5, 4.1), (18.8, 4.35), (30.2, 4.55), (30.3, 4.75), (31.0, 4.75), (31.0, 3)], 'y', 80)
    def f(p):
        x, y, z = p.unbind(-1); r = torch.hypot(x, z); pp = polar(p, 24, 'y'); d = ext(U(r - 4.75, circ(pp[..., 2], pp[..., 0], 4.75, 0, .22)), y - 31.9, .85, .15); d = su(.8, d, ext(r - 3.6, y - 33.0, .8, .4)); hx = polar(p, 6, 'y'); d = su(.25, d, ext(hx[..., 2] - 1.6, y - 34.3, .8, .12)); return su(.2, d, ext(I(r - 3.3, 2.5 - r), y - 33.8, .12, .05))
    b = bake('filtcap', f, (-5.1, 30.9, -5.1), (5.1, 35.3, 5.1), .05, 11000)
    def g(p):
        x, y, z = p.unbind(-1); r = torch.hypot(x, z); d = lathe(p, (0, 0, 0), 'y', [(11, 0), (11, 2.6), (18.8, 4.35), (18.8, 0)], .1); d = su(.6, d, box(p, (0, 11.2, 0), (4.8, .5, 5.2), .3)); pp = polar(p, 4, 'y', 45); d = su(.5, d, ext(poly2(pp[..., 2], y, [(1, 11), (5.6, 11.4), (3.8, 18.4), (1, 18.4)]), pp[..., 0], .18, .1)); d = su(.6, d, cylab(p, (0, 14.5, 0), (5.4, 14.5, 0), 1.0, .1))
        for a in (1, -1):
            for b_ in (1, -1): d = su(.35, d, cyl(p, (4.1 * a, 11.7, 4.5 * b_), 'y', .85, .5, .1))
        return d
    return merge(c, b, bake('filtbase', g, (-6, 10.6, -6), (6, 19, 6), .06, 16000), mats=[0, 1, 2])
place('oilfilter', 'intake', 'oilfilter', t=(FX, 0, 0)); bolts(BOLTS, 'M8', [(FX + 4.1 * a, 12.2, 4.5 * b) for a in (1, -1) for b in (1, -1)], (0, 1, 0))
# ---- 两进气箱间的波纹连通管、谷底水管、线束 ----
corr = lambda r, a=.12, pitch=.42: (lambda s: r + a * np.sin(s * 2 * np.pi / pitch))
@part('crosshose', mats=['black', 'black'])
def _():
    pts = [(-17.6, 38.6, 5.2), (-20.0, 40.0, 4.0), (-20.6, 42.2, 0), (-20.0, 40.0, -4.0), (-17.6, 38.6, -5.2)]; a = sweep(pts, 1.35, 28, 12, rfun=corr(1.32, .17, .62), resample=.055)
    e = [sweep([pts[0], tuple(np.array(pts[0]) * .4 + np.array(pts[1]) * .6)], 1.65, 28, 2), sweep([pts[-1], tuple(np.array(pts[-1]) * .4 + np.array(pts[-2]) * .6)], 1.65, 28, 2)]; return merge(a, *e, mats=[0, 1, 1])
place('crosshose', 'intake', 'plenum')
@part('valley', mats=['steel', 'steel', 'black', 'gold'])
def _():
    a = [sweep([(-20, 15, s * 2.2), (-17, 13.2, s * 3.4), (0, 12.6, s * 3.8), (8, 12.6, s * 3.6), (11, 12.6, s * 3.0)], .8, 18, 12) for s in (1, -1)]; k = [xform(revolve([(0, .001), (0, 1.3), (1.0, 1.3), (1.1, .9), (1.5, .9), (1.5, .001)], 'y', 32), t=(x_, 11.3, 3.2)) for x_ in (-8, 6)]; return merge(*a, *k, mats=[0, 0, 2, 2])
place('valley', 'block', 'coolant')
def loom(): # 列坐标：沿凸轮盖外缘
    y0, o0 = 38.3, 8.2; main = sweep([(-19, y0 - .8, o0 - .5), (-15, y0, o0), (-5, y0 + .1, o0 + .15), (5, y0, o0), (15, y0 + .1, o0 + .1), (20.5, y0 + .3, o0 - 1.2), (23.0, y0 + .2, o0 - 4.5), (23.2, y0 - .3, o0 - 9), (21.8, y0 - 1.0, o0 - 14)], .72, 20, 12, rfun=corr(.7, .07, .3), resample=.05)
    br = [sweep([(cx_ + 1.6, y0, o0), (cx_ + .8, y0 + .15, o0 - .1), (cx_ + .1, 37.72, 7.6), (cx_ - .1, 37.6, 6.5)], .36, 12, 10, rfun=corr(.34, .045, .2), resample=.04) for cx_ in CX]
    clips = [sweep([(x_ - .3, y0 + .03, o0 + .05), (x_ + .3, y0 + .03, o0 + .05)], .92, 24, 1) for x_ in (-10.4, 0, 10.4)]
    tape = [sweep([(13.2, y0 + .09, o0 + .09), (14.4, y0 + .1, o0 + .1)], .82, 20, 2)]; return merge(main, *br, *clips, *tape, mats=[0] * 5 + [0, 0, 0] + [1])
REG['loom'] = (loom, dict(mats=['black', 'label'])); place('loom', 'head', 'loom', 'b0'); place('loom', 'head', 'loom', 'b1', mode='full')
# ---- 传感器与小管路 ----
@part('sensors', mats=['black', 'steel', 'gold'])
def _():
    ms, mt = [], []
    for x_, o_, h in [(10.4, CAM_O, 36.95), (-10.4, CAM_O, 36.7)]:
        ms += [xform(revolve([(0, .001), (0, 1.25), (.5, 1.25), (.6, .9), (1.6, .9), (1.7, 1.15), (2.3, 1.1), (2.4, .001)], 'y', 28), t=(x_, h, o_)), xform(bake('snc', lambda p: S(box(p, (0, 1.9, 1.5), (.62, .5, 1.3), .12), box(p, (0, 1.9, 2.7), (.42, .32, .4), .05)), (-.7, 1.3, .2), (.7, 2.5, 2.9), .035, 700), t=(x_, h, o_)), sweep([(x_, h + 1.9, o_ + 2.6), (x_ + .3, h + 1.9, o_ + 3.4), (x_ + 1.6, 38.2, 8.1)], .3, 10, 8, rfun=corr(.28, .04, .18), resample=.04)]; mt += [1, 0, 0]
    return merge(*ms, mats=mt)
place('sensors', 'head', 'sensor', 'b0'); place('sensors', 'head', 'sensor', 'b1', mode='full')
@part('oilpipe', mats=['steel', 'mach', 'black'])
def _():   # 后罩跨接油管 + 编织油管
    a = sweep([(27.0, 22.5, 14.5), (28.2, 20.6, 13.4), (28.0, 19.2, 9), (27.9, 18.8, 0), (28.0, 19.2, -9), (28.2, 20.6, -13.4), (27.0, 22.5, -14.5)], .42, 14, 12); b = xform(revolve([(-1.1, .001), (-1.1, .62), (1.1, .62), (1.1, .001)], 'z', 20), t=(27.9, 18.8, 0)); return merge(a, b, mats=[0, 1])
place('oilpipe', 'block', 'coolant')
# ---- 发动机支架臂与展台立柱 ----
@part('mount', mats=['cast', 'mach'])
def _():
    def f(p):
        x, y, z = p.unbind(-1); d = su(1.6, box(p, (11, .8, 12.0), (6.4, 4.2, .75), .4), cap(p, (11, -.4, 12.5), (11, -2.0, 17.8), 2.0, 1.7), cyl(p, (11, -2.2, 17.8), 'y', 2.7, 1.7, .4)); d = su(.7, d, ext(poly2(z, y, [(12, 4.6), (18, -.6), (18, -3.6), (12, -3.2)]), (x - 11).abs() - 2.6, .32, .15))
        for a in (1, -1):
            for b_ in (1, -1): d = su(.5, d, cyl(p, (11 + 5.2 * a, .8 + 3.1 * b_, 12.6), 'z', 1.05, .8, .12))
        return S(d, cyl(p, (11, -3, 17.8), 'y', .9, 5))
    return bake('mount', f, (4, -5, 11), (18, 6, 21), .06, 16000, plane_tag([('z', 13.4), ('y', -3.9), ('y', -.5)]))
for s in (1, -1):
    place('mount', 'block', 'mount', **({} if s > 0 else dict(mir='z'))); bolts(BOLTS, 'M10', [(11 + 5.2 * a, .8 + 3.1 * b_, 13.4 * s) for a in (1, -1) for b_ in (1, -1)], (0, 0, s)); bolts(BOLTS, 'M14', [(11, -.5, 17.8 * s)], (0, 1, 0))
FLOOR = -38.0
@part('stand', mats=['chrome', 'steeldk', 'mach'])
def _():
    out, mt = [], []
    for s in (1, -1): out += [revolve([(FLOOR + 1.6, 2.1), (-3.9, 2.1)], 'y', 48), revolve([(FLOOR + .0, 6.4), (FLOOR + 1.3, 6.4), (FLOOR + 1.6, 6.1), (FLOOR + 1.6, 2.1)], 'y', 72), revolve([(-4.5, 2.1), (-4.5, 2.5), (-3.9, 2.5), (-3.9, 1)], 'y', 48)]; out[-3:] = [xform(m, t=(11, 0, 17.8 * s)) for m in out[-3:]]; mt += [0, 1, 1]
    out += [revolve([(FLOOR + 1.6, 1.8), (-15.4, 1.8)], 'y', 48), revolve([(FLOOR, 6.4), (FLOOR + 1.3, 6.4), (FLOOR + 1.6, 6.1), (FLOOR + 1.6, 1.8)], 'y', 72), revolve([(-15.6, 1.8), (-15.6, 3.2), (-14.3, 3.2), (-14.3, 1)], 'y', 48)]; out[-3:] = [xform(m, t=(-15, 0, 0)) for m in out[-3:]]; mt += [0, 1, 1]; return merge(*out, mats=mt)
place('stand', 'stand', None)
