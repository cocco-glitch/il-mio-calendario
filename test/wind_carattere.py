"""Carattere di Wind (20/12/2026, voce 3 di B, approvata dall'utente): Amichevole (predefinito), Diretto, Coach, Professore, Ironico.
Si sceglie in Altro › Studio e AI; vale per la chat di Wind, per la spiegazione della lezione (P, 20/12) e per le rispiegazioni (lezione e «perché ho sbagliato» del quiz).
La frase del carattere viene da un posto solo (carattereWind, in app.js) e porta sempre lo stesso vincolo: i fatti restano quelli delle fonti.
- A Altro › Studio e AI a 360 px: «Carattere di Wind» con 5 voci in ordine, Amichevole se non scelto; la riga sta nello schermo.
- B scelta salvata nel record «impostazioni» (quello sincronizzato), anche dopo il ricaricamento.
- C carattereWind(): frase diversa per ognuno dei 5, vincolo identico in tutti; predefinito = Amichevole.
- D quiz (promptMicro): la reazione all'errore del carattere, intera (≤ 30 parole), in fondo al prompt di sempre (≤ 120 parole).
- E lezione: il prompt della rispiegazione dopo un errore finisce con il carattere scelto e mantiene «Usa SOLO le pagine».
- F nomeModello (ora in app.js, un solo elenco dei livelli di Claude): «claude-complex» → «Claude · Avanzato».
- H revisione della mappa (chunk mappe-revisione.js, voce 3b): il sistema chiude con il carattere scelto e chiede ancora SOLO i brani.
- I (P, 20/12) Numeri.fedele a 0 token, su più materie e lingue (fisiologia IT, economia EN): numeri delle pagine (segno e separatori
    a parte, ordinali «1°» esclusi, [p. N] escluso) e ogni paragrafo con la sua pagina, tranne Paragone, Ti serve sapere, Qui lascio fuori.
- M (21/12 «lezione senza battute», aggiornata il 22/12 notte: l'utente vuole «una personalità marcata») spiegazione della lezione: ogni carattere ha
    UNA cosa che nota per prima e si sente in OGNI paragrafo; niente battute, aneddoti o incoraggiamenti staccati dal contenuto; Paragone a sé.
- J (P) il prompt della SPIEGAZIONE della lezione porta il profilo del carattere e la regola «*Paragone: …*», prima delle pagine.
- K (P) spiegazione con un numero che le pagine non hanno → avviso «Wind riscrive la spiegazione più fedele al libro…», poi una sola nuova
    chiamata CON lo stesso carattere e con i numeri da togliere (22/12 notte: prima senza carattere); salvato il testo fedele; nel registro il motivo.
- L (P) «*Paragone: …*» a schermo in corsivo, non contato come «paragrafo senza pagina»; la voce lo legge senza asterischi.
    Occhio analitico (20/12): la riga delle fonti dice «Paragoni non dal libro: N»; «Ti serve sapere» non è un paragrafo senza pagina.
- N (22/12 notte) spiegazione media o dettagliata del quiz e correzioni degli appunti (riassunto, Feynman): anche lì il carattere scelto.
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
      if (car && window.__modo === 'inventa' && !p.includes('La versione di prima aveva')) return { text: 'Il potenziale vale circa -95 mV [p. 1].\\n\\nLo mantengono i gradienti [p. 2].', modelTierApplied: o.modelTier, modelApplied: null };
      if (car && window.__modo === 'paragone') return { text: 'Il potenziale a riposo nasce dai gradienti degli ioni [p. 1].\\n\\n*Paragone: come due stanze piene di gente da una parte sola.*', modelTierApplied: o.modelTier, modelApplied: null }; }
    return f(t, o); }; }; window.__sp_p = []; window.__ord = [];
  addEventListener('DOMContentLoaded', () => { const a = window.avviso; window.avviso = (m, ...r) => { window.__ord.push('avviso: ' + m); return a(m, ...r); }; }); })()"""
