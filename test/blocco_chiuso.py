"""26/12/2026: una modifica «a blocco» (Stato.atomico: risposte di un quiz, eliminazione con «Annulla», Ricalcola) si perdeva se l'app si chiudeva mentre la scriveva: la copia d'emergenza partiva solo per i salvataggi
semplici. A processore 6 volte più lento: 32 giri su 60 con una perdita. Qui la scrittura è tenuta aperta 1,5 s, come su un dispositivo molto lento, e la pagina si ricarica.
Dati inventati, nessuna rete. Uso: python3 test/blocco_chiuso.py"""
import os, sys
from playwright.sync_api import sync_playwright
from comune import chiudi_rete, servi
srv, BASE = servi(os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:300]), flush=True)
    if not c: err.append(m)
LENTA = "() => { const v = DB.salva; DB.salva = async l => { await new Promise(k => setTimeout(k, 1500)); return v.call(DB, l); }; }"
CASI = {'cambiato': "() => { Stato.salva({ ...Stato.prendi('b-1'), titolo: 'Dopo' }); }", 'eliminato': "() => { Stato.elimina('b-1'); }", 'nuovo e cambiato insieme': "() => { Stato.salva({ id: 'b-2', type: 'appunto', updatedAt: 0, titolo: 'Nuovo', testo: '' }); Stato.salva({ ...Stato.prendi('b-1'), titolo: 'Dopo' }); }"}
ATTESO = {'cambiato': ['Dopo', None], 'eliminato': [None, None], 'nuovo e cambiato insieme': ['Dopo', 'Nuovo']}
with sync_playwright() as p:
    b = p.chromium.launch()
    for via in ('a blocco', 'semplice'):
        for caso, js in CASI.items():
            c = b.new_context(locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(c, forza=True); g = c.new_page(); g.goto(BASE + 'index.html'); g.wait_for_selector('.tabbar')
            g.evaluate("async () => { await Stato.salva({ id: 'b-1', type: 'appunto', updatedAt: 0, titolo: 'Prima', testo: 'x' }); await Stato.scritto(); }"); g.evaluate(LENTA); g.evaluate("() => { const f = %s; %s; }" % (js, 'void Stato.atomico(f)' if via == 'a blocco' else 'f()'))
            g.reload(); g.wait_for_selector('.tabbar'); r = g.evaluate("() => ['b-1', 'b-2'].map(i => Stato.prendi(i)?.titolo || null)"); ok(r == ATTESO[caso], '%s, %s: chiudendo mentre scrive, la modifica c’è ancora' % (via, caso), r); c.close()
    b.close()
srv.shutdown(); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); sys.exit(1 if err else 0)
