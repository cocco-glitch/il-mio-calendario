// NB-2 (10/12/2026, Ondata 3b «Quaderno di studio»): la mappa del libro, 0 token. Chunk mappa-concetti.js.
// Mappe concettuali, blocco 3 (14/12, «punti di partenza e padronanza», interventi 1-4 confermati dall'utente): qui non c'è più una vista
// propria. «Mappa del libro» crea (o riapre) un record 'mappa' dai titoli dell'indice, che si apre nell'editor delle mappe; lo stesso chunk
// dà all'editor i colori della padronanza e «Ricostruisci a memoria» per qualsiasi mappa. Regole universali, per qualsiasi libro e materia:
// - l'albero viene dalla numerazione dell'indice (1 → 1.2 → 1.2.3): i padri mancanti nascono («Capitolo 1», «1.2»), le voci senza numero stanno in cima;
// - il colore è la padronanza: risposte ai quiz (StatQ) delle domande che citano una pagina dell'argomento (citazione «file, p. N»);
// - «Ricostruisci» nasconde fino a 8 rettangoli, prima i più deboli: lo studente li riscrive; i sbagliati entrano nel ripasso (FSRS) come
//   flashcard nel mazzo della mappa. Prova: costruire una mappa g = 0,72 contro studiarla g = 0,43 (Schroeder et al. 2018) [A].
// Le carte nascono solo dalla mappa (rettangoli, legami, posizione): nessuna AI, nessun fatto che non sia già nell'app.
// Test: test/nb2_mappa.py, test/mappe_partenza.py.
const MappaConcetti = (() => {
  interface Nodo { num: string; titolo: string; i: number; figli: Nodo[] }
  type St = 'da_studiare' | 'da_consolidare' | 'in_consolidamento' | 'consolidato' | 'non_verificato';
  // stessi colori e simboli di PadronanzaUI (07-padronanzaui.ts:10-15), che sta in motore-studio.js: qui senza caricare quel chunk
  const COL: Record<St, string> = { da_studiare: 'var(--rosso)', da_consolidare: 'color-mix(in srgb, var(--rosso) 45%, var(--sup2))',
    in_consolidamento: 'color-mix(in srgb, var(--accento) 45%, var(--sup2))', consolidato: 'var(--accento)', non_verificato: 'var(--linea)' };
  const ICO: Record<St, string> = { da_studiare: '●', da_consolidare: '◐', in_consolidamento: '◑', consolidato: '✔', non_verificato: '○' };
  const NOME: Record<St, string> = { da_studiare: 'Da studiare', da_consolidare: 'Da consolidare', in_consolidamento: 'In consolidamento', consolidato: 'Consolidato', non_verificato: 'Non verificato' };
  const DEBOLE: St[] = ['da_studiare', 'da_consolidare', 'in_consolidamento', 'non_verificato', 'consolidato'];
  const MAX_BUCHI = 8;

  /** L'albero dalla numerazione delle voci (al massimo 3 cifre per livello: un anno come «2010 Census» non è un capitolo). */
  function albero(indice: VoceIndice[]): Nodo[] {
    const radici: Nodo[] = [], per = new Map<string, Nodo>();
    const nodo = (num: string): Nodo => {
      let n = per.get(num); if (n) return n;
      const parti = num.split('.');
      // una sezione senza voce propria mostra solo il numero
      n = { num, titolo: parti.length === 1 ? 'Capitolo ' + num : '', i: -1, figli: [] }; per.set(num, n);
      (parti.length === 1 ? radici : nodo(parti.slice(0, -1).join('.')).figli).push(n);
      return n;
    };
    (indice || []).forEach((v, i) => {
      const m = /^\s*(\d{1,3}(?:\.\d{1,3})*)\.?\s+(\S.*)$/.exec(String(v.capitolo || ''));
      if (!m) { radici.push({ num: '', titolo: String(v.capitolo || '').trim(), i, figli: [] }); return; }
      const n = nodo(m[1]); n.titolo = m[2].trim(); n.i = i;
    });
    return radici;
  }

  const nrm = (s: string) => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/\.[a-z0-9]{2,4}$/, '').replace(/[^a-z0-9]+/g, ' ').trim();
  /** Pagina stampata → pagina del file (con la corrispondenza delle pagine, se c'è). */
  const aPdf = (l: LibroRec, p: PaginaStampata): number | null => l.mappa && typeof MappaPagine !== 'undefined' ? MappaPagine.aPdf(l.mappa, p) : typeof p === 'number' ? p : /^\d+$/.test(String(p)) ? +p : null;
  /** La voce dell'indice che contiene la pagina `p` del file: l'ultima che comincia a `p` o prima. */
  const voceDi = (da: (number | null)[], p: number): number => { let k = -1; da.forEach((x, i) => { if (x != null && x <= p && (k < 0 || (da[k] as number) <= x)) k = i; }); return k; };
  /** Padronanza per voce dell'indice: risposte alle domande che citano una pagina della voce (pagina del file; con la corrispondenza delle pagine, convertita).
   *  Allineamento 3 (10/12): una sola misura. Se le domande della voce portano un concetto con la sua memoria FSRS ('con:', FineQuizUI.padronanza),
   *  lo stato è quello di Concetti (il più debole fra i verificati); la % di risposte giuste resta il ripiego. */
  function padronanza(l: LibroRec): Map<number, St> {
    const v = l.indice || [], nomi = new Set([l.nome, ...l.pdf.map(p => p.nome)].map(nrm)), con = typeof Concetti !== 'undefined';
    const da = v.map(x => aPdf(l, x.pagina)), conti = v.map(() => [0, 0]), mem = v.map(() => new Set<string>());
    for (const { d, sk } of ArchivioQuiz.locali()) {   // U-030 A4: anche i pacchetti importati che citano le pagine del libro
      const s = Stato.prendi<StatQ>('sq-' + d.id), cc = con && d.concetto ? 'mem-con-' + Carte.hash(Concetti.chiave(sk, d.concetto)) : '';
      if ((!s || s.deleted || !s.n) && !cc) continue;
      for (const c of d.cit || []) {
        const m = /\bpp?\.\s*(\d+)/i.exec(String(c.f || '')); if (!m || !nomi.has(nrm(String(c.f).split(/[,(]/)[0]))) continue;
        const k = voceDi(da, +m[1]);
        if (k < 0) continue;
        if (s && !s.deleted && s.n) { conti[k][0] += s.ok; conti[k][1] += s.n; }
        if (cc) mem[k].add(cc);
        break;
      }
    }
    const out = new Map<number, St>(), g = ymd(new Date());
    conti.forEach(([ok, n], i) => {
      const fsrs = con ? [...mem[i]].map(id => Stato.prendi<MemoriaCon>(id)).filter((m): m is MemoriaCon => !!m && !m.deleted).map(m => Concetti.stato(m, g)).filter(x => x.stato !== 'non_verificato') : [];
      if (fsrs.length) { out.set(i, Concetti.insieme(fsrs).stato); return; }
      const a = n ? ok / n : -1; out.set(i, a < 0 ? 'non_verificato' : a < .5 ? 'da_studiare' : a < .7 ? 'da_consolidare' : a < .85 ? 'in_consolidamento' : 'consolidato');
    });
    return out;
  }
  /** Prima di calcolare: il motore dei concetti (motore-studio.js) serve solo se esiste almeno una memoria 'con:'. */
  const pronto = (): Promise<void> => typeof Concetti === 'undefined' && Stato.tutti<Memoria>('memoria').some(m => !m.deleted && String(m.er || '').startsWith('con:'))
    ? caricaMotoreStudio().catch(() => undefined) : Promise.resolve();
  /** Allineamento 2 (10/12): lo stesso segno della mappa, per la lista della scheda Indice (niente segno se non verificato). */
  const segno = (s: St): HTMLElement | null => s === 'non_verificato' ? null : h('span.mc-segno', { 'data-stato': s, title: NOME[s], 'aria-label': NOME[s], style: { color: COL[s] } }, ICO[s]);
  /** Damerau-Levenshtein ristretta: un refuso piccolo (≤ 20% delle lettere, almeno 1) conta giusto. */
  function simile(a: string, b: string): boolean {
    const x = nrm(a), y = nrm(b); if (!x) return false; if (x === y) return true;
    const d: number[][] = Array.from({ length: x.length + 1 }, (_, i) => [i, ...Array(y.length).fill(0)]);
    for (let j = 1; j <= y.length; j++) d[0][j] = j;
    for (let i = 1; i <= x.length; i++) for (let j = 1; j <= y.length; j++) {
      d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (x[i - 1] === y[j - 1] ? 0 : 1));
      if (i > 1 && j > 1 && x[i - 1] === y[j - 2] && x[i - 2] === y[j - 1]) d[i][j] = Math.min(d[i][j], d[i - 2][j - 2] + 1);
    }
    return d[x.length][y.length] <= Math.max(1, Math.floor(y.length * .2));
  }
  const debole = (t: (St | null)[]): St => { const x = t.filter((s): s is St => !!s && s !== 'non_verificato'); return x.length ? x.sort((a, b) => DEBOLE.indexOf(a) - DEBOLE.indexOf(b))[0] : 'non_verificato'; };

  /** La mappa del libro, se esiste già (la più recente): «Mappa del libro» la riapre, non ne crea un'altra. */
  const delLibro = (id: string): MappaRec | undefined => Stato.tutti<MappaRec>('mappa').filter(m => !m.deleted && m.fonte && m.fonte.libro === id && m.fonte.indice).sort((a, b) => b.updatedAt - a.updatedAt)[0];
  const numero = (p: PaginaStampata): number | undefined => typeof p === 'number' ? p : /^\s*\d+\s*$/.test(String(p)) ? +p : undefined;
  /** Intervento 1 (blocco 3): la mappa nasce dai titoli dell'indice. Il libro al centro, i capitoli come rami, ogni argomento con la sua pagina
   *  (linguetta «p. N»: solo le pagine in cifre). Con più di 15 argomenti i capitoli partono chiusi, così la mappa si legge a 360 px.
   *  I concetti sotto i titoli li scrive lo studente: la mappa è sua e non si rigenera se l'indice cambia. */
  function daLibro(l: LibroRec): MappaRec {
    const nodi: NodoMappa[] = [{ id: 'n1', t: l.nome.slice(0, 200), padre: null }], rad = albero(l.indice || []);
    let k = 1; const molti = (l.indice || []).length > 15;
    const metti = (n: Nodo, padre: string, liv: number) => {
      const x: NodoMappa = { id: 'n' + (++k), t: (n.titolo || n.num).slice(0, 200), padre }, p = n.i >= 0 ? numero(l.indice![n.i].pagina) : undefined;
      if (p) x.p = p;
      if (molti && liv === 0 && n.figli.length) x.chiuso = 1;
      nodi.push(x); n.figli.forEach(f => metti(f, x.id, liv + 1));
    };
    rad.forEach(n => metti(n, 'n1', 0));
    return { id: 'mp-' + uid(), type: 'mappa', updatedAt: 0, titolo: l.nome.slice(0, 200), nodi, legami: [], fonte: { libro: l.id, indice: 1 }, creato: ymd(new Date()) };
  }
  /** Intervento 3: la padronanza di ogni rettangolo con una pagina (lo stesso calcolo della scheda Indice); un rettangolo senza pagina
   *  prende il più debole fra i suoi rami verificati, come un padre in Concetti.insieme. */
  function stati(m: MappaRec, l: LibroRec): Map<string, St> {
    const st = padronanza(l), da = (l.indice || []).map(x => aPdf(l, x.pagina)), out = new Map<string, St>();
    const giro = (n: NodoMappa): St => {
      const q = n.p != null ? aPdf(l, n.p) : null, k = q != null ? voceDi(da, q) : -1;
      const s = debole([k >= 0 ? st.get(k) || null : null, ...m.nodi.filter(f => f.padre === n.id).map(giro)]);
      out.set(n.id, s); return s;
    };
    const r = m.nodi.find(n => n.padre === null); if (r) giro(r);
    return out;
  }
  /** Intervento 4: i rettangoli da nascondere in «Ricostruisci»: prima i più deboli, poi sparsi nella mappa (ordine fisso: riaprendo si ritrova
   *  la stessa prova). Mai il centro, mai i rettangoli vuoti, mai un'etichetta di sola numerazione («Capitolo 3», «2.2»: la mette l'app
   *  quando l'indice non ha il titolo, non c'è niente da ricordare). */
  const soloNumero = (t: string) => /^(capitolo\s+)?\d{1,3}(\.\d{1,3})*\.?$/i.test(t.trim());
  function buchi(m: MappaRec, st?: Map<string, St>): string[] {
    const voci = m.nodi.filter(n => n.padre !== null && n.t.trim() && !soloNumero(n.t));
    const k = Math.min(MAX_BUCHI, Math.max(1, Math.round(voci.length * .3)));
    return voci.map((n, j) => ({ n, r: st ? DEBOLE.indexOf(st.get(n.id) || 'non_verificato') : 0, o: (j * 7919) % voci.length }))
      .sort((a, b) => a.r - b.r || a.o - b.o).slice(0, voci.length ? k : 0).map(x => x.n.id);
  }
  /** La carta di un rettangolo, solo dalla mappa: la domanda porta i vicini (o la frase del legame), così resta risolvibile senza la mappa davanti. */
  function carta(m: MappaRec, n: NodoMappa): { f: string; r: string } {
    const p = m.nodi.find(x => x.id === n.padre), fr = m.nodi.filter(x => x.padre === n.padre && x.t.trim()), j = fr.indexOf(n);
    const t = (x?: NodoMappa) => x && x.t.trim(), prima = t(fr[j - 1]), dopo = t(fr[j + 1]), su = p && p.padre !== null ? t(p) : '';
    const q = n.rel && p && t(p) ? '«' + t(p) + '» ' + n.rel + ': quale concetto?'
      : 'quale concetto ' + (prima && dopo ? 'sta tra «' + prima + '» e «' + dopo + '»' : prima ? 'viene dopo «' + prima + '»' : dopo ? 'viene prima di «' + dopo + '»' : su ? 'sta sotto «' + su + '»' : 'si lega al centro') + '?';
    return { f: 'Mappa «' + m.titolo + '»' + (su && !n.rel ? ', in «' + su + '»' : '') + ': ' + q + (n.p ? ' (p. ' + n.p + ')' : ''), r: n.t.trim() };
  }
  /** Le carte entrano nel mazzo della mappa (figlio di «Mappe»), quindi nel ripasso FSRS. La mappa di un libro tiene il mazzo che aveva NB-2. */
  function ricorda(m: MappaRec, ids: string[]): number {
    const voci = ids.map(id => m.nodi.find(n => n.id === id)).filter((n): n is NodoMappa => !!n && !!n.t.trim() && n.padre !== null).map(n => ({ ...carta(m, n), tag: 'mappa' }));
    if (!voci.length) return 0;
    const pa = Stato.prendi<Mazzo>('mz-mappe');   // il nome vecchio di NB-2 diventa «Mappe»: ora ci sono anche le mappe dello studente
    if (!pa || pa.nome === '🗺️ Mappe dei libri') Stato.salva({ ...(pa || {}), id: 'mz-mappe', type: 'mazzo', updatedAt: 0, nome: 'Mappe' } as Mazzo, true);
    const idM = 'mz-mp-' + Carte.hash(m.fonte ? m.fonte.libro : m.id), x = Stato.prendi<Mazzo>(idM), nome = m.titolo || 'Mappa';
    if (!x || x.nome !== nome) Stato.salva({ ...(x || {}), id: idM, type: 'mazzo', updatedAt: 0, nome, padre: 'mz-mappe' } as Mazzo, true);
    Carte.riempi(idM, voci);
    return voci.length;
  }
  return { albero, padronanza, pronto, segno, simile, delLibro, daLibro, stati, buchi, carta, ricorda, NOME, COL };
})();
