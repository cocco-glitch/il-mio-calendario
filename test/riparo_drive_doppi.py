"""22/12/2026, caccia ai difetti, C-3: su Drive c'è un solo dati.json per tutti i dispositivi, e se si sdoppia si ricompone da solo senza eliminare niente.
- A tolto da Drive: due dispositivi non ne creano uno a testa; B nel cestino di Drive: chi era aperto e chi è nuovo si ritrovano, con i dati del file cestinato;
- C primo accesso insieme (due file e due cartelle dell'app); D separati da prima (due file, uno per dispositivo): si uniscono, quello in più si rinomina;
- E un doppione cambiato mentre si uniscono i dati non si rinomina e si riprende alla sync dopo; F anche la cartella del ponte è una sola.
Simulati: Google e Drive (test/drive_finto.py: una DELETE fa fallire il test). Dati inventati."""
import json, sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, a_mano, crea, vede
srv, base = servi('dist'); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def giri(l, n=2):
    s = None
    for _ in range(n):
        for x in l: s = sync(x)
    return s
def riapri(pg): pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => Drive.stato.sync === 'ok'", timeout=20000); a_mano(pg)
with sync_playwright() as p:
    b = p.chromium.launch(); due = lambda: [dispositivo(b, base, d), dispositivo(b, base, d)]
    def fine(l, t):
        ok(not sum((x.errori for x in l), []), t + ' nessun errore di pagina %s' % sum((x.errori for x in l), [])[:2]); [x.context.close() for x in l]
    d = Drive(); l = a, c = due(); a_mano(a); a_mano(c); crea(a, 'a1', 'uno'); giri(l)
    for x in d.nomi('dati.json'): del d.f[x['id']]
    crea(a, 'a2', 'di A'); crea(c, 'c2', 'di C'); giri(l)
    ok(len(d.nomi('dati.json')) == 1 and vede(a, 'c2') == 'di C' and vede(c, 'a2') == 'di A' and vede(c, 'a1') == 'uno', 'A dati.json tolto da Drive: un file solo (%d) e tutti vedono tutto' % len(d.nomi('dati.json'))); fine(l, 'A')

    d = Drive(); a = dispositivo(b, base, d); a_mano(a); crea(a, 'a1', 'uno'); giri([a]); v = d.nomi('dati.json')[0]
    j = json.loads(v['body']); j['records'].append({'id': 'z9', 'type': 'appunto', 'updatedAt': 1700000000000, 'titolo': 'solo nel file cestinato', 'testo': ''}); v['body'] = json.dumps(j); d._tocca(v); v['trashed'] = True
    c = dispositivo(b, base, d); a_mano(c); crea(a, 'a2', 'di A'); sync(a); crea(c, 'c2', 'di C'); l = [a, c]; giri(l)
    ok(len(d.nomi('dati.json')) == 1 and vede(a, 'c2') == 'di C' and vede(c, 'a1') == 'uno' and vede(c, 'a2') == 'di A', 'B dati.json nel cestino: il dispositivo aperto e quello nuovo si ritrovano')
    ok(vede(c, 'z9') == 'solo nel file cestinato' and v['trashed'] and v['name'] == 'dati.json', 'B ciò che era solo nel file cestinato è recuperato; il file resta dov\'era'); fine(l, 'B')

    d = Drive(); l = a, c = due(); a_mano(a); a_mano(c); crea(a, 'a1', 'di A'); crea(c, 'c1', 'di C')
    for x in l: x.evaluate('() => { window.__p = Drive.sincronizza(false); }')
    for x in l: x.evaluate('() => window.__p')
    giri(l); [riapri(x) for x in l]; giri(l)
    ok(len(d.nomi('dati.json')) == 1 and vede(a, 'c1') == 'di C' and vede(c, 'a1') == 'di A', 'C primo accesso insieme: file %d, cartelle dell\'app %d, tutti vedono tutto' % (len(d.nomi('dati.json')), len(d.nomi('Calendario personale'))))
    ok(a.evaluate("() => Drive.idCartella('app')") == c.evaluate("() => Drive.idCartella('app')"), 'C la stessa cartella per tutti e due'); fine(l, 'C')

    d = Drive(); l = a, c = due(); a_mano(a); a_mano(c); crea(a, 'a1', 'di A'); giri(l); v = d.nomi('dati.json')[0]; altra = d._tocca({'id': 'app2', 'name': 'Calendario personale', 'mimeType': 'application/vnd.google-apps.folder', 'parents': ['root']}); d.f['app2'] = altra
    d.f['dati2'] = d._tocca({'id': 'dati2', 'name': 'dati', 'mimeType': 'application/vnd.google-apps.folder', 'parents': ['app2']}); d.f['doppio'] = d._tocca({'id': 'doppio', 'name': 'dati.json', 'mimeType': 'application/json', 'parents': ['dati2'], 'body': v['body']})
    c.evaluate("() => { localStorage.setItem('imc-idDati', '\"doppio\"'); }"); j = json.loads(v['body']); j['records'].append({'id': 'c9', 'type': 'appunto', 'updatedAt': 1700000000000, 'titolo': 'di C, separato', 'testo': ''}); d.f['doppio']['body'] = json.dumps(j); d._tocca(d.f['doppio'])
    cambia = [1]
    def durante(m, u, x):   # E: C scrive ancora sul doppione mentre A lo sta unendo
        if cambia and m == 'PATCH' and u.startswith('/upload/') and 'c9' in x: cambia.clear(); d._tocca(d.f['doppio'])
    d.prima = durante; riapri(a); d.prima = None; ok(vede(a, 'c9') == 'di C, separato' and d.f['doppio']['name'] == 'dati.json', 'E doppione cambiato nel frattempo: dati uniti, non ancora rinominato (%s, %s)' % (vede(a, 'c9'), d.f['doppio']['name']))
    ok('più file' in a.evaluate("() => [...document.querySelectorAll('.avviso')].map(x => x.textContent).join('|')"), 'D l\'unione si dice')
    riapri(a); ok(d.f['doppio']['name'].startswith('dati-unito-') and 'body' in d.f['doppio'], 'D il file in più è rinominato, non eliminato (%s)' % d.f['doppio']['name'])
    riapri(c); crea(c, 'c3', 'dopo'); giri(l); ok(vede(a, 'c3') == 'dopo' and vede(c, 'a1') == 'di A' and len(d.nomi('dati.json')) == 1, 'D separati da prima: di nuovo insieme')
    IMG = 'data:image/png;base64,QUJDREVG'; rif = c.evaluate('s => Allegati.rifDi(s)', IMG)   # D-13: un'immagine rimasta nella seconda cartella dell'app
    d.f['img2'] = d._tocca({'id': 'img2', 'name': rif.split(':')[1] + '.img', 'mimeType': 'text/plain', 'parents': ['app2'], 'body': IMG}); ok(a.evaluate('r => Allegati.risolvi(r)', rif) == IMG, 'D-13 l\'immagine nella seconda cartella si trova')
    a.evaluate("() => Drive.sottocartella('ponte')"); d.f['ponte2'] = d._tocca({'id': 'ponte2', 'name': 'ponte', 'mimeType': 'application/vnd.google-apps.folder', 'parents': [a.evaluate("() => Drive.idCartella('app')")]})
    c.evaluate("() => { const x = JSON.parse(localStorage['imc-cartelle']); x.ponte = 'ponte2'; localStorage['imc-cartelle'] = JSON.stringify(x); }"); riapri(c)
    ok(c.evaluate("() => Drive.sottocartella('ponte')") == a.evaluate("() => Drive.sottocartella('ponte')"), 'F una sola cartella del ponte'); fine(l, 'D'); b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
