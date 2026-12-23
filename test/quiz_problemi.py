"""M3 «Problemi con calcolo» (23/12/2026, voce chiesta dall'utente): scritti dall'AI in Crea › Quiz, risolti nel quiz; chunk quiz-problemi.js.
Percorso vero: CreaQuiz.avvia → coda → cervello → filtro → due revisori → quiz aperto e svolto. Il conto e le regole da soli: test/problemi.mjs.
⭐ Universalità: fonte di fisica in italiano e di chimica in inglese, frasi scritte per il test.
- P0 a quota 0 il chunk non si carica e nessun prompt o schema nomina i problemi.
- P1 5 multiple + 2 completamenti + 2 problemi (anche con 1 collegamento): pronti, nella stessa chiamata delle multiple; risultato calcolato dall'app, frase
     della fonte, un risultato scritto dall'AI non conta. - P2 il cieco sbaglia il conto: decide un secondo conto cieco; se anche lui trova un altro numero, il problema non passa.
- P3 formula con unità che non tornano: mai pronta; dopo 2 lotti il posto va a multiple. - P4 «Rigenera tutte» riscrive un problema come problema.
- P5 si svolge: «Problema con calcolo», scarto dichiarato; senza unità chiede l'unità e non conta come risposta; unità equivalente accettata.
- P6 sbagliata: il motivo, poi i passaggi uno alla volta; la risposta attesa solo con l'ultimo; il fuoco resta sul tasto; ripresa la sessione, i passaggi restano.
- P7 in Esame: stessa richiesta dell'unità, correzione alla consegna. - P8 esportato e reimportato resta un problema; con dati guasti diventa una risposta scritta.
- P9 foglio: «Di cui con calcolo» 0–3, parte da Nessuno. - P10 360 px, testo 1 e 1,25, chiaro e scuro: niente esce.
Servizi simulati: fornitore AI (test/mock_cervello.py più i problemi). Rete chiusa. 0 errori JS."""
import json, os, tempfile
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, FERMO
from mock_cervello import MOCK_CERVELLO

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
FOTO = os.environ.get('IMC_FOTO', ''); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

FIS = {'frasi': ['La velocità media è il rapporto tra lo spazio percorso e il tempo impiegato.', 'L’energia cinetica è metà del prodotto tra la massa e il quadrato della velocità.'],
       'q': 'Un treno numero%d parte da fermo%d e copre%d 7,2 km in 6 min. Qual è la sua velocità media, in m/s?',
       'dati': [{'n': 's', 'v': 7.2, 'u': 'km'}, {'n': 't', 'v': 6, 'u': 'min'}, {'n': 'm', 'v': 2, 'u': 'kg'}],
       'passi': [{'t': 'Dividi lo spazio per il tempo.', 'n': 'v', 'f': 's/t', 'u': 'm/s'}, {'t': 'Usa la massa e il quadrato della velocità.', 'n': 'E', 'f': '0.5*m*v^2', 'u': 'J'}], 'show': '400 J', 'equiv': '0,4 kJ'}
FIS['q'] = 'Un carrello numero%d di massa%d 2 kg copre%d 7,2 km in 6 min a velocità costante. Quanta energia cinetica ha, in J?'
CHI = {'frasi': ['The amount of substance is the mass divided by the molar mass.', 'Molar concentration is the amount of solute divided by the volume of the solution.'],
       'q': 'In un matraccio numero%d si sciolgono%d 5,85 g di sale%d (massa molare 58,5 g/mol) fino a 500 mL. Qual è la concentrazione, in mol/L?',
       'dati': [{'n': 'm', 'v': 5.85, 'u': 'g'}, {'n': 'M_m', 'v': 58.5, 'u': 'g/mol'}, {'n': 'V', 'v': 500, 'u': 'mL'}],
       'passi': [{'t': 'Trova le moli dalla massa.', 'n': 'n', 'f': 'm/M_m', 'u': 'mol'}, {'t': 'Dividi le moli per il volume.', 'n': 'c', 'f': 'n/V', 'u': 'mol/L'}], 'show': '0,2 mol/L', 'equiv': '200 mM'}
