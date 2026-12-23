"""«Collegamento» in Crea › Quiz (22/12/2026, B: sì dell'utente): domande di abbinamento scritte dall'AI, chunk quiz-collega.js.
Percorso vero: foglio di conferma → CreaQuiz.avvia → coda → cervello → filtro → revisore cieco → revisore delle correzioni → quiz aperto e svolto.
⭐ Universalità: fonti di storia in italiano e di biologia in inglese, frasi scritte per il test.
- C0 a quota 0 il chunk non si carica e nessun prompt o schema nomina i collegamenti;
- C1 6 multiple + 2 completamenti + 2 collegamenti: tutti pronti, nella stessa chiamata delle multiple; 4 coppie, ognuna con la sua frase della fonte e il suo perché;
- C2 coppia ambigua o senza frase: si toglie in locale; C3 due coppie scambiate dal cieco: se ne toglie una, la domanda resta; C4 coppie troppo lunghe:
  le accorcia il revisore delle correzioni nella stessa chiamata;
- C2b l'ambiguità provata da sola, senza i revisori (`CollegaQuiz.prepara`), nei due ordini: destinazioni uguali salvo maiuscole o punto, una dentro l'altra,
  voce ripetuta nella sua destinazione → via una coppia; destinazioni solo simili («Na⁺» e «Na», «f'(x)» e «f(x)») → restano tutte;
- C5 il cieco collega tutto diversamente, o la fonte non dà coppie: dopo 2 lotti il posto va a multiple, il quiz arriva al numero chiesto e niente resta in coda;
- C6 un solo collegamento, senza multiple; C7 sospeso: «Rigenera tutte» lo riscrive come collegamento;
- C8 la domanda pronta si svolge: «Collegamento», caselle, correzione con i perché; niente «Modifica»; C9 esportata e reimportata non si perde;
- C10 foglio a 360 px: «Di cui Collegamento» 0–3, parte da Nessuno; senza AI la riga non c'è.
0 errori JS. Servizi simulati: fornitore AI (test/mock_cervello.py più le risposte dei collegamenti), nessuna rete."""
import json, os, tempfile
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, abbina, FERMO
from mock_cervello import MOCK_CERVELLO

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
FOTO = os.environ.get('IMC_FOTO', '')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# [voce, destinazione, frase della fonte]
STORIA = [['Dante', 'Divina Commedia', 'Dante Alighieri scrisse la Divina Commedia durante gli anni dell’esilio.'], ['Boccaccio', 'Decameron', 'Il Decameron di Boccaccio raccoglie cento novelle narrate in dieci giornate.'],
          ['Ariosto', 'Orlando furioso', 'Ariosto pubblicò la prima edizione dell’Orlando furioso nel 1516.'], ['Machiavelli', 'Il Principe', 'Nel Principe Machiavelli descrive come si conquista e si conserva il potere.'],
          ['Tasso', 'Gerusalemme liberata', 'Torquato Tasso completò la Gerusalemme liberata alla corte di Ferrara.']]
BIO = [['Mitocondrio', 'Produce energia', 'The mitochondrion produces most of the energy used by the cell.'], ['Ribosoma', 'Sintetizza le proteine', 'The ribosome builds proteins from the instructions of the RNA.'],
       ['Lisosoma', 'Digerisce i rifiuti', 'The lysosome digests worn out parts and waste of the cell.'], ['Cloroplasto', 'Svolge la fotosintesi', 'The chloroplast carries out photosynthesis in plant cells.'],
       ['Nucleo', 'Conserva il DNA', 'The nucleus stores the genetic material of the cell.']]
