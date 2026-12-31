"""Intervento D (15/12/2026): niente si perde cambiando account o uscendo; le registrazioni audio vanno su Drive da sole.
In Chromium a 360 px, con Drive simulato (collegato, sottocartella, carica, sincronizza, logout) e una registrazione vera in IndexedDB
('imc-audio', 2 blocchi da 10 s).
- A Proteggi.soloQui conta 1 registrazione; «I miei dati» lo dice a parole e mostra l'interruttore «Audio su Drive» acceso.
- B caricaAudio: un file in «Lezioni audio» con nome e data della registrazione e tutti i blocchi; dopo, niente più «solo qui».
- C la registrazione cresce (3 blocchi): si ricarica sullo STESSO file (nessun doppione).
- D interruttore spento dal tocco: imp().audioSuDrive = false, nessun caricamento, «I miei dati» dice che è spento.
- G «Esci e cancella» con una registrazione solo qui: dialogo «Cose solo su questo dispositivo» che lo dice; Annulla → nulla cancellato, non esce.
- E cambio di account con la registrazione solo qui: si ferma prima di cancellare, l'errore nomina l'account precedente e cosa c'è;
    dati, registrazione e account del dispositivo restano.
- F caricata la registrazione, il cambio di account procede e svuota il dispositivo.
- H sincronizzazione vera (Drive finto di copia_pdf_drive.py: fetch e GIS simulati): la registrazione salvata finisce da sola in «Lezioni audio».
- nessun errore JS."""
import os, re, json
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, attesa, accedi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

METTI = """async ([id, nome, n, quando]) => {
  const d = await dbAudio(); await new Promise(ok => { const t = d.transaction(['reg', 'pezzi'], 'readwrite');
    for (let i = 0; i < n; i++) t.objectStore('pezzi').put(new Blob(['x'.repeat(1000 + i)], { type: 'audio/webm' }), id + '|' + String(i).padStart(6, '0'));
    const r = t.objectStore('reg'), q = r.get(id); q.onsuccess = () => r.put({ ...(q.result || {}), id, nome, tipo: 'audio/webm', n, quando }, id);
    t.oncomplete = () => { d.close(); ok(); }; });
}"""
REG = "async id => { const d = await dbAudio(); return new Promise(ok => { const q = d.transaction('reg').objectStore('reg').get(id); q.onsuccess = () => { d.close(); ok(q.result || null); }; }); }"
FINTI = """() => {
  window.__up = []; window.__uscito = false; window.__rompi = false;
  Drive.stato.email = 'a@x.it'; Drive.stato.sync = 'ok';
  Drive.sincronizza = async () => { Drive.stato.sync = 'ok'; };
  Drive.logout = () => { window.__uscito = true; };
  Drive.sottocartella = async n => 'cart-' + n;
  window.__ris = 0;   // come Drive: l'id si riserva prima (files/generateIds), poi il file nasce con quello; un id senza file risponde 404
  Drive.api = async p => { if (p === 'files/generateIds') return { ids: ['aud' + ++__ris] }; const x = __up.filter(x => p === 'files/' + x.id).pop(); if (!x) throw new Error('Drive 404: File not found'); return { size: String(x.peso) }; };
  Drive.scaricaBlob = async id => __by[id];
  Drive.carica = async (nome, parent, b, mime, idEs, idNuovo) => { if (__rompi) throw new Error('rete assente'); if (!idEs && !idNuovo) throw new Error('creato senza id riservato'); __up.push({ nome, parent, peso: b.size, idEs: idEs || null, id: idEs || idNuovo }); (window.__by ||= {})[idEs || idNuovo] = b; return idEs || idNuovo; };
}"""

