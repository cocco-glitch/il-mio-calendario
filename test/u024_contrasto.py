"""U-024, U-179 (D1, 09/12): contrasto AA (≥ 4,5:1) dei colori semantici e di materia nei 4 temi (chiaro, scuro, vivace chiaro e scuro).
Misura in Chromium il colore calcolato di: voti delle flashcard (Ripeti, Difficile, Bene, Facile), opzioni colorate delle carte,
verdetto «Corretto», priorità «!!», titoli di materia (10 colori della tavolozza), chip del piano nel Mese, badge di Altro.
Il piano nel calendario ha un colore suo (non quello della materia, che coincideva con la categoria «Uni»)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

MISURA = r"""([tema, stile]) => {
  const R = document.documentElement; R.dataset.tema = tema; if (stile) R.dataset.stile = stile; else delete R.dataset.stile;
  const tela = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const rgb = c => { tela.clearRect(0, 0, 1, 1); tela.fillStyle = '#000'; tela.fillStyle = c; tela.fillRect(0, 0, 1, 1); const d = tela.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const lum = ([r, g, b]) => [r, g, b].map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }).reduce((a, v, i) => a + v * [0.2126, 0.7152, 0.0722][i], 0);
  const sopra = (a, b) => a[3] >= 1 ? a : [0, 1, 2].map(i => Math.round(a[i] * a[3] + b[i] * (1 - a[3]))).concat(1);
  const fondo = el => { const pila = []; for (let e = el; e; e = e.parentElement) { const c = rgb(getComputedStyle(e).backgroundColor); if (c[3] > 0) pila.push(c); if (c[3] >= 1) break; }
    let b = rgb(getComputedStyle(document.body).backgroundColor); if (b[3] < 1) b = [255, 255, 255, 1]; for (const c of pila.reverse()) b = sopra(c, b); return b; };
  const cr = el => { const f = fondo(el), t = sopra(rgb(getComputedStyle(el).color), f), a = lum(t), b = lum(f); return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05); };
  const box = document.createElement('div'); box.className = 'card'; box.style.cssText = 'position:fixed;top:0;left:0;z-index:99999'; document.body.appendChild(box);
  const out = {}, metti = (k, html) => { const d = document.createElement('div'); d.innerHTML = html; box.appendChild(d); const el = d.querySelector('[data-m]'); out[k] = Math.round(cr(el) * 100) / 100; };
  ['1', '2', '3', '4'].forEach(n => metti('voto-' + n, '<button class="voto voto-' + n + '" data-m>Bene <small>3 g</small></button>'));
  ['1', '2', '3', '4'].forEach(n => metti('voto-' + n + ' small', '<button class="voto voto-' + n + '">Bene <small data-m>3 g</small></button>'));
  ['0', '1', '2', '3'].forEach(n => metti('op-' + n, '<button class="opzione op-' + n + '" data-m>Opzione</button>'));
  metti('Corretto', '<span class="qz-verdetto ok" data-m>Corretto.</span>');
  metti('priorità !!', '<span class="prio p2" data-m>!!</span>');
  ['#e9a23b', '#2fbf8f', '#6c8cff', '#f0708a', '#a78bfa', '#38bdf8', '#f97316', '#14b8a6', '#eab308', '#ec4899'].forEach(c => metti('titolo ' + c, '<h2 class="card-titolo" style="--c:' + c + '" data-m>Chimica</h2>'));
  ['#e9a23b', '#14b8a6', '#7c8597'].forEach(c => metti('piano nel Mese ' + c, '<span class="mese-chip studio" style="--c:' + c + '" data-m>Chi U1 L1</span>'));
  metti('badge', '<span style="position:relative;display:inline-block"><span class="badge" data-m>2</span></span>');
  const pianoUguale = (() => { const d = document.createElement('div'); d.innerHTML = '<span class="mese-chip studio" style="--c:#f97316">a</span><span class="mese-chip" style="--c:#f97316">b</span>'; box.appendChild(d);
    const [x, y] = d.children; return getComputedStyle(x).backgroundColor === getComputedStyle(y).backgroundColor; })();
  box.remove(); return { out, pianoUguale }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 360, 'height': 800}); pg.on('pageerror', lambda e: js.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    for tema, stile in [('chiaro', ''), ('scuro', ''), ('chiaro', 'vivace'), ('scuro', 'vivace')]:
        r = pg.evaluate(MISURA, [tema, stile])
        sotto = {k: v for k, v in r['out'].items() if v < 4.5}
        nome = tema + (' ' + stile if stile else '')
        ok(not sotto, '%s: %d testi tutti ≥ 4,5:1 (sotto soglia: %s)' % (nome, len(r['out']), sotto))
        ok(not r['pianoUguale'], '%s: il piano nel Mese ha un colore diverso da un evento della stessa tinta' % nome)
    ok(not js, 'nessun errore JS: %s' % js[:2])
    b.close()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
