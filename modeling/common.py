"""全机公共尺寸与坐标。世界：X 曲轴（-X 前端轮系，+X 飞轮端），Y 上；列坐标 (x, y 沿缸轴, o 朝外=排气侧)，以 +Z 侧（右列 5-8 缸）为准，左列镜像。"""
from sdflib import *
SP = 10.4; BORE_R = 4.325; STROKE_R = 4.15; ROD = 14.4; DECK = 21.55; OFF = 1.15
CX = [(j - 1.5) * SP for j in range(4)]            # 列内缸心 x（列局部）
MX = [(j - 2) * SP for j in range(5)]              # 主轴承 x
C45 = math.sqrt(.5)
VT = 17.0                                           # 气门倾角
V_O, V_Y, V_LEN, CAM_RB, BUCKET = 1.95, 22.35, 8.37, 1.55, 0.85
CAM_S = V_LEN + BUCKET + CAM_RB                     # 气门底到凸轮轴心沿气门轴的距离
CAM_O = V_O + CAM_S * math.sin(math.radians(VT)); CAM_Y = V_Y + CAM_S * math.cos(math.radians(VT))
HEAD_TOP = 31.6
FRONT, REAR = -23.1, 23.1                           # 缸体前后端面
TURBO = (9.0, 31.0, 41.0)
CHAIN_X = (24.3, 25.3)
def toB(p):   # 世界 → 列坐标（+Z 列）
    x, y, z = p.unbind(-1); return stack(x, (y + z) * C45, (z - y) * C45)
def b2w(x, y, o): return (x, (y - o) * C45, (y + o) * C45)
def Rb(): # 列→世界 旋转矩阵（列向量 x,y,o）
    return np.array([[1, 0, 0], [0, C45, -C45], [0, C45, C45]])
def plane_tag(planes, base=0, mach=1, eps=.03):
    """planes: [(轴, 值)]，落在这些平面上的面片视为机加工面"""
    def t(c, n):
        m = np.full(len(c), base, np.int32)
        for ax, v in planes:
            i = 'xyz'.index(ax); m[(np.abs(c[:, i] - v) < eps) & (np.abs(n[:, i]) > .97)] = mach
        return m
    return t
# ---- 剖切体：右列外侧前两缸 ----
def cutter(p):
    q = toB(p); x, y, z = p.unbind(-1)
    return I(-q[..., 2], .0 - z, x - 1.15, -20.6 - x)
REG = {}
def part(name, **k):
    def d(fn): REG[name] = (fn, k); return fn
    return d
def bolts(lst, kind, pts, dirv):
    """登记螺栓实例：pts 世界坐标，dirv 朝外方向"""
    for q in pts: lst.append((kind, tuple(float(v) for v in q), tuple(float(v) for v in dirv)))
BOLTS = []
SCENE = []          # 静态件摆放：网页端与 AO 体积烘焙共用
EXTRA = {}
def place(p, layer, pick, at='w', mode='both', t=(0, 0, 0), rot=None, mir=None):
    """at: w 世界 | b1 右列 | b0 左列 | bb 两列；mode: both / full / cut；rot: [(轴,度)...] 依次作用"""
    for a in (['b1', 'b0'] if at == 'bb' else [at]):
        M = np.eye(4)
        for ax, dg in rot or []: R = np.eye(4); R[:3, :3] = Rm(ax, dg); M = R @ M
        if mir: S_ = np.eye(4); S_['xyz'.index(mir)]['xyz'.index(mir)] = -1; M = S_ @ M
        M[:3, 3] += t
        if a != 'w':
            B = np.eye(4); B[:3, :3] = Rb(); B[0, 3] = OFF if a == 'b1' else -OFF
            if a == 'b0': Z = np.eye(4); Z[2, 2] = -1; B = Z @ B
            M = B @ M
        SCENE.append(dict(p=p, l=layer, k=pick, d=mode, b={'b1': 1, 'b0': 0}.get(a, -1), m=[round(float(v), 5) for v in M.T.reshape(-1)]))
def bank_bolts(kind, pts, dirv, sides=(1, 0)):
    """列坐标下的螺栓，左右列同时登记"""
    for s in sides:
        q = [(x + (OFF if s else -OFF), *[v * (1 if s or i == 0 else -1) for i, v in enumerate(b2w(0, y, o)[1:])]) for x, y, o in pts]
        d = b2w(dirv[0], dirv[1], dirv[2]); d = (d[0], d[1], d[2] * (1 if s else -1)); bolts(BOLTS, kind, q, d)
