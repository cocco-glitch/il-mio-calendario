"""Foto e controlli del catalogo «movimento, sfondi e suoni» a 360 x 780 (Chromium).

Uso:  python3 design/notte-1314/effetti/foto.py [cartella_uscita]
- foto delle sezioni in chiaro e scuro (viewport 360 x 780, deviceScaleFactor 1) e a pagina intera;
- controlli: errori JS, scrollWidth <= 360, contrasto WCAG del testo visibile, tocchi >= 44 px,
  movimento ridotto (nessuna animazione o transizione > 0,01 s), AudioContext dopo un clic e tutti i suoni senza eccezioni;
- anteprima.png (foglio di confronto degli sfondi, <= 400 KB) accanto a index.html.
Esce con codice 1 se un controllo fallisce.
"""
import io
import json
import pathlib
import sys

from PIL import Image
from playwright.sync_api import sync_playwright

QUI = pathlib.Path(__file__).resolve().parent
RADICE = QUI.parents[2]
OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else RADICE / "test" / "artifacts" / "notte-1314" / "effetti")
OUT.mkdir(parents=True, exist_ok=True)
URL = QUI.joinpath("index.html").as_uri()

CONTRASTO = r"""() => {
  const num = c => c.match(/[\d.]+/g).map(Number);
  const lum = c => { const [r, g, b] = num(c).slice(0, 3).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * r + .7152 * g + .0722 * b; };
  const mix = (top, bot) => { const a = num(top), b = num(bot), al = a[3] ?? 1; return 'rgb(' + [0, 1, 2].map(i => a[i] * al + b[i] * (1 - al)).join(',') + ')'; };
  const fondo = el => { const stack = []; for (let e = el; e; e = e.parentElement) { const c = getComputedStyle(e).backgroundColor;
      if (c && c !== 'rgba(0, 0, 0, 0)' && c !== 'transparent') { stack.push(c); if ((num(c)[3] ?? 1) == 1) break; } }
    let c = stack.pop() || 'rgb(255,255,255)'; while (stack.length) c = mix(stack.pop(), c); return c; };
  const pseudoFondo = el => { for (let e = el; e; e = e.parentElement) { for (const ps of ['::before']) { const s = getComputedStyle(e, ps);
      if (s.content !== 'none' && s.backgroundColor !== 'rgba(0, 0, 0, 0)' && +s.opacity > .5 && s.position === 'absolute' && (s.transform === 'none' || !/matrix\(0/.test(s.transform))) return s.backgroundColor; } } return null; };
  let peggiore = { r: 99 }, falliti = [], piccoli = [];
  for (const el of document.querySelectorAll('body *')) {
    const st = getComputedStyle(el), b = el.getBoundingClientRect();
    if (st.visibility === 'hidden' || st.display === 'none' || b.width === 0 || el.closest('[aria-hidden="true"], #foglio, .mini')) continue;
    let op = 1; for (let e = el; e; e = e.parentElement) op *= +getComputedStyle(e).opacity;
    if (op < .9) continue;
    if (el.matches('button, select, input, a') && !el.closest('.casella') && (b.height < 43.5 || b.width < 43.5) && !el.disabled) piccoli.push((el.textContent.trim() || el.getAttribute('aria-label') || el.tagName).slice(0, 30) + ' ' + Math.round(b.width) + 'x' + Math.round(b.height));
    const testo = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (!testo) continue;
    let bg = fondo(el); const pf = pseudoFondo(el); if (pf) bg = mix(pf, bg);
    const fg = st.color.startsWith('rgba') ? mix(st.color, bg) : st.color;
    const l1 = lum(fg), l2 = lum(bg), r = (Math.max(l1, l2) + .05) / (Math.min(l1, l2) + .05);
    const grande = parseFloat(st.fontSize) >= 24 || (parseFloat(st.fontSize) >= 18.66 && +st.fontWeight >= 600);
    const nome = el.textContent.trim().slice(0, 30) + ' [' + st.fontSize + ' ' + st.fontWeight + ']';
    if (r < peggiore.r) peggiore = { r: +r.toFixed(2), nome };
    if (r < (grande ? 3 : 4.5)) falliti.push(nome + ' ' + r.toFixed(2));
    if (+st.fontWeight < 400 || +st.fontWeight > 600) falliti.push('peso ' + st.fontWeight + ': ' + nome);
    if (parseFloat(st.fontSize) < 12) falliti.push('testo piccolo: ' + nome);
  }
  return { peggiore, falliti: [...new Set(falliti)].slice(0, 12), piccoli: [...new Set(piccoli)].slice(0, 12), scrollW: document.documentElement.scrollWidth };
}"""

TUTTI_RIPRODUCI = r"""async () => { for (const b of document.querySelectorAll('#movimento .rip')) { b.click(); await new Promise(r => setTimeout(r, 40)); } }"""

