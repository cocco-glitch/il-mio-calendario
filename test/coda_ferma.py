"""N124 (01/01): «Ferma» ferma la coda, non solo il piano aperto, e niente riparte finché non lo chiede l'utente.
Prima: con lavori di un'altra materia in coda lo schermo diceva «In pausa» e le chiamate continuavano (5 dopo il tocco, 18 dopo altri 5 secondi).
Servizi simulati: IA.chiedi → mockCervello (0 token); rete esterna bloccata."""
from playwright.sync_api import sync_playwright
from comune import attesa, attendi_async
from quiz_completa import BASE, CREA, pagina, giornata, ok, err

# Fisica: stessi codici degli argomenti di Biologia; U1 in coda, U2 messo in pausa dall'utente; più un lavoro senza piano
ALTRI = """async a => { const acc = CodaQuiz.accountAttuale(), p = structuredClone(Studio.pkPiani().find(x => x.id === a)); p.id = 'ai-fisica'; p.titolo = 'Fisica'; p.vincoliAI.materiaCodice = 'F'; for (const g of p.giorni) for (const v of g.voci) v.k = v.k.split(a).join(p.id); PianiAI.salvaPiano(p);
  const T = 'La forza è uguale alla massa per l’accelerazione.\\n\\nIl lavoro è la forza per lo spostamento.', q = PianificazioneQuiz.calcola({ modalita: 'auto', intensita: 2, microstep: PianificazioneQuiz.daPianoAI(p).map(u => u.micro) });
  const L = await CodaQuizRunner.creaPianoDaTesto(acc, T, { quantita: 1, materia: 'Fisica', argomento: 'x', step: '1', pianoId: p.id }, q); await CodaQuiz.pausa(acc, L.find(l => l.specifica.microstep === 'U2').id);
  await CodaQuizRunner.creaDaTesto(acc, T, { quantita: 5, materia: 'Storia', argomento: 'Libero', step: '1', microstep: '1.1' }); }"""
STATI = "async () => Object.fromEntries((await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l => [(l.specifica.pianoId === 'ai-fisica' ? 'F' : l.specifica.pianoId ? 'B' : 'L') + l.specifica.microstep, l.stato]))"
DOM = "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).reduce((s, l) => s + (l.risultati || []).length, 0)"
CH, MSG = '() => __chiamate', '[data-avanzamento] .msg'
def fermo(g, ms=3000):
    """Chiamate nuove entro `ms` (0 = nessuna): si aspetta la prossima, che non deve arrivare."""
    c = g.evaluate(CH); attesa(lambda: g.wait_for_function('c => __chiamate > c', arg=c, timeout=ms)); return g.evaluate(CH) - c

