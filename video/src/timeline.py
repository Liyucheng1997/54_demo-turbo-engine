import json, os
from script import SCENES
HERE = os.path.dirname(os.path.abspath(__file__))
TIM = {r["id"]: r for r in json.load(open(os.path.join(HERE, "audio/timing.json"), encoding="utf-8"))}
LEAD, TAIL, T = 0.4, 0.35, 0.6       # 配音前留白 / 后留白 / 转场时长
OUTRO_HOLD = 1.3

def plan():
    out, start = [], 0.0
    for i, sc in enumerate(SCENES):
        vd = TIM[sc["id"]]["dur"]
        last = i == len(SCENES) - 1
        D = LEAD + vd + (OUTRO_HOLD if last else TAIL + T)
        out.append(dict(sc, dur=D, start=start, vstart=start + LEAD, vdur=vd, words=TIM[sc["id"]]["words"]))
        start += D - T
    return out

def word_time(scene_id, word_sub, nth=0):
    """某个词在片段内的时间（秒，已含 LEAD）。"""
    hits = [w for w in TIM[scene_id]["words"] if word_sub in w["w"]]
    return LEAD + hits[nth]["t"]

if __name__ == "__main__":
    for p in plan(): print(f'{p["id"]:10s} start={p["start"]:6.2f} dur={p["dur"]:5.2f}')
    print("total", plan()[-1]["start"] + plan()[-1]["dur"])
