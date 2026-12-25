"""25/12/2026 (soglia L3 di D): la voce legge la lezione e intanto arriva qualcosa da un altro dispositivo. La voce segue ciò che è sullo schermo: non si interrompe, non salta e non ripete
frasi, e l'evidenziatore sta sulla frase che si sente. Ciò che è arrivato entra al primo ridisegno («Avanti», «Indietro», livello). Prima, rispondendo a una domanda, la voce ripartiva
dalla frase nuova con quella vecchia sullo schermo, o leggeva una rispiegazione che sullo schermo non c'era.
- C correzione al paragrafo che si sente; R rispiegazione scritta altrove; V variante aggiunta altrove prima della domanda a cui si risponde;
- P «Pausa» e «Riprendi»: la frase detta è quella a schermo; N «Avanti» e «Indietro»: a schermo c'è la correzione, «Riascolta» la legge.
Simulati: la voce del sistema (una frase finisce solo quando lo dice il test) e l'arrivo dei dati (Stato.unisci, come la sincronizzazione). Risposte, pausa e avanti sono i pulsanti veri. 360 px, IT e EN, due materie.
Uso: python3 test/lezione_voce_arrivo.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, MASCOTTE_SPENTA
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:300]))
    if not c: err.append(m)
VOCE = """(() => { window.__d = []; let coda = []; class U { constructor(t) { this.text = t; } }
  const s = { get speaking() { return coda.length > 0; }, speak(u) { __d.push(u.text); coda.push(u); }, pause() {}, resume() {}, addEventListener() {}, removeEventListener() {},
    cancel() { const c = coda; coda = []; c.forEach(u => u.onerror && u.onerror({ error: 'interrupted' })); }, getVoices() { return ['it-IT', 'en-US'].map(lang => ({ lang, localService: true, name: lang, voiceURI: lang })); } };
  window.__fine = () => { const u = coda.shift(); u && u.onend && u.onend({}); };
  Object.defineProperty(window, 'speechSynthesis', { value: s, configurable: true }); window.SpeechSynthesisUtterance = U; })()"""
C = {'it': ('Anatomia', ['Il plesso nasce dal collo.', 'I tronchi sono quattro.', 'I fasci sono tre.'], 'I tronchi sono tre.', 'Da dove nasce il plesso?'),
     'en': ('Statistics', ['A sample is drawn from a population.', 'The mean of the samples is skewed.', 'The error shrinks with size.'], 'The mean of the samples is normal.', 'What is a sample?')}
def lez(c):
    q = lambda t: dict(q=t, opts=['uno', 'due', 'tre', 'quattro'], giusta='uno', esiti=[], spieg='Spiega.')
    s = [dict(concetto=x, pagine=[i + 1], testo='\n\n'.join(c[1]) if not i else c[1][0], livello='media', domande=[q(c[3] + str(k)) for k in (1, 2)], vista=0) for i, x in enumerate(['Primo', 'Secondo'])]
    return dict(id='lz-x', type='lezione', v=1, updatedAt=0, fileId='lib-x', pagine=[1, 2], titolo='T', materia=c[0], livello='media', schermate=s, pos=0)
ARRIVA = """async ([caso, da, a]) => { const l = JSON.parse(JSON.stringify(Stato.prendi('lz-x'))), s = l.schermate[0], d = s.domande; l.updatedAt += 9;
  if (caso === 'R') { d[1].scelta = 'due'; d[1].esiti = [0]; d[1].ripara = 'Rispiegazione scritta altrove.'; }
  if (caso === 'V') d.unshift({ ...d[0], q: 'Variante?', variante: 1 });
  if (caso === 'C') { s.testo = s.testo.replace(da, a); s.corr = [{ t: Date.now(), p: 1, da, a }]; }
  Stato.unisci([l], 'unisci', true); await Stato.scritto(); }"""
ORA = "() => (document.querySelector('.lz-testo p.ora') || {}).textContent"
with sync_playwright() as p:
    b = p.chromium.launch()
    for lin, c in C.items():
        for caso in 'CRV':
            k = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block'); k.add_init_script(MASCOTTE_SPENTA); k.add_init_script(VOCE); g = k.new_page()
            g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.goto(ruolo_url(BASE + 'index.html', 'owner')); g.wait_for_selector('.tabbar')
            g.evaluate("""async ([l, m]) => { localStorage.setItem('imc-ascolta', '1'); await Stato.salva({ id: 'lib-x', type: 'libro', updatedAt: 0, nome: 'L', materia: m, fonte: 'auto', mappa: null, pdf: [{ nome: 'x.pdf', id: 'locale-x', versione: 'v', pagine: 3 }] });
              await Stato.salva(l); await Stato.scritto(); await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'); await Lezione.apri('lib-x', [1, 2], { id: 'lz-x' }); }""", [lez(c), c[0]])
            sente = lambda t: g.wait_for_function("t => __d[__d.length - 1] === t", arg=t, timeout=8000); fine = lambda: g.evaluate("() => __fine()"); detto = lambda: g.evaluate("() => __d.slice(1)")
            tasto = lambda az: g.locator('.lz-voce [data-az="%s"]' % az).click()
            g.wait_for_function("() => __d.length === 1"); fine(); sente(c[1][0]); fine(); sente(c[1][1])
            g.evaluate(ARRIVA, [caso, c[1][1], c[2]]); g.locator('.visore .lz-q', has_text=c[3] + '1').locator('.qz-opz-b', has_text='uno').click(); g.wait_for_selector('.visore .qz-verdetto')
            r = [detto(), g.evaluate(ORA)]; ok(r == [c[1][:2], c[1][1]], '%s %s: risposta data, la voce continua la sua frase' % (caso, lin), r)
            r = g.evaluate("() => { const s = Stato.prendi('lz-x').schermate[0]; return [s.testo.split('\\n\\n')[1], s.domande.map(d => [d.q.slice(-1), (d.esiti || []).join(), !!d.ripara])]; }")
            att = [c[2] if caso == 'C' else c[1][1], [['1', '1', False], ['2', '0' if caso == 'R' else '', caso == 'R']]]; att[1][:0] = [['?', '', False]] if caso == 'V' else []; ok(r == att, '%s %s: salvate la risposta di qui e la cosa arrivata' % (caso, lin), r)
            fine(); g.wait_for_function("n => __d.length > n", arg=3); r = [detto(), g.evaluate(ORA)]; ok(r == [c[1], c[1][2]], '%s %s: poi la frase dopo, niente saltato o ripetuto, evidenziata quella che si sente' % (caso, lin), r)
            tasto('indietro'); g.wait_for_function("n => __d.length > n", arg=4); r = [detto()[-1], g.evaluate(ORA)]; ok(r == [c[1][1]] * 2, '%s %s: un paragrafo indietro: si sente quello a schermo' % (caso, lin), r)
            tasto('pausa'); tasto('pausa'); g.wait_for_function("n => __d.length > n", arg=5); r = [detto()[-1], g.evaluate(ORA)]; ok(r == [c[1][1]] * 2, 'P%s %s: dopo la pausa si sente quello a schermo' % (caso, lin), r)
            if caso == 'C':
                g.locator('.visore button', has_text='Avanti').first.click(); g.locator('.lz-pos', has_text='Secondo').wait_for(); g.locator('.visore button', has_text='Indietro').first.click(); g.locator('.lz-pos', has_text='Primo').wait_for()
                sente(c[2]); r = [g.locator('.visore .lz-testo').first.inner_text(), g.evaluate(ORA)]; ok(c[2] in r[0] and c[1][1] not in r[0] and r[1] == c[2], 'N %s: tornati qui, a schermo e a voce c’è la correzione, dal paragrafo di prima' % lin, r)
            k.close()
    b.close()
srv.shutdown(); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); raise SystemExit(1 if err else 0)
