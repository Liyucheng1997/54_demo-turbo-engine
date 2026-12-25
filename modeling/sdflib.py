"""SDF 建模内核（PyTorch / CUDA）：基本体、平滑布尔、稀疏双重轮廓网格化、简化、法线。单位 cm。"""
import math, os, time
import numpy as np, torch
from scipy.ndimage import distance_transform_edt

DEV = 'cuda' if torch.cuda.is_available() else 'cpu'
F = torch.float32
def T(a): return torch.as_tensor(np.asarray(a, dtype=np.float32), device=DEV)
def stack(*a): return torch.stack(a, -1)
ln = lambda v: torch.linalg.vector_norm(v, dim=-1)
cl = torch.clamp

# ---------- 布尔 ----------
def U(*d):
    r = d[0]
    for x in d[1:]: r = torch.minimum(r, x)
    return r
def I(*d):
    r = d[0]
    for x in d[1:]: r = torch.maximum(r, x)
    return r
def S(a, *b):
    for x in b: a = torch.maximum(a, -x)
    return a
def su(k, *d):
    r = d[0]
    for x in d[1:]:
        h = cl(k - (r - x).abs(), min=0) / k
        r = torch.minimum(r, x) - h * h * k * 0.25
    return r
def si(k, *d): return -su(k, *[-x for x in d])
def ss(k, a, *b):
    for x in b: a = si(k, a, -x)
    return a
def shell(d, t): return I(d, -(d + t))          # 向内抽壳

# ---------- 坐标 ----------
def tr(p, c): return p - T(c)
def rot(p, axis, deg):
    """返回在"物体绕 axis 旋转 deg"后的局部坐标"""
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    x, y, z = p.unbind(-1)
    if axis == 'x': return stack(x, c * y + s * z, -s * y + c * z)
    if axis == 'y': return stack(c * x - s * z, y, s * x + c * z)
    return stack(c * x + s * y, -s * x + c * y, z)
def mir(p, ax):
    q = p.unbind(-1); i = 'xyz'.index(ax)
    return stack(*[v.abs() if j == i else v for j, v in enumerate(q)])
def rep(v, pitch, lo, hi):
    """v 在 lo..hi 个中心（i*pitch）间重复，返回局部坐标"""
    return v - pitch * cl(torch.round(v / pitch), lo, hi)
def polar(p, n, ax='x', phase=0.0):
    """绕 ax 轴 n 重旋转对称，折叠到第一瓣（径向落在第一横轴正向）"""
    i = 'xyz'.index(ax); a, b = [(1, 2), (2, 0), (0, 1)][i]
    q = list(p.unbind(-1)); ang = torch.atan2(q[b], q[a]) - math.radians(phase); r = torch.hypot(q[a], q[b])
    st = 2 * math.pi / n; ang = ang - st * torch.round(ang / st)
    q[a] = r * torch.cos(ang); q[b] = r * torch.sin(ang)
    return stack(*q)

# ---------- 2D ----------
def circ(u, v, cu, cv, r): return torch.hypot(u - cu, v - cv) - r
def rect(u, v, cu, cv, hu, hv, r=0.0):
    a = (u - cu).abs() - hu + r; b = (v - cv).abs() - hv + r
    return torch.hypot(cl(a, min=0), cl(b, min=0)) + cl(torch.maximum(a, b), max=0) - r
def seg2(u, v, a, b, r=0.0, r2=None):
    dx, dy = b[0] - a[0], b[1] - a[1]; L = dx * dx + dy * dy
    t = cl(((u - a[0]) * dx + (v - a[1]) * dy) / L, 0, 1)
    rr = r if r2 is None else r + (r2 - r) * t
    return torch.hypot(u - a[0] - t * dx, v - a[1] - t * dy) - rr
