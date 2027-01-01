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
  // N121: la schermata di più piani insieme, dallo schizzo di E approvato dall'utente; il filo e i riquadri sono quelli di «Crea» (crea-rami.js)
  const CSS = `.gg.cr .gg-giorno { border: 0; } .gg.cr .gg-data { align-items: center; flex-wrap: wrap; gap: 0 10px; } .gg.cr .gg-data b { font: 500 22px/1.2 var(--font-tit); } .gg.cr .gg-lista { padding-bottom: 8px; gap: 16px; }
.gg.cr .gg-arg { align-items: center; gap: 12px; min-height: 56px; padding: 8px 12px; font-size: 16px; }
.gg.cr .gg-arg input { margin: 0; flex: none; } .gg-mat b { font-weight: 600; }
.gg-quanto { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 12px; }
.gg.cr .cr-g::before { top: -16px; } .gg.cr .gg-piede { margin: 0 -14px; padding-inline: 14px; }
.gg.cr .gg-va { flex-wrap: wrap; } .gg.cr .gg-conto { flex: 999 1 11rem; } .gg.cr .gg-va .btn { flex: 1 0 7rem; }
.gg-quanto select { min-height: 44px; max-width: 100%; } .gg.cr .gg-riep { font-size: 16px; font-weight: 600; }`;
  /** Un argomento di un piano, con la sua casella. La chiave è la riga, non l'uid: ogni piano numera i suoi argomenti da U1. */
  type Riga = { g: Gruppo; u: UnitaPianoCoda; el: HTMLInputElement; s: HTMLElement };
  /** N78: fatte = le domande che ci sono (anche fatte su un altro dispositivo), nec = quante ne servono con la scelta «Quante domande». */
  type Gruppo = { p: PkPianoAI; lista: UnitaPianoCoda[]; fatte: Map<string, CopertoQuiz>; nec: Map<string, QuotaMicrostepQuiz> };
  const conti = async (g: Gruppo) => { g.fatte = await CodaQuiz.coperti(CodaQuiz.accountAttuale(), g.p.id); };
  /** `chi`: un piano, più piani insieme, o i piani con gli argomenti già scelti (dal giorno del layout a rami: quelli a cui manca qualcosa).
   *  `quando`: dal tocco prolungato, la giornata di oggi o di domani già scelta; senza, la prima giornata con argomenti da preparare. */
  /** `coda`: «Aggiungi argomenti» dalla coda dei quiz (N122). Chi ci sta già è segnato e bloccato, e gli altri vanno in fondo senza aprire un'altra corsa. */
  type Coda = { inCoda(): Promise<Set<string>>; metti(piani: { pianoId: string; unita: string[] }[], carte: boolean, quanto: number): void };
  async function apri(chi: string | string[] | Map<string, string[]>, quando?: 'oggi' | 'domani', coda?: Coda): Promise<void> {
    await caricaStrumentiQuiz(); passo = 0;
    // N75.1: nel layout nuovo Quiz e Flashcard stanno in alto, gli stessi tasti di «Crea» con la stessa memoria; se il pezzo non arriva resta la casella
    const nuovo = rami() ? await caricaChunk('crea-rami.js', () => typeof CreaRami !== 'undefined').then(() => CreaRami, () => null) : null, conCarte = () => nuovo ? nuovo.cosa().carte : carte.checked;
    const scelte = chi instanceof Map ? chi : null, ids = typeof chi === 'string' ? [chi] : [...chi instanceof Map ? chi.keys() : chi], G: Gruppo[] = [];
    for (const p of Studio.pkPiani() as unknown as PkPianoAI[]) if (ids.includes(p.id)) G.push({ p, lista: argomenti(p).filter(u => u.micro.pagine0 || u.micro.fileId || u.primaData), fatte: new Map(), nec: new Map() });
    if (!G.length) { avviso('Piano non trovato.'); return; }
    await Promise.all(G.map(conti)); let dentro = await coda?.inCoda(); const piu = G.length > 1, sep = nuovo ? ', ' : ' · ';
    const materia = (g: Gruppo) => nomeMateria(g.p.vincoliAI.materiaCodice) || g.p.vincoliAI.materiaCodice, gemello = (g: Gruppo) => G.some(x => x !== g && materia(x) === materia(g));
    const pronte = (r: { g: Gruppo; u: UnitaPianoCoda }) => r.g.fatte.get(r.u.micro.id)?.pronte || 0, serve = (r: { g: Gruppo; u: UnitaPianoCoda }) => r.g.nec.get(r.u.micro.id)?.quantita || 0, manca = (r: { g: Gruppo; u: UnitaPianoCoda }) => Math.max(0, serve(r) - pronte(r));
    const messo = (r: Riga) => !!dentro?.has(r.g.p.id + '|' + r.u.micro.id), libera = (r: Riga) => !r.el.disabled;
    const conta = (i: string) => { for (const g of G) g.nec = new Map(quote(g.lista, g.fatte, +i).map(x => [x.id, x])); }; conta('2');
    const oggi = ymd(new Date()), domani = ymd(piuGiorni(new Date(), 1)), tutte: Riga[] = G.flatMap(g => g.lista.map(u => ({ g, u, el: h('input', { type: 'checkbox', 'data-uid': u.micro.id, 'data-p': g.p.id, onchange: sinc }) as HTMLInputElement, s: h('span', { 'data-quante': u.micro.id }) })));
    const di = (d: string) => tutte.filter(r => (r.u.primaData || '') === d), date = [...new Set(tutte.map(r => r.u.primaData || ''))].sort((a, b) => (a || '9') < (b || '9') ? -1 : 1);
    const prima = scelte ? '' : quando ? (quando === 'oggi' ? oggi : domani) : date.find(d => d >= oggi && di(d).some(r => !messo(r) && manca(r))) || '', messa = (r: Riga) => scelte ? !!scelte.get(r.g.p.id)?.includes(r.u.micro.id) : prima !== '' && r.u.primaData === prima;
    tutte.forEach(r => { r.el.checked = !coda && !!manca(r) && messa(r); });
    const carte = h('input', { type: 'checkbox', checked: true, 'data-carte': '' }) as HTMLInputElement;
    const intensita = h('select', { 'aria-label': 'Quante domande' }, ...[nuovo ? 'Poche' : 'Poche domande', nuovo ? 'Normale' : 'Domande: normale', nuovo ? 'Tante' : 'Tante domande', 'In base al tempo'].map((t, i) => h('option', { value: String(i + 1), selected: i === 1 }, t))) as HTMLSelectElement;
    const riepilogo = h('p.gg-riep', { role: 'status', 'aria-live': 'polite' }), stima = h('p.gg-stima.tenue.piccolo'), tempo = h('div.tenue.piccolo', { 'data-tempo': '' }), completa = h('button.chip', { type: 'button', 'data-completa': '' }), genera = h('button.btn', { type: 'button' }, 'Genera') as HTMLButtonElement;
    /** Le caselle di gruppo (giornata, materia di una giornata): piena, vuota o a metà secondo le righe che tengono. */
    const capi: [HTMLInputElement, Riga[]][] = [], capo = (l: Riga[], a: Record<string, string>) => { const c = h('input', { type: 'checkbox', ...a, onchange: () => { l.filter(libera).forEach(r => { r.el.checked = c.checked; }); sinc(); } }) as HTMLInputElement; capi.push([c, l]); return c; };
    const quante = (r: Riga) => { const n = pronte(r); return messo(r) ? 'già in coda' : !n ? 'da preparare' : manca(r) ? plurale(n, 'domanda', 'domande') + ' su ' + serve(r) : coda ? 'già pronto' : plurale(n, 'domanda pronta', 'domande pronte'); };
    function sinc(): void {
      conta(intensita.value); for (const r of tutte) { const f = /già/.test(r.s.textContent = quante(r)); if (f || !libera(r)) r.el.checked = r.el.disabled = f; }
      for (const [c, l] of capi) { const x = l.filter(libera), n = x.filter(r => r.el.checked).length; c.disabled = !x.length; c.checked = n === x.length; c.indeterminate = n > 0 && n < x.length; }
      const sc = tutte.filter(r => r.el.checked && libera(r)), nuove = sc.filter(manca), giaP = sc.length - nuove.length, q = nuove.reduce((n, r) => n + manca(r), 0), parziali = tutte.filter(r => libera(r) && manca(r) && pronte(r));
      completa.hidden = parziali.length < 2; completa.textContent = 'Scegli i ' + parziali.length + ' da completare';
      completa.onclick = () => { tutte.filter(libera).forEach(r => { r.el.checked = parziali.includes(r); }); sinc(); };
      tempo.textContent = testoTempo(q); stima.textContent = testoStima(q);
      if (nuove.some(r => /Limite di/.test(r.g.nec.get(r.u.micro.id)!.motivi.join()))) stima.textContent = stima.textContent!.replace(/\.?$/, '. ') + 'Al massimo 200 domande per argomento.';
      genera.textContent = coda ? 'Aggiungi' : nuove.length && nuove.every(pronte) ? 'Completa' : 'Genera';
      riepilogo.textContent = sc.length ? plurale(sc.length, 'argomento', 'argomenti') + (q ? sep + plurale(q, 'domanda', 'domande') + (nuove.some(pronte) ? ' da aggiungere' : '') + (conCarte() ? ', più le flashcard' : '') : '') + (giaP ? sep + plurale(giaP, 'già pronto', 'già pronti') : '') : 'Scegli una giornata o un argomento';
      genera.disabled = !q;
    }
    const riga = (r: Riga) => { const pg = r.u.micro.pagine0; return h('label.gg-arg', null, r.el, h('span.gg-t', null, r.u.titolo, h('small', null, pg ? pagTesto(pg[0], pg[1]) + sep : null, r.s))); };
    /** Il riquadro di un piano in una giornata; con più piani in testa c'è la materia (il titolo, se due piani sono della stessa) con la sua casella. */
    const riquadro = (g: Gruppo, l: Riga[], d: string) => { const t = gemello(g) ? g.p.titolo.replace(/ entro .*$/, '') : materia(g);
      const c = [piu ? h('label.gg-arg.gg-mat', null, capo(l, { 'data-materia': g.p.id, 'aria-label': t + ', tutti gli argomenti di ' + nomeG(d) }), h('span.gg-t', null, h('b', null, t), t !== materia(g) ? h('small', null, materia(g)) : null)) : null, ...l.map(riga)].filter(Boolean) as HTMLElement[];
      return nuovo ? h('section.cr-g', null, h('div.cr-l', null, ...c)) : h('div', null, ...c); };
    const giorno = (d: string) => {
      const l = di(d), su = d === prima || !!scelte && l.some(messa), lista = h('div.gg-lista' + (nuovo ? '.cr-fila' : ''), { hidden: !su }, ...G.map(g => [g, l.filter(r => r.g === g)] as const).filter(([, x]) => x.length).map(([g, x]) => riquadro(g, x, d)));
      const apriB = h('button.gg-apri', { type: 'button', 'data-apri': '', 'aria-expanded': String(su), 'aria-label': 'Mostra gli argomenti di ' + nomeG(d),
        onclick: () => { lista.hidden = !lista.hidden; apriB.setAttribute('aria-expanded', String(!lista.hidden)); } }, icona('giu', 18));
      return h('div.gg-giorno' + (d === oggi ? '.oggi' : ''), { 'data-giorno': d },
        h('div.gg-testa', null, h('label.gg-data', null, capo(l, { 'data-tutto': '' }), h('b', null, d === oggi ? 'Oggi' : d === domani ? 'Domani' : nomeG(d)), h('small', null, plurale(l.length, 'argomento', 'argomenti'))), apriB), lista);
    };
    const passate = date.filter(d => d && d < oggi), future = date.filter(d => !passate.includes(d));
    const elenco = h('div.gg-elenco', null,
      passate.length ? h('details.gg-passate', { open: !!scelte && passate.some(d => di(d).some(messa)) }, h('summary', null, 'Giornate passate (' + passate.length + ')'), ...passate.map(giorno)) : null,
      ...future.map(giorno),
      tutte.length ? null : h('p.tenue', null, 'Questo piano non ha argomenti con pagine: i quiz nascono dalle pagine del libro.'));
    [carte, intensita].forEach(x => x.addEventListener('change', sinc));
    if (nuovo) { nuovo.stili(); if (!document.getElementById('gg-stili')) document.head.append(h('style', { id: 'gg-stili' }, CSS)); }
    const corpo = h('div.gg' + (nuovo ? '.cr' : ''), { 'data-giornata': '' },
      nuovo ? nuovo.tasti(sinc) : h('p.tenue.piccolo', null, 'Scegli le giornate o i singoli argomenti: preparo i quiz dalle pagine del libro e, se vuoi, le flashcard dalle domande pronte.'),
      elenco, nuovo ? h('div.gg-cosa', null, h('label.gg-quanto', { style: { flex: '1' } }, h('span', null, 'Quante domande'), intensita), completa) : null,
      // la barra in fondo resta in vista: cosa preparo (flashcard, quantità), riepilogo e un solo «Genera»
      h('div.gg-piede', { 'data-giornata-piede': '' }, nuovo ? null : h('div.gg-cosa', null, h('label.chip', null, carte, ' Flashcard'), intensita, completa), h('div.gg-va', null, h('div.gg-conto', null, riepilogo, tempo, stima), genera)));
    const fg = foglio({ titolo: coda ? 'Aggiungi argomenti' : 'Prepara la giornata', corpo, senzaBozza: true });
    genera.onclick = async () => {
      // N78: i quiz fatti altrove arrivano con la sincronizzazione: prima di spendere si controlla, se no si rifarebbero
      genera.disabled = true; genera.textContent = 'Sincronizzo…'; const si = await CodaQuizUI.puoPartire();
      await Promise.all(G.map(conti)); dentro = await coda?.inCoda(); sinc(); if (!si || genera.disabled) return;
      const piani = G.map(g => ({ pianoId: g.p.id, unita: tutte.filter(r => r.g === g && r.el.checked && libera(r)).map(r => r.u.micro.id) })).filter(x => x.unita.length);
      fg.chiudi(); if (coda) return coda.metti(piani, conCarte(), +intensita.value);
      CodaQuizUI.apri({ ...(piani.length > 1 ? { piani } : piani[0]), carte: conCarte(), intensita: intensita.value }); };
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
