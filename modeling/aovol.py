"""全机静态件体素化 → 每体素 64 方向可见度 → L1 球谐（均值 + 方向），full / cut 各一份"""
import os, json, math, numpy as np, torch
HERE = os.path.dirname(os.path.abspath(__file__)); DEV = 'cuda' if torch.cuda.is_available() else 'cpu'
LO, HI, H = np.array([-32., -16, -52]), np.array([37., 50, 52]), .9
def pts_of(z, M, h):
    P = z['P'] @ M[:3, :3].T + M[:3, 3]; t = torch.as_tensor(P[z['F']], dtype=torch.float32, device=DEV); a = torch.linalg.vector_norm(torch.linalg.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), dim=1) / 2
    n = (a / (h * h) * 6).ceil().long().clamp(1, 20000); i = torch.repeat_interleave(torch.arange(len(t), device=DEV), n); u = torch.rand(len(i), 2, device=DEV); s = u[:, 0].sqrt(); q = t[i]
    return q[:, 0] * (1 - s)[:, None] + q[:, 1] * (s * (1 - u[:, 1]))[:, None] + q[:, 2] * (s * u[:, 1])[:, None]
@torch.no_grad()
def run():
    torch.manual_seed(1); man = json.load(open(os.path.join(HERE, 'cache', 'manifest.json'))); ex = man['extra']; load = lambda n: np.load(os.path.join(HERE, 'cache', n + '.npz')); cache = {}
    def T(x, y, z): M = np.eye(4); M[:3, 3] = (x, y, z); return M
    dyn = [('damper', T(ex['damperX'], 0, 0))] + [(p[0], T(*p[1:4])) for p in ex['pulleys']] + [(n, T(ex['turbo'][0] + dx, ex['turbo'][1], s * ex['turbo'][2])) for s in (1, -1) for n, dx in zip(('wheel_c', 'wheel_t'), ex['wheels'])]
    dim = np.ceil((HI - LO) / H).astype(int); nd = 64; k = torch.arange(nd, device=DEV) + .5; ph = torch.acos(1 - 2 * k / nd); th = math.pi * (1 + 5 ** .5) * k; D = torch.stack([ph.sin() * th.cos(), ph.cos(), ph.sin() * th.sin()], -1).float(); out = []
    lo = torch.tensor(LO, dtype=torch.float32, device=DEV); dm = torch.tensor(dim.copy(), device=DEV)
    for mode in ('full', 'cut'):
        occ = torch.zeros(*dim.tolist(), dtype=torch.bool, device=DEV)
        lst = [(s['p'], np.array(s['m']).reshape(4, 4).T) for s in ex['scene'] if s['d'] in ('both', mode) and s['l'] not in ('drive', 'pipes', 'stand')] + dyn
        for n, M in lst:
            if n not in cache: cache[n] = load(n)
            i = ((pts_of(cache[n], M, H) - lo) / H).long(); ok = ((i >= 0) & (i < dm)).all(1); i = i[ok]; occ[i[:, 0], i[:, 1], i[:, 2]] = True
        g = torch.stack(torch.meshgrid(*[torch.arange(int(n), device=DEV) for n in dim], indexing='ij'), -1).view(-1, 3).float() + .5
        A = torch.zeros(len(g), device=DEV); B = torch.zeros(len(g), 3, device=DEV); flat = occ.view(-1); far = 28.
        for d in D:
            vis = torch.ones(len(g), device=DEV); alive = torch.ones(len(g), dtype=torch.bool, device=DEV)
            for st in range(int(far)):
                t = 1.3 + st; q = (g + d * t).long(); ins = ((q >= 0) & (q < dm)).all(1); idx = (q[:, 0].clamp(0, dim[0] - 1) * dim[1] + q[:, 1].clamp(0, dim[1] - 1)) * dim[2] + q[:, 2].clamp(0, dim[2] - 1)
                hit = alive & ins & flat[idx]; vis[hit] = .55 * (st / far) ** 1.2; alive &= ~hit
            A += vis; B += vis[:, None] * d
        A /= nd; B = B * 3 / nd; V = torch.cat([A[:, None], B / 1.5 * .5 + .5], 1).clamp(0, 1)
        out.append((V.view(*dim.tolist(), 4).permute(2, 1, 0, 3) * 63).round().mul(255 / 63).round().byte().cpu().numpy())       # z,y,x → Data3DTexture
        print(mode, 'occ', float(occ.float().mean()), 'mean vis', float(A.mean()))
    np.savez(os.path.join(HERE, 'cache', 'aovol.npz'), data=np.stack(out), dim=dim, lo=LO, hi=LO + dim * H)
if __name__ == '__main__': run()
