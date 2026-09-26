import asyncio, json, subprocess, re
import edge_tts
from script import SCENES, VOICE, RATE
import imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe()

def dur(path):
    out = subprocess.run([FF, "-i", path], capture_output=True, text=True).stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", out).groups()
    return int(h) * 3600 + int(m) * 60 + float(s)

async def one(sc):
    com = edge_tts.Communicate(sc["text"], VOICE, rate=RATE, boundary="WordBoundary")
    words = []
    with open(f"audio/{sc['id']}.mp3", "wb") as f:
        async for ch in com.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                words.append(dict(t=ch["offset"] / 1e7, d=ch["duration"] / 1e7, w=ch["text"]))
    return dict(id=sc["id"], words=words, dur=dur(f"audio/{sc['id']}.mp3"))

async def main():
    import os; os.makedirs("audio", exist_ok=True)
    res = [await one(s) for s in SCENES]
    json.dump(res, open("audio/timing.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in res: print(r["id"], round(r["dur"], 2), len(r["words"]), r["words"][:3])

asyncio.run(main())
