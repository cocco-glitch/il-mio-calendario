"""Carattere di Wind (20/12/2026, voce 3 di B, approvata dall'utente): Amichevole (predefinito), Diretto, Coach, Professore, Ironico.
Si sceglie in Altro › Studio e AI; vale per la chat di Wind e per le rispiegazioni (lezione e «perché ho sbagliato» del quiz).
La frase del carattere viene da un posto solo (carattereWind, in app.js) e porta sempre lo stesso vincolo: i fatti restano quelli delle fonti.
- A Altro › Studio e AI a 360 px: «Carattere di Wind» con 5 voci in ordine, Amichevole se non scelto; la riga sta nello schermo.
- B scelta salvata nel record «impostazioni» (quello sincronizzato), anche dopo il ricaricamento.
- C carattereWind(): frase diversa per ognuno dei 5, vincolo identico in tutti; predefinito = Amichevole.
- D quiz (promptMicro): forma breve del carattere, il prompt resta entro 120 parole.
- E lezione: il prompt della rispiegazione dopo un errore finisce con il carattere scelto e mantiene «Usa SOLO le pagine».
- F nomeModello (ora in app.js, un solo elenco dei livelli di Claude): «claude-complex» → «Claude · Avanzato».
- H revisione della mappa (chunk mappe-revisione.js, voce 3b): il sistema chiude con il carattere scelto e chiede ancora SOLO i brani.
- G 0 errori di pagina.
Servizi simulati: window.claude (sample della lezione e delle rispiegazioni, tts) da test/lezione_rispiega_voce.py. Chromium 360×780, build artefatto."""
import os, re, sys, json, subprocess
RAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, os.path.join(RAD, 'test'))
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
src = open(os.path.join(RAD, 'test', 'lezione_rispiega_voce.py')).read()
ns = {'json': json}; exec(re.search(r"^BIO = .*?(?=^aspetta = )", src, re.S | re.M).group(0), ns)
# registra i prompt delle rispiegazioni prima di passarli al sample del test della lezione
SPIA = """(() => { const u = window.claude.use; window.__rip_p = []; window.claude.use = async c => { const f = await u(c); return c !== 'sample' ? f
  : async (t, o) => { const p = t.map(x => typeof x.content === 'string' ? x.content : JSON.stringify(x.content)).join('\\n'); if (p.includes('ha sbagliato')) window.__rip_p.push(p); return f(t, o); }; }; })()"""
VINCOLO = 'Cambia solo il modo di parlare: fatti, numeri e citazioni restano quelli delle fonti.'
ATTESE = [('amichevole', 'Amichevole', 'caldo e incoraggiante'), ('diretto', 'Diretto', 'asciutto ed essenziale'), ('coach', 'Coach', 'come un allenatore'),
          ('professore', 'Professore', 'rigoroso come un docente'), ('ironico', 'Ironico', 'battuta leggera e bonaria')]