MOCK = """([M, modo]) => { localStorage.setItem('imc-groq-chiave', 'gsk_test'); window.M = M; window.MODO = modo; window.VISTE = []; const base = mockCervello({ varia: true });
  IA.chiedi = async (m, fase, o) => { const sys = m[0].content, us = m[1].content; VISTE.push({ sys, us, schema: JSON.stringify((o || {}).schema || '') });
    const r = await base(m, o);
    if (sys.includes('Risolvi problemi con calcolo')) return { ...r, j: { soluzioni: [...us.matchAll(/PROBLEMA (\\d+):/g)].map(x => ({ i: +x[1], conti: '…', risposta: MODO === 'falso' ? '123 ' + M.passi.at(-1).u : M.show })) } };
    if (sys.includes('revisore delle correzioni')) { r.j.correzioni = JSON.parse(us.split('\\n')[1]).map(d => ({ i: d.i, corretta_ok: true, passaggi_ok: true, problema: '' })); return r; }
    if (sys.includes('revisore')) { const bl = us.split('DOMANDE:')[1].split('FONTI:')[0].trim().split(/\\n\\n(?=\\d+\\))/);
      r.j.esiti = bl.map((b, k) => { const e = r.j.esiti[k], f = b.match(/Completa parola(\\d+)/); if (f) return { ...e, risposta: 'valore' + f[1] }; if (b.includes('[collegamento]')) { const voci = [...b.matchAll(/\\n\\s+(\\d)\\) (.+)/g)], dest = [...b.matchAll(/\\n\\s+([A-E])\\) (.+)/g)]; return { ...e, risposta: voci.map(v => v[1] + '-' + dest.find(x => x[2] === 'significato ' + v[2].slice(-1))[1]).join(' ') }; }
        return b.includes('[problema:') ? { ...e, risposta: MODO === 'cieco' || MODO === 'falso' ? '123 ' + M.passi.at(-1).u : 'Viene ' + M.show } : e; }); return r; }
    const nf = +((us.match(/(\\d+) completamenti/) || [])[1] || 0), np = +((us.match(/Scrivi anche (\\d+) problem/) || [])[1] || 0), na = +((us.match(/Scrivi anche (\\d+) domand/) || [])[1] || 0); let g = window._g || 0;
    if (nf) r.j.domande = Array.from({ length: nf }, () => { const k = ++g, s = r.j.domande[0]; return { ...s, o: undefined, q: 'Completa parola' + k + ' termine' + k + 'x voce' + k + 'y con ……', a: ['valore' + k], show: 'valore' + k, ew: ['Controlla.'] }; });
    const num = t => +(us.split('\\n\\nFONTI:\\n')[1].split(t)[0].match(/⟨(\\d+)⟩\\s*$/) || [0, 9999])[1];
    if (na) r.j.collegamenti = Array.from({ length: na }, () => { const k = ++g; return { q: 'Collega elemento' + k + ' insieme' + k + 'z al suo significato', coppie: ['a', 'b', 'c', 'd', 'e'].map(x => ({ a: 'voce ' + x, b: 'significato ' + x, p: 'Lo dice la fonte.', s: num(M.frasi[0]) })) }; });
    if (np && MODO !== 'niente') r.j.problemi = Array.from({ length: np }, () => { const k = ++g, passi = M.passi.map(x => ({ ...x })); if (MODO === 'unita') passi.at(-1).f = passi.at(-1).f.replace('^2', '').replace('n/V', 'V/n');
      return { q: M.q.replaceAll('%d', k), dati: M.dati, passi, risultato: '999 kg', s: [num(M.frasi[0]), num(M.frasi[1])] }; });
    window._g = g; return r; }; }"""
GENERA = """async ([arg, testo, q]) => { document.querySelectorAll('.audio-pillola, .visore').forEach(x => x.remove());
  await CreaQuiz.avvia({ argomento: arg, materia: 'Prova', cosa: 'mix', extra: '', fonti: [], testoIncollato: testo, minuti: 10, nFill: 0, ...q });
  const r = CreaQuiz.tutti().find(x => x.argomento === arg), n = t => r.domande.filter(d => (d.num ? 'num' : d.t) === t).length;
  return { id: r.id, n: [n('mcq'), n('fill'), n('abbinamento'), n('num')], coda: (r.daRivedere || []).map(x => x.domanda.t + ': ' + x.motivo), pr: r.domande.filter(d => d.num), pill: (document.querySelector('.audio-pillola') || {}).textContent,
    scritture: VISTE.filter(x => !x.sys.includes('revisore')).map(x => x.us) }; }"""
fonte = lambda M: ' '.join(M['frasi']) + ' ' + ' '.join('La frase di contorno numero %d racconta un altro particolare dell’argomento.' % i for i in range(14))
FUORI = """() => [...document.querySelectorAll('.qz-app *')].filter(e => { const r = e.getBoundingClientRect(); return r.width && (r.right > innerWidth + 1 || r.left < -1); }).map(e => e.className || e.tagName).slice(0, 4)"""