VINCOLO = 'Cambia solo il modo di parlare: fatti, numeri e citazioni restano quelli delle fonti.'
ATTESE = [('amichevole', 'Amichevole', 'punto in cui ci si confonde'), ('diretto', 'Diretto', 'il criterio per decidere'), ('coach', 'Coach', 'la prossima azione'),
          ('professore', 'Professore', 'il confine tra due concetti'), ('ironico', 'Ironico', 'lo scarto tra ciò che sembra e ciò che è')]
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
        ok(frasi[k].count('Nota per prim') == 1 and re.search(r'\b[Mm]ai ', frasi[k]) and 'non riusare quelle parole' in frasi[k] and 'Se lo studente sbaglia: ' in frasi[k] and 'Forme neutre' in frasi[k], f'C {k}: una cosa che nota per prima, cosa non fa mai, esempi da non riusare, reazione all\'errore, forme neutre')
        ok(len(re.findall(r'«[^»]*»', frasi[k].split('Esempi: ')[1].split('Gli esempi')[0])) == 2, f'C {k}: due frasi d\'esempio')
        ok(not re.search(r'ogni 2-3 paragrafi|La cosa che conta è|tranquill|ce la fai|per concetto»', frasi[k]), f'C {k}: niente quote, formule fisse o rassicurazioni')
    ok(len(set(frasi.values())) == 5, 'C cinque frasi diverse')
    ok(pg.evaluate("() => { const i = imp(); delete i.carattereWind; return carattereWind(); }") == frasi['amichevole'], 'C senza scelta = Amichevole')
    # M (22/12 notte, scelta di B sulle parole dell'utente; prima, 21/12: nessuna traccia di svago): il carattere si sente in ogni paragrafo, le
    #   battute staccate dal contenuto restano vietate (Rey 2012 sui dettagli seducenti), la scena inventata sta nel Paragone, senza numeri.
    lez = {}
    for k, nome, pezzo in ATTESE:
        lez[k] = pg.evaluate("k => { imp().carattereWind = k; return carattereWind('lezione'); }", k)
        ok(pezzo in lez[k] and '(' + nome + ')' in lez[k] and lez[k].endswith(VINCOLO), f'M {k}: nella lezione nota la stessa cosa della chat, stesso vincolo')
        ok('in OGNI paragrafo' in lez[k] and 'con le formule' in lez[k] and 'Apri con' in lez[k] and 'passa' in lez[k], f'M {k}: si sente in ogni paragrafo, come apre e come passa')
        ok('Niente battute, aneddoti o incoraggiamenti staccati dal contenuto' in lez[k] and 'Se lo studente sbaglia' not in lez[k], f'M {k}: niente battute staccate; la reazione all\'errore resta alle correzioni')
        ok('*Paragone: …*' in lez[k] and 'senza numeri' in lez[k], f'M {k}: la scena che non viene dalle pagine sta in «*Paragone: …*», senza numeri')
    ok(len(set(lez.values())) == 5, 'M cinque profili della lezione diversi')
    # correzioni dai giudici alla cieca (Diretto 2/6 scambiato per Coach, poi 0/6 per Professore): del tu, mai «si» impersonale, un verdetto secco per caso e una frase che dice perché
    D = lez['diretto']
    ok('ogni paragrafo' in D and 'Mai imperativi' in D and '8-14 parole' in D and 'verdetto secco' in D and 'del tu' in D and '«si» impersonale' in D and 'non serve a decidere' in D, 'M Diretto: del tu, verdetto secco per ogni caso e una frase intera che dice perché, niente imperativi')
    ok(not re.search('valigetta|lavoro|scale', D), 'M Diretto: nessun esempio preso da una materia')
    ok('due riprese' in lez['ironico'] and 'battuta finale' in lez['ironico'], 'M Ironico: uno spunto, al massimo due riprese, mai la battuta finale di paragrafo')
    ok(not any('Resta da' in x or 'La condizione è essenziale' in x for x in lez.values()), 'M nessun profilo suggerisce frasi che annunciano')
    ok('sofferenza di persone, niente ironia' in lez['ironico'] and 'sofferenza di persone, niente ironia' in frasi['ironico'], 'M Ironico serio quando si parla di sofferenza')
    lunga = 'parola ' * 200
    for k, _, _ in ATTESE:
        p = pg.evaluate("k => { imp().carattereWind = k; return Neuro.promptMicro({ q: '" + lunga + "', corretta: 'A', scelta: 'B', tono: 'didattico_chiaro', car: carattereWind('errore') }); }", k)
        ok(re.search('sbagliato|corretto|«No\\.»', p.split('Come parli: ')[1]) and pg.evaluate("k => carattereWind('errore')", k) in p and len(pg.evaluate("k => carattereWind('errore')", k).split()) <= 30 and len(p.split()) <= 150, f'D quiz {k}: reazione all\'errore nel prompt, {len(p.split())} parole ≤ 150')
    # D2 (22/12 notte, giudice alla cieca su 50 testi: Ironico 3/10, quiz 6/15): il carattere chiude il prompt e nessun altro tono lo annulla
    q = {k: pg.evaluate("k => { imp().carattereWind = k; const f = (tono, cit) => Neuro.promptMicro({ q: 'Q', corretta: 'A', scelta: 'B', tono, cit, car: carattereWind('errore') }); return { d: f('didattico_chiaro'), s: f('semplice_esempi'), t: f('tecnico_accademico'), c: f('didattico_chiaro', 'Il lavoro è nullo.'), e: carattereWind('errore'), chat: carattereWind() }; }", k) for k, _, _ in ATTESE}
    ok(all(v['d'].rstrip('.').endswith(v['e']) and 'tono didattico chiaro' not in v['d'] for v in q.values()), 'D2 quiz: la reazione chiude il prompt, «tono didattico chiaro» non la annulla')
    ok(all('parole semplici' in v['s'] and 'lessico tecnico' in v['t'] for v in q.values()), 'D2 il livello di linguaggio scelto resta')
    ok(all('Niente fatti oltre la fonte' in v['c'] and 'oltre la fonte' not in v['d'] and 'asterischi' in v['d'] for v in q.values()), 'D2 con la fonte: niente fatti in più; testo semplice')
    ok('tono didattico chiaro' in pg.evaluate("() => Neuro.promptMicro({ q: 'Q', corretta: 'A', scelta: 'B' })"), 'D2 senza carattere il prompt resta quello di prima')
    ok(all(('esclamativi' in v['e']) == (k != 'coach') and ('esclamativi' in v['chat']) == (k != 'coach') and 'non nominarti' in v['e'] and 'non nominarti' in v['chat'] for k, v in q.items()), 'D2 niente punti esclamativi (tranne il Coach) e mai «Wind dice»')
    ok('verbo umano' in q['ironico']['e'] and 'soffre' in q['ironico']['e'] and '«No.»' in q['diretto']['e'] and 'nessuna domanda' in q['diretto']['e'] and 'subito un imperativo' in q['coach']['e'] and 'se ne ricava' in q['coach']['e'] and 'mai «si»' in q['diretto']['e'] and 'verdetto secco' in q['diretto']['chat'] and 'impersonale' in q['professore']['e'], 'D2 ogni reazione dice anche come suona')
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
    sp = pg.evaluate("() => window.__sp_p[0] || ''"); lz = pg.evaluate("() => carattereWind('lezione')")
    ok(lz.startswith('\nCARATTERE DI WIND NELLA LEZIONE (Professore). Nota per primo') and lz in sp and '*Paragone: …*' in lz and sp.index(lz) < sp.index('[p. 1]'), 'J spiegazione della lezione: profilo Professore e regola «*Paragone: …*», prima delle pagine')
    n1 = pg.evaluate("() => window.__sp_p.filter(p => p.includes('«potenziale di membrana»')).length")
    ok(n1 == 1, 'J testo fedele: una sola chiamata per la schermata (%d)' % n1)
    # I: Numeri.fedele su più materie e lingue
    FED = [('fisiologia IT ok', 'Il potenziale di riposo vale circa -70 mV; la pompa porta fuori 3 ioni sodio e dentro 2 potassio.',
            'A riposo il neurone sta a circa −70 mV [p. 41].\n\nLa pompa: 3 Na+ fuori, 2 K+ dentro [pp. 41-42].\n\n*Paragone: un buttafuori che fa uscire tre persone.*', ''),
           ('fisiologia IT numero inventato', 'Il potenziale di riposo vale circa -70 mV.', 'A riposo vale −90 mV [p. 41].', 'numeri non nelle pagine: −90'),
           ('economia EN decimali e ordinali', 'GDP grew by 2.5% in 2019, after the 2008 crisis.',
            'The thing that matters: 1° GDP grew 2,5% in 2019 [p. 7].\n\nTi serve sapere (non dal libro): GDP means gross domestic product.', ''),
           ('psicologia EN numeri in lettere nelle pagine', 'At each turn the pump pushes three sodium ions outside and pulls two potassium ions back in.',
            'The pump: 3 Na+ out, 2 K+ in [p. 77].', ''),
           ('economia IT numeri in lettere nelle pagine', 'La spesa pubblica era circa dieci per cento del PIL, venti anni dopo il doppio.', 'Circa il 10% del PIL; 20 anni dopo il doppio [p. 12].', ''),
           ('economia EN paragrafo senza pagina', 'GDP grew by 2.5% in 2019.', 'GDP grew 2.5% in 2019 [p. 7].\n\nThat is a lot of growth for one year.', '1 paragrafi senza pagina')]
    for nome, fonti, testo, atteso in FED:
        r = pg.evaluate("([t, f]) => Numeri.fedele(t, f)", [testo, fonti])
        ok(r == atteso, f'I {nome}: «{r}»')
    # K (sul 2° concetto: il 1° ha la memoria dell'errore di E, «ha sbagliato», che il campione finto prende per una rispiegazione): numero inventato → una sola nuova chiamata con lo stesso carattere e i numeri da togliere; motivo nel registro
    pg.evaluate("() => { document.querySelectorAll('dialog').forEach(x => x.remove()); window.__modo = 'inventa'; window.__sp_p = []; }")
    pg.evaluate(ns['LIBRO'], ['lz-bio2', 'Fisiologia 2', 'Fisiologia', ns['BIO']])
    pg.evaluate("() => Lezione.apri('lz-bio2', [1, 2, 3], { titolo: 'Membrana 2', concetti: ['potenziale di membrana', 'pompa sodio potassio'] })")
    pg.wait_for_function("() => window.__sp_p.filter(p => p.includes('«pompa sodio potassio»')).length >= 2 && /usa ATP/.test([...Stato.rec.values()].find(r => r.type === 'lezione' && r.titolo === 'Membrana 2')?.schermate?.[1]?.testo || '')", timeout=15000)
    k = pg.evaluate("() => ({ n: window.__sp_p.filter(p => p.includes('«pompa sodio potassio»')).length, car: window.__sp_p.map(p => p.includes('CARATTERE DI WIND')), due: (window.__sp_p.filter(p => p.includes('«pompa sodio potassio»'))[1] || '').split('La versione di prima aveva')[1] || '', testo: [...Stato.rec.values()].find(r => r.type === 'lezione' && r.titolo === 'Membrana 2')?.schermate?.[1]?.testo || '', reg: Registro.testo() })")
    ok(k['n'] == 2 and k['car'][:2] == [True, True] and '-95' in k['due'] and '95' not in k['testo'], f'K numero inventato: rifatta una volta con lo stesso carattere e il numero da togliere, salvato il testo fedele ({k["n"]}, {k["car"]})')
    ok('carattere: numeri non nelle pagine: -95' in k['reg'], 'K nel registro il motivo («numeri non nelle pagine: -95»)')
    o = pg.evaluate("() => window.__ord.filter(x => !x.startsWith('avviso') || x.includes('riscrive'))")
    i1 = o.index('spiega con carattere') if 'spiega con carattere' in o else -1; av = 'avviso: Wind riscrive la spiegazione più fedele al libro…'
    ok(av in o and i1 < o.index(av) and 'spiega con carattere' in o[o.index(av):] and 'spiega senza' not in o,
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
    ok(h[0].endswith(h[1]) and 'la prossima azione' in h[1] and 'SOLO i BRANI' in h[0], 'H revisione della mappa: carattere Coach in fondo al sistema, SOLO i brani')
    # N (22/12 notte, «ogni volta che parla»): spiegazione media/dettagliata del quiz e correzioni degli appunti (riassunto, Feynman)
    n = pg.evaluate("""async () => { imp().carattereWind = 'diretto'; const o = IA.testo, j = IA.json, v = []; IA.json = async m => { v.push(m[0].content); return { ok: 'va', manca: [], errori: [] }; }; IA.testo = async m => { v.push(m[0].content); return { testo: 'x', modello: 'm' }; };
      try { await Spiega.genera({ titolo: 'Q', q: 'Perché?', opts: [], corretta: 'A', scelta: 'B' }, 'media');
        const a = { id: 'ap-n', type: 'appunto', updatedAt: 0, titolo: 'Domanda e offerta', testo: '# Offerta\\nIl prezzo sale quando la quantità richiesta supera quella offerta.', riassunto: 'Il prezzo sale se tutti comprano.' };
        Stato.salva(a); await aiRiassunto(a); } finally { IA.testo = o; IA.json = j; } return { v, chat: carattereWind(), err: carattereWind('errore') }; }""")
    ok(len(n['v']) == 2 and n['chat'] in n['v'][0], f'N spiegazione media del quiz: carattere Diretto nel prompt ({len(n["v"])} chiamate)')
    ok(len(n['v']) == 2 and n['err'] in n['v'][1], 'N riscontro sul riassunto: reazione del carattere nel prompt')
    ap = open(os.path.join(RAD, 'src', '07-appunti.ts'), encoding='utf-8').read()
    ok('Sii preciso e incoraggiante' not in ap and ap.count("carattereWind('errore')") == 2 and 'Parli come Wind' not in ap, 'N Feynman: la reazione del carattere al posto di «incoraggiante» fisso')
    ok(not perr, f'G 0 errori di pagina {perr[:2]}')
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else f'{len(err)} FALLITI')
sys.exit(1 if err else 0)
