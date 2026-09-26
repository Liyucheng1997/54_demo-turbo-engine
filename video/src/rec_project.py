"""录制项目画面：s2 单缸(legacy) / s4 V8 总览 / s5 曲柄连杆 / s6 涡轮(legacy) / s7 传动 + 标题背景图"""
import sys, math, os
from engine_common import *
from timeline import plan, word_time

P = {p["id"]: p for p in plan()}
os.makedirs("clips", exist_ok=True)
only = sys.argv[1:]
def want(k): return not only or k in only
ease = lambda k: k * k * (3 - 2 * k)

LEGACY1 = "http://localhost:8765/legacy/%E5%8F%91%E5%8A%A8%E6%9C%BA%E5%8E%9F%E7%90%86%E5%8F%AF%E8%A7%86%E5%8C%96.html"
LEGACY4 = "http://localhost:8765/legacy/%E5%A4%9A%E7%BC%B8%E6%B6%A1%E8%BD%AE%E5%A2%9E%E5%8E%8B%E5%8F%91%E5%8A%A8%E6%9C%BA.html"
LEGACY_CSS = "#controls,#hint{display:none!important}"

def hide_layers(pg, names):
    pg.evaluate("h => { for (const n of ['block','head','intake','exhaust','drive','flow']) window.MODEL.groups[n].visible = !h.includes(n); }", names)

def cam_path(pg, t, dur, p0, t0, p1, t1, orbit=0):
    k = ease(min(1, t / dur))
    pg.evaluate("([p0,t0,p1,t1,k,o]) => { const t = __lerp(t0,t1,k); __cam(__orbit(__lerp(p0,p1,k), t, o*k), t); }", [p0, t0, p1, t1, k, orbit])

with sync_playwright() as p:
    b = launch(p)

    # ---------- 标题背景：干净的 V8 静帧 ----------
    if want("bg"):
        pg = open_engine(b, throttle=0.5, rpm=4000, slow=30, labels=False)
        pg.evaluate("__cam([-100, 34, 60], [8, 6, 0])")
        for _ in range(60): pg.evaluate("__advance(33.3)")
        pg.screenshot(path="clips/bg_engine.jpg", type="jpeg", quality=92)
        pg.evaluate("__cam([-118, 30, 0], [0, 12, 0])")
        for _ in range(3): pg.evaluate("__advance(33.3)")
        pg.screenshot(path="clips/bg_front.jpg", type="jpeg", quality=92)
        pg.context.close()

    # ---------- s2 单缸四冲程（legacy v1.0） ----------
    if want("s2"):
        sc = P["s2_single"]
        pg = new_page(b); pg.goto(LEGACY1); pg.wait_for_timeout(1200); pg.add_style_tag(content=LEGACY_CSS)
        t_in = word_time("s2_single", "进气"); t_ex = word_time("s2_single", "排气")
        w = math.pi / ((t_ex - t_in) / 3)            # 让“进气/压缩/做功/排气”四个词正好对上四个冲程
        pg.evaluate(f"speed = {w / 1.6}; crankAngle = (({-t_in * w}) % (4*Math.PI) + 4*Math.PI) % (4*Math.PI) + 0.02;")
        def f(pg, t):
            k = ease(min(1, t / sc["dur"]))
            pg.evaluate("([k]) => { const r = 27 - 5*k, a = 0.62 + 0.55*k; camera.position.set(Math.sin(a)*r, 9.5 - 2*k, Math.cos(a)*r); controls.target.set(0, 3.2, 0); }", [k])
        record(pg, "clips/s2_single.mp4", sc["dur"], f)
        pg.context.close()

    # ---------- s4 V8 总览（完整界面） ----------
    if want("s4"):
        sc = P["s4_v8"]
        pg = open_engine(b, css=MIN_CSS, throttle=0.35, rpm=3000, slow=30, crank=700)
        for _ in range(45): pg.evaluate("__advance(33.3)")
        record(pg, "clips/s4_v8.mp4", sc["dur"],
               lambda pg, t: cam_path(pg, t, sc["dur"], [-95, 62, 118], [14, 6, 0], [-80, 44, 96], [12, 6, 0], orbit=-26))
        pg.context.close()

    # ---------- s5 曲柄连杆（正视 V 型，隐藏进排气） ----------
    if want("s5"):
        sc = P["s5_crank"]
        pg = open_engine(b, throttle=0.35, rpm=3000, slow=30, labels=False, opacity=0.05)
        hide_layers(pg, ["intake", "exhaust", "flow", "head"])
        for _ in range(30): pg.evaluate("__advance(33.3)")
        record(pg, "clips/s5_crank.mp4", sc["dur"],
               lambda pg, t: cam_path(pg, t, sc["dur"], [-60, 10, 44], [4, 1, 0], [-38, -3, 55], [6, 2, 0], orbit=0))
        pg.context.close()

    # ---------- s6 涡轮增压（legacy 直列四缸涡轮） ----------
    if want("s6"):
        sc = P["s6_turbo"]
        pg = new_page(b); pg.goto(LEGACY4); pg.wait_for_timeout(1200); pg.add_style_tag(content=LEGACY_CSS)
        pg.evaluate("throttle = 0.9; document.getElementById('throttle').value = 0.9;")
        for _ in range(120): pg.evaluate("__advance(33.3)")
        def f(pg, t):
            k = ease(min(1, t / sc["dur"]))
            pg.evaluate("([k]) => { const L=(a,b)=>a+(b-a)*k; camera.position.set(L(22,19.5), L(12,13), L(26,24)); controls.target.set(L(0,5), L(2,6.5), L(0,8)); }", [k])
        record(pg, "clips/s6_turbo.mp4", sc["dur"], f)
        pg.context.close()

    # ---------- s7 动力传递 ----------
    if want("s7"):
        sc = P["s7_drive"]
        pg = open_engine(b, throttle=0.55, rpm=4500, slow=0, labels=True)
        for _ in range(30): pg.evaluate("__advance(33.3)")
        keys = [(0, -1)] + [(word_time("s7_drive", w), i) for w, i in [("飞轮", 9), ("双离合", 10), ("变速箱", 11), ("差速器", 12), ("车轮", 13)]]
        def f(pg, t):
            cam_path(pg, t, sc["dur"], [96, 40, 84], [50, -2, 0], [112, 24, 58], [52, -4, 0], orbit=0)
            cur = [i for tt, i in keys if t >= tt][-1]
            if getattr(f, "cur", None) != cur: pg.evaluate(f"__hl({cur})"); f.cur = cur
        record(pg, "clips/s7_drive.mp4", sc["dur"], f)
        pg.context.close()

    b.close()
