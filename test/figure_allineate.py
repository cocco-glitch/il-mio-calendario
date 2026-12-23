"""153-bis (17/12/2026), allineamento della 153 approvato dall'utente (1, 2 e 3): gli altri strumenti che mostrano o mandano le figure
del libro usano il rilevamento e il visore della lezione (FigureLibro, chunk figure-libro.js). Niente doppioni.
A (1) immagini del quiz: il tocco apre il visore unico (.fig-zoom: +/−, due dita, Esc chiude solo la figura), non più .qz-zoom.
B (2) foto nei quiz: se la frase citata è la didascalia, la foto è la figura trovata sulla pagina (nella sua forma, nitida, senza
  righe evidenziate); il tocco la apre grande; dentro, «Apri nel libro» porta il libro alla pagina (pannello «Libro» o lettore).
C (3) Wind nel lettore (artefatto): sulla pagina con didascalie riceve le figure ritagliate con la nota che le elenca, non la pagina
  intera; IT (p. 1, due figure) e EN (p. 2, una figura).
Servizi simulati: banca del quiz finta (Banca.scheda), `sample` del visore (window.claude), PDF a due colonne nella cache locale.
Chromium 360 px: PWA su dist/ (A, B) e artefatto su dist-artefatto/ (C)."""
import os, re, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA, ruolo_url, attesa
from pdf_due_colonne import pdf

RAD = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if not os.environ.get('IMC_NO_BUILD'): subprocess.run(['node', 'build.mjs'], cwd=RAD, check=True, capture_output=True)
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist'))
srv2, base2 = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

LIBRO = """async pa => { await caricaFontiStudio(); await PdfCache.conserva('locale-fa', new Uint8Array(pa), 'v1');
  await Stato.salva({ id: 'fa-lib', type: 'libro', updatedAt: 0, nome: 'Biologia e mercati', materia: 'Biologia', fonte: 'auto',
    mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 2, stampDa: 310 }] }, pdf: [{ nome: 'due-colonne.pdf', id: 'locale-fa', versione: 'v1', pagine: 2 }] }); }"""
SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 120" width="200" height="120"><rect x="10" y="10" width="80" height="60" fill="#c33"/>'
       '<circle cx="140" cy="60" r="40" fill="#36c"/><text x="20" y="110" font-size="12">Schema</text></svg>')
def dom(id_, cit=None, img=False):
    d = {'id': id_, 'sk': 'C-3.1.1-1', 't': 'mcq', 'lv': 'Sbarramento', 'q': 'Che cosa mostra la figura del ciclo vitale?', 'o': ['Giusta', 'B', 'C', 'D', 'E'],
         'e': 'Perche si.', 'sourceRef': {'libro': 'x', 'file': 'due-colonne.pdf', 'pagina': '310'}}
    if cit: d['cit'] = [{'t': cit, 'f': 'p. 310'}]
    if img: d['img'] = [{'i': 'g1', 'cap': 'Schema del ciclo cellulare'}]
    return d
APRI = """async ([d, imm]) => { window.apriScheda = () => {}; localStorage.setItem('imc-quiz-modo', 'neuro');
  document.querySelectorAll('.foglio-sfondo, .aiuto').forEach(x => x.remove());
  Banca.scheda = async () => ({ domande: [d], immagini: imm, fonte: 'banca', focus: '' });
  const t = trovaScheda('C-3.1.1-1'); await QuizApp.apri(t.pk, t.m, t.micro, t.s); }"""
SCALA = "sel => { const m = getComputedStyle(document.querySelector(sel)).transform; return m === 'none' ? 1 : new DOMMatrix(m).a; }"
FERMO = "() => !document.getAnimations().some(a => a.playState === 'running' && a.effect.getTiming().iterations !== Infinity)"