with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: js.append(str(e)))
    pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("Stato.salva({ id: 'task-d', type: 'task', updatedAt: 0, titolo: 'Da tenere', priorita: 0, fatto: false }); localStorage.setItem('imc-accLocale', JSON.stringify('a@x.it')); 0")
    pg.evaluate(FINTI)
    pg.evaluate(METTI, ['r1', 'Lezione cuore', 2, '2026-12-15T09:30:00.000Z'])
    pg.evaluate("Privacy.conProteggi()")

    # ---------- A ----------
    s = pg.evaluate("Proteggi.soloQui()")
    ok(s == {'audio': 1, 'img': 0, 'pdf': 0}, 'A conta 1 registrazione solo qui: %s' % s)
    pg.evaluate("UI.altroSez = 'dati'; vai('altro'); 0"); pg.wait_for_selector('.spazio')
    t = pg.inner_text('.spazio')
    ok('1 registrazione audio è solo su questo dispositivo' in t and 'alla prossima sincronizzazione' in t, 'A «I miei dati» lo dice a parole: %s' % t.replace('\n', ' ')[-160:])
    cb = pg.get_by_role('checkbox', name='Carica le registrazioni audio su Drive')
    ok(cb.count() == 1 and cb.is_checked(), 'A interruttore «Audio su Drive» presente e acceso')

    # ---------- B ----------
    n = pg.evaluate("Proteggi.caricaAudio()"); up = pg.evaluate("__up"); r = pg.evaluate(REG, 'r1')
    ok(n == 1 and len(up) == 1 and up[0]['parent'] == 'cart-Lezioni audio' and up[0]['nome'] == 'Lezione cuore 2026-12-15 09-30.webm', 'B un file in «Lezioni audio» con nome e data: %s' % up)
    ok(up and up[0]['peso'] == 1000 + 1001, 'B il file contiene tutti i blocchi (%s byte)' % (up and up[0]['peso']))
    ok(r and r.get('drive') == 'aud1' and r.get('driveN') == 2, 'B la scheda ricorda il file e i blocchi caricati: %s' % {k: r.get(k) for k in ('drive', 'driveN')})
    ok(pg.evaluate("Proteggi.soloQui()")['audio'] == 0, 'B dopo il caricamento non è più «solo qui»')

    # ---------- C ----------
    pg.evaluate(METTI, ['r1', 'Lezione cuore', 3, '2026-12-15T09:30:00.000Z'])
    ok(pg.evaluate("Proteggi.soloQui()")['audio'] == 1, 'C cresciuta a 3 blocchi: di nuovo da caricare')
    pg.evaluate("Proteggi.caricaAudio()"); up = pg.evaluate("__up")
    ok(len(up) == 2 and up[1]['idEs'] == 'aud1' and up[1]['peso'] == 1000 + 1001 + 1002, 'C ricaricata sullo stesso file, con il blocco nuovo: %s' % up[-1:])

    # ---------- D ----------
    cb.click(); pg.wait_for_function("() => imp().audioSuDrive === false")
    pg.evaluate(METTI, ['r2', 'Ripasso enzimi', 1, '2026-12-15T11:00:00.000Z'])
    ok(pg.evaluate("Proteggi.caricaAudio()") == 0 and len(pg.evaluate("__up")) == 2, 'D interruttore spento: nessun caricamento')
    pg.evaluate("vai('oggi'); UI.altroSez = 'dati'; vai('altro'); 0"); pg.wait_for_selector('.spazio')
    ok('il caricamento automatico è spento' in pg.inner_text('.spazio'), 'D «I miei dati» dice che il caricamento è spento')

    # ---------- G ----------
    pg.evaluate("async () => { await Privacy.conAltrui(); CopieVere.sicure = async () => true; window.__fine = Privacy.esci(true); }")   # R49: il Drive finto di qui non ha i file, quindi è finto anche il controllo (lo prova copie_vere.py)
    pg.wait_for_selector('.dialogo-titolo:has-text("Cose solo su questo dispositivo")', timeout=10000)
    ok('1 registrazione audio' in pg.inner_text('.dialogo') and 'si perdono' in pg.inner_text('.dialogo'), 'G il dialogo dice cosa si perde')
    pg.locator('.dialogo button.btn.neutro', has_text='Annulla').click(); pg.evaluate("__fine")
    ok(pg.evaluate("!!Stato.prendi('task-d')") and not pg.evaluate("__uscito"), 'G Annulla: nulla cancellato e non esce')

    # ---------- E ----------
    m = pg.evaluate("Privacy.primaDiUnire('b@y.it').then(() => 'procede', e => e.message)")
    ok(m.endswith('Se non puoi più rientrare: Altro › Dati e backup › I miei dati, «Cancella i dati da qui».'), 'E e dice come uscirne se quell\'account non c\'è più: …%s' % m[-90:])
    ok('a@x.it' in m and '1 registrazione audio' in m and 'Rientra con a@x.it' in m, 'E cambio di account fermato, con l\'account precedente e cosa c\'è: %s' % m[:170])
    ok(pg.evaluate("!!Stato.prendi('task-d')") and pg.evaluate(REG, 'r2') is not None and pg.evaluate("Privacy.accLocale()") == 'a@x.it', 'E dati, registrazione e account del dispositivo restano')

    # ---------- F ----------
    pg.evaluate("Stato.salva({ ...imp(), audioSuDrive: true }); 0")
    ok(pg.evaluate("Proteggi.caricaAudio()") == 1, 'F riacceso: la registrazione va su Drive')
    pg.evaluate("Drive.nonSpediti = () => 0")   # C-2 (22/12): anche le modifiche sono tutte su Drive; il caso contrario è in riparo_account.py
    # R49 (26/12, sì dell'utente): segnata «su Drive» non basta, col Drive nuovo la copia di prima non si può guardare. Ci si ferma; senza registrazioni qui, si procede
    m = pg.evaluate("Privacy.primaDiUnire('b@y.it').then(v => 'svuotato:' + v, e => e.message)")
    ok('ci sono registrazioni di a@x.it, e da qui non posso controllare' in m and pg.evaluate("!!Stato.prendi('task-d')") and pg.evaluate("Privacy.accLocale()") == 'a@x.it', 'F registrazione copiata: il cambio si ferma, niente cancellato (%s)' % m)
    pg.evaluate("Proteggi.negozio('readwrite', (r, p) => { r.clear(); p.clear(); })")
    m = pg.evaluate("Privacy.primaDiUnire('b@y.it').then(v => 'svuotato:' + v, e => e.message)")
    ok(m == 'svuotato:true' and not pg.evaluate("!!Stato.prendi('task-d')") and pg.evaluate("Privacy.accLocale()") == 'b@y.it', 'F niente solo qui: il cambio procede e svuota il dispositivo (%s)' % m)
    # ---------- H ----------
    FINTO = re.search(r'FINTO = r"""(.*?)"""', open(os.path.join(QUI, 'copia_pdf_drive.py'), encoding='utf-8').read(), re.S).group(1)
    c2 = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome')
    for h in ('**/accounts.google.com/**', '**/apis.google.com/**'): c2.route(h, lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
    pg2 = c2.new_page(); pg2.on('pageerror', lambda e: js.append('H ' + str(e)))
    pg2.add_init_script('window.__drive = ' + json.dumps({'files': {}, 'next': 1, 'log': []}) + ';' + FINTO)
    pg2.goto(BASE + 'index.html'); pg2.wait_for_selector('.tabbar')
    pg2.evaluate(METTI, ['r9', 'Lezione rene', 2, '2026-12-15T15:00:00.000Z'])
    accedi(pg2); pg2.wait_for_function("() => (Drive.stato.sync === 'ok')", timeout=10000)
    TROVA = "() => { const F = Object.values(window.__drive.files), c = F.find(x => x.name === 'Lezioni audio'); return c ? F.filter(x => (x.parents || []).includes(c.id)).map(x => x.name) : []; }"
    attesa(lambda: pg2.wait_for_function("() => (" + TROVA + ")().length > 0", timeout=10000))
    ok(pg2.evaluate(TROVA) == ['Lezione rene 2026-12-15 15-00.webm'], 'H dopo la sincronizzazione la registrazione è in «Lezioni audio»: %s' % pg2.evaluate(TROVA))
    ok(not js, 'nessun errore JS: %s' % js[:2])
    b.close()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
