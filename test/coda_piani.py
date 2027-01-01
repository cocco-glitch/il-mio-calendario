"""N121 (01/01, richiesta dell'utente): più materie insieme in «Prepara la giornata», una corsa sola.
Ogni piano numera i suoi argomenti da U1: due piani con lo stesso U1 non devono mai scambiarsi domande, pagine, libro, materia o conti.
Servizi simulati: IA.chiedi → mockCervello (0 token); la lettura dei PDF (ogni libro ha un testo suo); rete esterna bloccata."""
from playwright.sync_api import sync_playwright
from comune import attesa, attendi_async
from quiz_completa import *

MATERIE = [['B', 'pdf-bio', 'Biologia', 'membrana'], ['E', 'pdf-eco', 'Economics', 'demand'], ['D', 'pdf-dir', 'Diritto', 'contratto']]
# N piani con argomenti e uid uguali (U1, U2…) ma libro, materia e parole diverse; i PDF passano da creaPianoDaFileConId vera, con la sola lettura del file simulata
PIANI = """async ([mat, n, giorni]) => {
  await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined'); await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined'); await CodaQuiz.svuotaTutto(); localStorage.removeItem('_mockCervello');
  IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48)); const buono = mockCervello({ modello: 'mock-ok' }); window.__chiamate = 0; window.__lento = 0; window.__rotti = new Set(); window.__letti = []; window.__richieste = [];
  IA.chiedi = async (m, fase, o) => { __chiamate++; __richieste.push(m.map(x => x.content).join(' ')); if (window.__lento) await new Promise(z => setTimeout(z, __lento)); return buono(m, { ...(o || {}), fase }); };
  Drive.scaricaBlob = async id => { __letti.push(id); if (__rotti.has(id)) throw new Error('file non trovato'); return new Blob(['%PDF-' + id]); };
  const parola = Object.fromEntries(mat.map(m => [m[1], m[3]]));
  TestoPdf.con = async (b, f) => { const id = (await b.text()).slice(5); return f({ numPages: 40, id }); }; TestoPdf.pagina = async (d, i) => 'Pagina ' + i + ' del libro ' + parola[d.id] + '. La voce ' + parola[d.id] + i + ' spiega come funziona il caso numero ' + i + ' con un esempio chiaro e completo. Il passaggio ' + parola[d.id] + ' descrive cause, effetti e applicazioni pratiche.';
  const out = [];
  for (const [k, [cod, pdf, nome]] of mat.entries()) { const unita = Array.from({ length: n }, (_, i) => ({ uid: 'U' + (i + 1), titolo: nome + ' ' + (i + 1), pagine: [1 + i * 4, 4 + i * 4], fileId: pdf, nomeFile: nome + '.pdf', concettiChiave: ['a', 'b'], minutiBase: 30, densita: 3, applicazioni: 0, prerequisiti: [] }));
    const g = Array.from({ length: n }, (_, i) => ({ data: ymd(piuGiorni(oggi(), giorni[k] + i)), voci: [{ k: 'v' + k + '-' + i, t: unita[i].titolo, tipo: 'L', min: 30, uid: unita[i].uid, ora: '09:00' }] }));
    const id = 'ai-n121-' + cod; PianiAI.salvaPiano({ formato: 'pacchetto-studio', tipo: 'piano', id, titolo: nome, aggiornato: '', origine: 'ai_neuro', proprio: true, giorniTeoria: 1, statoAI: 'attivo', vincoliAI: { materiaCodice: nome, sorgentiDriveIds: [pdf], dataTarget: ymd(piuGiorni(oggi(), 60)), finestreSettimanali: [] }, unita, giorni: g }); out.push(id); }
  await Stato.scritto(); return out; }"""
