"""«Solo mancanti o eliminati» su un dispositivo vuoto prima della prima sync (22/12/2026, ok dell'utente via B). Prima ogni elemento rimesso prendeva
la data di adesso: un backup vecchio vinceva sui dati più nuovi di Drive e li sovrascriveva anche lì, per ogni tipo.
- M1 foglio vero (Altro › I miei dati › importa) e due dispositivi con un Drive finto: ciò che su Drive è più nuovo resta, qui e su Drive;
- M2 ciò che è solo nel backup torna e sale su Drive; M3 eliminato su un altro dispositivo dopo il backup: dopo la prima sync resta eliminato, e ripetendo
  «Solo mancanti» torna e resta, anche sull'altro; M4 eliminato qui (c'è la lapide): torna al primo colpo, come prima; M5 «Ripristina tutto» non cambia;
- M6 l'altro dispositivo ha l'orologio avanti di un'ora: «Ripristina tutto» e «Solo mancanti» sopra un'eliminazione restano anche dopo la sync.
Dati sintetici. Simulati: Google Drive e accesso (test/sync.py)."""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
src = open(os.path.join(QUI, 'sync.py'), encoding='utf8').read(); FINTO = src[src.index('FINTO = r"""') + 12:]; FINTO = FINTO[:FINTO.index('"""')]
T = 1764579600000   # 01/12/2025: data del backup, vecchia per qualunque orologio
memoria = lambda voci, t: {'id': 'mem-cr-x', 'type': 'memoria', 'er': 'carta:x', 'updatedAt': t, 'd': 5, 's': 10, 'due': '2025-12-20', 'ultimo': voci[-1][0], 'n': len(voci), 'lapsi': 0, 'log': voci}
V = [['2025-11-01', 3, None, 5], ['2025-11-04', 3, None, 6]]; N = V + [['2025-12-05', 1, None, 7], ['2025-12-06', 3, None, 8], ['2025-12-09', 3, None, 9]]
ap = lambda i, testo, t, **x: {'id': i, 'type': 'appunto', 'titolo': i, 'testo': testo, 'updatedAt': t, **x}
BACKUP = [memoria(V, T), ap('ap-nuovo', 'vecchio', T), ap('ap-solo', 'solo nel backup', T), ap('ap-via', 'eliminato altrove', T), {'id': 'tk-x', 'type': 'task', 'titolo': 'Ripasso', 'fatto': False, 'priorita': 0, 'updatedAt': T}]
SU = [memoria(N, T + 9e8), ap('ap-nuovo', 'nuovo', T + 9e8), ap('ap-via', 'eliminato altrove', T + 9e8, deleted=True), {'id': 'tk-x', 'type': 'task', 'titolo': 'Ripasso', 'fatto': True, 'priorita': 0, 'updatedAt': T + 9e8}]