with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(ns['SAMPLE']); ctx.add_init_script(ns['TTS']); ctx.add_init_script(SPIA); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    apri = "() => { document.querySelectorAll('dialog, .aiuto, .foglio-sfondo').forEach(x => x.remove()); UI.altroSez = 'studio'; vai('altro'); }"
    pg.evaluate(apri); pg.wait_for_selector('select.carattere-wind')
    s = pg.locator('select.carattere-wind')
    voci = s.locator('option').evaluate_all("o => o.map(x => [x.value, x.textContent])")
    ok(voci == [[k, e] for k, e, _ in ATTESE], f'A cinque caratteri in ordine {voci}')
    ok(s.input_value() == 'amichevole', 'A predefinito Amichevole')
    r = s.bounding_box(); ok(r and r['x'] >= 0 and r['x'] + r['width'] <= 360, f'A il selettore sta nei 360 px ({r})')
    ok('Carattere di Wind' in pg.locator('.riga', has=s).inner_text(), 'A la riga si chiama «Carattere di Wind» (non «tono»)')
    s.select_option('coach')
    ok(pg.evaluate("() => imp().carattereWind") == 'coach', 'B scelta nel record impostazioni')
    pg.reload(); pg.wait_for_selector('.tabbar'); pg.evaluate(apri); pg.wait_for_selector('select.carattere-wind')
    ok(pg.locator('select.carattere-wind').input_value() == 'coach' and pg.evaluate("() => Stato.rec.get('impostazioni').carattereWind") == 'coach', 'B dopo il ricaricamento resta Coach')
    frasi = {}
    for k, _, pezzo in ATTESE:
        frasi[k] = pg.evaluate("k => { const i = imp(); i.carattereWind = k; return carattereWind(); }", k)
        ok(pezzo in frasi[k] and frasi[k].endswith(VINCOLO), f'C {k}: «{pezzo}» e vincolo delle fonti')
    ok(len(set(frasi.values())) == 5, 'C cinque frasi diverse')
    ok(pg.evaluate("() => { const i = imp(); delete i.carattereWind; return carattereWind(); }") == frasi['amichevole'], 'C senza scelta = Amichevole')
    lunga = 'parola ' * 200
    for k, _, _ in ATTESE:
        p = pg.evaluate("k => { imp().carattereWind = k; return Neuro.promptMicro({ q: '" + lunga + "', corretta: 'A', scelta: 'B', tono: 'didattico_chiaro', car: carattereWind(true) }); }", k)
        ok(pg.evaluate("k => carattereWind(true)", k) in p and len(p.split()) <= 120, f'D quiz {k}: forma breve nel prompt, {len(p.split())} parole ≤ 120')
    # E lezione con Professore: errore → prompt della rispiegazione
    pg.evaluate("() => { const i = imp(); i.carattereWind = 'professore'; Stato.salva(i); }")
    pg.evaluate(ns['LIBRO'], ['lz-bio', 'Fisiologia', 'Fisiologia', ns['BIO']])
    pg.evaluate("() => { document.querySelectorAll('dialog').forEach(x => x.remove()); return caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'); }")
    pg.evaluate("() => Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrana', concetti: ['potenziale di membrana', 'pompa sodio potassio'] })")
    pg.wait_for_selector('.lz-dom .lz-q', timeout=15000)
    pg.locator('.lz-dom .lz-q').nth(0).locator('.qz-opz-b', has_text='Dal colore').click()
    pg.wait_for_function("() => window.__rip_p.length >= 1", timeout=15000)
    p = pg.evaluate("() => window.__rip_p[0]")
    ok(frasi['professore'] in p and 'Usa SOLO le pagine' in p, 'E rispiegazione della lezione: carattere Professore e «Usa SOLO le pagine»')
    ok(p.index(frasi['professore']) < p.index('[p. 1]') if '[p. 1]' in p else True, 'E il carattere sta prima delle pagine del libro')
    ok(pg.evaluate("() => nomeModello('claude-complex')") == 'Claude · Avanzato' and pg.evaluate("() => nomeModello('claude-sonnet-x')") == 'claude-sonnet-x', 'F nomi dei livelli di Claude da app.js')
    # H revisione della mappa con Coach (chunk vero, caricato come dall'editor)
    pg.evaluate("() => caricaChunk('mappe.js', () => typeof MappaModello !== 'undefined').then(() => caricaChunk('mappe-revisione.js', () => typeof MappaRevisione !== 'undefined'))")
    h = pg.evaluate("""() => { imp().carattereWind = 'coach'; const N = (id, t, padre, rel) => ({ id, t, padre, rel, x: 0, y: 0 });
      const m = { id: 'mp-h', type: 'mappa', titolo: 'Membrana', legami: [], nodi: [N('n1', 'Potenziale di membrana', null), N('n2', 'Potenziale di riposo', 'n1', 'a riposo vale')] };
      return [MappaRevisione.prompt(m, [{ p: '42', t: 'Il potenziale di riposo vale circa -70 mV.' }])[0].content, carattereWind()]; }""")
    ok(h[0].endswith(h[1]) and 'come un allenatore' in h[1] and 'SOLO i BRANI' in h[0], 'H revisione della mappa: carattere Coach in fondo al sistema, SOLO i brani')
    ok(not perr, f'G 0 errori di pagina {perr[:2]}')
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else f'{len(err)} FALLITI')
sys.exit(1 if err else 0)