APRI = "x => { document.querySelectorAll('.foglio-sfondo, .aiuto').forEach(e => e.remove()); CodaQuizUI.apri({ piani: x, intensita: '1' }); }"
LAVORI = "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l => ({ id: l.id, p: l.specifica.pianoId, u: l.specifica.microstep, mat: l.specifica.materia, arg: l.specifica.argomento, pag: [l.specifica.pagineDa, l.specifica.pagineA], file: l.specifica.fileId, sorg: l.sorgente.id, testo: (l.input.pagine[0] || {}).testo, stato: l.stato, n: (l.risultati || []).length, q: l.specifica.quantita, t: l.creatoIl, quiz: l.innestoId }))"
QUIZ2 = "() => ArchivioQuiz.quizTutti().filter(r => !r.deleted && /^ai-n121/.test(r.pianoId)).map(r => ({ id: r.id, p: r.pianoId, u: r.uid, mat: r.materia, tit: r.titolo, fonte: r.fonti.map(f => f.id).join(), n: r.domande.length, ids: r.domande.map(d => d.id) }))"
def tutti(ids, n): return [{'pianoId': p, 'unita': ['U%d' % (i + 1) for i in range(n)]} for p in ids]
def finita(g): attendi_async(g, "async () => { const l = await CodaQuiz.lista(CodaQuiz.accountAttuale()); return l.length && l.every(x => x.stato === 'completato'); }", None, 90000)

