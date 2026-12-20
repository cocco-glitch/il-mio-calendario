// =====================================================================
// 07-mappalibro.ts — R10 U-052 I3 (11/12): UNA sola regola per la mappa delle pagine di un libro (chunk mappa-libro.js).
// Ogni modifica passa da qui: misura nuova (conMisura), ancora dello studente (conAncore), fonte A–D (conFonte), prova (conProva).
// La misura resta sempre in `misurata`; le ancore si sommano sopra (una per pagina PDF); `mappa` è sempre calcolata da mappaDi.
// U-204: `mappaPer` = [nome, id, versione] dei PDF su cui è stata presa la misura (o messe le ancore senza misura);
// `mappaVecchia` (01-util.ts) la confronta con i PDF di adesso. Una versione nuova SOSPENDE la mappa (sospendi): misura e ancore
// escono, le ancore restano da riprendere (riprendi/scarta, o da sole con la stessa misura). MODULO PURO: non salva.
// =====================================================================
const MappaLibro = (() => {
  type Ancora = { stampata: PaginaStampata; pdf: number };
  /** Misura automatica del record; i record del T10 non la hanno a parte: era la mappa, se la fonte era A. */
  const misurataDi = (r: LibroRec): MappaPag | null => r.misurata !== undefined ? r.misurata : r.fonte === 'auto' && r.mappa?.fonte !== 'mano' ? r.mappa : null;
  /**
   * Record scritti dal vecchio «Conferma la corrispondenza» (prima di I3): mappa a mano sotto la fonte A, senza misura né ancore.
   * Le sue pagine diventano ancore B, così non si scambiano per una misura e non si perdono alla prossima modifica.
   */
  const daVecchio = (r: LibroRec): LibroRec => !r.ancore && r.fonte !== 'mano' && r.misurata === undefined && r.mappa?.fonte === 'mano'
    ? { ...r, fonte: 'mano', misurata: null, ancore: r.mappa.tratti.map(t => ({ stampata: t.stampDa, pdf: t.pdfDa })) } : r;
  /** U-204: versioni dei PDF di adesso, da scrivere in `mappaPer`. */
  const firma = (r: LibroRec): Array<[string, string, string]> => r.pdf.map(p => [p.nome, p.id || '', p.versione || '']);

  /** Il primo tratto continua all'indietro fino a pagina 1 (numeri arabi): la stessa continuità che le ancore danno in avanti. */
  function indietro(m: MappaPag): MappaPag {
    const t = m.tratti[0], s = t ? +t.stampDa : 0, k = Math.min(s - 1, t ? t.pdfDa - 1 : 0);
    return k > 0 ? { ...m, tratti: [{ ...t, pdfDa: t.pdfDa - k, stampDa: s - k }, ...m.tratti.slice(1)] } : m;
  }

  /** Ancore B sopra la misura: ogni ancora apre un tratto esatto dal suo PDF fino alla fine del tratto che la contiene. */
  function applicaAncore(misurata: MappaPag | null, ancore: Ancora[]): MappaPag {
    if (!misurata || !misurata.tratti.length) return indietro(MappaPagine.daMano(ancore));
    let tratti = misurata.tratti.map(t => ({ ...t })).sort((a, b) => a.pdfDa - b.pdfDa);
    for (const a of [...ancore].sort((x, y) => x.pdf - y.pdf)) {
      const dentro = tratti.find(t => t.pdfDa <= a.pdf && a.pdf <= t.pdfA);
      const dopo = tratti.find(t => t.pdfDa > a.pdf);
      const fine = dentro ? dentro.pdfA : dopo ? dopo.pdfDa - 1 : MappaPagine.APERTO;
      if (dentro) dentro.pdfA = a.pdf - 1;
      tratti = tratti.filter(t => t.pdfA >= t.pdfDa);
      tratti.push({ pdfDa: a.pdf, pdfA: fine, stampDa: a.stampata });
      tratti.sort((x, y) => x.pdfDa - y.pdfDa);
    }
    return { fonte: 'mano', tratti, affidabilita: 'esatta' };
  }

  /** Mappa che conta per la fonte scelta: D senza numeri, B ancore sulla misura, A/C la misura. */
  function mappaDi(r: LibroRec): MappaPag | null {
    if (r.fonte === 'nessuna') return { fonte: 'nessuna', tratti: [], affidabilita: 'nessuna' };
    if (r.fonte === 'mano' && r.ancore && r.ancore.length) return applicaAncore(misurataDi(r), r.ancore);
    return misurataDi(r);
  }

  const numeroO = (x: PaginaStampata): PaginaStampata => typeof x === 'string' && /^\s*\d+\s*$/.test(x) ? Number(x) : typeof x === 'string' ? x.trim() : x;

  /** Ancora valida? (numero arabo o romano, pagina PDF ≥ 1) */
  const valida = (a: Ancora): boolean => MappaPagine.daMano([a]).tratti.length > 0;

  /**
   * Fonte B: «la pagina PDF n porta stampato s» → ancora (una per PDF, l'ultima vince). Non modifica il record dato.
   * Senza misura le ancore SONO la mappa: allora prendono la firma dei PDF di adesso (con la misura resta la sua).
   */
  function conAncore(r: LibroRec, a: Ancora): LibroRec {
    r = daVecchio(r);
    const ancora = { stampata: numeroO(a.stampata), pdf: a.pdf }, misurata = misurataDi(r);
    const out: LibroRec = { ...r, misurata, ancore: [...(r.ancore || []).filter(x => x.pdf !== a.pdf), ancora].sort((x, y) => x.pdf - y.pdf), fonte: 'mano' };
    if (!misurata || !misurata.tratti.length) out.mappaPer = firma(r);
    out.mappa = mappaDi(out);
    return out;
  }

  /** Stessa numerazione: tratti che partono dalle stesse pagine con gli stessi numeri (la fine dell'ultimo può cambiare). */
  const inizi = (m: MappaPag | null) => JSON.stringify((m ? m.tratti : []).map(t => [t.pdfDa, String(t.stampDa)]));

  /**
   * Misura nuova dal PDF: diventa `misurata`; la fonte scelta dallo studente (B/C/D) resta, le ancore stanno sopra.
   * U-204: ancore sospese con una versione vecchia tornano da sole se la misura è la stessa di allora (stessa numerazione).
   */
  function conMisura(r: LibroRec, m: MappaPag): LibroRec {
    r = daVecchio(r);
    const out: LibroRec = { ...r, misurata: m, fonte: r.fonte || 'auto', mappaPer: firma(r) }, s = r.sospesa;
    if (s && s.misurata && s.misurata.tratti.length && inizi(s.misurata) === inizi(m)) {
      out.ancore = [...s.ancore.filter(a => !(r.ancore || []).some(x => x.pdf === a.pdf)), ...(r.ancore || [])].sort((x, y) => x.pdf - y.pdf);
      delete out.sospesa;
    }
    out.mappa = mappaDi(out);
    return out;
  }

  /**
   * U-204 resto: la mappa è di una versione del PDF che non c'è più. Misura e ancore escono dalla mappa (chi la usa rimisura
   * o chiede, come per un libro nuovo); le ancore restano in `sospesa`, con la misura di allora per riconoscere la stessa numerazione.
   * Prova a 3 pagine e `pagineMano` si tolgono: erano della versione vecchia.
   */
  function sospendi(r: LibroRec): LibroRec {
    r = daVecchio(r);
    const misurata = misurataDi(r), ancore = [...(r.sospesa?.ancore || []).filter(a => !(r.ancore || []).some(x => x.pdf === a.pdf)), ...(r.ancore || [])];
    const out: LibroRec = { ...r, misurata: null, mappa: null };
    // allineamento 1 e 5 (11/12): anche l'esito della prova a 3 pagine e le pagine corrette a mano per microstep (pagine PDF
    // assolute, senza firma) erano della versione vecchia: «provata 3/3» non vale per un PDF mai provato
    delete out.ancore; delete out.mappaPer; delete out.sospesa; delete out.prova; delete out.pagineMano;
    if (ancore.length) out.sospesa = { misurata: misurata && misurata.tratti.length ? misurata : r.sospesa?.misurata || null, ancore: ancore.sort((x, y) => x.pdf - y.pdf) };
    return out;
  }
  /** «Riprendi»: le ancore sospese tornano sulla versione di adesso (una per pagina PDF, quelle date dopo vincono). */
  function riprendi(r: LibroRec): LibroRec {
    let out: LibroRec = { ...r }; delete out.sospesa;
    for (const a of r.sospesa?.ancore || []) if (!(r.ancore || []).some(x => x.pdf === a.pdf)) out = conAncore(out, a);
    return out;
  }
  /** «Scarta»: le ancore sospese si tolgono; la mappa di adesso non cambia. */
  const scarta = (r: LibroRec): LibroRec => { const out = { ...r }; delete out.sospesa; return out; };

  /** Selettore A–D: cambia fonte senza perdere ancore, indice e misura. */
  function conFonte(r: LibroRec, fonte: LibroRec['fonte']): LibroRec {
    r = daVecchio(r);
    const out: LibroRec = { ...r, misurata: misurataDi(r), fonte };
    out.mappa = mappaDi(out);
    return out;
  }

  /**
   * R3 (20/12, SCOUT 4–7): l'ancora che lo studente dà per la voce i. Una pagina del PDF che lascia fuori dal PDF le voci prima di questa (scarto che le porta sotto p. 1),
   * o che supera le pagine del PDF, è quasi sempre una svista («1» per «il capitolo inizia alla prima pagina del lettore»).
   * Solo struttura del libro: voci numerate che vengono prima. Restituisce il motivo del dubbio, o '' se la pagina è plausibile.
   */
  function dubbio(voci: VoceIndice[], i: number, pdf: number, N: number): string {
    if (N && pdf > N) return 'Il PDF ha ' + N + ' pagine: p. ' + pdf + ' non c’è.';
    const s = Number(voci[i] && voci[i].pagina), fuori = voci.slice(0, i).filter(x => /^\d+$/.test(String(x.pagina)) && Number(x.pagina) + pdf - s < 1);
    return fuori.length && s > 0 ? 'Con p. ' + pdf + ', «' + fuori[0].capitolo + '»' + (fuori.length > 1 ? ' e altre ' + (fuori.length - 1) + ' voci' : '') + ' prima di «' + voci[i].capitolo + '» starebbero fuori dal PDF.' : '';
  }

  /** Prova a 3 pagine: le risposte sbagliate diventano ancore B; l'esito «k/n» resta nel record. */
  function conProva(r: LibroRec, risposte: Array<{ pdf: number; stampata: PaginaStampata; letta: string }>, quando: string): LibroRec {
    const norma = (x: unknown) => String(x == null ? '' : x).trim().toLowerCase();
    let out: LibroRec = { ...r, misurata: misurataDi(r) };
    let ok = 0;
    for (const x of risposte) {
      if (norma(x.letta) === norma(x.stampata)) { ok++; continue; }
      if (norma(x.letta)) out = conAncore(out, { pdf: x.pdf, stampata: x.letta });
    }
    out.prova = { quando, ok, tot: risposte.length };
    return out;
  }

  return { misurataDi, mappaDi, daVecchio, indietro, valida, conAncore, conMisura, conFonte, conProva, sospendi, riprendi, scarta, dubbio };
})();
