"""N59 (27/12/2026, soglia di D): un quiz chiuso a metà non perde niente, a spento e ad acceso. F14: 10 chiusure (dopo 0, 1, 2, 3 e 4 risposte su 5; col pulsante e ricaricando la pagina),
rientro sulla domanda giusta, risultato su 5, una sola fine; esiti e ripassi uguali nei due layout. Domande inventate."""
import sys
from playwright.sync_api import sync_playwright
from comune import attendi_async, attesa, servi
from comune_finequiz import QUIZ, DATI, apri, rispondi, via_avvisi
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
APERTI = "() => Stato.tutti('quizsessione').filter(s => !s.stato?.finito).map(s => s.id)"
conta = lambda g: ' '.join(g.inner_text('.qz-stat').split())
def una(g):   # una risposta giusta, e avanti
    q = g.inner_text('.qz-domanda'); g.click('[data-cert="3"]'); g.locator('.qz-opz [data-k]', has_text='La combustione' if 'chimica' in q else '18' if 'atomi' in q else 'La temperatura').click(); via_avvisi(g); g.click('[data-az=avanti]')
with sync_playwright() as p:
    b = p.chromium.launch(); due = {}
    for acceso in (False, True):
        buoni, note, foto = 0, [], []; g = apri(b, BASE, ok, acceso=acceso); g.evaluate("() => Stato.salva({ ...imp(), aiutiVisti: ['quizstrumenti'] }, true)")
        for ricarica in (False, True):
            for k in range(5):
                g.evaluate(QUIZ, [5, 'neuro', False]); g.wait_for_selector('.qz-domanda')
                for _ in range(k): una(g)
                q, c = g.inner_text('.qz-domanda'), conta(g); g.evaluate('() => Stato.scritto()')
                if ricarica: g.reload(); g.wait_for_selector('.tabbar'); attendi_async(g, "async () => { const B = await Banca.carica(3); return Object.keys(B.schede).some(k => k[0] === 'C' && trovaScheda(k)); }", timeout=15000)
                else: via_avvisi(g); g.click('.visore-testa > .btn-testo'); g.locator('.visore').wait_for(state='detached')
                a = g.evaluate(APERTI); g.evaluate("async id => { await caricaChunk('quiz-sessione.js', () => typeof SessioneQuiz !== 'undefined'); void SessioneQuiz.riprendi(id); }", (a or [''])[0]); su = attesa(g.wait_for_selector, '.qz-domanda', timeout=9000)
                r = [len(a), su and g.inner_text('.qz-domanda') == q, su and conta(g).split(' · ')[0] == c.split(' · ')[0]]
                if su: rispondi(g); g.wait_for_selector('.rm-fq' if acceso else '.qz-traguardi')
                r += [su and ('5 su 5 100%' if acceso else '5 / 5 100%') in ' '.join(g.inner_text('.visore').split()), len(g.evaluate(APERTI))]; buoni += r == [1, True, True, True, 0]; note.append([ricarica, k, r, c]); foto.append(g.evaluate(DATI)); via_avvisi(g); g.click('.visore-testa > .btn-testo'); g.locator('.visore').wait_for(state='detached')
        g.context.close(); due[acceso] = foto; ok(buoni == 10, 'F14 %s: chiuso a metà e ripreso, %d su 10' % ('acceso' if acceso else 'spento', buoni), note)
    n = sum(x == y for x, y in zip(due[False], due[True])); ok(n == 10, 'F14 esiti e ripassi uguali nei due layout, %d su 10' % n, [x for x in zip(due[False], due[True]) if x[0] != x[1]][:1]); b.close()
srv.shutdown(); print('TUTTO OK finequiz_meta' if not err else 'FALLITI: %d' % len(err)); sys.exit(1 if err else 0)