with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True, service_workers='block', viewport={'width': 360, 'height': 780}, locale='it-IT'); chiudi_rete(ctx, forza=True); ctx.add_init_script(MOCK_CERVELLO)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.goto(URL); pg.wait_for_selector('.tabbar')
    def genera(nome, M, modo, **q):
        pg.evaluate(MOCK, [M, modo]); return pg.evaluate(GENERA, [nome, fonte(M), q])
    def foto(n):
        if FOTO: pg.wait_for_function(FERMO); pg.screenshot(path=os.path.join(FOTO, n + '.png'))
    # P0
    r = genera('Quota zero', FIS, 'ok', nMcq=6, nFill=2, nNum=0); v = pg.evaluate('VISTE')
    ok(r['n'] == [6, 2, 0, 0] and not any('CON CALCOLO' in x['us'] or 'problemi"' in x['schema'] for x in v) and pg.evaluate("typeof Problemi === 'undefined'"), 'P0 quota 0: chunk non caricato, prompt e schema senza problemi %s' % r['n'])
    # P1
    for lingua, M in (('IT fisica', FIS), ('EN chimica', CHI)):
        r = genera('Problemi ' + lingua, M, 'ok', nMcq=5, nFill=2, nAbb=1, nNum=2)
        ok(r['n'] == [5, 2, 1, 2] and not r['coda'], 'P1 %s: 5 multiple, 2 completamenti, 1 collegamento, 2 problemi pronti (%s, %s)' % (lingua, r['n'], r['coda']))
        s = [x for x in r['scritture'] if 'CON CALCOLO' in x]; ok(len(s) == 2 and all('risposta multipla' in x for x in s), 'P1 %s: uno per lotto, nella stessa chiamata delle multiple (%d)' % (lingua, len(s)))
        d = r['pr'][0] if r['pr'] else {}
        k = [d.get('show') == M['show'], d.get('t') == 'fill', d.get('lv') == 'Problema', [c['t'] for c in d.get('cit', [])] == M['frasi'], '999 kg' not in json.dumps(d) and 'risultato' not in json.dumps(d), len(d.get('e', [])) == 4]; ok(all(k), 'P1 %s: risultato calcolato dall’app «%s», con le frasi della fonte %s' % (lingua, d.get('show'), '' if all(k) else (k, d)))
    # P2, P3
    r = genera('Cieco distratto', CHI, 'cieco', nMcq=2, nNum=1); ok(r['n'] == [2, 0, 0, 1] and not r['coda'], 'P2 il revisore cieco sbaglia il conto: un secondo conto cieco dà ragione all’app, la domanda resta (%s, %s)' % (r['n'], r['coda']))
    v = [x for x in pg.evaluate('VISTE') if 'Risolvi problemi' in x['sys']]; ok(len(v) == 1 and CHI['frasi'][0] in v[0]['us'] and CHI['show'] not in v[0]['us'] and 'm/M_m' not in v[0]['us'], 'P2 il secondo conto è cieco: testo e frasi della fonte, non formule né risultato')
    r = genera('Formula sbagliata', CHI, 'falso', nMcq=2, nNum=1); ok(r['n'][3] == 0, 'P2 due conti ciechi danno un altro numero: il problema non è pronto, anche se chi ha visto la soluzione lo approva (%s, %s)' % (r['n'], r['coda']))
    for modo in ('unita', 'niente'):
        r = genera('Ripiego ' + modo, CHI, modo, nMcq=4, nNum=2)
        ok(r['n'] == [6, 0, 0, 0] and not r['coda'] and r['pill'].startswith('6/6 pronte'), 'P3 %s: nessun problema pronto, dopo 2 lotti il posto va a multiple (%s, %s, %s)' % (modo, r['n'], r['coda'], r['pill']))
    # P4
    r = genera('Solo problema', FIS, 'ok', nMcq=0, nNum=1); solo = r['id']; ok(r['n'] == [0, 0, 0, 1] and 'Nessuna multipla' in r['scritture'][0], 'P4 un solo problema, senza multiple %s' % r['n'])
    pg.evaluate(MOCK, [FIS, 'ok'])
    r = pg.evaluate("""async id => { const q = CreaQuiz.tutti().find(x => x.id === id), d = q.domande[0]; await ArchivioQuiz.salvaQuiz({ ...q, domande: [], daRivedere: [{ domanda: d, motivo: 'prova' }] });
      const x = await CervelloQuiz.rigeneraTutte(ArchivioQuiz.quiz(id), () => {}); return [x.domande.map(d => !!d.num), (x.daRivedere || []).length]; }""", solo)
    ok(r == [[True], 0], 'P4 «Rigenera tutte» riscrive un problema come problema %s' % r)
    # P5–P7
    APRI = """async ([id, modo]) => { document.querySelectorAll('.audio-pillola, .visore').forEach(x => x.remove()); await SessioneQuizPulisci(); const d = CreaQuiz.tutti().find(x => x.id === id).domande[0];
      void QuizApp.apri({ id: 'x' }, 'Prova', 'x', { id: 'prova-' + modo + Math.random(), titolo: 'Problemi', k: 1, n: 1 }, () => [d], { occh: 'Prova', titolo: 'Problemi', modo, statiche: true }); }"""
    pg.evaluate("() => { window.SessioneQuizPulisci = async () => 0; }")
    def quiz(modo='neuro'):
        pg.evaluate(APRI, [solo, modo]); pg.locator('#qz-ans').wait_for()
        if modo == 'neuro': pg.click('[data-cert="3"]')
    def rispondi(t):
        pg.locator('#qz-ans').fill(t); pg.locator('.qz-fill .btn').click()
    quiz(); t = pg.inner_text('.qz-app'); foto('problema-1')
    ok('Problema con calcolo' in t and 'scarto del 2%' in t and 'unità equivalente' in t and '400' not in t and pg.locator('[data-az=modifica]').count() == 0, 'P5 si presenta come problema, con lo scarto dichiarato e senza il risultato')
    rispondi('400'); pg.wait_for_function("() => /Aggiungi l’unità/.test(document.querySelector('#avvisi').textContent)")
    ok(pg.locator('.qz-verdetto').count() == 0 and pg.locator('#qz-ans').input_value() == '400' and pg.locator('#qz-ans').is_enabled(), 'P5 senza unità la chiede: niente correzione, quello che hai scritto resta')
    rispondi(FIS['equiv']); pg.locator('.qz-verdetto.ok').wait_for(); t = pg.inner_text('#qz-why'); foto('problema-2')
    ok('20 m/s' in t and '400 J' in t and pg.locator('[data-az=passo]').count() == 0, 'P5 «%s» vale come 400 J; giusta: tutti i passaggi già aperti' % FIS['equiv'])
    quiz(); rispondi('20 m/s'); pg.locator('.qz-verdetto.ko').wait_for(); t = pg.inner_text('.qz-app')
    ok('altra grandezza' in t and '400' not in t and pg.locator('.qz-tappe li').count() == 0, 'P6 unità di un’altra grandezza: il motivo, senza svelare il risultato')
    quiz(); rispondi('1,44 J'); pg.locator('.qz-verdetto.ko').wait_for(); foto('problema-3'); primo = pg.inner_text('.qz-app')
    pg.locator('[data-az=passo]').click(); pg.locator('.qz-tappe li').wait_for(); t = pg.inner_text('.qz-app'); foto('problema-4')
    ok('senza convertire' in primo and 'La tua' not in primo, 'P6 1,44 J: dice che le unità non sono convertite')
    ok('400' not in primo and pg.locator('.qz-tappe li').count() == 1 and '20 m/s' in t and '400 J' not in t, 'P6 primo passaggio: solo quello')
    ok(pg.evaluate("document.activeElement.dataset.az") == 'passo', 'P6 il fuoco resta sul tasto dei passaggi')
    pg.locator('[data-az=passo]').click(); pg.locator('.qz-tappe li').nth(1).wait_for(); t = pg.inner_text('.qz-app'); foto('problema-5')
    ok('400 J' in t and 'la risposta attesa è' in t and pg.locator('[data-az=passo]').count() == 0, 'P6 con l’ultimo passaggio arriva la risposta attesa'); ok(pg.evaluate("document.activeElement.matches('.qz-tappe li:last-child')"), 'P6 il fuoco va sull’ultimo passaggio')
    quiz('esame'); rispondi('400'); pg.wait_for_function("() => /Aggiungi l’unità/.test(document.querySelector('#avvisi').textContent)"); rispondi('400 J')
    ok(pg.locator('.qz-verdetto').count() == 0 and pg.evaluate("document.querySelector('#qz-ans').value") == '400 J', 'P7 in Esame chiede l’unità e non corregge prima della consegna')
    # P10
    for tema, sc in (('light', 1), ('dark', 1), ('light', 1.25), ('dark', 1.25)):
        pg.emulate_media(color_scheme=tema); pg.evaluate("s => document.documentElement.style.setProperty('--scala', s)", str(sc)); quiz(); a = pg.evaluate(FUORI); rispondi('0,144 J'); pg.locator('[data-az=passo]').click(); pg.locator('[data-az=passo]').click(); pg.locator('.qz-tappe li').nth(1).wait_for(); a += pg.evaluate(FUORI); foto('problema-%s-%s' % (tema, sc))
        ok(not a, 'P10 360 px, %s, testo %s: niente esce %s' % (tema, sc, a))
    pg.emulate_media(color_scheme='light'); pg.evaluate("() => document.documentElement.style.removeProperty('--scala')")
    # P8
    r = pg.evaluate("""id => { const d = CreaQuiz.tutti().find(x => x.id === id).domande[0], pack = JSON.stringify({ formato: 'imcpack-v1', domande: { sk: [Dominio.universale(d)] } });
      return [Neuro.importa(pack, 'z'), Neuro.importa(JSON.stringify([d]), 'z')].map(x => [x.scartate, x.domande.length, JSON.stringify((x.domande[0] || {}).num) === JSON.stringify(d.num), (x.domande[0] || {}).show]); }""", solo)
    ok(all(x == [0, 1, True, '400 J'] for x in r), 'P8 esportato e reimportato resta lo stesso problema %s' % r)
    pg.evaluate("""id => { document.querySelectorAll('.visore').forEach(x => x.remove()); const d = JSON.parse(JSON.stringify(CreaQuiz.tutti().find(x => x.id === id).domande[0])); d.num.passi[1].f = 'm*zz'; d.id = 'guasta';
      void QuizApp.apri({ id: 'x' }, 'Prova', 'x', { id: 'guasta', titolo: 'P', k: 1, n: 1 }, () => [d], { occh: 'P', titolo: 'P', modo: 'neuro', statiche: true }); }""", solo)
    pg.locator('#qz-ans').wait_for(); pg.click('[data-cert="3"]'); rispondi('400 J'); pg.locator('.qz-verdetto.ok').wait_for(); ok('completamento' in pg.inner_text('.qz-qtesta').lower(), 'P8 dati guasti: resta una risposta scritta che si corregge come prima')
    # P9
    src = open(os.path.join(QUI, 'v063_centro.py'), encoding='utf8').read(); ns = {}; exec(src[src.index('def pdf_libro'):src.index('PDF = os.path')], ns); pdf = os.path.join(tempfile.mkdtemp(), 'Libro.pdf'); ns['pdf_libro'](pdf)
    pg.evaluate("""() => { document.querySelectorAll('.visore, .foglio-sfondo, .audio-pillola').forEach(x => x.remove()); const voce = { k: 'B3.3', t: 'Membrane' }, piano = { formato: 'pacchetto-studio', tipo: 'piano', id: 'qc-piano', titolo: 'Piano', aggiornato: '2026-12-03', giorniTeoria: 1, giorni: [{ data: '2026-12-03', voci: [voce] }] };
      Studio.importa(piano); window.AVVIATI = []; CreaQuiz.avvia = async o => { AVVIATI.push(o); }; Object.defineProperty(IA, 'unaChiave', { configurable: true, get: () => true }); CreaQuiz.dalPiano(piano, voce); }""")
    pg.locator('.qp .voce-lista', has_text='Scelgo io le pagine').click()
    if pg.evaluate("!Stato.tutti('libro').some(l => !l.deleted)"): pg.locator('.qp input[type=file]').set_input_files(pdf)
    pg.get_by_label('Dalla pagina', exact=True).wait_for(timeout=20000); pg.get_by_label('Dalla pagina', exact=True).fill('2'); pg.get_by_label('Alla pagina', exact=True).fill('3')
    pg.get_by_role('button', name='Avanti', exact=True).click(); pg.get_by_role('button', name='Genera il quiz', exact=True).wait_for(); sel = pg.locator('.qp select').nth(1); foto('problema-foglio')
    ok('Di cui con calcolo' in pg.inner_text('.qp') and sel.input_value() == '0' and sel.locator('option').count() == 4 and pg.evaluate("document.querySelector('.foglio').scrollWidth <= 360"), 'P9 «Di cui con calcolo» 0–3, parte da Nessuno, 360 px')
    pg.get_by_label('Quante domande').fill('12'); pg.locator('.qp select').first.select_option('1'); sel.select_option('3'); pg.get_by_role('button', name='Genera il quiz', exact=True).click(); pg.wait_for_function("() => AVVIATI.length")
    o = pg.evaluate('AVVIATI[0]'); q = [o['nMcq'], o['nFill'], o['nAbb'], o['nNum']]; ok(q == [4, 4, 1, 3], 'P9 12 domande con 1 collegamento e 3 problemi: il totale resta 12 (%s)' % q)
    b.close()
srv.shutdown(); print('\n' + ('TUTTO OK quiz_problemi' if not err else '%d FALLITI: %s' % (len(err), err))); raise SystemExit(1 if err else 0)
