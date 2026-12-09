# U-193 (09/12): nella sessione «Studia ora» la seconda pausa non partiva. Tutte le pause avevano la stessa chiave
# («pausa:☕ Pausa») e il tocco cercava la voce per chiave: trovava la prima, già fatta, e si fermava.
# Qui una sessione salvata come prima (pause senza chiave propria), prima pausa fatta: il tocco sulla seconda
# deve avviare il timer di pausa. Poi una sessione nuova composta dal motore: le pause hanno chiavi diverse.
import os, http.server
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
QUI = os.path.dirname(os.path.abspath(__file__))
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(os.path.join(QUI, '..', 'dist'))
srv.RequestHandlerClass.log_message = lambda *a: None
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []; perr = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800})
    pg = ctx.new_page(); pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("""async () => {
      await caricaMotoreStudio();
      for (const r of Stato.tutti('sessioneora')) Stato.elimina(r.id);
      const P = { tipo: 'pausa', titolo: '☕ Pausa', sotto: 'Alzati, bevi', min: 5 };
      Stato.salva({ id: 'sor-u193', type: 'sessioneora', updatedAt: 0, inizio: Date.now(), minuti: 90, obiettivo: 'ordinaria', pref: { quiz: true, carte: true, appunti: true }, voci: [
        { tipo: 'scheda', id: 'x1', scelta: 'a', titolo: 'Studio A', sotto: 'Leggi', metodo: 'fonte', livello: 5, min: 25, fatto: true },
        { ...P, fatto: true },
        { tipo: 'scheda', id: 'x2', scelta: 'b', titolo: 'Studio B', sotto: 'Leggi', metodo: 'fonte', livello: 5, min: 25, fatto: true },
        { ...P },
        { tipo: 'scheda', id: 'x3', scelta: 'c', titolo: 'Studio C', sotto: 'Leggi', metodo: 'fonte', livello: 5, min: 25 }] }, true);
      Timer.avvia({ titolo: 'Studia ora · prova', durata: 90, sessioneOra: 'sor-u193' }); StudiaOraUI.sessione();
    }""")
    pg.get_by_text('Mostra attività', exact=False).click()
    pause = pg.locator('.voce-lista button.voce-corpo', has_text='Pausa')
    ok(pause.count() == 2, 'la sessione mostra 2 pause (%d)' % pause.count())
    pause.nth(1).click()
    try: pg.wait_for_function('() => Timer.inPausa()', timeout=5000)
    except Exception: pass
    ok(pg.evaluate('Timer.inPausa()'), 'il tocco sulla seconda pausa avvia il timer di pausa')
    ok(pg.evaluate("StudiaOra.leggi().attiva") == 3, 'la voce attiva è la seconda pausa (indice 3: %r)' % pg.evaluate("StudiaOra.leggi().attiva"))
    chiavi = pg.evaluate("""() => MotoreStudio.componi('ordinaria', 120, { quiz: true, carte: true, appunti: true },
      Array.from({ length: 8 }, (_, k) => ({ id: 'q' + k, livello: 2, ind: k, metodo: 'quiz', min: 10, motivo: 'ripasso', voce: { tipo: 'quiz', id: 'q' + k, titolo: 'Quiz ' + k, sotto: '', min: 10 } })))
      .voci.filter(v => v.tipo === 'pausa').map(SessioneStudio.chiave)""")
    ok(len(chiavi) >= 2 and len(set(chiavi)) == len(chiavi), 'sessione nuova: ogni pausa ha la sua chiave (%r)' % chiavi)
    ok(not perr, 'nessun errore di pagina (%r)' % perr[:2])
    b.close()
srv.shutdown()
print('U-193: %d controlli falliti' % len(err) if err else 'TUTTO OK U-193 seconda pausa')
raise SystemExit(1 if err else 0)
