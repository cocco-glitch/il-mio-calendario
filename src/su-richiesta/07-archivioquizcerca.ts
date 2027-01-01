// 07-archivioquizcerca.ts — U-030 (R8): Cerca › Domande su tutti gli archivi, nel chunk archivio-quiz.js (al primo «Cerca»).
// Fonti: archivi sul dispositivo (ArchivioQuiz.locali, anche le domande da rivedere), banca pubblicata (indice studio/banca/testi.json
// scritto dal build: id, scheda, testo; 104 KB gzip scaricati alla prima ricerca) e coda di generazione (solo se il suo database esiste).
// Scouting docs/scouting/2026-12-10-cerca-domande.md: la domanda si apre da sola nel motore con la risposta nascosta (pratica di
// recupero [A]); «Mostra la risposta» resta nel tocco prolungato. Statistiche per domanda sì, punteggio del quiz d'origine no;
// coda e domande da rivedere in prova (senza statistiche: non sono ancora domande buone). Solo testo locale, nessuna AI.
// I2: anche gli errori dei quiz HTML (record 'domanda', aperti con la scheda di Studio › Errori) e le domande AI da approvare ('propq',
// aperte nella loro coda «Da approvare»); un errore già trovato altrove con lo stesso testo e la stessa scheda non si ripete.

