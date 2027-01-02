"""N157 (2/1/2027): il secondo tocco su «Vedi il risultato» cadeva sull'avviso «Quiz salvato · Annulla» appena nato e cancellava il risultato (simulazione e quiz normale, iPad di traverso, già online).
Chi disfa qualcosa lo fa solo dal pulsante, e non nel primo secondo per un tocco nello stesso punto di prima. Servizi simulati: nessuno (banca di prova, nessuna AI); rete esterna bloccata dal comune.
- D1 doppio tocco vero a 40, 150, 300, 500, 900 ms, simulazione e quiz normale, a 1180x820: risultato e conteggi come con un tocco solo, una volta sola;
- D2 lo stesso con «Annulla» nato esattamente sotto il dito, a 360x780, testo 1 e 1,3;
- D3 «Annulla» premuto apposta disfa tutto: subito, se il dito è altrove; dopo un secondo, se è lì; da tastiera sempre; fino alla fine dell'avviso;
- D4 il corpo dell'avviso chiude e basta; «riprovare» e gli avvisi che aprono restano com'erano."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
import os; RADICE = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'dist')
err = []
def ok(c, t, x=None):
    print('  ok ' if c else ' FAIL', t, '' if c else '-> %s' % (x,), flush=True)
    if not c: err.append(t)
PREPARA = """async ([sim, s, id]) => { localStorage.setItem('imc-rami', '1'); localStorage.setItem('imc-quiz-modo', sim ? 'esame' : 'allenamento'); await Studio.pronto(); await Stato.salva({ ...imp(), scala: s }); applicaTema(); await caricaChunk('rami.js', () => typeof Rami !== 'undefined');
  const r = { id, type: 'qcreato', updatedAt: 0, titolo: 'Quiz Z', argomento: 'x', materia: 'Biologia', creato: new Date().toISOString(), domande: [0, 1].map(i => ({ id: id + '-' + i, sk: id, t: 'mcq', lv: ['Sbarramento', 'Applicativo'][i], q: 'Quale affermazione ' + i + ' è giusta?', o: ['Giusta', 'Errata B', 'Errata C', 'Errata D'], e: 'Perché.' })) };
  Stato.salva(r); await Stato.scritto();
  if (sim) await conMotoreStudio(() => ComponiQuiz.apriMisto(Stato.prendi(id).domande, {}, new Map(), { occh: 'Simulazione', titolo: 'Simulazione Z', esame: true, minuti: 12 })); else CreaQuiz.apri(Stato.prendi(id)); }"""
# ciò che il quiz lascia: simulazione, conteggi di ogni domanda, prove dello storico
LASCIA = "async id => { await Stato.scritto(); return { sim: Stato.tutti('simulazione').filter(r => !r.deleted).length, conta: Stato.tutti('statq').filter(s => !s.deleted && s.id.includes(id + '-')).map(s => s.n || 0).sort().join(), prove: Stato.tutti('quizesito').filter(r => !r.deleted && !__prima.includes(r.id)).map(r => r.id.replace(/[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}/g, '…')).join() }; }"
AVVISI = "() => [...document.querySelectorAll('#avvisi .avviso')].map(a => a.innerText)"
# conta i tocchi veri e segna l'ora dell'ultimo: l'intervallo fra i due parte da qui, non dalla risposta di Playwright
TOCCHI = "() => { window.__tocchi = 0; addEventListener('click', () => { __tocchi++; window.__ora = performance.now(); }, true); }"
# fermo = il tasto è nello stesso posto per 8 fotogrammi di fila
FERMO = "sel => new Promise(ok => { let prima = '', n = 0; const f = () => { const r = document.querySelector(sel)?.getBoundingClientRect(), q = r ? r.x + ',' + r.y : ''; n = q && q === prima ? n + 1 : 0; prima = q; n > 7 ? ok(true) : requestAnimationFrame(f); }; f(); })"
def passati(g, ms): g.wait_for_function('ms => __tocchi > 0 && performance.now() - __ora >= ms', arg=ms, polling=5)
def dopo(g, n): g.wait_for_function('n => __tocchi >= n', arg=n); g.evaluate("() => new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(ok)))")
def nuova(b, W, H, sim, s=1, id='qc-Z'):
    c = b.new_context(viewport={'width': W, 'height': H}, has_touch=True, is_mobile=True, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', bypass_csp=True); g = c.new_page(); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar')
    g.evaluate(PREPARA, [sim, s, id]); g.wait_for_selector('.qz-domanda')
    for i in range(2):
        g.wait_for_function("i => document.querySelectorAll('.qz-opz-b').length === 4 && !document.querySelector('.qz-opz-b[aria-pressed=true], .qz-opz-b.scelta')", arg=i); g.evaluate(FERMO, '.qz-opz-b')
        if not sim: g.locator('[data-cert="3"]').tap()
        g.locator('.qz-opz-b', has_text='Giusta' if not i else 'Errata').first.tap(); g.wait_for_function("() => { const a = document.querySelector('[data-az=avanti]'); return a && !a.disabled; }"); g.evaluate(FERMO, '[data-az=avanti]')
        if not i: g.locator('[data-az=avanti]').tap()
    g.evaluate("() => { document.querySelectorAll('#avvisi .avviso').forEach(a => a.remove()); window.__prima = Stato.tutti('quizesito').filter(r => !r.deleted).map(r => r.id); }"); g.locator('[data-az=avanti]').scroll_into_view_if_needed(); g.evaluate(FERMO, '[data-az=avanti]'); g.evaluate(TOCCHI); return g
def centro(g, sel):
    r = g.locator(sel).bounding_box(); return r['x'] + r['width'] / 2, r['y'] + r['height'] / 2
def nato_o_annullato(g): g.wait_for_function("() => Stato.tutti('statq').some(s => !s.deleted) || document.querySelector('#avvisi .avviso')")
def nato(g): g.wait_for_function("() => [...document.querySelectorAll('#avvisi .avviso-azione')].some(a => a.textContent === 'Annulla')", timeout=6000)
# mette «Annulla» con il centro in (x, y) appena nasce: il caso peggiore, che a 360 px succede per certi scorrimenti (misurato: fino a 97x47 px in comune)
SOTTO = """([x, y]) => { const segui = () => { const a = document.querySelector('#avvisi .avviso-azione'), z = document.getElementById('avvisi'); if (a) { a.closest('.avviso').style.animation = 'none'; z.style.transition = 'none'; const r = a.getBoundingClientRect(), [p, q] = z.__t || [0, 0]; z.__t = [p + x - r.left - r.width / 2, q + y - r.top - r.height / 2]; z.style.translate = z.__t.map(v => v + 'px').join(' '); } requestAnimationFrame(segui); }; segui(); }"""
CHI = "([x, y]) => (document.elementFromPoint(x, y)?.closest('.avviso-azione, .avviso')?.className || 'altro')"

def d1(b):
    for sim in (True, False):
        nome = 'simulazione' if sim else 'quiz normale'; g = nuova(b, 1180, 820, sim); g.touchscreen.tap(*centro(g, '[data-az=avanti]')); nato(g); base = g.evaluate(LASCIA, 'qc-Z'); g.context.close(); ok(base['conta'] == '1,1' and base['sim'] == int(sim) and base['prove'], 'D1 premessa, %s con un tocco solo: salvata e contata' % nome, base)
        for ms in (40, 150, 300, 500, 900):
            g = nuova(b, 1180, 820, sim); x, y = centro(g, '[data-az=avanti]'); r = g.locator('[data-az=avanti]').bounding_box()
            # l'estremità destra del tasto, quella sopra cui nasce l'avviso
            x = r['x'] + r['width'] - 12; g.touchscreen.tap(x, y); passati(g, ms); g.touchscreen.tap(x, y); dopo(g, 2); nato_o_annullato(g); v = g.evaluate(LASCIA, 'qc-Z'); ok(v == base and 'Annullato' not in ' '.join(g.evaluate(AVVISI)), 'D1 %s, doppio tocco a %d ms: come con un tocco solo' % (nome, ms), [v, g.evaluate(AVVISI)]); g.context.close()
def d2(b):
    for s in (1, 1.3):
        for sim in (True, False):
            for ms in (150, 500, 900):
                g = nuova(b, 360, 780, sim, s); p = centro(g, '[data-az=avanti]'); g.evaluate(SOTTO, p); g.touchscreen.tap(*p); passati(g, ms); chi = g.evaluate(CHI, p); g.touchscreen.tap(*p); dopo(g, 2); v = g.evaluate(LASCIA, 'qc-Z')
                ok('azione' in chi and v['conta'] == '1,1' and v['sim'] == int(sim) and g.locator('#avvisi .avviso-azione').count() == 1, 'D2 testo %s, %s, «Annulla» nato sotto il dito, doppio tocco a %d ms: non annulla, e l’avviso resta' % (s, 'simulazione' if sim else 'quiz normale', ms), [chi, v, g.evaluate(AVVISI)]); g.context.close()
def d3(b):
    for sim in (True, False):
        nome = 'simulazione' if sim else 'quiz normale'
        for come in ('subito, col dito altrove', 'dopo un secondo, sotto il dito', 'da tastiera, subito', 'alla fine (7 s)'):
            g = nuova(b, 360, 780, sim); p = centro(g, '[data-az=avanti]')
            if 'sotto' in come or 'tastiera' in come: g.evaluate(SOTTO, p)
            g.touchscreen.tap(*p); nato(g)
            if 'tastiera' in come: g.evaluate("() => document.querySelector('#avvisi .avviso-azione').focus()"); g.keyboard.press('Enter')
            else: passati(g, {'s': 0, 'd': 1200, 'a': 7000}[come[0]]); g.touchscreen.tap(*(p if 'sotto' in come else centro(g, '#avvisi .avviso-azione')))
            dopo(g, 2); v = g.evaluate(LASCIA, 'qc-Z'); ok(v['sim'] == 0 and v['conta'].replace('0', '').strip(',') == '' and not v['prove'] and 'Annullato' in ' '.join(g.evaluate(AVVISI)), 'D3 %s, «Annulla» %s: tutto tolto' % (nome, come), [v, g.evaluate(AVVISI)]); g.context.close()
def d4(b):
    g = nuova(b, 360, 780, True); g.evaluate("() => { window.__n = []; const c = (t, f) => { avviso(t, 8000, () => __n.push(f)); const a = [...document.querySelectorAll('#avvisi .avviso')].pop(); a.click(); return !a.isConnected; }; __n.push(c('Uno · tocca per annullare', 'annulla'), c('Due · tocca per riprovare', 'riprova'), c('Tre', 'apre')); }")
    ok(g.evaluate('() => __n.join()') == 'riprova,apre,true,true,true', 'D4 il corpo: «annullare» chiude e basta, «riprovare» riprova, gli altri aprono', g.evaluate('() => __n')); g.context.close()

if __name__ == '__main__':
    srv, BASE = servi(RADICE)
    with sync_playwright() as p:
        b = p.chromium.launch()
        for n in sys.argv[1:] or ['d1', 'd2', 'd3', 'd4']:
            try: globals()[n](b)
            except Exception as e: ok(False, n + ' interrotta', str(e)[:500])
        b.close()
    srv.shutdown(); print('TUTTO OK · N157 annulla_doppio' if not err else 'FALLITI %d: %s' % (len(err), err)); raise SystemExit(1 if err else 0)