def poly2(u, v, pts, r=0.0):
    """任意简单多边形精确 SDF；r = 圆角（先内缩再外扩用在调用侧）"""
    n = len(pts); d = torch.full_like(u, 1e9); s = torch.ones_like(u)
    for i in range(n):
        ax, ay = pts[i]; bx, by = pts[i - 1]
        ex, ey = bx - ax, by - ay; wx, wy = u - ax, v - ay
        t = cl((wx * ex + wy * ey) / (ex * ex + ey * ey + 1e-12), 0, 1)
        d = torch.minimum(d, (wx - ex * t) ** 2 + (wy - ey * t) ** 2)
        c1 = v >= ay; c2 = v < by; c3 = ex * wy > ey * wx
        fl = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
        s = torch.where(fl, -s, s)
    return s * torch.sqrt(d) - r
def ext(d2, w, h, r=0.0):
    """把 2D 距离沿 w 挤出 ±h，棱边圆角 r"""
    a = d2 + r; b = w.abs() - h + r
    return torch.hypot(cl(a, min=0), cl(b, min=0)) + cl(torch.maximum(a, b), max=0) - r

# ---------- 3D ----------
def box(p, c, h, r=0.0):
    q = (p - T(c)).abs() - T(h) + r
    return ln(cl(q, min=0)) + cl(q.max(-1).values, max=0) - r
def cyl(p, c, ax, rad, h, r=0.0):
    q = (p - T(c)).unbind(-1); i = 'xyz'.index(ax); o = [q[j] for j in range(3) if j != i]
    return ext(torch.hypot(*o) - rad, q[i], h, r)
def cap(p, a, b, r, r2=None):
    a = T(a); ba = T(b) - a; pa = p - a
    t = cl((pa * ba).sum(-1) / (ba * ba).sum(), 0, 1)
    rr = r if r2 is None else r + (r2 - r) * t
    return ln(pa - t[..., None] * ba) - rr
def cylab(p, a, b, rad, r=0.0, rad2=None):
    """端点 a→b 的平头圆柱 / 圆台"""
    a = T(a); b = T(b); ba = b - a; L = ln(ba); n = ba / L; pa = p - a
    w = (pa * n).sum(-1); q = ln(pa - w[..., None] * n)
    if rad2 is not None: rad = rad + (rad2 - rad) * cl(w / L, 0, 1)
    return ext(q - rad, w - L / 2, float(L) / 2, r)
def tor(p, c, ax, R, r):
    q = (p - T(c)).unbind(-1); i = 'xyz'.index(ax); o = [q[j] for j in range(3) if j != i]
    return torch.hypot(torch.hypot(*o) - R, q[i]) - r
def ell(p, c, h):
    q = p - T(c); k0 = ln(q / T(h)); k1 = ln(q / T(h) ** 2)
    return k0 * (k0 - 1) / k1.clamp(min=1e-6)
def lathe(p, c, ax, pts, r=0.0):
    """pts: (轴向, 半径) 闭合轮廓"""
    q = (p - T(c)).unbind(-1); i = 'xyz'.index(ax); o = [q[j] for j in range(3) if j != i]
    return poly2(q[i], torch.hypot(*o), pts, 0) - r
def cat(pts, n=8, closed=False):
    """Catmull-Rom（centripetal 近似）重采样"""
    P = np.asarray(pts, float); m = len(P); out = []
    segs = m if closed else m - 1
    for i in range(segs):
        p1, p2 = P[i % m], P[(i + 1) % m]
        p0 = P[(i - 1) % m] if closed or i > 0 else 2 * p1 - p2
        p3 = P[(i + 2) % m] if closed or i + 2 < m else 2 * p2 - p1
        d = [max(np.linalg.norm(b - a) ** .5, 1e-4) for a, b in ((p0, p1), (p1, p2), (p2, p3))]
        t0, t1 = 0, d[0]; t2 = t1 + d[1]; t3 = t2 + d[2]
        for t in np.linspace(t1, t2, n, endpoint=False):
            A1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1; A2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            A3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2; B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3
            out.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
    if not closed: out.append(P[-1])
    return np.array(out)
