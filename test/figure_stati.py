"""24/12/2026: le figure negli stati della lezione e del visore mai provati (voci 2.6, 2.7, 2.8, 4.7, 4.8, 4.9, 6.6, 6.8, 7.2 di SISTEMA-FIGURE.md).
- L cambio di livello e ritorno: ogni figura una volta sola, sotto il paragrafo che la nomina nel testo di quel livello; rispiegazione dopo un errore: le figure restano, e il nome
  scritto solo lì si tocca; chiusa e riaperta la lezione è uguale; senza rete, col PDF sul dispositivo, è uguale;
- V visore: doppio tocco 1 ↔ 2,5, rotella con Ctrl, zoom fra 1 e 6, la figura trascinata non esce dal suo bordo, Tab e Maiusc+Tab girano fra i suoi pulsanti;
- I immagine che non si carica (iPad con poca memoria: canvas vuoto): resta la didascalia, il tocco apre il libro, niente riquadri rotti;
- M trenta figure in un concetto (la memoria ne tiene 24): tutte a schermo, ognuna la sua;
- C sei figure: a Claude al più 4 immagini, le altre dette come non viste.
Simulati: window.claude (sample), PDF generato con reportlab. Uso: python3 test/figure_stati.py"""
import io, os
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(QUI, 'figure_memoria.py'), encoding='utf8').read()
exec(compile(_s[_s.index('import json, os'):_s.index('IT = [[')], os.path.join(QUI, 'figure_memoria.py'), 'exec'))
exec(_s[_s.index('PREPARA = '):_s.index('APRI = ')])
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
def libro(pagine):   # pagine = [[didascalie]]; ogni figura ha una barra lunga quanto il suo numero d'ordine
    b = io.BytesIO(); c = canvas.Canvas(b, pagesize=A4); k = 0
    for dd in pagine:
        c.setFont('Helvetica', 10); c.drawString(60, 800, 'Il testo della pagina parla del plesso e del braccio, con parole di ogni giorno.'); y = 770
        for d in dd:
            k += 1; c.setFillColorRGB(.2, .3, .7)
            for j in range(7): c.rect(60 + 45 * j, y - 70, 30, 20 + 7 * j, fill=1, stroke=0)
            c.setFillColorRGB(.8, .1, .1); c.rect(60, y - 78, 12 * k, 6, fill=1, stroke=0); c.setFillColorRGB(0, 0, 0); c.drawString(60, y - 92, d); y -= 122
        c.showPage()
    c.save(); return list(b.getvalue())
def righe(pagine): return [['Il testo della pagina parla del plesso e del braccio, con parole di ogni giorno.'] + dd for dd in pagine]
DUE = [[], ['Figura 2.1 I tronchi e i fasci', 'Figura 2.2 Il nervo mediano'], []]
SEI = [['Figura 1.%d Parte %s' % (k, 'abcdef'[k - 1]) for k in range(1, 7)]] + [[]] * 2
TRENTA = [['Figure %d.%d Panel of the market' % (p, k) for k in range(1, 7)] for p in range(1, 6)]
SAMPLE = """window.__imm = []; window.claude = { use: async c => c !== 'sample' ? null : async (t, o) => { const p = t.map(x => typeof x.content === 'string' ? x.content : JSON.stringify(x.content)).join('\\n'); window.__imm.push([(o.images || []).length, p]); const d = 'La figura è nella pagina [p. 2].';
  const testo = /domande di verifica/.test(p) ? JSON.stringify({ domande: [{ q: 'Da dove nascono i fasci?', opts: ['Dai tronchi', 'Dalle ossa', 'Dai vasi'], giusta: 'Dai tronchi', spieg: 'Dai tronchi [p. 2].' }] })
    : /Rispiega SOLO/.test(p) ? 'Guarda la Figura 2.2 e segui il nervo mediano [p. 2].' : __liv === 'Dettagliato' ? 'Il nervo mediano è nella Figura 2.2 [p. 2].\\n\\nI tronchi formano i fasci, come mostra la Figura 2.1 [p. 2].' : 'I tronchi formano i fasci: li mostra la Figura 2.1 [p. 2].\\n\\nIl braccio segue il plesso [p. 2].';
  return { text: testo, modelTierApplied: o.modelTier, modelApplied: null }; } }; window.__liv = 'Medio';"""
