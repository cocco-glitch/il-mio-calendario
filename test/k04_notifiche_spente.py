# K-04 (09/12): spegnere le notifiche o generare un codice nuovo non fermava quelle già programmate su ntfy (fino a 72 h):
# arrivavano lo stesso. E l'annullamento di una notifica tolta usava un sequence_id diverso da quello di invio, quindi sul
# telefono non la sostituiva. Ora: stessa chiave (sequence_id) per invio e annullamento; spegnere annulla le programmate;
# il codice nuovo le annulla sul vecchio codice. Server ntfy finto (route), nessuna rete.
import os, json, http.server
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
QUI = os.path.dirname(os.path.abspath(__file__))
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(os.path.join(QUI, '..', 'dist'))
srv.RequestHandlerClass.log_message = lambda *a: None
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []; perr = []; posta = []; c_base = [0]
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def ntfy(r):
    if r.request.method == 'POST':
        try: posta.append(json.loads(r.request.post_data or '{}'))
        except ValueError: posta.append({'illeggibile': r.request.post_data})   # una notifica malformata conta e si vede, non sparisce
    r.fulfill(status=200, body='{}', headers={'Access-Control-Allow-Origin': '*'})
EVENTO = """() => { const d = new Date(); d.setDate(d.getDate() + 1); d.setHours(12, 0, 0, 0); const p2 = n => String(n).padStart(2, '0');
  const dt = x => x.getFullYear() + '-' + p2(x.getMonth() + 1) + '-' + p2(x.getDate()) + 'T' + p2(x.getHours()) + ':' + p2(x.getMinutes());
  Stato.salva({ id: 'ev-k04', type: 'evento', updatedAt: 0, titolo: 'Visita K04', inizio: dt(d), fine: dt(new Date(+d + 3600000)), tuttoIlGiorno: false, promemoria: [30] }, true); }"""
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://ntfy.sh/**', ntfy)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("performance.setResourceTimingBufferSize(5000)")
    NTFY = "() => performance.getEntriesByType('resource').filter(e => e.name.startsWith('https://ntfy.sh')).length"
    quante = lambda: pg.evaluate(NTFY)
    def attendi_ntfy(n):
        pg.wait_for_function("n => (%s)() >= n" % NTFY, arg=n, timeout=10000)
        for _ in range(50):   # la cattura Python (route) arriva dopo il contatore della pagina: si lascia girare il ciclo degli eventi
            if len(posta) >= n - c_base[0]: break
            pg.evaluate('1')
    pg.evaluate("UI.altroSez='calendario'; vai('altro')")
    riga = pg.locator('.card', has_text='Notifiche sul telefono').locator('.widget-riga', has_text='Notifiche sul telefono')
    for _ in range(3):   # un ridisegno subito dopo vai('altro') può nascondere la riga per un attimo (visto 1 volta su 4 in gruppo)
        try: riga.locator('input').check(force=True); break
        except Exception: riga.wait_for()
    pg.wait_for_function("() => imp().ntfy === true && !!imp().ntfyTopic")
    topic1 = pg.evaluate("imp().ntfyTopic")
    pg.evaluate(EVENTO)
    pg.evaluate("() => Notifiche.allinea()")
    inv = [m for m in posta if m.get('topic') == topic1 and m.get('title') != '✕ Annullato' and 'delay' in m]
    ok(len(inv) >= 1, 'promemoria programmato sul codice (%d)' % len(inv))
    seq = {m['sequence_id'] for m in inv}
    posta.clear(); c0 = quante(); c_base[0] = c0
    # 1) spegnere dall'interfaccia annulla le programmate, con la stessa chiave
    riga.locator('input').uncheck(force=True)
    pg.wait_for_function("() => imp().ntfy === false && Stato.tutti('notifica').length === 0")
    attendi_ntfy(c0 + len(inv))
    pg.locator('.avviso', has_text='Notifiche spente').first.wait_for(timeout=5000)
    ann = [m for m in posta if m.get('title') == '✕ Annullato']
    ok(len(ann) == len(inv) and {m['sequence_id'] for m in ann} == seq and all(m.get('topic') == topic1 for m in ann),
       'spente: ogni programmata annullata sullo stesso sequence_id (%d di %d)' % (len(ann), len(inv)))
    ok(pg.locator('.avviso', has_text='Notifiche spente').count() >= 1, 'avviso «Notifiche spente»')
    # 2) codice nuovo: annulla sul vecchio
    posta.clear()
    riga.locator('input').check(force=True)
    pg.wait_for_function("() => imp().ntfy === true")
    pg.evaluate("() => Notifiche.allinea()")
    inv2 = [m for m in posta if m.get('title') != '✕ Annullato' and 'delay' in m]
    seq2 = {m['sequence_id'] for m in inv2}
    posta.clear(); c0 = quante(); c_base[0] = c0
    pg.get_by_role('button', name='Nuovo codice', exact=True).click()
    pg.get_by_role('button', name='Genera nuovo codice').click()
    pg.wait_for_function("(t) => imp().ntfyTopic !== t", arg=topic1)
    attendi_ntfy(c0 + len(inv2))
    ann2 = [m for m in posta if m.get('title') == '✕ Annullato']
    ok(len(inv2) >= 1 and {m['sequence_id'] for m in ann2} == seq2 and all(m.get('topic') == topic1 for m in ann2),
       'codice nuovo: le programmate annullate sul vecchio codice (%d di %d)' % (len(ann2), len(inv2)))
    # 3) un evento tolto da attive: l'annullamento sostituisce la stessa notifica
    posta.clear()
    pg.evaluate("() => Notifiche.allinea()")
    inv3 = {m['sequence_id'] for m in posta if m.get('title') != '✕ Annullato' and 'delay' in m}
    posta.clear()
    pg.evaluate("() => { Stato.elimina('ev-k04'); return Notifiche.allinea(); }")
    ann3 = {m['sequence_id'] for m in posta if m.get('title') == '✕ Annullato'}
    ok(len(ann3) == 1 and ann3 <= inv3, 'evento eliminato: il suo promemoria annullato sullo stesso sequence_id dell\'invio (%r in %r)' % (ann3, inv3))
    ok(not perr, 'nessun errore di pagina (%r)' % perr[:2])
    b.close()
srv.shutdown()
print('K-04: %d controlli falliti' % len(err) if err else 'TUTTO OK K-04 notifiche spente')
raise SystemExit(1 if err else 0)
