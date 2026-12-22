"""Carattere di Wind (20/12/2026, voce 3 di B, approvata dall'utente): Amichevole (predefinito), Diretto, Coach, Professore, Ironico.
Si sceglie in Altro › Studio e AI; vale per la chat di Wind, per la spiegazione della lezione (P, 20/12) e per le rispiegazioni (lezione e «perché ho sbagliato» del quiz).
La frase del carattere viene da un posto solo (carattereWind, in app.js) e porta sempre lo stesso vincolo: i fatti restano quelli delle fonti.
- A Altro › Studio e AI a 360 px: «Carattere di Wind» con 5 voci in ordine, Amichevole se non scelto; la riga sta nello schermo.
- B scelta salvata nel record «impostazioni» (quello sincronizzato), anche dopo il ricaricamento.
- C carattereWind(): frase diversa per ognuno dei 5, vincolo identico in tutti; predefinito = Amichevole.
- D quiz (promptMicro): forma breve del carattere, il prompt resta entro 120 parole.
- E lezione: il prompt della rispiegazione dopo un errore finisce con il carattere scelto e mantiene «Usa SOLO le pagine».
- F nomeModello (ora in app.js, un solo elenco dei livelli di Claude): «claude-complex» → «Claude · Avanzato».
- H revisione della mappa (chunk mappe-revisione.js, voce 3b): il sistema chiude con il carattere scelto e chiede ancora SOLO i brani.
- I (P, 20/12) Locale.fedele a 0 token, su più materie e lingue (fisiologia IT, economia EN): numeri delle pagine (segno e separatori
    a parte, ordinali «1°» esclusi, [p. N] escluso) e ogni paragrafo con la sua pagina, tranne Paragone, Ti serve sapere, Qui lascio fuori.
- M (21/12, proposta 2 «lezione senza battute») spiegazione della lezione, 5 caratteri: lessico e ritmo della chat, analogie che spiegano il
    meccanismo nel «*Paragone: …*», niente battute, aneddoti, rassicurazioni o incoraggiamenti (restano in chat e nella rispiegazione).
- J (P) il prompt della SPIEGAZIONE della lezione porta il profilo del carattere e la regola «*Paragone: …*», prima delle pagine.
- K (P) spiegazione con un numero che le pagine non hanno → avviso «Wind riscrive la spiegazione più fedele al libro…», poi una sola nuova
    chiamata senza carattere; salvato il testo fedele; nel registro il motivo.
- L (P) «*Paragone: …*» a schermo in corsivo, non contato come «paragrafo senza pagina»; la voce lo legge senza asterischi.
    Occhio analitico (20/12): la riga delle fonti dice «Paragoni non dal libro: N»; «Ti serve sapere» non è un paragrafo senza pagina.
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
  : async (t, o) => { const p = t.map(x => typeof x.content === 'string' ? x.content : JSON.stringify(x.content)).join('\\n'); if (p.includes('ha sbagliato')) window.__rip_p.push(p);
    if (p.includes('Spiega il concetto')) { window.__sp_p.push(p); const car = p.includes('CARATTERE DI WIND'); window.__ord.push(car ? 'spiega con carattere' : 'spiega senza');
      if (car && window.__modo === 'inventa') return { text: 'Il potenziale vale circa -95 mV [p. 1].\\n\\nLo mantengono i gradienti [p. 2].', modelTierApplied: o.modelTier, modelApplied: null };
      if (car && window.__modo === 'paragone') return { text: 'Il potenziale a riposo nasce dai gradienti degli ioni [p. 1].\\n\\n*Paragone: come due stanze piene di gente da una parte sola.*', modelTierApplied: o.modelTier, modelApplied: null }; }
    return f(t, o); }; }; window.__sp_p = []; window.__ord = [];
  addEventListener('DOMContentLoaded', () => { const a = window.avviso; window.avviso = (m, ...r) => { window.__ord.push('avviso: ' + m); return a(m, ...r); }; }); })()"""
