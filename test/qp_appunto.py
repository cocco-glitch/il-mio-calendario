"""19/12 (lacuna della Fase 1, 145.4): dal foglio «Quiz» di una voce del piano si torna a fare il quiz dai propri appunti.
Il modulo libero «Crea un quiz» è stato tolto il 18/12; da allora un appunto legato alla voce (Appunto.sub) non diventava più un quiz con l'AI.
Un appunto in italiano (biologia) e uno in inglese (economics):
1) senza appunti legati la riga non c'è; «Quiz già pronti su Drive» esce dai modi di creare (è un'importazione) e resta come link;
   i modi di creare restano al massimo 5 (regola dei menu);
2) appunto legato per chiave della voce → riga «Dai tuoi appunti» col titolo; appunti di altre voci, vuoti o eliminati no;
3) legato per uid dopo «Ricalcola» (chiave della voce cambiata, uid uguale) → la riga resta; con due appunti si sceglie quale;
4) senza chiave AI «Genera il quiz» apre «Scrivi o importa domande» con l'appunto; con la chiave parte la generazione dal testo
   dell'appunto, legata alla voce (pianoId, voceId), col numero di domande scelto (2/3 risposte multiple);
5) 360 px senza scorrimento laterale, nessun errore JS."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

srv, BASE = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

CASI = [('it', 'BIO', 'Membrana plasmatica', 'Appunti sulla membrana',
         'La membrana plasmatica è un doppio strato di fosfolipidi. Le proteine di trasporto spostano gli ioni contro gradiente consumando ATP.'),
        ('en', 'ECO', 'Price elasticity of demand', 'Notes on elasticity',
         'Price elasticity of demand measures how quantity demanded responds to a change in price. Demand is elastic when the coefficient exceeds one.')]
PIANO = """([cod, t]) => { const voce = {k: cod + '~qa~u7~L1', t, uid: 'u7', livelloCognitivo: 1, min: 30}, altra = {k: cod + '~qa~u8~L1', t: 'Altro', uid: 'u8'};
  const piano = {formato:'pacchetto-studio', tipo:'piano', id:'qa-' + cod, titolo:'Piano QA ' + cod, aggiornato:'2026-12-19', giorniTeoria:1,
    giorni:[{data:'2026-12-19', voci:[voce, altra]}]};
  Studio.importa(piano); window._qa = {piano, voce, altra}; }"""
APRI = "() => { document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove()); CreaQuiz.dalPiano(_qa.piano, _qa.voce); }"
MODI = "[...document.querySelectorAll('.qp .voce-lista .voce-titolo')].map(e => e.textContent)"
APPUNTO = "([id, titolo, testo, sub, extra]) => Stato.salva({ id, type: 'appunto', updatedAt: 0, titolo, testo, sub, ...(extra || {}) }, true)"

with sync_playwright() as p:
    b = p.chromium.launch()
    for lingua, cod, tit, titAp, testo in CASI:
        pg = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}).new_page()
        pg.on('pageerror', lambda e: err.append(str(e)))
        pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate(PIANO, [cod, tit])
        print('--', lingua)
        # 1) nessun appunto legato
        pg.evaluate("() => Stato.salva({ id: 'ap-altra', type: 'appunto', updatedAt: 0, titolo: 'Di un\\'altra voce', testo: 'testo', sub: _qa.altra.k }, true)")
        pg.evaluate("() => Stato.salva({ id: 'ap-vuoto', type: 'appunto', updatedAt: 0, titolo: 'Vuoto', testo: '  ', sub: _qa.voce.k }, true)")
        pg.evaluate("() => Stato.salva({ id: 'ap-via', type: 'appunto', updatedAt: 0, titolo: 'Eliminato', testo: 'testo', sub: _qa.voce.k, deleted: true }, true)")
        pg.evaluate(APRI); pg.wait_for_selector('.qp .voce-lista')
        modi = pg.evaluate(MODI)
        ok('Dai tuoi appunti' not in modi, '%s: senza appunti legati (altra voce, vuoto, eliminato) la riga non c\'è: %s' % (lingua, modi))
        ok('Quiz già pronti su Drive' not in modi and pg.locator('.qp button.btn-testo', has_text='Quiz già pronti su Drive').count() == 1,
           '%s: «Quiz già pronti su Drive» è un link fuori dai modi di creare' % lingua)
        # 2) appunto legato per chiave
        pg.evaluate(APPUNTO, ['ap-' + lingua, titAp, testo, pg.evaluate("_qa.voce.k"), None])
        pg.evaluate(APRI); pg.wait_for_selector('.qp .voce-lista')
        modi = pg.evaluate(MODI)
        ok('Dai tuoi appunti' in modi and len(modi) <= 5, '%s: riga «Dai tuoi appunti», modi di creare ≤ 5: %s' % (lingua, modi))
        riga = pg.locator('.qp .voce-lista', has_text='Dai tuoi appunti')
        ok(titAp in riga.inner_text(), '%s: la riga dice quale appunto (%s)' % (lingua, riga.inner_text().replace('\n', ' · ')))
        ok(pg.evaluate("document.querySelector('.foglio').scrollWidth <= 360"), '%s: 360 px senza scorrimento laterale' % lingua)
        # 4a) senza chiave: «Scrivi o importa domande» con l'appunto
        riga.click(); pg.get_by_role('button', name='Genera il quiz', exact=True).wait_for()
        ok(titAp in pg.locator('.qp').inner_text() and pg.get_by_label('Quante domande').count() == 1, '%s: passo di conferma con titolo e numero di domande' % lingua)
        pg.get_by_role('button', name='Genera il quiz', exact=True).click()
        pg.wait_for_function("!document.querySelector('.qp')", timeout=10000)
        aperto = pg.evaluate("[...document.querySelectorAll('.visore')].map(v => v.textContent).join(' ')")
        ok('Scrivi o importa domande' in aperto, '%s: senza chiave AI si apre «Scrivi o importa domande»' % lingua)
        # 3) legato per uid dopo «Ricalcola» (chiave diversa, stesso uid) + secondo appunto: si sceglie
        pg.evaluate("() => document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove())")
        pg.evaluate(APPUNTO, ['ap-' + lingua + '-2', titAp + ' (2)', testo + ' 2', cod + '~qa~u7~L2', None])
        pg.evaluate(APRI); pg.wait_for_selector('.qp .voce-lista')
        riga = pg.locator('.qp .voce-lista', has_text='Dai tuoi appunti')
        ok('2 appunti' in riga.inner_text(), '%s: l\'appunto legato per uid conta anche dopo «Ricalcola»: %s' % (lingua, riga.inner_text().replace('\n', ' · ')))
        riga.click()
        pg.locator('.qp .voce-lista', has_text=titAp + ' (2)').wait_for()
        ok(pg.locator('.qp .voce-lista').count() == 2, '%s: con due appunti si sceglie quale' % lingua)
        # 4b) con la chiave: generazione dal testo dell'appunto, legata alla voce
        pg.evaluate("""() => { Object.defineProperty(IA, 'unaChiave', { get: () => true, configurable: true }); Dominio.senzaAI = () => false;
          window._avvio = null; CreaQuiz.avvia = o => { window._avvio = o; return Promise.resolve(); }; }""")
        pg.locator('.qp .voce-lista', has_text=titAp + ' (2)').click()
        pg.get_by_label('Quante domande').fill('9')
        pg.get_by_role('button', name='Genera il quiz', exact=True).click()
        pg.wait_for_function("!!window._avvio", timeout=10000)
        o = pg.evaluate("window._avvio")
        ok(o['testoIncollato'].strip().startswith(testo) and o['pianoId'] == 'qa-' + cod and o['voceId'] == pg.evaluate("_qa.voce.k"),
           '%s: generazione dal testo dell\'appunto, legata alla voce (%s, %s)' % (lingua, o['pianoId'], o['voceId']))
        ok(o['nMcq'] == 6 and o['nFill'] == 3 and o['argomento'] == tit, '%s: 9 domande = 6 risposte multiple + 3 completamenti, argomento della voce (%s)' % (lingua, o['argomento']))
        pg.close()
    b.close()

print('ERRORI:', err) if err else print('TUTTO OK qp_appunto: quiz dai propri appunti dal foglio Quiz del piano, IT ed EN')
raise SystemExit(1 if err else 0)
