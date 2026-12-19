"""19/12 (lacuna della Fase 1, 145.4): «Da un appunto» nel foglio Quiz di una voce del piano (9a1a082, altra sessione), con due
aggiunte di questa: l'appunto resta «Di questa voce» anche dopo «Ricalcola» (chiave della voce cambiata, stesso uid, come i quiz
U-031) e l'appunto del richiamo a fine lezione nasce legato alla voce (richiamo_lezione.py).
Un appunto in italiano (biologia) e uno in inglese (economics), più un appunto di un'altra voce e uno senza voce:
1) l'appunto legato per chiave e quello legato per uid vengono prima e dicono «Di questa voce»; gli altri dopo, senza;
2) con la chiave AI parte CreaQuiz.daTesto dal testo dell'appunto, legato alla voce (pianoId, voceId);
3) 360 px senza scorrimento laterale, nessun errore JS."""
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
APPUNTO = "([id, titolo, testo, sub]) => Stato.salva({ id, type: 'appunto', updatedAt: Date.now(), titolo, testo, sub: sub || undefined }, true)"

with sync_playwright() as p:
    b = p.chromium.launch()
    for lingua, cod, tit, titAp, testo in CASI:
        pg = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}).new_page()
        pg.on('pageerror', lambda e: err.append(str(e)))
        pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate(PIANO, [cod, tit])
        print('--', lingua)
        pg.evaluate(APPUNTO, ['ap-altra', 'Di un’altra voce', 'Testo di un altro argomento, più recente.', cod + '~qa~u8~L1'])
        pg.evaluate(APPUNTO, ['ap-' + lingua, titAp, testo, cod + '~qa~u7~L1'])
        pg.evaluate(APPUNTO, ['ap-' + lingua + '-uid', titAp + ' (dopo Ricalcola)', testo + ' 2', cod + '~qa~u7~L2'])   # chiave vecchia, stesso uid
        pg.evaluate(APPUNTO, ['ap-zz', 'Ultimo scritto', 'Appunto senza voce, il più recente di tutti.', ''])
        pg.evaluate(APRI); pg.wait_for_selector('.qp .voce-lista')
        pg.locator('.qp .voce-lista', has_text='Da un appunto').click()
        pg.locator('.qp .voce-lista', has_text='Ultimo scritto').wait_for()
        righe = pg.evaluate("[...document.querySelectorAll('.qp .voce-lista')].map(e => e.innerText.replace(/\\n/g, ' · '))")
        prime = righe[:2]
        ok(all('Di questa voce' in r for r in prime) and any(titAp + ' (dopo Ricalcola)' in r for r in prime),
           '%s: per chiave e per uid (dopo «Ricalcola») vengono prima, «Di questa voce»: %s' % (lingua, prime))
        ok(len(righe) == 4 and not any('Di questa voce' in r for r in righe[2:]), '%s: l’altra voce e l’appunto senza voce dopo, senza etichetta (%d righe)' % (lingua, len(righe)))
        ok(pg.evaluate("document.querySelector('.foglio').scrollWidth <= 360"), '%s: 360 px senza scorrimento laterale' % lingua)
        pg.evaluate("""() => { Object.defineProperty(IA, 'unaChiave', { get: () => true, configurable: true }); Dominio.senzaAI = () => false;
          window._avvio = null; CreaQuiz.daTesto = o => { window._avvio = o; }; }""")
        pg.locator('.qp .voce-lista', has_text=titAp + ' (dopo Ricalcola)').click()
        pg.wait_for_function("() => (!!window._avvio)", timeout=10000)
        o = pg.evaluate("window._avvio")
        ok(o['testoIncollato'].strip().startswith(testo) and o['pianoId'] == 'qa-' + cod and o['voceId'] == cod + '~qa~u7~L1',
           '%s: quiz dal testo dell’appunto, legato alla voce (%s, %s)' % (lingua, o['pianoId'], o['voceId']))
        # 4) allineamento (i): Appunti › ⋯ › «Quiz da questo appunto» passa anche lui piano e voce (anche dopo «Ricalcola»)
        pg.evaluate("() => { window._legg = []; CreaQuiz.leggero = o => { window._legg.push(o); }; }")
        for ida, atteso in [('ap-' + lingua + '-uid', ('qa-' + cod, cod + '~qa~u7~L1')), ('ap-zz', (None, None))]:
            pg.evaluate("id => { document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove()); apriAppunto(Stato.prendi(id)); }", ida)
            pg.locator('button[aria-label="Azioni dell\'appunto"]').last.click()
            pg.get_by_text('Quiz da questo appunto').last.click()
            pg.wait_for_function("() => (window._legg.length > 0)", timeout=10000)
            o = pg.evaluate("window._legg.pop()")
            ok((o.get('pianoId'), o.get('voceId')) == atteso and o.get('appunto') == ida,
               '%s: Appunti › Quiz da «%s» → piano %s, voce %s' % (lingua, ida, o.get('pianoId'), o.get('voceId')))
        pg.close()
    b.close()

print('ERRORI:', err) if err else print('TUTTO OK qp_appunto: «Da un appunto» riconosce la voce anche dopo «Ricalcola», IT ed EN')
raise SystemExit(1 if err else 0)