VINCOLO = 'Cambia solo il modo di parlare: fatti, numeri e citazioni restano quelli delle fonti.'
ATTESE = [('amichevole', 'Amichevole', 'scherzoso e vicino'), ('diretto', 'Diretto', 'diretto ed essenziale'), ('coach', 'Coach', 'empatico come un allenatore'),
          ('professore', 'Professore', 'rigoroso e serio come un docente'), ('ironico', 'Ironico', 'ironico e bonario')]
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
        ok(all(x in frasi[k] for x in ('Lessico:', 'Ritmo:', 'Aggiungi:', 'Mai ')), f'C {k}: profilo con 4 regole (lessico, ritmo, cosa aggiunge, cosa non fa mai)')
    ok(len(set(frasi.values())) == 5, 'C cinque frasi diverse')
    ok(pg.evaluate("() => { const i = imp(); delete i.carattereWind; return carattereWind(); }") == frasi['amichevole'], 'C senza scelta = Amichevole')
    # M (proposta 2 del 21/12, «lezione senza battute»; Rey 2012 d≈−0,30, Sundararajan & Adesope 2020 g≈−0,33 sui dettagli seducenti): nella SPIEGAZIONE
    #   della lezione il carattere resta nel lessico, nel ritmo e nelle analogie che spiegano il meccanismo; battute, aneddoti, rassicurazioni e
    #   incoraggiamenti restano in chat e nella rispiegazione (carattereWind() senza `lezione`, invariato).
    NIENTE = 'niente battute, aneddoti, rassicurazioni o incoraggiamenti'
    SVAGO = re.compile(r'battut|scherz|rassicur|incoragg|aneddot|tranquill|ce la fai|consigli', re.I)
    lez = {}
    for k, nome, _ in ATTESE:
        lez[k] = pg.evaluate("k => { imp().carattereWind = k; return carattereWind(false, true); }", k)
        ch = frasi[k]; lr = lambda x: x[x.index('Lessico:'):x.index(' Aggiungi:')] if 'Lessico:' in x and ' Aggiungi:' in x else None
        ok(lr(lez[k]) is not None and lr(lez[k]) == lr(ch), f'M {k}: lessico e ritmo della lezione = quelli della chat')
        ok(lez[k].count(NIENTE) == 1 and not SVAGO.search(lez[k].replace(NIENTE, '')), f'M {k}: lezione senza battute né rassicurazioni ({SVAGO.findall(lez[k].replace(NIENTE, ""))})')
        ok('*Paragone: …*' in lez[k] and 'meccanismo' in lez[k] and VINCOLO in lez[k] and nome in lez[k], f'M {k}: analogie che spiegano il meccanismo in «*Paragone: …*», vincolo delle fonti, nome del carattere')
        ok('Mai ' in lez[k] and 'Aggiungi:' in lez[k], f'M {k}: la lezione tiene «Aggiungi» e «Mai»')
    ok(len(set(lez.values())) == 5, 'M cinque profili della lezione diversi')
    ok(SVAGO.search(frasi['amichevole']) and SVAGO.search(frasi['coach']), 'M in chat Amichevole e Coach tengono battute, rassicurazioni e consigli')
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
    # J: la spiegazione della lezione (aperta in E con Professore) porta il profilo e la regola del Paragone, prima delle pagine
    sp = pg.evaluate("() => window.__sp_p[0] || ''"); lz = pg.evaluate("() => carattereWind(false, true)")
    ok(lz.startswith('\nCARATTERE DI WIND NELLA LEZIONE (Professore): Lessico:') and lz in sp and '*Paragone: …*' in lz and sp.index(lz) < sp.index('[p. 1]'), 'J spiegazione della lezione: profilo Professore e regola «*Paragone: …*», prima delle pagine')
    n1 = pg.evaluate("() => window.__sp_p.filter(p => p.includes('«potenziale di membrana»')).length")
    ok(n1 == 1, 'J testo fedele: una sola chiamata per la schermata (%d)' % n1)
    # I: Locale.fedele su più materie e lingue
    FED = [('fisiologia IT ok', 'Il potenziale di riposo vale circa -70 mV; la pompa porta fuori 3 ioni sodio e dentro 2 potassio.',
            'A riposo il neurone sta a circa −70 mV [p. 41].\n\nLa pompa: 3 Na+ fuori, 2 K+ dentro [pp. 41-42].\n\n*Paragone: un buttafuori che fa uscire tre persone.*', ''),
           ('fisiologia IT numero inventato', 'Il potenziale di riposo vale circa -70 mV.', 'A riposo vale −90 mV [p. 41].', 'numeri non nelle pagine: −90'),
           ('economia EN decimali e ordinali', 'GDP grew by 2.5% in 2019, after the 2008 crisis.',
            'The thing that matters: 1° GDP grew 2,5% in 2019 [p. 7].\n\nTi serve sapere (non dal libro): GDP means gross domestic product.', ''),
           ('psicologia EN numeri in lettere nelle pagine', 'The pump transports three sodium ions out of the cell for every two potassium ions.',
            'The pump: 3 Na+ out, 2 K+ in [p. 77].', ''),
           ('economia IT numeri in lettere nelle pagine', 'La spesa pubblica era circa dieci per cento del PIL, venti anni dopo il doppio.', 'Circa il 10% del PIL; 20 anni dopo il doppio [p. 12].', ''),
           ('economia EN paragrafo senza pagina', 'GDP grew by 2.5% in 2019.', 'GDP grew 2.5% in 2019 [p. 7].\n\nThat is a lot of growth for one year.', '1 paragrafi senza pagina')]
    for nome, fonti, testo, atteso in FED:
        r = pg.evaluate("([t, f]) => Locale.fedele(t, f)", [testo, fonti])
        ok(r == atteso, f'I {nome}: «{r}»')
    # K (sul 2° concetto: il 1° ha la memoria dell'errore di E, «ha sbagliato», che il campione finto prende per una rispiegazione): numero inventato con il carattere → una sola nuova chiamata senza carattere; motivo nel registro
    pg.evaluate("() => { document.querySelectorAll('dialog').forEach(x => x.remove()); window.__modo = 'inventa'; window.__sp_p = []; }")
    pg.evaluate(ns['LIBRO'], ['lz-bio2', 'Fisiologia 2', 'Fisiologia', ns['BIO']])
    pg.evaluate("() => Lezione.apri('lz-bio2', [1, 2, 3], { titolo: 'Membrana 2', concetti: ['potenziale di membrana', 'pompa sodio potassio'] })")
    pg.wait_for_function("() => window.__sp_p.filter(p => p.includes('«pompa sodio potassio»')).length >= 2 && /usa ATP/.test([...Stato.rec.values()].find(r => r.type === 'lezione' && r.titolo === 'Membrana 2')?.schermate?.[1]?.testo || '')", timeout=15000)
    k = pg.evaluate("() => ({ n: window.__sp_p.filter(p => p.includes('«pompa sodio potassio»')).length, car: window.__sp_p.map(p => p.includes('CARATTERE DI WIND')), testo: [...Stato.rec.values()].find(r => r.type === 'lezione' && r.titolo === 'Membrana 2')?.schermate?.[1]?.testo || '', reg: Registro.testo() })")
    ok(k['n'] == 2 and k['car'][:2] == [True, False] and '95' not in k['testo'], f'K numero inventato: rifatta una volta senza carattere, salvato il testo fedele ({k["n"]}, {k["car"]})')
    ok('carattere: numeri non nelle pagine: -95' in k['reg'], 'K nel registro il motivo («numeri non nelle pagine: -95»)')
    o = pg.evaluate("() => window.__ord.filter(x => !x.startsWith('avviso') || x.includes('riscrive'))")
    i1 = o.index('spiega con carattere') if 'spiega con carattere' in o else -1; av = 'avviso: Wind riscrive la spiegazione più fedele al libro…'
    ok(av in o and i1 < o.index(av) < o.index('spiega senza', o.index(av)) if av in o and 'spiega senza' in o[o.index(av):] else False,
       'K prima del secondo streaming l\'avviso «Wind riscrive la spiegazione più fedele al libro…» (%s)' % o)
    # L: Paragone in corsivo, non «senza pagina»; la voce lo legge senza asterischi
    pg.evaluate("() => { document.querySelectorAll('dialog').forEach(x => x.remove()); window.__modo = 'paragone'; window.__sp_p = []; }")
    pg.evaluate(ns['LIBRO'], ['lz-bio3', 'Fisiologia 3', 'Fisiologia', ns['BIO']])
    pg.evaluate("() => Lezione.apri('lz-bio3', [1, 2, 3], { titolo: 'Membrana 3', concetti: ['potenziale di membrana', 'pompa sodio potassio'] })")
    pg.wait_for_selector('.lz-testo em', timeout=15000)
    if os.environ.get('IMC_FOTO'): pg.locator('.lz-testo em').scroll_into_view_if_needed(); pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'paragone_360.png'))
    l = pg.evaluate("async () => (await Ascolta.pronuncia(), { em: document.querySelector('.lz-testo em').textContent, fonti: [...document.querySelectorAll('.lz-fonti')].map(x => x.textContent).join(' '), voce: Ascolta.detto('*Paragone: come due stanze.*', 'it') })")
    ok(l['em'].startswith('Paragone:') and 'senza pagina' not in l['fonti'] and '*' not in l['voce'], f'L Paragone in corsivo, non «senza pagina», letto senza asterischi ({l})')
    ok('Paragoni non dal libro: 1' in l['fonti'].replace('\xa0', ' '), f'L (occhio analitico 2) la riga delle fonti conta i Paragoni: «Paragoni non dal libro: 1» ({l["fonti"]})')
    c = pg.evaluate("() => Lezione.citazioni('Ti serve sapere (non dal libro): un ione è un atomo con carica.\\n\\nIl potenziale nasce dai gradienti [p. 1].\\n\\n*Paragone: due stanze.*\\n\\nQui manca la pagina.', ['1'])")
    ok(c['senza'] == 1 and c['pa'] == 1, f'L (occhio analitico 1) «Ti serve sapere» non conta come paragrafo senza pagina, il Paragone si conta a parte ({c})')
    ok(pg.evaluate("() => window.__sp_p.filter(p => p.includes('«potenziale di membrana»')).length") == 1, 'L testo con Paragone fedele: nessuna seconda chiamata')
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
