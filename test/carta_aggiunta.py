"""24/12, difetto grave: una flashcard AGGIUNTA a un mazzo cancellava una carta simile (domanda diversa per al più il 20% delle lettere) e ne prendeva i ripassi. Carte.riempi credeva
«tolte dal testo» le carte che non erano nell'elenco ricevuto. Ora lo dice chi chiama (`tutte`), e solo chi passa il mazzo intero.
A «Nuova carta», foglio vero · B «Chiedi a Wind» › Flashcard, lezione vera · C mappa · D quiz del piano, anche rigenerato: niente doppioni · E pacchetto importato ·
G «Modifica carta»: corretta la risposta, resta la stessa carta coi ripassi e il legame con la domanda d'origine, anche se è nata da un errore o se la domanda era già stata corretta ·
F chi passa tutte le righe (appunto, file di Drive riletto) tiene i ripassi del refuso corretto, come prima.
H stessa domanda e risposta diversa: due carte, la prima intatta, da ogni chiamante; stessa domanda e stessa risposta: niente · I una domanda corretta e poi riscritta com'era non copre la carta corretta.
J dai fogli veri: «Modifica» cambia una domanda in un'altra simile e poi si riaggiunge quella di prima; domande uguali salvo maiuscole o accenti (CO/Co, pésca/pèsca) · K mappa: corretto il titolo o con un vicino
in più, «Ricorda» aggiorna la carta di quel rettangolo e non ne fa una seconda; se cambia il testo del rettangolo, cioè la risposta, la carta di prima è sostituita da una da zero (B, 24/12); una carta ritoccata a mano non si tocca.
Dati inventati, medicina ed economia, IT ed EN. Simulati: AI, Google e Drive."""
from chiedi_comune import *
from drive_finto import Drive, dispositivo, a_mano
VED = "() => Carte.carte().map(x => { const m = Stato.prendi('mem-cr-' + x.id); return x.f + ' | ' + x.r.split('\\n')[0] + ' | ' + (m ? m.n : 0); }).sort()"
VOTA = "async f => { const c = Carte.carte().find(x => x.f === f); for (let i = 0; i < 3; i++) Carte.valuta({ c, rev: false }, 3, 5, 'gira'); await Stato.scritto(); }"
PULISCI = "() => { document.querySelectorAll('.foglio-sfondo').forEach(x => x.remove()); for (const t of ['carta', 'memoria', 'mazzo']) for (const r of Stato.tutti(t, true)) Stato.elimina(r.id); for (const [k, r] of Stato.rec) if (['carta', 'memoria', 'mazzo'].includes(r.type)) Stato.rec.delete(k); }"
COPPIE = [('Cos’è l’ipotensione?', 'Pressione bassa', 'Cos’è l’ipertensione?', 'Pressione alta'), ('Che cosa innerva il nervo III?', 'Muscoli dell’occhio', 'Che cosa innerva il nervo IV?', 'Obliquo superiore'),
          ('Causa del diabete di tipo 1?', 'Autoimmune', 'Causa del diabete di tipo 2?', 'Resistenza all’insulina'), ('What does a price floor cause?', 'A surplus', 'What does a price flow cause?', 'A shift'),
          ('What happens in mitosis?', 'Two identical cells', 'What happens in meiosis?', 'Four gametes'), ('Qual è la capitale dell’Austria?', 'Vienna', 'Qual è la capitale dell’Australia?', 'Canberra'),
          ('Quando finì la prima guerra mondiale?', '1918', 'Quando finì la seconda guerra mondiale?', '1945'), ('Che cosa dice l’articolo 1 della Costituzione?', 'Repubblica fondata sul lavoro', 'Che cosa dice l’articolo 7 della Costituzione?', 'Stato e Chiesa'),
          ('Se il prezzo aumenta, la domanda?', 'Diminuisce', 'Se il prezzo diminuisce, la domanda?', 'Aumenta'),
          ('Nervo I: sensitivo o motorio?', 'Sensitivo', 'Nervo II: sensitivo o motorio?', 'Sensitivo')]
