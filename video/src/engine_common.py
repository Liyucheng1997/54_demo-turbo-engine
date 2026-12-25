from cap import *

CLEAN_CSS = "#left,#right,#title,#chain,#hint,#tip,#info{display:none!important}"
MIN_CSS = "#hint,#tip{display:none!important}"

SETUP_JS = r"""
(cfg) => {
  const A = window.APP, st = A.st;
  if (A.setLayer) { A.setLayer('drive', true); A.setLayer('pipes', true); }   // v3 默认只展示发动机本体，录制需要整套传动
  window.__cam = (p, t) => { A.camera.position.set(...p); A.controls.target.set(...t); };
  window.__lerp = (a, b, k) => a.map((v, i) => v + (b[i] - v) * k);
  // 围绕 target 在水平面旋转 deg
  window.__orbit = (p, t, deg) => { const r = deg * Math.PI / 180, dx = p[0] - t[0], dz = p[2] - t[2];
    return [t[0] + dx * Math.cos(r) - dz * Math.sin(r), p[1], t[2] + dx * Math.sin(r) + dz * Math.cos(r)]; };
  window.__hl = (i) => { document.querySelectorAll('#chain .c').forEach((c, j) => { if (j !== i) c.classList.remove('hot'); });
    const c = document.querySelectorAll('#chain .c')[i];
    if (i < 0 || !c) { document.querySelectorAll('#chain .c')[0].dispatchEvent(new Event('mouseleave')); return; }
    c.classList.add('hot'); c.dispatchEvent(new Event('mouseenter')); };
  st.throttle = cfg.throttle; st.rpm = cfg.rpm; st.timeScale = cfg.timeScale; st.gear = cfg.gear || 3;
  document.getElementById('thr').value = Math.round(cfg.throttle * 100); document.getElementById('thrV').textContent = Math.round(cfg.throttle * 100) + '%';
  document.getElementById('gear').value = String(st.gear);
  if (cfg.slow !== undefined) { const s = document.getElementById('slow'); s.value = cfg.slow; s.oninput(); }
  if (cfg.opacity !== undefined) { const o = document.getElementById('opa'); o.value = cfg.opacity * 100; o.oninput(); }
  if (cfg.crank !== undefined) { st.crank = cfg.crank; }
  if (cfg.labels === false) { window.MODEL.groups.labels && (window.MODEL.groups.labels.visible = false); document.getElementById('labels').style.display = 'none'; }
}
"""

def open_engine(browser, css=CLEAN_CSS, **cfg):
    pg = new_page(browser)
    pg.goto("http://localhost:8765/index.html")
    pg.wait_for_function("window.READY === true", timeout=60000)
    pg.add_style_tag(content=css)
    pg.evaluate(SETUP_JS, cfg)
    return pg
