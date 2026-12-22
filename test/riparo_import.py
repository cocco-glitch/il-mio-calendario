"""22/12/2026, caccia ai difetti, C-12: un backup importato parte da solo verso Drive (prima restava qui fino alla modifica dopo, con il pallino «ok»).
Vale per «Unisci», «Ripristina tutto» e «Prendi da Claude». Simulati: Google e Drive (test/drive_finto.py). Dati inventati."""
import json, sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, tutto_su, sync, vede
srv, base = servi('dist'); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
FILE = "(recs) => [new File([JSON.stringify({ formato: 'il-mio-calendario', records: recs, esportatoIl: '2026-12-01T10:00:00Z' })], 'b.json', { type: 'application/json' })]"
def importa(pg, come, bottone, recs):
    pg.evaluate("async ([c, r]) => { await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined'); await caricaChunk('backup.js', () => typeof Backup !== 'undefined'); void Backup[c]((%s)(r)); }" % FILE, [come, recs])
    pg.get_by_role('button', name=bottone, exact=True).click()
app = lambda id, t: {'id': id, 'type': 'appunto', 'updatedAt': 1700000000000, 'titolo': t, 'testo': ''}
with sync_playwright() as p:
    b = p.chromium.launch(); d = Drive(); a = dispositivo(b, base, d); tutto_su(a); a.wait_for_function("() => Drive.stato.sync === 'ok'", timeout=15000)
    for come, bottone, id in (('importa', 'Unisci', 'b1'), ('importa', 'Ripristina tutto', 'b2'), ('prendi', 'Unisci', 'b3')):
        importa(a, come, bottone, [app(id, 'dal backup')]); a.wait_for_function("id => !!Stato.prendi(id)", arg=id, timeout=8000)
        a.wait_for_function("() => Drive.stato.sync !== 'ok'", timeout=5000); a.wait_for_function("() => Drive.stato.sync === 'ok'", timeout=15000)
        ok(id in d.record(), 'C-12 %s, «%s»: arriva su Drive da solo' % (come, bottone))
    ok(not a.errori, 'nessun errore di pagina %s' % a.errori[:2]); b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
