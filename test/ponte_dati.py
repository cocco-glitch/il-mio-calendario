"""Ponte parte 1 (15/12/2026, docs/scouting/2026-12-15-ponte-pwa-artefatto.md): i dati della PWA arrivano nell'artefatto con gli stessi id.
Prova nelle due build vere in Chromium a 360 px, con lo Stato vero dell'app (IndexedDB, Stato.unisci, lapidi).
- A PWA (dist/): Ponte.forse scrive ponte/dati.p1.json con tutti i record (appunti nuovi, una lapide); entro 10 minuti non riscrive.
- B artefatto (dist-artefatto/): all'apertura legge il ponte dal connettore e lo unisce da solo (avviso «N elementi nuovi o aggiornati»);
    un appunto modificato nell'artefatto dopo la PWA resta com'è; la lapide resta lapide.
- C tre giri andata e ritorno (nuovo, modifica, eliminazione nella PWA; «Aggiorna dalla PWA» nell'artefatto): 0 doppioni, stessi id.
- H (18/12) la PWA unisce i file di Claude e li elenca in `uniti` nella prima parte del ponte; l'artefatto, letta la lista, li sposta in
    «_cestino app» con update_file (la PWA, con drive.file, non può).
- W (21/12, proposta 5) due PWA scrivono insieme con l'ordine forzato dello scenario di C: indice e parti restano della stessa serie (W1);
    l'artefatto legge parti coerenti di un'altra serie (W2) o l'altra posizione (W3), e se nessuna è intera lo dice nella riga del ponte (W4);
    dopo 3 giri con l'indice che cambia la PWA non scrive l'indice, lo dice nella riga e riscrive al giro dopo (W5).
- D scheda Google Drive dell'artefatto a 360 px: tre pulsanti, nessuno fuori dalla scheda, niente scorrimento orizzontale; foto.
- nessun errore JS nelle due build.
Servizi simulati: Drive della PWA (collegato, sottocartella, elencaTutti, carica) sostituito sull'oggetto Drive; nell'artefatto un
runtime del visore finto (window.claude) con il solo connettore `mcp` (search_files e download_file_content in base64), senza `db`
(la copia nella Nuvola risponde «non disponibile qui»)."""
import base64, json, os, re, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, attesa

QUI = os.path.dirname(os.path.abspath(__file__))
RAD = os.path.join(QUI, '..')
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv1, base1 = servi(os.path.join(RAD, 'dist'))
srv2, base2 = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# Drive della PWA: i file scritti restano in window.__files (id, name, parent, testo, modifiedTime)
DRIVE_PWA = """() => { window.__files = []; let n = 1;
  Object.defineProperty(Drive, 'collegato', { get: () => true, configurable: true });
  Drive.sottocartella = async nome => 'cart-' + nome;
  Drive.elencaTutti = async p => __files.filter(f => f.parent === p).map(f => ({ id: f.id, name: f.name }));
  Drive.elencaCompleti = async p => __files.filter(f => f.parent === p).map(f => ({ id: f.id, name: f.name, mimeType: 'application/json', modifiedTime: f.modifiedTime }));
  Drive.scaricaTesto = async id => __files.find(f => f.id === id).testo; Drive.idCartella = n => 'cart-' + n;
  Drive.api = async (u, o) => { const f = __files.find(x => 'files/' + x.id === u); if (o.method !== 'PATCH' || f.parent !== o.query.removeParents) throw Error('api ' + u); f.parent = o.query.addParents; return { id: f.id }; };
  Drive.carica = async (nome, parent, testo, mime, id) => { const t = new Date(Date.now() + n).toISOString();
    if (id) { const f = __files.find(x => x.id === id); f.testo = testo; f.modifiedTime = t; return id; }
    const f = { id: 'p' + n++, name: nome, parent, testo, modifiedTime: t }; __files.push(f); return f.id; }; }"""
# Runtime del visore finto: solo il connettore Drive; i file arrivano da window.__files (impostato dal test prima di ogni giro)
VISORE = """window.__files = __FILES__; window.__chiamate = [];
window.claude = { use: async c => c !== 'mcp' ? null : { async callTool(server, tool, input) {
  __chiamate.push(tool);
  if (tool === 'search_files') { const m = /title contains '([^']*)'/.exec(input.query), q = m ? m[1] : '', d = /parentId = '([^']*)'/.exec(input.query);
    return { payload: { files: __files.filter(f => f.name.startsWith(q) && (!d || f.parent === d[1])).sort((a, b) => a.modifiedTime < b.modifiedTime ? 1 : -1)
      .map(f => ({ id: f.id, title: f.name, mimeType: 'application/json', modifiedTime: f.modifiedTime, parentId: f.parent })) } }; }
  if (tool === 'download_file_content') { const f = __files.find(x => x.id === input.fileId);
    const b = new TextEncoder().encode(f.testo); let s = ''; for (const x of b) s += String.fromCharCode(x);
    // 15/12 (sonda f2f50cd9): forma vera nel visore di claude.ai, base64 in payload.content e content vuoto (non la risorsa `blob` di Claude Code)
    const carico = { id: f.id, title: f.name, mimeType: 'application/json', content: btoa(s) };
    return { content: [], structuredContent: carico, payload: carico }; }
  // 17/12 (iPad): il connettore vero rifiuta un input troppo grande; __limite lo simula (byte del JSON dell'input)
  if (tool === 'create_file' && window.__limite && JSON.stringify(input).length > __limite) { window.__rifiuti = (window.__rifiuti || 0) + 1; throw Object.assign(new Error('tool input is too large or too deeply nested'), { code: 'tool_error' }); }
  if (tool === 'create_file') { const f = { id: 'c' + __files.length, name: input.title, parent: input.parentId, testo: input.textContent, modifiedTime: new Date().toISOString() };
    __files.push(f); return { payload: { id: f.id, title: f.name } }; }   // parte 3: il connettore crea, non riscrive
  if (tool === 'update_file' && input.parentId) { const f = __files.find(x => x.id === input.fileId); f.parent = input.parentId; return { payload: { id: f.id, parentId: f.parent } }; }   // 18/12: sposta, mai elimina
  throw Object.assign(new Error('strumento non previsto: ' + tool), { code: 'x' }); } } };"""
SCHEDA = "() => [...document.querySelectorAll('section.card')].find(s => s.querySelector('h2')?.textContent === 'Google Drive')"
AVVISI = "() => [...document.querySelectorAll('.avviso, [role=status], .toast')].map(x => x.textContent).join(' | ')"
MIEI = "() => Stato.esporta().filter(r => r.id.startsWith('pz-')).map(r => ({ id: r.id, u: r.updatedAt, d: !!r.deleted, t: r.titolo }))"

