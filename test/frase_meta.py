# 24/12: una frase dell'AI ferma a metà dentro un formato valido («restano due o tre gemme per») non diventa una flashcard né una domanda senza avviso.
# Una regola sola (intera/monca/carteIntere, 01-json.ts) in ogni punto dove il testo dell'AI diventa una scheda salvata: Wind sulla pagina del libro, «Domande
# proposte» dall'appunto, Domande AI, Crea quiz (FiltroQuiz), coda e incolla (Validatore), verifiche della lezione. AI finta; app, dati e schermo veri. Quattro materie, IT ed EN.
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url
srv, BASE = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
INTERI = ['La luce che entra nell’occhio ci passa attraverso', 'Il filtro lascia che l’acqua ci scorra attraverso.', 'Le gemme si tolgono a fine inverno.', 'The state that it is in.', 'Lo hanno mostrato Rossi et al.', 'because of', 'in spite of', 'Installa di nuovo l’ultimo plug-in', 'int totale = prezzo + iva ;', 'I tilacoidi sono dentro il cloroplasto [p. 12].', 'Il pH scende sotto 7']
MONCHI = [('Il glucosio entra nella cellula attraverso', ''), ('Entra nella cellula. Il sodio passa attraverso la', 'Entra nella cellula.'), ('Il prezzo si forma sul mercato mediante', ''), ('Restano due o tre gemme per', ''), ('La fase luminosa sta nei tilacoidi. Il ciclo di Calvin avviene nello', 'La fase luminosa sta nei tilacoidi.'), ('Cosa chiede: il prezzo massimo.\nIl concetto: il tetto sta sotto il', 'Cosa chiede: il prezzo massimo.'),
          ('A price ceiling creates a shortage. Buyers want more units than', 'A price ceiling creates a shortage.'), ('La vela è formata da randa, fiocco e (', ''), ('Si pota due volte [p. 2]. La seconda volta si accorciano i rami dei [p. 3]', 'Si pota due volte [p. 2].'), ('the membrane is mostly made of', '')]