def tube(p, pts, r, n=8, r2=None, flat=False):
    """沿样条的圆管实体；r 可为数组（逐控制点）"""
    P = cat(pts, n) if n else np.asarray(pts, float); m = len(P)
    R = np.full(m, r) if np.isscalar(r) and r2 is None else (np.linspace(r, r2, m) if r2 is not None else np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(r)), r))
    d = torch.full(p.shape[:-1], 1e9, device=DEV)
    for i in range(m - 1): d = torch.minimum(d, cap(p, P[i], P[i + 1], float(R[i]), float(R[i + 1])))
    if flat:   # 平头
        a = P[0] - P[1]; b = P[-1] - P[-2]; a = a / np.linalg.norm(a); b = b / np.linalg.norm(b)
        d = I(d, ((p - T(P[0])) * T(a)).sum(-1), ((p - T(P[-1])) * T(b)).sum(-1))
    return d
def many(p, centers, fn):
    d = None
    for c in centers:
        x = fn(p - T(c)); d = x if d is None else torch.minimum(d, x)
    return d

_txt = {}
def text2(u, v, s, size, font='C:/Windows/Fonts/georgiab.ttf', cu=0., cv=0., spacing=0):
    """文字 2D SDF；size = 字高 cm，居中于 (cu,cv)"""
    from PIL import Image, ImageDraw, ImageFont
    k = (s, font, spacing)
    if k not in _txt:
        f = ImageFont.truetype(font, 160); W = sum(f.getlength(c) + spacing for c in s) if spacing else f.getlength(s)
        im = Image.new('L', (int(W) + 120, 300), 0); dr = ImageDraw.Draw(im)
        if spacing:
            x = 60
            for c in s: dr.text((x, 50), c, 255, font=f); x += f.getlength(c) + spacing
        else: dr.text((60, 50), s, 255, font=f)
        a = np.asarray(im, float) / 255; sd = distance_transform_edt(a < .5) - distance_transform_edt(a >= .5)
        ys = np.where(a.max(1) > .5)[0]; _txt[k] = (T(sd), a.shape, (ys[0] + ys[-1]) / 2, ys[-1] - ys[0])
    sd, (h, w), my, hh = _txt[k]; sc = size / hh
    gx = ((u - cu) / sc + w / 2) / w * 2 - 1; gy = (-(v - cv) / sc + my) / h * 2 - 1
    g = torch.stack([gx, gy], -1).view(1, -1, 1, 2)
    d = torch.nn.functional.grid_sample(sd[None, None], g, align_corners=False, padding_mode='border').view(u.shape) * sc
    out = torch.hypot(cl(gx.abs() - 1, min=0) * w / 2 * sc, cl(gy.abs() - 1, min=0) * h / 2 * sc)
    return d + out

# ---------- 网格化：稀疏双重轮廓 ----------
def ev(f, p, chunk=1_500_000):
    if len(p) <= chunk: return f(p)
    return torch.cat([f(q) for q in p.split(chunk)])
def grad(f, p, e=0.004):
    g = []
    for i in range(3):
        o = torch.zeros(3, device=DEV); o[i] = e
        g.append(ev(f, p + o) - ev(f, p - o))
    g = torch.stack(g, -1); return g / ln(g).clamp(min=1e-9)[:, None]