STATO = """() => { const q = [...document.querySelectorAll('.lz-testo.lz-corpo > *, .lz-spiega > *')], T = document.querySelector('.lz-testo'); const n = x => (/\\d+\\.\\d+/.exec(x.querySelector('.lz-dida').textContent) || [''])[0];
  return { testo: [...T.children].map(x => x.matches('.lz-fig') ? n(x) : x.tagName === 'P' ? 'P' : '').filter(Boolean), fondo: [...document.querySelectorAll('.lz-figure .lz-fig')].map(n), img: [...document.querySelectorAll('.lz-fig')].map(x => !!x.querySelector('img')?.naturalWidth), tasti: [...document.querySelectorAll('.lz-rim')].map(x => x.textContent) }; }"""
with sync_playwright() as pw:
    b = pw.chromium.launch(); ctx = b.new_context(viewport={'width': 360, 'height': 780}, has_touch=True, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA); pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    def apri(id, pagine='[2]'):
        pg.evaluate("([id, p]) => { Lezione.apri(id, p, { titolo: 'Prova', concetti: ['tronchi e fasci'] }); }", [id, json.loads(pagine)]); pg.wait_for_selector('.lz-fig', timeout=15000)
    def aspetta(c): return pg.evaluate("() => new Promise(ok => { const t = performance.now(), g = () => %s ? ok(true) : performance.now() - t > 6000 ? ok(false) : requestAnimationFrame(g); g(); })" % c)
    def chiudi(): pg.evaluate("() => document.querySelector('.lz').closest('dialog').querySelector('.visore-testa button').click()"); pg.wait_for_selector('.lz', state='detached', timeout=5000)
    def livello(nome, primo):
        pg.evaluate("n => { __liv = n; }", nome); pg.get_by_role('button', name=nome, exact=True).click(); pg.wait_for_function("t => document.querySelector('.lz-testo p')?.textContent.startsWith(t) && document.querySelectorAll('.lz-fig img').length === 2", arg=primo, timeout=10000)
    # ---------- L ----------
    pg.evaluate(PREPARA, ['st', 'Anatomia', righe(DUE), libro(DUE)]); apri('st'); pg.wait_for_function("() => document.querySelectorAll('.lz-fig img').length === 2", timeout=10000); a = pg.evaluate(STATO)
    ok(a['testo'][:2] == ['P', '2.1'] and a['fondo'] == ['2.2'] and all(a['img']) and a['tasti'] == ['Figura 2.1'], 'L livello Medio: la 2.1 sotto il suo paragrafo, la 2.2 in fondo (%s)' % a)
    livello('Dettagliato', 'Il nervo mediano'); d = pg.evaluate(STATO); ok(d['testo'] == ['P', '2.2', 'P', '2.1'] and d['fondo'] == [] and all(d['img']), 'L livello Dettagliato: ognuna sotto il paragrafo nuovo, una volta sola (%s)' % d)
    livello('Medio', 'I tronchi'); z = pg.evaluate(STATO); ok(z == a, 'L tornati a Medio: come prima (%s)' % z)
    pg.get_by_role('button', name='Dalle ossa').click(); pg.wait_for_function("() => /segui il nervo/.test(document.querySelector('.lz-ripara')?.textContent || '')", timeout=10000); r = pg.evaluate(STATO)
    ok(r['testo'] == a['testo'] and r['fondo'] == a['fondo'] and r['img'] == a['img'], 'L rispiegazione dopo un errore: le figure restano dove sono (%s)' % r)
    ok(r['tasti'].count('Figura 2.2') == 1, 'L la figura nominata solo nella rispiegazione si tocca (tasti: %s)' % r['tasti'])
    chiudi(); apri('st'); pg.wait_for_function("() => document.querySelectorAll('.lz-fig img').length === 2", timeout=10000); z = pg.evaluate(STATO); ok(z['testo'] == a['testo'] and z['fondo'] == a['fondo'] and all(z['img']), 'L chiusa e riaperta: uguale (%s)' % z); chiudi()
    ctx.set_offline(True); pg.evaluate("() => PaginaLibro.libera()"); apri('st'); pg.wait_for_function("() => document.querySelectorAll('.lz-fig img').length === 2", timeout=10000); z = pg.evaluate(STATO); ok(z['testo'] == a['testo'] and z['fondo'] == a['fondo'], 'L senza rete, col PDF sul dispositivo: uguale (%s)' % z); ctx.set_offline(False)
    # ---------- V ----------
    pg.locator('.lz-testo .lz-fig').first.click(); pg.wait_for_selector('.fig-zoom img'); pg.wait_for_function("() => !document.getAnimations().some(x => x.playState === 'running' && x.effect.getTiming().iterations !== Infinity)")
    M = "() => { const m = getComputedStyle(document.querySelector('.fig-zoom img')).transform, x = m === 'none' ? new DOMMatrix() : new DOMMatrix(m); return [+x.a.toFixed(3), Math.round(x.e), Math.round(x.f)]; }"
    r = pg.evaluate("() => { const x = document.querySelector('.fig-zoom-tela').getBoundingClientRect(); return [x.left, x.top, x.width, x.height]; }"); cx, cy = r[0] + r[2] / 2, r[1] + r[3] / 2
    pg.mouse.dblclick(cx, cy); s1 = pg.evaluate(M); pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 400")); pg.mouse.dblclick(cx, cy); s2 = pg.evaluate(M); ok(s1[0] == 2.5 and s2 == [1, 0, 0], 'V doppio tocco: 2,5 volte, poi com era (%s, %s)' % (s1, s2))
    pg.keyboard.down('Control'); pg.mouse.wheel(0, -100); w1 = pg.evaluate(M); pg.mouse.wheel(0, 3000); w2 = pg.evaluate(M); pg.keyboard.up('Control'); ok(1.3 < w1[0] < 2.2 and w2[0] == 1, 'V rotella con Ctrl: ingrandisce e non scende sotto 1 (%s, %s)' % (w1, w2))
    for _ in range(8): pg.get_by_role('button', name='Ingrandisci').click()
    m6 = pg.evaluate(M); pg.mouse.move(cx, cy); pg.mouse.down(); pg.mouse.move(cx + 3000, cy + 3000, steps=4); pg.mouse.up(); f = pg.evaluate(M); lim = [r[2] * 5 / 2, r[3] * 5 / 2]
    ok(m6[0] == 6 and abs(f[1] - lim[0]) <= 2 and abs(f[2] - lim[1]) <= 2, 'V zoom al massimo 6 e il trascinamento si ferma al bordo (%s, limite %s)' % (f, [round(x) for x in lim]))
    for _ in range(8): pg.get_by_role('button', name='Rimpicciolisci').click()
    ok(pg.evaluate(M) == [1, 0, 0], 'V rimpicciolita fino in fondo: 1 volta e al centro (%s)' % pg.evaluate(M))
    n = pg.locator('.fig-zoom button').count(); pg.locator('.fig-zoom-chiudi').focus(); giro = []
    for _ in range(n): pg.keyboard.press('Tab'); giro.append(pg.evaluate("() => document.activeElement.closest('.fig-zoom') ? document.activeElement.getAttribute('aria-label') || document.activeElement.textContent : 'FUORI'"))
    pg.keyboard.press('Shift+Tab'); ok(len(set(giro)) == n and 'FUORI' not in giro and pg.evaluate("() => !!document.activeElement.closest('.fig-zoom')"), 'V Tab gira fra i %d pulsanti della figura e non esce (%s)' % (n, giro)); pg.keyboard.press('Escape'); pg.wait_for_selector('.fig-zoom', state='detached'); chiudi()
    # ---------- I ----------
    pg.evaluate("() => { window.__td = HTMLCanvasElement.prototype.toDataURL; window.__gc = HTMLCanvasElement.prototype.getContext; }")
    for id_, come, guasto in (('rotta', '«data:,»', "toDataURL = () => 'data:,'"), ('rotta2', 'getContext nullo', "getContext = () => null"), ('rotta3', 'toDataURL in errore', "toDataURL = () => { throw new DOMException('memoria finita'); }")):   # 24/12 (D): gli ultimi due facevano sparire anche le didascalie
        pg.evaluate(PREPARA, [id_, 'Anatomia due', righe(DUE), libro(DUE)]); pg.evaluate("() => { HTMLCanvasElement.prototype.%s; }" % guasto); apri(id_); pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 1500"))
        i = pg.evaluate("() => ({ rotte: [...document.querySelectorAll('.lz-fig img')].filter(x => !x.naturalWidth).length, dida: [...document.querySelectorAll('.lz-fig .lz-dida')].map(x => x.textContent.slice(0, 10)), tasti: document.querySelectorAll('.lz-rim').length })")
        ok(i['rotte'] == 0 and i['dida'] == ['Figura 2.1', 'Figura 2.2'] and i['tasti'] == 0, 'I memoria finita, %s: restano le didascalie, niente riquadri rotti (%s)' % (come, i)); pg.evaluate("() => { HTMLCanvasElement.prototype.toDataURL = __td; HTMLCanvasElement.prototype.getContext = __gc; }"); chiudi()
        apri(id_); ok(aspetta("[...document.querySelectorAll('.lz-fig img')].filter(x => x.naturalWidth).length === 2"), 'I %s: tornata la memoria e riaperta la lezione, le figure ci sono' % come); chiudi()
    # ---------- M ----------
    pg.evaluate(PREPARA, ['tanti', 'Economics', righe(TRENTA), libro(TRENTA)]); pg.evaluate("async () => { const l = Stato.prendi('tanti'); await Stato.salva({ ...l, pdf: [{ ...l.pdf[0], pagine: 5 }] }); }")
    t = pg.evaluate("""async pag => { const l = Stato.prendi('tanti'), D = document.createElement('dialog'), t = document.createElement('div'), f = document.createElement('div'); D.append(t, f); document.body.append(D); const giri = [];
      for (let g = 0; g < 2; g++) { await FigureLibro.metti(f, t, l, pag.map((r, k) => ({ n: k + 1, s: String(k + 1), testo: r.join('\\n') }))); const o = [];
        for (const e of f.querySelectorAll('.lz-fig')) { const i = e.querySelector('img'), c = document.createElement('canvas'); if (!i) { o.push([e.textContent, null]); continue; } c.width = i.naturalWidth; c.height = i.naturalHeight; const x = c.getContext('2d'); x.drawImage(i, 0, 0); const d = x.getImageData(0, 0, c.width, c.height).data; let m = 0; for (let k = 0; k < d.length; k += 4) if (d[k] > 170 && d[k + 1] < 90 && d[k + 2] < 90) m = Math.max(m, (k / 4) % c.width); o.push([/\\d\\.\\d/.exec(e.textContent)[0], m / c.width]); } giri.push(o); } D.remove(); return giri; }""", righe(TRENTA))
    att = ['%d.%d' % (p, k) for p in range(1, 6) for k in range(1, 7)]
    ok(all([x[0] for x in g] == att and all(x[1] for x in g) for g in t), 'M trenta figure: tutte a schermo, nell ordine del libro, anche la seconda volta (%s)' % [len(g) for g in t]); lar = [x[1] for x in t[0]]; ok([x[1] for x in t[1]] == lar and all(p <= q + .01 for p, q in zip(lar[:25], lar[1:26])), 'M ognuna mostra il suo disegno (barra rossa che cresce: %s…)' % [round(x, 2) for x in lar[:8]])
    # ---------- C ----------
    pg.evaluate(PREPARA, ['sei', 'Fisica', righe(SEI), libro(SEI)]); pg.evaluate("() => { __imm.length = 0; }"); apri('sei', '[1]'); c = pg.evaluate("() => __imm.find(x => x[0] > 0) || __imm[0]"); no = c[1].split('Altre figure che non vedi')[-1][:260] if 'Altre figure che non vedi' in c[1] else ''
    ok(c[0] == 4 and 'Figura 1.5' in no and 'Figura 1.6' in no and 'Figura 1.4' not in no, 'C sei figure: 4 immagini a Claude, la 1.5 e la 1.6 dette come non viste (%s, «%s»)' % (c[0], no[:120]))
    ok(aspetta("document.querySelectorAll('.lz-fig img').length === 6"), 'C nella lezione invece si vedono tutte e sei')
    ok(not perr, 'nessun errore di pagina %s' % perr[:2]); b.close()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(bool(err))
