// D3 (03/12/2026) pilota del quiz, nato in direzione B «Vivace» (ritirata il 13/12/2026: aspetto dai token di A) con le luci di C. Sempre attivo dal 19/12 (tolto l'interruttore di Lettura).
// Solo UI: legge lo stato del quiz e lo decora dopo ogni disegno; mai logica di quiz, correzione, FSRS o salvataggio.
// §5: niente punti né XP, solo la serie «sicuro e giusto» e i «+N giorni» del ripasso. In Esame (prima della consegna) nessun esito.
const QuizPilota = (() => {
  const festeggiate = new WeakMap<VoceQuiz, number>(), memoria = new WeakMap<VoceQuiz, string>();
  const fatta = (x: VoceQuiz) => x.picked !== null && !x.daConf;
  /** Etichetta di memoria della domanda com'era all'inizio della visita (dopo la risposta FSRS la cambia). */
  function etichetta(x: VoceQuiz): string {
    let e = memoria.get(x);
    if (!e) {
      const s = Stato.prendi<StatQ>('sq-' + x.d.id), n = s && !s.deleted ? s.neuro : undefined;
      e = !s || s.deleted || !s.n ? 'Nuova' : !n ? 'Già vista' : n.due <= ymd(new Date()) ? 'Da ripassare' : n.iv >= 21 ? 'Consolidata' : 'In apprendimento';
      memoria.set(x, e);
    }
    return e;
  }
  /** Serie attuale e migliore di risposte date con certezza 3 e giuste, nell'ordine del quiz. */
  function serie(P: VoceQuiz[]): [number, number] {
    let ora = 0, max = 0;
    for (const x of P) if (fatta(x)) { ora = x.cert === 3 && x.ok ? ora + 1 : 0; max = Math.max(max, ora); }
    return [ora, max];
  }
  const pillola = (n: number, nome: string) => h('span.pillola-serie', { 'data-pilota': '1', role: 'img', 'aria-label': nome + ': ' + n },
    h('span.pillola-serie-fiamma'), String(n));
  function disegna(root: HTMLElement, s: StatoQuiz, r: SessioneQuizRec): void {
    // N59 (27/12): col layout a rami il risultato diventa una mappa; il pezzo si chiede alla prima domanda, così alla fine c'è già
    if (vuoleRami()) void caricaChunk('rami.js', () => typeof Rami !== 'undefined').then(() => caricaChunk('finequiz-rami.js', () => typeof FineRami !== 'undefined')).then(() => FineRami.disegna(root, s, r.dati.domande.length), () => undefined);
    const app = root.querySelector<HTMLElement>('.qz-app'); if (!app) return;
    app.querySelectorAll('[data-pilota]').forEach(e => e.remove());
    const nascondi = s.mq === 'esame' && !s.consegnato, [ora, max] = serie(s.P);
    if (s.finito) {
      if (nascondi) return;
      const padr = s.P.filter(x => x.caso === 'padronanza').length, giorni = s.P.map(x => x.srs?.iv || 0).filter(Boolean);
      const voci = [['Serie sicura migliore', max], ['Padronanze', padr], ['Giorni al ripasso più lontano', giorni.length ? '+' + Math.round(Math.max(...giorni)) : '—']];
      const c = app.querySelector('.qz-carta'); c?.classList.add('qz-pilota');
      const tr = h('div.qz-traguardi', { 'data-pilota': '1', role: 'group', 'aria-label': 'Traguardi del quiz' },
        ...voci.map(([t, v]) => h('div.qz-traguardo', null, h('b', null, String(v)), h('span', null, String(t)))));
      // redesign 15/12: prima il punteggio, poi i traguardi (prima stavano sopra e il «2 / 3» finiva a metà schermo)
      const liv = c?.querySelector('.qz-livelli'); if (liv) liv.before(tr); else c?.prepend(tr);
      return;
    }
    const x = s.P[s.cur]; if (!x) return;
    const carta = app.querySelector<HTMLElement>('.qz-carta'); carta?.classList.add('qz-pilota');
    if (carta && root.dataset.pilotaCur !== String(s.cur)) { root.dataset.pilotaCur = String(s.cur); carta.classList.add('qz-entra'); }
    if (s.mq === 'neuro' && !nascondi) app.querySelector('.qz-stat > span')?.append(' ', pillola(ora, 'Serie di risposte sicure e giuste'));
    app.querySelector('.qz-qtesta')?.append(h('span.qz-memoria', { 'data-pilota': '1' }, etichetta(x)));
    if (!fatta(x) || nascondi) return;
    if (x.ok) {
      // 14/12: il quiz ridisegna due volte nello stesso istante; il premio resta «nuovo» per 200 ms dal primo disegno (prima il secondo lo spegneva)
      const iv = x.srs ? Math.max(1, Math.round(x.srs.iv)) : 0, t0 = festeggiate.get(x) ?? performance.now(), nuova = performance.now() - t0 < 200; festeggiate.set(x, t0);
      const premio = h('div.qz-premio' + (nuova ? '.qz-nuovo' : ''), { 'data-pilota': '1', role: 'status' },
        h('b.qz-premio-giorni', null, iv ? '+' + iv + (iv === 1 ? ' giorno' : ' giorni') : 'Giusta'),
        h('span', null, iv ? 'Prossimo ripasso tra ' + iv + (iv === 1 ? ' giorno' : ' giorni') : 'Senza certezza dichiarata il ripasso non cambia'),
        ...(x.cert === 3 && ora > 1 ? [pillola(ora, 'Serie sicura')] : []));
      // 14/12 effetti: il premio nuovo sale dal basso e il «+N» conta fino al valore (solo la prima volta)
      const gb = premio.querySelector<HTMLElement>('.qz-premio-giorni'); if (nuova && iv > 1 && gb) conta(gb, iv, k => '+' + k + ' giorni');
      app.querySelector('.qz-opz, .qz-fill, .qz-seq, .qz-abb')?.after(premio);
      return;
    }
    // Errore: feedback sobrio; la spiegazione dalle fonti la apre il quiz stesso (D3, K-21), non più un clic simulato qui
  }
  /** «Evidenzia selezione»: le parole scelte nella domanda diventano un tratto evidenziato, unito a quelli che tocca. false = niente da evidenziare, già detto. (24/12: da quiz-sessione.js, che è al tetto.) */
  function evidenzia(root: HTMLElement | null, x?: VoceQuiz): boolean {
    const p = root?.querySelector('.qz-domanda'), sel = window.getSelection();
    if (!p || !sel?.rangeCount || sel.isCollapsed || !x) { avviso('Seleziona prima le parole nella domanda.'); return false; }
    const range = sel.getRangeAt(0);
    if (!p.contains(range.startContainer) || !p.contains(range.endContainer)) { avviso('Seleziona solo il testo della domanda.'); return false; }
    const prima = document.createRange(); prima.selectNodeContents(p); prima.setEnd(range.startContainer, range.startOffset);
    const da = prima.toString().length, a = da + range.toString().length;
    x.evidenze = [...(x.evidenze || []), { da, a }].sort((u, v) => u.da - v.da).reduce<{ da: number; a: number }[]>((v, t) => {
      const fine = v[v.length - 1]; if (fine && t.da <= fine.a) fine.a = Math.max(fine.a, t.a); else v.push({ ...t }); return v;
    }, []);
    sel.removeAllRanges(); return true;
  }
  return { evidenzia, disegna };
})();
