"""22/12/2026, caccia ai difetti, C-12 e C-8: un backup importato parte da solo verso Drive (prima restava qui fino alla modifica dopo, con il pallino «ok»).
Vale per «Unisci», «Ripristina tutto» e «Prendi da Claude».
C-8: un backup di un altro account chiede; «come miei» arriva su tutti i dispositivi, «solo i miei» lascia fuori gli altri, Annulla non tocca niente; e un
record altrui già qui non fa più ripartire il file intero a ogni apertura. Simulati: Google e Drive (test/drive_finto.py). Dati inventati."""
import json, sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, tutto_su, sync, a_mano, vede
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
    c = dispositivo(b, base, d); tutto_su(c); X = {'acc': 'vecchio@example.com'}
    importa(a, 'importa', 'Annulla', [{**app('x0', 'altrui'), **X}]); a.wait_for_function("() => !document.querySelector('.dialogo')", timeout=5000); ok(vede(a, 'x0') is None, 'C-8 Annulla: niente importato')
    importa(a, 'importa', 'Importa come miei', [{**app('x1', 'altrui'), **X}, {'id': 'dev-x', 'type': 'dispositivo', 'updatedAt': 5, 'nome': 'suo', **X}]); a.get_by_role('button', name='Unisci', exact=True).click(); a.wait_for_function("() => !!Stato.prendi('x1')", timeout=8000); tutto_su(a); sync(c)
    ok(vede(c, 'x1') == 'altrui' and vede(a, 'dev-x', 'nome') is None, 'C-8 «Importa come miei»: arriva anche sull\'altro dispositivo, senza i dispositivi dell\'altro account')
    importa(a, 'importa', 'Solo quelli già miei', [{**app('x2', 'altrui'), **X}, app('x3', 'mio')]); a.get_by_role('button', name='Unisci', exact=True).click(); a.wait_for_function("() => !!Stato.prendi('x3')", timeout=8000); ok(vede(a, 'x2') is None, 'C-8 «Solo quelli già miei»: gli altri restano fuori')
    a.evaluate("r => { Stato.unisci([r], 'ripristina'); }", {**app('y1', 'rimasto da prima'), **X}); tutto_su(a); su = lambda: len([l for l in d.log if l.startswith('PATCH /upload')]); FERMO = "() => Drive.stato.sync === 'ok'"
    def riapri(): a.reload(); a.wait_for_selector('.tabbar'); a.wait_for_function(FERMO, timeout=20000); a_mano(a); sync(a)
    dj = d.nomi('dati.json')[0]; riapri(); tutto_su(a); v = dj['body']; riapri(); ok(dj['body'] == v, 'C-8 record altrui già qui: riaprendo senza modifiche il file non riparte')
    ok(not (a.errori + c.errori), 'nessun errore di pagina %s' % (a.errori + c.errori)[:2]); b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