with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h, scala in ((360, 780, 1), (360, 640, 1.25)):
        n = '%d×%d ×%s' % (w, h, scala); ctx = b.new_context(viewport={'width': w, 'height': h}, service_workers='block'); chiudi_rete(ctx); pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append(str(e)) or print(' FAIL', e))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.evaluate("s => document.documentElement.style.setProperty('--scala', s)", scala)
        if scala == 1:
            r = pg.evaluate('l => l.map(x => intera(x))', INTERI); ok(r == INTERI, 'regola · testi interi intatti: %s' % [x for x, y in zip(INTERI, r) if x != y])
            for t, a in MONCHI: r = pg.evaluate('x => intera(x)', t); ok(r == a, 'regola · «%s» → «%s»' % (t.replace('\n', ' ')[-34:], r.replace('\n', ' ')))
        # 1. Wind: «fai le flashcard di questa pagina»
        pg.evaluate("""async () => { await caricaChunk('mascotte.js', () => typeof Mascotte !== 'undefined'); localStorage.setItem('imc-groq-chiave', 'gsk_finta');
          window.__risp = []; IA.chiedi = async () => { const j = window.__risp.shift(); return { j, testo: JSON.stringify(j), prov: 'groq', modello: 'finto' }; }; }""")
        pg.evaluate("""async () => { await caricaChunk('lettore.js', () => typeof Lettore !== 'undefined'); const d = h('dialog.visore', { id: 'finto' }); document.body.append(d); d.showModal();
          const l = { libro: 'Il glicine', fine: 9, pagina: () => 2, testo: async () => 'Le gemme si tolgono a fine inverno. La fioritura arriva ad aprile.' }; Lettore.ora = () => l;
          window.__risp = [{ risposta: 'Va bene.', azioni: [{ tipo: 'carte_pagina', n: 4 }] }, { carte: [{ f: 'Quando si pota?', r: 'A fine inverno' }, { f: 'Quante gemme restano?', r: 'Ne restano due o tre per' }, { f: 'Come si pota?', r: 'Si tolgono i rami vecchi. Poi si accorciano quelli dei' }, { f: 'Quando fiorisce?', r: 'Ad aprile' }] }];
          Mascotte.apri(); await Mascotte.invia('fai quattro flashcard da questa pagina'); }""")
        pg.locator('.masc-azione').get_by_role('button', name='Avvia').click()
        pg.wait_for_function("() => /Fatto: \\d+ flashcard/.test(document.body.innerText)"); t = pg.evaluate("() => [...document.querySelectorAll('.masc-msg')].map(x => x.textContent).filter(x => /Fatto: \\d+ flashcard/.test(x)).pop()")
        c = pg.evaluate("() => Carte.carte().filter(c => /Il glicine/.test(Stato.prendi(c.mazzo).nome)).map(c => c.f + ' → ' + c.r).sort()")
        ok(c == ['Come si pota? → Si tolgono i rami vecchi.', 'Quando fiorisce? → Ad aprile', 'Quando si pota? → A fine inverno'], n + ' · Wind sulla pagina: salvate solo frasi intere %s' % c)
        ok('3 flashcard' in t and 'Testo dell’AI fermo a metà: 1 scartata e 1 accorciata.' in t, n + ' · Wind lo dice: «%s»' % t[-150:])
        ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), n + ' · Wind: niente esce di lato'); pg.evaluate("() => { document.querySelector('#finto').close(); document.querySelectorAll('dialog[open]').forEach(d => d.close()); }")
        # 2. «Domande proposte» dall'appunto: righe «domanda :: risposta», quindi flashcard
        pg.evaluate("""() => { window.__righe = null; Spiega.chat = async () => ({ domande: [{ q: 'Che cosa crea un tetto al prezzo?', r: 'Una scarsità' }, { q: 'Perché si formano le code?', r: 'Chi compra vuole più pezzi di quanti ne offre il' }] });
          void aiDomande({ id: 'z', titolo: 'Prezzi', testo: 'Il tetto sta sotto l’equilibrio' }, r => { window.__righe = r; }); }""")
        f = pg.locator('.foglio', has_text='Domande proposte'); f.wait_for(); t = f.inner_text(); ok('1 scartata' in t and 'quanti ne offre' not in t and 'Una scarsità' in t, n + ' · appunto: la proposta monca non c’è e lo dice'); f.get_by_role('button', name='Aggiungi le scelte').click()
        pg.wait_for_function('() => window.__righe'); ok(pg.evaluate('window.__righe') == ['- Che cosa crea un tetto al prezzo? :: Una scarsità'], n + ' · appunto: %s' % pg.evaluate('window.__righe'))
        if scala != 1: ctx.close(); continue
        # 3. Domande AI, Crea quiz, coda e incolla, verifiche della lezione
        r = pg.evaluate("""async () => { await caricaChunk('domande-ai.js', () => typeof AIGenDomande !== 'undefined'); await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof FiltroQuiz !== 'undefined'); await caricaChunk('testo-wind.js', () => typeof DomandeLezione !== 'undefined'); await caricaChunk('studio-verifica.js', () => typeof Numeri !== 'undefined');
          const d = x => ({ t: 'mcq', q: 'Dove avviene la fase luminosa della fotosintesi?', o: ['Nei tilacoidi', 'Nel nucleo', 'Nello stroma', 'Nei ribosomi', 'Nella parete'], ew: ['Qui sta il DNA.', 'Qui sta il ciclo di Calvin.', 'Qui nascono le proteine.', 'Qui c’è cellulosa.'],
            e: ['Cosa chiede: il luogo.', 'Il concetto: la clorofilla sta nei tilacoidi.', 'Passaggio 1: la luce colpisce la clorofilla.', 'In sintesi: tilacoidi.'], cit: [{ t: 'La clorofilla sta nelle membrane dei tilacoidi.' }], ...x }), F = 'La clorofilla sta nelle membrane dei tilacoidi.';
          const lunga = 'Nello spazio che sta fra le due membrane e il', op = ['Nei tilacoidi', lunga, 'Nello stroma', 'Nei ribosomi', 'Nella parete'], meta = 'Il concetto: la clorofilla assorbe la luce per', out = {};
          out.ai = [AIGenDomande.controlla(d({}), []), AIGenDomande.controlla(d({ o: op }), []), AIGenDomande.controlla(d({ ew: ['x', meta, 'y', 'z'] }), [])]; const g = d({ e: ['Cosa chiede: il luogo.', 'In sintesi: tilacoidi.', meta] }); out.aiE = [AIGenDomande.controlla(g, []), g.e];
          const s = d({ e: [...d({}).e.slice(0, 3), 'In sintesi: nei tilacoidi. La luce serve a produrre energia per la'] }); out.quiz = [FiltroQuiz.controlla(d({}), F, []), FiltroQuiz.controlla(d({ o: op }), F, []), FiltroQuiz.controlla(s, F, []), s.e[3]];
          const q = x => ({ id: 'q1', opzioni: ['Una scarsità', 'Un surplus', 'Niente', 'Un monopolio'], esatta: 0, domanda: 'Che cosa crea un tetto al prezzo?', spiegazione: 'Il tetto sta sotto l’equilibrio.', ...x }), m = x => Validatore.valida([x]).qualita.filter(p => /metà/.test(p.msg)).map(p => p.sev);
          const z = Validatore.ripara([q({ spiegazione: 'Il tetto sta sotto l’equilibrio. Chi compra vuole più pezzi di quanti ne offre il' })]);
          out.coda = [m(q({})), m(q({ opzioni: ['Una scarsità', 'Un surplus di pezzi che resta in magazzino presso il', 'Niente', 'Un monopolio'] })), m(q({ spiegazione: 'Chi compra vuole più pezzi di quanti ne offre il' })), z.qs[0].spiegazione, z.log.some(l => /ferma a metà/.test(l))];
          out.lez = DomandeLezione.da({ domande: [{ q: 'A che serve la deriva?', opts: ['Tiene la rotta', 'Fa da ancora', 'Regge l’albero', 'Serve a tenere pulito il fondo della'], giusta: 'Tiene la rotta', spieg: 'Impedisce di scarrocciare [p. 61]. È una lama sotto lo' }], perche: { q: 'Perché si vira?', attesa: 'Perché la barca non può andare dritta contro il' } }); return out; }""")
        ok(r['ai'][0] is None and all('metà' in str(x) for x in r['ai'][1:]) and r['aiE'] == [None, ['Cosa chiede: il luogo.', 'In sintesi: tilacoidi.']], 'Domande AI: opzione e «perché» monchi fuori, passaggio monco tolto %s' % r['ai'])
        ok(r['quiz'] == [[], ['opzione ferma a metà: completala'], [], 'In sintesi: nei tilacoidi.'], 'Crea quiz: opzione monca al revisore, passaggio accorciato %s' % r['quiz'])
        ok(r['coda'] == [[], ['err'], ['err'], 'Il tetto sta sotto l’equilibrio.', True], 'coda e incolla: si accorcia e lo scrive nel registro, se non resta niente si corregge %s' % r['coda'])
        x = r['lez']; ok(len(x) == 1 and len(x[0]['opts']) == 3 and x[0]['spieg'] == 'Impedisce di scarrocciare [p. 61].', 'lezione: via il distrattore monco e il «perché» senza risposta intera %s' % x); ctx.close()
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else 'ERRORI: %d' % len(err)); raise SystemExit(1 if err else 0)
