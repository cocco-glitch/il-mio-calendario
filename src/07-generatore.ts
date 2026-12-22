// 07-generatore.ts — Generatore di piani di studio (v0.19, F5).
//
// Ispirazione (ricerca 12/11): i planner per esami (StudySmarter, Exam Study Planner, Notion/Shovel)
// chiedono data dell'esame, argomenti e ore disponibili e producono un calendario che si adatta; la
// letteratura sul ripasso suggerisce tre fasi — basi → applicazione → prestazione (simulazioni a tempo) —
// con argomenti alternati tra materie (interleaving) e un secondo passaggio distanziato sui deboli.
//
// Il piano generato è un pacchetto 'piano' con id 'gen-…': affianca gli altri (non li sostituisce),
// compare in Oggi, nel calendario e nel ritardo, e si ripianifica con lo stesso pulsante.
// Le opzioni restano nel piano (campo 'generato') così «Rigenera» lo ricostruisce con i dati di oggi.

interface OpzGen {
  titolo: string; esame: string; inizio: string; modo: 'teoria' | 'raffinamento';
  argomenti: string[];          // chiavi di sotto-step (o 'TXT-n' per argomenti incollati)
  testi?: Record<string, string>;
  deboliPrima: boolean;
  giorniSett: number[];         // 0 = domenica … 6 = sabato
  ore: number; minArg: number;
  riservaOgni: number; simulazioni: number; finale: number; riposo: boolean; secondoGiro: boolean;
}
interface PianoGen extends PkPiano { generato: OpzGen; capienza: number; }

