// 07-freddo.ts — Prova a freddo (v0.14, tattica T6 "effetto pretest").
//
// Prima di studiare uno step nuovo (nessuna prioritaria fatta) si fa la PRIMA scheda prioritaria
// senza aver letto niente. Il risultato NON è il punteggio della scheda, non entra nei ripassi né nelle
// statistiche: si salva a parte (record 'pretest', id 'pre-<k>'). Provare a rispondere prima, anche
// sbagliando, migliora quanto si impara dopo. Quando poi la stessa scheda si fa "sul serio", l'avviso
// mostra il confronto (es. "prova a freddo 40% → 85%").

interface Pretest extends Rec { type: 'pretest'; k: string; schedaId: string; data: string; pct: number; giuste?: number | null; totale?: number | null; }

const Freddo = {
  /** 22/12: nel piano intelligente la prova è dell'unità, non della singola voce: vale per tutte le parti di L1 e dopo «Ricalcola», che cambia le chiavi. */
  rec(k: string): Pretest | undefined {
    const r = Stato.prendi<Pretest>('pre-' + k), u = unitaVoce(k); if (r && !r.deleted) return r;
    return u ? Stato.tutti<Pretest>('pretest').find(x => !x.deleted && unitaVoce(x.k) === u) : undefined;
  },
  /** Piano intelligente: si propone una volta per unità, sulla prima voce di L1 e finché nessuna parte è stata studiata (dopo non è più «a freddo»):
   *  né voci fatte, né minuti di timer sull'unità, né la sua lezione aperta (R5, 22/12). */
  daFare(p: PkPiano, v: VocePianoAI): boolean {
    if (v.livelloCognitivo !== 1 || v.isRipassoFSRS || Freddo.rec(v.k)) return false;
    const u = unitaVoce(v.k), sua = (k?: string) => !!u && unitaVoce(k) === u;
    if (Stato.tutti<Sessione>('sessione').some(s => s.minuti > 0 && sua(s.k)) || Stato.tutti<LezioneRec>('lezione').some(z => !!z.schermate?.length && sua(z.piano))) return false;
    const l = (p as PkPianoAI).giorni.flatMap(g => g.voci).filter(x => x.uid === v.uid && x.livelloCognitivo === 1 && !x.isRipassoFSRS);
    return l[0]?.k === v.k && !l.some(x => Studio.stepFatto(x.k, p));
  },
  /** Lo step si presta alla prova a freddo: ha prioritarie e nessuna è ancora fatta. */
  possibile(k: string): boolean {
    const t = Studio.trovaSotto(k); if (!t) return false;
    const P = Studio.schedeDi(t.sub).filter(x => x.tipo === 'P');
    return P.length > 0 && !P.some(x => Studio.fatta(x.id));
  },
  scheda(k: string): SchedaS | null { const t = Studio.trovaSotto(k); return t ? Studio.schedeDi(t.sub).find(x => x.tipo === 'P') || null : null; },
  /** Testo di confronto per l'avviso quando la scheda della prova a freddo viene fatta sul serio. */
  confronto(schedaId: string, pct: number): string {
    // allineamento 2 (17/12): un quiz creato dal piano AI si confronta con la prova a freddo della sua unità (chiave «…~uid~L1»)
    const t = trovaScheda(schedaId), q = t ? undefined : Stato.prendi<QCreato>(schedaId), u = q && ArchivioQuiz.uidDi(q),
      r = t ? Freddo.rec(t.k) : u ? Stato.tutti<Pretest>('pretest').find(x => !x.deleted && unitaVoce(x.k).endsWith('~' + (q!.pianoId || '').replace(/^ai-/, '') + '~' + u)) : undefined;   // 22/12: anche il piano, «U1» c'è in tutti
    if (!r || t && r.schedaId !== schedaId) return '';
    const d = pct - r.pct;
    return ' · a freddo era ' + r.pct + '% (' + (d >= 0 ? '+' : '') + d + ')';
  },
};

async function avviaProvaAFreddo(k: string): Promise<void> {
  const t = Studio.trovaSotto(k), s = Freddo.scheda(k);
  if (!t || !s) return;
  const micro = (t.sub.microstep.find(m => m.schede.some(x => x.id === s.id)) || { n: '' }).n;
  const ok = await chiedi('Prova a freddo · ' + Studio.etichetta(k), [{ testo: 'Inizia la prova', valore: 'si' }],
    'Fai la scheda «' + s.titolo + '» SENZA aver studiato: rispondi d\'istinto. Non cambia i punteggi: serve a fissare meglio le risposte quando poi studi.');
  if (!ok) return;
  const salva = (d: RisultatoQuiz) => {
    if (d.errori) return;
    const r: Pretest = { id: 'pre-' + k, type: 'pretest', updatedAt: 0, k, schedaId: s.id, data: ymd(new Date()), pct: d.pct, giuste: d.giuste, totale: d.totale };
    Stato.salva(r);
    avviso('🧊 Prova a freddo: ' + d.pct + '%. Non conta: ora studia lo step. Alla fine rifai questa scheda e guarda quanto sei migliorato.', 10000);
    spuntaFreddo(k);
  };
  // U-073 (R8): con le domande già nell'app (banca pubblicata, copia locale, pacchetto) la prova si fa in QuizApp, senza
  // Google; in modo prova (niente statq, tentativo o carte) e a correzione finale. Solo una scheda che esiste soltanto come
  // quiz HTML su Drive passa dal quiz di Drive.
  let locali = false;
  try { locali = (await Banca.scheda(t.pk, t.mat.m, micro, s, true)).domande.length > 0; } catch (_) { /* solo su Drive */ }
  if (locali) void QuizApp.apri(t.pk, t.mat.m, micro, s, undefined, { occh: '🧊 Prova a freddo · ' + Studio.etichetta(k) + ' · non conta', titolo: s.titolo,
    modo: 'esame', prova: true, fine: salva, chiudi: () => disegna() });
  else apriQuiz(t.pk, t.mat.m, micro, s, salva);
}

