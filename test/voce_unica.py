"""154 (17/12/2026, segnalazione dell'utente): la voce scelta è una sola e uguale per ogni riga di una lettura (paragrafo, titolo,
domanda, opzioni, esito), nella PWA e nell'artefatto; si sceglie e si prova da una tendina «Voce» anche dentro Ascolta.
Prima: ogni riga aveva la sua lingua (un'opzione corta come «The hemoglobin» passava all'inglese, le frasi dell'app restavano in
italiano dentro una lettura inglese) → con la voce del sistema cambiava voce, con quella di Claude anche; nell'artefatto nessuna scelta.
Regola universale (lingua, non materia): la lingua si decide una volta per lettura dalle parole funzione del contenuto; una riga cambia
lingua solo con almeno 3 parole funzione dell'altra; le frasi dell'app si dicono nella lingua della lettura.
PWA (dist/):
- A IT (fisiologia) con un'opzione inglese corta: domanda, opzioni ed esito con la stessa voce e la stessa lingua.
- B EN (economia): domanda, opzioni ed esito tutti in inglese con la stessa voce; l'esito dell'app detto in inglese («Correct.»).
- C voce offline scelta (Bruno): ogni riga va a VociLocali con la stessa lingua.
- D tendina: Altro › Aspetto › «Voce» → Automatica + 5 voci offline, «Prova la voce»; nel quiz, tenendo premuto 🔊 → «Scegli la voce».
Artefatto (dist-artefatto/):
- E tendina con Automatica + le 4 voci di Claude (nomi italiani); «Prova la voce» parla con la voce scelta.
- F voce scelta (airy) su OGNI riga di una lettura IT e di una EN, una lingua per lettura; un'eventuale voce offline salvata non conta.
- G Automatica: nessuna riga nomina una voce (quella scelta nelle impostazioni di Claude per tutta la lettura).
- H 360 px senza scorrimento laterale nel foglio; nessun errore JS.
Servizi simulati: speechSynthesis (due voci per lingua), VociLocali.speak, window.claude con `tts` (voices, speak, stop)."""
import os, re, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_fogli

QUI = os.path.dirname(os.path.abspath(__file__))
RAD = os.path.join(QUI, '..')
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv1, base1 = servi(os.path.join(RAD, 'dist'))
srv2, base2 = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

SISTEMA = """() => { window.__sis = [];
  class U { constructor(t) { this.text = t; this.lang = ''; this.voice = null; } }
  const V = [{ lang: 'it-IT', localService: true, name: 'Alice' }, { lang: 'it-IT', localService: false, name: 'Luca' },
             { lang: 'en-US', localService: true, name: 'Samantha' }, { lang: 'en-GB', localService: false, name: 'Daniel' }];
  Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: { speaking: false,
    speak(u) { __sis.push({ t: u.text, l: u.lang, v: u.voice && u.voice.name }); setTimeout(() => u.onend && u.onend(), 0); }, cancel() {}, getVoices: () => V } });
  window.SpeechSynthesisUtterance = U; }"""
CLAUDE = """() => { window.__tl = []; window.__sis = [];
  const tts = { voices: async () => ['buttery', 'airy', 'glassy', 'rounded'],
    speak(x, o) { const r = Array.isArray(x) ? x : [{ text: x }]; r.forEach(l => __tl.push({ t: l.text, l: l.language || (o && o.language) || '', v: l.voice || (o && o.voice) || '' })); return new Promise(ok => setTimeout(ok, 20)); },
    stop() { return Promise.resolve(); }, onState() { return () => {}; }, onLine() { return () => {}; }, setRate() { return Promise.resolve(); } };
  window.claude = { use: c => Promise.resolve(c === 'tts' ? tts : null) };
  class U { constructor(t) { this.text = t; } }
  Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: { speaking: false, speak(u) { __sis.push({ t: u.text }); setTimeout(() => u.onend && u.onend(), 0); }, cancel() {}, getVoices: () => [] } });
  window.SpeechSynthesisUtterance = U; }"""
VS = "() => caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined')"
# una domanda con le opzioni e poi l'esito, come il quiz (Ascolta.dici → VoceStudio.domanda / esito)
LEGGI = """async ([q, o, ok, sp]) => { await VoceStudio.dici(VoceStudio.domanda(q, o)); await VoceStudio.dici(VoceStudio.esito(ok, o[0], sp)); }"""
IT = ['Quale proteina trasporta l’ossigeno nel sangue dei mammiferi?', ['The hemoglobin', 'La mioglobina', 'Il glucosio'], True,
      'L’emoglobina dei globuli rossi lega l’ossigeno nei polmoni e lo cede ai tessuti.']
EN = ['Which curve shifts to the right when the income of consumers rises?', ['Demand curve', 'Supply curve', 'Cost curve'], False,
      'When income rises, the demand for a normal good increases and the curve shifts to the right.']