MOCK = """([COPPIE, modo]) => { localStorage.setItem('imc-groq-chiave', 'gsk_test'); window.MODO = modo; window.VISTE = []; window.C = COPPIE; let g = window._g || 0; const base = mockCervello({ varia: true });
  IA.chiedi = async (m, fase, o) => { const sys = m[0].content, us = m[1].content; VISTE.push({ sys, us, schema: JSON.stringify((o || {}).schema || '') });
    const r = await base(m, o), di = a => C.find(x => x[0] === a);
    if (sys.includes('revisore delle correzioni')) { const v = JSON.parse(us.split('\\n')[1]);
      r.j.correzioni = v.map(d => ({ i: d.i, corretta_ok: true, passaggi_ok: true, problema: '', ...(d.coppie && d.correggi ? { campi_nuovi: { coppie: d.coppie.map(x => [x[0], di(x[0])[1]]) } } : {}) })); return r; }
    if (sys.includes('revisore')) { const bl = us.split('DOMANDE:')[1].split('FONTI:')[0].trim().split(/\\n\\n(?=\\d+\\))/);
      r.j.esiti = bl.map((b, k) => { const e = r.j.esiti[k], f = b.match(/Completa parola(\\d+)/); if (f) return { ...e, risposta: 'valore' + f[1] }; if (!b.includes('[collegamento]')) return e;
        const voci = [...b.matchAll(/\\n\\s+(\\d)\\) (.+)/g)], dest = [...b.matchAll(/\\n\\s+([A-E])\\) (.+)/g)];
        let l = voci.map(v => dest.find(x => (x[2] === di(v[2])[1]) || x[2].startsWith(di(v[2])[1]))[1]);
        if (MODO === 'scambio') [l[0], l[1]] = [l[1], l[0]]; if (MODO === 'diverso') l = l.slice(1).concat(l[0]);
        return { ...e, risposta: voci.map((v, j) => v[1] + '-' + l[j]).join(' ') }; }); return r; }
    const nf = +((us.match(/(\\d+) completamenti/) || [])[1] || 0), na = +((us.match(/Scrivi anche (\\d+) domand/) || [])[1] || 0);
    if (nf) r.j.domande = Array.from({ length: nf }, () => { const k = ++g, s = r.j.domande[0]; return { ...s, o: undefined, q: 'Completa parola' + k + ' termine' + k + 'x voce' + k + 'y con ……', a: ['valore' + k], show: 'valore' + k, ew: ['Controlla.'] }; });
    const num = t => +(us.split('\\n\\nFONTI:\\n')[1].match(RegExp('⟨(\\\\d+)⟩ ' + t.replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&'))) || [0, 9999])[1];
    if (na && MODO !== 'niente') r.j.collegamenti = Array.from({ length: na }, () => { const k = ++g; return { q: 'Collega elemento' + k + ' insieme' + k + 'z gruppo' + k + 'w alla voce giusta', r: 'x',
      coppie: C.map((c, i) => ({ a: c[0], b: MODO === 'ambigua' && i === 1 ? C[0][1] : (MODO === 'lunghe' && i < 2 || MODO === 'unalunga' && !i) ? c[1] + ' con molte altre parole aggiunte dopo' : c[1], p: 'Lo dice la fonte per ' + c[0] + '.', s: MODO === 'senzafrase' && i === 2 ? 9999 : num(c[2]) })) }; });
    window._g = g; return r; }; }"""
GENERA = """async ([arg, testo, nMcq, nFill, nAbb]) => { document.querySelectorAll('.audio-pillola, .visore').forEach(x => x.remove());
  await CreaQuiz.avvia({ argomento: arg, materia: 'Prova', cosa: 'mix', extra: '', fonti: [], testoIncollato: testo, minuti: 10, nMcq, nFill, ...(nAbb == null ? {} : { nAbb }) });
  const r = CreaQuiz.tutti().find(x => x.argomento === arg), n = t => r.domande.filter(d => d.t === t).length;
  return { id: r.id, n: [n('mcq'), n('fill'), n('abbinamento')], coda: (r.daRivedere || []).map(x => x.domanda.t + ': ' + x.motivo), abb: r.domande.filter(d => d.t === 'abbinamento'), pill: (document.querySelector('.audio-pillola') || {}).textContent,
    scritture: VISTE.filter(x => !x.sys.includes('revisore')).map(x => x.us.split('\\n').filter(y => /^(Scrivi|Nessuna)/.test(y)).map(y => y.slice(0, 60)).join(' | ')) }; }"""

def fonte(coppie, extra=12):
    return ' '.join(c[2] for c in coppie) + ' ' + ' '.join('La frase di contorno numero %d racconta un altro particolare del periodo.' % i for i in range(extra))