LUNGHE = r"""() => {
  const anim = document.getAnimations().filter(a => { const t = a.effect && a.effect.getTiming(); return t && (+t.duration || 0) + (+t.delay || 0) > 10; }).map(a => a.animationName || a.transitionProperty || 'waapi');
  const css = []; const sec = v => v.split(',').map(s => s.trim().endsWith('ms') ? parseFloat(s) / 1000 : parseFloat(s));
  for (const el of document.querySelectorAll('*')) for (const ps of [null, '::before', '::after']) { const s = getComputedStyle(el, ps);
    const m = Math.max(...sec(s.transitionDuration), ...sec(s.animationDuration), ...sec(s.transitionDelay), ...sec(s.animationDelay));
    if (m > .01) css.push((el.className && el.className.baseVal === undefined ? el.className : el.tagName) + (ps || '') + ' ' + m + 's'); }
  return { anim: anim.slice(0, 8), css: [...new Set(css)].slice(0, 8), n: anim.length + css.length };
}"""

def sezioni(pg, tema, rid=""):
    pg.evaluate("document.fonts.ready")
    pg.wait_for_timeout(300)
    for sid in ["inizio", "movimento", "fx-3", "fx-6", "fx-8", "fx-11", "fx-14", "sfondi", "galleria", "suoni", "sintesi"]:
        pg.evaluate(f"document.getElementById('{sid}').scrollIntoView({{block:'start'}}); window.scrollBy(0, -60)")
        pg.wait_for_timeout(120)
        pg.screenshot(path=str(OUT / f"{tema}{rid}-{sid}.png"))

errori, righe = 0, []
with sync_playwright() as p:
    br = p.chromium.launch()
    for tema in ("chiaro", "scuro"):
        ctx = br.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=1)
        pg = ctx.new_page()
        js = []
        pg.on("pageerror", lambda e: js.append(str(e)))
        pg.on("console", lambda m: js.append(m.text) if m.type == "error" else None)
        pg.goto(URL + ("?tema=scuro" if tema == "scuro" else ""))
        ok_analisi = pg.evaluate("window.analisiPronta")
        pg.evaluate(TUTTI_RIPRODUCI)
        pg.wait_for_timeout(1600)
        m = pg.evaluate(CONTRASTO)
        sezioni(pg, tema)
        pg.screenshot(path=str(OUT / f"{tema}-intera.png"), full_page=True)
        # suoni: clic reale su un «Riproduci» della sezione suoni, poi tutte le funzioni
        pg.evaluate("document.getElementById('suoni').scrollIntoView()")
        pg.click("#eventi [data-ev='giusta']")
        su = pg.evaluate("window.provaTuttiISuoni()")
        misure = pg.evaluate("() => [...document.querySelectorAll('#eventi .ev-misure')].map(e => e.textContent)")
        ko = bool(js or m["falliti"] or m["scrollW"] > 360 or su["err"] or not ok_analisi or m["piccoli"])
        errori += ko
        righe.append((tema, {"js": js[:5], "scrollW": m["scrollW"], "contrasto_min": m["peggiore"], "falliti": m["falliti"], "tocchi_piccoli": m["piccoli"],
                             "analisi": ok_analisi, "audio": su["stato"], "errori_suoni": su["err"], "misure_matitaA": misure}, ko))
        ctx.close()
    # movimento ridotto reale
    ctx = br.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=1, reduced_motion="reduce")
    pg = ctx.new_page(); js = []
    pg.on("pageerror", lambda e: js.append(str(e)))
    pg.goto(URL)
    pg.evaluate("window.analisiPronta")
    pg.evaluate(TUTTI_RIPRODUCI)
    pg.wait_for_timeout(100)
    l = pg.evaluate(LUNGHE)
    moto = pg.evaluate("document.documentElement.dataset.moto")
    sezioni(pg, "chiaro", "-ridotto")
    ko = bool(js or l["n"] or moto != "ridotto")
    errori += ko
    righe.append(("ridotto", {"js": js[:5], "data-moto": moto, "lunghe": l}, ko))
    ctx.close()
    # foglio di confronto degli sfondi
    ctx = br.new_context(viewport={"width": 1780, "height": 1300}, device_scale_factor=1)
    pg = ctx.new_page()
    pg.goto(URL + "?foglio=1")
    pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(300)
    png = pg.locator("#foglio").screenshot()
    ctx.close()
    br.close()

img = Image.open(io.BytesIO(png)).convert("RGB")
img.save(OUT / "anteprima-grezza.png")
q = img.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
dest = QUI / "anteprima.png"
q.save(dest, optimize=True)
kb = dest.stat().st_size / 1024
if kb > 400:
    errori += 1
righe.append(("anteprima", {"file": str(dest), "dimensioni": img.size, "KB": round(kb)}, kb > 400))

for nome, m, ko in righe:
    print(("KO " if ko else "ok ") + nome + " " + json.dumps(m, ensure_ascii=False))
print(f"\nfoto in {OUT} · {errori} con problemi")
sys.exit(1 if errori else 0)