# Google Identity finto (prima dalla rete: caricato o no a seconda dei tempi): requestAccessToken apre un popup vero, come Google,
# e poco dopo risponde «nessun token». Serve a G4: un popup aperto dentro il tocco non deve far perdere il tocco stesso.
GSI_FINTO = """window.google = { accounts: { oauth2: { initTokenClient: o => ({ callback: o.callback, requestAccessToken() {
  window.__gsi = (window.__gsi || 0) + 1; const c = this, w = window.open('https://accounts.google.com/o/oauth2/v2/auth?finto=1', 'gsi', 'width=400,height=500');
  setTimeout(() => { try { w && w.close(); } catch (_) { /* */ } c.error_callback && c.error_callback({ type: 'popup_closed' }); }, 400); } }) } } };"""

with sync_playwright() as p:
    br = p.chromium.launch()
    def pagina(base, init=None):
        ctx = br.new_context(viewport={'width': 360, 'height': 780})
        ctx.route('**/gsi/client', lambda r: r.fulfill(content_type='application/javascript', body=GSI_FINTO))
        ctx.route('**/o/oauth2/**', lambda r: r.fulfill(content_type='text/html', body='<title>Accedi</title>Google finto'))
        if init: ctx.add_init_script(script=init)
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
        return pg, errs

    # ---------- A. PWA: scrittura ----------
    pwa, errs1 = pagina(base1)
    pwa.evaluate(DRIVE_PWA)
    pwa.evaluate("""() => { for (const [id, t] of [['pz-1', 'Fisiologia: potenziale d’azione'], ['pz-2', 'Microeconomics: supply and demand'], ['pz-3', 'Da eliminare']])
      Stato.salva({ id, type: 'appunto', titolo: t, testo: t }); Stato.elimina('pz-3');
      Stato.salva({ id: 'cart-pz', type: 'cartella', nome: 'Esami' }); Stato.salva({ id: 'posto-pz-1', type: 'posto', dove: 'cart-pz' }); }""")   # 23/12: anche le cartelle della Biblioteca passano il ponte
    r = pwa.evaluate("async () => { await caricaFontiDrive(); return await Ponte.forse(); }")
    files = pwa.evaluate("() => __files")
    ind = json.loads(next(f['testo'] for f in files if f['name'] == 'dati.p1.json')) if files else {}
    x = json.loads(next((f['testo'] for f in files if f['name'] == 'dati.%s.p1.json' % ind.get('pos')), '{}'))
    tot = pwa.evaluate("() => Stato.esporta().length")
    ok(r == 'scritto' and [f['name'] for f in files] == ['dati.%s.p1.json' % ind.get('pos'), 'dati.p1.json'] and all(f['parent'] == 'cart-ponte' for f in files),
       'A la PWA scrive i dati (posizione a) e per ultimo l\'indice ponte/dati.p1.json (formato 2 a doppio buffer, 20/12) (%s, %s)' % (r, [f['name'] for f in files]))
    ok(ind.get('formato') == 'imc-ponte-2' and ind.get('pos') == 'a' and x.get('serie') == ind.get('serie') and ind.get('records') == [] and x.get('parti') == 1 and len(x.get('records', [])) == tot, 'A tutti i record della PWA nella parte dei dati (%d su %d)' % (len(x.get('records', [])), tot))
    ok(any(r['id'] == 'pz-3' and r.get('deleted') for r in x.get('records', [])), 'A la lapide di pz-3 viaggia come lapide')
    pwa.evaluate("Stato.salva({ id: 'pz-4', type: 'appunto', titolo: 'tardi', testo: 'tardi' }); 0")
    ok(pwa.evaluate("() => Ponte.forse()") == 'attesa' and len(pwa.evaluate("() => __files")) == 2, 'A entro 10 minuti non riscrive («attesa»)')

    # ---------- B. artefatto: lettura all'apertura ----------
    # un appunto già nell'artefatto, modificato dopo la PWA: deve restare il suo
    art, errs2 = pagina(base2, VISORE.replace('__FILES__', json.dumps(files)))
    # stessa origine (`vt` della PWA): l'artefatto aveva già la versione di prima. Senza, sarebbero due appunti nati separati e resterebbero tutti e due
    art.evaluate("vt => { Stato.salva({ id: 'pz-2', type: 'appunto', titolo: 'Modificato nell’artefatto', testo: 'x', vt, updatedAt: Date.now() + 5000 }); }", pwa.evaluate("Stato.prendi('pz-2').vt"))
    art.wait_for_function("() => /Dalla PWA/.test((" + AVVISI + ")())", timeout=15000)
    av = art.evaluate(AVVISI)
    m = {r['id']: r for r in art.evaluate(MIEI)}
    ok('search_files' in art.evaluate("() => __chiamate") and 'download_file_content' in art.evaluate("() => __chiamate"), 'B all\'apertura legge il ponte dal connettore (%s)' % art.evaluate("() => __chiamate"))
    ok('Dalla PWA (salvati il ' in av and ': 3 nuovi · ' in av and 'saltato perché modificato qui dopo' in av, 'B avviso all\'apertura con i 4 numeri: %s' % av[:120])
    ok(sorted(m) == ['pz-1', 'pz-2', 'pz-3'] and m['pz-3']['d'] and m['pz-1']['t'] == 'Fisiologia: potenziale d’azione', 'B stessi id, la lapide resta lapide: %s' % sorted(m))
    ok(art.evaluate("() => [Stato.prendi('cart-pz')?.nome, Stato.prendi('posto-pz-1')?.dove]") == ['Esami', 'cart-pz'], 'B cartella e posto arrivano interi')
    ok(m['pz-2']['t'] == 'Modificato nell’artefatto', 'B la modifica più nuova dell\'artefatto non viene sovrascritta (%s)' % m['pz-2']['t'])

    # ---------- C. tre giri ----------
    for g in (1, 2, 3):
        pwa.evaluate("""(g) => { const s = JSON.parse(localStorage.getItem('imc-ponte') || '{}'); s.t = 0; localStorage.setItem('imc-ponte', JSON.stringify(s));
          Stato.salva({ id: 'pz-n' + g, type: 'appunto', titolo: 'Nuovo ' + g, testo: 'g' + g });
          Stato.salva({ ...Stato.rec.get('pz-1'), titolo: 'Fisiologia, giro ' + g });
          if (g > 1) Stato.elimina('pz-n' + (g - 1)); }""", g)
        r = pwa.evaluate("() => Ponte.forse()")
        art.evaluate("(f) => { window.__files = f; document.querySelectorAll('.avviso, [role=status], .toast').forEach(x => x.remove()); }", pwa.evaluate("() => __files"))
        art.evaluate("UI.altroSez = 'dati'; vai('altro'); 0")
        art.wait_for_function("() => !!(" + SCHEDA + ")()")
        art.click('section.card:has(h2:text-is("Google Drive")) button:text-is("Sincronizza con la PWA")')
        art.wait_for_function("() => /Dalla PWA/.test((" + AVVISI + ")())", timeout=15000)
        ids_a = [r['id'] for r in art.evaluate(MIEI)]
        ids_p = [r['id'] for r in pwa.evaluate(MIEI)]
        ok(r == 'scritto' and len(ids_a) == len(set(ids_a)) and sorted(ids_a) == sorted(ids_p), 'C giro %d: %s, stessi id nei due posti, 0 doppioni (%d)' % (g, r, len(ids_a)))
    m = {r['id']: r for r in art.evaluate(MIEI)}
    ok(m['pz-n1']['d'] and m['pz-n2']['d'] and not m['pz-n3']['d'] and m['pz-1']['t'] == 'Fisiologia, giro 3', 'C dopo 3 giri: eliminati restano eliminati, ultimo nuovo vivo, modifica dell\'ultimo giro arrivata')
    ok(art.evaluate("() => Stato.esporta().length") == len(set(r['id'] for r in art.evaluate("() => Stato.esporta()"))), 'C nessun id doppio in tutto lo Stato dell\'artefatto')
    art.click('section.card:has(h2:text-is("Google Drive")) button:text-is("Sincronizza con la PWA")')
    ok(attesa(lambda: art.wait_for_function("() => /: 0 nuovi · 0 aggiornati · \\d+ già presenti/.test((" + AVVISI + ")())", timeout=15000)), 'C quarto tocco senza novità: «0 nuovi · 0 aggiornati · N già presenti»')

    # ---------- E. I1–I2: scheda Google Drive della PWA collegata (chunk drive-pwa.js) ----------
    pwa.evaluate("Drive.stato.email = 'prova@example.com'; const s = JSON.parse(localStorage.getItem('imc-scambio')); s.m.t = Date.parse('2026-12-01T09:05:00'); localStorage.setItem('imc-scambio', JSON.stringify(s)); UI.altroSez = 'dati'; vai('altro'); 0")
    pwa.wait_for_selector('[data-ponte]', timeout=10000)
    e = pwa.evaluate("() => ({ riga: document.querySelector('[data-ponte]').textContent, b: [...document.querySelectorAll('section.card button')].map(x => x.textContent), chunk: typeof DrivePwa })")
    ok(e['chunk'] == 'object' and re.match(r'Ultimo scambio con l’artefatto: (ricevuti \d+ alle \d\d:\d\d, )?mandati \d+ il 1/12 alle 09:05\.$', e['riga']) and 'Sincronizza ora' in e['b'] and 'Esci' in e['b'],
       'E scheda della PWA dal chunk drive-pwa.js: riga del ponte, «Sincronizza ora», «Esci» (%s)' % e['riga'][:70])
    pwa.evaluate("Stato.salva({ id: 'pz-i1', type: 'appunto', titolo: 'I1', testo: 'subito' }); 0")
    r = pwa.evaluate("() => Ponte.forse(Date.now(), true)")
    riga = pwa.evaluate("() => document.querySelector('[data-ponte]').textContent")
    ok(r == 'scritto' and re.search(r'mandati \d+ alle \d\d:\d\d\.$', riga), 'E I1 «subito» scrive anche entro 10 minuti e la riga si aggiorna da sola (%s, %s)' % (r, riga[:45]))
    # 🟡 1 del ponte: «Esci» (nome completo per i lettori di schermo) sta sulla riga di «Sincronizza ora»; prima andava a capo
    pos = pwa.evaluate("() => { const b = [...document.querySelectorAll('section.card:has([data-ponte]) .bottoni button')]; return { interi: b.every(x => x.scrollWidth <= x.clientWidth + 1), righe: new Set(b.map(x => Math.round(x.getBoundingClientRect().top))).size, n: b.length, largo: document.documentElement.scrollWidth }; }")
    ok(pos['interi'] and pos['righe'] == 1 and pos['n'] == 2 and pos['largo'] <= 360, 'E a 360 px: i 2 pulsanti della PWA su una riga, testo intero, niente scorrimento (%s)' % pos)
    ok(pwa.get_by_role('button', name='Esci da questo dispositivo', exact=True).count() == 1, 'E «Esci» conserva il nome completo per i lettori di schermo')
    pwa.evaluate("document.querySelector('[data-ponte]').scrollIntoView({ block: 'center' }); 0")
    pwa.screenshot(path=os.path.join(QUI, 'artifacts', 'ponte-pwa-360.png'))

    # ---------- F. I3: «Importa backup» con i 4 numeri (PWA) ----------
    bk = json.dumps({ 'formato': 'il-mio-calendario', 'versione': 1, 'records': [
        { 'id': 'bk-1', 'type': 'appunto', 'updatedAt': 1000, 'titolo': 'Biochimica: glicolisi', 'testo': 'x' },
        { 'id': 'bk-2', 'type': 'appunto', 'updatedAt': 1000, 'titolo': 'Macroeconomics: GDP', 'testo': 'y' }] })
    def importa(atteso, premi=False):
        pwa.evaluate("document.querySelectorAll('.avviso, [role=status], .toast').forEach(x => x.remove()); UI.altroSez = 'dati'; vai('altro'); 0")
        pwa.wait_for_selector('button:has-text("Importa backup")')
        pwa.locator('input[type=file][accept=".json,application/json"]').set_input_files(files=[{ 'name': 'backup.json', 'mimeType': 'application/json', 'buffer': bk.encode() }])
        # 20/12 (C): il rosso «pointerdown e mousedown ma niente mouseup» (2 su 8 il 19/12, 3 su 12 il 20/12) non era l'animazione
        # d'entrata: Drive.tocca apriva il popup di Google alla pressione e il popup si prendeva il rilascio. Ora apre al click (G4 sotto).
        # 20/12: dal «un avviso alla volta» (84533d0) un altro avviso può sostituire «Importato: …» nel DOM prima del controllo
        # (rosso 2 volte su 9): si contano le chiamate ad avviso(), come in H
        pwa.evaluate("() => { window.__imp = []; if (!window.__avI) { window.__avI = window.avviso; window.avviso = (m, ...r) => { (window.__imp || []).push(String(m)); return window.__avI(m, ...r); }; } }")
        unisci = pwa.locator('dialog[open] button', has_text='Unisci')
        if premi:   # G4: pressione e rilascio separati, per vedere quando parte il popup
            unisci.hover(); pwa.mouse.down(); giu = pwa.evaluate("() => window.__gsi"); pwa.mouse.up()
        else: unisci.click()
        pwa.wait_for_function("(a) => window.__imp.some(m => m.includes(a))", arg=atteso, timeout=10000)
        if premi: importa.giu = giu
        return ' | '.join(pwa.evaluate("() => window.__imp"))
    pwa.evaluate("() => { window.__gsi = 0; }")
    a1 = importa('Importato: 2 nuovi · 0 aggiornati · 0 già presenti', premi=True)
    g4 = { 'alla pressione': importa.giu, 'dopo il rilascio': pwa.evaluate("() => window.__gsi") }
    ok(g4['alla pressione'] == 0 and g4['dopo il rilascio'] == 1, 'F G4: col token scaduto il popup di Google parte al rilascio, non alla pressione, e «Unisci» arriva lo stesso (%s)' % g4)
    a2 = importa('Importato: 0 nuovi · 0 aggiornati · 2 già presenti')
    pwa.evaluate("Stato.salva({ ...Stato.rec.get('bk-2'), titolo: 'cambiato qui' }); 0")
    a3 = importa('Importato: 0 nuovi · 0 aggiornati · 1 già presenti · 1 saltato perché modificato qui dopo')
    ok('2 nuovi' in a1 and '2 già presenti' in a2 and '1 saltato perché modificato qui dopo' in a3, 'F «Importa backup › Unisci» dice i 4 numeri; reimport = 0 nuovi; il modificato qui dopo è «saltato» (%s)' % a3[:110])
    ok(pwa.evaluate("() => Stato.rec.get('bk-2').titolo") == 'cambiato qui', 'F il saltato resta com\'era qui')

    # ---------- G. I4: immagini dei record (archivio allegati, «Allegati app» su Drive) lette nell'artefatto dal connettore ----------
    g = art.evaluate("""async () => { const buona = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAAB', falsa = 'data:image/png;base64,QUFB';
      const nome = r => r.slice(8).replace(/[^a-z0-9]/gi, '') + '.img', r1 = Allegati.rifDi(buona), r2 = Allegati.rifDi(falsa + 'x');
      __files.push({ id: 'img1', name: nome(r1), parent: 'allegati', testo: buona, modifiedTime: '2026-12-15T10:00:00Z' },
                   { id: 'img2', name: nome(r2), parent: 'allegati', testo: falsa, modifiedTime: '2026-12-15T10:00:00Z' });
      return { ok: await Allegati.risolvi(r1) === buona, rifiutata: await Allegati.risolvi(r2) === '', email: Drive.stato.email }; }""")
    ok(g['ok'] and g['rifiutata'] and not g['email'], 'G nell\'artefatto (senza accesso Google) un\'immagine dei record arriva dal connettore; un file col contenuto sbagliato no (%s)' % g)

    # ---------- D. scheda a 360 px ----------
    pos = art.evaluate("""() => { const s = (""" + SCHEDA + """)(), b = [...s.querySelectorAll('.bottoni button')], r = s.getBoundingClientRect();
      return { nomi: b.map(x => x.textContent), righe: [...s.querySelectorAll('.bottoni')].map(d => new Set([...d.children].map(x => Math.round(x.getBoundingClientRect().top))).size),
               dentro: b.every(x => x.getBoundingClientRect().right <= r.right + 0.5 && x.scrollWidth <= x.clientWidth + 1), largo: document.documentElement.scrollWidth }; }""")
    ok(pos['nomi'] == ['Copia ora', 'Prova Drive', 'Sincronizza con la PWA'], 'D pulsanti: %s' % pos['nomi'])
    ok(pos['righe'] == [1, 1] and pos['dentro'] and pos['largo'] <= 360, 'D a 360 px: «Copia ora» e «Prova Drive» su una riga, «Sincronizza con la PWA» sulla sua; testo intero, dentro la scheda, niente scorrimento (%s)' % pos)
    art.evaluate("document.querySelectorAll('.avviso, [role=status], .toast').forEach(x => x.remove()); (" + SCHEDA + ")().scrollIntoView(); 0")
    art.screenshot(path=os.path.join(QUI, 'artifacts', 'ponte-scheda-360.png'))
    # ---------- H. parte 3: artefatto → PWA, e lezione di Claude letta nella PWA senza il libro (L7) ----------
    pwa.evaluate("Stato.salva({ id: 'lib-l7', type: 'libro', nome: 'Biologia cellulare', materia: 'Biologia', pdf: [] }); 0")
    art.evaluate("""async () => { await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'); window.__lz = Lezione.idDi('lib-l7', [12, 13]); Stato.salva({ id: 'lib-l7', type: 'libro', nome: 'Biologia cellulare', materia: 'Biologia', pdf: [] });
      Stato.salva({ id: 'pz-c1', type: 'appunto', titolo: 'Scritto in Claude', testo: 'The cell cycle has four phases.' });
      const sc = (c, p, t) => ({ concetto: c, pagine: [p], testo: t, livello: 'media', domande: t ? [{ q: 'Cosa succede nella fase S?', opts: ['Il DNA si replica', 'La cellula si divide'], giusta: 'Il DNA si replica' }] : [] });
      Stato.salva({ id: __lz, type: 'lezione', v: 1, fileId: 'lib-l7', pagine: [12, 13], titolo: 'Ciclo cellulare', livello: 'media', pos: 0,
        schermate: [sc('Fase S', 12, 'Nella fase S il DNA si replica e ogni cromosoma ha due cromatidi.'), sc('Mitosi', 13, '')] });
      for (let i = 0; i < 6; i++) Stato.salva({ id: 'pz-g' + i, type: 'appunto', titolo: 'Appunto lungo ' + i, testo: (i % 2 ? 'The resting membrane potential depends on potassium leak channels. ' : 'Il potenziale di riposo dipende dai canali di fuga del potassio. ').repeat(9) });
      window.__limite = 3000; document.querySelectorAll('.avviso, [role=status], .toast').forEach(x => x.remove()); }""")
    art.click('section.card:has(h2:text-is("Google Drive")) button:text-is("Sincronizza con la PWA")')
    art.wait_for_function("() => /Mandati alla PWA: \\d+ element/.test((" + AVVISI + ")())", timeout=15000)
    es = art.evaluate("() => document.querySelector('section.card .ponte-esito')?.textContent || ''")
    ok(re.match(r'Ultimo scambio con la PWA: ricevuti \d+ alle \d\d:\d\d, mandati [1-9]\d* alle \d\d:\d\d\.$', es), 'H la scheda Google Drive di Claude dice l\'ultimo scambio, ricevuti e mandati (riga unica, 21/12) (%r)' % es)
    LZ = art.evaluate("() => __lz")
    cf = [f for f in art.evaluate("() => __files") if f['name'].startswith('claude.')]
    ok(art.evaluate("() => window.__rifiuti || 0") > 0 and len(cf) > 1 and all(len(f['testo']) < 3000 for f in cf),
       'H il connettore rifiuta l\'input troppo grande (come l\'iPad) e l\'artefatto riprova da sé in parti più piccole (%d file, rifiuti %s)' % (len(cf), art.evaluate("() => window.__rifiuti")))
    ids = [r['id'] for f in cf for r in json.loads(f['testo'])['records']]
    ok(cf and all(f['parent'] == 'cart-ponte' for f in cf) and 'pz-c1' in ids and 'pz-g5' in ids and LZ in ids and 'pz-1' not in ids,
       'H l\'artefatto crea claude.*.json nella cartella del ponte col connettore, solo ciò che è cambiato in Claude (%d file, %s)' % (len(cf), sorted(set(ids))[:6]))
    pwa.evaluate("(f) => { for (const x of f) if (!__files.some(y => y.name === x.name)) __files.push({ ...x, id: 'q' + __files.length }); document.querySelectorAll('.avviso, [role=status], .toast').forEach(x => x.remove()); }", cf)
    # gli avvisi uguali si sostituiscono nel DOM: si contano le chiamate ad avviso()
    pwa.evaluate("() => { window.__dc = []; const a = window.avviso; window.avviso = (m, ...r) => { if (/^Da Claude/.test(m)) __dc.push(m); return a(m, ...r); }; window.__avH = a; }")
    pwa.evaluate("() => Promise.all([Ponte.forse(Date.now(), true), Ponte.forse(Date.now(), true)])")   # due sync vicine: una sola unione
    pwa.wait_for_function("() => /Da Claude/.test((" + AVVISI + ")())", timeout=10000)
    av = ' | '.join(pwa.evaluate("() => { window.avviso = __avH; return __dc; }"))
    h = pwa.evaluate("(LZ) => ({ c1: Stato.rec.get('pz-c1')?.testo, lz: Stato.rec.get(LZ)?.schermate?.length, dove: __files.filter(f => f.name.startsWith('claude.')).map(f => f.parent) })", LZ)
    ok(h['c1'] == 'The cell cycle has four phases.' and h['lz'] == 2 and set(h['dove']) == {'cart-ponte'} and av.count('Da Claude') == 1 and 'Da Claude (salvati il ' in av,
       'H la PWA unisce i record di Claude (stessi id) con un solo avviso e non tocca i file del connettore: %s · %s' % (av[:400], h["dove"]))
    # 18/12: l'artefatto legge il ponte riscritto (con `uniti`) e sposta i suoi file in «_cestino app»
    p1 = next(f for f in pwa.evaluate("() => __files") if f['name'] == 'dati.p1.json')
    serie = {f['name'].split('.')[1] for f in cf if f['name'].endswith('.p1.json')}   # intere: p1 si scrive per ultima. Le interrotte (rifiuto a metà) la PWA le ignora e l'artefatto le sposta lo stesso (23/12)
    ok(set(json.loads(p1['testo']).get('uniti', [])) == serie, 'H la prima parte del ponte elenca le %d serie unite' % len(serie))
    nuovi = [f for f in pwa.evaluate("() => __files") if f['name'].startswith('dati.%s.' % json.loads(p1['testo'])['pos'])]   # formato 2: i dati della posizione in vigore
    pu = art.evaluate("""async ([p1, nuovi]) => { const f = __files.find(x => x.name === 'dati.p1.json'); f.testo = p1.testo; f.modifiedTime = new Date(Date.now() + 9e5).toISOString();
      for (const d of nuovi) { const g = __files.find(x => x.name === d.name); if (g) g.testo = d.testo; else __files.push({ ...d }); }
      __files.push({ id: 'cart-_cestino app', name: '_cestino app', parent: 'radice', testo: '', modifiedTime: '2026-11-11T01:19:57Z' });
      await Ponte.aggiorna(true); const n = await Ponte.pulisci();
      return { n, dove: __files.filter(x => x.name.startsWith('claude.')).map(x => x.parent), update: __chiamate.filter(t => t === 'update_file').length }; }""", [p1, nuovi])
    ok(pu['n'] == len(cf) and set(pu['dove']) == {'cart-_cestino app'} and pu['update'] == len(cf),
       'H l\'artefatto sposta in «_cestino app» i %d file uniti, con update_file (spostati %s)' % (len(cf), pu))
    pwa.evaluate("() => { window.__ia = 0; if (typeof IA !== 'undefined') { const c = IA.chiedi; IA.chiedi = (...a) => { __ia++; return c(...a); }; } }")
    pwa.evaluate("() => { void caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => Lezione.apri('lib-l7', [12, 13])); return 0; }")
    pwa.wait_for_function("() => /Nella fase S il DNA si replica/.test(document.body.innerText)", timeout=15000)
    l7 = pwa.evaluate("() => ({ errore: /Non riesco a preparare la lezione/.test(document.body.innerText), domanda: /Cosa succede nella fase S/.test(document.body.innerText), largo: document.documentElement.scrollWidth })")
    ok(not l7['errore'] and l7['domanda'] and l7['largo'] <= 360, 'H L7: nella PWA la lezione fatta in Claude si apre senza il PDF sul dispositivo, con testo e domanda salvati, a 360 px (%s)' % l7)
    pwa.screenshot(path=os.path.join(QUI, 'artifacts', 'ponte-lezione-pwa-360.png'))
    pwa.evaluate("(LZ) => { const r = Stato.rec.get(LZ); Stato.salva({ ...r, pos: 1 }); document.querySelectorAll('.visore').forEach(v => v.remove()); void Lezione.apri('lib-l7', [12, 13]); return 0; }", LZ)
    pwa.wait_for_function("() => /non è ancora scritta/.test(document.body.innerText)", timeout=15000)
    ok(pwa.evaluate("() => __ia") == 0, 'H L7: la schermata non scritta lo dice («non è ancora scritta…») senza chiamare l\'AI senza pagine')

    # ---------- C12 (154, 17/12): lezione fatta in Claude dal ⋯ del piano, ripresa nella PWA dallo stesso ⋯, IT + EN ----------
    # Il piano conosce il PDF con un id che nella Biblioteca della PWA non c'è (e qui il libro non ha il PDF): prima diceva «Il PDF di
    # questa unità non è nella Biblioteca»; ora riapre la lezione salvata per quella voce del piano, con testo e risposte.
    pwa.evaluate("document.querySelectorAll('.visore').forEach(v => v.remove()); 0")
    art.evaluate("""async () => { await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined');
      const lib = (id, nome, materia) => Stato.salva({ id, type: 'libro', nome, materia, pdf: [] });
      lib('lib-c12it', 'Fisiologia umana', 'Fisiologia'); lib('lib-c12en', 'Principles of Economics', 'Economia');
      const lz = (f, pg, k, tit, c, t, q, o) => Stato.salva({ id: Lezione.idDi(f, pg), type: 'lezione', v: 1, fileId: f, pagine: pg, titolo: tit, piano: k, livello: 'media', pos: 0,
        schermate: [{ concetto: c, pagine: [pg[0]], testo: t, livello: 'media', domande: [{ q, opts: o, giusta: o[0], esiti: [1] }] }] });
      lz('lib-c12it', [40, 41], 'pk-c12:2026-12-18:0', 'Il potenziale d’azione', 'Depolarizzazione', 'Nella depolarizzazione i canali del sodio si aprono e il sodio entra nella cellula.', 'Quale ione entra nella depolarizzazione?', ['Il sodio', 'Il potassio']);
      lz('lib-c12en', [77, 78], 'pk-c12:2026-12-18:1', 'Elasticity of demand', 'Price elasticity', 'Price elasticity measures how much the quantity demanded responds to a change in price.', 'What does price elasticity measure?', ['The response of quantity to price', 'The level of income']);
      document.querySelectorAll('.avviso, [role=status], .toast').forEach(x => x.remove()); }""")
    art.click('section.card:has(h2:text-is("Google Drive")) button:text-is("Sincronizza con la PWA")')
    art.wait_for_function("() => /Mandati alla PWA: \\d+ element/.test((" + AVVISI + ")())", timeout=15000)
    cf = [f for f in art.evaluate("() => __files") if f['name'].startswith('claude.')]
    pwa.evaluate("(f) => { for (const x of f) if (!__files.some(y => y.name === x.name)) __files.push({ ...x, id: 'q' + __files.length }); document.querySelectorAll('.avviso, [role=status], .toast').forEach(x => x.remove()); }", cf)
    pwa.evaluate("() => Ponte.forse(Date.now(), true)")
    pwa.wait_for_function("() => Lezione.tutte().filter(l => /^pk-c12:/.test(l.piano || '')).length === 2", timeout=10000)
    for k, uid, testo, dom in [('pk-c12:2026-12-18:0', 'u-it', 'Nella depolarizzazione i canali del sodio', 'Quale ione entra'),
                               ('pk-c12:2026-12-18:1', 'u-en', 'Price elasticity measures how much', 'What does price elasticity measure')]:
        pwa.evaluate("""([k, uid]) => { document.querySelectorAll('.visore, .avviso, [role=status], .toast').forEach(x => x.remove()); window.__av = []; if (!window.__avw) { window.__avw = 1; const a = window.avviso; window.avviso = (m, ...r) => { __av.push(m); return a(m, ...r); }; }
          void Lezione.dalPiano({ tipo: 'piano', id: 'pk-c12', titolo: 'Piano', aggiornato: '', giorniTeoria: 1, giorni: [], unita: [] }, { k, t: 'Unità', uid, sorgenteRef: { fileId: 'pdf-visto-da-claude', pagine: [3, 4] } }); return 0; }""", [k, uid])
        attesa(lambda: pwa.wait_for_function("(t) => document.body.innerText.includes(t) || __av.length", arg=testo, timeout=15000))
        r = pwa.evaluate("([t, d]) => ({ testo: document.body.innerText.includes(t), dom: document.body.innerText.includes(d), av: __av, n: Lezione.tutte().length, largo: document.documentElement.scrollWidth })", [testo, dom])
        ok(r['testo'] and r['dom'] and not r['av'] and r['largo'] <= 360,
           'C12 %s: nella PWA il ⋯ del piano riprende la lezione fatta in Claude (testo e domanda salvati), senza «PDF non nella Biblioteca», a 360 px (%s)' % (uid, {x: r[x] for x in ('testo', 'dom', 'av', 'largo')}))
    pwa.screenshot(path=os.path.join(QUI, 'artifacts', 'ponte-c12-lezione-360.png'))
    ok(pwa.evaluate("() => Lezione.tutte().filter(l => /^pk-c12:/.test(l.piano || '')).length") == 2, 'C12 nessuna lezione doppia: le due di Claude restano due')

    # ---------- W (21/12, proposta 5): due PWA scrivono il ponte insieme (scenario in docs/architettura/copertura-tre-moduli.md) ----------
    # Drive condiviso = lista `cond` qui; ogni operazione su Drive delle due PWA (elenca, scarica, carica) aspetta a un cancello che il
    # test apre una alla volta, con i file condivisi messi nella pagina prima e ripresi dopo: l'ordine di scrittura è quello forzato.
    CANCELLO = """(tag) => { window.__coda = []; window.__fine = 0; let n = 1;
      Drive.carica = async (nome, parent, testo, mime, id) => { const t = new Date(Date.now() + n).toISOString(), f = id && __files.find(x => x.id === id);
        if (f) { f.testo = testo; f.modifiedTime = t; return id; }
        const g = { id: tag + n++, name: nome, parent, testo, modifiedTime: t }; __files.push(g); return g.id; };
      for (const k of ['elencaTutti', 'scaricaTesto', 'carica']) { const o = Drive[k];
        Drive[k] = (...a) => new Promise(r => __coda.push({ op: k + (k === 'carica' ? ' ' + a[0] : ''), r })).then(() => o(...a)); } }"""
    cond, werr = [], []
    def gira(pg):
        pg.wait_for_function("() => __coda.length || __fine", timeout=10000)
        if not pg.evaluate("() => __coda.length"): return None
        pg.evaluate("(f) => { window.__files = f; }", cond)
        op = pg.evaluate("() => { const c = __coda.shift(); c.r(); return c.op; }")
        pg.wait_for_function("() => __coda.length || __fine", timeout=10000)
        cond[:] = pg.evaluate("() => __files")
        return op
    def fino(pg, pref):
        while True:
            pg.wait_for_function("() => __coda.length || __fine", timeout=10000)
            o = pg.evaluate("() => __coda.length ? __coda[0].op : null")
            if not o or o.startswith(pref): return o
            gira(pg)
    def tutto(pg):
        while gira(pg): pass
        return pg.evaluate("() => __fine")
    def pwa_w(tag):
        pg, e = pagina(base1); werr.append(e); pg.evaluate(DRIVE_PWA); pg.evaluate("() => caricaFontiDrive()")
        pg.evaluate("(t) => { Stato.salva({ id: 'pz-w' + t, type: 'appunto', titolo: 'Scritto da ' + t, testo: t }); }", tag)
        return pg
    def leggi(fs, nome): return json.loads(next((f['testo'] for f in fs if f['name'] == nome), '{}'))
    def coerente(fs):
        i = leggi(fs, 'dati.p1.json'); ps = [leggi(fs, 'dati.%s.p%d.json' % (i.get('pos'), k + 1)) for k in range(i.get('parti') or 0)]
        return bool(ps) and all(p.get('serie') == i.get('serie') and p.get('parte') == k and p.get('parti') == i.get('parti') for k, p in enumerate(ps)), i, ps
    pa, pb = pwa_w('ipad'), pwa_w('iphone')
    # stato di partenza: le due posizioni esistono già (due scritture dell'iPad), l'indice punta su b
    for g in (1, 2):
        pa.evaluate("(g) => Stato.salva({ id: 'pz-w0', type: 'appunto', titolo: 'Partenza ' + g, testo: 'g' })", g)
        pa.evaluate("(f) => { window.__files = f; }", cond); pa.evaluate("() => Ponte.forse(Date.now(), true)"); cond[:] = pa.evaluate("() => __files")
    ok(leggi(cond, 'dati.p1.json').get('pos') == 'b' and any(f['name'] == 'dati.a.p1.json' for f in cond), 'W partenza: posizioni a e b su Drive, indice su b')
    for pg, t in ((pa, 'ipad'), (pb, 'iphone')):
        pg.evaluate("(t) => Stato.salva({ id: 'pz-w' + t, type: 'appunto', titolo: 'Cambiato da ' + t, testo: t })", t)
        pg.evaluate(CANCELLO, t)
        pg.evaluate("() => { Ponte.forse(Date.now(), true).then(r => { window.__fine = r; }); }")
    # iPad e iPhone leggono l'indice (pos b) → iPad scrive le parti in a (S1) → iPhone le sovrascrive (S2) → iPhone scrive l'indice → iPad scrive l'indice per ultimo
    fino(pa, 'carica dati.a'); fino(pb, 'carica dati.a'); gira(pa); gira(pb)
    rb = tutto(pb); ra = tutto(pa)
    va, i, ps = coerente(cond)
    ok(ra == 'scritto' and rb == 'scritto' and va, 'W1 due scrittori: l\'indice e le parti a cui punta sono della stessa serie (%s/%s, indice %s pos %s, parti %s)'
       % (ra, rb, i.get('serie'), i.get('pos'), [p.get('serie') for p in ps]))
    ids = {r['id'] for p in ps for r in p.get('records', [])}
    ok('pz-wipad' in ids, 'W1 l\'ultimo a scrivere (iPad) è quello che l\'artefatto legge (%s)' % sorted(x for x in ids if x.startswith('pz-w')))
    # artefatto: indice di una serie, parti coerenti di un'altra (oggi: «La PWA sta aggiornando» finché una PWA non cambia dati)
    def art_w(fs, attesa_avviso=True):
        a, e = pagina(base2, VISORE.replace('__FILES__', json.dumps(fs))); werr.append(e)
        if attesa_avviso: attesa(lambda: a.wait_for_function("() => /Dalla PWA/.test((" + AVVISI + ")())", timeout=15000))
        return a, a.evaluate(AVVISI), {r['id'] for r in a.evaluate(MIEI)}
    def cambia(fs, nome, **kw):
        out = json.loads(json.dumps(fs))
        for f in out:
            if f['name'] == nome: f['testo'] = json.dumps({**json.loads(f['testo']), **kw})
        return out
    pos = i.get('pos'); altra = 'a' if pos == 'b' else 'b'
    a2, av, m2 = art_w(cambia(cond, 'dati.p1.json', serie='serie-di-un-altro'))
    ok('Dalla PWA' in av and 'pz-wipad' in m2 and 'aggiornando' not in av, 'W2 indice e parti di serie diverse ma parti coerenti: l\'artefatto le legge subito (%s)' % av[:90])
    a2.close()
    a3, av, m3 = art_w(cambia(cond, 'dati.%s.p1.json' % pos, parti=2))
    exp = {r['id'] for r in leggi(cond, 'dati.%s.p1.json' % altra).get('records', []) if r['id'].startswith('pz-w')}
    ok('Dalla PWA' in av and exp and {x for x in m3 if x.startswith('pz-w')} == exp,
       'W3 parti dell\'indice a metà (manca la 2): l\'artefatto legge l\'altra posizione, coerente (%s, %s)' % (av[:90], sorted(exp)))
    a3.close()
    a4, av, _ = art_w(cambia(cambia(cond, 'dati.%s.p1.json' % pos, parti=2), 'dati.%s.p1.json' % altra, parti=2), False)
    a4.evaluate("UI.altroSez = 'dati'; vai('altro'); 0")
    riga_ok = attesa(lambda: a4.wait_for_function("() => /La PWA sta aggiornando/.test(document.querySelector('.ponte-esito')?.textContent || '')", timeout=15000))
    ok(riga_ok, 'W4 nessuna posizione coerente: lo stato si legge nella riga del ponte dell\'artefatto (%s)' % (a4.evaluate("() => document.querySelector('.ponte-esito')?.textContent") or '')[:110])
    a4.evaluate("document.querySelector('.ponte-esito').scrollIntoView({ block: 'center' }); 0")
    ok(a4.evaluate("() => document.documentElement.scrollWidth") <= 360, 'W4 a 360 px la riga lunga va a capo, niente scorrimento orizzontale')
    a4.screenshot(path=os.path.join(QUI, 'artifacts', 'ponte-due-scrittori-artefatto-360.png'))
    a4.close()
    # W5: un altro dispositivo riscrive l'indice a ogni giro: dopo 3 giri la PWA si ferma, lo dice nella riga e non salva la firma
    pc = pwa_w('mac')
    pc.evaluate("""() => { const o = Drive.scaricaTesto; window.__giri = 0;
      Drive.scaricaTesto = async id => { const f = __files.find(x => x.id === id); if (window.__altro && f.name === 'dati.p1.json') { __giri++; return JSON.stringify({ formato: 'imc-ponte-2', pos: 'a', serie: 'altro-' + __giri }); } return o(id); }; }""")
    pc.evaluate("() => Ponte.forse(Date.now(), true)")   # prima scrittura normale: l'indice esiste
    pc.evaluate("() => Stato.salva({ id: 'pz-wmac', type: 'appunto', titolo: 'Cambiato dal Mac', testo: 'mac' })")
    pc.evaluate("() => { window.__altro = 1; Drive.stato.email = 'prova@example.com'; UI.altroSez = 'dati'; vai('altro'); }"); pc.wait_for_selector('[data-ponte]', timeout=10000)
    r5 = pc.evaluate("() => Ponte.forse(Date.now(), true)")
    s5 = pc.evaluate("() => ({ s: JSON.parse(localStorage.getItem('imc-ponte') || '{}'), riga: document.querySelector('[data-ponte]')?.textContent || '', parti: __files.filter(f => /^dati\\.[ab]\\./.test(f.name)).length })")
    ok(r5 == 'errore' and not s5['s'].get('firma') and s5['riga'].startswith('Dati per Claude non scritti: un altro dispositivo') and pc.evaluate("() => __giri") == 4,
       'W5 3 giri senza un indice fermo (4 letture dell\'indice): niente indice nuovo, firma non salvata, la riga della PWA lo dice (%s, %s)' % (r5, s5['riga'][:70]))
    ok(pc.evaluate("() => document.documentElement.scrollWidth") <= 360, 'W5 a 360 px la riga della PWA va a capo, niente scorrimento orizzontale')
    pc.evaluate("async () => { document.querySelector('[data-ponte]').scrollIntoView({ block: 'center' }); await Promise.all(document.getAnimations().filter(a => a.effect?.getComputedTiming().iterations !== Infinity).map(a => a.finished.catch(() => 0))); }")
    pc.screenshot(path=os.path.join(QUI, 'artifacts', 'ponte-due-scrittori-pwa-360.png'))
    r6 = pc.evaluate("() => { window.__altro = 0; return Ponte.forse(Date.now() + 7e5); }")
    ok(r6 == 'scritto' and pc.evaluate("() => !JSON.parse(localStorage.getItem('imc-ponte')).m"), 'W5 al giro dopo, senza cambi nei dati, la PWA riscrive e la riga torna normale (%s)' % r6)
    # W6 (21/12, caso ❌ di P5): prima scrittura in assoluto di due dispositivi insieme, ponte vuoto. Tutti e due vedono la cartella vuota e
    # creano i file: su Drive restano nomi doppi. L'artefatto legge i più recenti e li trova interi; la scrittura dopo non si inceppa.
    cond[:] = []
    pd, pe = pwa_w('tab'), pwa_w('fon')
    for pg, t in ((pd, 'tab'), (pe, 'fon')):
        pg.evaluate(CANCELLO, t); pg.evaluate("() => { Ponte.forse(Date.now(), true).then(r => { window.__fine = r; }); }")
    fino(pd, 'carica dati.a'); fino(pe, 'carica dati.a'); gira(pd); gira(pe)
    re_, rd = tutto(pe), tutto(pd)
    doppi = sorted({f['name'] for f in cond if sum(g['name'] == f['name'] for g in cond) > 1})
    a6, av, m6 = art_w(json.loads(json.dumps(cond)))
    ok(rd == 'scritto' and re_ == 'scritto' and 'Dalla PWA' in av and m6 & {'pz-wtab', 'pz-wfon'},
       'W6 prima scrittura simultanea (nomi doppi %s): l\'artefatto legge dati interi (%s, %s)' % (doppi, av[:60], sorted(x for x in m6 if x.startswith('pz-w'))))
    a6.close()
    pd.evaluate("() => { window.__coda = []; Stato.salva({ id: 'pz-wtab2', type: 'appunto', titolo: 'Dopo', testo: 'dopo' }); }")
    pd.evaluate("() => { window.__fine = 0; Ponte.forse(Date.now() + 7e5, true).then(r => { window.__fine = r; }); }")
    r7 = tutto(pd)
    a7, av, m7 = art_w(json.loads(json.dumps(cond)))
    ok(r7 == 'scritto' and 'pz-wtab2' in m7, 'W6 la scrittura dopo, con i nomi doppi su Drive, arriva all\'artefatto (%s, %s)' % (r7, av[:60]))
    a7.close()
    ok(not any(werr), 'W nessun errore JS nelle due PWA e negli artefatti: %s' % [x[:2] for x in werr if x])

    # X (21/12, P8 lapidi magre, richiesta di B): una lapide magra passa dalla PWA all'artefatto senza diventare un record vivo né opaco.
    # Prima giro: l'evento eliminato 40 giorni fa arriva intero; poi la PWA lo snellisce (Stato.snellisci, +1 ms) e il giro dopo
    # l'artefatto ha la magra (senza date: prima di P8 riparaRec l'avrebbe messa tra gli opachi). Anche dopo la ricarica.
    px, ex = pagina(base1); werr.append(ex); px.evaluate(DRIVE_PWA); px.evaluate("() => caricaFontiDrive()")
    px.evaluate("""() => Stato.unisci([{ id: 'pz-x1', type: 'evento', updatedAt: Date.now() - 40 * 864e5, deleted: true, titolo: 'Lezione tolta',
      inizio: '2026-11-01T09:00', fine: '2026-11-01T10:00', note: 'n'.repeat(3000) }])""")
    px.evaluate("() => Ponte.forse(Date.now(), true)")
    ax, _, _ = art_w(px.evaluate("() => __files"))
    LAP = "() => { const r = Stato.rec.get('pz-x1'); return r ? { k: Object.keys(r).sort(), u: r.updatedAt, d: r.deleted } : null; }"
    VIVO_OPACO = "() => [Stato.tutti('evento').some(e => e.id === 'pz-x1'), Stato.esportaTutto().length - Stato.esporta().length]"
    x0 = ax.evaluate(LAP)
    ok(x0 and 'inizio' in x0['k'] and x0['d'], 'X primo giro: l\'artefatto ha la lapide intera (%s)' % x0)
    nx = px.evaluate("Stato.snellisci()")
    r = px.evaluate("() => Ponte.forse(Date.now() + 7e5, true)")
    ax.evaluate("(f) => { window.__files = f; document.querySelectorAll('.avviso, [role=status], .toast').forEach(x => x.remove()); }", px.evaluate("() => __files"))
    ax.evaluate("UI.altroSez = 'dati'; vai('altro'); 0")
    ax.wait_for_function("() => !!(" + SCHEDA + ")()")
    ax.click('section.card:has(h2:text-is("Google Drive")) button:text-is("Sincronizza con la PWA")')
    attesa(lambda: ax.wait_for_function("() => /Dalla PWA/.test((" + AVVISI + ")())", timeout=15000))
    x1 = ax.evaluate(LAP)
    ok(nx == 1 and r == 'scritto' and x1 and x1['k'] == ['deleted', 'id', 'type', 'updatedAt'] and x1['d'] and x1['u'] == x0['u'] + 1,
       'X la PWA snellisce (%s) e scrive (%s); nell\'artefatto arriva la magra con data + 1 ms (%s)' % (nx, r, x1))
    ok(ax.evaluate(VIVO_OPACO) == [False, 0], 'X nell\'artefatto la magra non è un evento vivo né un record opaco (%s)' % ax.evaluate(VIVO_OPACO))
    ax.reload(); ax.wait_for_selector('.tabbar')
    ok(ax.evaluate(LAP) == x1 and ax.evaluate(VIVO_OPACO) == [False, 0], 'X dopo la ricarica dell\'artefatto: ancora lapide magra, 0 opachi (%s)' % ax.evaluate(LAP))
    ax.close(); px.close()

    ok(not errs1, 'A nessun errore JS nella PWA: %s' % errs1[:3])
    ok(not errs2, 'B nessun errore JS nell\'artefatto: %s' % errs2[:3])
    br.close()

srv1.shutdown(); srv2.shutdown()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI' % len(err)))
raise SystemExit(1 if err else 0)