if __name__ == '__main__':
  with sync_playwright() as p:
    b = p.chromium.launch(); g = pagina(b); A = g.evaluate(CREA, [2, 0, None]); g.evaluate(ALTRI, A['id']); g.evaluate('() => { __lento = 400; }'); giornata(g, A['id'])
    g.evaluate("() => { document.querySelectorAll('input[data-uid]').forEach(x => { x.checked = true; }); document.querySelector('.gg-cosa select').dispatchEvent(new Event('change')); }"); g.locator('.gg-va .btn').click()
    g.wait_for_function('() => __chiamate > 0'); g.get_by_role('button', name='Ferma', exact=True).click()
    attesa(lambda: g.wait_for_selector('text=Finisco le domande iniziate', timeout=3000)); x = g.evaluate("() => [[...document.querySelectorAll('[data-avanzamento] .msg')].map(x => x.textContent).join(), [...CodaQuiz.inVolo].length]")
    ok('In pausa' not in x[0] and x[1] > 0, 'con una chiamata in volo non dice ancora «In pausa»', x)
    ok(attesa(lambda: g.wait_for_function("() => /^In pausa/.test(document.querySelector('[data-avanzamento] .msg').textContent)", timeout=15000)) and g.evaluate('() => CodaQuiz.inVolo.size') == 0, 'finito il gruppo dice «In pausa»', g.inner_text(MSG))
    n = g.evaluate(DOM); s = g.evaluate(STATI); ok(n > 0 and set(s.values()) == {'in_pausa'}, 'il gruppo iniziato è salvato (%d domande), ogni piano e il lavoro senza piano sono fermi' % n, s); ok(fermo(g) == 0, '3 secondi dopo: 0 chiamate, di nessun piano')
    g.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))"); g.evaluate("() => document.querySelectorAll('.foglio-sfondo').forEach(x => x.remove())"); g.evaluate('() => CreaQuiz.proseguiPiani()'); ok(fermo(g, 1500) == 0 and g.evaluate(DOM) == n, 'foglio chiuso e ritorno sull’app: 0 chiamate')
    # app chiusa e riaperta
    c = g.context; g.evaluate('() => Stato.scritto()'); g.close(); g = c.new_page(); g.set_default_timeout(20000); g.on('pageerror', lambda e: ok(False, 'errore di pagina', str(e))); g.goto(BASE + 'index.html'); g.wait_for_function("() => typeof Stato !== 'undefined' && !!document.querySelector('.tabbar')")
    g.evaluate("""async () => { await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined'); IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48)); const m = mockCervello({ modello: 'mock-ok' }); window.__chiamate = 0; IA.chiedi = async (x, f, o) => { __chiamate++; return m(x, { ...(o || {}), fase: f }); };
      const v = CodaQuiz.prossimo; window.__ordine = []; CodaQuiz.prossimo = async (...a) => { const l = await v(...a); if (l && !__ordine.includes(l.id)) __ordine.push(l.id); return l; }; await CreaQuiz.proseguiPiani(); }""")
    ok(fermo(g, 1500) == 0 and g.evaluate(DOM) == n, 'app riaperta: 0 chiamate')
    atteso = g.evaluate("async () => { const L = (await CodaQuiz.lista(CodaQuiz.accountAttuale())).filter(l => l.fermato).map(l => ({ ...l, stato: 'in_coda' })); return CodaQuiz.inOrdine(L).map(l => l.id); }")
    g.evaluate("pid => CodaQuizUI.apri({ pianoId: pid, unita: ['U1', 'U2'], riapri: true })", A['id']); g.get_by_role('button', name='Riprendi', exact=True).first.wait_for(); ok(fermo(g, 1000) == 0, 'foglio riaperto: 0 chiamate, c’è «Riprendi»')
    g.locator('[data-avanzamento]').get_by_role('button', name='Riprendi', exact=True).click()
    ok(attesa(lambda: attendi_async(g, "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).every(l => l.stato === 'completato' || l.specifica.pianoId === 'ai-fisica' && l.specifica.microstep === 'U2')", timeout=60000)), '«Riprendi» fa finire tutti i lavori fermati', g.evaluate(STATI))
    ok(g.evaluate(STATI).get('FU2') == 'in_pausa', 'chi era già in pausa resta com’era', g.evaluate(STATI)); ok(g.evaluate('() => __ordine') == atteso, 'nell’ordine di prima', [g.evaluate('() => __ordine'), atteso])
    doppie = g.evaluate("async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).filter(l => new Set(l.risultati.map(q => q.domanda)).size !== l.risultati.length || l.stato === 'completato' && l.risultati.length !== l.specifica.quantita).length"); ok(doppie == 0, 'nessuna domanda doppia, quantità giuste', doppie)
    # «Il prossimo» che l'app può mostrare è quello che parte davvero: 200 code a caso
    ok(g.evaluate("""async () => { const a = 'prova@x', d = await new Promise((k, n) => { const q = indexedDB.open(CodaQuiz.NOME_DB); q.onsuccess = () => k(q.result); q.onerror = n; }), caso = (...x) => x[Math.floor(Math.random() * x.length)]; let giusti = 0;
      for (let i = 0; i < 200; i++) { const ora = 1e6, L = Array.from({ length: 6 }, (_, k) => ({ ...CodaQuiz.nuovo(a, { tipo: 'testo', id: 't' + k, versione: 'v' }, { quantita: 5, k }, caso(1, 2, 3)), stato: caso('in_coda', 'in_coda', 'in_pausa', 'completato'), prioritaIl: caso(undefined, null, 5, 9), prossimoTentativoIl: caso(null, 5, 2e6) }));
        await new Promise(k => { const t = d.transaction('lavori', 'readwrite'), s = t.objectStore('lavori'); for (const l of L) s.put(l); t.oncomplete = k; }); await CodaQuiz.acquisisciLease(a, 'io', ora);
        if ((await CodaQuiz.prossimo(a, 'io', ora))?.id === CodaQuiz.inOrdine(L, ora)[0]?.id) giusti++; } d.close(); return giusti; }""") == 200, '«inOrdine» dice il lavoro che parte davvero, 200 code su 200')
    g.context.close(); b.close()
  print('ERRORI: %d' % len(err) if err else 'TUTTO OK · N124 coda_ferma'); raise SystemExit(bool(err))
