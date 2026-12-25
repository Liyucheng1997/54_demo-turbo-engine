"""把 cache/*.npz 量化、差分、gzip 后封成 assets/engine-model.js（base64，双击 index.html 也能加载）"""
import os, json, gzip, base64, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
QP = 16383
def planes(a):   # u16 → 低/高字节平面
    a = a.astype(np.uint16).reshape(-1); return (a & 255).astype(np.uint8).tobytes() + (a >> 8).astype(np.uint8).tobytes()
def zz(d): d = d.astype(np.int64); return ((d << 1) ^ (d >> 63)) & 0xffff
def oct16(n):
    n = n / (np.abs(n).sum(1, keepdims=True) + 1e-12); o = n[:, :2].copy(); neg = n[:, 2] < 0
    sg = np.where(o >= 0, 1.0, -1.0); o[neg] = ((1 - np.abs(o[:, ::-1])) * sg)[neg]; return np.round((o * .5 + .5) * 1023).astype(np.int64)
def morton(c):
    q = ((c - c.min(0)) / (np.ptp(c, 0).max() + 1e-9) * 1023).astype(np.uint64); r = np.zeros(len(c), np.uint64)
    for b in range(10):
        for i in range(3): r |= ((q[:, i] >> np.uint64(b)) & np.uint64(1)) << np.uint64(3 * b + i)
    return r
def encode(z):
    P, N, F, M = z['P'], z['N'], z['F'], z['M']; c = P[F].mean(1); o = np.lexsort((morton(c), M)); F, M = F[o], M[o]
    # 顶点按首次使用重排
    fl = F.reshape(-1); u, first = np.unique(fl, return_index=True); ordv = u[np.argsort(first)]; rm = np.full(len(P), -1, np.int64); rm[ordv] = np.arange(len(ordv)); P, N, fl = P[ordv], N[ordv], rm[fl]
    lo = P.min(0); ex = float(np.ptp(P, 0).max()) or 1; q = np.round((P - lo) / ex * QP).astype(np.int64); oc = oct16(N)
    dq = np.diff(q, axis=0, prepend=np.zeros((1, 3), np.int64)); do = np.diff(oc, axis=0, prepend=np.zeros((1, 2), np.int64))
    dq = ((dq + 32768) % 65536) - 32768
    hw = np.maximum.accumulate(np.r_[-1, fl[:-1]]) + 1 if len(fl) else fl; code = np.maximum(hw, 0) - fl       # 高水位编码：新顶点=0
    assert (code >= 0).all()
    cl_, ch = code & 0xffff, code >> 16
    blob = b''.join([planes(zz(dq[:, i])) for i in range(3)] + [planes(zz(do[:, i])) for i in range(2)] + [planes(cl_), ch.astype(np.uint8).tobytes()])
    groups = [[int(m), int((M == m).sum())] for m in np.unique(M)]
    return blob, dict(v=len(P), i=len(fl), lo=[round(float(v), 5) for v in lo], ex=round(ex, 6), g=groups)
def run():
    man = json.load(open(os.path.join(HERE, 'cache', 'manifest.json'))); out, meta, off, tris = [], {}, 0, 0
    for n in man['parts']:
        f = os.path.join(HERE, 'cache', n + '.npz')
        if not os.path.exists(f): continue
        z = np.load(f); b, m = encode(z); m['o'] = off; m['mats'] = [str(s) for s in z['mats']]; off += len(b); out.append(b); meta[n] = m; tris += m['i'] // 3
    vol = os.path.join(HERE, 'cache', 'aovol.npz'); av = None
    if os.path.exists(vol):
        z = np.load(vol); a = z['data'].reshape(-1, 4).T.copy(); b = np.diff(a, axis=1, prepend=np.zeros((4, 1), a.dtype)).astype(np.uint8).tobytes(); av = dict(o=off, n=len(b), dim=z['dim'].tolist(), lo=z['lo'].tolist(), hi=z['hi'].tolist()); out.append(b); off += len(b)
    raw = b''.join(out); gz = gzip.compress(raw, 9)
    js = 'window.ENGINE_MODEL=' + json.dumps(dict(parts=meta, bolts=man['bolts'], extra=man['extra'], ao=av, data=base64.b64encode(gz).decode()), separators=(',', ':')) + ';'
    d = os.path.join(HERE, '..', 'assets'); os.makedirs(d, exist_ok=True); open(os.path.join(d, 'engine-model.js'), 'w', encoding='utf-8').write(js)
    print(f'pack: {len(meta)} parts, {tris / 1e6:.2f}M tris, raw {len(raw) / 1e6:.1f}MB, gz {len(gz) / 1e6:.1f}MB')
if __name__ == '__main__': run()