const Generatore = (() => {
  const piu = (k: string, n: number) => { const d = daDt(k); d.setDate(d.getDate() + n); return ymd(d); };
  const tra = (a: string, b: string) => Math.round((daDt(b).getTime() - daDt(a).getTime()) / 86400000);

  /** Quanto è debole un sotto-step (0 = solido, 1 = da rifare): punteggi, schede da rifare, ricordo. */
  /** Ha dati veri (punteggi o ripassi)? Senza, la debolezza è una stima neutra (0.6). */
  function haDati(k: string): boolean {
    const t = Studio.trovaSotto(k); if (!t) return false;
    return Ripassi.ricordo(k) != null || Studio.schedeDi(t.sub).some(s => { const p = Studio.prog(s.id); return !!(p && p.fatta && p.punteggio != null); });
  }
  function debolezza(k: string): number {
    const t = Studio.trovaSotto(k); if (!t) return .5;
    const sch = Studio.schedeDi(t.sub).filter(s => s.tipo === 'P');
    const pt = sch.map(s => Studio.prog(s.id)).filter(p => p && p.fatta && p.punteggio != null).map(p => p!.punteggio!);
    let w = pt.length ? 1 - pt.reduce((a, b) => a + b, 0) / pt.length / 100 : .6;
    w += Math.min(.3, sch.filter(s => { const p = Studio.prog(s.id); return p && p.daRifare; }).length * .1);
    const r = Ripassi.ricordo(k); if (r != null && r < .8) w += (.8 - r) * .5;
    return Math.max(0, Math.min(1, w));
  }
  /** Tutti i sotto-step disponibili, con materia e debolezza. */
  function catalogo(): { k: string; t: string; m: string; w: number; dati: boolean }[] {
    const out: { k: string; t: string; m: string; w: number; dati: boolean }[] = [];
    for (const pk of Studio.pkStep()) for (const ma of pk.materie) for (const s of ma.sottostep) out.push({ k: s.k, t: s.titolo, m: ma.m, w: debolezza(s.k), dati: haDati(s.k) });
    return out;
  }
  const capienza = (o: OpzGen) => o.minArg > 0 ? Math.max(0, Math.min(4, Math.floor(o.ore * 60 / o.minArg))) : 0;

  /** Ordine degli argomenti: alternati tra materie; nel raffinamento (o se chiesto) prima i più deboli. */
  function ordina(o: OpzGen): { k: string; t: string; m: string; w: number; dati: boolean }[] {
    const cat = new Map(catalogo().map(x => [x.k, x]));
    const lista = o.argomenti.map((k, i) => { const c = cat.get(k); return { k, t: c ? c.t : (o.testi || {})[k] || k, m: c ? c.m : 'TXT', w: c ? c.w : .5, dati: c ? c.dati : false, i }; });
    const gruppi = new Map<string, typeof lista>();
    for (const x of lista) { if (!gruppi.has(x.m)) gruppi.set(x.m, []); gruppi.get(x.m)!.push(x); }
    for (const g of gruppi.values()) g.sort((a, b) => o.deboliPrima ? b.w - a.w || a.i - b.i : a.i - b.i);
    const out: typeof lista = [], code = Array.from(gruppi.values());
    while (code.some(c => c.length)) for (const c of code) if (c.length) out.push(c.shift()!);
    return out;
  }

  /** Costruisce il piano. Non salva nulla. */
  function genera(o: OpzGen): { piano: PianoGen; fuori: string[]; avvisi: string[] } {
    const cap = capienza(o), avvisi: string[] = [];
    const giorni = new Map<string, GiornoPiano>();
    const metti = (d: string, v: VocePiano) => { if (!giorni.has(d)) giorni.set(d, { data: d, voci: [] }); giorni.get(d)!.voci.push(v); };
    // 1) giorni disponibili prima dell'esame
    const tutti: string[] = [];
    for (let d = o.inizio; d < o.esame; d = piu(d, 1)) if (o.giorniSett.includes(daDt(d).getDay())) tutti.push(d);
    let liberi = tutti.slice();
    // 2) coda: vigilia di riposo, ripasso finale
    if (o.riposo && liberi.length && liberi[liberi.length - 1] === piu(o.esame, -1)) { metti(liberi.pop()!, { k: 'RIPOSO', t: '😌 Riposo pre-esame', d: 'Niente teoria nuova: una passeggiata, formule a colpo d\'occhio, a letto presto.', speciale: true }); }
    // blocco 6: `finale` = giorni di CALENDARIO prima dell'esame (D−N…D−1, come Pianificatore.finestraFinale), non giorni di studio
    const iniFin = Pianificatore.finestraFinale(o.esame, o.finale).inizio, fin = liberi.filter(d => d >= iniFin);
    liberi = liberi.filter(d => d < iniFin);
    // fase 12 (27/11, come il Pianificatore): le ultime 2 simulazioni a D−6 e D−3 dentro la settimana finale (o il giorno di studio
    // prima), revisione degli errori il giorno di studio dopo (correzione ritardata [B]); con la finestra di 3 giorni resta solo D−3
    const simF: string[] = [], revF: string[] = [];
    for (const dm of [3, 6].slice(0, Math.min(2, o.simulazioni))) {
      const d = fin.filter(x => x <= piu(o.esame, -dm) && !simF.includes(x) && !revF.includes(x)).pop(), r = d ? fin.find(x => x > d && !simF.includes(x)) : undefined;
      if (d && r && !revF.includes(r)) { simF.unshift(d); revF.unshift(r); }
    }
    const altri = fin.filter(d => !simF.includes(d) && !revF.includes(d));
    altri.forEach((d, i) => metti(d, { k: 'FINALE-' + (altri.length - i), t: '📚 Settimana finale ' + (i + 1) + '/' + altri.length, d: 'Niente argomenti nuovi: quiz cumulativo, errori ricorrenti, tabelle e formule. Ripassi e flashcard di oggi.', speciale: true }));
    // 3) le altre simulazioni nella fase "prestazione" (ultimo 40% dei giorni rimasti), ognuna seguita dalla revisione
    const sim: string[] = [], nPre = o.simulazioni - simF.length;
    if (nPre > 0 && liberi.length > 4) {
      const da = Math.floor(liberi.length * .6), span = liberi.length - da;
      for (let i = 0; i < nPre; i++) { const idx = da + Math.floor((i + 1) * span / (nPre + 1)) - 1; if (idx >= 0 && idx < liberi.length && !sim.includes(liberi[idx])) sim.push(liberi[idx]); }
      liberi = liberi.filter(d => !sim.includes(d));
    }
    const nSim = sim.length;
    sim.concat(simF).forEach((d, i) => metti(d, { k: 'SIM-' + (i + 1), t: '⏱ Simulazione ' + (i + 1) + (i >= nSim ? ' (D−' + tra(d, o.esame) + ')' : ''), d: 'A tempo, come all\'esame: si apre nell\'app (domande e minuti a scelta) o da Drive. Domani la revisione degli errori.', speciale: true }));
    revF.forEach((d, i) => metti(d, { k: 'REV-' + (nSim + i + 1), t: '🔎 Revisione simulazione ' + (nSim + i + 1), d: 'Rifai le domande sbagliate della simulazione di ieri; poi ripassi e flashcard di oggi.', speciale: true }));
    // 4) riserve: un giorno ogni N giorni utili resta vuoto (assorbe i ritardi)
    if (o.riservaOgni > 1) {
      const ris = liberi.filter((_d, i) => (i + 1) % o.riservaOgni === 0);
      ris.forEach((d, i) => metti(d, { k: 'RISERVA-' + (i + 1), t: '🛟 Riserva', d: 'Recupera i ritardi; se sei in pari, ripassi e flashcard.', speciale: true }));
      liberi = liberi.filter(d => !ris.includes(d));
    }
    // 5) posti per gli argomenti: revisione della simulazione il giorno utile dopo (occupa 1 posto)
    const posti = new Map<string, number>(liberi.map(d => [d, cap]));
    sim.forEach((s, i) => {
      const d = liberi.find(x => x > s && posti.get(x)! > 0);
      if (!d) { avvisi.push('Revisione della simulazione ' + (i + 1) + ' senza un posto nel calendario.'); return; }
      metti(d, { k: 'REV-' + (i + 1), t: '🔎 Revisione simulazione ' + (i + 1), d: 'Rifai le domande sbagliate, annota l\'errore.', min: o.minArg, speciale: true });
      posti.set(d, posti.get(d)! - 1);
    });
    // 6) primo giro (fase «basi»): distribuito in modo uniforme sul primo ~65% dei giorni utili, così
    //    restano giorni per il secondo giro e le simulazioni; se non basta, usa tutti i giorni a pieno carico.
    const ord = ordina(o), fuori: string[] = [], quando = new Map<string, string>();
    const nBasi = Math.max(1, Math.ceil(liberi.length * (o.secondoGiro || o.simulazioni ? .65 : 1)));
    const carico = Math.min(cap, Math.ceil(ord.length / nBasi));
    const limite = new Map<string, number>(liberi.map(d => [d, Math.min(posti.get(d)!, carico)]));
    let gi = 0;
    for (const x of ord) {
      while (gi < liberi.length && limite.get(liberi[gi])! <= 0) gi++;
      if (gi >= liberi.length) { gi = 0; for (const d of liberi) limite.set(d, posti.get(d)!); while (gi < liberi.length && limite.get(liberi[gi])! <= 0) gi++; }
      if (gi >= liberi.length) { fuori.push(x.k); continue; }
      metti(liberi[gi], { k: x.k, t: x.t, min: o.minArg, ...(x.m === 'TXT' ? { speciale: true, d: 'Argomento' } : {}) }); quando.set(x.k, liberi[gi]); posti.set(liberi[gi], posti.get(liberi[gi])! - 1); limite.set(liberi[gi], limite.get(liberi[gi])! - 1);
    }
    // 7) secondo giro sui deboli, distanziato di almeno 7 giorni (o 3 se manca spazio)
    if (o.secondoGiro) {
      const deboli = ord.filter(x => x.m !== 'TXT' && x.dati && x.w >= .4 && quando.has(x.k)).sort((a, b) => b.w - a.w);
      let saltati = 0;
      for (const x of deboli) {
        const primo = quando.get(x.k)!;
        const d = liberi.find(g => tra(primo, g) >= 7 && posti.get(g)! > 0) || liberi.find(g => tra(primo, g) >= 3 && posti.get(g)! > 0);
        if (!d) { saltati++; continue; }
        metti(d, { k: 'G2-' + x.k, t: '🔁 Secondo giro · ' + Studio.etichetta(x.k), d: 'Rifai le schede sbagliate di ' + x.t + ' (' + Math.round(x.w * 100) + '% debole).', min: o.minArg, speciale: true }); posti.set(d, posti.get(d)! - 1);
      }
      if (saltati) avvisi.push(saltati + ' secondi giri non entrano: aggiungi ore o giorni.');
    }
    // F3 (S9): se la settimana finale è lunga, dirlo: è spesso lei a togliere i giorni di studio
    const guadagno = o.finale > 3 ? fin.length - fin.filter(d => d >= Pianificatore.finestraFinale(o.esame, 3).inizio).length : 0;
    if (fuori.length) avvisi.push(fuori.length + ' argomenti non entrano prima dell\'esame: aumenta le ore, riduci le riserve o i minuti per argomento'
      + (guadagno > 0 ? '; oppure accorcia la settimana finale (oggi ' + fin.length + ' giorni senza argomenti nuovi: con 3, l\'emergenza, guadagni ' + guadagno + (guadagno === 1 ? ' giorno' : ' giorni') + ' di studio)' : '') + '.');
    if (!tutti.length) avvisi.push('Nessun giorno disponibile tra inizio ed esame.');
    const lista = Array.from(giorni.values()).sort((a, b) => a.data < b.data ? -1 : 1);
    lista.forEach((g, i) => g.n = i + 1);
    const piano: PianoGen = { formato: 'pacchetto-studio', versione: 1, tipo: 'piano', id: 'gen-' + uid(), modo: o.modo === 'raffinamento' ? 'raffinamento' : undefined, titolo: o.titolo,
      aggiornato: ymd(new Date()), giorniTeoria: lista.filter(g => g.voci.some(v => !v.speciale)).length,
      nota: 'Generato il ' + fmt(new Date(), { day: '2-digit', month: '2-digit' }) + ': ' + ord.length + ' argomenti, ' + carico + ' al giorno (massimo ' + cap + ')' + (o.deboliPrima ? ', prima i più deboli' : '') + '.',
      giorni: lista, generato: o, capienza: cap } as any;
    return { piano, fuori, avvisi };
  }
  function salva(p: PianoGen): void { Studio.importa(p, false, true); }   // K-17: creare o rigenerare è una scelta
  function elimina(id: string): void { Stato.elimina('pk-' + id); }
  return { debolezza, catalogo, capienza, ordina, genera, salva, elimina };
})();

