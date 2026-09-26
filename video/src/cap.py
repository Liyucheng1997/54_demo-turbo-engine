"""确定性逐帧录制：接管 performance.now / requestAnimationFrame，每步推进 1/FPS 秒后截图，直接管道给 ffmpeg。"""
import subprocess, imageio_ffmpeg, time
from playwright.sync_api import sync_playwright

FF = imageio_ffmpeg.get_ffmpeg_exe()
FPS = 30
VW, VH, DSF = 1280, 720, 1.5   # 输出 1920x1080

FAKE_TIME = r"""
(() => {
  let now = 0; const q = [];
  performance.now = () => now;
  const _dn = Date.now.bind(Date), base = _dn(); Date.now = () => base + now;
  window.requestAnimationFrame = cb => { q.push(cb); return q.length; };
  window.cancelAnimationFrame = () => {};
  window.__advance = (ms, sub) => {
    sub = sub || 1;
    for (let i = 0; i < sub; i++) {
      now += ms / sub;
      const cbs = q.splice(0); cbs.forEach(cb => { try { cb(now); } catch (e) { console.error(e); } });
    }
  };
  window.__now = () => now;
})();
"""

def launch(p):
    return p.chromium.launch(headless=True, args=["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])

def new_page(browser, fake=True):
    ctx = browser.new_context(viewport={"width": VW, "height": VH}, device_scale_factor=DSF)
    if fake:
        ctx.add_init_script(FAKE_TIME)
    pg = ctx.new_page()
    pg.on("console", lambda m: m.type == "error" and print("  [console]", m.text))
    pg.on("pageerror", lambda e: print("  [pageerror]", e))
    return pg

def record(page, out, seconds, per_frame=None, sub=1, warm=0):
    """per_frame(page, t) 在每帧推进前调用（t=秒，片段内时间）。"""
    n = int(round(seconds * FPS))
    if warm:
        for _ in range(int(warm * FPS)):
            page.evaluate(f"__advance({1000 / FPS}, {sub})")
    enc = subprocess.Popen([FF, "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
                            "-vf", "scale=1920:1080:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "16", out],
                           stdin=subprocess.PIPE)
    t0 = time.time()
    for i in range(n):
        t = i / FPS
        if per_frame:
            per_frame(page, t)
        page.evaluate(f"__advance({1000 / FPS}, {sub})")
        enc.stdin.write(page.screenshot(type="jpeg", quality=95))
    enc.stdin.close(); enc.wait()
    print(f"  {out}: {n} frames in {time.time() - t0:.1f}s")
