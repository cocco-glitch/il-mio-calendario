"""Ripasso su misura delle flashcard (A129–A133, A140): filtri per materia, mazzo, concetto e padronanza,
solo difficili, 5 minuti, misto tra materie. Le carte fuori scadenza non spostano le date FSRS. Nessuna AI."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.ThreadingHTTPServer.request_queue_size = 128
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=root))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# Oggi = 2026-11-12. Mazzo C (Chimica): a1 scaduta e fragile, a2 consolidata, a3 fragile non scaduta, a4 nuova.
# Mazzo B (Biologia): b1 e b3 scadute e recenti, b2 nuova. Concetto «Entalpia» su a1 e b1.
DATI = '''(() => {
  const mc = Carte.nuovoMazzo('Termochimica', undefined, { sub: 'C3.1' }), mb = Carte.nuovoMazzo('Cellula', undefined, { sub: 'B1.1' });
  const carta = (id, mz, f, concetto) => Stato.salva({ id, type: 'carta', updatedAt: 0, mazzo: mz.id, f, r: 'risposta ' + f, tipo: 'base', concetto }, true);
  const mem = (id, d, s, ultimo, due, voto) => Stato.salva({ id: 'mem-cr-' + id, type: 'memoria', updatedAt: 0, er: 'carta:' + id, d, s, due, ultimo, n: 3, lapsi: 0, log: [[ultimo, voto]] }, true);
  carta('a1', mc, 'Entalpia di reazione', 'Entalpia'); mem('a1', 5, 5, '2026-10-23', '2026-11-07', 3);
  carta('a2', mc, 'Legge di Hess', ''); mem('a2', 4, 60, '2026-11-07', '2026-12-20', 4);
  carta('a3', mc, 'Calore specifico', ''); mem('a3', 8, 3, '2026-11-11', '2026-11-14', 1);
  carta('a4', mc, 'Calorimetro', '');
  carta('b1', mb, 'Entalpia nella cellula', 'Entalpia'); mem('b1', 5, 4, '2026-11-08', '2026-11-12', 3);
  carta('b2', mb, 'Ribosoma', '');
  carta('b3', mb, 'Mitocondrio', ''); mem('b3', 5, 4, '2026-11-08', '2026-11-11', 3);
  Stato.scritto(); return [mc.id, mb.id];
})()'''

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', bypass_csp=True)
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    ai, chunk = [], []
    for host in ['api.groq.com', 'generativelanguage.googleapis.com', 'router.requesty.ai', 'api.cohere.com', 'api.xkiro.com']:
        pg.route('https://' + host + '/**', lambda route: (ai.append(route.request.url), route.abort()))
    pg.on('request', lambda r: chunk.append(r.url) if 'carte-ripasso.js' in r.url else None)
    pg.clock.install(time='2026-11-12T09:00:00+01:00')
    pg.goto(url); pg.wait_for_selector('.tabbar')
    mc, mb = pg.evaluate(DATI)
    pg.evaluate("UI.studioVista = 'carte'; vai('studio')"); pg.wait_for_selector('.mazzo-riga')
    ok(not chunk, 'il chunk del ripasso su misura non si scarica prima del clic')
    pg.get_by_role('button', name='Ripasso su misura').click(); pg.wait_for_selector('.ripasso-misura')
    ok(len(chunk) == 1, 'carte-ripasso.js caricato al primo uso')
    liv = pg.locator('.ripasso-livelli').text_content()
    ok('Nuove 2' in liv and 'Fragili 2' in liv and 'Recenti 2' in liv and 'Consolidate 1' in liv, 'A140: consolidate, recenti, fragili e nuove distinte (%s)' % liv)
    stima = lambda: pg.locator('.ripasso-stima').text_content()
    ok(stima().startswith('5 carte'), 'carte di oggi: 3 scadute + 2 nuove, consolidata e fragile non scaduta escluse (%s)' % stima())
    # A130: filtri.
    pg.get_by_label('Materia', exact=True).select_option('B')
    ok(stima().startswith('3 carte'), 'A130: filtro per materia (%s)' % stima())
    pg.get_by_label('Padronanza', exact=True).select_option('recente')
    ok(stima().startswith('2 carte'), 'A130: filtro per padronanza (recenti di Biologia)')
    pg.get_by_label('Materia', exact=True).select_option(''); pg.get_by_label('Padronanza', exact=True).select_option('')
    pg.get_by_label('Concetto', exact=True).select_option('Entalpia')
    ok(stima().startswith('2 carte'), 'A129: carte raggruppate per concetto, tra mazzi diversi')
    pg.get_by_label('Concetto', exact=True).select_option('')
    pg.get_by_label('Mazzo o argomento', exact=True).select_option(mc)
    ok(stima().startswith('2 carte'), 'A130: filtro per mazzo o argomento (%s)' % stima())
    pg.get_by_label('Mazzo o argomento', exact=True).select_option('')
    # A133: misto tra materie.
    seq = pg.evaluate("RipassoCarte.scegli({ modo: 'misto' }).coda.map(v => RipassoCarte.materia(v))")
    ok(len(seq) == 5 and all(seq[i] != seq[i + 1] for i in range(3)) and set(seq) == {'B', 'C'}, 'A133: ripasso misto alterna le materie (%s)' % seq)
    # A131: solo difficili; la fragile non scaduta è libera e non sposta le date.
    pg.get_by_label('Modalità', exact=True).select_option('difficili')
    ok(stima().startswith('2 carte, di cui 1 fuori scadenza'), 'A131: solo difficili, con la fuori scadenza dichiarata (%s)' % stima())
    prima_a3 = pg.evaluate("Stato.prendi('mem-cr-a3').due")
    pg.get_by_role('button', name='Inizia').click(); pg.wait_for_selector('.carta')
    r = pg.evaluate("(() => { const v = document.querySelector('.visore').getBoundingClientRect(), b = document.querySelector('.carte-mostra').getBoundingClientRect(), a = document.querySelector('.carte-area').getBoundingClientRect(); return [v.width, v.height, innerWidth, innerHeight, b.height, b.width, a.width]; })()")
    ok(r[0] == r[2] and r[1] == r[3], 'A126: ripasso a schermo intero (%dx%d)' % (r[0], r[1]))
    ok(r[4] >= 56 and r[5] >= r[6] * 0.9, 'A127: «Mostra risposta» grande e a tutta larghezza (%dx%d)' % (r[5], r[4]))
    for _ in range(2):
        pg.click('.carte-mostra'); pg.click('.voto-3')
    pg.wait_for_selector('.carte-fine')
    ok('ripasso libero' in pg.locator('.carte-fine').text_content().lower(), 'fine sessione: ripasso libero dichiarato')
    ok(pg.evaluate("Stato.prendi('mem-cr-a3').due") == prima_a3 and pg.evaluate("Stato.prendi('mem-cr-a1').ultimo") == '2026-11-12', 'la scaduta aggiorna FSRS, la fuori scadenza no')
    pg.get_by_role('button', name='Fine').click()
    # A132: ripasso da 5 minuti, si chiude allo scadere dopo la carta in corso.
    pg.get_by_role('button', name='Ripasso su misura').click(); pg.wait_for_selector('.ripasso-misura')
    pg.get_by_label('Modalità', exact=True).select_option('cinque')
    ok('5 minuti' in stima(), 'A132: la stima dichiara la durata di 5 minuti')
    n5 = int(stima().split(' ')[0])
    pg.get_by_role('button', name='Inizia').click(); pg.wait_for_selector('.carta')
    pg.click('.carte-mostra'); pg.click('.voto-3')
    pg.clock.fast_forward('05:01')
    pg.click('.carte-mostra'); pg.click('.voto-3')
    pg.wait_for_selector('.carte-fine')
    ok(n5 > 2 and pg.locator('.carte-fine-num').text_content() == '2/2', 'A132: chiusa allo scadere dei 5 minuti (%d in coda, 2 fatte)' % n5)
    ok(not pg.evaluate('document.documentElement.scrollWidth > innerWidth + 1'), 'nessun overflow a 360 px')
    # A137: stesso fronte (maiuscole e punteggiatura a parte) in due mazzi → segnalato una volta.
    pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo, .dialogo-sfondo').forEach(e => e.remove())")
    ok(pg.evaluate("RipassoCarte.doppioni().length") == 0, 'A137: nessun doppione nei dati di partenza')
    pg.evaluate("Stato.salva({ id: 'b4', type: 'carta', updatedAt: 0, mazzo: '%s', f: 'legge di HESS!', r: 'x', tipo: 'base' }, true)" % mb)
    d = pg.evaluate("RipassoCarte.doppioni()")
    ok(len(d) == 1 and sorted(d[0]['mazzi']) == ['Cellula', 'Termochimica'], 'A137: doppione tra mazzi diversi (%s)' % d)
    pg.get_by_role('button', name='Ripasso su misura').click(); pg.wait_for_selector('.ripasso-misura')
    ok('Doppione tra mazzi' in pg.inner_text('[data-doppione]'), 'A137: avviso nel ripasso su misura')
    # A138: carta nata da una domanda la cui citazione è dubbia nella verifica delle fonti.
    pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo, .dialogo-sfondo').forEach(e => e.remove())")
    ok(pg.evaluate("RipassoCarte.nonVerificate().size") == 0, 'A138: nessuna carta segnalata senza verifiche')
    pg.evaluate("""Stato.salva({ id: 'cr-1', type: 'creazione', updatedAt: 0, citazioni: { quando: '2026-11-10', libro: 'L', ok: 1, dubbi: ['q-77'], registro: [], problemi: [{ id: 'q-78', msg: 'pagina errata' }] } }, true);
      Stato.salva({ id: 'b5', type: 'carta', updatedAt: 0, mazzo: '%s', f: 'Fronte dubbio', r: 'x', tipo: 'base', origine: { domande: ['q-77'] } }, true);
      Stato.salva({ id: 'b6', type: 'carta', updatedAt: 0, mazzo: '%s', f: 'Fronte errato', r: 'x', tipo: 'base', origine: { domande: ['q-78', 'q-1'] } }, true);
      Stato.salva({ id: 'b7', type: 'carta', updatedAt: 0, mazzo: '%s', f: 'Fronte sicuro', r: 'x', tipo: 'base', origine: { domande: ['q-1'] } }, true)""" % (mb, mb, mb))
    ok(sorted(pg.evaluate("[...RipassoCarte.nonVerificate()]")) == ['b5', 'b6'], 'A138: segnalate le carte da domande dubbie o errate, non le altre')
    pg.get_by_role('button', name='Ripasso su misura').click(); pg.wait_for_selector('.ripasso-misura')
    ok('2 carte da domande con fonte non verificata' in pg.inner_text('[data-non-verificate]'), 'A138: avviso nel ripasso su misura')
    # A134: formule (pedici e apici come nei quiz) accanto alle immagini già coperte da carte.py
    hc = pg.evaluate("[htmlCarta('H_{2}O e x^{2} ![schema](https://esempio.it/a.png)'), htmlCarta('Formula {{CO_{2}}}', 'mostra')]")
    ok('H<sub>2</sub>O' in hc[0] and 'x<sup>2</sup>' in hc[0] and '<img class="carta-img"' in hc[0], 'A134: formula e immagine nella stessa carta (%s)' % hc[0])
    ok('CO<sub>2</sub>' in hc[1], 'A134: formula dentro un completamento (%s)' % hc[1])
    ok(not ai, 'nessuna richiesta AI')
    b.close()
srv.shutdown()
print('TUTTO OK carte_ripasso: filtri, concetto, padronanza, difficili, 5 minuti, misto' if not err else 'FALLITO: ' + '; '.join(err))