// ---------- Procedura guidata ----------
function apriGeneratore(base?: Partial<OpzGen>, sostituisci?: string): void {
  // 06/12 (accorgimento 6, peso di app.js): la procedura guidata sta nel chunk generatore-ui.js
  void caricaMotoreStudio().then(caricaControlliSessione).catch(e => console.warn('Metodi del piano', e))
    .then(() => caricaChunk('generatore-ui.js', () => typeof apriGeneratoreUI !== 'undefined'))
    .then(() => apriGeneratoreUI(base, sostituisci), () => avviso('Il generatore di piani non si è caricato: controlla la connessione e riprova.'));
}

/** v0.57 (BP6 · T7-3): UN solo ingresso «＋ Crea piano» che offre le tre modalità (prima erano tre pulsanti sparsi). */
async function scegliPiano(): Promise<void> {
  // v0.58.6 (U5): tre voci in lingua comune, niente sigle; «dalle schede» solo se ci sono schede nei corsi.
  // 156 (redesign unslop): righe con icona, titolo e una riga di spiegazione; accento solo sulla consigliata (la data d'esame)
  const schede = tutteLeSchede().length > 0;
  const m = await chiedi('Crea piano', [
    { testo: 'Ho una data d’esame', valore: 'ai', ic: 'cal', consigliata: true, sotto: 'Materie, data e ore: studio e ripassi fino all’esame.' },
    { testo: 'Parto dall’indice del libro', valore: 'libro', ic: 'libro', sotto: 'Un libro della Biblioteca o l’indice incollato: argomenti con le pagine.' },
    ...(schede ? [{ testo: 'Uso le schede dei miei corsi', valore: 'gen', ic: 'carte', sotto: 'Mette in fila le schede che hai già nei corsi.' }] : [])]);
  if (m === 'gen') apriGeneratore(); else if (m === 'ai') PianiAI.apri(); else if (m === 'libro') PianiAI.apri(true);   // 04/12: un piano vero (prima creava un corso)
}

