"""python build.py [零件名前缀 ...]：烘焙零件到 cache/，随后 pack 到 assets/engine-model.js"""
import sys, os, time, json, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE] + ([os.environ['PYLIB']] if os.environ.get('PYLIB') else [])
import numpy as np, common
os.makedirs(os.path.join(HERE, 'cache'), exist_ok=True)
for m in ('p_block', 'p_head', 'p_intake', 'p_exhaust', 'p_front', 'p_misc', 'p_inner', 'p_drive'):
    if os.path.exists(os.path.join(HERE, m + '.py')): importlib.import_module(m)
nopack = '--nopack' in sys.argv; want = [a for a in sys.argv[1:] if a != '--nopack']; t = time.time()
for n, (fn, k) in common.REG.items():
    if want and not any(n == w or (w.endswith('*') and n.startswith(w[:-1])) for w in want): continue
    m = fn(); np.savez(os.path.join(HERE, 'cache', n + '.npz'), mats=np.array(k.get('mats', ['cast'])), **m)
json.dump(dict(bolts=[[k, *[round(v, 4) for v in p], *[round(v, 4) for v in d]] for k, p, d in common.BOLTS], parts=list(common.REG), extra=dict(common.EXTRA, scene=common.SCENE)), open(os.path.join(HERE, 'cache', 'manifest.json'), 'w'))
print(f'total {time.time() - t:.1f}s')
if not nopack:
    import aovol, pack; aovol.run(); pack.run()