with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True, service_workers='block', viewport={'width': 360, 'height': 780}, locale='it-IT'); ctx.add_init_script(MOCK_CERVELLO)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.goto(URL); pg.wait_for_selector('.tabbar')
    def genera(nome, coppie, modo, m, f, a):
        pg.evaluate(MOCK, [coppie, modo]); return pg.evaluate(GENERA, [nome, fonte(coppie), m, f, a])

    # ---------- C0 ----------
    r = genera('Quota zero', STORIA, 'ok', 6, 2, 0); v = pg.evaluate('VISTE')
    ok(r['n'] == [6, 2, 0] and not any('collega' in (x['sys'] + x['us'].split('FONTI:')[0] + x['schema']).lower() for x in v) and pg.evaluate("typeof CollegaQuiz === 'undefined'"), 'C0 quota 0: chunk non caricato, nessun prompt o schema nomina i collegamenti (%s)' % r['n'])
    if os.environ.get('IMC_PROMPT'): json.dump(v, open(os.environ['IMC_PROMPT'], 'w', encoding='utf8'))
    # ---------- C1 ----------
    for lingua, coppie in (('IT storia', STORIA), ('EN biologia', BIO)):
        r = genera('Due collegamenti ' + lingua, coppie, 'ok', 6, 2, 2)
        ok(r['n'] == [6, 2, 2] and not r['coda'], 'C1 %s: 6 multiple, 2 completamenti, 2 collegamenti pronti (%s, coda %s)' % (lingua, r['n'], r['coda']))
        ok(len(r['scritture']) <= 3 and sum('Scrivi anche 1 domanda di COLL' in x and 'risposta multipla' in x for x in r['scritture']) == 2, 'C1 %s: uno per lotto, nella stessa chiamata delle multiple (%s)' % (lingua, r['scritture']))
        d = r['abb'][0] if r['abb'] else {'coppieOk': [], 'cit': [], 'e': [], 'show': ''}; frasi = {c[0]: c[2] for c in coppie}
        ok(len(d['coppieOk']) == 4 and len(d['e']) == 4 and all([x, y] in [c[:2] for c in coppie] for x, y in d['coppieOk']) and [c['t'] for c in d['cit']] == [frasi[x] for x, _ in d['coppieOk']]
           and all(e == '«%s» → «%s»: Lo dice la fonte per %s.' % (x, y, x) for e, (x, y) in zip(d['e'], d['coppieOk'])) and d['show'].count(' → ') == 4, 'C1 %s: 4 coppie, ognuna con la sua frase e il suo perché' % lingua)
    pronta = r['id']
    pg.locator('.audio-fine').wait_for(); ok(pg.text_content('.audio-fine').startswith('10/10 pronte'), 'C1 pillola: %s' % pg.text_content('.audio-fine'))
    # ---------- C2–C4 ----------
    for modo, che in (('ambigua', 'C2 destinazione doppia: via una coppia'), ('senzafrase', 'C2 coppia senza la sua frase: via quella'), ('unalunga', 'C4 una sola lunga: via quella, senza revisore'), ('scambio', 'C3 due scambiate dal cieco: via una'), ('lunghe', 'C4 coppie lunghe accorciate dal revisore')):
        r = genera('Caso ' + modo, STORIA, modo, 2, 0, 1); cp = r['abb'][0]['coppieOk'] if r['abb'] else []
        ok(r['n'] == [2, 0, 1] and len(cp) == 4 and len(r['scritture']) == 1 and len({y for _, y in cp}) == 4 and all(len(y.split()) <= 5 for _, y in cp), '%s, domanda pronta in una sola scrittura (%s, %s)' % (che, r['n'], cp))
        via = {'senzafrase': 'Ariosto', 'ambigua': 'Boccaccio', 'unalunga': 'Dante'}.get(modo)
        if via: ok(cp and via not in [x for x, _ in cp] and not pg.evaluate("VISTE.some(x => x.sys.includes('correzioni') && x.us.split('\\n')[1].includes('correggi'))"), 'C2–C4 tolta proprio la coppia difettosa (%s), in locale' % via)
    # ---------- C2b: solo prepara, 5 coppie; x e y sono le due sotto prova, le altre tre fanno da contorno ----------
    PREPARA = """cp => { const d = { q: 'Collega', t: 'abbinamento', e: [], show: '', coppieOk: [], cit: [], _cp: cp.map(([a, b], i) => ({ a, b, p: 'Perché ' + i, c: { t: 'Frase ' + i } })) };
      const p = CollegaQuiz.prepara(d); return [p, d.coppieOk.map(x => x[0]), d.e.length, d.cit.length]; }"""
    STO, BIOL = [['Dante', 'Divina Commedia'], ['Ariosto', 'Orlando furioso'], ['Tasso', 'Gerusalemme liberata']], [['Nucleus', 'Stores DNA'], ['Ribosome', 'Builds proteins'], ['Lysosome', 'Digests waste']]
    for che, contorno, x, y, via in (
        ('(a) uguali salvo le maiuscole', STO, ['Boccaccio', 'Il Decameron'], ['Petrarca', 'il decameron'], 1),
        ('(a) uguali salvo il punto finale', BIOL, ['Chloroplast', 'Makes sugar'], ['Leaf', 'Makes sugar.'], 1),
        ('(b) una dentro l’altra', BIOL, ['Fermentation', 'ATP'], ['Mitochondrion', 'Produces ATP'], 1),
        ('(b) una dentro l’altra', STO, ['Machiavelli', 'Il Principe'], ['Commento', 'Note a Il Principe'], 1),
        ('(c) solo simili: ione e atomo', BIOL, ['Ion', 'Na⁺'], ['Atom', 'Na'], 0),
        ('(c) solo simili: pezzo di parola', STO, ['Pianta', 'Rosa'], ['Colore', 'Rosato'], 0),
        # 22/12: la parola si riconosce anche attaccata all'articolo, alla virgola o fra parentesi…
        ('(b) articolo con apostrofo dritto', BIOL, ['Fermentation', 'ATP'], ['Mitocondrio', "l'ATP"], 1),
        ('(b) articolo con apostrofo tipografico', BIOL, ['Fermentation', 'ATP'], ['Mitocondrio', 'l’ATP'], 1),
        ('(b) seguita da virgola', BIOL, ['Fermentation', 'ATP'], ['Mitocondrio', 'ATP, energia'], 1),
        ('(b) fra parentesi', BIOL, ['Fermentation', 'ATP'], ['Mitocondrio', 'energia (ATP)'], 1),
        ('(b) genitivo inglese', STO, ['Physicist', 'Newton'], ['Principle', 'Newton’s law'], 1),
        # …ma i segni che cambiano il significato restano
        ('(c) derivata e funzione', STO, ['Derivata', "f'(x)"], ['Funzione', 'f(x)'], 0),
        ('(c) estremi del DNA', BIOL, ['Start', "5'"], ['End', "3'"], 0),
        ('(c) decimale e intero', STO, ['Mezzo in più', '1,5'], ['Dieci in più', '15'], 0),
        ('(c) formula ed elemento', BIOL, ['Base', 'Ca(OH)₂'], ['Metal', 'Ca'], 0),
        ('(c) simbolo e articolo', STO, ['Simbolo', 'L'], ['Grandezza', 'l’induttanza'], 0),
        ('(c) la voce «L» non è l’articolo', STO, ['L', 'l’induttanza'], ['C', 'la capacità'], 0),
        ('(c) la voce «S» non è il genitivo', BIOL, ['S', 'Boltzmann’s entropy'], ['T', "Doesn't depend on mass"], 0),
        ('(d) voce ripetuta dopo l’articolo', BIOL, ['ATP', 'Sintesi dell’ATP'], ['Golgi', 'Packs proteins'], 'x'),
        ('(d) voce ripetuta nella sua destinazione', STO, ['Decameron', 'Autore del Decameron'], ['Boccaccio', 'Novelliere'], 'x'),
        ('(d) voce ripetuta nella sua destinazione', BIOL, ['Membrane', 'Outer membrane'], ['Golgi', 'Packs proteins'], 'x')):
        for prima, dopo in ((x, y), (y, x)):
            tolta = {0: None, 1: dopo[0], 'x': x[0]}[via]; attese = [a for a, _ in [prima] + contorno + [dopo] if a != tolta]
            r = pg.evaluate(PREPARA, [prima] + contorno + [dopo])
            ok(r == [[], attese, len(attese), len(attese)], 'C2b %s, «%s» poi «%s»: %s (%s)' % (che, prima[1], dopo[1], 'via «%s»' % tolta if tolta else 'restano tutte', r))
    # ---------- C5 ----------
    for modo in ('diverso', 'niente'):
        r = genera('Ripiego ' + modo, STORIA, modo, 4, 0, 2)
        ok(r['n'] == [6, 0, 0] and not r['coda'] and r['pill'].startswith('6/6 pronte'), 'C5 %s: dopo 2 lotti il posto va a multiple, 6/6 e niente in coda (%s, %s, %s)' % (modo, r['n'], r['coda'], r['pill']))
        ok(sum('anche' in x for x in r['scritture']) == 2, 'C5 %s: i collegamenti si chiedono in 2 lotti, non oltre (%s)' % (modo, r['scritture']))
    # ---------- C6, C7 ----------
    r = genera('Solo collegamento', STORIA, 'ok', 0, 0, 1); ok(r['n'] == [0, 0, 1] and '"domande"' not in pg.evaluate('VISTE[0].schema') and 'Nessuna multipla' in r['scritture'][0], 'C6 un solo collegamento, senza multiple (%s, %s)' % (r['n'], r['scritture'])); solo = r['id']
    pg.evaluate(MOCK, [STORIA, 'ok'])
    r = pg.evaluate("""async id => { const q = CreaQuiz.tutti().find(x => x.id === id), d = q.domande[0]; await ArchivioQuiz.salvaQuiz({ ...q, domande: [], daRivedere: [{ domanda: d, motivo: 'prova' }] });
      const x = await CervelloQuiz.rigeneraTutte(ArchivioQuiz.quiz(id), () => {}); return [x.domande.map(d => d.t), (x.daRivedere || []).length]; }""", solo)
    ok(r == [['abbinamento'], 0], 'C7 «Rigenera tutte» riscrive un collegamento come collegamento (%s)' % r)
    # ---------- C8: si svolge ----------
    pg.evaluate("id => { document.querySelectorAll('.audio-pillola, .visore').forEach(x => x.remove()); const r = CreaQuiz.tutti().find(x => x.id === id); CreaQuiz.apri({ ...r }); }", solo)
    pg.get_by_role('button', name='Inizia con').wait_for()
    testo = pg.text_content('.visore-corpo'); ok('Modifica domanda' not in testo and 'Rigenera domanda pronta' in testo and 'Dante → Divina Commedia' in testo, 'C8 anteprima: coppie leggibili, niente «Modifica domanda»')
    pg.get_by_role('button', name='Inizia con').click()
    pg.wait_for_selector('.qz-domanda'); ok('Collegamento' in pg.text_content('.qz-qtesta') and pg.locator('[data-az=modifica]').count() == 0, 'C8 si chiama «Collegamento» e non ha «Modifica»')
    if FOTO: pg.wait_for_function(FERMO); pg.screenshot(path=os.path.join(FOTO, 'collega-1.png'))
    pg.click('[data-cert="3"]')
    ordine = pg.evaluate("() => CreaQuiz.tutti().find(x => x.argomento === 'Solo collegamento').domande[0].coppieOk")
    for k, (_, y) in enumerate(ordine): abbina(pg, k, y)
    pg.get_by_role('button', name='Verifica').click(); pg.wait_for_selector('.qz-verdetto.ok')
    ok('Lo dice la fonte per Dante' in pg.text_content('.qz-app'), 'C8 collegata giusta, la correzione dice il perché di ogni coppia')
    if FOTO: pg.wait_for_function(FERMO); pg.screenshot(path=os.path.join(FOTO, 'collega-2.png'), full_page=True)
    # ---------- C9 ----------
    r = pg.evaluate("""id => { const d = CreaQuiz.tutti().find(x => x.id === id).domande[0], pack = JSON.stringify({ formato: 'imcpack-v1', domande: { sk: [Dominio.universale(d)] } });
      const a = Neuro.importa(pack, 'z'), b = Neuro.importa(JSON.stringify([d]), 'z'); return [a, b].map(x => [x.scartate, x.domande.length, x.domande[0] && x.domande[0].t, JSON.stringify((x.domande[0] || {}).coppieOk) === JSON.stringify(d.coppieOk), (x.domande[0] || {}).q === d.q, ((x.domande[0] || {}).e || []).length]); }""", solo)
    ok(all(x == [0, 1, 'abbinamento', True, True, 4] for x in r), 'C9 esportata e reimportata: stesse coppie, stesso testo, stessi perché (%s)' % r)
    # ---------- C10: foglio ----------
    src = open(os.path.join(QUI, 'v063_centro.py'), encoding='utf8').read(); ns = {}; exec(src[src.index('def pdf_libro'):src.index('PDF = os.path')], ns); pdf = os.path.join(tempfile.mkdtemp(), 'Libro.pdf'); ns['pdf_libro'](pdf)
    pg.evaluate("""() => { document.querySelectorAll('.visore, .foglio-sfondo, .audio-pillola').forEach(x => x.remove()); const voce = { k: 'B3.3', t: 'Membrane' }, piano = { formato: 'pacchetto-studio', tipo: 'piano', id: 'qc-piano', titolo: 'Piano', aggiornato: '2026-12-03', giorniTeoria: 1, giorni: [{ data: '2026-12-03', voci: [voce] }] };
      window._qp = { piano, voce }; Studio.importa(piano); window.AVVIATI = []; CreaQuiz.avvia = async o => { AVVIATI.push(o); }; }""")
    def conferma(ai):
        pg.evaluate("ai => { document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove()); Object.defineProperty(IA, 'unaChiave', { configurable: true, get: () => ai }); CreaQuiz.dalPiano(_qp.piano, _qp.voce); }", ai)
        pg.locator('.qp .voce-lista', has_text='Scelgo io le pagine').click()
        if pg.evaluate("!Stato.tutti('libro').some(l => !l.deleted)"): pg.locator('.qp input[type=file]').set_input_files(pdf)
        pg.get_by_label('Dalla pagina', exact=True).wait_for(timeout=20000); pg.get_by_label('Dalla pagina', exact=True).fill('2'); pg.get_by_label('Alla pagina', exact=True).fill('3')
        pg.get_by_role('button', name='Avanti', exact=True).click(); pg.get_by_role('button', name='Genera il quiz', exact=True).wait_for(); pg.wait_for_function(FERMO)
    conferma(False); ok(pg.locator('.qp select').count() == 0, 'C10 senza AI la riga non c’è')
    conferma(True); sel = pg.locator('.qp select').first   # la seconda tendina sono i problemi con calcolo (M3, test/quiz_problemi.py)
    ok(pg.locator('.qp select').count() == 2 and sel.input_value() == '0' and sel.locator('option').count() == 4 and 'Di cui Collegamento' in pg.inner_text('.qp') and pg.evaluate("document.querySelector('.foglio').scrollWidth <= 360"), 'C10 «Di cui Collegamento» 0–3, parte da Nessuno, 360 px senza scorrimento')
    if FOTO: pg.screenshot(path=os.path.join(FOTO, 'collega-foglio.png'))
    pg.get_by_label('Quante domande').fill('12'); sel.select_option('2'); pg.get_by_role('button', name='Genera il quiz', exact=True).click(); pg.wait_for_function("() => AVVIATI.length")
    o = pg.evaluate('AVVIATI[0]'); ok([o['nMcq'], o['nFill'], o['nAbb']] == [6, 4, 2], 'C10 12 domande con 2 collegamenti: 6 multiple, 4 completamenti, 2 collegamenti (%s)' % [o['nMcq'], o['nFill'], o['nAbb']])
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI: %s' % (len(err), err)))
raise SystemExit(1 if err else 0)