if __name__ == '__main__':
  with sync_playwright() as p:
    b = p.chromium.launch()
    # 1. due e tre piani con gli stessi U1, U2: ogni lavoro e ogni quiz col suo piano, libro, materia, pagine
    for k in (2, 3):
        M = MATERIE[:k]; g = pagina(b); ids = g.evaluate(PIANI, [M, 2, [0, 0, 0]]); di = {x: m for x, m in zip(ids, M)}
        g.evaluate(APRI, tutti(ids, 2)); g.wait_for_selector('[data-avanzamento]:not([hidden])'); finita(g); g.wait_for_function(FINE); L, Q = g.evaluate(LAVORI), g.evaluate(QUIZ2)
        ok(sorted((l['p'], l['u']) for l in L) == sorted((i, u) for i in ids for u in ('U1', 'U2')), '%d piani: un lavoro per argomento e per piano' % k, L)
        ok(all(l['mat'] == di[l['p']][2] and di[l['p']][3] in l['testo'] and l['sorg'] == di[l['p']][1] and l['arg'].startswith(di[l['p']][2] + ' ' + l['u'][1]) for l in L), '%d piani: materia, libro, testo e argomento del proprio piano' % k, L)
        ok(all(l['pag'] == ([1, 4] if l['u'] == 'U1' else [5, 8]) for l in L), 'pagine del proprio argomento')
        ok(len(Q) == 2 * k and len({q['id'] for q in Q}) == 2 * k and all(q['mat'] == di[q['p']][2] and q['tit'].startswith(di[q['p']][2] + ' ' + q['u'][1]) for q in Q), 'un quiz per argomento e per piano, con la sua materia', Q)
        tot = [d for q in Q for d in q['ids']]; ok(len(tot) == len(set(tot)) == sum(l['q'] for l in L), 'domande tutte diverse, tante quante chieste (%d)' % len(tot))
        an = g.get_attribute('[data-avanzamento] .anello', 'aria-label'); ok(an == '%d di %d domande pronte' % (len(tot), len(tot)), 'l’anello conta tutti i piani insieme', an); ok(not g.evaluate(FUORI), '360 px senza scorrimento laterale')
        n0 = g.evaluate("() => __chiamate"); g.evaluate(APRI, tutti(ids, 2)); g.wait_for_function(FINE); ok(g.evaluate("() => __chiamate") == n0 and len(g.evaluate(LAVORI)) == 2 * k, 'riaperta: nessuna richiesta e nessun lavoro in più'); foto(g, 'n121-%d' % k); g.context.close()
    # 2. ordine: per data, a turno; un piano con date più lontane non aspetta più di 10 argomenti
    g = pagina(b); ids = g.evaluate(PIANI, [MATERIE[:2], 6, [0, 0]]); g.evaluate("() => { __lento = 5000; }"); g.evaluate(APRI, tutti(ids, 6)); attendi_async(g, "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).length === 12"); L = sorted(g.evaluate(LAVORI), key=lambda l: l['t'])
    ok([(l['p'][-1], l['u']) for l in L] == [(x, 'U%d' % i) for i in range(1, 7) for x in 'BE'], 'in fila per data, un piano e poi l’altro', [(l['p'][-1], l['u']) for l in L]); g.context.close()
    # 3. il libro di un piano manca: gli altri finiscono, il messaggio dice quale piano, quale argomento e perché; rimesso il libro, si riprende da lì
    g = pagina(b); ids = g.evaluate(PIANI, [MATERIE, 2, [0, 0, 0]]); g.evaluate("() => { __rotti.add('pdf-eco'); }"); g.evaluate(APRI, tutti(ids, 2)); g.locator('[data-errore-piano]').wait_for(); finita(g); g.get_by_role('button', name='Genera le 2 mancanti').wait_for(); t = g.inner_text('[data-errore-piano]'); foto(g, 'n121-manca')
    ok(t == 'Il libro di Economics non si scarica. Il resto va avanti. File non trovato.' and g.locator('[data-errore-piano]').count() == 1, 'il messaggio dice quale libro e perché', t)
    ok(sorted({l['p'] for l in g.evaluate(LAVORI)}) == sorted([ids[0], ids[2]]) and all(l['n'] == l['q'] for l in g.evaluate(LAVORI)), 'gli altri due piani finiscono')
    n0 = g.evaluate("() => __chiamate"); g.evaluate("() => { __rotti.clear(); }"); g.get_by_role('button', name='Genera le 2 mancanti').click(); attendi_async(g, "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).length === 6"); finita(g); g.wait_for_function(FINE)
    ok(g.locator('[data-errore-piano]').count() == 0 and len(g.evaluate(QUIZ2)) == 6 and all(l['mat'] == 'Economics' for l in g.evaluate(LAVORI) if l['p'] == ids[1]), 'rimesso il libro: partono solo i suoi, e l’avviso se ne va'); g.context.close()
    # soglia 6 di D (01/01): tutti gli argomenti fermi si leggono, nessuno risulta pronto; stesso libro in due piani, due libri insieme, ripartenza
    RIGHE = "() => [...document.querySelectorAll('[data-avanzamento] .unita li')].map(x => [x.querySelector('.t')?.textContent, x.querySelector('.n')?.textContent])"
    for nome, mat, rotti, fermi in (('stesso libro in due piani', [MATERIE[0], ['E', 'pdf-uno', 'Economics', 'demand'], ['F', 'pdf-uno', 'Finanza', 'demand']], ['pdf-uno'], ('Economics', 'Finanza')), ('due libri mancanti insieme', MATERIE, ['pdf-eco', 'pdf-dir'], ('Economics', 'Diritto')), ('nessun libro arriva', MATERIE[:2], ['pdf-bio', 'pdf-eco'], ('Biologia', 'Economics'))):
        g = pagina(b); ids = g.evaluate(PIANI, [mat, 4, [0] * len(mat)]); g.evaluate("r => r.forEach(x => __rotti.add(x))", rotti); tutte = len(mat) * 4; buone = tutte - 8; g.evaluate(APRI, tutti(ids, 4)); g.locator('[data-errore-piano]').nth(1).wait_for()
        if buone: finita(g)
        g.get_by_role('button', name='Genera le 8 mancanti').wait_for(); r = g.evaluate(RIGHE); m = g.locator('[data-errore-piano]').all_inner_texts(); foto(g, 'n121-' + nome.replace(' ', '-'))
        ok(all([x + ' %d' % i, 'senza quiz'] in r for x in fermi for i in (1, 2, 3, 4)), nome + ': tutti e 8 gli argomenti fermi si leggono', r); ok(len(m) == 2 and all(any('Il libro di %s non si scarica' % x in y and 'File non trovato' in y for y in m) for x in fermi), nome + ': quale libro e perché', m)
        an = g.get_attribute('[data-avanzamento] .anello', 'aria-label'); pr, tt = map(int, re.findall(r'\d+', an)); ok(pr < tt and (pr > 0) == (buone > 0) and not g.evaluate(FUORI), nome + ': i fermi non contano fra i pronti (%s)' % an)
        n0 = {l['id'] for l in g.evaluate(LAVORI)}; g.evaluate("() => { __rotti.clear(); }"); g.get_by_role('button', name='Genera le 8 mancanti').click(); attendi_async(g, "async n => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).length === n", tutte); finita(g); g.wait_for_function(FINE)
        ok(len(n0) == buone and n0 <= {l['id'] for l in g.evaluate(LAVORI)} and len(g.evaluate(QUIZ2)) == tutte and g.locator('[data-errore-piano]').count() == 0, nome + ': tornato il libro, ripartono solo i fermi'); g.context.close()
    # è l'AI a rifiutare un argomento (stesso U2 in due piani): il motivo sta sul suo, gli altri finiscono
    g = pagina(b); ids = g.evaluate(PIANI, [MATERIE[:2], 2, [0, 0]]); g.evaluate("() => { const f = IA.chiedi; IA.chiedi = async (m, r, o) => { if (/demand5 /.test(m.map(x => x.content).join(' '))) throw new Error('Il modello ha rifiutato la richiesta.'); return f(m, r, o); }; }"); g.evaluate(APRI, tutti(ids, 2)); attendi_async(g, "async () => { const l = await CodaQuiz.lista(CodaQuiz.accountAttuale()); return l.length === 4 && l.filter(x => x.stato === 'completato').length === 3 && l.some(x => x.ultimoErrore); }"); g.wait_for_function("() => /Il modello ha rifiutato/.test(document.querySelector('[data-coda-aperta]').textContent)")
    c = g.evaluate("() => [...document.querySelectorAll('[data-coda-id]')].map(x => x.textContent)"); k = [x for x in c if 'ha rifiutato' in x]; r = g.evaluate(RIGHE); foto(g, 'n121-rifiuto')
    ok(len(k) == 1 and 'Economics · Economics 2' in k[0], 'rifiuto dell’AI: il motivo è sull’argomento giusto', c); ok(['Economics 2', 'in attesa'] in r and sum(x[1] == '6/6' for x in r) == 3, 'gli altri tre finiscono, il suo aspetta e riprova', r); g.context.close()
    # un argomento con qualche domanda fatta su un altro dispositivo e il libro che manca: resta da completare, non «pronto»
    g = pagina(b); ids = g.evaluate(PIANI, [MATERIE[:2], 1, [0, 0]]); g.evaluate("""async p => { __rotti.add('pdf-eco'); await ArchivioQuiz.pronto(); await Stato.salva({ id: 'qc-altrove', type: 'qcreato', updatedAt: 0, titolo: 'Economics 1', materia: 'Economics', creato: new Date().toISOString(), pianoId: p, uid: 'U1', codaId: 'cq-altrove', domande: [{ id: 'alt-1', sk: 'qc-altrove', t: 'fill', lv: 'Completamento', q: 'a', a: ['1'], show: '1', e: 'b' }] }, true); }""", ids[1])
    g.evaluate(APRI, tutti(ids, 1)); g.locator('[data-errore-piano]').wait_for(); finita(g); g.get_by_role('button', name='Genera le 1 mancanti').or_(g.get_by_role('button', name='Genera l’argomento mancante')).or_(g.get_by_role('button', name='Torna al piano')).first.wait_for(); r = dict(g.evaluate(RIGHE)); t = g.inner_text('[data-avanzamento] .msg'); foto(g, 'n121-meta')
    ok(re.fullmatch(r'1/[2-9]\d* · da completare', r['Economics 1']) and 'da completare' in t, 'a metà e senza libro: da completare, non pronto', [r, t]); g.evaluate("() => { __rotti.clear(); }"); g.locator('[data-avanzamento] button', has_text='mancant').click(); attendi_async(g, "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).length === 2"); finita(g); g.wait_for_function(FINE); ok(len(g.evaluate(LAVORI)) == 2, 'tornato il libro: si completa'); g.context.close()
    g = pagina(b); ids = g.evaluate(PIANI, [MATERIE[:2], 1, [0, 0]]); g.evaluate("() => { __rotti.add('pdf-eco'); __rotti.add('pdf-bio'); }"); g.evaluate(APRI, tutti(ids, 1)); g.locator('[data-errore-piano]').nth(1).wait_for(); t = g.inner_text('.foglio-sfondo')
    ok('Il libro di Biologia non si scarica' in t and 'va avanti' not in t and g.evaluate("() => __chiamate") == 0, 'nessun libro arriva: lo dice per tutti e due, senza promettere che il resto va avanti', t[:400]); g.context.close()
    # 4. «Completa» di due piani insieme: U1 pronto in uno e non nell'altro
    g = pagina(b); ids = g.evaluate(PIANI, [MATERIE[:2], 1, [0, 0]]); g.evaluate(APRI, tutti(ids[:1], 1)); finita(g); g.wait_for_function(FINE); q0 = g.evaluate(QUIZ2); g.evaluate("() => { __richieste.length = 0; }"); g.evaluate(APRI, tutti(ids, 1)); attendi_async(g, "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).length === 2"); finita(g); g.wait_for_function(FINE); q1 = g.evaluate(QUIZ2)
    ok(len(q0) == 1 and q0[0] in q1 and len(q1) == 2 and q1[0]['n'] == q1[1]['n'], 'U1 già pronto in un piano non conta come pronto nell’altro', [q0, q1]); ok(all('membrana' not in r for r in g.evaluate("() => __richieste")), 'nessuna richiesta porta il testo dell’altro libro')
    # 4b. foglio chiuso mentre si legge il secondo libro: i lavori nascono lo stesso e la coda li finisce in sottofondo
    g = pagina(b); ids = g.evaluate(PIANI, [MATERIE[:2], 1, [0, 0]]); g.evaluate("() => { const f = Drive.scaricaBlob; Drive.scaricaBlob = async id => { if (id === 'pdf-eco') await new Promise(z => { window.__via = z; }); return f(id); }; }"); g.evaluate(APRI, tutti(ids, 1)); g.wait_for_function("() => !!window.__via")
    g.evaluate("() => document.querySelectorAll('.foglio-sfondo').forEach(x => x.querySelector('.foglio-testa button, header button')?.click())"); g.wait_for_function("() => !document.querySelector('[data-coda-aperta]')"); g.evaluate("() => __via()"); attendi_async(g, "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).length === 2"); finita(g)
    attesa(lambda: g.wait_for_function("() => ArchivioQuiz.quizTutti().filter(r => /^ai-n121/.test(r.pianoId) && r.domande.length).length === 2")); Q = g.evaluate(QUIZ2); ok(sorted(q['p'] for q in Q) == sorted(ids), 'foglio chiuso durante la lettura: tutti e due i piani finiscono in sottofondo', Q); g.context.close()
    # 5. piano eliminato: parte solo quello che c'è; eliminati tutti, si apre la coda senza far partire niente
    g.context.close(); g = pagina(b); ids = g.evaluate(PIANI, [MATERIE[:2], 1, [0, 0]]); g.evaluate("async id => { await Stato.salva({ ...Stato.rec.get('pk-' + id), deleted: true }); }", ids[0]); g.evaluate(APRI, tutti(ids, 1)); finita(g); g.wait_for_function(FINE)
    ok([l['p'] for l in g.evaluate(LAVORI)] == [ids[1]], 'piano eliminato: lavora solo l’altro'); n0 = g.evaluate("() => __chiamate"); g.evaluate("async id => { await Stato.salva({ ...Stato.rec.get('pk-' + id), deleted: true }); }", ids[1]); g.evaluate(APRI, tutti(ids, 1)); g.get_by_role('button', name='Genera nella coda').wait_for()
    ok(g.evaluate("() => __chiamate") == n0 and len(g.evaluate(LAVORI)) == 1, 'eliminati tutti: si apre la coda e non parte niente')
    g.context.close(); b.close()
  print('TUTTO OK · N121 coda_piani' if not err else 'FALLITI %d: %s' % (len(err), err)); raise SystemExit(1 if err else 0)
