// ============================================================
// 07-codaquizui.ts - P0-C: generazione, qualita, correzione chirurgica e innesto.
// ============================================================

const CodaQuizUI = (() => {
  const etichettaStato: Record<StatoLavoroQuiz, string> = { in_coda: 'In coda', in_esecuzione: 'In esecuzione', in_pausa: 'In pausa', completato: 'Completato', annullato: 'Annullato' };
  const dataOra = (n: number | null) => n ? new Date(n).toLocaleString('it-IT', { hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit' }) : '';
  function scarica(l: LavoroQuiz): void {
    const a = document.createElement('a'), blob = new Blob([JSON.stringify({ formato: 'quiz-v2', quiz: l.risultati || [] }, null, 2)], { type: 'application/json' });
    a.href = URL.createObjectURL(blob); a.download = 'quiz-generato-' + l.id + '.json'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }
  function apri(o: { pianoId?: string } = {}): void {
    const account = CodaQuiz.accountAttuale(), materia = h('input', { type: 'text', placeholder: 'Materia', 'aria-label': 'Materia del quiz' }) as HTMLInputElement;
    const argomento = h('input', { type: 'text', placeholder: 'Argomento', 'aria-label': 'Argomento del quiz' }) as HTMLInputElement;
    const step = h('input', { type: 'text', placeholder: 'Step (es. 3.3)', 'aria-label': 'Step di destinazione del quiz' }) as HTMLInputElement;
    const microstep = h('input', { type: 'text', placeholder: 'Microstep, anche più di uno (es. 3.3.1, 3.3.2)', 'aria-label': 'Microstep di destinazione del quiz' }) as HTMLInputElement;
    const quantita = h('input', { type: 'number', min: '1', max: '200', value: '30', inputmode: 'numeric', 'aria-label': 'Numero di domande' }) as HTMLInputElement;
    const modalita = h('select', { 'aria-label': 'Modalità quantità quiz' }, h('option', { value: 'auto' }, 'Automatica'), h('option', { value: 'manuale' }, 'Totale manuale')) as HTMLSelectElement;
    const intensita = h('select', { 'aria-label': 'Intensità quantità quiz' }, h('option', { value: '1' }, 'Leggera'), h('option', { value: '2' }, 'Normale'), h('option', { value: '3' }, 'Intensa')) as HTMLSelectElement;
    intensita.value = '2';
    const proposta = h('div.centro-nota', { role: 'status', 'aria-live': 'polite', 'data-piano-quantita': '' }, 'Indica uno o più microstep e calcola la proposta.') as HTMLElement;
    const testo = h('textarea', { rows: '8', placeholder: 'Incolla appunti o testo del libro…', 'aria-label': 'Testo da cui generare il quiz' }) as HTMLTextAreaElement;
    const pdf = h('input', { type: 'file', accept: 'application/pdf,.pdf', multiple: true, 'aria-label': 'Uno o più PDF testuali da cui generare il quiz' }) as HTMLInputElement;
    const stato = h('p.piccolo', { role: 'status', 'aria-live': 'polite' }, 'La coda riprende quando riapri l’app. Non lavora a browser o dispositivo chiusi.');
    const elenco = h('div'), quote = QuoteUI.pannello(); let occupato = false, ripresa = 0;
    // 04/12: una riga sola sullo stato dell'AI; provider, chiavi e quote restano in «Dettagli tecnici» in fondo
    const aiRiga = h('p.piccolo', { 'data-ai-riga': '' });
    const statoAI = () => { const ps = Object.values(IA.snapshotQuote().provider) as any[];
      const pronti = ps.some(x => ['configurato', 'disponibile', 'guardia_85'].includes(x.stato)), quando = ps.map(x => x.ripristinoIl).filter(Boolean);
      const riga = IA.rigaDiagnostica();   // E1: «Gemini 4 · Groq 3 · 1 errore → ripresa su Cohere»
      const s = IA.sli();   // E3: allarme se la qualità scende sotto l'obiettivo (SLO 90%)
      aiRiga.textContent = pronti ? (s.sottoSlo ? '🟡 AI pronta, qualità sotto l’obiettivo del ' + Math.round(100 * IA.SLO_QUALITA) + '%: i fornitori che sbagliano di più passano in riserva' : '🟢 AI pronta') + (riga ? ' · ' + riga : '') : quando.length ? '⏸️ AI in pausa fino alle ' + dataOra(Math.min(...quando)) + ': la coda riprende da sola' : '⚪ Nessuna chiave AI: aggiungila nelle impostazioni dell’AI'; };
    statoAI();
    const ascoltaAI = () => { if (aiRiga.isConnected) statoAI(); else if (!occupato) window.removeEventListener('imc-ai-diagnostica', ascoltaAI); };
    window.addEventListener('imc-ai-diagnostica', ascoltaAI);
    let chiudiFoglio = () => { /* assegnata dopo la costruzione del foglio */ };
    let pianoQuantita: PianoQuantitaQuiz | null = null;
    const idsMicrostep = () => [...new Set(microstep.value.split(/[\s,;]+/).map(x => x.trim()).filter(Boolean))];
    // A1: le unità di un piano AI diventano i microstep, con pagine, concetti, densità, livelli e minuti del calendario
    const pianiAI = (): PkPianoAI[] => Studio.pkPiani().filter(p => (p as PkPiano).origine === 'ai_neuro') as unknown as PkPianoAI[];
    let unitaPiano = new Map<string, UnitaPianoCoda>(), pianoScelto: PkPianoAI | null = null;
    const sceltaPiano = h('select', { 'aria-label': 'Piano AI da cui prendere i microstep' }, h('option', { value: '' }, 'Microstep scritti a mano'),
      ...pianiAI().map(p => h('option', { value: p.id }, p.titolo))) as HTMLSelectElement;
    // 03/12 (allineamento T5): la fonte è un libro della Biblioteca; step e microstep arrivano dal piano, a mano solo senza piano
    const libri = Stato.tutti<LibroRec>('libro').filter(l => !l.deleted && (l.pdf || []).length).sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0));
    const nessunLibro = h('option', { value: '' }, 'Nessun libro: testo o PDF qui sotto') as HTMLOptionElement;
    const libro = h('select', { 'aria-label': 'Libro della Biblioteca da cui generare il quiz' }, nessunLibro, ...libri.map(l => h('option', { value: l.id }, l.nome))) as HTMLSelectElement;
    libro.hidden = !libri.length;   // regola ≤ 7 impostazioni: il libro solo se c'è da scegliere, testo e PDF piegati quando c'è
    const senza = h('details.cq-senza', { open: !libri.length }, h('summary', null, 'Senza libro: incolla il testo o scegli un PDF'), testo, pdf) as HTMLDetailsElement;
    libro.addEventListener('change', () => { if (!libro.value && !pianoScelto) senza.open = true; });
    const aMano = h('div.chips', null, step, microstep), dalPiano = h('p.piccolo.tenue', { hidden: true }, 'Step e microstep vengono dal piano: scegli le unità qui sopra.');
    const elencoUnita = h('div.coda-unita', { 'data-unita-piano': '' }) as HTMLElement;
    const LIMITE_UNITA = 8;
    function sincronizzaUnita(): void {
      const scelte = Array.from(elencoUnita.querySelectorAll<HTMLInputElement>('input[type=checkbox]:checked')).map(c => c.value);
      microstep.value = scelte.join(', '); calcolaProposta();
    }
    function mostraPiano(id: string): void {
      pianoScelto = pianiAI().find(p => p.id === id) || null; elencoUnita.textContent = ''; unitaPiano = new Map();
      aMano.hidden = !!pianoScelto; dalPiano.hidden = !pianoScelto; nessunLibro.textContent = pianoScelto ? 'Le fonti del piano' : 'Nessun libro: testo o PDF qui sotto';
      if (!pianoScelto) { microstep.value = ''; calcolaProposta(); return; }
      const fontiPiano = new Set(pianoScelto.vincoliAI.sorgentiDriveIds || []), suo = libri.find(l => l.pdf.some(x => x.id && fontiPiano.has(x.id)));
      libro.value = suo ? suo.id : '';
      const lista = PianificazioneQuiz.daPianoAI(pianoScelto, (v, g) => Studio.dataVoce(v, g, pianoScelto!.id));
      unitaPiano = new Map(lista.map(x => [x.micro.id, x]));
      if (!materia.value) materia.value = nomeMateria(pianoScelto.vincoliAI.materiaCodice) || pianoScelto.vincoliAI.materiaCodice;
      // preselezione: le prossime unità in calendario da oggi (≤ 8), così i quiz arrivano prima delle sessioni che li usano
      const oggi = ymd(new Date()), prossime = lista.filter(x => !x.primaData || x.primaData >= oggi).slice(0, LIMITE_UNITA).map(x => x.micro.id);
      const pre = new Set(prossime.length ? prossime : lista.slice(0, LIMITE_UNITA).map(x => x.micro.id));
      const data = (d: string) => d ? d.slice(8, 10) + '/' + d.slice(5, 7) : 'non in calendario';
      elencoUnita.append(h('p.piccolo.tenue', null, lista.length + ' unità nel piano, in ordine di calendario. Ogni unità diventa un lavoro che usa solo le sue pagine.'),
        h('div.chips', null,
          h('button.chip', { type: 'button', onclick: () => { elencoUnita.querySelectorAll<HTMLInputElement>('input[type=checkbox]').forEach(c => { c.checked = true; }); sincronizzaUnita(); } }, 'Tutte'),
          h('button.chip', { type: 'button', onclick: () => { elencoUnita.querySelectorAll<HTMLInputElement>('input[type=checkbox]').forEach(c => { c.checked = false; }); sincronizzaUnita(); } }, 'Nessuna')),
        h('div', { style: 'max-height:14em;overflow:auto' }, ...lista.map(x => h('label.piccolo', { style: 'display:block' },
          h('input', { type: 'checkbox', value: x.micro.id, checked: pre.has(x.micro.id), onchange: sincronizzaUnita }),
          ' ' + x.titolo + (x.micro.pagine0 ? ' · ' + pagTesto(x.micro.pagine0[0], x.micro.pagine0[1]) : '') + ' · ' + data(x.primaData)))));
      sincronizzaUnita();
    }
    sceltaPiano.addEventListener('change', () => mostraPiano(sceltaPiano.value));
    function calcolaProposta(): PianoQuantitaQuiz | null {
      const ids = idsMicrostep();
      if (!ids.length) { pianoQuantita = null; proposta.textContent = 'Indica uno o più microstep per calcolare la copertura.'; return null; }
      pianoQuantita = PianificazioneQuiz.calcola({ modalita: modalita.value === 'manuale' ? 'manuale' : 'auto', totaleManuale: Number(quantita.value), massimoTotale: 200,
        intensita: Number(intensita.value) as 1 | 2 | 3, microstep: ids.map(id => unitaPiano.get(id)?.micro || { id }) });
      const nome = (id: string) => unitaPiano.get(id)?.titolo || id;
      proposta.textContent = 'Proposta: ' + pianoQuantita.totale + ' domande totali · ' + pianoQuantita.perMicrostep.map(x => nome(x.id) + ': ' + x.quantita).join(' · ') +
        (pianoQuantita.avvisi.length ? ' · ' + pianoQuantita.avvisi.join(' ') : '');
      return pianoQuantita;
    }
    const calcolaBtn = h('button.chip', { type: 'button', 'aria-label': 'Calcola proposta quantità', onclick: calcolaProposta }, 'Calcola proposta') as HTMLButtonElement;
    const opzioni = (): SpecificaGenerazioneQuiz => ({ quantita: Number(quantita.value), materia: materia.value, argomento: argomento.value, step: step.value, microstep: idsMicrostep()[0] || microstep.value, ...(pianoScelto ? { pianoId: pianoScelto.id } : {}) });

    // B4: domande del cervello bocciate dal revisore cieco, come la coda di Crea quiz: un pulsante per tutte, dopo 3 giri a mano
    const sospesa = (r: RevisioneDomandaQuiz) => r.domanda.motore === 'cervello' && !r.domanda.daVerificare;
    const GIRI = 3;
    function codaRivedere(l: LavoroQuiz): HTMLElement | null {
      const coda = (l.revisioni || []).filter(sospesa);
      if (!coda.length) return null;
      const giri = l.rigenerazioni || 0, sk = 'coda-' + l.id, step = String(l.specifica.step || sk);
      const fatto = (p: Promise<LavoroQuiz>, msg: string) => p.then(async x => { await CodaQuizQualita.innestaUnita(x); stato.textContent = msg; await disegna(); }, e => { stato.textContent = String(e instanceof Error ? e.message : e); });
      const aMano = (d: DomB): DomAI => ({ id: 'mano-' + l.id.slice(-8) + '-' + Date.now().toString(36), motore: 'cervello', manuale: true, tipo: d.t === 'fill' ? 'completamento' : 'mcq', livello: d.lv,
        domanda: d.q, opzioni: d.o, esatta: d.o ? 0 : undefined, risposte: d.a, show: d.show, passi: Array.isArray(d.e) ? d.e : [d.e], spiegazione: Array.isArray(d.e) ? d.e.join('\n') : d.e,
        spiegazioneDistrattori: d.ew, citazioni: d.cit, fonte: d.r, sottoStep: l.specifica.microstep });
      if (giri >= GIRI && (!navigator.webdriver || (window as any).__aiutiAuto)) setTimeout(() => conAiuti(() => Aiuti.uno('codarivedere'), true), 600);
      return h('div.gruppo', { 'data-coda-rivedere': '' },
        h('p.piccolo', null, h('b', null, (l.risultati || []).length + '/' + (Number(l.specifica.quantita) || 0) + ' pronte · ' + coda.length + ' in coda'), giri ? ' · giro ' + giri + '/' + GIRI : ''),
        h('details', null, h('summary.piccolo', null, 'Perché sono in coda'), ...coda.map(r => h('p.piccolo', null, String(r.domanda.domanda || r.id).slice(0, 140) + ' — ' + r.motivi.join(' · ')))),
        giri < GIRI ? h('button.btn', { type: 'button', onclick: () => fatto(CodaQuiz.rigeneraCoda(account, l.id).then(x => { void esegui(x); return x; }), 'Rigenero le ' + coda.length + ' domande in coda…') }, 'Rigenera tutte (' + coda.length + ')')
          : h('div', null,
            // 05/12 (regola ≤ 5 azioni): un tocco per tutte, le singole «Scrivila tu / Elimina» piegate
            h('button.btn', { type: 'button', onclick: async () => { if (await chiedi('Eliminare le ' + coda.length + ' domande in coda?', [{ testo: 'Elimina tutte', valore: 's', pericolo: true }], 'Restano in archivio; il quiz tiene le ' + (l.risultati || []).length + ' pronte.') !== 's') return;
              let x = l; for (const r of coda) x = await CodaQuiz.chiudiSospesa(account, l.id, r.id); void fatto(Promise.resolve(x), 'Domande in coda eliminate (restano in archivio).'); } }, 'Elimina tutte (' + coda.length + ')'),
            h('details.coda-scritte', null, h('summary.piccolo', null, 'Una per una: scrivila tu o eliminala'), ...coda.map(r => h('div.gruppo', null, h('p.piccolo', null, String(r.domanda.domanda || r.id)), h('p.piccolo.tenue', null, 'Dopo ' + GIRI + ' giri: ' + r.motivi.join(' · ')),
            h('div.chips', null,
              h('button.chip', { type: 'button', onclick: () => { const d = ImportaDrive.domanda(r.domanda as QuizDrive, sk, step); if (!d) { stato.textContent = 'Domanda non leggibile: eliminala.'; return; }
                Editor.apri(d, sk, nuova => { if (nuova) void fatto(CodaQuiz.chiudiSospesa(account, l.id, r.id, aMano(nuova)), 'Domanda scritta a mano: ora è tra le pronte.'); }, true); } }, 'Scrivila tu'),
              h('button.chip', { type: 'button', onclick: () => fatto(CodaQuiz.chiudiSospesa(account, l.id, r.id), 'Domanda eliminata dalla coda (resta in archivio).') }, 'Elimina')))))));
    }

    function dettagliQualita(l: LavoroQuiz): HTMLElement | null {
      const q = l.rapportoQualita, revisioni = (l.revisioni || []).filter(r => !sospesa(r));
      if (!q && !revisioni.length) return null;
      const problemi = q?.problemiPacchetto || [];
      return h('details', null,
        h('summary.piccolo', null, 'Dettagli qualità · ' + (q ? q.pronte + ' pronte · ' + q.daCorreggere + ' da correggere · ' + q.daRivedere + ' da rivedere' : revisioni.length + ' da controllare')),
        problemi.length ? h('div', null, h('p.piccolo', null, h('b', null, 'Controlli del pacchetto')), h('ul.piccolo', null, ...problemi.map(x => h('li', null, x))))
          : h('p.piccolo.tenue', null, 'Nessun problema complessivo rilevato.'),
        revisioni.length ? h('div', null, h('p.piccolo', null, h('b', null, 'Domande non pronte')),
          ...revisioni.map(r => h('details', null, h('summary.piccolo', null, (r.stato === 'da_rivedere' ? 'Da rivedere' : 'Da correggere') + ' · ' + String(r.domanda.domanda || r.id).slice(0, 120)),
            h('p.piccolo.tenue', null, 'Tentativi: ' + r.tentativi + (r.pagine.length ? ' · pagine: ' + r.pagine.join(', ') : '')),
            h('ul.piccolo', null, ...r.motivi.map(x => h('li', null, x))), r.cronologia?.length ? h('details', null, h('summary.piccolo', null, 'Cronologia'), h('ul.piccolo', null, ...r.cronologia.map(x => h('li', null, 'Tentativo ' + x.tentativo + ' · ' + x.esito + ' · ' + x.campi.join(', '))))) : null,
            r.stato === 'da_rivedere' ? h('div.chips', null,
              h('button.chip', { type: 'button', onclick: async () => { await CodaQuiz.riprovaCorrezione(account, l.id, r.id); stato.textContent = 'Correzione riaperta senza rigenerare la domanda; cronologia conservata.'; await disegna(); } }, 'Riprova correzione'),
              h('button.chip', { type: 'button', onclick: async () => { await CodaQuiz.rigeneraDomanda(account, l.id, r.id); stato.textContent = 'Rigenerazione individuale accodata: la domanda precedente resta nella cronologia e non conta nella copertura.'; await disegna(); } }, 'Rigenera questa domanda')) : null))) : null);
    }

    function prova(l: LavoroQuiz): void {
      const lista = CodaQuizQualita.domandeProva(l);
      if (!lista.length) { stato.textContent = 'Nessuna domanda pronta da provare.'; return; }
      const materiaQ = String(l.specifica.materia || 'Quiz generato'), micro = String(l.specifica.microstep || l.specifica.step || 'Quiz generato');
      const titolo = String(l.specifica.argomento || materiaQ), sk = 'prova-coda-' + l.id;
      const pk = { tipo: 'step', id: 'prova-coda', step: 0, titolo: '', aggiornato: '', risorse: { libri: {}, quiz: {} }, materie: [] } as unknown as PkStep;
      const s = { id: sk, k: 1, n: 1, titolo, tipo: 'P', problemi: false, pagine: '', quizFile: '' } as SchedaS;
      chiudiFoglio();
      void QuizApp.apri(pk, materiaQ, micro, s, () => lista, { occh: 'Prova · coda quiz · senza statistiche', titolo, prova: true, chiudi: () => apri() });
    }

    async function esegui(l: LavoroQuiz): Promise<void> {
      if (occupato) return; occupato = true;
      try {
        QuoteUI.aggiorna(quote.querySelector('[data-quote-ai]') as HTMLElement);
        // 05/12: un lavoro già completo non ferma la coda se altre unità aspettano (la ripresa dopo un limite riparte da qui)
        if (l.stato === 'completato' && !(await CodaQuiz.lista(account)).some(x => x.sorgente.tipo !== 'qcreato' && x.stato === 'in_coda')) { stato.textContent = 'Questo lavoro è già completo: puoi scaricare il JSON dalla coda.'; return; }
        if (l.stato === 'annullato') { stato.textContent = 'Questo lavoro è annullato: eliminalo dalla coda prima di ricrearlo con le stesse opzioni.'; return; }
        if (l.stato === 'in_pausa') { l = await CodaQuiz.riprendi(account, l.id); QuoteUI.aggiorna(quote.querySelector('[data-quote-ai]') as HTMLElement); }
        stato.textContent = 'Generazione sequenziale in corso · quota gestita dal router AI (misurata dal provider quando disponibile, altrimenti stimata o sconosciuta).';
        const finiti = new Set<string>();   // guardia: mai due prosecuzioni dopo lo stesso lavoro completato
        while (elenco.isConnected) {
          const r = await CodaQuizRunner.avanza(account);
          await disegna();
          if (r.esito === 'checkpoint') { const q = r.lavoro?.rapportoQualita; stato.textContent = 'Checkpoint salvato: ' + (q ? q.pronte + ' pronte · ' + q.daCorreggere + ' da correggere · ' + q.daRivedere + ' da rivedere' : (r.lavoro?.risultati || []).length + ' domande') + '. Continuo…'; continue; }
          if (r.esito === 'completato') { const q = r.lavoro?.rapportoQualita; stato.textContent = 'Completato: ' + ((r.lavoro?.risultati || []).length) + ' pronte' + (q && q.daRivedere ? ' · ' + q.daRivedere + ' da rivedere' : '') + '. Solo le pronte contano nella copertura.';
            // 05/12 (simulazione): si passa da solo all'unità successiva, se ce n'è una in coda
            if (r.lavoro?.stato === 'completato' && !finiti.has(r.lavoro.id) && finiti.add(r.lavoro.id) && (await CodaQuiz.lista(account)).some(x => x.sorgente.tipo !== 'qcreato' && x.id !== r.lavoro?.id && x.stato === 'in_coda')) continue; }
          else if (r.esito === 'rimandato') {
            // 04/12: niente «Continua» da toccare: alla scadenza del limite la coda riparte da sola finché il foglio è aperto
            const attesa = Math.max(1000, (r.prossimoTentativoIl || Date.now() + 65000) - Date.now());
            stato.textContent = 'Limite del provider raggiunto. Riprendo da solo alle ' + dataOra(Date.now() + attesa) + '.';
            clearTimeout(ripresa);
            const fermo = r.lavoro?.id || l.id;   // 05/12: si riprende il lavoro rimandato, non quello da cui era partita la coda
            ripresa = window.setTimeout(async () => { if (!elenco.isConnected) return; const x = (await CodaQuiz.lista(account)).find(y => y.id === fermo); if (x) void esegui(x); }, attesa);
          }
          else if (r.esito === 'occupato') {   // 05/12: Crea quiz e coda dei piani si alternano lotto per lotto: si riprova da soli
            stato.textContent = 'Un’altra generazione sta usando la coda: riprendo tra pochi secondi.'; clearTimeout(ripresa);
            ripresa = window.setTimeout(async () => { if (!elenco.isConnected) return; const x = (await CodaQuiz.lista(account)).find(y => y.id === l.id); if (x) void esegui(x); }, 5000);
          }
          break;
        }
      } catch (e) { stato.textContent = 'Generazione interrotta: ' + String(e instanceof Error ? e.message : e); }
      finally { occupato = false; await disegna(); }
    }
    async function disegna(): Promise<void> {
      const lavori = (await CodaQuiz.lista(account)).filter(l => l.sorgente.tipo !== 'qcreato'); elenco.textContent = '';
      if (!lavori.length) { elenco.appendChild(h('p.piccolo.tenue', null, 'Nessun lavoro in coda su questo account.')); return; }
      // 05/12 (scelta utente): un tocco rigenera le domande in coda di tutte le unità, poi la coda prosegue da sola
      const daRigenerare = lavori.filter(l => l.stato === 'completato' && (l.rigenerazioni || 0) < GIRI && (l.revisioni || []).some(sospesa));
      if (daRigenerare.length > 1) {
        const quante = daRigenerare.reduce((t, l) => t + (l.revisioni || []).filter(sospesa).length, 0);
        elenco.appendChild(h('div.gruppo', { 'data-rigenera-unita': '' }, h('button.btn', { type: 'button', onclick: async () => {
          let primo: LavoroQuiz | null = null;
          try { for (const l of daRigenerare) { const x = await CodaQuiz.rigeneraCoda(account, l.id); primo = primo || x; } } catch (e) { stato.textContent = String(e instanceof Error ? e.message : e); }
          stato.textContent = 'Rigenero ' + quante + ' domande in coda di ' + daRigenerare.length + ' unità…'; await disegna(); if (primo) void esegui(primo);
        } }, 'Rigenera tutte le unità (' + quante + ' domande)')));
      }
      for (const l of lavori.slice().reverse()) {
        const n = (l.risultati || []).length, tot = Number(l.specifica.quantita) || 0, q = l.rapportoQualita;
        const fonti = l.input?.fonti || [], origine = fonti.length ? ' · libro virtuale: ' + fonti.length + ' file, ' + l.input!.pagine.length + ' pagine' : '';
        const azioni: HTMLElement[] = [];
        if (l.stato === 'in_coda' || l.stato === 'in_pausa') azioni.push(h('button.chip', { type: 'button', onclick: () => esegui(l) }, l.stato === 'in_pausa' ? 'Riprendi' : 'Continua'));
        if (l.stato === 'in_coda' || l.stato === 'in_esecuzione') azioni.push(h('button.chip', { type: 'button', onclick: async () => { await CodaQuiz.pausa(account, l.id); stato.textContent = 'Coda in pausa.'; QuoteUI.aggiorna(quote.querySelector('[data-quote-ai]') as HTMLElement); await disegna(); } }, 'Pausa'));
        if (!['completato', 'annullato'].includes(l.stato)) azioni.push(h('button.chip', { type: 'button', onclick: async () => { await CodaQuiz.annulla(account, l.id); stato.textContent = 'Lavoro annullato; i checkpoint restano visibili finché non lo elimini.'; await disegna(); } }, 'Annulla'));
        if (n) azioni.push(h('button.chip', { type: 'button', onclick: () => prova(l), 'aria-label': 'Prova ' + n + (n === 1 ? ' domanda pronta' : ' domande pronte') }, '▶ Prova le pronte'));
        if ((l.revisioni || []).some(r => r.domanda.motore !== 'cervello')) azioni.push(h('button.chip', { type: 'button', onclick: async () => {
          const r = await CodaQuiz.rivalidaLocale(account, l.id); const q = r.rapportoQualita;
          stato.textContent = 'Rivalidazione locale completata senza usare crediti: ' + (r.risultati || []).length + ' pronte' + (q ? ' · ' + q.daCorreggere + ' da correggere · ' + q.daRivedere + ' da rivedere.' : '.');
          await disegna();
        } }, 'Rivalida gratis'));
        if (l.stato === 'completato') azioni.push(h('button.chip', { type: 'button', onclick: () => scarica(l) }, 'Scarica JSON'));
        if (l.stato === 'completato' && !l.innestoId && n && !l.specifica.pianoId) azioni.push(h('button.chip', { type: 'button', onclick: async () => {
          try {
            const inn = CodaQuizQualita.innesta(l); await CodaQuiz.segnaInnesto(account, l.id, inn.id);
            stato.textContent = 'Quiz innestato in modo idempotente nel corso e nel piano: ' + inn.k + '.'; await disegna();
          } catch (e) { stato.textContent = String(e instanceof Error ? e.message : e); }
        } }, 'Innestalo nel piano'));
        if (l.stato === 'completato' || l.stato === 'annullato') azioni.push(h('button.chip', { type: 'button', onclick: async () => { await CodaQuiz.elimina(account, l.id); await disegna(); } }, 'Elimina'));
        elenco.appendChild(h('section.card', { 'data-coda-id': l.id }, h('p', null, h('b', null, etichettaStato[l.stato]), ' · ', String(l.specifica.materia || l.specifica.argomento || l.sorgente.id)),
          h('p.piccolo.tenue', null, n + '/' + tot + ' pronte' + origine + (q ? ' · ' + q.daCorreggere + ' da correggere · ' + q.daRivedere + ' da rivedere' : '') + ' · ' + (l.checkpoint || []).length + ' checkpoint' + (l.innestoId ? ' · innestato' : '') + (l.ultimoErrore ? ' · ' + l.ultimoErrore : '') +
            (l.prossimoTentativoIl ? ' · non prima delle ' + dataOra(l.prossimoTentativoIl) : '')), codaRivedere(l), dettagliQualita(l), h('div.chips', null, ...azioni)));
      }
    }
    const avvia = async () => {
      if (occupato) return;
      try {
        const l = libri.find(x => x.id === libro.value);
        if (l) {   // T5: i PDF del libro della Biblioteca, con il loro id (le unità del piano li ritrovano per fileId)
          const piano = calcolaProposta(); if (!piano) throw new Error('indica almeno un microstep prima di creare la coda');
          await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
          const voci: Array<{ file: File; id: string }> = [];
          for (const x of l.pdf) { stato.textContent = 'Leggo «' + x.nome + '» dalla Biblioteca…'; const id = x.id || x.nome; voci.push({ id, file: new File([(await Biblioteca.file(id)).blob], x.nome.replace(/\.pdf$/i, '') + '.pdf', { type: 'application/pdf' }) }); }
          const lavoriB = await CodaQuizRunner.creaPianoDaFileConId(account, voci, { ...opzioni(), materia: opzioni().materia || nomeMateria(l.materia) }, piano);
          await disegna(); await esegui(lavoriB[0]); return;
        }
        const files = Array.from(pdf.files || []);
        stato.textContent = files.length > 1 ? 'Costruisco il libro virtuale dai PDF (senza OCR)…' : files.length ? 'Estraggo il testo del PDF (senza OCR)…' : 'Preparo il testo…';
        const piano = calcolaProposta();
        if (!piano) throw new Error('indica almeno un microstep prima di creare la coda');
        if (!files.length && !testo.value.trim() && pianoScelto) {
          // A1: nessun file scelto = le fonti Drive del piano, con il loro id: ogni unità ritrova le sue pagine
          const ids = Array.from(new Set(pianoScelto.vincoliAI.sorgentiDriveIds || []));
          if (!ids.length) throw new Error('il piano non ha fonti Drive: scegli i PDF o incolla il testo');
          stato.textContent = 'Scarico da Drive i PDF del piano (' + ids.length + ')…';
          const voci: Array<{ file: File; id: string }> = [];
          for (const id of ids) {
            const nomeF = (pianoScelto.unita.find(u => u.fileId === id)?.nomeFile || 'fonte-' + id).replace(/\.pdf$/i, '') + '.pdf';
            voci.push({ id, file: new File([await Drive.scaricaBlob(id)], nomeF, { type: 'application/pdf' }) });
          }
          const lavoriD = await CodaQuizRunner.creaPianoDaFileConId(account, voci, opzioni(), piano);
          await disegna(); await esegui(lavoriD[0]); return;
        }
        const lavori = files.length > 1 ? await CodaQuizRunner.creaPianoDaPdfs(account, files, opzioni(), piano)
          : files.length ? await CodaQuizRunner.creaPianoDaPdf(account, files[0], opzioni(), piano) : await CodaQuizRunner.creaPianoDaTesto(account, testo.value, opzioni(), piano);
        await disegna(); await esegui(lavori[0]);
      } catch (e) { stato.textContent = String(e instanceof Error ? e.message : e); }
    };
    // D5.5 (pilota): 10 impostazioni visibili → quantità (modalità, numero, intensità) in una sezione piegata, la proposta resta in vista
    const qta = [h('div.chips', null, modalita, quantita, intensita, calcolaBtn),
      h('p.piccolo.tenue', null, 'La proposta è la copertura totale. Ogni microstep avrà un lavoro distinto; i batch del provider non cambiano queste quantità.')];
    const riassunto = h('summary'), testoQta = () => { riassunto.textContent = 'Quantità: ' + (modalita.value === 'manuale' ? quantita.value + ' domande' : 'automatica') + ', ' + intensita.selectedOptions[0].text.toLowerCase(); };
    [modalita, quantita, intensita].forEach(x => x.addEventListener('change', testoQta)); testoQta();
    const corpo = h('div', null, h('p.piccolo.tenue', null, 'Genera in micro-batch con il router AI già configurato. OCR e richieste parallele non sono inclusi.'),
      h('div.chips', null, sceltaPiano, libro), elencoUnita, dalPiano,
      h('div.chips', null, materia, argomento), aMano,
      ...(pilotaOn() ? [h('details.cq-quantita', null, riassunto, ...qta), proposta] : [qta[0], proposta, qta[1]]),
      senza,
      h('button.btn', { type: 'button', onclick: avvia }, 'Genera nella coda'), aiRiga, stato, h('h3', null, 'Coda locale'), elenco, quote);
    const fg = foglio({ titolo: 'Genera quiz in app', corpo }); chiudiFoglio = fg.chiudi;
    if (pilotaOn() && (!navigator.webdriver || (window as any).__aiutiAuto)) setTimeout(() => conAiuti(() => Aiuti.uno('altreopzioni'), true), 700);
    const pre = o.pianoId && pianiAI().some(p => p.id === o.pianoId) ? o.pianoId : (pianiAI()[0] || { id: '' }).id;
    if (pre) { sceltaPiano.value = pre; mostraPiano(pre); } else if (libri[0]) libro.value = libri[0].id;
    CodaQuiz.recuperaInterrotti(account).then(disegna).catch(e => { stato.textContent = String(e); });
  }
  return { apri };
})();
