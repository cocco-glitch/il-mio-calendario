// NB-2 (10/12/2026, Ondata 3b «Quaderno di studio»): mappa del libro da completare, 0 token. Chunk mappa-concetti.js, aperto dalla Panoramica
// del libro in Biblioteca («Mappa del libro»; tenuto premuto: guarda o completa). Regole universali, per qualsiasi libro e materia:
// - l'albero viene dalla numerazione dell'indice (1 → 1.2 → 1.2.3): i padri mancanti nascono («Capitolo 1», «1.2»), le voci senza numero stanno in cima;
// - il colore è la padronanza: risposte ai quiz (StatQ) delle domande che citano una pagina dell'argomento (citazione «file, p. N»);
// - «Completa la mappa» nasconde fino a 8 argomenti, prima i più deboli: lo studente li scrive; i sbagliati entrano nel ripasso (FSRS) come flashcard
//   nel mazzo «🗺️ Mappe dei libri». Prova: costruire una mappa g = 0,72 contro studiarla g = 0,43 (Schroeder et al. 2018) [A].
// Test: test/nb2_mappa.py.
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
  /** Padronanza per voce dell'indice: risposte alle domande che citano una pagina della voce (pagina del file; con la corrispondenza delle pagine, convertita).
   *  Allineamento 3 (10/12): una sola misura. Se le domande della voce portano un concetto con la sua memoria FSRS ('con:', FineQuizUI.padronanza),
   *  lo stato è quello di Concetti (il più debole fra i verificati); la % di risposte giuste resta il ripiego. */
  function padronanza(l: LibroRec): Map<number, St> {
    const v = l.indice || [], nomi = new Set([l.nome, ...l.pdf.map(p => p.nome)].map(nrm)), con = typeof Concetti !== 'undefined';
    const pdf = (p: PaginaStampata): number | null => l.mappa && typeof MappaPagine !== 'undefined' ? MappaPagine.aPdf(l.mappa, p) : typeof p === 'number' ? p : /^\d+$/.test(String(p)) ? +p : null;
    const da = v.map(x => pdf(x.pagina)), conti = v.map(() => [0, 0]), mem = v.map(() => new Set<string>());
    for (const { d, sk } of ArchivioQuiz.locali()) {   // U-030 A4: anche i pacchetti importati che citano le pagine del libro
      const s = Stato.prendi<StatQ>('sq-' + d.id), cc = con && d.concetto ? 'mem-con-' + Carte.hash(Concetti.chiave(sk, d.concetto)) : '';
      if ((!s || s.deleted || !s.n) && !cc) continue;
      for (const c of d.cit || []) {
        const m = /\bpp?\.\s*(\d+)/i.exec(String(c.f || '')); if (!m || !nomi.has(nrm(String(c.f).split(/[,(]/)[0]))) continue;
        const p = +m[1]; let k = -1;
        da.forEach((x, i) => { if (x != null && x <= p && (k < 0 || (da[k] as number) <= x)) k = i; });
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
  /** Un padre ha lo stato del figlio verificato più debole (come Concetti.insieme). */
  function statoDi(n: Nodo, st: Map<number, St>): St {
    const tutti = [n.i >= 0 ? st.get(n.i)! : null, ...n.figli.map(f => statoDi(f, st))].filter((x): x is St => !!x && x !== 'non_verificato');
    return tutti.length ? tutti.sort((a, b) => DEBOLE.indexOf(a) - DEBOLE.indexOf(b))[0] : 'non_verificato';
  }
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
  /** Gli argomenti da nascondere: prima i più deboli, poi sparsi nell'indice (ordine fisso, così riaprendo si ritrova la stessa prova). */
  function scegliBuchi(rad: Nodo[], st: Map<number, St>): Set<number> {
    const voci: Nodo[] = []; const visita = (n: Nodo) => { if (n.i >= 0) voci.push(n); n.figli.forEach(visita); }; rad.forEach(visita);
    const k = Math.min(MAX_BUCHI, Math.max(1, Math.round(voci.length * .3)));
    return new Set(voci.map((n, j) => ({ n, r: DEBOLE.indexOf(st.get(n.i)!), o: (j * 7919) % voci.length })).sort((a, b) => a.r - b.r || a.o - b.o).slice(0, k).map(x => x.n.i));
  }
  /** Le risposte sbagliate diventano flashcard nel mazzo del libro (figlio di «🗺️ Mappe dei libri»): entrano nel ripasso FSRS da sole. */
  function inRipasso(l: LibroRec, voci: { f: string; r: string }[]): void {
    if (!voci.length) return;
    if (!Stato.prendi<Mazzo>('mz-mappe')) Stato.salva({ id: 'mz-mappe', type: 'mazzo', updatedAt: 0, nome: '🗺️ Mappe dei libri' } as Mazzo, true);
    const idM = 'mz-mp-' + Carte.hash(l.id), nome = '🗺️ ' + l.nome, m = Stato.prendi<Mazzo>(idM);
    if (!m || m.nome !== nome) Stato.salva({ ...(m || {}), id: idM, type: 'mazzo', updatedAt: 0, nome, padre: 'mz-mappe' } as Mazzo, true);
    Carte.riempi(idM, voci.map(x => ({ ...x, tag: 'mappa' })));
  }

  /** Azioni dell'argomento che vivono in Biblioteca (lettore, correzione della pagina): arrivano da chi apre la mappa. */
  interface Azioni { apri: (i: number) => void; correggi: (i: number) => void }
  function apri(id: string, completa = false, az?: Azioni): void {
    const l = Stato.prendi<LibroRec>(id);
    if (!l || !(l.indice || []).length) { avviso('Estrai prima l’indice del libro: la mappa nasce da lì.'); return; }
    const rad = albero(l.indice!), st = padronanza(l), corpo = h('div.mc');
    let buchi: Set<number> | null = completa ? scegliBuchi(rad, st) : null;
    const risposte = new Map<number, HTMLInputElement>();
    const riga = (n: Nodo): HTMLElement => {
      const s = statoDi(n, st), buco = !!buchi && n.i >= 0 && buchi.has(n.i);
      let campo: HTMLInputElement | null = null;
      if (buco) { campo = h('input', { type: 'text', autocomplete: 'off', 'aria-label': 'Argomento ' + (n.num || 'senza numero') }) as HTMLInputElement; risposte.set(n.i, campo); }
      // allineamento 1 (10/12): fuori dal modo «completa», toccare un argomento apre il suo menu (MenuLungo.argomento, lo stesso della scheda Indice)
      const tocca = !buchi && n.i >= 0 && az ? (e: Event) => apriMenuLungo(e.currentTarget as HTMLElement, MenuLungo.argomento(l, n.i, () => az.apri(n.i), () => az.correggi(n.i))
        .map(x => ({ ...x, f: () => { fg.chiudi(); x.f(); } })), n.titolo || n.num) : null;
      return h('li', null, h((tocca ? 'button' : 'div') + '.mc-nodo' + (buco ? '.mc-buco' : ''), { type: tocca ? 'button' : null, onclick: tocca, 'data-i': n.i >= 0 ? String(n.i) : null, 'data-stato': s, title: NOME[s], style: { borderLeftColor: COL[s] } },
        h('span.mc-ico', { style: { color: COL[s] }, 'aria-hidden': 'true' }, ICO[s]), n.num && (n.i >= 0 || !n.titolo) ? h('span.mc-num', null, n.num) : null, campo || (n.titolo ? h('span.mc-t', null, n.titolo) : null)),
        n.figli.length ? h('ul', null, n.figli.map(riga)) : null);
    };
    const controlla = () => {
      const voce = new Map<number, Nodo>(), padre = new Map<number, Nodo | null>();
      const visita = (n: Nodo, p: Nodo | null) => { if (n.i >= 0) { voce.set(n.i, n); padre.set(n.i, p); } n.figli.forEach(f => visita(f, n)); }; rad.forEach(n => visita(n, null));
      const sbagliate: { f: string; r: string }[] = []; let giuste = 0;
      risposte.forEach((campo, i) => {
        const n = voce.get(i)!, p = padre.get(i), bene = simile(campo.value, n.titolo);
        if (bene) giuste++;
        else {   // la domanda della carta porta i vicini: senza la mappa davanti deve restare risolvibile
          const fr = p ? p.figli : rad, k = fr.indexOf(n), nome = (x?: Nodo) => x && (x.titolo || x.num), prima = nome(fr[k - 1]), dopo = nome(fr[k + 1]);
          sbagliate.push({ f: '🗺️ «' + l.nome + '»' + (p ? ', in «' + (p.titolo || p.num) + '»' : '') + ': quale argomento ' + (n.num ? '(' + n.num + ') ' : '')
            + (prima && dopo ? 'sta tra «' + prima + '» e «' + dopo + '»' : prima ? 'viene dopo «' + prima + '»' : dopo ? 'viene prima di «' + dopo + '»' : 'apre il libro') + '?', r: n.titolo });
        }
        campo.replaceWith(h('span.mc-t', null, (bene ? '✔ ' : '✘ ') + n.titolo + (bene || !campo.value.trim() ? '' : ' (hai scritto «' + campo.value.trim() + '»)')));
      });
      inRipasso(l, sbagliate);
      const tot = risposte.size; risposte.clear();
      const esito = h('p.mc-esito', { role: 'status' }, giuste + ' su ' + tot + ' giuste.' + (sbagliate.length ? ' ' + plurale(sbagliate.length, 'argomento è andato', 'argomenti sono andati') + ' nel ripasso (Flashcard › 🗺️ Mappe dei libri).' : ' Ottimo, niente da ripassare.'));
      bottoni.replaceChildren(h('button.btn.neutro', { type: 'button', onclick: () => { buchi = null; disegna(); } }, 'Mostra tutta la mappa'));
      corpo.insertBefore(esito, bottoni);
    };
    const bottoni = h('div.bottoni');
    const disegna = () => {
      risposte.clear();
      const usati = new Set<St>(); st.forEach(s => usati.add(s));
      bottoni.replaceChildren(buchi
        ? h('button.btn', { type: 'button', onclick: controlla }, 'Controlla')
        : h('button.btn', { type: 'button', onclick: () => { buchi = scegliBuchi(rad, st); disegna(); } }, 'Completa la mappa'),
        ...(buchi ? [h('button.btn.neutro', { type: 'button', onclick: () => { buchi = null; disegna(); } }, 'Mostra tutta la mappa')] : []));
      corpo.replaceChildren(
        h('p.tenue.piccolo', null, buchi ? 'Scrivi gli argomenti mancanti, poi tocca «Controlla»: quelli sbagliati vanno nel ripasso.' : 'Gli argomenti dell’indice, colorati da come vanno i quiz sulle loro pagine.'),
        h('div.pad-legenda.mc-legenda', null, DEBOLE.filter(s => usati.has(s)).map(s => h('span', null, h('span', { style: { color: COL[s] } }, ICO[s] + ' '), NOME[s]))),
        bottoni, h('ul.mc-albero', null, rad.map(riga)));
    };
    disegna();
    const fg = foglio({ titolo: 'Mappa di «' + l.nome + '»', corpo, senzaBozza: true });
  }
  return { albero, padronanza, pronto, segno, simile, apri };
})();
