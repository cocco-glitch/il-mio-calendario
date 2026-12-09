# K-03 (09/12): il promemoria di un evento che cade negli orari silenziosi (predef. 23:00–07:30) slitta alla fine
# del silenzio. Prima il testo restava quello calcolato all'orario originale: evento alle 07:00 con preavviso di 30 min
# → notifica alle 07:30 con «tra 30 min», a evento già cominciato; e arrivava anche per eventi già finiti.
# Ora il testo si calcola sull'orario vero di invio. Un evento già finito alle 07:30 manda comunque il promemoria (scelta del
# silenzio già presa, test f1: «evento alle 23:30 → arriva alle 7:30»), ma con «era alle …».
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
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome')
    pg = ctx.new_page(); pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.clock.install(time='2026-12-09T20:00:00+01:00')
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    r = pg.evaluate("""() => {
      const cat = Stato.tutti('categoria')[0]?.id;
      const ev = (id, titolo, i, f, pr) => Stato.salva({ id, type: 'evento', updatedAt: 0, titolo, inizio: i, fine: f, tuttoIlGiorno: false, categoriaId: cat, promemoria: pr }, true);
      ev('ev-k03a', 'Sette K03', '2026-12-10T07:00', '2026-12-10T08:00', [30]);
      ev('ev-k03b', 'Settequarantacinque K03', '2026-12-10T07:45', '2026-12-10T09:00', [30]);
      ev('ev-k03c', 'Breve K03', '2026-12-10T07:00', '2026-12-10T07:20', [30]);
      ev('ev-k03d', 'Mezzogiorno K03', '2026-12-10T12:00', '2026-12-10T13:00', [30]);
      const imp = Stato.prendi('impostazioni') || {}; imp.ntfyTitoli = true; Stato.salva({ ...imp, id: 'impostazioni', type: 'impostazioni' }, true);
      const out = {};
      for (const n of Notifiche.calcola()) if (n.chiave.startsWith('ev:ev-k03')) { const t = new Date(n.at); out[n.chiave.split(':')[1]] = [String(t.getHours()).padStart(2, '0') + ':' + String(t.getMinutes()).padStart(2, '0'), n.testo]; }
      return out;
    }""")
    print('   ', r)
    a = r.get('ev-k03a')
    ok(a and a[0] == '07:30' and 'tra 30 min' not in a[1] and a[1].startswith('iniziato alle 07:00') and a[1].count('07:00') == 1, 'evento 07:00: notifica alle 07:30 che dice «iniziato», non «tra 30 min» (%r)' % (a,))
    b2 = r.get('ev-k03b')
    ok(b2 and b2[0] == '07:30' and 'tra 15 min' in b2[1], 'evento 07:45: notifica alle 07:30 con «tra 15 min» (%r)' % (b2,))
    c = r.get('ev-k03c')
    ok(c and c[0] == '07:30' and c[1] == 'era alle 07:00', 'evento 07:00–07:20 già finito alle 07:30: «era alle 07:00» (%r)' % (c,))
    d = r.get('ev-k03d')
    ok(d and d[0] == '11:30' and 'tra 30 min' in d[1], 'evento fuori dal silenzio: invariato, 11:30 «tra 30 min» (%r)' % (d,))
    ok(not perr, 'nessun errore di pagina (%r)' % perr[:2])
    b.close()
srv.shutdown()
print('K-03: %d controlli falliti' % len(err) if err else 'TUTTO OK K-03 promemoria e silenzio')
raise SystemExit(1 if err else 0)
