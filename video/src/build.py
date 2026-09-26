"""生成 ASS 字幕并合成最终视频（转场 + 配音 + 音乐闪避 + 音效）"""
import re, subprocess, os, shutil
import imageio_ffmpeg
from timeline import plan, T

FF = imageio_ffmpeg.get_ffmpeg_exe()
PL = plan(); TOTAL = PL[-1]["start"] + PL[-1]["dur"]
PUNCT = "，。；：？！、,.;:?!"
DISPLAY = {"一八三六四五二七": "1-8-3-6-4-5-2-7", "九十度": "90°"}
TRANS = ["fade", "smoothleft", "circleopen", "zoomin", "smoothleft", "smoothup", "fadeblack"]

def ts(x):
    h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def chunks(text, maxlen=16):
    parts = re.findall(r"[^，。；：？！]+[，。；：？！]?", text)
    core = lambda p: "".join(ch for ch in p if ch not in PUNCT)
    merged, carry = [], ""                      # 过短的片段（如“最后，”）并入下一句
    for p in parts:
        p = carry + p; carry = ""
        if len(core(p)) <= 3: carry = p
        else: merged.append(p)
    if carry: merged.append(carry)
    out, cur = [], ""
    for p in merged:
        if cur and len(core(cur + p)) > maxlen: out.append(cur); cur = ""
        cur += p
    if cur: out.append(cur)
    return out

def subs_for(sc):
    S = "".join(ch for ch in sc["text"] if ch not in PUNCT)
    joined = "".join(w["w"] for w in sc["words"])
    assert joined == S, (joined, S)
    starts, pos = {}, 0
    for w in sc["words"]:
        starts[pos] = w["t"]; pos += len(w["w"])
    def time_at(ci):  # 字符位置 → 所在词的开始时间
        k = max(p for p in starts if p <= ci); return starts[k]
    res, ci = [], 0
    cs = chunks(sc["text"])
    for i, c in enumerate(cs):
        n = sum(1 for ch in c if ch not in PUNCT)
        a = sc["vstart"] + time_at(ci)
        ci += n
        b = sc["vstart"] + (time_at(ci) if i < len(cs) - 1 else sc["vdur"] + 0.25)
        disp = c.rstrip("，。；：")
        disp = re.sub(r"[，；：]", "  ", disp)
        for k, v in DISPLAY.items(): disp = disp.replace(k, v)
        res.append((a - 0.05, b - 0.05, disp))
    return res

def write_ass():
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Microsoft YaHei,56,&H00FFFFFF,&H00FFFFFF,&H00140D0A,&H96000000,-1,0,0,0,100,100,2,0,1,3.2,1.5,2,60,60,104,1
Style: Tag,Microsoft YaHei,30,&H00FFFFFF,&H00FFFFFF,&H002B17E3,&H002B17E3,-1,0,0,0,100,100,3,0,3,9,0,2,60,60,188,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for sc in PL:
        for a, b, d in subs_for(sc):
            lines.append(f"Dialogue: 0,{ts(a)},{ts(b)},Sub,,0,0,0,,{{\\fad(120,120)}}{d}")
        if sc["tag"]:
            a = sc["start"] + T * 0.8
            lines.append(f"Dialogue: 1,{ts(a)},{ts(a + 2.8)},Tag,,0,0,0,,{{\\fad(250,300)}}{sc['tag']}")
    open("subs.ass", "w", encoding="utf-8-sig").write(head + "\n".join(lines) + "\n")
    print("\n".join(lines))

def build(out="engine_explainer.mp4"):
    os.makedirs("fonts", exist_ok=True)
    for f in ("msyh.ttc", "msyhbd.ttc"):
        if not os.path.exists(f"fonts/{f}"): shutil.copy(f"C:/Windows/Fonts/{f}", f"fonts/{f}")
    args = [FF, "-y", "-loglevel", "error"]
    for sc in PL: args += ["-i", f"clips/{sc['id']}.mp4"]
    for sc in PL: args += ["-i", f"audio/{sc['id']}.mp3"]
    args += ["-i", "audio/music.wav", "-i", "audio/sfx.wav"]
    n = len(PL); fc = []
    for i in range(n):
        fc.append(f"[{i}:v]settb=AVTB,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=0.3,fps=30,format=yuv420p[v{i}]")
    prev = "v0"
    for i in range(1, n):
        fc.append(f"[{prev}][v{i}]xfade=transition={TRANS[i - 1]}:duration={T}:offset={PL[i]['start']:.3f}[x{i}]"); prev = f"x{i}"
    fc.append(f"[{prev}]trim=0:{TOTAL:.3f},fade=t=in:st=0:d=0.5,fade=t=out:st={TOTAL - 0.9:.3f}:d=0.9,scale=out_range=tv,format=yuv420p,subtitles=subs.ass:fontsdir=fonts[vout]")
    for i, sc in enumerate(PL):
        d = int(sc["vstart"] * 1000)
        fc.append(f"[{n + i}:a]aresample=44100,aformat=channel_layouts=stereo,adelay={d}|{d},apad[a{i}]")
    fc.append("".join(f"[a{i}]" for i in range(n)) + f"amix=inputs={n}:normalize=0,atrim=0:{TOTAL:.3f},volume=1.35,asplit=2[voice][sc]")
    fc.append(f"[{2 * n}:a]volume=0.30[mus]")
    fc.append("[mus][sc]sidechaincompress=threshold=0.03:ratio=6:attack=40:release=450[duck]")
    fc.append(f"[{2 * n + 1}:a]volume=0.25[sfx]")
    fc.append(f"[voice][duck][sfx]amix=inputs=3:normalize=0,atrim=0:{TOTAL:.3f},loudnorm=I=-15:TP=-1.5:LRA=11[aout]")
    args += ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
             "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-profile:v", "high",
             "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", out]
    subprocess.run(args, check=True)
    print("done", out)

if __name__ == "__main__":
    write_ass(); build()