const ArchivioCerca = (() => {
  const MAX = 8, TETTO = 30;
  const NOMI: Record<OrigineQ, string> = { miei: 'Miei', importato: 'Importato', aggiunta: 'Aggiunta', banca: 'Banca', coda: 'In coda', errore: 'Errore', proposta: 'Da approvare' };
  let indice: Promise<[string, string, string][]> | null = null;
  const indiceBanca = () => indice ??= fetch('studio/banca/testi.json').then(r => r.ok ? r.json() : []).then(a => Array.isArray(a) ? a : [])
    .catch(e => { console.warn('ArchivioCerca: indice della banca non disponibile', e); indice = null; return []; });

  /** Domande pronte dei lavori della coda non ancora diventati un quiz (quelli innestati stanno già nei quiz creati in app). */
  async function coda(): Promise<VoceQ[]> {
    try { if (indexedDB.databases && !(await indexedDB.databases()).some(d => d.name === 'imc-coda-quiz')) return []; }   // CodaQuiz.NOME_DB: senza coda non si scaricano gli strumenti
    catch (e) { console.warn('ArchivioCerca: elenco dei database non disponibile', e); }
    await caricaStrumentiQuiz();
    const out: VoceQ[] = [];
    for (const l of await CodaQuiz.lista(CodaQuiz.accountAttuale())) if (l.sorgente.tipo !== 'qcreato' && !l.innestoId)
      for (const d of CodaQuizQualita.domandeProva(l)) out.push({ d, origine: 'coda', sk: d.sk, titolo: String(l.specifica.argomento || l.specifica.materia || 'Coda dei quiz'), lavoro: l.id });
    return out;
  }

  // memo_derivati: il testo normalizzato si calcola una volta per testo, non a ogni tasto (≈ 4.000 domande della banca)
  const NORM = new Map<string, string>();
  const nn = (s: string) => { let r = NORM.get(s); if (r === undefined) { r = norm(s); NORM.set(s, r); } return r; };

  async function trova(q: string): Promise<VoceQ[]> {
    const out: VoceQ[] = [], visti = new Set<string>(), ok = (s: unknown) => typeof s === 'string' && nn(s).includes(q);
    const nascoste = new Set(Stato.tutti<ModQ>('modq').filter(m => m.nascosta && !m.deleted).map(m => m.sk + '|' + m.qid));
    const metti = (v: VoceQ) => { const k = v.sk + '|' + v.d.id; if (!visti.has(k) && !nascoste.has(k) && ok(v.d.q)) { visti.add(k); out.push(v); } };
    ArchivioQuiz.locali(true).forEach(metti);
    for (const [id, sk, t] of await indiceBanca()) if (ok(t)) { const x = trovaScheda(sk); if (x) metti({ d: { id, sk, q: t } as DomB, origine: 'banca', sk, titolo: x.s.titolo }); }
    (await coda().catch(e => { console.warn('ArchivioCerca: coda non letta', e); return [] as VoceQ[]; })).forEach(metti);
    for (const p of AIGen.proposte()) metti({ d: { ...(p.campi as DomB), id: p.id, sk: p.sk }, origine: 'proposta', sk: p.sk, titolo: p.titolo });
    const testi = new Set(out.map(v => v.sk + '|' + nn(v.d.q)));
    for (const x of Domande.tutte()) if (!x.deleted && !testi.has(x.schedaId + '|' + nn(x.q)))
      metti({ d: { id: x.id, sk: x.schedaId, q: x.q, show: x.giusta, e: x.spieg || '' } as DomB, origine: 'errore', sk: x.schedaId, titolo: x.titolo });
    return out;
  }

  /** La domanda intera (la banca nell'indice ha solo il testo) con le immagini e la scheda, se c'è. */
  async function completa(v: VoceQ): Promise<{ d: DomB; imm: Record<string, string>; t: ReturnType<typeof trovaScheda> } | null> {
    const t = trovaScheda(v.sk);
    if (v.origine !== 'banca') return { d: { ...v.d, sk: v.d.sk || v.sk }, imm: {}, t };
    if (!t) return null;
    const b = await Banca.scheda(t.pk, t.m, t.micro, t.s), d = b.domande.find(x => x.id === v.d.id);
    return d ? { d, imm: b.immagini, t } : null;
  }
  const fallita = (e: unknown) => { avviso((e as Error)?.message || 'Domanda non disponibile.', 6000); return null; };

  /** Apre la sola domanda nel motore: id di scheda proprio («cerca-…»), così il quiz d'origine non riceve un tentativo. */
  async function apri(v: VoceQ): Promise<void> {
    if (v.origine === 'proposta') { AIGen.coda(v.sk); return; }
    const e = v.origine === 'errore' ? Stato.prendi<Domanda>(v.d.id) : null;
    if (e) { foglio({ titolo: 'Domanda sbagliata', corpo: vocErrore(e) }); return; }
    const c = await completa(v).catch(fallita); if (!c) { avviso('Domanda non più disponibile.'); return; }
    const prova = v.origine === 'coda' || !!v.daRivedere, d = c.d, qc = Stato.prendi<QCreato>(v.sk);
    const pk = c.t ? c.t.pk : { tipo: 'step', id: 'cerca', step: 0, titolo: '', aggiornato: '', risorse: { libri: {}, quiz: {} }, materie: [] } as unknown as PkStep;
    const s = { k: 1, n: 1, tipo: 'P', problemi: false, pagine: '', quizFile: '', ...(c.t ? c.t.s : {}), id: 'cerca-' + d.id, titolo: v.titolo } as SchedaS;
    void QuizApp.apri(pk, c.t ? c.t.m : qc?.materia || 'Quiz', c.t ? c.t.micro : v.titolo, s, () => [d], { statiche: true, prova, immagini: c.imm,
      occh: '🔎 Domanda trovata · ' + NOMI[v.origine] + (prova ? ' · senza statistiche' : ''), titolo: v.titolo, chiudi: () => vai('cerca') });
  }
  async function risposta(v: VoceQ): Promise<void> {
    const c = await completa(v).catch(fallita); if (!c) return;
    const d = c.d, giusta = d.t === 'mcq' && d.o ? d.o[0] : d.show || (d.a || [])[0] || (d.sequenzaOk || []).join(' → ') || '';
    foglio({ titolo: 'Risposta', corpo: h('div.modulo', null, h('p', null, h('strong', null, d.q)), h('p', null, '✓ ' + giusta),
      ...(Array.isArray(d.e) ? d.e : [d.e]).filter(Boolean).map(x => h('p.tenue.piccolo', null, String(x)))) });
  }
  /** Tocco prolungato: scorciatoie a funzioni che esistono anche altrove (regola ⭐ dei tasti multifunzione). */
  function voci(v: VoceQ): (VoceLungo | null)[] {
    const qc = v.origine === 'miei' ? ArchivioQuiz.quiz(v.sk) : null, t = !qc && v.origine !== 'coda' ? trovaScheda(v.sk) : null;
    if (v.origine === 'proposta') return [{ t: 'Apri le domande da approvare', sotto: v.titolo, ic: 'dx', f: () => void apri(v) }, { t: 'Mostra la risposta', ic: 'note', f: () => void risposta(v) }];
    return [{ t: 'Rispondi', sotto: 'la risposta resta nascosta', ic: 'studio', f: () => void apri(v) },
      { t: 'Mostra la risposta', ic: 'note', f: () => void risposta(v) },
      qc ? { t: 'Apri il quiz intero', sotto: v.titolo, ic: 'dx', f: () => CreaQuiz.apri(qc, () => vai('cerca')) } : null,
      t ? { t: 'Apri la scheda', sotto: v.titolo, ic: 'dx', f: () => apriScheda(t.pk, t.m, t.micro, t.s) } : null,
      v.origine === 'coda' ? { t: 'Apri la coda dei quiz', ic: 'dx', f: () => CodaQuizUI.apri({ riapri: vuoleRami() }) } : null];
  }

  /** Sezione «Domande» di Cerca (q già normalizzata), o null se niente. */
  async function sezione(q: string): Promise<HTMLElement | null> {
    const l = await trova(q); if (!l.length) return null;
    const riga = (v: VoceQ) => lungo(h('button.voce-lista', { onclick: () => void apri(v) }, h('span.voce-corpo', null,
      h('span.voce-titolo', null, String(v.d.q).slice(0, 120)), h('span.voce-sotto', null, NOMI[v.origine] + (v.daRivedere ? ' · da rivedere' : '') + ' · ' + v.titolo))), () => voci(v), 'Domanda');
    const lista = h('div', null, ...l.slice(0, MAX).map(riga)), n = Math.min(l.length, TETTO);
    if (n > MAX) lista.append(h('button.btn-testo', { type: 'button', onclick: (e: Event) => { (e.currentTarget as HTMLElement).replaceWith(...l.slice(MAX, n).map(riga)); } }, 'Mostra altre ' + (n - MAX)));
    return h('div', { 'data-cerca-domande': '' }, scheda('Domande · ' + l.length, lista));
  }
  return { trova, sezione, apri, risposta };
})();