/** Senza piano: «＋ Crea piano». Con un piano: la nota di pausa e la riga dei piani AI («Prepara la giornata»);
 *  redesign Piano (14/12): le altre azioni stanno tutte nel menu unico di menuPiano(). */
function bottoniGeneratore(p?: PkPiano): HTMLElement | null {
  if (!p) return h('div.bottoni', null, h('button.btn', { onclick: () => scegliPiano() }, '＋ Crea piano'));
  const dove = studioNuovo() ? 'nel menu che si apre dal nome del piano.' : 'in «Gestisci».', nas = Studio.nascosto(p.id), ai = PianiAI.eAI(p), riga = PianiAI.bottoni(p);
  return nas || riga ? h('div', null, nas ? h('div.tenue.piccolo', null, ai ? '⏸ Piano in pausa: non compare in Oggi, nel calendario, nei ritardi e nei ripassi. «▶ Riprendi il piano» è ' + dove : '🙈 Piano nascosto: non compare in Oggi, nel calendario, nei ritardi e nei ripassi. «Mostra di nuovo» è ' + dove) : null, riga ? h('div.bottoni', null, riga) : null) : null;
}
/** Redesign Piano (14/12, scelta dell'utente «tutte nel ⋯ unico»): un solo menu «Gestisci» per ogni tipo di piano
 *  (prima: 2-5 pulsanti per i piani dalle schede e generati, un menu a parte per i piani AI). Ripianifica sta nel righello. */
