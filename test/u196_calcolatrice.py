# U-196 (09/12): calcolatrice del quiz.
# 1) «±» su un risultato in notazione esponenziale (1,5e+21) cambiava il segno dell'esponente (1,5e+(−21)) e dava un numero sbagliato.
# 2) «%» era sempre «diviso 100»: «50 + 10 %» dava 50,1. Come la calcolatrice dell'iPhone (modello dichiarato del pannello):
#    dopo + o − è la percentuale del numero prima (50 + 10 % = 55); dopo × e ÷ resta diviso 100 (50 × 10 % = 5).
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
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 800})
    pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("""async () => {
      await caricaChunk('quiz-calcolatrice.js', () => typeof Calcolatrice !== 'undefined');
      const d = document.createElement('div'); d.id = 'calc-prova'; document.body.prepend(d);
      window.__st = { espr: '', sopra: '', fatto: false, sci: false }; Calcolatrice.monta(d, window.__st);
    }""")
    def premi(*tasti):
        for t in tasti:
            pg.locator('#calc-prova .calc-tasto[aria-label="%s"]' % t).click()
    def azzera():
        canc = pg.locator('#calc-prova .calc-tasti:not(.calc-sci) .calc-tasto').first   # «AC», che diventa «⌫» mentre si scrive
        for _ in range(60):
            if not pg.evaluate('window.__st.espr'): break
            canc.click()
    schermo = lambda: pg.locator('#calc-prova .calc-schermo').inner_text()
    valore = lambda: pg.evaluate("Calcolo.valuta(window.__st.espr.replace(/−/g, '-'))")
    # 1) ± su un esponenziale: 3e7 × 5e13 = 1,5e+21
    premi('3', '0', '0', '0', '0', '0', '0', '0', 'Per', '5', '0', '0', '0', '0', '0', '0', '0', '0', '0', '0', '0', '0', '0', 'Uguale')
    ok(schermo() == '1,5e+21', 'risultato esponenziale (%s)' % schermo())
    premi('Cambia segno')
    ok(abs(valore() + 1.5e21) < 1e9, '«±» su 1,5e+21 dà −1,5e+21 (%r, espr %r)' % (valore(), pg.evaluate('window.__st.espr')))
    premi('Cambia segno')
    ok(abs(valore() - 1.5e21) < 1e9, 'di nuovo «±»: torna 1,5e+21 (%r)' % valore())
    # esponente negativo: 1 ÷ 3e10
    azzera(); premi('1', 'Diviso', '3', '0', '0', '0', '0', '0', '0', '0', '0', '0', '0', 'Uguale', 'Cambia segno')
    ok(abs(valore() + 1 / 3e10) < 1e-20, '«±» su 3,333333e−11 dà il negativo (%r)' % valore())
    # 2) percentuale
    azzera(); premi('5', '0', 'Più', '1', '0', 'Percento', 'Uguale')
    ok(schermo() == '55', '50 + 10 %% = 55 (%s)' % schermo())
    azzera(); premi('5', '0', 'Meno', '1', '0', 'Percento', 'Uguale')
    ok(schermo() == '45', '50 − 10 %% = 45 (%s)' % schermo())
    azzera(); premi('5', '0', 'Per', '1', '0', 'Percento', 'Uguale')
    ok(schermo() == '5', '50 × 10 %% = 5 (%s)' % schermo())
    azzera(); premi('1', '0', 'Percento')
    ok(abs(valore() - 0.1) < 1e-12, '10 %% da solo = 0,1 (%r)' % valore())
    ok(not perr, 'nessun errore di pagina (%r)' % perr[:2])
    b.close()
srv.shutdown()
print('U-196: %d controlli falliti' % len(err) if err else 'TUTTO OK U-196 calcolatrice')
raise SystemExit(1 if err else 0)
