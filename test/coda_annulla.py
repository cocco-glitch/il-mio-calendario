"""N123 (01/01): «Pausa» e «Annulla» nella coda non buttano domande già pagate.
Prima: «Annulla» toglieva dallo studio le domande pronte del lavoro (6 su 6, anche dopo un riavvio); «Pausa» o «Annulla» mentre l'AI rispondeva buttavano il gruppo in volo.
Servizi simulati: IA.chiedi → mockCervello (0 token); rete esterna bloccata."""
from playwright.sync_api import sync_playwright
from comune import attesa
from quiz_completa import BASE, CREA, pagina, ok, err

if __name__ == '__main__':
  with sync_playwright() as p:
    b = p.chromium.launch()
    STATI = "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l => [l.stato, (l.risultati || []).length])"
    PRONTE = "async pid => [ArchivioQuiz.quizTutti().filter(q => q.pianoId === pid && !q.deleted).map(q => q.domande.length), (await CodaQuiz.coperti(CodaQuiz.accountAttuale(), pid)).get('U1')?.pronte || 0]"
    LAVORO = """async ([pid, avanza]) => { const L = PianificazioneQuiz.daPianoAI(Studio.pkPiani().find(x => x.id === pid)), q = PianificazioneQuiz.calcola({ modalita: 'auto', intensita: 2, microstep: L.map(u => u.micro) });
      const t = 'La membrana cellulare contiene un doppio strato di fosfolipidi con proteine di trasporto selettivo. Il trasporto attivo usa ATP per spostare ioni contro gradiente.';
      await CodaQuizRunner.creaPianoDaTesto(CodaQuiz.accountAttuale(), t, { quantita: 1, materia: 'Biologia', argomento: 'x', step: '1', microstep: 'U1', pianoId: pid }, q); if (avanza) await CodaQuizRunner.avanza(CodaQuiz.accountAttuale()); }"""
    def coda(g, pid): g.evaluate("pid => { document.querySelectorAll('.foglio-sfondo').forEach(x => x.remove()); CodaQuizUI.apri({ pianoId: pid }); }", pid); g.wait_for_selector('[data-coda-id]')
    def tocca(g, t): g.locator('[data-coda-id]').get_by_role('button', name=t, exact=True).first.click()
    def riapri(g):
        c = g.context; g.evaluate("() => Stato.scritto()"); g.close(); g = c.new_page(); g.set_default_timeout(20000); g.goto(BASE + 'index.html'); g.wait_for_function("() => typeof Stato !== 'undefined' && !!document.querySelector('.tabbar')")
        g.evaluate("""async () => { await caricaStrumentiQuiz(); window.__chiamate = 0; IA.chiedi = async () => { __chiamate++; throw new Error('nessuna chiamata qui'); }; await CodaQuizQualita.ferme(await CodaQuiz.lista(CodaQuiz.accountAttuale())); }"""); return g
    for tasto, volo, atteso in (('Annulla', False, ['annullato', 6]), ('Pausa', True, ['in_pausa', 12]), ('Annulla', True, ['annullato', 12])):
        nome = '«%s» %s: ' % (tasto, 'mentre genera' if volo else 'a coda ferma'); g = pagina(b); r = g.evaluate(CREA, [1, 0, None]); pid = r['id']; g.evaluate(LAVORO, [pid, True]); c0 = g.evaluate('() => __chiamate')
        ok(g.evaluate(STATI) == [['in_coda', 6]], nome + 'premessa, 6 domande pronte solo nella coda')
        if volo: g.evaluate("() => { __lento = 500; window.__fine = CodaQuizRunner.avanza(CodaQuiz.accountAttuale()); }"); g.wait_for_function("n => __chiamate > n", arg=c0)
        coda(g, pid); tocca(g, tasto)
        if volo: g.evaluate("() => window.__fine")
        ok(attesa(lambda: g.wait_for_function("n => ArchivioQuiz.quizTutti().some(q => q.domande.length === n)", arg=atteso[1], timeout=8000)) and g.evaluate(STATI) == [atteso] and g.evaluate(PRONTE, pid) == [[atteso[1]], atteso[1]], nome + 'le domande pagate restano nel quiz, il lavoro è fermo', [g.evaluate(STATI), g.evaluate(PRONTE, pid)])
        g = riapri(g); ok(g.evaluate(PRONTE, pid) == [[atteso[1]], atteso[1]] and g.evaluate('() => __chiamate') == 0, nome + 'dopo un riavvio è uguale, senza chiamate', g.evaluate(PRONTE, pid))
        if tasto == 'Annulla' and not volo:   # tolto dalla coda le domande restano; rifatto dal piano si aggiungono solo le mancanti
            coda(g, pid); tocca(g, 'Elimina'); g.wait_for_function("() => !document.querySelector('[data-coda-id]')"); ok(g.evaluate(PRONTE, pid) == [[6], 6], nome + '«Elimina» toglie il lavoro, non le domande')
            g.evaluate(LAVORO, [pid, False]); x = g.evaluate("async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l => [l.stato, l.specifica.quantita, !!l.specifica.quizId])"); ok(x == [['in_coda', r['tot'] - 6, True]], nome + 'rifatto: solo le mancanti, nello stesso quiz', x)
        g.context.close()
    # Pausa e subito Riprendi mentre il gruppo è in volo
    g = pagina(b); r = g.evaluate(CREA, [1, 0, None]); g.evaluate(LAVORO, [r['id'], True]); c0 = g.evaluate('() => __chiamate')
    g.evaluate("() => { __lento = 500; window.__fine = CodaQuizRunner.avanza(CodaQuiz.accountAttuale()); }"); g.wait_for_function("n => __chiamate > n", arg=c0)
    g.evaluate("async () => { const a = CodaQuiz.accountAttuale(), [l] = await CodaQuiz.lista(a); await CodaQuiz.pausa(a, l.id); await CodaQuiz.riprendi(a, l.id); await window.__fine; }"); ok(g.evaluate(STATI) == [['in_coda', 12]], '«Pausa» e subito «Riprendi»: il gruppo in volo si salva', g.evaluate(STATI)); g.context.close()
    # lavori annullati prima di questa cura: le domande tornano, ma non accanto a un quiz già rifatto
    for rifatto in (False, True):
        g = pagina(b); r = g.evaluate(CREA, [1, 0, None]); pid = r['id']; g.evaluate(LAVORO, [pid, True]); g.evaluate("async () => { const a = CodaQuiz.accountAttuale(), [l] = await CodaQuiz.lista(a); await CodaQuiz.annulla(a, l.id); }")
        if rifatto: g.evaluate("async pid => { await ArchivioQuiz.pronto(); const q = ImportaQuiz.domanda({ id: 'z1', domanda: 'Quale molecola fornisce energia alla pompa sodio potassio?', opzioni: ['ATP', 'DNA', 'RNA', 'Acqua'], esatta: 0, spiegazione: 'ATP', fonte: 'Libro' }, 'qc-coda-altro', '1'); await ArchivioQuiz.salvaQuiz({ id: 'qc-coda-altro', type: 'qcreato', updatedAt: 0, titolo: 'x', argomento: 'x', materia: 'Biologia', cosa: 'coda del piano', pianoId: pid, uid: 'U1', codaId: 'altro', fonti: [], domande: [q], creato: new Date().toISOString(), modelli: [], scartate: 0 }); }", pid)
        g = riapri(g); ok(g.evaluate(PRONTE, pid)[0] == ([1] if rifatto else [6]), 'annullato prima della cura, ' + ('e poi rifatto: il quiz nuovo non si tocca' if rifatto else 'le 6 domande tornano nel quiz'), g.evaluate(PRONTE, pid)); g.context.close()
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK · N123 coda_annulla'); raise SystemExit(bool(err))