const menuPiano = (p: PkPiano): HTMLElement => tendina('Gestisci ▾', () => vociPiano(p), 'Altre azioni del piano');
/** Le stesse voci, in «Studio unico», stanno nel menu sul nome del piano (22/12). */
function vociPiano(p: PkPiano): VoceTendina[] {
    const gen = /^gen-/.test(p.id) ? p as PianoGen : null, nas = Studio.nascosto(p.id), ai = PianiAI.eAI(p);
    return [{ testo: '＋ Crea piano', azione: () => scegliPiano() }, { testo: 'Preparazione del piano', azione: () => apriPreparazione(p) },
      ...(ai ? PianiAI.voci(p) : [
        nas || Studio.pkPiani().length > 1 ? { testo: nas ? '👁 Mostra di nuovo' : '🙈 Nascondi', azione: () => { Studio.nascondiPiano(p.id, !nas); disegna(); } } : null,
        gen ? { testo: '↻ Rigenera con i dati di oggi', azione: () => apriGeneratore({ ...gen.generato, inizio: gen.generato.inizio < ymd(new Date()) ? ymd(new Date()) : gen.generato.inizio, argomenti: gen.generato.argomenti.filter(k => /^TXT-/.test(k) || !Studio.stepFatto(k, gen)) }, gen.id) } : null,
        Stato.prendi('pk-' + p.id) ? { testo: '🗑 Elimina il piano', pericolo: true, azione: async () => {
          if (await chiedi('Eliminare «' + p.titolo + '»?', [{ testo: 'Elimina il piano', valore: 'si', pericolo: true }],
            'Rimuovi solo il piano. Le schede fatte e i punteggi restano.') !== 'si') return;
          if (Studio.nascosto(p.id)) Studio.nascondiPiano(p.id, false);
          Generatore.elimina(p.id); UI.studioPiano = ''; UI.pianoScorso = false; disegna();
        } } : null])];
}
