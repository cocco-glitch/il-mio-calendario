"""Ponte parte 1 (15/12/2026, docs/scouting/2026-12-15-ponte-pwa-artefatto.md): i dati della PWA arrivano nell'artefatto con gli stessi id.
Prova nelle due build vere in Chromium a 360 px, con lo Stato vero dell'app (IndexedDB, Stato.unisci, lapidi).
- A PWA (dist/): Ponte.forse scrive ponte/dati.p1.json con tutti i record (appunti nuovi, una lapide); entro 10 minuti non riscrive.
- B artefatto (dist-artefatto/): all'apertura legge il ponte dal connettore e lo unisce da solo (avviso «N elementi nuovi o aggiornati»);
    un appunto modificato nell'artefatto dopo la PWA resta com'è; la lapide resta lapide.
- C tre giri andata e ritorno (nuovo, modifica, eliminazione nella PWA; «Aggiorna dalla PWA» nell'artefatto): 0 doppioni, stessi id.
- D scheda Google Drive dell'artefatto a 360 px: tre pulsanti, nessuno fuori dalla scheda, niente scorrimento orizzontale; foto.
- nessun errore JS nelle due build.
Servizi simulati: Drive della PWA (collegato, sottocartella, elencaTutti, carica) sostituito sull'oggetto Drive; nell'artefatto un
runtime del visore finto (window.claude) con il solo connettore `mcp` (search_files e download_file_content in base64), senza `db`
(la copia nella Nuvola risponde «non disponibile qui»)."""
import base64, json, os, subprocess
from playwright.sync_api import sync_playwright
from comune import servi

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
  Drive.carica = async (nome, parent, testo, mime, id) => { const t = new Date(Date.now() + n).toISOString();
    if (id) { const f = __files.find(x => x.id === id); f.testo = testo; f.modifiedTime = t; return id; }
    const f = { id: 'p' + n++, name: nome, parent, testo, modifiedTime: t }; __files.push(f); return f.id; }; }"""
# Runtime del visore finto: solo il connettore Drive; i file arrivano da window.__files (impostato dal test prima di ogni giro)
VISORE = """window.__files = __FILES__; window.__chiamate = [];
window.claude = { use: async c => c !== 'mcp' ? null : { async callTool(server, tool, input) {
  __chiamate.push(tool);
  if (tool === 'search_files') { const m = /title contains '([^']*)'/.exec(input.query), q = m ? m[1] : '';
    return { payload: { files: __files.filter(f => f.name.startsWith(q)).sort((a, b) => a.modifiedTime < b.modifiedTime ? 1 : -1)
      .map(f => ({ id: f.id, title: f.name, mimeType: 'application/json', modifiedTime: f.modifiedTime, parentId: f.parent })) } }; }
  if (tool === 'download_file_content') { const f = __files.find(x => x.id === input.fileId);
    const b = new TextEncoder().encode(f.testo); let s = ''; for (const x of b) s += String.fromCharCode(x);
    return { content: [{ type: 'resource', resource: { uri: 'gdrive://' + f.id, mimeType: 'application/json', blob: btoa(s) } }] }; }
  throw Object.assign(new Error('strumento non previsto: ' + tool), { code: 'x' }); } } };"""
SCHEDA = "() => [...document.querySelectorAll('section.card')].find(s => s.querySelector('h2')?.textContent === 'Google Drive')"
AVVISI = "() => [...document.querySelectorAll('.avviso, [role=status], .toast')].map(x => x.textContent).join(' | ')"
MIEI = "() => Stato.esporta().filter(r => r.id.startsWith('pz-')).map(r => ({ id: r.id, u: r.updatedAt, d: !!r.deleted, t: r.titolo }))"

with sync_playwright() as p:
    br = p.chromium.launch()
    def pagina(base, init=None):
        ctx = br.new_context(viewport={'width': 360, 'height': 780})
        if init: ctx.add_init_script(script=init)
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
        return pg, errs

    # ---------- A. PWA: scrittura ----------
    pwa, errs1 = pagina(base1)
    pwa.evaluate(DRIVE_PWA)
    pwa.evaluate("""() => { for (const [id, t] of [['pz-1', 'Fisiologia: potenziale d’azione'], ['pz-2', 'Microeconomics: supply and demand'], ['pz-3', 'Da eliminare']])
      Stato.salva({ id, type: 'appunto', titolo: t, testo: t }); Stato.elimina('pz-3'); }""")
    r = pwa.evaluate("async () => { await caricaFontiDrive(); return await Ponte.forse(); }")
    files = pwa.evaluate("() => __files")
    x = json.loads(files[0]['testo']) if files else {}
    tot = pwa.evaluate("() => Stato.esporta().length")
    ok(r == 'scritto' and [f['name'] for f in files] == ['dati.p1.json'] and files[0]['parent'] == 'cart-ponte', 'A la PWA scrive ponte/dati.p1.json (%s, %s)' % (r, [f['name'] for f in files]))
    ok(x.get('formato') == 'imc-ponte-1' and x.get('parti') == 1 and len(x.get('records', [])) == tot, 'A tutti i record della PWA nella parte (%d su %d)' % (len(x.get('records', [])), tot))
    ok(any(r['id'] == 'pz-3' and r.get('deleted') for r in x.get('records', [])), 'A la lapide di pz-3 viaggia come lapide')
    pwa.evaluate("Stato.salva({ id: 'pz-4', type: 'appunto', titolo: 'tardi', testo: 'tardi' }); 0")
    ok(pwa.evaluate("() => Ponte.forse()") == 'attesa' and len(pwa.evaluate("() => __files")) == 1, 'A entro 10 minuti non riscrive («attesa»)')

    # ---------- B. artefatto: lettura all'apertura ----------
    # un appunto già nell'artefatto, modificato dopo la PWA: deve restare il suo
    art, errs2 = pagina(base2, VISORE.replace('__FILES__', json.dumps(files)))
    art.evaluate("Stato.salva({ id: 'pz-2', type: 'appunto', titolo: 'Modificato nell’artefatto', testo: 'x', updatedAt: Date.now() + 5000 }); 0")
    art.wait_for_function("() => /dalla PWA/.test((" + AVVISI + ")())", timeout=15000)
    av = art.evaluate(AVVISI)
    m = {r['id']: r for r in art.evaluate(MIEI)}
    ok('search_files' in art.evaluate("() => __chiamate") and 'download_file_content' in art.evaluate("() => __chiamate"), 'B all\'apertura legge il ponte dal connettore (%s)' % art.evaluate("() => __chiamate"))
    ok('nuovi o aggiornati dalla PWA' in av, 'B avviso all\'apertura: %s' % av[:100])
    ok(sorted(m) == ['pz-1', 'pz-2', 'pz-3'] and m['pz-3']['d'] and m['pz-1']['t'] == 'Fisiologia: potenziale d’azione', 'B stessi id, la lapide resta lapide: %s' % sorted(m))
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
        art.click('section.card:has(h2:text-is("Google Drive")) button:text-is("Aggiorna dalla PWA")')
        art.wait_for_function("() => /dalla PWA/.test((" + AVVISI + ")())", timeout=15000)
        ids_a = [r['id'] for r in art.evaluate(MIEI)]
        ids_p = [r['id'] for r in pwa.evaluate(MIEI)]
        ok(r == 'scritto' and len(ids_a) == len(set(ids_a)) and sorted(ids_a) == sorted(ids_p), 'C giro %d: %s, stessi id nei due posti, 0 doppioni (%d)' % (g, r, len(ids_a)))
    m = {r['id']: r for r in art.evaluate(MIEI)}
    ok(m['pz-n1']['d'] and m['pz-n2']['d'] and not m['pz-n3']['d'] and m['pz-1']['t'] == 'Fisiologia, giro 3', 'C dopo 3 giri: eliminati restano eliminati, ultimo nuovo vivo, modifica dell\'ultimo giro arrivata')
    ok(art.evaluate("() => Stato.esporta().length") == len(set(r['id'] for r in art.evaluate("() => Stato.esporta()"))), 'C nessun id doppio in tutto lo Stato dell\'artefatto')
    art.click('section.card:has(h2:text-is("Google Drive")) button:text-is("Aggiorna dalla PWA")')
    art.wait_for_function("() => /Nessuna novità dalla PWA/.test((" + AVVISI + ")())", timeout=15000)
    ok(True, 'C quarto tocco senza novità: «Nessuna novità dalla PWA»')

    # ---------- D. scheda a 360 px ----------
    pos = art.evaluate("""() => { const s = (""" + SCHEDA + """)(), b = [...s.querySelectorAll('.bottoni button')], r = s.getBoundingClientRect();
      return { nomi: b.map(x => x.textContent), righe: [...s.querySelectorAll('.bottoni')].map(d => new Set([...d.children].map(x => Math.round(x.getBoundingClientRect().top))).size),
               dentro: b.every(x => x.getBoundingClientRect().right <= r.right + 0.5 && x.scrollWidth <= x.clientWidth + 1), largo: document.documentElement.scrollWidth }; }""")
    ok(pos['nomi'] == ['Copia ora', 'Prova Drive', 'Aggiorna dalla PWA'], 'D pulsanti: %s' % pos['nomi'])
    ok(pos['righe'] == [1, 1] and pos['dentro'] and pos['largo'] <= 360, 'D a 360 px: «Copia ora» e «Prova Drive» su una riga, «Aggiorna dalla PWA» sulla sua; testo intero, dentro la scheda, niente scorrimento (%s)' % pos)
    art.evaluate("document.querySelectorAll('.avviso, [role=status], .toast').forEach(x => x.remove()); (" + SCHEDA + ")().scrollIntoView(); 0")
    art.screenshot(path=os.path.join(QUI, 'artifacts', 'ponte-scheda-360.png'))
    ok(not errs1, 'A nessun errore JS nella PWA: %s' % errs1[:3])
    ok(not errs2, 'B nessun errore JS nell\'artefatto: %s' % errs2[:3])
    br.close()

srv1.shutdown(); srv2.shutdown()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI' % len(err)))
raise SystemExit(1 if err else 0)
