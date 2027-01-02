"""N59 (27/12/2026): la fine del quiz a rami nei casi difficili (chiesti da B); la schermata è provata in finequiz_rami.
- F12: uscita a metà e rientro, tempo scaduto, tutto sbagliato senza illusioni, quiz di un piano che non c'è più, doppio tocco su «Fine» e «Rifai». I dati a spento e acceso stanno in finequiz_venti."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi
from comune_finequiz import QUIZ, DATI, apri as apri_, rispondi, fai, ramo, rami, esi, via_avvisi
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
with sync_playwright() as p:
    b = p.chromium.launch(); apri = lambda acceso=True: apri_(b, BASE, ok, acceso=acceso)
    # F12
    g = apri(); g.evaluate("() => Stato.salva({ ...imp(), aiutiVisti: ['quizstrumenti'] }, true)"); esci = lambda: (via_avvisi(g), g.click('.visore-testa > .btn-testo'), g.locator('.visore').wait_for(state='detached'))
    g.evaluate(QUIZ, [6, 'neuro', False]); g.wait_for_selector('.qz-domanda'); q = g.inner_text('.qz-domanda'); g.click('[data-cert="3"]'); g.locator('.qz-opz [data-k]').first.click(); g.wait_for_function("() => document.querySelectorAll('.qz-opz [data-k]:not([disabled])').length === 0"); esci()
    n = g.evaluate("() => { const s = Stato.tutti('quizsessione').filter(s => !s.stato?.finito); if (s.length === 1) void SessioneQuiz.riprendi(s[0].id); return s.length; }"); g.wait_for_selector('.qz-domanda'); ok(n == 1 and g.inner_text('.qz-domanda') == q and g.locator('.qz-opz [data-k]:not([disabled])').count() == 0 and g.locator('.fq-v').count() == 0, 'F12 uscita a metà: si rientra sulla domanda di prima, già risposta', g.inner_text('.qz-domanda')); g.click('[data-az=avanti]'); rispondi(g); g.wait_for_selector('.rm-fq'); ok(' su 6 ' in esi(g) and 'Tutto il quiz / 6 domande' in ' '.join(rami(g)), 'F12 rientrati e finito: il risultato conta tutte e 6', esi(g)); esci()
    g.evaluate(QUIZ, [6, 'neuro', 0.05]); g.wait_for_selector('.qz-domanda'); g.wait_for_selector('.rm-fq', timeout=20000); g.locator('.fq-sta .misto-riga', has_text='Padronanza').wait_for(); ok('0 su 6 0% giuste 0 punti su 6. +1 giusta, −0,25 errata, 0 omessa. Rifai i 6 errori' == esi(g) and '0 giuste, 0 errate, 6 omesse' in g.inner_text('.fq-sta'), 'F12 tempo scaduto: si consegna da sé, le omesse contano 0', [esi(g), g.inner_text('.fq-sta')]); esci()
    fai(g, 6, range(6), cert=lambda i: 1); ramo(g, 'con').wait_for(); ramo(g, 'con').click(); x = g.inner_text('[data-fine=nota]'); g.click('.fq-su'); r = rami(g); ok('0 su 6 0% giuste Rifai i 6 errori' == esi(g) and r[1] == 'Consolida / Blocco note, 5 min / Consigliato' and 'Consigliato: correzioni già scritte, circa 5 min' in x, 'F12 tutto sbagliato, zero illusioni: niente riga, il consiglio vero è il blocco note coi suoi minuti', [esi(g), r, x])
    via_avvisi(g); g.locator('.fq-esi .btn').dblclick(); g.wait_for_selector('.qz-domanda'); n = [g.locator('.qz-opz [data-k]:not([disabled])').count(), 'Domande · 6' in g.inner_text('.visore-strumenti'), 'Domanda 1 ' in ' '.join(g.inner_text('.qz-stat').split()), g.locator('.fq-v').count()]; ok(n == [3, True, True, 0], 'F12 doppio tocco su «Rifai»: il quiz riparte una volta, nessuna risposta data per sbaglio', n); rispondi(g); g.wait_for_selector('.rm-fq')
    via_avvisi(g); ramo(g, 'rif').dblclick(); g.wait_for_selector('.qz-domanda'); n = [g.locator('.qz-opz [data-k]:not([disabled])').count(), 'Domanda 1 di 6' in ' '.join(g.inner_text('.qz-stat').split())]; ok(n == [3, True], 'F12 il ramo «Rifai» fa ripartire subito il quiz intero, una volta anche col doppio tocco', n); rispondi(g); g.wait_for_selector('.rm-fq')
    via_avvisi(g); g.locator('.fq-esi .btn', has_text='Fine').dblclick(); g.locator('.visore').wait_for(state='detached'); ok(g.locator('dialog[open]').count() == 0 and g.locator('.rm-ing').count() == 1, 'F12 doppio tocco su «Fine»: si chiude, e niente altro si apre')
    # dispositivo nuovo: alla seconda volta che si sbaglia una domanda l'app aggiunge da sé la carta «Trappola in cui sei caduto 2 volte» (07-quizapp.ts), e il conto cambierebbe
    g.context.close(); g = apri()
    g.evaluate(QUIZ, [6, 'neuro', False, 'piano-che-non-esiste-1']); g.wait_for_selector('.qz-domanda'); rispondi(g, (0, 1)); ramo(g, 'con').wait_for(); ok(len(rami(g)) == 4 and not g.evaluate("() => trovaScheda('piano-che-non-esiste-1')"), 'F12 quiz di un piano eliminato: la mappa c’è tutta', rami(g)); ramo(g, 'con').click(); via_avvisi(g); g.click('[data-fine=carte]'); g.locator('.finequiz button', has_text='Ripassale ora').wait_for(); n = g.evaluate("() => Stato.tutti('carta').map(c => [c.origine?.scheda, c.f.slice(0, 40)])"); ok(len(n) == 2 and all(x[0] == 'piano-che-non-esiste-1' for x in n), 'F12 e le carte si creano', n); g.context.close()
    # 02/01/2027: una carta rovinata (senza mazzo) toglieva «Consolida» dalla fine di ogni quiz
    g = apri(); g.evaluate("() => Stato.unisci([null, 7, undefined].map((mazzo, i) => ({ id: 'cr-rotta' + i, type: 'carta', updatedAt: Date.now(), f: 'fronte', r: 'retro', tipo: 'base', ...(mazzo === undefined ? {} : { mazzo }) })))"); fai(g); g.wait_for_selector('.rm-fq'); ramo(g, 'con').wait_for()
    ok(len(rami(g)) == 4 and ramo(g, 'con').count() == 1, 'una carta senza mazzo non toglie «Consolida» dalla fine del quiz', rami(g)); g.context.close()
    b.close()
print('TUTTO OK finequiz_casi' if not err else 'FALLITI: %d' % len(err)); sys.exit(1 if err else 0)
