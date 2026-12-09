# U-079 (09/12): «Riduci il tempo» (e «Già studiato», «Sostituisci attività») mette in pausa la sessione per la modifica;
# chiudendo il foglio senza salvare (Annulla o Esc) la sessione restava in pausa. Ora riparte, timer compreso,
# se prima correva; se era già in pausa resta in pausa; dopo «Ricomponi» resta com'era (in pausa).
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
IMPOSTA = """async () => {
  await caricaMotoreStudio();
  for (const r of Stato.tutti('sessioneora')) Stato.elimina(r.id);
  Stato.salva({ id: 'sor-u079', type: 'sessioneora', updatedAt: 0, inizio: Date.now(), minuti: 50, obiettivo: 'ordinaria', pref: { quiz: true, carte: true, appunti: true }, voci: [
    { tipo: 'scheda', id: 'x1', scelta: 'a', titolo: 'Studio A', sotto: 'Leggi', metodo: 'fonte', livello: 5, min: 20 },
    { tipo: 'scheda', id: 'x2', scelta: 'b', titolo: 'Studio B', sotto: 'Leggi', metodo: 'fonte', livello: 5, min: 20 }] }, true);
  Timer.avvia({ titolo: 'Studia ora · prova', durata: 50, sessioneOra: 'sor-u079' });
  await StudiaOra.inizia(0); StudiaOraUI.sessione();
}"""
in_pausa = "() => StudiaOra.leggi().pausaDal !== undefined"
def attendi(pg, cond):
    try: pg.wait_for_function(cond, timeout=5000)
    except Exception: pass
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800})
    pg = ctx.new_page(); pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate(IMPOSTA)
    ok(not pg.evaluate(in_pausa), 'la sessione corre (voce A avviata)')
    # 1) Riduci il tempo → Esc
    pg.get_by_role('button', name='Riduci il tempo', exact=True).click()
    pg.get_by_role('button', name='Ricomponi la parte rimanente').wait_for()
    ok(pg.evaluate(in_pausa), 'aperto «Riduci il tempo»: sessione in pausa')
    pg.keyboard.press('Escape')
    attendi(pg, "() => StudiaOra.leggi().pausaDal === undefined")
    ok(not pg.evaluate(in_pausa) and not pg.evaluate('Timer.inPausa()'), 'Esc su «Riduci il tempo»: sessione e timer ripartono')
    ok(pg.evaluate('StudiaOra.leggi().attiva') == 0, 'riparte la stessa voce (A)')
    # 2) Già studiato → Annulla
    pg.get_by_text('Modifica una sola attività').click()
    pg.get_by_role('button', name='Già studiato', exact=True).click()
    pg.get_by_role('button', name='Escludi attività').wait_for()
    ok(pg.evaluate(in_pausa), 'aperto «Già studiato»: sessione in pausa')
    pg.locator('.foglio-testa button.btn-testo').last.click()
    attendi(pg, "() => StudiaOra.leggi().pausaDal === undefined")
    ok(not pg.evaluate(in_pausa), 'Chiudi (testata) su «Già studiato»: la sessione riparte')
    # 3) già in pausa prima → resta in pausa
    pg.get_by_role('button', name='Pausa sessione', exact=True).click()
    attendi(pg, in_pausa)
    pg.get_by_role('button', name='Riduci il tempo', exact=True).click()
    pg.get_by_role('button', name='Ricomponi la parte rimanente').wait_for()
    pg.keyboard.press('Escape')
    pg.get_by_role('button', name='Riprendi sessione', exact=True).wait_for()
    ok(pg.evaluate(in_pausa), 'sessione già in pausa: dopo Esc resta in pausa')
    # 4) salvataggio: non si tocca il comportamento (resta in pausa, voce attiva tolta da Riduci)
    pg.get_by_role('button', name='Riprendi sessione', exact=True).click()
    attendi(pg, "() => StudiaOra.leggi().pausaDal === undefined")
    pg.get_by_role('button', name='Riduci il tempo', exact=True).click()
    pg.get_by_role('button', name='Ricomponi la parte rimanente').click()
    attendi(pg, "() => StudiaOra.leggi().minutiRimanenti !== undefined")
    ok(pg.evaluate('StudiaOra.leggi().minutiRimanenti') is not None and pg.evaluate(in_pausa), '«Ricomponi»: residuo salvato, sessione in pausa come prima')
    ok(not perr, 'nessun errore di pagina (%r)' % perr[:2])
    b.close()
srv.shutdown()
print('U-079: %d controlli falliti' % len(err) if err else 'TUTTO OK U-079 riduci annulla')
raise SystemExit(1 if err else 0)
