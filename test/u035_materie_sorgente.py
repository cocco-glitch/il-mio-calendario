"""U-035 M (11/12, R10): le materie da una sola sorgente (`materieScelta`, src/07-extra.ts).
Prima: 4 sorgenti in 13 punti. Il wizard del piano aperto senza contesto sceglieva in silenzio la prima materia
(«Biologia» per il proprietario); Crea quiz aveva Chimica, Biologia, Fisica fisse nel codice per il proprietario
(le materie salvate non comparivano, quelle tolte rinascevano); le due `codiciMaterie` (PianiAI, Dominio) contavano
anche le materie eliminate e ignoravano quelle dei libri; Quiz leggero e Coda quiz avevano un campo di testo libero.
Esempi di più materie (economia, diritto, storia, scienze), come chiede la regola dell'universalità."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PULISCI = "() => document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove())"
OPZIONI = "s => [...s.options].map(o => o.textContent)"
def presente(loc, t=8000):
    try: loc.wait_for(timeout=t); return True
    except Exception: return False

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT')
    pg = ctx.new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => Studio.pkStep().length >= 3", timeout=20000)
    pg.evaluate("() => localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 }))")

    # 1) Wizard del piano senza contesto: nessuna materia scelta in silenzio; «Crea» senza materia la chiede
    pg.evaluate("() => { document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove()); PianiAI.apri(false); }")
    pg.wait_for_selector('.pai-base .prof-riga')
    sel = pg.locator('.pai-base .campo-materia select')
    ok(sel.input_value() == '', 'wizard senza contesto: nessuna materia scelta (valore «%s»)' % sel.input_value())
    ok(sel.evaluate("s => s.options[0].textContent") == 'Scegli la materia…', 'wizard: prima voce «Scegli la materia…»')
    ok('Biologia' in sel.evaluate(OPZIONI), 'wizard: le materie dei corsi restano nell\'elenco')
    pg.locator('.pai-base textarea').first.fill('1 Introduzione ..... 1\n2 Mercati ..... 12\n3 Moneta ..... 30')
    piani0 = pg.evaluate("() => Studio.pkPiani().length")
    pg.locator('.foglio-testa button.forte', has_text='Crea').last.click()
    try: pg.wait_for_function("() => [...document.querySelectorAll('[aria-live]')].some(x => /scegli la materia/i.test(x.textContent))", timeout=5000); chiesta = True
    except Exception: chiesta = False
    ok(chiesta and pg.evaluate("() => Studio.pkPiani().length") == piani0 and pg.locator('.pai-base').count() == 1, 'wizard: «Crea» senza materia non crea il piano e chiede la materia')

    # 2) Dati di più fonti: materia salvata, materia eliminata, materia di un libro (solo nome), niente corsi del sito
    pg.evaluate(PULISCI)
    pg.evaluate("""() => {
      Stato.salva({ id: 'mat-ECO', type: 'materia', updatedAt: 0, codice: 'ECO', nome: 'Economia politica', colore: '#888' });
      Stato.salva({ id: 'mat-DIR', type: 'materia', updatedAt: 0, codice: 'DIR', nome: 'Diritto privato', colore: '#888' });
      Stato.elimina('mat-DIR');
      Stato.salva({ id: 'lib-sto', type: 'libro', updatedAt: Date.now(), nome: 'Manuale di storia', materia: 'Storia moderna', fonte: 'auto', mappa: null,
        pdf: [{ id: 'pdf-sto', nome: 'storia.pdf' }], indice: [] });
      Studio.togliSito();
    }""")
    pg.wait_for_function("() => Studio.pkStep().length === 0", timeout=10000)
    base = pg.evaluate("() => Stato.tutti('materia').filter(m => !m.deleted).map(m => m.nome)")

    # 3) Una sola funzione, senza le eliminate e con le materie dei libri
    ok(pg.evaluate("() => PianiAI.codiciMaterie === Dominio.codiciMaterie"), 'codiciMaterie: una sola funzione per PianiAI e Dominio')
    cod = pg.evaluate("() => Dominio.codiciMaterie()")
    ok('DIR' not in cod, 'codiciMaterie: la materia eliminata non c\'è (%s)' % cod)
    ok('ECO' in cod and 'Storia moderna' in cod, 'codiciMaterie: materia salvata e materia del libro presenti (%s)' % cod)

    # 4) (18/12: modulo «Crea un quiz» tolto, stesso campo in «Scrivi o importa») niente materie fisse, sorgente unica, nessuna scelta in silenzio
    pg.evaluate("() => CreaQuiz.leggero()")
    cq = pg.locator('.cql .campo-materia select').first; cq.wait_for(timeout=8000)
    op = cq.evaluate(OPZIONI)
    ok(cq.input_value() == '', 'Crea quiz senza contesto: nessuna materia scelta (valore «%s»)' % cq.input_value())
    ok('Economia politica' in op and 'Storia moderna' in op, 'Crea quiz: materia salvata e materia del libro (%s)' % op)
    ok('Diritto privato' not in op, 'Crea quiz: la materia eliminata non c\'è')
    fisse = [m for m in ('Chimica', 'Biologia', 'Fisica') if m in op and m not in base]
    ok(not fisse, 'Crea quiz: nessuna materia fissa nel codice (in più: %s)' % fisse)
    pg.evaluate(PULISCI)
    pg.evaluate("() => CreaQuiz.leggero({ materia: 'ECO' })")
    cq = pg.locator('.cql .campo-materia select').first; cq.wait_for()
    ok(cq.evaluate("s => s.options[s.selectedIndex].textContent") == 'Economia politica', 'Crea quiz dal contesto (codice): materia proposta per nome')

    # 5) Quiz leggero: stesso selettore, la materia del contesto (nome) è scelta
    pg.evaluate(PULISCI)
    pg.evaluate("() => CreaQuiz.leggero({ materia: 'Storia moderna' })")
    ql = pg.locator('.cql .campo-materia select').first
    ok(presente(ql) and ql.evaluate("s => s.options[s.selectedIndex].textContent") == 'Storia moderna', 'Quiz leggero: selettore unico con la materia del contesto')

    # 6) Coda quiz: stesso selettore, nessuna materia scelta in silenzio
    pg.evaluate(PULISCI)
    pg.evaluate("async () => { await caricaStrumentiQuiz(); CodaQuizUI.apri(); }")
    cz = pg.locator('.foglio .campo-materia select').first
    c = presente(cz, 20000)
    ok(c and cz.input_value() == '' and 'Economia politica' in cz.evaluate(OPZIONI), 'Coda quiz: selettore unico, partenza vuota (%s)' % (cz.input_value() if c else 'nessun selettore'))
    ok(pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), '360 px: niente scorrimento orizzontale')

    # 7) Centro e Biblioteca › Aggiungi: anche la materia del libro
    pg.evaluate(PULISCI)
    pg.evaluate("() => conStrumentiQuiz(() => CentroUI.apri())")
    cc = pg.locator('select[aria-label="Materia"]').first; cc.wait_for(timeout=20000)
    ok('Storia moderna' in cc.evaluate(OPZIONI), 'Centro: anche la materia del libro (%s)' % cc.evaluate(OPZIONI))
    pg.evaluate(PULISCI)
    pg.evaluate("vai('biblioteca')")
    pg.get_by_role('button', name='＋ Aggiungi', exact=True).click()
    bs = pg.locator('.campo-materia select').first; bs.wait_for()
    op = bs.evaluate(OPZIONI)
    ok('Storia moderna' in op and 'Diritto privato' not in op, 'Biblioteca › Aggiungi: sorgente unica (%s)' % op)

    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
