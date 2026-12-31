"""N59 (27/12/2026, soglia di D): la fine del quiz a rami non cambia i dati. F13: 20 quiz a spento e acceso, stessi risultati, errori, ripassi e carte."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, attesa
from comune_finequiz import QUIZ, DATI, apri as apri_, rispondi, fai, ramo, rami, esi, via_avvisi
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
with sync_playwright() as p:
    b = p.chromium.launch(); apri = lambda acceso=True: apri_(b, BASE, ok, acceso=acceso)
    # F13: 20 quiz, quattro situazioni su quattro numeri di domande più quattro miste; ogni situazione in un dispositivo suo, a spento e ad acceso, coi quiz uno dopo l'altro
    CARTE = "() => JSON.stringify(Stato.tutti('carta').map(c => [c.f, c.r, c.tag, c.origine?.domande]).sort())"; pari = quante = 0
    SITUAZIONI = [('illusioni', lambda n: (0, 1), lambda i: 3), ('tutto sbagliato', range, lambda i: 1), ('tutto giusto', lambda n: (), lambda i: 3), ('metà, poco sicuro', lambda n: range(0, n, 2), lambda i: 2), ('sicurezze miste', lambda n: (1,), lambda i: 1 + i % 3)]
    for nome, sb, cer in SITUAZIONI:
        due = []
        for acceso in (False, True):
            g = apri(acceso); foto = []
            for n in (2, 3, 4, 5):
                fai(g, n, sb(n), cert=cer); g.wait_for_selector('.rm-fq' if acceso else '.qz-traguardi');
                crea = g.locator('[data-fine=carte]')
                if n == 5 and len(sb(n)) and attesa(crea.wait_for, state='attached', timeout=3000):   # le carte si chiedono una volta, all'ultimo quiz
                    via_avvisi(g)
                    if acceso: ramo(g, 'con').click()
                    crea.click(); g.locator('.finequiz button', has_text='Ripassale ora').wait_for()
                foto.append([g.evaluate(DATI), g.evaluate(CARTE)]); via_avvisi(g); g.click('.visore-testa > .btn-testo'); g.locator('.visore').wait_for(state='detached')
            due.append(foto); g.context.close()
        n = sum(x == y for x, y in zip(*due)); pari += n; quante += len(due[0][-1][1]) > 2; ok(n == 4, 'F13 %s: %d quiz su 4 con gli stessi risultati, errori, ripassi e carte a spento e acceso' % (nome, n), [str(x)[:500] for x in (due[0][-1], due[1][-1])])
    ok(pari == 20 and quante >= 3, 'F13 in tutto %d quiz su 20 uguali' % pari, [pari, quante])
    b.close()
print('TUTTO OK finequiz_venti' if not err else 'FALLITI: %d' % len(err)); sys.exit(1 if err else 0)