def due(pg, nome, metti, coppie=COPPIE):
    for f1, r1, f2, r2 in coppie:
        pg.evaluate(PULISCI); metti(f1, r1); q = pg.evaluate("() => Carte.carte()[0].f"); pg.evaluate(VOTA, q); metti(f2, r2)
        v = pg.evaluate("() => Carte.carte().map(c => [c.f, (Stato.prendi('mem-cr-' + c.id) || { n: 0 }).n])"); ok(len(v) == 2 and sorted(x[1] for x in v) == [0, 3] and dict(v).get(q) == 3, '%s: due carte, la prima coi suoi 3 ripassi, la nuova da zero %s' % (nome, v))
with sync_playwright() as p:
    b = p.chromium.launch(); pg = dispositivo(b, base2, Drive()); a_mano(pg)
    # A
    detto = []
    def a_mano_(f, r):
        pg.evaluate("() => { Stato.prendi('mz-m') || Carte.nuovoMazzo('M', undefined, { id: 'mz-m' }); editorCarta('mz-m'); }"); a = pg.locator('.foglio textarea.campo'); a.nth(0).fill(f); a.nth(1).fill(r)
        pg.locator('.foglio').get_by_role('button', name='Salva').first.click(); pg.wait_for_function("() => { const l = [...document.querySelectorAll('.foglio textarea.campo')]; return l.length === 2 && l.every(x => !x.value); }"); detto.extend(pg.locator('.avviso').all_inner_texts()); pg.evaluate("() => document.querySelectorAll('.foglio-sfondo').forEach(x => x.remove())")
    due(pg, 'A a mano', a_mano_)
    # G
    def modifica(f, r):
        pg.evaluate("() => { const c = Carte.carte()[0]; editorCarta(c.mazzo, c); }"); a = pg.locator('.foglio textarea.campo'); a.nth(0).fill(f); a.nth(1).fill(r); pg.locator('.foglio').get_by_role('button', name='Salva').first.click(); a.nth(0).wait_for(state='detached')
    ERR = "() => Carte.daErrori([{ schedaId: 'sim:1', q: 'Dove avviene la glicolisi?', giusta: 'Nel citosol', qid: 'q1', chiave: 'glicolisi', concetto: 'Glicolisi' }], true)"
    pg.evaluate(PULISCI); pg.evaluate(ERR); pg.evaluate(VOTA, 'Dove avviene la glicolisi?'); modifica('Dove avviene la glicolisi?', 'Nel citosol della cellula'); v = pg.evaluate(VED), pg.evaluate("() => Carte.carte().map(c => [c.origine?.domande, c.concetto, c.tag])")
    ok(v == (['Dove avviene la glicolisi? | Nel citosol della cellula | 3'], [[['q1'], 'Glicolisi', 'errore']]), 'G carta nata da un errore: risposta corretta, stessa carta %s %s' % v); pg.evaluate(ERR); ok(pg.evaluate(VED) == v[0], 'G rifatto l’errore: nessun doppione %s' % pg.evaluate(VED))
    pg.evaluate(PULISCI); a_mano_('What is elasticity?', 'Response'); pg.evaluate(VOTA, 'What is elasticity?'); modifica('What is price elasticity of demand?', 'Response'); modifica('What is price elasticity of demand?', 'Response of quantity to price'); v = pg.evaluate(VED)
    ok(v == ['What is price elasticity of demand? | Response of quantity to price | 3'], 'G domanda corretta e poi la risposta: stessa carta %s' % v)
    # H, I
    MED, ECO = ('Funzione del rene?', 'Filtra il sangue', 'Produce eritropoietina'), ('What raises prices?', 'More demand', 'Less supply')
    def seconda(nome, metti, casi=(MED, ECO)):
        for f, r1, r2 in casi:
            pg.evaluate(PULISCI); metti(f, r1); pg.evaluate(VOTA, f); metti(f, r2); v = pg.evaluate(VED); atteso = sorted(['%s | %s | 3' % (f, r1), '%s | %s | 0' % (f, r2)]); metti(f, r2); metti(f, r1)
            ok(v == atteso and pg.evaluate(VED) == v, 'H %s: stessa domanda, risposta diversa: due carte; riscritte uguali, niente di nuovo %s' % (nome, v))
    seconda('a mano', a_mano_); ok('Questa carta c’è già nel mazzo.' in detto, 'H a mano: la carta uguale non si crea, e lo dice')
    pg.evaluate(PULISCI); a_mano_('Cos’è l’osmosi?', 'Diffusione dell’acqua'); pg.evaluate(VOTA, 'Cos’è l’osmosi?'); modifica('Che cosa si intende per osmosi inversa?', 'Acqua spinta a pressione'); a_mano_('Cos’è l’osmosi?', 'Diffusione dell’acqua'); v = pg.evaluate(VED)
    ok(v == ['Che cosa si intende per osmosi inversa? | Acqua spinta a pressione | 3', 'Cos’è l’osmosi? | Diffusione dell’acqua | 0'], 'I domanda corretta e poi riscritta com’era: due carte %s' % v)
    pg.evaluate(PULISCI); a_mano_(*MED[:2]); pg.evaluate(VOTA, MED[0]); pg.evaluate("() => Stato.elimina(Carte.carte()[0].id)"); a_mano_(MED[0], MED[2]); v = pg.evaluate(VED); ok(v == ['Funzione del rene? | Produce eritropoietina | 0'], 'I carta eliminata, stessa domanda con altra risposta: da zero %s' % v)
    a_mano_(*MED[:2]); v = pg.evaluate(VED); ok('Funzione del rene? | Filtra il sangue | 3' in v and len(v) == 2, 'I la carta eliminata riscritta uguale ritrova i suoi ripassi %s' % v)
    # C: la domanda della carta la scrive la mappa dal rettangolo vicino; due rettangoli danno domande quasi uguali
    pg.evaluate("() => caricaChunk('mappa-concetti.js', () => typeof MappaConcetti !== 'undefined')")
    M = "([a, b, solo]) => MappaConcetti.ricorda({ id: 'mp-1', type: 'mappa', titolo: 'Pressione', nodi: [{ id: 'r', padre: null, t: 'Pressione' }, { id: 'p', padre: 'r', t: 'Misura' }, { id: 'a', padre: 'p', t: a, rel: 'se scende si chiama' }, { id: 'b', padre: 'p', t: b, rel: 'se sale si chiama' }] }, [solo])"
    giro = []
    due(pg, 'C mappa', lambda f, r: (giro.append(1), pg.evaluate(M, ['Ipotensione', 'Ipertensione', 'a' if len(giro) % 2 else 'b'])), COPPIE[:1])
    # J
    for f1, r1, f2, r2 in (('Cos’è l’ipotensione?', 'Pressione bassa', 'Cos’è l’ipertensione?', 'Pressione alta'), ('What does a price floor cause?', 'A surplus', 'What does a price flow cause?', 'A shift')):
        pg.evaluate(PULISCI); a_mano_(f1, r1); pg.evaluate(VOTA, f1); modifica(f2, r2); a_mano_(f1, r1); v = pg.evaluate(VED); ok(v == sorted(['%s | %s | 3' % (f2, r2), '%s | %s | 0' % (f1, r1)]), 'J modificata in un’altra simile, poi riaggiunta quella di prima: due carte %s' % v)
    for f1, r1, f2, r2 in (('CO', 'Monossido di carbonio', 'Co', 'Cobalto'), ('Pésca', 'Il pescare', 'Pèsca', 'Il frutto'), ('Polish', 'From Poland', 'polish', 'To make shiny')):
        pg.evaluate(PULISCI); a_mano_(f1, r1); pg.evaluate(VOTA, f1); a_mano_(f2, r2); v = pg.evaluate(VED); ok(v == sorted(['%s | %s | 3' % (f1, r1), '%s | %s | 0' % (f2, r2)]), 'J uguali salvo maiuscole o accenti: due carte %s' % v)
    # K
    MP = """(o) => { const m = { id: o.id || 'mp-1', type: 'mappa', titolo: o.t, nodi: [{ id: 'r', padre: null, t: 'Centro' }, ...o.n.map(([id, t]) => ({ id, padre: 'r', t }))], legami: [], fonte: o.libro ? { libro: o.libro } : undefined }; MappaConcetti.ricorda(m, m.nodi.map(n => n.id)); }"""
    CM = "() => Carte.carte().map(c => [c.r, c.f, (Stato.prendi('mem-cr-' + c.id) || { n: 0 }).n]).sort()"; TUTTI = "async () => { for (const c of Carte.carte()) for (let i = 0; i < 3; i++) Carte.valuta({ c, rev: false }, 3, 5, 'gira'); await Stato.scritto(); }"
    for tit, nodi in (('La celula', [['a', 'Mitocondrio'], ['b', 'Ribosmoa'], ['c', 'Nucleo']]), ('Marketss', [['a', 'Supply'], ['b', 'Dmeand'], ['c', 'Elasticity']])):
        giusto = 'La cellula' if tit[0] == 'L' else 'Markets'; refuso = {'Ribosmoa': 'Ribosoma', 'Dmeand': 'Demand'}
        for libro in (None, 'lb-1'):
            pg.evaluate(PULISCI); pg.evaluate(MP, {'t': tit, 'n': nodi, 'libro': libro}); pg.evaluate(TUTTI); pg.evaluate(MP, {'t': giusto, 'n': nodi, 'libro': libro}); v = pg.evaluate(CM)
            ok(len(v) == 3 and all(x[2] == 3 and '«%s»' % giusto in x[1] for x in v), 'K titolo corretto: 3 carte, domanda nuova, ripassi loro %s' % v)
            n2 = nodi[:1] + [['z', 'Golgi' if giusto[0] == 'L' else 'Surplus']] + [[k, refuso.get(x, x)] for k, x in nodi[1:]]; pg.evaluate(MP, {'t': giusto, 'n': n2, 'libro': libro}); v = pg.evaluate(CM)
            ok(sorted((x[0], x[2]) for x in v) == sorted((x, 0 if k == 'z' or x in refuso.values() else 3) for k, x in n2), 'K un vicino in più e un refuso corretto nel rettangolo: 4 carte, quella col refuso non c’è più e la corretta riparte da zero %s' % v)
            n3 = [[k, 'Lisosoma' if k == 'a' else x] for k, x in n2]; pg.evaluate(MP, {'t': giusto, 'n': n3, 'libro': libro}); v = pg.evaluate(CM); ok(sorted((x[0], x[2]) for x in v) == sorted((x, 3 if k == 'c' else 0) for k, x in n3), 'K rettangolo rinominato in un’altra cosa: la sua carta è sostituita, le altre intatte %s' % v)
            ok(pg.evaluate("f => [...Stato.rec.values()].filter(c => c.type === 'carta' && c.deleted && c.r === f).map(c => !!c.f && (Stato.prendi('mem-cr-' + c.id) || { n: 0 }).n)", nodi[0][1]) == [3], 'K quella sostituita si può ancora recuperare: testo e 3 ripassi ci sono')
    # la risposta opposta nello stesso rettangolo, a domanda uguale; due rettangoli che si somigliano; un rettangolo tolto; la carta ritoccata dallo studente
    for r1, r2 in (('10 mg', '100 mg'), ('Afferenti', 'Efferenti'), ('Elastic', 'Inelastic'), ('È vivo', 'Non è vivo')):
        pg.evaluate(PULISCI); pg.evaluate(MP, {'t': 'Uno', 'n': [['a', r1]]}); pg.evaluate(TUTTI); [pg.evaluate(MP, {'t': 'Uno', 'n': [['a', r2]]}) for _ in 'xy']; v = pg.evaluate(CM); ok([(x[0], x[2]) for x in v] == [(r2, 0)], 'K «%s» → «%s» nello stesso rettangolo: una carta sola, da zero %s' % (r1, r2, v))
        pg.evaluate(PULISCI); pg.evaluate(MP, {'t': 'Uno', 'n': [['a', r1], ['b', r2]]}); pg.evaluate(TUTTI); pg.evaluate(MP, {'t': 'Uno', 'n': [['a', r2 + ' x'], ['b', r2]]}); v = pg.evaluate(CM); ok(sorted((x[0], x[2]) for x in v) == sorted([(r2 + ' x', 0), (r2, 3)]), 'K due rettangoli simili, ne cambia uno: l’altro tiene la carta e i ripassi %s' % v)
    pg.evaluate(PULISCI); pg.evaluate(MP, {'t': 'Uno', 'n': [['a', 'Rene'], ['b', 'Cuore']]}); pg.evaluate(TUTTI); pg.evaluate(MP, {'t': 'Uno', 'n': [['b', 'Cuore']]}); v = pg.evaluate(CM); ok(sorted((x[0], x[2]) for x in v) == [('Cuore', 3), ('Rene', 3)], 'K rettangolo tolto dalla mappa: la sua carta resta %s' % v)
    pg.evaluate(PULISCI); pg.evaluate(MP, {'t': 'Uno', 'n': [['a', 'Rene']]}); pg.evaluate(TUTTI); pg.evaluate("() => { const c = Carte.carte()[0]; c.f = 'La mia domanda?'; Stato.salva(c, true); }"); [pg.evaluate(MP, {'t': 'Uno', 'n': [['a', 'Cuore']]}) for _ in 'xy']; v = pg.evaluate(CM); ok(sorted((x[0], x[2]) for x in v) == [('Cuore', 0), ('Rene', 3)], 'K carta ritoccata a mano e rettangolo cambiato: la sua resta, più quella nuova %s' % v)
    pg.evaluate(PULISCI); pg.evaluate(MP, {'t': 'Uno', 'n': [['a', 'Rene']]}); pg.evaluate(TUTTI); pg.evaluate("() => { for (const c of Carte.carte()) { delete c.nodo; delete c.gen; Stato.salva(c, true); } }"); pg.evaluate(MP, {'t': 'Uno', 'n': [['a', 'Reni']]}); v = pg.evaluate(CM); ok(sorted((x[0], x[2]) for x in v) == [('Rene', 3), ('Reni', 0)], 'K carta nata prima, senza legame: resta, meglio un doppione che una perdita %s' % v)
    pg.evaluate(PULISCI); pg.evaluate(MP, {'t': 'Uno', 'n': [['a', 'Rene']]}); pg.evaluate("() => { const c = Carte.carte()[0]; c.f = 'La mia domanda sul rene?'; Stato.salva(c, true); }"); pg.evaluate(MP, {'t': 'Due', 'n': [['a', 'Rene']]}); v = pg.evaluate(CM); ok([x[1] for x in v] == ['La mia domanda sul rene?'], 'K carta ritoccata a mano: resta com’è, nessun doppione %s' % v)
    pg.evaluate(PULISCI); pg.evaluate(MP, {'t': 'Uno', 'n': [['a', 'Rene'], ['b', 'Cuore']]}); pg.evaluate(TUTTI); pg.evaluate("() => { for (const c of Carte.carte()) { delete c.nodo; delete c.gen; Stato.salva(c, true); } }"); pg.evaluate(MP, {'t': 'Due', 'n': [['a', 'Rene'], ['b', 'Cuore']]}); v = pg.evaluate(CM); ok(len(v) == 2 and all(x[2] == 3 and '«Due»' in x[1] for x in v), 'K carte nate prima di oggi: riconosciute dalla risposta %s' % v)
    pg.evaluate(PULISCI); pg.evaluate(MP, {'id': 'mp-1', 't': 'Uno', 'n': [['a', 'Rene']], 'libro': 'lb-1'}); pg.evaluate(MP, {'id': 'mp-2', 't': 'Due', 'n': [['a', 'Rene']], 'libro': 'lb-1'}); v = pg.evaluate(CM); ok(len(v) == 2, 'K due mappe dello stesso libro: ognuna la sua carta %s' % v)
    # D
    pg.evaluate("async () => { await caricaMotoreStudio(); await caricaChunk('strumenti-quiz.js', () => typeof CodaQuizQualita !== 'undefined'); await caricaImportaQuiz(); await Stato.salva({ id: 'pk-ai-p1', type: 'pacchetto', updatedAt: 0, contenuto: { tipo: 'piano', id: 'ai-p1', titolo: 'P', giorni: [] } }, true); }")
    UNITA = """async l => { await CodaQuizQualita.innestaUnita({ id: 'cq-1', account: CodaQuiz.accountAttuale(), stato: 'completato', innestoId: 'qc-coda-cq-1', specifica: { pianoId: 'ai-p1', microstep: 'U1', argomento: 'Pressione', materia: 'Fisiologia', carte: true },
      risultati: l.map(([f, r], i) => ({ id: 'q' + f.length + i, tipo: 'mcq', domanda: f, opzioni: [r, 'Altro uno', 'Altro due', 'Altro tre'], esatta: 0, spiegazione: 'Lo dice il testo.' })) }); }"""
    due(pg, 'D quiz del piano', lambda f, r: pg.evaluate(UNITA, [[f, r]]))
    seconda('quiz del piano', lambda f, r: pg.evaluate(UNITA, [[f, r]]))
    pg.evaluate(PULISCI); tutte = [[f, r] for c in COPPIE[:3] for f, r in ((c[0], c[1]), (c[2], c[3]))]; pg.evaluate(UNITA, tutte); [pg.evaluate(VOTA, f) for f, _ in tutte]; v = pg.evaluate(VED)
    pg.evaluate(UNITA, tutte); pg.evaluate(UNITA, tutte[:2]); ok(len(v) == 6 and all(x.endswith('| 3') for x in v) and pg.evaluate(VED) == v, 'D quiz del piano rigenerato, intero e poi in parte: 6 carte, nessun doppione, nessun ripasso perso')
    pg.evaluate(UNITA.replace('Lo dice il testo.', 'Spiegazione riscritta.'), tutte); r = pg.evaluate("() => Carte.carte().filter(c => c.r.endsWith('Spiegazione riscritta.')).length"); ok(pg.evaluate(VED) == v and r == 6, 'D rigenerato con le spiegazioni riscritte: stesse 6 carte, spiegazioni nuove (%d)' % r)
    # E
    PACCO = "([f, r]) => Dominio.importa({ formato: 'imcpack-v1', titolo: 'Clinica', archetipo: 'scienze_sperimentali', programma: [{ codiceStep: 'S1', titolo: 'Uno', sottostep: [{ sk: 's1', titolo: 'Pressione', oreStimate: 1 }] }], domande: {}, flashcard: [{ sk: 's1', fronte: f, retro: r }] })"
    try: due(pg, 'E pacchetto', lambda f, r: pg.evaluate(PACCO, [f, r]), COPPIE[:3])
    except Exception as e: ok(False, 'E pacchetto non importato: %s' % str(e)[:200])
    seconda('pacchetto', lambda f, r: pg.evaluate(PACCO, [f, r]))
    # F
    pg.evaluate(PULISCI); T = ('Dove si trova il ribosmoa? :: Nel citoplasma', 'Dove si trova il ribosoma? :: Nel citoplasma')
    for i, t in enumerate(T): pg.evaluate("async t => { Appunti.salva({ ...(Stato.prendi('ap-L') || Appunti.nuovo({ id: 'ap-L', titolo: 'L' })), testo: t }); await Stato.scritto(); }", t); i or pg.evaluate(VOTA, 'Dove si trova il ribosmoa?')
    v = pg.evaluate(VED); ok(v == ['Dove si trova il ribosoma? | Nel citoplasma | 3'], 'F appunto: refuso corretto, stessa carta %s' % v); pg.evaluate(PULISCI)
    for i, t in enumerate(T): pg.evaluate("async t => { await caricaChunk('studio-verifica.js', () => typeof ImportaCarte !== 'undefined'); const v = Drive.scaricaTesto; Drive.scaricaTesto = async () => t; try { await ImportaCarte.importaFileDrive('fx', 'cellula.txt'); } finally { Drive.scaricaTesto = v; } }", t.replace(' :: ', '\t')); i or pg.evaluate(VOTA, 'Dove si trova il ribosmoa?')
    v = pg.evaluate(VED); ok(v == ['Dove si trova il ribosoma? | Nel citoplasma | 3'], 'F file di Drive riletto: refuso corretto, stessa carta %s' % v); ok(not pg.errori, 'nessun errore di pagina %s' % pg.errori[:2]); pg.context.close()
    # B
    pg = pagina(b)
    def wind(f, r): chiedi(pg, f, {**BENE, 'risposta': r + ' [p. 2].'}); x = pg.locator('.lz-azioni .btn', has_text='Flashcard'); pg.locator('.lz-rt', has_text=r).wait_for(); x.click(); pg.locator('.lz-azioni .btn', has_text='Flashcard creata').wait_for()
    due(pg, 'B Chiedi a Wind', wind, [('Quante gemme si lasciano in inverno?', 'In inverno restano due o tre gemme per ramo', 'Quante gemme si lasciano in autunno?', 'In inverno si lasciano due o tre gemme per ramo')])
    f = 'Quante gemme si lasciano in inverno?'; pg.evaluate(PULISCI); wind(f, 'In inverno restano due o tre gemme per ramo'); pg.evaluate(VOTA, f); wind(f, 'In inverno si lasciano due o tre gemme per ramo'); v = pg.evaluate(VED); ok(len(v) == 2 and sorted(x[-1] for x in v) == ['0', '3'], 'H Chiedi a Wind: stessa domanda, risposta diversa: due carte %s' % v)
    ok(not pg.errs, 'B nessun errore di pagina %s' % pg.errs[:2]); b.close()
srv.shutdown(); srv2.shutdown(); print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