with sync_playwright() as p:
    b = p.chromium.launch(); drive = {'files': {}, 'next': 1, 'log': []}
    def acceso(nome):
        ctx = b.new_context(bypass_csp=True, service_workers='block', viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome')
        for u in ('**/accounts.google.com/**', '**/apis.google.com/**'): ctx.route(u, lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
        pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append(nome + ' pageerror: ' + str(e)))
        pg.add_init_script('window.__drive = ' + json.dumps(drive) + ';' + FINTO); pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar'); return pg
    def sync(x):
        x.evaluate("d => { Object.assign(window.__drive, d); }", drive); x.evaluate("() => Drive.sincronizza(true)"); x.wait_for_function("() => Drive.stato.sync === 'ok'")
        d = x.evaluate("() => window.__drive"); drive.update(files=d['files'], next=d['next'])
    def importa(x, scelta):
        x.evaluate("async () => { await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined'); await caricaChunk('backup.js', () => typeof Backup !== 'undefined'); }")
        x.evaluate("t => { window.__fatto = Backup.importa([new File([t], 'backup.json', { type: 'application/json' })]).then(() => 1); }", json.dumps({'app': 'il-mio-calendario', 'schemaVersion': x.evaluate('() => SCHEMA_DATI'), 'records': BACKUP}))
        x.get_by_role('button', name=scelta).click(); x.evaluate("() => window.__fatto")
    leggi = lambda x: x.evaluate("() => { const g = i => { const r = Stato.rec.get(i); return r && (r.deleted ? 'eliminato' : r.type === 'memoria' ? r.n : r.type === 'task' ? r.fatto : r.testo); }; return ['mem-cr-x', 'ap-nuovo', 'tk-x', 'ap-solo', 'ap-via'].map(g); }")
    A = acceso('A'); A.evaluate("rs => Stato.unisci(rs)", SU); sync(A)
    B = acceso('B'); ok(B.evaluate("() => !Stato.rec.has('mem-cr-x')"), 'M1 dispositivo B vuoto, mai sincronizzato')
    importa(B, 'Solo mancanti o eliminati'); prima = leggi(B); sync(B); sync(A); b1, a1 = leggi(B), leggi(A)
    ok(prima == [2, 'vecchio', False, 'solo nel backup', 'eliminato altrove'], 'M1 prima della sync B ha il backup intero (%s)' % prima)
    ok(b1[:3] == a1[:3] == [5, 'nuovo', True], 'M1 dopo la sync ripassi, appunto e attività più nuovi di Drive restano, qui e sull’altro (B %s, A %s)' % (b1[:3], a1[:3]))
    ok(b1[3] == a1[3] == 'solo nel backup', 'M2 ciò che era solo nel backup torna e arriva anche ad A (%s, %s)' % (b1[3], a1[3]))
    ok(b1[4] == a1[4] == 'eliminato', 'M3 eliminato altrove dopo il backup: dopo la prima sync resta eliminato (%s, %s)' % (b1[4], a1[4]))
    importa(B, 'Solo mancanti o eliminati'); sync(B); sync(A); b2, a2 = leggi(B), leggi(A)
    ok(b2 == a2 == [5, 'nuovo', True, 'solo nel backup', 'eliminato altrove'], 'M3 ripetuto dopo la sync: torna e resta sui due, il resto non cambia (B %s, A %s)' % (b2, a2))
    B.evaluate("() => Stato.elimina('ap-solo')"); importa(B, 'Solo mancanti o eliminati'); sync(B); sync(A)
    ok(leggi(B)[3] == leggi(A)[3] == 'solo nel backup', 'M4 eliminato qui: torna al primo colpo')
    importa(B, 'Ripristina tutto'); sync(B); sync(A); b3, a3 = leggi(B), leggi(A)
    ok(b3 == a3 == [2, 'vecchio', False, 'solo nel backup', 'eliminato altrove'], 'M5 «Ripristina tutto» riporta il backup sui due, come prima (B %s, A %s)' % (b3, a3))
    # M6: A salva ed elimina con l'orologio avanti di un'ora
    AVANTI = "async () => { const vero = Date.now; Date.now = () => vero() + 36e5; try { const a = Stato.rec.get('ap-nuovo'); a.testo = 'orologio avanti'; await Stato.salva(a); const i = imp(); i.tema = 'scuro'; await Stato.salva(i); Stato.elimina('ap-solo'); } finally { Date.now = vero; } }"
    tema = lambda x: x.evaluate("() => imp().tema"); copia = B.evaluate("() => JSON.parse(JSON.stringify(imp()))"); BACKUP.append(copia)
    A.evaluate(AVANTI); sync(A); sync(B); ok(leggi(B)[1] == 'orologio avanti' and leggi(B)[3] == 'eliminato' and tema(B) == 'scuro', 'M6 B riceve ciò che A ha salvato con l’orologio avanti')
    importa(B, 'Solo mancanti o eliminati'); sync(B); sync(A); sync(B); b4, a4 = leggi(B), leggi(A)
    ok(b4[3] == a4[3] == 'solo nel backup' and b4[1] == a4[1] == 'orologio avanti', 'M6 «Solo mancanti»: l’eliminato torna e resta, il resto non cambia (B %s, A %s)' % (b4, a4))
    importa(B, 'Ripristina tutto'); sync(B); sync(A); sync(B); b5, a5 = leggi(B), leggi(A)
    ok(b5 == a5 == b3 and tema(B) == tema(A) == copia['tema'], 'M6 «Ripristina tutto» resta sui due anche se A aveva l’orologio avanti (B %s %s, A %s %s)' % (b5, tema(B), a5, tema(A)))
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI: %s' % (len(err), err)))
raise SystemExit(1 if err else 0)
