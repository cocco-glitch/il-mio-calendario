// 07-legami.ts — 24/12/2026 (N53, pezzo 1, ok dell'utente; chunk legami.js, tetto 3 KB): a quali argomenti dei piani serve una fonte della Biblioteca.
// Il confronto lo fa Abbina (07-abbina.ts, 0 token). Una regola prudente perde 4 argomenti su 10: per questo si dice «non ho trovato», mai «non c'è».
// Il piano non si tocca: il risultato sta in un record a parte per piano e fonte, uguale su ogni dispositivo perché dipende solo dai testi.
// L'elenco degli argomenti e il riepilogo dopo un'aggiunta sono in 07-bibliotecaviste.ts, caricato insieme. Test: legami.py, abbina.mjs.
interface LegameRec extends Rec { type: 'legame'; piano: string; fonte: string; firma: string; /** 'en' o 'it' = la lingua della fonte, diversa da quella del libro del piano */ esito: 'si' | 'no' | 'en' | 'it' | 'immagini'; /** unità del piano → pagine della fonte (numeri del libro) */ u: Record<string, number[]> }
type RigaLegame = { t: string; l: LibroRec; n: number[]; k: string };
const Legami = (() => {
  type Arg = ReturnType<typeof Abbina.argomento>;
  const id = (p: PkPianoAI, l: LibroRec) => 'lg-' + p.id + '-' + l.id, vivi = () => Stato.tutti<LibroRec>('libro').filter(l => l.pdf?.some(f => f.id));
  const piani = (l: LibroRec) => (Studio.pkPiani() as PkPianoAI[]).filter(p => p.unita?.length && p.vincoliAI && stessaMateria(p.vincoliAI.materiaCodice, l.materia) && p.vincoliAI.dataTarget >= ymd(new Date()));
  /** Una fonte vale per un piano solo se la sua materia è quella del piano e non sta nella cartella di un'altra: nel dubbio resta fuori, e la materia non si cambia da soli. */
  const per = (l: LibroRec) => Cartelle.altra(l) ? [] : piani(l);
  /** I libri del piano: non si collegano a sé stessi. */
  const suoi = (p: PkPianoAI) => [...new Set([...p.vincoliAI.sorgentiDriveIds.map(x => pdfDelLibro(x)?.l), ...p.unita.map(u => fonteUnita(p, u)?.l)])].filter((x): x is LibroRec => !!x);
  /** 1 = versione del metodo: se Abbina cambia, cambia anche questo numero e i legami si rifanno. */
  const firma = (p: PkPianoAI, ls: LibroRec[]) => impronta(JSON.stringify([1, p.unita.map(u => [u.uid, u.titolo, u.fileId, u.pagine, u.concettiChiave]), ls.map(x => x.pdf.map(f => [f.id, f.versione || f.driveModificato, f.segmentoDa]))]));
  /** Perché un legame non si può calcolare qui: non si salva, un altro dispositivo può averne il testo. */
  const manca = new Map<string, { f: string; che: Manca; t: number }>(), base = new Map<string, { v: Arg[]; che: Manca }>();
  async function argomenti(p: PkPianoAI, S: LibroRec[], apri: boolean): Promise<{ v: Arg[]; che: Manca }> {
    const k = firma(p, S) + apri, g = base.get(k), I = new Map<string, IndiceLibro | null>(), v: Arg[] = []; let che = 'libro' as Manca; if (g) return g;
    base.clear(); await caricaMotoreStudio();   // un piano alla volta in memoria
    for (const u of p.unita) {
      const x = fonteUnita(p, u); if (!x || !(x.da > 0)) continue;
      if (!I.has(x.l.id)) { const t = await LetturaPdf.testo(x.l, apri); if (typeof t === 'string') che = t === 'fermo' || che === 'saltato' ? 'saltato' : 'muto'; I.set(x.l.id, typeof t === 'string' ? null : await Abbina.indice(t)); }
      const i = I.get(x.l.id); await Abbina.respiro(); if (i) v.push(Abbina.argomento(i, u, Array.from({ length: x.a - x.da + 1 }, (_, j) => x.base + x.da + j)));
    }
    const o = { v, che }; base.set(k, o); return o;
  }
  type Fare = { p: PkPianoAI; S: LibroRec[]; k: string; f: string };
  /** I piani con cui questa fonte è ancora da confrontare. */
  const daFare = (l: LibroRec): Fare[] => per(l).map(p => { const S = suoi(p); return { p, S, k: id(p, l), f: firma(p, [l, ...S]) }; })
    .filter(({ S, k, f }) => { const m = manca.get(k); return !S.some(x => x.id === l.id) && Stato.prendi<LegameRec>(k)?.firma !== f && !(m?.f === f && Date.now() - m.t < 6e4); });
  async function uno(l: LibroRec, v: Fare[], apri: boolean): Promise<void> {
    let t: PaginaTestoIdx[] | Manca | undefined, B: IndiceLibro | undefined; const q = l.id; await caricaMotoreStudio();
    for (const { p, S, k, f } of v) {
      const no = (che: Manca) => manca.set(k, { f, che, t: apri ? Date.now() : 0 });
      t = t || await LetturaPdf.testo(l, apri); if (typeof t === 'string') { no(t); continue; }
      const r: LegameRec = { id: k, type: 'legame', updatedAt: 0, piano: p.id, fonte: q, firma: f, esito: 'immagini', u: {} };
      if (t.some(x => x.testo.trim().length > 50)) {
        const { v: A, che } = await argomenti(p, S, apri); if (!A.length) { no(che); continue; }
        B = B || await Abbina.indice(t); for (const a of A) { const n = await Abbina.trova(a, B); if (n.length) r.u[a.uid] = n; }
        const L = Abbina.lingua(B); r.esito = Object.keys(r.u).length ? 'si' : L !== Abbina.lingua(A[0].I) ? L : 'no';
        if (che !== 'libro' && r.esito !== 'si') { no(che); continue; }   // un libro del piano non si è letto: «non ho trovato» sarebbe presto
      }
      const o = Stato.prendi<LibroRec>(q), P = o && per(o).find(x => x.id === p.id); if (P && firma(P, [o, ...suoi(P)]) === f) { manca.delete(k); await Stato.salva(r, true); }   // cambiati mentre cercavo: si rifà la prossima volta
    }
  }
  let fila: { q: string; apri: boolean; ok?: () => void }[] = [], gira = false;
  /** Una fonte alla volta; chi è già a posto non costa niente. `prima` = quella aperta sullo schermo passa davanti. */
  function collega(ids: string[], apri = false, prima = false): Promise<void> {
    return new Promise(ok => { const v = ids.map((q, i) => ({ q, apri, ok: i === ids.length - 1 ? ok : undefined })); if (!v.length) ok(); fila = prima ? [...v, ...fila] : [...fila, ...v]; if (!gira) void corri(); });
  }
  async function corri(): Promise<void> {
    gira = true;
    for (let x; x = fila.shift(); x.ok?.()) try {
      while (typeof LezioneVoce !== 'undefined' && LezioneVoce.parla) await new Promise(r => setTimeout(r, 3e3));   // mai mentre Wind legge
      await caricaMotoreStudio(); await Abbina.respiro(); const { q, apri } = x, l = Stato.prendi<LibroRec>(q), v = l ? daFare(l) : [];
      if (v.length) { await caricaChunk('copia-pdf.js', () => typeof CopiaPdf !== 'undefined'); await CopiaPdf.turno(() => uno(l!, v, apri)); }   // un lavoro pesante alla volta, dopo copie e «Prepara»
      const d = document.querySelector<HTMLElement>('[data-legami]'), o = Stato.prendi<LibroRec>(q); if (o && d?.dataset.legami === q) d.replaceWith(corpo(o));
    } catch (e) { console.warn('[Legami]', e); }   // offline: la fonte resta da cercare
    gira = false; base.clear();
  }
  /** A ogni disegno della Biblioteca, se è cambiato qualcosa: i libri di cui il testo è già qui (anche appena preparato), senza aprire PDF. Via i legami dei piani eliminati. */
  let ver = -1, tm = 0;
  function tutti(): void {
    if (ver < 0) void LetturaPdf.cambia(() => undefined).then(r => { if (r.attesi[0]) void dopo(r.attesi); });   // app chiusa a metà: si riprende
    if (ver === Stato.ver) return; ver = Stato.ver; clearTimeout(tm);
    tm = window.setTimeout(() => { for (const r of Stato.tutti<LegameRec>('legame')) if (Stato.rec.get('pk-' + r.piano)?.deleted) { r.deleted = true; void Stato.salva(r, true); }
      void collega(vivi().map(l => l.id)); }, 1500);
  }

  const legame = (p: PkPianoAI, l: LibroRec): LegameRec | Manca | undefined => { if (!per(l).some(x => x.id === p.id)) return; const k = id(p, l), r = Stato.prendi<LegameRec>(k), f = firma(p, [l, ...suoi(p)]), m = manca.get(k); return r?.firma === f ? r : m?.f === f ? m.che : undefined; };
  const righe = (l: LibroRec, P = per(l)): RigaLegame[] => P.flatMap(p => { const r = legame(p, l); return typeof r === 'object' ? p.unita.filter(u => Array.isArray(r.u[u.uid])).map(u => ({ t: u.titolo, l, n: r.u[u.uid], k: p.id + u.uid })) : []; });
  /** Rilegge un PDF saltato: il ridisegno della scheda lo rimette in fila. */
  const riprova = (v: LibroRec[]) => LetturaPdf.cambia(r => { r.fermi = r.fermi.filter(x => !v.some(l => l.pdf.some(f => f.id === x))); }).then(() => { manca.clear(); Stato.notifica(); });
  function esito(p: PkPianoAI, l: LibroRec): Figlio[] {
    const r = legame(p, l), m = p.vincoliAI.materiaCodice, N = piani(l).length > 1 ? '«' + p.titolo + '»' : nomeMateria(m), v = righe(l, [p]), L = ['inglese', 'italiano'];
    return v.length ? [h('span', null, 'Parla di ' + plurale(v.length, 'argomento', 'argomenti') + ' di ' + N + ': «Chiedi a Wind» lo usa per risponderti. Ore e date del piano non cambiano.'), BibliotecaViste.argomentiDi(id(p, l), v)]
      : [h('span', null, !r ? 'Cerco gli argomenti del piano…' : r === 'testo' ? 'Per cercare gli argomenti mi serve il testo di questo PDF: tocca «Prepara per Claude».' : r === 'altrove' ? 'Questo PDF è su un altro dispositivo: gli argomenti si cercano da lì.'
        : r === 'fermo' ? 'Mentre leggevo questo PDF l’app si è chiusa: l’ho saltato, così non si chiude ancora.' : r === 'saltato' ? 'Il libro del piano di ' + N + ' ha fatto chiudere l’app: l’ho saltato.'
        : r === 'muto' ? 'Non ho potuto leggere il libro del piano di ' + N + '.'
        : r === 'libro' ? 'Il piano di ' + N + ' non ha un libro da confrontare.' : r.esito === 'immagini' ? 'Questo PDF è fatto di sole immagini: Wind non può ancora leggerlo.' : !'enit'.includes(r.esito) ? 'Non ho trovato un argomento del piano di ' + N + ' in questa fonte.'
        : 'Questa fonte è in ' + (r.esito === 'en' ? L : L.reverse()).join(' e il piano di ' + N + ' è in ') + ': per ora Wind non le collega.'), /^(fe|sal)/.test(String(r)) && h('button.btn.neutro', { type: 'button', onclick: () => void riprova([l, ...suoi(p)]) }, 'Riprova')];
  }
  function corpo(l: LibroRec): HTMLElement {
    const P = per(l), a = Cartelle.altra(l); return h('div.bib-scheda', { 'data-legami': l.id }, h('b', null, 'Argomenti del piano'), ...(a ? [h('span', null, 'La materia è ' + nomeMateria(l.materia) + ', ma la fonte sta nella cartella di ' + nomeMateria(a) + ': finché non coincidono, Wind non la collega.')] : P.length ? P.flatMap(p => esito(p, l))
      : [h('span', null, 'Non c’è ancora un piano di ' + nomeMateria(l.materia) + ': quando lo crei, cerco gli argomenti anche qui.'), h('button.btn', { type: 'button', 'data-bib': 'piano', onclick: () => PianiAI.apri(l.id) }, 'Crea piano')]));
  }
  /** Panoramica di un libro che nessun piano usa come suo. */
  function scheda(l: LibroRec): HTMLElement { if (per(l).some(p => typeof legame(p, l) !== 'object')) void collega([l.id], true, true); return corpo(l); }
  /** Dopo un'aggiunta: si cerca in sottofondo, e alla fine un avviso solo, per una fonte come per cinquanta. */
  async function dopo(pdf: string[]): Promise<void> {
    const ls = vivi().filter(l => l.pdf.some(f => pdf.includes(f.id!)) && per(l).some(p => !suoi(p).some(x => x.id === l.id))); if (ls.length) { await LetturaPdf.cambia(r => { r.attesi = [...new Set([...r.attesi, ...pdf])]; }); await Schermo.durante(collega(ls.map(l => l.id), true)); }
    await LetturaPdf.cambia(r => { r.attesi = r.attesi.filter(x => !pdf.includes(x)); }); if (!ls.length) return;
    BibliotecaViste.riepilogo(pdf.length, ls.map(l => { const x = per(l).map(p => legame(p, l)).map(r => typeof r === 'object' ? r.esito : r); return { l, che: x.includes('si') ? 'si' : x[0], v: righe(l) }; }));
  }
  return { collega, tutti, scheda, dopo, piani, legame };
})();
