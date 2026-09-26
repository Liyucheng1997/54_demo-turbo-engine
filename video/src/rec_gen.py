"""录制自绘场景：s1 片头 / s3 四冲程示意 / s8 片尾"""
import sys, os, pathlib
from cap import *
from timeline import plan, word_time

P = {p["id"]: p for p in plan()}
only = sys.argv[1:]
URL = pathlib.Path("gen.html").resolve().as_uri()

def params(sid):
    d = dict(dur=P[sid]["dur"])
    if sid == "s3_cycle":
        w = lambda s, n=0: word_time(sid, s, n)
        d["keys"] = [[w("活塞"), 0], [w("上行"), 180], [w("点火"), 360], [w("最后"), 540], [w("气缸") + 0.45, 720]]
    return d

with sync_playwright() as p:
    b = launch(p)
    pg = new_page(b, fake=False)
    pg.goto(URL); pg.wait_for_load_state("load"); pg.evaluate("document.fonts.ready")
    for sid in ["s1_title", "s3_cycle", "s8_outro"]:
        if only and sid not in only: continue
        prm = params(sid)
        if "--still" in sys.argv[1:] or os.environ.get("STILL"):
            for tt in [0.5, 2.5, 4.5, 7.0]:
                pg.evaluate("([id,t,P]) => draw(id,t,P)", [sid, tt, prm]); pg.screenshot(path=f"still_{sid}_{tt}.jpg", type="jpeg", quality=85)
            continue
        record_frames = lambda pg, t: pg.evaluate("([id,t,P]) => draw(id,t,P)", [sid, t, prm])
        # record() 会调用 __advance；这里不需要假时钟，注入一个空实现
        pg.evaluate("window.__advance = () => {}")
        record(pg, f"clips/{sid}.mp4", prm["dur"], record_frames)
    b.close()