@torch.no_grad()
def mesh(f, lo, hi, h, B=12):
    lo = np.asarray(lo, float) - h * 1.37; hi = np.asarray(hi, float) + h * 1.37
    nb = np.ceil((hi - lo) / (h * B)).astype(int)
    g = torch.stack(torch.meshgrid(*[torch.arange(int(n), device=DEV) for n in nb], indexing='ij'), -1).view(-1, 3)
    L0 = T(lo); half = h * B * math.sqrt(3) / 2
    keep = ev(f, L0 + (g.to(F) + .5) * h * B).abs() < half * 1.25 + h
    g = g[keep]
    # 二级剪枝
    sub = torch.stack(torch.meshgrid(*[torch.arange(3, device=DEV)] * 3, indexing='ij'), -1).view(-1, 3)
    b = B // 3; g = (g[:, None] * 3 + sub[None]).view(-1, 3)
    keep = ev(f, L0 + (g.to(F) + .5) * h * b).abs() < h * b * math.sqrt(3) / 2 * 1.25 + h
    g = g[keep] * b
    N = torch.tensor([int(n) * B + 2 for n in nb], device=DEV)
    cor = torch.stack(torch.meshgrid(*[torch.arange(b + 1, device=DEV)] * 3, indexing='ij'), -1).view(-1, 3)
    off = torch.stack(torch.meshgrid(*[torch.arange(2, device=DEV)] * 3, indexing='ij'), -1).view(-1, 3)   # 000 001 010 ...
    cells, vals = [], []
    n1 = b + 1
    for gb in g.split(max(1, 6_000_000 // n1 ** 3)):
        pts = (gb[:, None] + cor[None])
        v = ev(f, L0 + pts.view(-1, 3).to(F) * h).view(-1, n1, n1, n1)
        cv = torch.stack([v[:, o[0]:o[0] + b, o[1]:o[1] + b, o[2]:o[2] + b] for o in off.tolist()], -1)
        m = (cv < 0).any(-1) & (cv >= 0).any(-1); idx = m.nonzero()
        if len(idx): cells.append(gb[idx[:, 0]] + idx[:, 1:]); vals.append(cv[m])
    C = torch.cat(cells); V = torch.cat(vals)
    key = (C[:, 0] * N[1] + C[:, 1]) * N[2] + C[:, 2]
    key, o = key.sort(); C = C[o]; V = V[o]
    # 12 条边
    E = [(0, 4), (1, 5), (2, 6), (3, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 1), (2, 3), (4, 5), (6, 7)]
    A = torch.zeros(len(C), 3, 3, device=DEV); bb = torch.zeros(len(C), 3, device=DEV); mp = torch.zeros(len(C), 3, device=DEV); cnt = torch.zeros(len(C), device=DEV)
    base = L0 + C.to(F) * h; offF = off.to(F) * h
    rec = []
    for a, c in E:
        va, vc = V[:, a], V[:, c]; m = ((va < 0) != (vc < 0)).nonzero()[:, 0]
        if not len(m): continue
        t0 = torch.zeros(len(m), device=DEV); t1 = torch.ones(len(m), device=DEV); f0 = va[m]; f1 = vc[m]
        pa = base[m] + offF[a]; dv = offF[c] - offF[a]
        for _ in range(2):
            t = (t0 + (t1 - t0) * (f0 / (f0 - f1))).clamp(0, 1); ft = ev(f, pa + t[:, None] * dv); s = (ft < 0) == (f0 < 0)
            t0 = torch.where(s, t, t0); f0 = torch.where(s, ft, f0); t1 = torch.where(s, t1, t); f1 = torch.where(s, f1, ft)
        t = (t0 + (t1 - t0) * (f0 / (f0 - f1).where((f0 - f1).abs() > 1e-9, torch.ones_like(f0)))).clamp(0, 1)
        x = pa + t[:, None] * dv; rec.append((m, x))
    M = torch.cat([r[0] for r in rec]); X = torch.cat([r[1] for r in rec]); Nn = grad(f, X, h * .02 + .001)
    mp.index_add_(0, M, X); cnt.index_add_(0, M, torch.ones(len(M), device=DEV)); mp /= cnt[:, None]
    d = ((X - mp[M]) * Nn).sum(-1)
    A.index_add_(0, M, Nn[:, :, None] * Nn[:, None, :]); bb.index_add_(0, M, Nn * d[:, None])
    A += torch.eye(3, device=DEV) * 0.05
    a0, a1, a2 = A[:, 0], A[:, 1], A[:, 2]; c0 = torch.linalg.cross(a1, a2)
    dx = (c0 * bb[:, :1] + torch.linalg.cross(a2, a0) * bb[:, 1:2] + torch.linalg.cross(a0, a1) * bb[:, 2:]) / (a0 * c0).sum(-1, keepdim=True)
    P = mp + dx.clamp(-h * .75, h * .75)
    # 四边形
    Q = []
    def look(c):
        k = (c[:, 0] * N[1] + c[:, 1]) * N[2] + c[:, 2]; i = torch.searchsorted(key, k).clamp(max=len(key) - 1); return i, key[i] == k
    for ax, cidx in ((0, 4), (1, 2), (2, 1)):
        m = ((V[:, 0] < 0) != (V[:, cidx] < 0)).nonzero()[:, 0]; c = C[m]
        u, w = [(1, 2), (2, 0), (0, 1)][ax]; eu = torch.zeros(3, dtype=torch.long, device=DEV); ew = eu.clone(); eu[u] = 1; ew[w] = 1
        i1, k1 = look(c - eu); i2, k2 = look(c - eu - ew); i3, k3 = look(c - ew); ok = k1 & k2 & k3
        q = torch.stack([m, i1, i2, i3], -1)[ok]; fl = (V[m, 0] < 0)[ok]
        q = torch.where(fl[:, None], q, q.flip(1)); Q.append(q)
    Q = torch.cat(Q)
    # 短对角线剖分
    dd = ln(P[Q[:, 0]] - P[Q[:, 2]]) <= ln(P[Q[:, 1]] - P[Q[:, 3]])
    t1 = torch.where(dd[:, None], Q[:, [0, 1, 2]], Q[:, [0, 1, 3]]); t2 = torch.where(dd[:, None], Q[:, [0, 2, 3]], Q[:, [1, 2, 3]])
    return P.cpu().numpy(), torch.cat([t1, t2]).cpu().numpy().astype(np.int32)

def simplify(P, Fc, target):
    import fast_simplification as fs
    if target >= len(Fc): return P, Fc
    a, b = fs.simplify(P.astype(np.float32), Fc.astype(np.int32), target_count=int(target), agg=5)
    return np.asarray(a, np.float32), np.asarray(b, np.int32)

@torch.no_grad()
def corner_normals(f, P, Fc, e=0.012, h=.05):
    """每个面角在朝面心微移处取 SDF 梯度：曲面平滑、棱线锐利"""
    Pt = T(P); Ft = torch.as_tensor(Fc.astype(np.int64), device=DEV); tri = Pt[Ft]
    fn = torch.linalg.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); ar = ln(fn); ok = ar > 1e-9
    Ft, tri, fn = Ft[ok], tri[ok], fn[ok] / ar[ok][:, None]
    c = tri.mean(1, keepdim=True); d = c - tri; L = ln(d).clamp(min=1e-6)[..., None]
    best = None
    for o in (.8 * h, 1.8 * h, 3.5 * h):       # 棱线附近的采样可能落到邻面：逐级内移，取与面法线最接近者
        q = tri + d / L * torch.minimum(L * .6, torch.full_like(L, o)); n = grad(f, q.reshape(-1, 3), e).view(-1, 3, 3); dt = (n * fn[:, None]).sum(-1)
        if best is None: best, bd = n, dt
        else: m = (bd < .93) & (dt > bd); best = torch.where(m[..., None], n, best); bd = torch.where(m, dt, bd)
    n = best
    bad = (n * fn[:, None]).sum(-1) < .5             # 与面法线严重不符时退回面法线
    n = torch.where(bad[..., None], fn[:, None].expand_as(n), n)
    return Ft.cpu().numpy().astype(np.int32), n.cpu().numpy(), fn.cpu().numpy(), c[:, 0].cpu().numpy()

def weld(P, Fc, N, deg=22):
    """同一顶点的面角法线按夹角聚类合并：曲面共享顶点，棱线处拆分"""
    v = Fc.reshape(-1).astype(np.int64); n = N.reshape(-1, 3); o = np.argsort(v, kind='stable'); vs = v[o]
    st = np.r_[0, np.where(np.diff(vs))[0] + 1, len(vs)]; ln_ = np.diff(st); lab = np.arange(len(v)); cs = math.cos(math.radians(deg))
    for L in np.unique(ln_):
        ix = o[st[:-1][ln_ == L][:, None] + np.arange(L)]; u = n[ix]; adj = np.einsum('aic,ajc->aij', u, u) > cs
        lb = np.tile(np.arange(L), (len(ix), 1))
        for _ in range(3): lb = np.where(adj, lb[:, None, :], L).min(2)
        lab[ix] = lb
    k = v * 4096 + lab; _, first, inv = np.unique(k, return_index=True, return_inverse=True); inv = inv.reshape(-1)
    e1, e2 = P[Fc[:, 1]] - P[Fc[:, 0]], P[Fc[:, 2]] - P[Fc[:, 0]]; wt = np.repeat(np.linalg.norm(np.cross(e1, e2), axis=1) + 1e-9, 3)   # 面积加权：大平面主导，不被倒角小面带偏
    acc = np.stack([np.bincount(inv, n[:, i] * wt, len(first)) for i in range(3)], 1); acc /= np.linalg.norm(acc, axis=1, keepdims=True) + 1e-9
    return P[v[first]].astype(np.float32), acc.astype(np.float32), inv.reshape(-1, 3).astype(np.int32)

def bake(name, f, lo, hi, h, tris, tag=None):
    """→ dict(P,N,F,M)；tag(centroid, normal)->材质号 ndarray"""
    tris = int(tris * .62) if tris >= 40000 else int(tris * .8) if tris >= 12000 else tris
    t = time.time(); P, Fc = mesh(f, lo, hi, h); n0 = len(Fc)
    P, Fc = simplify(P, Fc, tris)
    Fc, N, fn, c = corner_normals(f, P, Fc, h=h)
    M = np.zeros(len(Fc), np.int32) if tag is None else np.asarray(tag(c, fn), np.int32)
    P2, N2, F2 = weld(P, Fc, N)
    print(f'  {name}: {n0} -> {len(F2)} tris, {len(P2)} verts, {time.time() - t:.1f}s', flush=True)
    return dict(P=P2, N=N2, F=F2, M=M)

# ---------- 直接网格：扫掠 / 车削 ----------
def finish(P, Fc, sharp=35):
    """由面法线生成带折痕角的顶点法线"""
    P = np.asarray(P, np.float32); Fc = np.asarray(Fc, np.int32)
    fn = np.cross(P[Fc[:, 1]] - P[Fc[:, 0]], P[Fc[:, 2]] - P[Fc[:, 0]]); ar = np.linalg.norm(fn, axis=1); ok = ar > 1e-10
    Fc, fn, ar = Fc[ok], fn[ok], ar[ok]; u = fn / ar[:, None]
    _, inv = np.unique(np.round(P * 2000).astype(np.int64), axis=0, return_inverse=True); inv = inv.reshape(-1)
    v = inv[Fc]; order = np.argsort(v.reshape(-1), kind='stable'); vs = v.reshape(-1)[order]; fs = order // 3
    st = np.r_[0, np.where(np.diff(vs))[0] + 1, len(vs)]; N = np.zeros((len(Fc) * 3, 3)); cs = math.cos(math.radians(sharp))
    ln_ = np.diff(st)
    for L in np.unique(ln_):
        s = st[:-1][ln_ == L]; ix = s[:, None] + np.arange(L); ff = fs[ix]; uu = u[ff]; dt = np.einsum('aic,ajc->aij', uu, uu) > cs
        N[order[ix]] = np.einsum('aij,ajc->aic', dt * ar[ff][:, None, :], uu)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    p, n, f = weld(P, Fc, N.reshape(-1, 3, 3)); return dict(P=p, N=n, F=f, M=np.zeros(len(f), np.int32))
def sweep(pts, radius, seg=20, n=10, closed=False, caps=True, rfun=None, resample=None):
    """圆截面沿样条扫掠；rfun(s 弧长)->半径 可做波纹管"""
    C = cat(pts, n, closed)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([C, C[:1]]) if closed else C, axis=0), axis=1))]
    if resample:
        k = max(2, int(L[-1] / resample)); s = np.linspace(0, L[-1], k, endpoint=not closed); CC = np.vstack([C, C[:1]]) if closed else C
        C = np.stack([np.interp(s, L, CC[:, i]) for i in range(3)], 1); L = s
    m = len(C); t = np.gradient(C, axis=0) if not closed else np.roll(C, -1, 0) - np.roll(C, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    a = np.array([0, 1, 0.]) if abs(t[0][1]) < .9 else np.array([1., 0, 0]); u = np.cross(t[0], a); u /= np.linalg.norm(u); Us = [u]
    for i in range(1, m): u = Us[-1] - t[i] * (Us[-1] @ t[i]); Us.append(u / np.linalg.norm(u))
    Us = np.array(Us); W = np.cross(t, Us); th = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    R = np.full(m, radius, float) if rfun is None else rfun(L[:m])
    P = C[:, None] + R[:, None, None] * (np.cos(th)[None, :, None] * Us[:, None] + np.sin(th)[None, :, None] * W[:, None]); P = P.reshape(-1, 3)
    fs = []; rng = m if closed else m - 1
    i = np.arange(rng)[:, None]; j = np.arange(seg)[None]; a = i * seg + j; b = i * seg + (j + 1) % seg; c = ((i + 1) % m) * seg + (j + 1) % seg; d = ((i + 1) % m) * seg + j
    fs = [np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)]
    if caps and not closed:
        P = np.vstack([P, C[0], C[-1]]); n0 = m * seg; j = np.arange(seg); jj = (j + 1) % seg; e = (m - 1) * seg
        fs += [np.stack([np.full(seg, n0), jj, j], -1), np.stack([np.full(seg, n0 + 1), e + j, e + jj], -1)]
    return finish(P, np.vstack(fs))
