// ============================================================
// 07-giornata.ts — «Prepara la giornata» (16/12 notte, richiesta dell'utente; scheda docs/scouting/2026-12-16-genera-giornata.md).
// Una schermata sola, come Gizmo: giornate del piano AI (casella a tre stati) con i loro argomenti, «Cosa preparo» e una barra
// con il riepilogo e «Genera». La giornata di un argomento è quella della sua prima voce in calendario (PianificazioneQuiz.daPianoAI).
// «Genera» apre il caricatore a passi della coda (CodaQuizUI.apri con `unita`): stessa generazione collaudata, nessun doppione.
// ============================================================

const PreparaGiornata = (() => {
  const GG = ['dom', 'lun', 'mar', 'mer', 'gio', 'ven', 'sab'];
  const nomeG = (d: string) => d ? GG[new Date(d + 'T12:00:00').getDay()] + ' ' + +d.slice(8, 10) + '/' + d.slice(5, 7) : 'Senza data';
  const argomenti = (p: PkPianoAI) => PianificazioneQuiz.daPianoAI(p, (v, g) => Studio.dataVoce(v, g, p.id));
  const quote = (l: UnitaPianoCoda[], gia: Map<string, CopertoQuiz>, i = 2) => PianificazioneQuiz.calcola({ modalita: 'auto', intensita: i as IntensitaQuiz, microstep: l.map(u => u.micro), gia }).perMicrostep;
  const oreMin = (m: number) => ((m >= 60 ? Math.floor(m / 60) + ' h ' : '') + (m % 60 || m < 60 ? m % 60 + ' min' : '')).trim();
  /** N120: quanto ci vuole a farle: la mediana dei secondi delle tue risposte (almeno 20: una pagina lasciata aperta non la sposta), se no 1 minuto l'una come QuizRifare. */
  let passo = 0;
  function testoTempo(q: number): string {
    if (!passo) { const t = Stato.tutti<StatQ>('statq').flatMap(s => s.deleted ? [] : (s.confidenceLog || []).map(x => x.tempoRispostaMs).filter(x => x > 0)).sort((a, b) => a - b); passo = t.length < 20 ? -60 : Math.max(1, Math.round(t[t.length >> 1] / 1e3)); }
    return !q ? '' : (q === 1 ? 'Per farla: circa ' : 'Per farle tutte: circa ') + ((m: number) => m < 60 ? plurale(m, 'minuto', 'minuti') : oreMin(m))(Math.max(1, Math.round(q * Math.abs(passo) / 60))) + (passo > 0 ? ', al tuo ritmo di ' + plurale(passo, 'secondo', 'secondi') : ', contando 1 minuto') + ' a domanda.';
  }
  /** Quanto costa: la stessa riga qui e in «Crea» (N75.1). */
  function testoStima(q: number): string {
    const s = typeof CodaQuizUI === 'undefined' ? null : CodaQuizUI.stimaLavoro(q);
    return !q ? '' : s ?
        'Stima dai tuoi ultimi quiz: ' + plurale(s.richieste, 'richiesta', 'richieste') + ', ' + oreMin(s.minuti)
        + (s.token ? ', ' + (s.token >= 1e6 ? (s.token / 1e6).toFixed(1).replace('.', ',') + ' milioni di' : Math.max(1, Math.round(s.token / 1e3)) + ' mila') + ' token' : '') : 'Almeno ' + Math.ceil(q / LOTTO_DOMANDE) * 2 + ' richieste all’AI. Il tempo lo stimo dopo le prime 10 domande.';
  }
  /** `quando`: dal tocco prolungato, la giornata di oggi o di domani già scelta; dal layout a rami, gli argomenti a cui manca qualcosa quel giorno; senza, la prima giornata con argomenti da preparare. */
  async function apri(pianoId: string, quando?: 'oggi' | 'domani' | string[]): Promise<void> {
    await caricaStrumentiQuiz(); passo = 0;
    // N75.1: nel layout nuovo Quiz e Flashcard stanno in alto, gli stessi tasti di «Crea» con la stessa memoria; se il pezzo non arriva resta la casella
    const nuovo = rami() ? await caricaChunk('crea-rami.js', () => typeof CreaRami !== 'undefined').then(() => CreaRami, () => null) : null, conCarte = () => nuovo ? nuovo.cosa().carte : carte.checked;
    const p = Studio.pkPiani().find(x => x.id === pianoId) as unknown as PkPianoAI | undefined;
    if (!p) { avviso('Piano non trovato.'); return; }
    const lista = argomenti(p).filter(u => u.micro.pagine0 || u.micro.fileId || u.primaData);
    // N78: pronte = le domande che ci sono (anche fatte su un altro dispositivo), nec = quante ne servono con la scelta «Quante domande»
    let fatte = await CodaQuiz.coperti(CodaQuiz.accountAttuale(), p.id); const pronte = (id: string) => fatte.get(id)?.pronte || 0;
    let nec = new Map<string, number>(), perche: QuotaMicrostepQuiz[] = [];
    const conta = (i: string) => { nec = new Map((perche = quote(lista, fatte, +i)).map(x => [x.id, x.quantita])); };
    const manca = (id: string) => Math.max(0, (nec.get(id) || 0) - pronte(id)); conta('2');
    const oggi = ymd(new Date()), domani = ymd(piuGiorni(new Date(), 1)), giorni = new Map<string, UnitaPianoCoda[]>();
    for (const u of lista) { const d = u.primaData || ''; giorni.set(d, [...(giorni.get(d) || []), u]); }
    const date = [...giorni.keys()], scelte = Array.isArray(quando) ? new Set(quando) : null, prima = scelte ? '' : quando ? (quando === 'oggi' ? oggi : domani) : date.find(d => d >= oggi && giorni.get(d)!.some(u => manca(u.micro.id))) || '';
    const carte = h('input', { type: 'checkbox', checked: true, 'data-carte': '' }) as HTMLInputElement;
    const intensita = h('select', { 'aria-label': 'Quante domande' }, h('option', { value: '1' }, 'Poche domande'), h('option', { value: '2', selected: true }, 'Domande: normale'), h('option', { value: '3' }, 'Tante domande'), h('option', { value: '4' }, 'In base al tempo')) as HTMLSelectElement;
    const riepilogo = h('p.gg-riep', { role: 'status', 'aria-live': 'polite' }), stima = h('p.gg-stima.tenue.piccolo'), tempo = h('div.tenue.piccolo', { 'data-tempo': '' }), completa = h('button.chip', { type: 'button', 'data-completa': '' }), genera = h('button.btn', { type: 'button' }, 'Genera') as HTMLButtonElement;
    const tutte = () => [...elenco.querySelectorAll<HTMLInputElement>('input[data-uid]')];
    function sinc(): void {
      conta(intensita.value);
      elenco.querySelectorAll<HTMLElement>('[data-quante]').forEach(x => { x.textContent = quante(x.dataset.quante!); });
      elenco.querySelectorAll<HTMLElement>('[data-giorno]').forEach(g => {
        const f = [...g.querySelectorAll<HTMLInputElement>('input[data-uid]')], n = f.filter(x => x.checked).length, c = g.querySelector<HTMLInputElement>('input[data-tutto]')!;
        c.checked = n === f.length; c.indeterminate = n > 0 && n < f.length;
      });
      const sc = tutte().filter(x => x.checked).map(x => x.dataset.uid!), nuove = sc.filter(manca), giaP = sc.length - nuove.length, q = nuove.reduce((n, id) => n + manca(id), 0);
      const parziali = lista.filter(u => pronte(u.micro.id) && manca(u.micro.id)).map(u => u.micro.id);
      completa.hidden = parziali.length < 2; completa.textContent = 'Scegli i ' + parziali.length + ' da completare';
      completa.onclick = () => { tutte().forEach(x => { x.checked = parziali.includes(x.dataset.uid!); }); sinc(); };
      tempo.textContent = testoTempo(q); stima.textContent = testoStima(q);
      if (perche.some(x => nuove.includes(x.id) && /Limite di/.test(x.motivi.join()))) stima.textContent = stima.textContent!.replace(/\.?$/, '. ') + 'Al massimo 200 domande per argomento.';
      genera.textContent = nuove.length && nuove.every(pronte) ? 'Completa' : 'Genera';
      riepilogo.textContent = sc.length ? sc.length + (sc.length === 1 ? ' argomento' : ' argomenti') + (q ? ' · ' + plurale(q, 'domanda', 'domande') + (nuove.some(pronte) ? ' da aggiungere' : '') + (conCarte() ? ', più le flashcard' : '') : '') + (giaP ? ' · ' + giaP + (giaP === 1 ? ' già pronto' : ' già pronti') : '') : 'Scegli una giornata o un argomento';
      genera.disabled = !q;
    }
    const quante = (id: string) => { const n = pronte(id); return !n ? 'da preparare' : manca(id) ? plurale(n, 'domanda', 'domande') + ' su ' + nec.get(id) : n + (n === 1 ? ' domanda pronta' : ' domande pronte'); };
    const riga = (u: UnitaPianoCoda) => { const pg = u.micro.pagine0;
      return h('label.gg-arg', null, h('input', { type: 'checkbox', 'data-uid': u.micro.id, checked: !!manca(u.micro.id) && (scelte ? scelte.has(u.micro.id) : prima !== '' && u.primaData === prima), onchange: sinc }),
        h('span.gg-t', null, u.titolo, h('small', null, pg ? pagTesto(pg[0], pg[1]) + ' · ' : null, h('span', { 'data-quante': u.micro.id }))));  };
    const giorno = (d: string) => {
      const us = giorni.get(d)!, su = d === prima || !!scelte && us.some(u => scelte.has(u.micro.id)), lista2 = h('div.gg-lista', { hidden: !su }, ...us.map(riga));
      const apriB = h('button.gg-apri', { type: 'button', 'data-apri': '', 'aria-expanded': String(su), 'aria-label': 'Mostra gli argomenti di ' + nomeG(d),
        onclick: () => { lista2.hidden = !lista2.hidden; apriB.setAttribute('aria-expanded', String(!lista2.hidden)); } }, icona('giu', 18));
      const tutto = h('input', { type: 'checkbox', 'data-tutto': '', onchange: () => { lista2.querySelectorAll<HTMLInputElement>('input[data-uid]').forEach(x => { x.checked = tutto.checked; }); sinc(); } }) as HTMLInputElement;
      return h('div.gg-giorno' + (d === oggi ? '.oggi' : ''), { 'data-giorno': d },
        h('div.gg-testa', null, h('label.gg-data', null, tutto, h('b', null, d === oggi ? 'Oggi' : d === domani ? 'Domani' : nomeG(d)),
          h('small', null, us.length + (us.length === 1 ? ' argomento' : ' argomenti'))), apriB), lista2);
    };
    const passate = date.filter(d => d && d < oggi), future = date.filter(d => !d || d >= oggi);
    const elenco = h('div.gg-elenco', null,
      passate.length ? h('details.gg-passate', { open: !!scelte && passate.some(d => giorni.get(d)!.some(u => scelte.has(u.micro.id))) }, h('summary', null, 'Giornate passate (' + passate.length + ')'), ...passate.map(giorno)) : null,
      ...future.map(giorno),
      lista.length ? null : h('p.tenue', null, 'Questo piano non ha argomenti con pagine: i quiz nascono dalle pagine del libro.'));
    [carte, intensita].forEach(x => x.addEventListener('change', sinc));
    const corpo = h('div.gg', { 'data-giornata': '' },
      nuovo ? nuovo.tasti(sinc) : h('p.tenue.piccolo', null, 'Scegli le giornate o i singoli argomenti: preparo i quiz dalle pagine del libro e, se vuoi, le flashcard dalle domande pronte.'),
      elenco, nuovo ? h('div.gg-cosa', null, intensita, completa) : null,
      // la barra in fondo resta in vista: cosa preparo (flashcard, quantità), riepilogo e un solo «Genera»
      h('div.gg-piede', { 'data-giornata-piede': '' }, nuovo ? null : h('div.gg-cosa', null, h('label.chip', null, carte, ' Flashcard'), intensita, completa), h('div.gg-va', null, h('div.gg-conto', null, riepilogo, tempo, stima), genera)));
    const fg = foglio({ titolo: 'Prepara la giornata', corpo, senzaBozza: true });
    genera.onclick = async () => {
      // N78: i quiz fatti altrove arrivano con la sincronizzazione: prima di spendere si controlla, se no si rifarebbero
      genera.disabled = true; genera.textContent = 'Sincronizzo…'; const si = await CodaQuizUI.puoPartire();
      fatte = await CodaQuiz.coperti(CodaQuiz.accountAttuale(), p.id); sinc(); if (!si) return;
      const ids = tutte().filter(x => x.checked).map(x => x.dataset.uid!); if (genera.disabled || !ids.length) return;
      fg.chiudi(); CodaQuizUI.apri({ pianoId: p.id, unita: ids, carte: conCarte(), intensita: intensita.value }); };
    sinc();
    if (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto) setTimeout(() => conAiuti(() => Aiuti.uno('giornatascelta'), true), 600);
  }
  /** N78, riga del giorno nel layout nuovo: gli argomenti che hanno un quiz ma meno domande del necessario. */
  async function corti(id: string): Promise<Set<string>> {
    await caricaStrumentiQuiz(); const p = Studio.pkPiani().find(x => x.id === id) as unknown as PkPianoAI, c = await CodaQuiz.coperti(CodaQuiz.accountAttuale(), id);
    return new Set(quote(argomenti(p), c).filter(x => { const n = c.get(x.id)?.pronte; return n && n < x.quantita; }).map(x => x.id));
  }
  return { testoTempo, testoStima, apri, corti };
})();