/** U-073 I2: la voce «Prova a freddo» dello step nella sessione aperta si spunta da sola, qualunque sia la strada della prova. */
function spuntaFreddo(k: string): void {
  const sx = sessioneAperta(), i = sx ? sx.voci.findIndex(v => v.tipo === 'freddo' && v.k === k && !v.fatto && !v.esclusa) : -1;
  if (i < 0) return;
  void caricaMotoreStudio().then(() => StudiaOra.segnaFatto(i)).catch(e => console.warn('Prova a freddo: spunta della sessione', e));
}


/** Riga nella scheda del sotto-step: pulsante o risultato. */
function rigaFreddo(k: string): HTMLElement | null {
  const r = Freddo.rec(k);
  if (r) return h('div.tenue.piccolo', null, '🧊 Prova a freddo del ' + r.data.slice(8) + '/' + r.data.slice(5, 7) + ': ' + r.pct + '%' + (r.giuste != null ? ' (' + r.giuste + '/' + r.totale + ')' : ''));
  if (!Freddo.possibile(k)) return null;
  return h('div.bottoni', null, h('button.btn.neutro', { onclick: () => avviaProvaAFreddo(k) }, '🧊 Prova a freddo (prima di studiare)'));
}

/** 17/12 (scheda 2026-12-17-ordine-strumenti-nel-piano.md, blocco B): prova a freddo dell'unità di un piano AI, dalla voce L1 prima di
 *  leggere. 5 domande sparse fra quelle già pronte dell'unità (nessuna chiamata AI), in modo prova: niente punteggi, tentativi né carte.
 *  Il record 'pretest' ha la chiave della voce; senza domande pronte si propone «Prepara la giornata», che le crea. */
/** Le domande già pronte dell'unità (quiz creati dal piano per la stessa voce o la stessa unità, o dal piano di prima se è stato rifatto); anche per «Adesso» (allineamento 1, 17/12). */
const quizUnita = (p: PkPiano, v: VocePianoAI) => CreaQuiz.tutti().filter(r => (r.pianoId === p.id ? r.voceId === v.k || !!v.uid && ArchivioQuiz.uidDi(r) === v.uid : !!v.uid && quizRifatto(r) === p.id.replace(/^ai-/, '') + '~' + v.uid) && r.domande.length);
async function freddoPiano(p: PkPiano, v: VocePianoAI): Promise<void> {
  const qs = quizUnita(p, v),
    tutte = [...new Map(qs.flatMap(r => r.domande).map(d => [d.id + d.q, d])).values()], n = Math.min(5, tutte.length), d = Array.from({ length: n }, (_, i) => tutte[Math.floor(i * tutte.length / n)]);
  if (!n) { avviso('Per la prova a freddo servono le domande dell’unità: preparale prima, poi riprova.', 8000, undefined, [{ testo: 'Prepara', fn: () => conGiornata(p.id, 'oggi') }]); return; }
  if (!await chiedi('Prova a freddo', [{ testo: 'Inizia', valore: 'si' }], n + ' domande prima di leggere: rispondi d’istinto. Non cambia i punteggi: aiuta a fissare le risposte quando poi studi.')) return;
  const r = qs[0], s = { id: r.id, k: 1, n: 1, titolo: r.titolo, tipo: 'P', problemi: false, pagine: '', quizFile: '' } as SchedaS;
  void QuizApp.apri({ tipo: 'step', id: 'qc', step: 0, titolo: '', aggiornato: '', risorse: { libri: {}, quiz: {} }, materie: [] } as unknown as PkStep, r.materia, r.titolo, s, () => d,
    { statiche: true, modo: 'esame', prova: true, occh: 'Prova a freddo · non conta', titolo: v.t, chiudi: () => disegna(),
      fine: (x: RisultatoQuiz) => { if (x.errori) return; Stato.salva({ id: 'pre-' + v.k, type: 'pretest', updatedAt: 0, k: v.k, schedaId: r.id, data: ymd(new Date()), pct: x.pct, giuste: x.giuste, totale: x.totale } as Pretest);
        avviso('Prova a freddo: ' + x.pct + '%. Non conta: ora leggi le pagine dell’unità.', 8000); spuntaFreddo(v.k); } });
}
