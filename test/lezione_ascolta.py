"""
R3 «Ascolta la lezione» (16/12/2026, scheda docs/scouting/2026-12-16-lezione-ascoltata.md; scelte dell'utente 1a, 2b, 3a, 4a).
Chromium 360 px su dist-artefatto/, `sample` finto del visore. Nessun servizio vero: Claude, voce, Wake Lock e libri sono simulati.
Biologia in italiano con la voce del sistema (speechSynthesis finta); economia in inglese con la voce di Claude (`tts` finta).
- A: nella barra della lezione c'è 🔊, spento; da spento non si dice nulla.
- B: acceso → «Concetto 1 di 2: …», poi i paragrafi senza le citazioni «[p. N]», il paragrafo detto evidenziato (.ora) e solo
     lui a schermo; schermo tenuto acceso (Wake Lock); poi la domanda e le opzioni «A: …» nell'ordine a schermo.
- C: tocco sulla giusta → «Giusto.», la risposta, la prima frase della spiegazione; esito nel record della lezione.
- D: tocco sulla sbagliata → «Sbagliato.» e, quando arriva, «Wind lo rispiega:» con la rispiegazione.
- E: «Perché…?» (4a): la voce la legge e chiede di pensare; «Sentila» legge la risposta attesa; nessuna chiamata a Claude.
- F: finite le domande va da sola al concetto dopo; all'ultimo dice di toccare «Fine» e la lezione resta aperta.
- G: ⏸ ferma la voce, ▶ riprende; il ritmo cambia la velocità (anche di quiz e flashcard: stessa voce) e resta sul dispositivo.
- H: spegnere ferma la voce e lascia lo schermo; la preferenza è quella di quiz e flashcard (imc-ascolta).
- I: registro d'uso: il tempo d'ascolto conta per la lezione (`lz`, stessa chiave) solo dopo 3 min senza tocchi (niente doppio
     conteggio col tempo a schermo); l'ascolto (`voc`) dice «lezione».
- J: nell'artefatto con la voce di Claude (`tts`): le righe vanno a Claude con la lingua giusta (opzione inglese «en», frasi dell'app
     «it»), la voce del sistema tace.
- K: 360 px senza scorrimento laterale; tasto «Lezione con Wind»: 4ª voce «Ascolta la lezione»; tutorial e riga NOVITA.
"""
import json, os, re, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA, aiuti_con_archivio

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
subprocess.run(['git', 'checkout', '-q', 'studio/pacchetti'], cwd=RAD, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

BIO = ['Il potenziale di membrana a riposo dipende dalla diversa concentrazione degli ioni ai due lati della membrana della cellula nervosa.',
       'I canali del potassio aperti a riposo lasciano uscire il potassio e rendono negativo l\'interno della cellula rispetto all\'esterno.',
       'La pompa sodio potassio usa ATP per portare fuori tre ioni sodio e dentro due ioni potassio, mantenendo i gradienti nel tempo.']
ECO = ['Fiscal policy is the use of government spending and taxation to influence aggregate demand in the economy during a recession.',
       'Expansionary fiscal policy increases government spending or cuts taxes, shifting aggregate demand to the right and raising output.',
       'Contractionary fiscal policy reduces spending or raises taxes to slow an overheating economy and lower the inflation rate over time.']
D_BIO1 = {'domande': [
    {'q': 'Da cosa dipende il potenziale di membrana a riposo?', 'opts': ['Dalla diversa concentrazione degli ioni', 'Dal colore della cellula', 'Dalla temperatura esterna', 'Dal numero di nuclei'],
     'giusta': 'Dalla diversa concentrazione degli ioni', 'spieg': 'Dipende dai gradienti ionici ai due lati. Il resto non c\'entra [p. 1].'},
    {'q': 'Quale ione esce dai canali aperti a riposo?', 'opts': ['Il potassio', 'Il sodio', 'Il calcio', 'Il cloro'], 'giusta': 'Il potassio', 'spieg': 'Esce il potassio [p. 2].'}],
    'perche': {'q': 'Perché l\'interno della cellula è negativo a riposo?', 'attesa': 'Perché il potassio esce e lascia dentro cariche negative [p. 2].'}}
D_BIO2 = {'domande': [
    {'q': 'Quanti ioni sodio porta fuori la pompa?', 'opts': ['Tre', 'Due', 'Uno', 'Quattro'], 'giusta': 'Tre', 'spieg': 'Tre sodio fuori e due potassio dentro [p. 3].'}]}
D_ECO1 = {'domande': [
    {'q': 'Quale politica aumenta la spesa pubblica in recessione?', 'opts': ['The government spends more', 'The central bank raises the rates', 'Taxes go up for everyone', 'Imports are banned by the state'],
     'giusta': 'The government spends more', 'spieg': 'La politica espansiva sposta la domanda a destra [p. 2].'}]}
D_ECO2 = {'domande': [
    {'q': 'A cosa serve la politica restrittiva?', 'opts': ['A frenare l\'inflazione', 'Ad alzare la produzione', 'A svalutare la moneta', 'A ridurre le esportazioni'],
     'giusta': 'A frenare l\'inflazione', 'spieg': 'Rallenta un\'economia surriscaldata [p. 3].'}]}

SAMPLE = """window.__chiamate = []; window.__tts = null; window.claude = { use: async c => c === 'tts' ? window.__tts : c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => typeof t.content === 'string' ? t.content : JSON.stringify(t.content)).join('\\n'); window.__chiamate.push(p);
  let t;
  if (p.includes('domande di verifica')) t = JSON.stringify(p.includes('«potenziale di membrana»') ? %s : p.includes('«pompa sodio potassio»') ? %s : p.includes('«expansionary fiscal policy»') ? %s : %s);
  else if (p.includes('ha sbagliato')) { await new Promise(r => setTimeout(r, 400)); t = 'Rispiegazione del punto con un esempio [p. 2].'; }
  else if (p.includes('«potenziale di membrana»')) t = 'Il potenziale a riposo nasce dai gradienti degli ioni [p. 1].\\n\\nI canali del potassio lo rendono negativo [p. 2].';
  else if (p.includes('«pompa sodio potassio»')) t = 'La pompa usa ATP per mantenere i gradienti [p. 3].';
  else if (p.includes('«expansionary fiscal policy»')) t = 'La politica fiscale espansiva (expansionary fiscal policy) aumenta la domanda aggregata [p. 2].';
  else t = 'La politica restrittiva frena l\\'inflazione [p. 3].';
  return { text: t, modelTierApplied: o.modelTier, modelApplied: null }; } };""" % (json.dumps(D_BIO1), json.dumps(D_BIO2), json.dumps(D_ECO1), json.dumps(D_ECO2))
# voce del sistema: registra frase, lingua, velocità e il paragrafo evidenziato in quel momento; finisce dopo __lento ms;
# cancel() interrompe come Chromium (onerror sulle frasi in coda)
VOCE = """(() => { window.__detto = []; window.__lento = 0; let coda = [];
  class U { constructor(t) { this.text = t; this.lang = ''; this.rate = 1; } }
  const s = { get speaking() { return coda.length > 0; },
    speak(u) { const o = document.querySelector('.lz-testo p.ora'), vis = [...document.querySelectorAll('.lz-testo p')].filter(p => p.offsetParent).length;
      __detto.push({ t: u.text, l: u.lang, r: u.rate, ora: o ? o.textContent : '', vis });
      const x = { u, id: 0 }; coda.push(x);
      const via = () => { const k = coda.indexOf(x); if (k >= 0) coda.splice(k, 1); };
      const fine = () => { via(); u.onend && u.onend(); };
      x.id = setTimeout(() => { if (coda[0] === x) fine(); else { const ch = setInterval(() => { if (!coda.includes(x)) clearInterval(ch); else if (coda[0] === x) { clearInterval(ch); setTimeout(fine, window.__lento); } }, 5); } }, window.__lento); },
    cancel() { __detto.push({ stop: 1 }); const c = coda; coda = []; c.forEach(x => { clearTimeout(x.id); x.u.onerror && x.u.onerror({ error: 'interrupted' }); }); },
    getVoices() { return [{ lang: 'it-IT', localService: true, name: 'it' }, { lang: 'en-US', localService: true, name: 'en' }]; } };
  Object.defineProperty(window, 'speechSynthesis', { value: s, configurable: true }); window.SpeechSynthesisUtterance = U;
  window.__wl = []; Object.defineProperty(navigator, 'wakeLock', { configurable: true, value: { request: async () => { __wl.push('req');
    return { released: false, async release() { __wl.push('rel'); this.released = true; } }; } } }); })()"""
# voce di Claude (contratto tts): speak(righe) registra testo, lingua e velocità; stop() interrompe (le speak in corso rifiutano)
TTS = """(() => { window.__tl = []; let rif = [];
  window.__tts = { speak(x) { const r = Array.isArray(x) ? x : [{ text: x }]; r.forEach(l => __tl.push({ t: l.text, l: l.language || '', r: l.rate || 1 }));
      return new Promise((ok, no) => { rif.push(no); setTimeout(() => { rif = rif.filter(f => f !== no); ok(); }, 0); }); },
    add(x) { return this.speak(x); }, stop() { __tl.push({ stop: 1 }); const r = rif; rif = []; r.forEach(f => f({ code: 'viewer_stopped' })); },
    onState() {}, onLine() {}, onPosition() {}, pause() {}, resume() {}, setRate() {} }; })()"""
detto = lambda pg: pg.evaluate("() => __detto.filter(x => x.t).map(x => x.t)")
def aspetta(pg, js, ms=6000):
    pg.wait_for_function(js, timeout=ms)
LIBRO = """([id, nome, mat, s]) => Promise.all([Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia: mat, fonte: 'auto', mappa: null,
    pdf: [{ nome: id + '.pdf', id: 'locale-' + id, versione: 'v1', pagine: 3 }] }), TestoPdf.inCache('bib:locale-' + id, 'eol', s)])"""

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script(VOCE); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate(LIBRO, ['lz-bio', 'Fisiologia', 'Fisiologia', BIO])
    pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
    pg.evaluate("() => caricaChunk('uso.js', () => typeof Uso !== 'undefined').then(() => { window.__uso = []; const o = Uso.a; Uso.a = (...a) => { window.__uso.push(a); return o(...a); }; })")

    # A. 🔊 nella barra della lezione, spento
    pg.evaluate("() => { Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrana', concetti: ['potenziale di membrana', 'pompa sodio potassio'] }); }")
    pg.wait_for_selector('.lz-dom .lz-q', timeout=10000)
    tasto = pg.locator('.visore [data-az="ascolta"]')
    ok(tasto.count() == 1 and tasto.get_attribute('aria-pressed') == 'false' and not detto(pg), 'A: 🔊 nella barra della lezione, spento, nessuna frase')

    # B. acceso: titolo del concetto, paragrafi senza citazioni ed evidenziati, poi domanda e opzioni
    tasto.click()
    aspetta(pg, "() => __detto.some(x => x.t && /^Da cosa dipende/.test(x.t))")
    d = pg.evaluate("() => __detto.filter(x => x.t)")
    t = [x['t'] for x in d]
    ok(tasto.get_attribute('aria-pressed') == 'true' and pg.evaluate("localStorage.getItem('imc-ascolta')") == '1', 'B: acceso, stessa preferenza di quiz e flashcard')
    ok(t[0] == 'Concetto 1 di 2: potenziale di membrana.' and d[0]['l'] == 'it-IT', 'B: prima «Concetto 1 di 2: …» (%s)' % t[:1])
    ok(t[1] == 'Il potenziale a riposo nasce dai gradienti degli ioni.' and t[2] == 'I canali del potassio lo rendono negativo.', 'B: paragrafi senza «[p. N]» (%s)' % t[1:3])
    ok(d[1]['ora'].startswith('Il potenziale a riposo') and d[2]['ora'].startswith('I canali del potassio') and d[1]['vis'] == 1, 'B: il paragrafo detto è evidenziato e solo lui a schermo (%s)' % [(x['ora'][:15], x['vis']) for x in d[1:3]])
    k = t.index('Da cosa dipende il potenziale di membrana a riposo?')
    opz = [re.sub(r'\s+', ' ', re.sub(r'^[A-E]\s*', '', x)).strip() for x in pg.locator('.lz-dom .lz-q').nth(0).locator('.qz-opz-b').all_inner_texts()]
    aspetta(pg, "() => __detto.filter(x => x.t).length >= %d" % (k + 5))
    t = detto(pg)
    ok(t[k + 1:k + 5] == ['%s: %s.' % ('ABCD'[i], o) for i, o in enumerate(opz)], 'B: opzioni «A: …» nell\'ordine a schermo (%s)' % t[k + 1:k + 3])
    ok(pg.evaluate("__wl[0]") == 'req', 'B: schermo tenuto acceso (Wake Lock)')
    ok(pg.locator('.lz-voce [data-az="voce"]').count() == 1 and pg.evaluate("(() => { const r = document.querySelector('.lz-voce').getBoundingClientRect(); return r.right <= 360; })()"),
       'B: nella barra d\'ascolto «Voce» apre la scelta della voce (154), la barra resta nei 360 px')

    # C. giusta → esito, risposta, prima frase della spiegazione; esito salvato
    pg.evaluate("() => { __detto.length = 0; }")
    pg.locator('.lz-dom .lz-q').nth(0).locator('.qz-opz-b', has_text='Dalla diversa concentrazione').click()
    aspetta(pg, "() => __detto.some(x => x.t === 'Giusto.')")
    aspetta(pg, "() => __detto.some(x => x.t && /^Quale ione esce/.test(x.t))")
    t = detto(pg)
    ok(t[:4] == ['Giusto.', 'La risposta è:', 'Dalla diversa concentrazione degli ioni.', 'Dipende dai gradienti ionici ai due lati.'], 'C: esito, risposta e prima frase (%s)' % t[:4])
    ok(pg.evaluate("Lezione.tutte()[0].schermate[0].domande[0].esiti") == [1], 'C: esito nel record della lezione')

    # D. sbagliata → «Sbagliato.», poi la rispiegazione di Wind quando arriva
    pg.evaluate("() => { __detto.length = 0; }")
    pg.locator('.lz-dom .lz-q').nth(1).locator('.qz-opz-b', has_text='Il sodio').click()
    aspetta(pg, "() => __detto.some(x => x.t && /^Rispiegazione del punto/.test(x.t))", 8000)
    t = detto(pg)
    ok(t[0] == 'Sbagliato.' and 'Wind lo rispiega:' in t and t[t.index('Wind lo rispiega:') + 1] == 'Rispiegazione del punto con un esempio.', 'D: sbagliata, poi la rispiegazione senza citazioni (%s)' % t)

    # E. «Perché…?»: letta, «Sentila» legge la risposta attesa, nessun giudizio di Claude
    aspetta(pg, "() => __detto.some(x => x.t && /^Perché l'interno/.test(x.t))")
    aspetta(pg, "() => !!document.querySelector('.lz-dom .qz-elabora .lz-sentila')")
    t = detto(pg)
    ok(any('Sentila' in x for x in t[t.index("Perché l'interno della cellula è negativo a riposo?"):]), 'E: la voce chiede di pensare e poi toccare «Sentila» (%s)' % t[-2:])
    pg.evaluate("() => { __detto.length = 0; }")
    pg.locator('.lz-dom .qz-elabora .lz-sentila').click()
    aspetta(pg, "() => __detto.some(x => x.t && /^Perché il potassio esce/.test(x.t))")
    t = detto(pg)
    ok(t[:2] == ['La risposta attesa è:', 'Perché il potassio esce e lascia dentro cariche negative.'], 'E: «Sentila» legge la risposta attesa dal libro (%s)' % t[:2])
    ok(not [c for c in pg.evaluate("window.__chiamate") if 'Valuta la risposta' in c], 'E: nessuna chiamata a Claude per il «perché» (0 token)')

    # F. da sola al concetto dopo
    aspetta(pg, "() => __detto.some(x => x.t === 'Concetto 2 di 2: pompa sodio potassio.')", 8000)
    ok(pg.evaluate("Lezione.tutte()[0].pos") == 1, 'F: finite le domande, va da sola al concetto 2')

    # G. ⏸ / ▶ e ritmo
    aspetta(pg, "() => __detto.some(x => x.t && /^Quanti ioni sodio/.test(x.t))")
    pg.evaluate("() => { __lento = 300; __detto.length = 0; }")
    pg.locator('.lz-voce [data-az="ritmo"]').click()
    ritmo = pg.evaluate("localStorage.getItem('imc-voce-ritmo')")
    pg.locator('.lz-voce [data-az="pausa"]').click()
    aspetta(pg, "() => __detto.some(x => x.stop) && document.querySelector('.lz-voce [data-az=pausa]').getAttribute('aria-pressed') === 'true'")
    # l'assenza di un evento non ha una condizione da aspettare: si guarda per 1 s (3 frasi da 300 ms) che non arrivi nessuna frase nuova
    muto = pg.evaluate("() => new Promise(r => { const n = __detto.filter(x => x.t).length; setTimeout(() => r(__detto.filter(x => x.t).length === n), 1000); })")
    ok(muto, 'G: ⏸ ferma la voce e non riparte da sola')
    pg.locator('.lz-voce [data-az="pausa"]').click()
    aspetta(pg, "() => __detto.some(x => x.t && /^Quanti ioni sodio/.test(x.t))")
    r = pg.evaluate("__detto.filter(x => x.t).map(x => x.r)")
    ok(ritmo == '1.25' and r and all(abs(x - 1.25) < 1e-6 for x in r), 'G: ▶ riprende dalla domanda; ritmo 1,25× salvato e usato (%s, %s)' % (ritmo, r[:3]))
    pg.evaluate("() => { __lento = 0; }")

    # F (fine): all'ultimo concetto dice di toccare «Fine»; la lezione resta aperta
    q = pg.locator('.lz-dom .lz-q').nth(0)
    aspetta(pg, "() => __detto.some(x => x.t && /: Quattro\\.$/.test(x.t))")
    q.locator('.qz-opz-b', has_text='Tre').click()
    aspetta(pg, "() => __detto.some(x => x.t && /Fine/.test(x.t) && /salv/.test(x.t))")
    ok(pg.locator('.lz').count() == 1 and pg.evaluate("Lezione.tutte()[0].pos") == 1, 'F: all\'ultimo concetto «tocca Fine», la lezione resta aperta')

    # I. registro d'uso
    uso = pg.evaluate("() => window.__uso.map(a => [a[0], a[1], !!a[2], typeof a[3]])")
    chiave = 'lz-bio:1-3'
    ok(['lz', chiave, False, 'function'] in uso, 'I: l\'ascolto apre un tempo `lz` con la stessa chiave della lezione (%s)' % uso)
    ok(any(a[0] == 'voc' and a[1] == 'lezione' for a in uso), 'I: l\'ascolto (`voc`) dice «lezione»')
    viv = pg.evaluate("""() => { const f = window.__uso.find(a => a[0] === 'lz' && !a[2] && typeof a[3] === 'function')[3]; __lento = 2000;
      document.querySelector('.lz-voce [data-az="pausa"]').click(); document.querySelector('.lz-voce [data-az="pausa"]').click();
      return new Promise(ok => setTimeout(() => { const n = Date.now, a = f(); Date.now = () => n() + 200000; const b = f(); Date.now = n; ok([a, b]); }, 300)); }""")
    ok(viv == ['pausa', True], 'I: mentre parla conta solo dopo 3 min senza tocchi (prima resta il tempo a schermo) (%s)' % viv)
    pg.evaluate("() => { __lento = 0; }")

    # H. spegnere
    pg.evaluate("() => { __detto.length = 0; }")
    tasto.click()
    ok(pg.evaluate("__detto.some(x => x.stop)") and pg.evaluate("localStorage.getItem('imc-ascolta')") != '1' and pg.evaluate("__wl.includes('rel')"),
       'H: spento: voce ferma, preferenza spenta, schermo lasciato')
    ok(pg.locator('.lz-voce').count() == 0 and pg.locator('.lz.ascolto').count() == 0, 'H: spento: niente barra della voce, testo intero')
    ok(pg.evaluate("document.documentElement.scrollWidth <= 360"), 'K: 360 px senza scorrimento laterale')
    tasto.click(); aspetta(pg, "() => !!document.querySelector('.lz-voce')")
    os.makedirs(os.path.join(RAD, 'test', 'artifacts'), exist_ok=True)
    pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'lezione_ascolta.png'))
    pg.evaluate("() => { const v = document.querySelector('.visore'); v && v.chiudi && v.chiudi(); }")

    # J. artefatto con la voce di Claude (tts): libro inglese
    ctx2 = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx2.add_init_script(SAMPLE); ctx2.add_init_script(VOCE); ctx2.add_init_script(TTS); ctx2.add_init_script(MASCOTTE_SPENTA)
    p2 = ctx2.new_page(); p2.on('pageerror', lambda e: perr.append(str(e)))
    p2.goto(base + 'index.html'); p2.wait_for_selector('.tabbar')
    p2.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    p2.evaluate(LIBRO, ['lz-eco', 'Economics', 'Economics', ECO])
    p2.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
    p2.evaluate("() => { localStorage.setItem('imc-ascolta', '1'); Lezione.apri('lz-eco', [1, 2, 3], { titolo: 'Fiscal policy', concetti: ['expansionary fiscal policy', 'contractionary fiscal policy'] }); }")
    p2.wait_for_function("() => __tl.some(x => x.t && /: The government spends more\\.$/.test(x.t))", timeout=10000)
    tl = p2.evaluate("__tl.filter(x => x.t)")
    lin = {x['t']: x['l'] for x in tl}
    ok(p2.evaluate("__detto.filter(x => x.t).length") == 0, 'J: con la voce di Claude la voce del sistema tace')
    ok(lin.get('Concetto 1 di 2: expansionary fiscal policy.') == 'it' and any(v == 'en' for k2, v in lin.items() if k2.endswith('The government spends more.')),
       'J: righe a Claude con la lingua: frasi dell\'app «it», opzione inglese «en» (%s)' % [(x['t'][:25], x['l']) for x in tl[:6]])
    ok(tl[1]['t'].startswith('La politica fiscale espansiva') and '[p.' not in tl[1]['t'], 'J: spiegazione senza citazioni (%s)' % tl[1]['t'][:40])

    # K. tasto «Lezione con Wind»: 4ª voce; tutorial; NOVITA
    fs = open(os.path.join(RAD, 'src', 'su-richiesta', '07-fontistudioui.ts'), encoding='utf-8').read()
    ok("'Ascolta la lezione'" in fs, 'K: tieni premuto «Lezione con Wind» → «Ascolta la lezione»')
    ai = open(os.path.join(RAD, 'src', 'su-richiesta', '07-aiuti.ts'), encoding='utf-8').read()
    m = re.search(r"\{ id: 'ascolta'[^\n]*", ai)
    ok(m is not None and 'lezione' in m.group(0).lower(), 'K: il tutorial «ascolta» parla anche della lezione')
    # 16/12: le righe nuove vanno in cima, quindi si cerca la riga dell'ascolto fra quelle del 16/12, non per forza la prima
    nov = [m for m in re.finditer(r"\['(2026-12-16)', '((?:[^'\\]|\\.)*)', \[([^\]]*)\]", aiuti_con_archivio()) if 'ascolta' in m.group(3)]
    ok(bool(nov) and 'lezione' in nov[0].group(2).lower(), 'K: riga NOVITA sull\'ascolto della lezione')
    ok(not perr, 'nessun errore di pagina (%s)' % perr[:2])
    b.close()
srv.shutdown()
print('LEZIONE ASCOLTA: %d controlli falliti' % len(err) if err else 'TUTTO OK lezione ascolta')
raise SystemExit(1 if err else 0)