with sync_playwright() as pw:
    br = pw.chromium.launch()
    # ---------- PWA: A e B ----------
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, has_touch=True, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    def quiz(d, imm):
        pg.goto(ruolo_url(base + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        pg.wait_for_function("() => typeof trovaScheda === 'function' && !!trovaScheda('C-3.1.1-1')", timeout=15000)
        pg.evaluate(LIBRO, pdf()); pg.evaluate(APRI, [d, imm]); pg.wait_for_selector('.qz-opz-b', timeout=8000)

    # A. immagine del quiz → visore unico
    quiz(dom('fa1', img=True), {'g1': SVG})
    pg.wait_for_selector('[data-zoom]'); pg.click('[data-zoom]')
    try: pg.wait_for_selector('.fig-zoom svg', timeout=5000); z = True
    except Exception: z = False
    ok(z and not pg.locator('.qz-zoom').count(), 'A il tocco sull\'immagine del quiz apre il visore unico delle figure, non il vecchio .qz-zoom')
    if z:
        ok('Schema del ciclo cellulare' in pg.inner_text('.fig-zoom-dida') and not pg.get_by_role('button', name='Apri nel libro').count(),
           'A didascalia del quiz sotto, nessun «Apri nel libro» (l\'immagine non è di un libro)')
        pg.wait_for_function(FERMO)
        w = pg.evaluate("() => document.querySelector('.fig-zoom-tela > svg').getBoundingClientRect().width")
        ok(300 <= w <= 360, 'A l\'immagine occupa la larghezza dello schermo a 360 px, senza uscirne (%d px)' % w)
        pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'figure-quiz-zoom-360.png'))
        s0 = pg.evaluate(SCALA, '.fig-zoom-tela > svg'); pg.get_by_role('button', name='Ingrandisci', exact=True).click(); s1 = pg.evaluate(SCALA, '.fig-zoom-tela > svg')
        ok(s1 > s0 * 1.3, 'A + ingrandisce l\'immagine del quiz (%.2f → %.2f)' % (s0, s1))
        pg.keyboard.press('Escape')
        attesa(lambda: pg.wait_for_selector('.fig-zoom', state='detached', timeout=3000))
        ok(not pg.locator('.fig-zoom').count() and pg.locator('.qz-opz-b').count() > 0, 'A Esc chiude solo la figura, il quiz resta')
        # A bis (23/12, voce 2 dei rimandi): il volo parte dall'immagine del quiz e ci rientra; ruotato mentre è aperta sta nello schermo e rientra dove l'immagine è adesso; «riduci movimento»: niente volo
        pg.evaluate("() => { window.__voli = []; const an = Element.prototype.animate; Element.prototype.animate = function (k, o) { if (this.className === 'fig-zoom-tela') { const t = this.getBoundingClientRect(); __voli.push({ k: k.map(x => x.transform), ms: o.duration, l: t.left, t: t.top, w: t.width }); } return an.call(this, k, o); }; }")
        QUI_IMG = "() => { const r = document.querySelector('[data-zoom] svg').getBoundingClientRect(); return [r.left, r.top, r.width]; }"
        def arriva(v, i, r): dx, dy, k = map(float, re.match(r'translate\((.*?)px, ?(.*?)px\) scale\((.*?)\)', v['k'][i]).groups()); return abs(v['l'] + dx - r[0]) < 1.5 and abs(v['t'] + dy - r[1]) < 1.5 and abs(v['w'] * k - r[2]) < 1.5
        r0 = pg.evaluate(QUI_IMG); pg.click('[data-zoom]'); pg.wait_for_function("() => __voli.length === 1"); pg.wait_for_function(FERMO)
        pg.set_viewport_size({'width': 780, 'height': 360}); pg.wait_for_function("() => innerWidth === 780 && document.querySelector('.fig-zoom').offsetWidth === 780")
        d = pg.evaluate("() => { const r = document.querySelector('.fig-zoom-tela > svg').getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map(Math.round); }")
        ok(d[0] >= 0 and d[1] >= 0 and d[2] <= 780 and d[3] <= 360 and d[3] - d[1] >= 100, 'A bis ruotato: l\'immagine del quiz sta tutta nello schermo 780×360 (%s)' % d)
        r1 = pg.evaluate(QUI_IMG); visibile = r1[1] < 360 and pg.evaluate("() => document.querySelector('[data-zoom] svg').getBoundingClientRect().bottom > 0")
        pg.keyboard.press('Escape'); pg.wait_for_selector('.fig-zoom', state='detached', timeout=3000); v = pg.evaluate("() => __voli")
        ok(arriva(v[0], 0, r0) and (len(v) == 2 and arriva(v[1], 1, r1) if visibile else len(v) == 1), 'A bis parte dall\'immagine e, ruotato, rientra dove l\'immagine è adesso (%s, visibile %s)' % (v, visibile))
        pg.set_viewport_size({'width': 360, 'height': 780}); pg.emulate_media(reduced_motion='reduce'); pg.evaluate("() => { __voli.length = 0; }")
        pg.click('[data-zoom]'); pg.wait_for_selector('.fig-zoom svg'); pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))"); pg.keyboard.press('Escape'); pg.wait_for_selector('.fig-zoom', state='detached', timeout=3000)
        ok(pg.evaluate("() => __voli.length") == 0 and pg.locator('.qz-opz-b').count() > 0, 'A bis «riduci movimento»: si apre e si chiude senza volo'); pg.emulate_media(reduced_motion='no-preference')

    # B. foto nei quiz: la citazione è la didascalia → la figura trovata
    quiz(dom('fa2', cit='FIGURA 7.34 Il ciclo vitale di un organismo diploide con la meiosi.'), {})
    if pg.locator('[data-cert="2"]').count(): pg.click('[data-cert="2"]')
    pg.evaluate("() => [...document.querySelectorAll('.qz-opz-b')].find(b => b.textContent.includes('Giusta')).click()")
    if pg.locator('button', has_text='Salva risposta').count(): pg.locator('button', has_text='Salva risposta').first.click()
    try: pg.wait_for_selector('.qz-pag img', timeout=10000); c = True
    except Exception: c = False
    ok(c, 'B dopo la risposta la foto della figura citata')
    if c:
        pg.wait_for_function("() => document.querySelector('.qz-pag img').naturalWidth > 0")
        f = pg.evaluate("() => { const i = document.querySelector('.qz-pag img'); return { w: i.naturalWidth, h: i.naturalHeight, cap: document.querySelector('.qz-pag figcaption').textContent, ev: document.querySelectorAll('.qz-pag-ev').length }; }")
        ok(f['w'] >= 500 and .5 <= f['w'] / f['h'] <= .65 and not f['ev'], 'B la foto è la figura 7.34 ritagliata (forma 0,57), nitida, senza righe evidenziate (%s)' % f)
        ok('FIGURA 7.34' in f['cap'] and 'tocca per vederla grande' in f['cap'], 'B didascalia e invito a vederla grande (%r)' % f['cap'])
        pg.evaluate("() => document.querySelector('.qz-pag').scrollIntoView({ block: 'center' })")
        pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'figure-quiz-foto-360.png'))
        pg.click('.qz-pag-b')
        try: pg.wait_for_selector('.fig-zoom img', timeout=5000); z = True
        except Exception: z = False
        ok(z and 'p. 310' in pg.inner_text('.fig-zoom') and not pg.locator('.qz-libro canvas').count(), 'B il tocco apre la figura grande nel visore, con la pagina (nessun libro aperto ancora)')
        if z:
            pg.get_by_role('button', name='Apri nel libro').click()
            try: pg.wait_for_function("() => !!document.querySelector('.qz-libro canvas, .pdf-num')", timeout=10000); ap = True
            except Exception: ap = False
            ok(ap and not pg.locator('.fig-zoom').count(), 'B «Apri nel libro» porta il libro alla pagina (pannello «Libro» o lettore)')
    ok(not perr, 'A-B nessun errore JS (%s)' % perr[:2])
    ctx.close()

    # ---------- artefatto: C ----------
    SAMPLE = """window.__wind = []; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
      const p = turni.map(t => t.content).join('\\n'); const img = (o.images || []).map(b => [b.type, b.size]);
      if (p.includes('RICHIESTA:')) { window.__wind.push({ p, img }); return { text: JSON.stringify({ risposta: 'La figura mostra il ciclo.', azioni: [] }), modelTierApplied: o.modelTier }; }
      return { text: '{}', modelTierApplied: o.modelTier }; } };"""
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base2 + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("localStorage.setItem('imc-mascotte', '1')"); pg.reload(); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate(LIBRO, pdf())
    pg.evaluate("async () => { await caricaChunk('lettore.js', () => typeof Lettore !== 'undefined'); const l = Stato.prendi('fa-lib'); Lettore.apri(l, l.pdf[0], 1); }")
    pg.wait_for_function("() => /^1 \\/ 2/.test((document.querySelector('.pdf-num') || {}).textContent || '')", timeout=15000)
    def chiedi_wind(testo, n):
        pg.locator('dialog.visore .masc-tasto').click(); pg.wait_for_selector('.masc-chat')
        pg.get_by_label('Messaggio per la mascotte').fill(testo); pg.keyboard.press('Enter')
        pg.wait_for_function("n => window.__wind.length >= n", arg=n, timeout=15000)
        pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.masc-chat')")
        return pg.evaluate("window.__wind[window.__wind.length - 1]")
    w1 = chiedi_wind('cosa mostrano le figure?', 1)
    ok(len(w1['img']) == 2 and all(t == 'image/jpeg' for t, s in w1['img']), 'C IT: Wind riceve le 2 figure ritagliate della pagina, non la pagina intera (%s)' % w1['img'])
    ok('figure ritagliate' in w1['p'] and 'FIGURA 7.34' in w1['p'] and 'FIGURA 7.35' in w1['p'] and 'questa pagina, con la figura' not in w1['p'],
       'C IT: il messaggio elenca le figure allegate col loro numero')
    pg.locator('button[aria-label="Pagina successiva"]').click(); pg.wait_for_function("() => Lettore.ora().pagina() === 2")
    w2 = chiedi_wind('what does the figure show?', 2)
    ok(len(w2['img']) == 1 and 'Figure 3.2' in w2['p'] and 'figure ritagliate' in w2['p'], 'C EN: Wind riceve la figura 3.2 ritagliata (%s)' % w2['img'])
    ok(not perr, 'C nessun errore JS (%s)' % perr[:2])
    br.close()
srv.shutdown(); srv2.shutdown()
print('FALLITI: ' + str(len(err)) if err else 'TUTTO OK'); import sys; sys.exit(1 if err else 0)
