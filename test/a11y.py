# U-112 (R15, 06/12/2026): la suite controllava i token di colore (aspetto.py), non i colori che il browser disegna davvero.
# Qui lo script dell'audit X3 (test/a11y_audit.js) gira sulle schermate vere a 360 px, nei temi chiaro e scuro, e misura:
# contrasto del testo CALCOLATO (colore effettivo su sfondo effettivo, trasparenze comprese; WCAG 1.4.3), bersagli < 24 px
# non distanziati (2.5.8), pagina che scorre in orizzontale. I difetti già noti (U-024, R13) sono a cricchetto: il numero può
# solo scendere; quando scende, si abbassa il tetto qui sotto nello stesso commit. Il fuoco nei modali è in r2_modali.py.
import os, http.server, threading, functools
from playwright.sync_api import sync_playwright
QUI = os.path.dirname(os.path.abspath(__file__))
RADICE = os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')
AUDIT = open(os.path.join(QUI, 'a11y_audit.js'), encoding='utf-8').read()
http.server.ThreadingHTTPServer.request_queue_size = 128
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=RADICE))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# tetti a cricchetto (misurati il 06/12/2026 sulla v0.80.0): somma sulle schermate e sui due temi
TETTO_CONTRASTO = 92   # cricchetto U-024 misurato il 06/12 (v0.80.0, 2 giri uguali): si abbassa quando si correggono i colori, non si alza
TETTO_BERSAGLI = 0     # WCAG 2.5.8: nessun bersaglio < 24 px senza spazio intorno
TAG = """(() => { const o = EventTarget.prototype.addEventListener; EventTarget.prototype.addEventListener = function (t, f, op) {
  if (this instanceof Element && /^(click|pointerdown|pointerup|touchstart|touchend|mousedown|mouseup)$/.test(t)) (this.__clic = this.__clic || new Set()).add(t);
  return o.call(this, t, f, op); }; })();"""
PULISCI = "document.querySelectorAll('.visore, .foglio-sfondo, .dialogo-sfondo').forEach(d => { try { d.close && d.close(); } catch (_) {} d.remove(); }); document.querySelectorAll('.tendina-menu, .aiuto, .lungo-sfondo').forEach(x => x.remove())"
SCHERMATE = [
    ('oggi', "vai('oggi')", None),
    ('calendario mese', "UI.vista = 'mese'; vai('cal')", None),
    ('calendario agenda', "UI.vista = 'agenda'; vai('cal')", None),
    ('studio', "UI.studioSub = null; vai('studio')", None),
    ('appunti', "vai('appunti')", None),
    ('biblioteca', "vai('biblioteca')", None),
    ('altro', "UI.altroSez = null; vai('altro')", None),
    ('foglio evento', "vai('oggi'); apriEvento(undefined, undefined, { inizio: oggi() })", '.foglio-sfondo'),
    ('visore appunto', "vai('appunti'); apriAppunto()", '.visore'),
]
CONOSCIUTI = {}   # schermata/tema → numero, stampato per aggiornare i tetti

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={'width': 360, 'height': 740}, bypass_csp=True); ctx.add_init_script(TAG)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("Studio.pkPiani().length > 0")
    pg.evaluate("""() => { const g = ymd(oggi());
      Stato.salva({ id: 'a11y-e1', type: 'evento', updatedAt: 0, titolo: 'Lezione di psicologia', inizio: g + 'T10:00', fine: g + 'T12:00', tuttoIlGiorno: false, luogo: 'Aula 3' }, true);
      Stato.salva({ id: 'a11y-t1', type: 'task', updatedAt: 0, titolo: 'Comprare il libro', fatto: false, scadenza: g }, true);
      Appunti.salva({ id: 'a11y-a1', type: 'appunto', updatedAt: 0, titolo: 'Neurotrasmettitori', testo: 'Dopamina, serotonina', creato: g }); }""")
    tot_c = tot_b = 0
    for tema in ('chiaro', 'scuro'):
        pg.evaluate("t => { const i = imp(); i.tema = t; applicaTema(); }", tema)
        for nome, js, radice in SCHERMATE:
            pg.evaluate(PULISCI); pg.evaluate(js)
            pg.wait_for_function("document.querySelector('main') && document.querySelector('main').innerText.trim().length > 20 && document.getAnimations().every(a => a.playState !== 'running')", timeout=10000)
            if radice: pg.wait_for_selector(radice, timeout=8000)
            r = pg.evaluate(AUDIT, radice)
            if r.get('errore'): ok(False, '%s/%s: %s' % (tema, nome, r['errore'])); continue
            c = len(r['contrasto']); b = len([x for x in r['bersagli'] if not x['spaziato'] and not x['inline']])
            tot_c += c; tot_b += b; CONOSCIUTI['%s/%s' % (tema, nome)] = (c, b)
            ok(not r['overflowX'], '%s/%s: niente scorrimento orizzontale a 360 px (largo %d)' % (tema, nome, r['scrollW']))
            if c: print('        contrasto %s/%s: %s' % (tema, nome, '; '.join('%s «%s» %.2f<%.1f' % (x['el'], x['testo'], x['r'], x['soglia']) for x in r['contrasto'][:3])))
    pg.evaluate(PULISCI)
    print('        totale: contrasto %d, bersagli piccoli e vicini %d' % (tot_c, tot_b))
    if TETTO_CONTRASTO >= 0: ok(tot_c <= TETTO_CONTRASTO, 'testo sotto il contrasto AA (colori calcolati): %d, tetto %d (cricchetto U-024)' % (tot_c, TETTO_CONTRASTO))
    if TETTO_BERSAGLI >= 0: ok(tot_b <= TETTO_BERSAGLI, 'bersagli < 24 px non distanziati: %d, tetto %d' % (tot_b, TETTO_BERSAGLI))
    br.close()

print('TUTTO OK' if not err else '%d FAIL' % len(err))
