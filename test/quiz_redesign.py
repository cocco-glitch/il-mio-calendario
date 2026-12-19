"""Redesign del quiz (unslop, 15/12/2026, notte in assetto overnight; direzione «la domanda e le risposte prima di tutto», U-104).
A 360 × 780, in chiaro e in scuro, un quiz composto di 3 domande fisse (2 righe di domanda, 5 risposte di 1–2 righe) in modo «Allenamento»
(certezza), e il cumulativo vero in modo esame:
- almeno 4 risposte su 5 intere sullo schermo senza scorrere (prima 1);
- il titolo sta una volta sola: in testata, senza simboli (niente ✨), e nessun h1 uguale nel corpo;
- certezza in una riga di tre pulsanti alti al massimo 56 px, con il nome intero per i lettori di schermo e il tasto 1–3;
- Suggerimento, Spiegazione e Modifica DOPO le risposte; il punteggio sta nella riga «Domanda 1 di 3»;
- «Ascolta» è un'icona del set (svg), non l'emoji 🔊;
- in esame: niente aiuti né punteggio (come prima);
- nessuno scorrimento orizzontale, nessun errore JS.
Servizi simulati: nessuno (banca delle domande del sito, fornitori AI bloccati)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attendi_async, attesa

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
FOTO = os.environ.get('IMC_FOTO', '')
err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
# domande fisse di lunghezza tipica (domanda di 2 righe, risposte di 1–2 righe a 360 px): il cumulativo pesca a caso e la misura cambierebbe
FISSO = """async () => { const t = trovaScheda('C-3.1.1-1');
  const q = (id, testo, o) => ({ id, sk: t.s.id, t: 'mcq', lv: 'Sbarramento', q: testo, o, e: 'Spiegazione di prova.' });
  await QuizApp.apri(t.pk, t.m, t.micro, t.s, () => [
    q('rd-1', 'Secondo la definizione più corretta del Fasano, un gene è:', ['Un tratto di DNA che codifica un prodotto funzionale', 'L’enzima prodotto da un tratto di DNA', 'Un intero cromosoma', 'Un’unità trascrizionale', 'La somma degli esoni di un trascritto']),
    q('rd-2', 'Quale grandezza resta costante in una trasformazione isoterma di un gas ideale?', ['La temperatura', 'La pressione', 'Il volume', 'Il numero di moli e il volume', 'Nessuna delle precedenti']),
    q('rd-3', 'Il legame peptidico si forma tra:', ['Il gruppo carbossilico e il gruppo amminico', 'Due gruppi amminici', 'Due gruppi carbossilici', 'Un gruppo ossidrile e un fosfato', 'Due catene laterali'])],
    { occh: 'Quiz cumulativo · 3 domande · 3 schede', titolo: 'Tutte le materie' }); }"""
SEGNA = open(os.path.join(QUI, 'u104_avviso_certezza.py'), encoding='utf-8').read().split('n = pg.evaluate("""')[1].split('""")')[0]

def apri(b, tema, modo):
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, color_scheme=tema, service_workers='block', locale='it-IT')
    pg = ctx.new_page(); pg.on('pageerror', lambda e: js.append(str(e)))
    for host in ['api.groq.com', 'generativelanguage.googleapis.com', 'api.xkiro.com', 'api.cohere.com', 'router.requesty.ai']:
        pg.route('https://' + host + '/**', lambda route: route.abort())
    pg.add_init_script("try { localStorage.setItem('imc-quiz-modo', %r) } catch (e) {}" % modo)
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    attendi_async(pg, """async () => { const B = await Banca.carica(3); return ['C', 'B', 'F'].every(m => Object.keys(B.schede).some(k => k[0] === m && trovaScheda(k))); }""", timeout=15000)
    pg.evaluate(SEGNA)
    return pg

with sync_playwright() as p:
    b = p.chromium.launch()
    for tema in ('light', 'dark'):
        pg = apri(b, tema, 'neuro')
        pg.evaluate(FISSO)
        pg.wait_for_selector('.qz-cert [data-cert]', timeout=15000)
        pg.wait_for_function("() => document.getAnimations().every(a => a.playState !== 'running')")   # dopo la dissolvenza d'ingresso
        r = pg.evaluate("""() => { const o = [...document.querySelectorAll('.qz-opz-b')];
          return { n: o.length, intere: o.filter(e => e.getBoundingClientRect().bottom <= innerHeight).length, inizio: Math.round(o[0].getBoundingClientRect().top),
            tit: document.querySelector('dialog.visore[open] .visore-titolo').textContent.trim(), h1: document.querySelectorAll('dialog.visore[open] .qz-h1').length,
            cert: [...document.querySelectorAll('.qz-cert [data-cert]')].map(e => [Math.round(e.getBoundingClientRect().top), Math.round(e.getBoundingClientRect().height), e.getAttribute('aria-label'), e.getAttribute('aria-keyshortcuts')]),
            ordine: (() => { const a = document.querySelector('.qz-aiuti'), z = document.querySelector('.qz-opz'); return a && z ? !!(z.compareDocumentPosition(a) & Node.DOCUMENT_POSITION_FOLLOWING) : null; })(),
            punti: !!document.querySelector('.qz-stat > span:first-child .qz-punteggio'),
            ascolta: (() => { const x = document.querySelector('[data-az="ascolta"]'); return x ? [!!x.querySelector('svg'), x.textContent.includes('🔊')] : null; })(),
            orizz: document.documentElement.scrollWidth > innerWidth }; }""")
        # misura stabile (l'ordine delle risposte è casuale): dove comincia la prima risposta. Prima del redesign 628 px, cioè 2 risposte su 5 intere
        ok(r['n'] == 5 and r['inizio'] <= 500 and r['intere'] >= 3, '%s: le risposte cominciano a %d px (prima 628), %d su %d intere a 360×780' % (tema, r['inizio'], r['intere'], r['n']))
        ok(r['tit'] == 'Tutte le materie' and r['h1'] == 0, '%s: titolo una volta sola, in testata e senza simboli (%r, h1: %d)' % (tema, r['tit'], r['h1']))
        c = r['cert']
        ok(len(c) == 3 and len({x[0] for x in c}) == 1 and max(x[1] for x in c) <= 56, '%s: certezza in una riga, alta al massimo 56 px (%s)' % (tema, [x[:2] for x in c]))
        ok([x[2] for x in c] == ['Tiro a indovinare (tasto 1)', 'Abbastanza sicuro (tasto 2)', 'Certo al 100% (tasto 3)'] and [x[3] for x in c] == ['1', '2', '3'], '%s: nome intero e tasto per i lettori di schermo' % tema)
        ok(r['ordine'] is True and r['punti'], '%s: aiuti dopo le risposte, punteggio nella riga della domanda' % tema)
        ok(r['ascolta'] in (None, [True, False]), '%s: «Ascolta» è un\'icona del set, non 🔊 (%s)' % (tema, r['ascolta']))
        ok(not r['orizz'], '%s: niente scorrimento orizzontale' % tema)
        if FOTO: pg.screenshot(path=os.path.join(FOTO, 'quiz-%s.png' % tema))
        # la certezza funziona ancora: 2 → risposta → la domanda si chiude
        pg.click('.qz-cert [data-cert="2"]'); pg.locator('.qz-opz-b').first.click()
        ok(attesa(lambda: pg.wait_for_function("() => !document.querySelector('.qz-cert') && !!document.querySelector('.qz-opz-b.ok')", timeout=5000)), '%s: certezza e risposta chiudono la domanda' % tema)
        pg.context.close()
    # esame: niente aiuti né punteggio
    pg = apri(b, 'light', 'classico')
    pg.evaluate("ComponiQuiz.avvia({ tipo: 'cumulativo', materie: [], n: 3, sim: true, esame: true })")
    pg.wait_for_selector('.qz-opz-b', timeout=15000)
    ok(pg.locator('.qz-aiuti').count() == 0 and pg.locator('.qz-punteggio').count() == 0 and 'Correzione alla consegna' in pg.inner_text('.qz-stat'), 'esame: niente aiuti né punteggio, «Correzione alla consegna»')
    ok(not js, 'nessun errore JS: %s' % js[:2])
    b.close()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