def revolve(prof, ax='x', seg=64, sharp=30):
    """prof: (轴向,半径) 开/闭折线；外法线按"从小轴向到大轴向、外侧"方向"""
    pr = np.asarray(prof, float); th = np.linspace(0, 2 * np.pi, seg, endpoint=False); k = len(pr)
    A = np.repeat(pr[:, 0], seg); r = np.repeat(pr[:, 1], seg); t = np.tile(th, k); c, s = r * np.cos(t), r * np.sin(t)
    P = {'x': np.stack([A, c, s], 1), 'y': np.stack([s, A, c], 1), 'z': np.stack([c, s, A], 1)}[ax]
    i = np.arange(k - 1)[:, None]; j = np.arange(seg)[None]; a = i * seg + j; b = i * seg + (j + 1) % seg; c = (i + 1) * seg + (j + 1) % seg; d = (i + 1) * seg + j
    return finish(P, np.vstack([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)]), sharp)
def merge(*ms, mats=None):
    P, N, Fc, M = [], [], [], []; o = 0
    for i, m in enumerate(ms):
        P.append(m['P']); N.append(m['N']); Fc.append(m['F'] + o); M.append(m['M'] if mats is None else np.full(len(m['F']), mats[i], np.int32)); o += len(m['P'])
    return dict(P=np.vstack(P), N=np.vstack(N), F=np.vstack(Fc), M=np.concatenate(M))
def xform(m, R=None, t=(0, 0, 0), mirror=None):
    P, N, Fc = m['P'].copy(), m['N'].copy(), m['F'].copy()
    if mirror is not None:
        i = 'xyz'.index(mirror); P[:, i] *= -1; N[:, i] *= -1; Fc = Fc[:, ::-1].copy()
    if R is not None: P = P @ np.asarray(R).T; N = N @ np.asarray(R).T
    return dict(P=(P + np.asarray(t)).astype(np.float32), N=N.astype(np.float32), F=Fc, M=m['M'].copy())
def Rm(ax, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])