with sync_playwright() as p:
    br = p.chromium.launch()
    def apri(base, finti):
        ctx = br.new_context(viewport={'width': 360, 'height': 780}); pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script('(' + finti + ')()')
        pg.add_init_script("localStorage.setItem('imc-onboarding-saltato', '1'); window.__mascotteAuto = true;")
        pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate(VS)
        return pg, errs

    # ---------- PWA ----------
    pg, errs = apri(base1, SISTEMA)
    pg.evaluate(LEGGI, IT); s = pg.evaluate("__sis")
    ok(len(s) >= 7 and len({x['l'] for x in s}) == 1 and len({x['v'] for x in s}) == 1 and s[0]['l'] == 'it-IT',
       'A IT: domanda, opzioni («A: The hemoglobin.») ed esito con una voce e una lingua (%s)' % sorted({(x['l'], x['v']) for x in s}))
    ok(s[len(IT[1]) + 1]['t'] == 'Giusto.', 'A IT: esito «Giusto.» (%s)' % [x['t'] for x in s[len(IT[1]) + 1:]][:2])
    pg.evaluate("() => { __sis.length = 0; }"); pg.evaluate(LEGGI, EN); s = pg.evaluate("__sis")
    ok(len(s) >= 7 and {x['l'] for x in s} == {'en-US'} and len({x['v'] for x in s}) == 1,
       'B EN: domanda, opzioni ed esito tutti in inglese con una voce (%s)' % sorted({(x['l'], x['v']) for x in s}))
    ok([x['t'] for x in s[len(EN[1]) + 1:len(EN[1]) + 3]] == ['Wrong.', 'The answer is:'], 'B EN: l\'esito dell\'app detto in inglese (%s)' % [x['t'] for x in s[len(EN[1]) + 1:]][:2])
    r = pg.evaluate("""async ([IT, EN]) => { localStorage.setItem('imc-voce-locale', 'm1'); await caricaChunk('voci-locali.js', () => typeof VociLocali !== 'undefined');
      const out = []; VociLocali.speak = async righe => { out.push(righe.map(x => x.language)); };
      await VoceStudio.dici(VoceStudio.domanda(IT[0], IT[1])); await VoceStudio.dici(VoceStudio.esito(false, EN[1][0], EN[3]));
      localStorage.removeItem('imc-voce-locale'); return out; }""", [IT, EN])
    ok(len(r) == 2 and r[0] and set(r[0]) == {'it'} and r[1] and set(r[1]) == {'en'}, 'C voce offline: ogni riga della lettura con la stessa lingua (%s)' % r)
    pg.evaluate("UI.altroSez = 'aspetto'; vai('altro')")
    pg.get_by_role('button', name=re.compile('^Suoni e voce: ')).click(); pg.locator('.foglio button', has_text='Scegli e prova').click()   # 19/12: dentro il foglio «Suoni e voce»
    sel = pg.get_by_label('Voce per Ascolta'); sel.wait_for(timeout=5000)
    nomi = sel.locator('option').all_inner_texts()   # 155 V0: in mezzo le voci del dispositivo (Alice, Samantha), dalla migliore
    ok(nomi == ['Automatica', 'Alice · italiano', 'Luca · italiano · in rete', 'Samantha · inglese', 'Daniel · inglese · in rete', 'Alba', 'Iris', 'Luce', 'Bruno', 'Elio']
       and pg.get_by_text('Prova la voce', exact=True).count() == 1,
       'D PWA: Altro › Aspetto › Voce: Automatica + voci del dispositivo + 5 voci offline e «Prova la voce» (%s)' % nomi)
    ok(pg.evaluate("document.documentElement.scrollWidth") <= 360, 'H PWA: foglio della voce a 360 px senza scorrimento laterale')
    pg.wait_for_function("() => !document.getAnimations().some(a => a.playState === 'running' && a.effect.getTiming().iterations !== Infinity)")
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'voce-unica-pwa-360.png'))
    chiudi_fogli(pg)
    pg.evaluate("""() => Stato.salva({ id: 'qc-vu', type: 'qcreato', updatedAt: 0, titolo: 'Quiz voce', materia: 'Fisiologia', argomento: 'x', cosa: 'mcq', fonti: [], creato: '2026-12-17', modelli: [], scartate: 0,
      domande: [{ id: 'vu-q1', sk: 'qc-vu', t: 'mcq', lv: 'Sbarramento', q: 'Quale ione esce durante la ripolarizzazione?', o: ['Il potassio', 'Il sodio', 'Il calcio', 'Il cloro'], e: 'Escono ioni potassio.', cit: [{ t: 'x', f: 'f.pdf, p. 1' }] }] }, true)""")
    pg.evaluate("async () => { await caricaStrumentiQuiz(); CreaQuiz.apri(Stato.prendi('qc-vu')); }")
    pg.wait_for_selector('.qz-opz-b', timeout=10000)
    pg.evaluate("() => document.querySelectorAll('.visore').forEach(v => { if (!v.querySelector('.qz-opz-b')) v.remove(); })")
    pg.locator('[data-az="ascolta"]').click(button='right')
    voce = pg.locator('.lungo-menu').get_by_text('Scegli la voce')
    ok(voce.count() == 1, 'D PWA: nel quiz, tenendo premuto 🔊, «Scegli la voce»')
    if voce.count():
        pg.wait_for_function("() => performance.now() - lungoAppena > 600"); voce.click()   # come un dito: il clic subito dopo il tocco prolungato è ignorato per scelta (08-lungo.ts)
        try: pg.get_by_label('Voce per Ascolta').wait_for(timeout=5000)
        except Exception: pass
        ok(pg.get_by_label('Voce per Ascolta').count() == 1, 'D PWA: dal quiz si apre la stessa tendina della voce')
        ok(pg.locator('[data-az="ascolta"]').get_attribute('aria-pressed') == 'false', 'D PWA: tenere premuto non accende né spegne Ascolta')
    ok(not errs, 'H PWA: nessun errore JS (%s)' % errs[:2])

    # ---------- artefatto ----------
    pg, errs = apri(base2, CLAUDE)
    pg.evaluate("() => localStorage.setItem('imc-voce-locale', 'f2')")   # rimasta da prima: nell'artefatto le voci offline non ci sono
    pg.evaluate("UI.altroSez = 'aspetto'; vai('altro')")
    pg.get_by_role('button', name=re.compile('^Suoni e voce: ')).click(); pg.locator('.foglio button', has_text='Scegli e prova').click()   # 19/12: dentro il foglio «Suoni e voce»
    sel = pg.get_by_label('Voce per Ascolta'); sel.wait_for(timeout=5000)
    try: pg.wait_for_function("() => document.querySelectorAll('select[aria-label=\"Voce per Ascolta\"] option').length === 5", timeout=5000)
    except Exception: pass
    nomi = sel.locator('option').all_inner_texts(); val = [sel.locator('option').nth(i).get_attribute('value') for i in range(len(nomi))]
    ok(len(nomi) == 5 and nomi[0] == 'Automatica' and val == ['', 'buttery', 'airy', 'glassy', 'rounded'] and not any(n in nomi for n in ['Alba', 'Bruno']),
       'E artefatto: Automatica + le 4 voci di Claude con nomi italiani (%s)' % list(zip(nomi, val)))
    if 'airy' in val: sel.select_option('airy')
    else: pg.evaluate("localStorage.setItem('imc-voce-claude', 'airy')")
    pg.get_by_text('Prova la voce', exact=True).click()
    try: pg.wait_for_function("() => __tl.length > 0", timeout=5000)
    except Exception: pass
    ok(pg.evaluate("__tl") and all(x['v'] == 'airy' for x in pg.evaluate("__tl")), 'E artefatto: «Prova la voce» parla con la voce scelta (%s)' % pg.evaluate("__tl")[:1])
    ok(pg.evaluate("document.documentElement.scrollWidth") <= 360, 'H artefatto: foglio della voce a 360 px senza scorrimento laterale')
    pg.wait_for_function("() => !document.getAnimations().some(a => a.playState === 'running' && a.effect.getTiming().iterations !== Infinity)")
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'voce-unica-artefatto-360.png'))
    chiudi_fogli(pg)
    pg.evaluate("() => { __tl.length = 0; }"); pg.evaluate(LEGGI, IT); it = pg.evaluate("__tl")
    pg.evaluate("() => { __tl.length = 0; }"); pg.evaluate(LEGGI, EN); en = pg.evaluate("__tl")
    ok(len(it) >= 7 and len(en) >= 7 and all(x['v'] == 'airy' for x in it + en), 'F artefatto: la voce scelta su OGNI riga (%s)' % sorted({x['v'] for x in it + en}))
    ok({x['l'] for x in it} == {'it'} and {x['l'] for x in en} == {'en'}, 'F artefatto: una lingua per lettura (IT %s, EN %s)' % ({x['l'] for x in it}, {x['l'] for x in en}))
    ok(it and not pg.evaluate("__sis"), 'F artefatto: niente voce del sistema né voce offline rimasta salvata')
    pg.evaluate("() => { localStorage.removeItem('imc-voce-claude'); __tl.length = 0; }"); pg.evaluate(LEGGI, EN); en = pg.evaluate("__tl")
    ok(en and all(x['v'] == '' for x in en), 'G artefatto: con Automatica nessuna riga nomina una voce (%s)' % sorted({x['v'] for x in en}))
    ok(not errs, 'H artefatto: nessun errore JS (%s)' % errs[:2])
    br.close()
srv1.shutdown(); srv2.shutdown()
print('FALLITI: ' + str(len(err)) if err else 'TUTTO OK'); import sys; sys.exit(1 if err else 0)
