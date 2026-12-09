"""D10 (U-059, scelta dell'utente 09/12): un solo archivio di testo libero. Le Note di Altro diventano appunti con una migrazione
idempotente (titolo, testo e tag conservati, la nota resta intatta), la sezione Note sparisce, «Note» porta agli Appunti e il «+»
crea un appunto. La nota del giorno resta quella della migrazione N1 (ap-giorno-<data>)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

SEMI = """() => {
  const n = (id, titolo, testo, tag, giorno) => Stato.salva({ id, type: 'nota', updatedAt: 0, titolo, testo, tag, giorno }, true);
  n('nt-a', 'Lista libri', 'Kandel\\nGuyton', ['uni', 'letture']);
  n('nt-b', '', 'solo testo senza titolo', []);
  n('nt-c', '', '', []);                       // vuota: niente appunto
  n('nt-d', 'Diario', 'giornata buona', [], '2026-11-20');
  const via = { id: 'nt-e', type: 'nota', updatedAt: 1, titolo: 'Eliminata', testo: 'x', tag: [], deleted: true }; Stato.salva(via, true);
}"""
APPUNTI = "() => Stato.tutti('appunto').map(a => [a.id, a.titolo, a.testo, a.creato]).sort()"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 360, 'height': 800}); pg.on('pageerror', lambda e: js.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate(SEMI)
    pg.evaluate("() => eseguiMigrazioni()"); pg.wait_for_timeout(200)
    ap = {x[0]: x for x in pg.evaluate(APPUNTI)}
    a = ap.get('ap-nota-nt-a')
    ok(bool(a) and a[1] == 'Lista libri' and 'Kandel\nGuyton' in a[2] and '#uni #letture' in a[2], 'nota con titolo e tag → appunto con lo stesso testo e i tag in fondo (%s)' % (a,))
    attesa = pg.evaluate("ymd(new Date(Stato.prendi('nt-a').updatedAt))")
    ok(bool(a) and a[3] == attesa, 'la data di creazione è quella dell\'ultima modifica della nota (%s = %s)' % (a and a[3], attesa))
    bb = ap.get('ap-nota-nt-b')
    ok(bool(bb) and bb[1] and 'solo testo' in bb[2], 'nota senza titolo → appunto con un titolo (%s)' % (bb,))
    ok('ap-nota-nt-c' not in ap and 'ap-nota-nt-e' not in ap, 'nota vuota ed eliminata non diventano appunti')
    ok('ap-giorno-2026-11-20' in ap and 'ap-nota-nt-d' not in ap, 'la nota del giorno resta l\'appunto del giorno (N1), senza doppione')
    ok(pg.evaluate("Stato.prendi('nt-a') && !Stato.prendi('nt-a').deleted"), 'la nota originale resta intatta (migrazione reversibile)')
    prima = len(ap)
    pg.evaluate("() => eseguiMigrazioni()"); pg.wait_for_timeout(100)
    ok(len(pg.evaluate(APPUNTI)) == prima, 'idempotente: una seconda volta nessun appunto in più (%d)' % prima)
    # interfaccia: niente sezione Note, «Note» porta agli Appunti, il «+» crea un appunto
    pg.evaluate("UI.altroSez = ''; vai('altro')"); pg.wait_for_timeout(200)
    ok(pg.locator('.tessera-altro', has_text='Note').count() == 0, 'Altro: niente tessera «Note»')
    pg.evaluate("vai('note')"); pg.wait_for_timeout(200)
    ok(pg.evaluate("UI.scheda") == 'appunti', '«Note» (comando, assistente, vecchio stato) apre gli Appunti (%s)' % pg.evaluate("UI.scheda"))
    ok(pg.locator('text=Lista libri').count() >= 1, 'negli Appunti c\'è la nota migrata')
    voci = pg.evaluate("MenuLungo.nuovo().map(v => v.t)")
    ok('Nota' not in voci and 'Appunto' in voci, 'il «+» tenuto premuto offre Appunto, non Nota (%s)' % voci)
    ok(pg.evaluate("typeof apriNota") == 'undefined', 'l\'editor delle note non c\'è più (un solo editor di testo libero)')
    pg.evaluate("vai('cerca'); UI.q = 'Guyton'; disegna()"); pg.wait_for_timeout(300)
    ok(pg.locator('text=/^Note ·/').count() == 0, 'Cerca: niente gruppo «Note» separato')
    ok(not js, 'nessun errore JS: %s' % js[:2])
    b.close()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
