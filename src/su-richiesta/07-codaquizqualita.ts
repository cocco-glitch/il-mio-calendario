// ============================================================
// 07-codaquizqualita.ts - P0-C: qualita per domanda/pacchetto, deduplica e innesto.
// La validazione e' locale. Solo le domande bocciate vanno alla correzione AI, massimo tre volte.
// ============================================================

interface EsitoValidazioneDomandaQuiz {
  id: string;
  domanda: DomAI;
  stato: 'pronta' | StatoQualitaDomandaQuiz;
  tentativi: number;
  motivi: string[];
  pagine: number[];
  cronologia?: TentativoRevisioneQuiz[];
}

const CodaQuizQualita = (() => {
  const STOP = new Set(['alla', 'alle', 'anche', 'come', 'con', 'cosa', 'dalla', 'delle', 'dello', 'dove', 'nella', 'nelle', 'oltre', 'pagina', 'perche', 'quale', 'sono', 'sulla', 'sulle', 'viene']);
  const testo = (v: unknown) => typeof v === 'string' ? v.trim() : '';
  const nomeNorm = (s: string) => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').trim();
  const parole = (s: string) => (String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').match(/[a-z0-9]{4,}/g) || []).filter(x => !STOP.has(x));
  const numeri = (s: string) => (s.toLowerCase().match(/[a-z0-9]*\d[a-z0-9]*/g) || []).map(x => '#' + x);
  /** Firma esatta: parole e numeri (B2: con dati diversi lo stesso esercizio non è un doppione). */
  const firma = (q: DomAI) => [...parole(testo(q.domanda)), ...numeri(testo(q.domanda))].join(' ');
  /** B2: radici (6 lettere) di domanda + risposta corretta. Due domande con Jaccard ≥ 0,5 chiedono la stessa cosa con parole
   *  diverse (es. «Perché la mediana è robusta?» / «Quale indice è robusto perché non risente degli estremi?» → mediana).
   *  Numeri e sigle con cifre restano interi ('#…'): stesso esercizio con dati diversi (o caso 1 / caso 2) non è un doppione;
   *  serve anche la stessa risposta (radici in comune): due domande sugli stessi dati con risposte diverse chiedono cose diverse. */
  const SOGLIA_QUASI = 0.5;
  type Radici = { t: Set<string>; r: Set<string> };
  const radiciDi = (s: string) => [...parole(s).filter(x => !/\d/.test(x)).map(x => x.slice(0, 6)), ...numeri(s)];
  function radici(q: DomAI): Radici {
    const op = Array.isArray(q.opzioni) ? q.opzioni : [], e = Number(q.esatta), ris = Number.isInteger(e) && op[e] != null ? String(op[e]) : '';
    return { t: new Set(radiciDi(testo(q.domanda) + ' ' + ris)), r: new Set(radiciDi(ris)) };
  }
  const comuni = (a: Set<string>, b: Set<string>) => { let n = 0; a.forEach(x => { if (b.has(x)) n++; }); return n; };
  function quasiUguale(a: Radici, b: Radici): boolean {
    const dati = (s: Set<string>) => [...s].filter(x => x[0] === '#').sort().join(' ');
    if (a.t.size < 3 || b.t.size < 3 || dati(a.t) !== dati(b.t)) return false;
    if (a.r.size && b.r.size && comuni(a.r, b.r) * 2 < Math.min(a.r.size, b.r.size)) return false;
    // stessa risposta articolata (≥ 4 radici quasi identiche) = stesso fatto chiesto con un'altra domanda
    const nr = comuni(a.r, b.r);
    if (a.r.size >= 4 && b.r.size >= 4 && nr / (a.r.size + b.r.size - nr) >= 0.6) return true;
    const n = comuni(a.t, b.t);
    // stessa risposta esatta e la domanda più corta quasi tutta contenuta nell'altra (riformulazione più lunga)
    if (a.r.size && nr === a.r.size && nr === b.r.size && n >= 0.6 * Math.min(a.t.size, b.t.size)) return true;
    return n / (a.t.size + b.t.size - n) >= SOGLIA_QUASI;
  }
  /** 09/12 (collaudo con AI vera: 4 doppioni su 18 pronte, es. «in quante parti si divide…» ×2 sulla stessa frase): stessa frase citata
   *  e stessa risposta, o domanda molto simile, è la stessa domanda parafrasata. Due domande diverse sulla stessa frase restano. */
  const citaz = (q: DomAI) => ((q.citazioni as { t?: unknown }[] | undefined) || []).map(c => String(c && (c.t || c) || '').toLowerCase().replace(/[^a-z0-9]+/g, '')).filter(x => x.length > 15);
  const jac = (a: string[], b: string[]) => { const A = new Set(a), B = new Set(b), n = comuni(A, B); return n / Math.max(1, A.size + B.size - n); };
  const risDi = (q: DomAI) => radiciDi(String((q.opzioni as unknown[] | undefined)?.[Number(q.esatta)] ?? (q.risposte as unknown[] | undefined)?.[0] ?? ''));
  /** 10/12 (collaudo notturno, fisica-it v6: 3 coppie su 12 nella stessa unità): la frase in comune può essere una qualsiasi delle citazioni;
   *  una risposta con almeno 2 parole piene tutte contenute nell'altra è lo stesso fatto. Una risposta di una sola parola piena contro una più
   *  lunga non basta («Mitochondria» / «Mitochondria matrix»: due fatti). */
  function gemella(a: DomAI, b: DomAI): boolean {
    const x = citaz(a), y = citaz(b);
    if (!x.some(u => y.some(v => u.includes(v) || v.includes(u)))) return false;
    const A = new Set(risDi(a)), B = new Set(risDi(b)), n = comuni(A, B), min = Math.min(A.size, B.size);
    const stessa = (min >= 2 || A.size === B.size) && n / Math.max(1, A.size + B.size - n) >= .5;
    return stessa || (min >= 2 && n === min) || jac(radiciDi(testo(a.domanda)), radiciDi(testo(b.domanda))) >= .55;
  }
  /** N78: `altre` = le domande della materia. Uguale, quasi uguale (stesse regole della coda) o gemella di una di loro. */
  function doppia(q: DomAI, altre: DomAI[]): boolean {
    const f = firma(q), a = radici(q);
    return altre.some(y => firma(y) === f || quasiUguale(a, radici(y)) || gemella(q, y));
  }
  /** N78: domande che il quiz dell'argomento ha e che questo lavoro non ha fatto (altri dispositivi, o lavori di prima). */
  function daAltri(l: LavoroQuiz): number {
    const mie = new Set((l.risultati || []).map(q => 'q-drv-' + String(q.id))), pid = l.specifica.pianoId, uid = l.specifica.microstep;
    return new Set(ArchivioQuiz.quizTutti().filter(r => r.codaId && !r.deleted && r.pianoId === pid && ArchivioQuiz.uidDi(r) === uid).flatMap(r => r.domande.map(d => d.id)).filter(id => !mie.has(id))).size;
  }
  function pagineCitate(q: DomAI): number[] {
    const out = new Set<number>(), s = [q.fonte, q.sourceRef, q.spiegazione].map(testo).join(' '), re = /(?:^|[^\p{L}])(?:pagin[ae]|page|pag\.?|pp?\.?)[\s:]*(\d+)/giu;   // «cap. 3» e «step 4» non sono pagine
    let m: RegExpExecArray | null; while ((m = re.exec(s))) out.add(Number(m[1]));
    return [...out].filter(n => n > 0).sort((a, b) => a - b);
  }
  /** Se il provider cita una pagina inesistente, usa il riscontro nel micro-batch senza spendere un'altra richiesta. */
  function allineaFonteLocale(q0: DomAI, pagine: PaginaSorgenteQuiz[]): DomAI {
    const citate = new Set(pagineCitate(q0));
    if (pagine.some(p => citate.has(p.n))) return q0;
    const esatta = Number(q0.esatta), opzioni = Array.isArray(q0.opzioni) ? q0.opzioni : [];
    const chiavi = new Set(parole([q0.domanda, Number.isInteger(esatta) ? opzioni[esatta] : '', q0.spiegazione].map(String).join(' ')));
    let migliore: PaginaSorgenteQuiz | null = null, punti = 0;
    for (const p of pagine) {
      const pp = new Set(parole(p.testo)); let n = 0; chiavi.forEach(k => { if (pp.has(k)) n++; });
      if (n > punti) { punti = n; migliore = p; }
    }
    if (!migliore || punti < 2) return q0;
    const fonte = 'Pagina ' + migliore.n, citazione = '[[Fonte, p. ' + migliore.n + ']]', q: DomAI = { ...q0, fonte, sourceRef: fonte };
    const sp = testo(q.spiegazione);
    q.spiegazione = sp ? (sp.includes('[[') ? sp.replace(/\[\[[^\]]+\]\]/g, citazione) : sp + ' ' + citazione) : citazione;
    return q;
  }
  function motivi(q: DomAI, pagine: PaginaSorgenteQuiz[], firme: Set<string>, ids: Set<string>, simili: Radici[] = []): { motivi: string[]; pagine: number[] } {
    const id = testo(q.id) || '(senza id)', out: string[] = [], v = Validatore.valida([q]);
    for (const x of v.bloccanti.get(id) || []) out.push('Formato: ' + x);
    // Nella coda a quantità libera il bias di lunghezza si decide sull'insieme, non boccia da solo una domanda.
    for (const p of v.qualita.filter(p => p.sev === 'err' && p.msg !== 'la risposta corretta è marcatamente più lunga dei distrattori')) out.push('Didattica: ' + p.msg);
    const f = firma(q), r = radici(q);
    if (!f || firme.has(f) || simili.some(s => quasiUguale(r, s))) out.push('Deduplica: domanda uguale o quasi uguale a una già presente');
    if (ids.has(id)) out.push('Deduplica: ID già presente');
    const cit = pagineCitate(q), disponibili = new Map(pagine.map(p => [p.n, p.testo])), valide = cit.filter(n => disponibili.has(n));
    if (!valide.length) out.push('Fonte: manca una pagina presente nel micro-batch');
    else {
      const base = new Set(valide.flatMap(n => parole(disponibili.get(n) || ''))), qpar = new Set(parole([q.domanda, q.spiegazione, ...(Array.isArray(q.opzioni) ? q.opzioni : [])].map(String).join(' ')));
      let comuni = 0; qpar.forEach(x => { if (base.has(x)) comuni++; });
      if (comuni < 2) out.push('Fonte: la domanda non ha riscontro testuale sufficiente nelle pagine citate');
    }
    return { motivi: [...new Set(out)], pagine: valide };
  }
  function validaDomande(qs: DomAI[], pagine: PaginaSorgenteQuiz[], esistenti: DomAI[] = [], tentativi = 0,riallinea=true): EsitoValidazioneDomandaQuiz[] {
    const firme = new Set(esistenti.map(firma).filter(Boolean)), ids = new Set(esistenti.map(q => testo(q.id)).filter(Boolean)), out: EsitoValidazioneDomandaQuiz[] = [];
    const simili = esistenti.map(radici);
    for (const q0 of qs) {
      const base: DomAI = { sottoStep: '', categoria: 'prioritaria', tipoItem: '', coppiaGemellaId: '', ...q0 };
      const riparata = (Validatore.ripara([base]).qs[0] || base) as DomAI, q = riallinea?allineaFonteLocale(riparata, pagine):riparata;
      const id = testo(q.id) || 'senza-id-' + (out.length + 1), r = motivi(q, pagine, firme, ids, simili);
      const stato: EsitoValidazioneDomandaQuiz['stato'] = r.motivi.length ? (tentativi >= 3 ? 'da_rivedere' : 'da_correggere') : 'pronta';
      out.push({ id, domanda: q, stato, tentativi, motivi: r.motivi, pagine: r.pagine.length ? r.pagine : pagine.map(p => p.n) });
      firme.add(firma(q)); ids.add(id); simili.push(radici(q));
    }
    return out;
  }
  function rapporto(pronte: DomAI[], revisioni: RevisioneDomandaQuiz[], ora = Date.now()): RapportoQualitaCodaQuiz {
    const tutte = [...pronte, ...revisioni.map(r => r.domanda)].filter(q => q.motore !== 'cervello'), v = Validatore.valida(tutte);   // B3: 5 opzioni, già controllate dal cervello
    return { pronte: pronte.length, daCorreggere: revisioni.filter(r => r.stato === 'da_correggere').length,
      daRivedere: revisioni.filter(r => r.stato === 'da_rivedere').length,
      // La coda genera una quantita scelta (1..200): il vincolo storico di 18 vale per gli import a schede,
      // non per questo rapporto. Gli altri controlli globali restano visibili.
      problemiPacchetto: v.insieme.filter(p => !/ha \d+ domande invece di \d+/.test(p.msg)).map(p => p.msg), aggiornatoIl: ora };
  }
  /** Il controllo locale produce candidati; nel percorso da lettura non certifica la scienza. */
  function perStudio(esiti:EsitoValidazioneDomandaQuiz[],richiesta:boolean):EsitoValidazioneDomandaQuiz[]{
    if(!richiesta)return esiti;
    // 06/12: la buona in attesa della verifica dello studente è marcata (daVerificare): occupa il posto, una bocciata no
    return esiti.map(e=>e.stato==='pronta'?{...e,domanda:{...e.domanda,daVerificare:true},stato:'da_rivedere',motivi:[...e.motivi,
      'Formato controllato. Verifica fonte, risposta e spiegazione nella revisione scientifica prima di misurare la padronanza.']}:e);
  }
  function promptCorrezione(rs: RevisioneDomandaQuiz[], pagine: PaginaSorgenteQuiz[]): Array<{ role: string; content: string }> {
    const qs = rs.map(r => r.domanda), v = Validatore.valida(qs), problemi = [...v.qualita.filter(p => p.sev === 'err')];
    for (const r of rs) for (const m of r.motivi) problemi.push({ sev: 'err', id: r.id, msg: m } as ProblemaQ);
    const base = Validatore.promptCorrezione(qs, problemi), prima = pagine.map(p => '\n--- PAGINA ' + p.n + ' ---\n' + p.testo).join('');
    // 11/12 (allineamento della variante L, B): col cervello caricato, le frasi citate ± k delle domande da correggere al posto delle pagine intere
    // se la finestra non è disponibile o fallisce, le pagine intere: mai una correzione persa per questo (scarto minimo)
    let w = prima;
    try { if (typeof CervelloQuiz !== 'undefined' && pagine.length) w = CervelloQuiz.finestra([{ nome: '', id: '', pagine: '', testo: pagine.map(p => '[[Pagina ' + p.n + ']]\n' + p.testo).join('\n\n') }],
      qs.flatMap(q => Array.isArray(q.citazioni) ? q.citazioni : []), prima); } catch { w = prima; }
    const fonte = w === prima ? prima : '\n' + w;
    return [{ role: 'system', content: 'Correggi solo le domande elencate. Restituisci esclusivamente un array JSON di patch con id e soli campi modificati. Non riscrivere domande pronte, non contare e non fare riepiloghi.' },
      { role: 'user', content: base + '\n\nOgni fonte/sourceRef deve essere "Pagina N" e la spiegazione deve citare [[Fonte, p. N]], usando solo le pagine seguenti.' + fonte }];
  }
  function applicaCorrezioni(rs: RevisioneDomandaQuiz[], risposta: unknown, pagine: PaginaSorgenteQuiz[], esistenti: DomAI[], riallinea = true): EsitoValidazioneDomandaQuiz[] {
    const qs = rs.map(r => r.domanda), v = Validatore.valida(qs), problemi = [...v.qualita.filter(p => p.sev === 'err')];
    for (const r of rs) for (const m of r.motivi) problemi.push({ sev: 'err', id: r.id, msg: m } as ProblemaQ);
    const piano = DiagnosiQuiz.pianoPatch(qs, problemi), letto = DiagnosiQuiz.leggiPatch(JSON.stringify(risposta)), patch = 'patch' in letto ? letto.patch : [];
    const ap = DiagnosiQuiz.applicaPatch(qs, patch, piano), applicate = ap.qs as DomAI[], idsPatch = new Set(patch.map(p => testo(p.id)).filter(Boolean));
    const out: EsitoValidazioneDomandaQuiz[] = [], gia = esistenti.slice();
    rs.forEach((r, i) => {
      const tentativi = r.tentativi + 1, e = validaDomande([applicate[i] || r.domanda], pagine, gia, tentativi, riallinea)[0];
      const rifiuto = ap.rifiutate.find(x => x.startsWith(r.id + ':'));
      if ((!idsPatch.has(r.id) || rifiuto) && e.stato !== 'pronta') e.motivi = [...new Set([rifiuto ? 'Correzione: ' + rifiuto : 'Correzione: nessuna patch ricevuta per questa domanda', ...e.motivi])];
      e.cronologia = [...(r.cronologia || []), { tentativo: tentativi, motivi: e.motivi.slice(), campi: piano[r.id] || [], esito: e.stato }];
      out.push(e); if (e.stato === 'pronta') gia.push(e.domanda);
    });
    return out;
  }
  function pacchetto(l: LavoroQuiz): PacchettoDrive {
    const step0 = testo(l.specifica.step), m = /(\d+(?:\.\d+)*)\s*$/.exec(step0), sotto = m ? m[1] : '';
    if (!sotto) throw new Error('indica uno step numerico (per esempio 3.3) prima dell’innesto');
    const materia = testo(l.specifica.materia) || 'Materia';
    const codiceDato = testo(l.specifica.codiceMateria).toUpperCase().replace(/[^A-Z]/g, '');
    const materiaCorso = typeof Studio !== 'undefined' ? Studio.pkStep().flatMap(p => p.materie).find(m => nomeNorm(m.nome) === nomeNorm(materia)) : undefined;
    const codice = codiceDato || (materiaCorso ? materiaCorso.m : typeof materiaPerNome === 'function' ? materiaPerNome(materia) : materia.charAt(0).toUpperCase());
    const micro = testo(l.specifica.microstep) || sotto + '.1';
    const stepId = /[a-z]/i.test(step0) ? step0.toLowerCase().replace(/\s+/g, '-') : materia.toLowerCase().replace(/[^a-z0-9]+/g, '-') + '-' + sotto;
    return { meta: { materia, codiceMateria: codice, stepId, sottoStep: sotto, titolo: testo(l.specifica.argomento) || materia },
      quiz: (l.risultati || []).map(q => ({ ...q, sottoStep: testo(q.sottoStep) || micro })) as QuizDrive[] };
  }
  /** Le sole domande gia' pronte, tradotte per una prova locale senza statistiche e senza innesto. */
  function domandeProva(l: LavoroQuiz): DomB[] {
    const sk = 'prova-coda-' + l.id, step = testo(l.specifica.step) || 'coda-' + l.id;
    return (l.risultati || []).map(q => ImportaQuiz.domanda(q as QuizDrive, sk, step)).filter((q): q is DomB => !!q);
  }
  function innesta(l: LavoroQuiz): InnestoRec {
    if (l.account !== CodaQuiz.accountAttuale()) throw new Error('il lavoro appartiene a un altro account');
    if (l.stato !== 'completato') throw new Error('completa prima validazione e correzioni');
    if (!(l.risultati || []).length) throw new Error('non ci sono domande pronte da innestare');
    const p = ImportaQuiz.rinumera(pacchetto(l)), t = ImportaQuiz.traduci(p), d = ImportaQuiz.proponi(t), sc = { corso: d.corsi[0].id, piano: d.piani[0].id, data: d.piani[0].data || ymd(oggi()) };
    return ImportaDrive.salva(t, sc, 'coda:' + l.id, { accumula: true, rapporto: Validatore.rapporto(p, { completo: true }) });
  }
  /** 05/12 (scelta utente): un'unità di un piano AI completata diventa il quiz di quell'unità, nello stesso archivio di Crea quiz
   *  (qcreato con pianoId e uid): il pulsante «Quiz» delle voci dell'unità lo trova. Idempotente: stesso id, domande aggiornate. */
  /** `subito` (N78, «Completa»): dopo ogni lotto, così un altro dispositivo vede presto le domande nuove e non le rifà. */
  async function innestaUnita(l: LavoroQuiz, subito = false): Promise<LavoroQuiz> {
    const pianoId = testo(l.specifica.pianoId), uid = testo(l.specifica.microstep);
    // 06/12 (scelta dell'utente): anche un'unità parziale (8/11) mette nel quiz le domande buone; resta segnata «da completare»
    if (!pianoId || !uid || !(subito || /^(completato|in_pausa|annullato)$/.test(l.stato)) || !(l.risultati || []).length) return l;
    let id = l.innestoId && Stato.prendi(l.innestoId) ? l.innestoId : testo(l.specifica.quizId) || 'qc-coda-' + l.id.replace(/[^a-z0-9-]/gi, '').slice(-24);
    while (Stato.rec.get(id)?.deleted) id += 'b';   // N84: eliminato tutto e rifatto: nome nuovo, se no l'eliminazione rimasta su un altro dispositivo toglieva anche le domande nuove
    const step = testo(l.specifica.step) || uid;
    await ArchivioQuiz.pronto();
    // N78: le domande già nel quiz restano come sono (corrette a mano, o di un altro dispositivo) e quelle già messe una volta non tornano
    const prima = ArchivioQuiz.quiz(id), gia = prima && !prima.deleted ? prima.domande : [], messe = new Set([...gia.map(d => d.id), ...(gia.length ? l.innestate || [] : []).map(x => 'q-drv-' + x)]);
    const sue = (l.risultati || []).map(q => ImportaQuiz.domanda(q as QuizDrive, id, step)).filter((q): q is DomB => !!q).map(q => ({ ...q, sk: id })), domande = gia.concat(sue.filter(q => !messe.has(q.id)));
    const fonte = testo(l.specifica.fileNome);
    await ArchivioQuiz.salvaQuiz({ ...(prima || {}), id, type: 'qcreato', updatedAt: prima?.updatedAt || 0, titolo: testo(l.specifica.argomento) || uid, argomento: testo(l.specifica.argomento) || uid,
      materia: testo(l.specifica.materia) || 'Studio', cosa: 'coda del piano', pianoId, uid, codaId: prima?.codaId || l.id, chieste: Math.max(prima?.chieste || 0, l.chieste || 0) || undefined, fonti: fonte ? [{ id: testo(l.specifica.fileId) || fonte, nome: fonte,
      pagine: l.specifica.pagineDa ? String(l.specifica.pagineDa) + '–' + String(l.specifica.pagineA) : '' }] : [], domande, creato: prima?.creato || new Date().toISOString(),
      modelli: [...new Set([
        ...(l.specifica.quizId ? prima?.modelli || [] : []), ...(l.checkpoint || []).map(c => c.modello).filter(Boolean)])], scartate: 0, 
      misure: l.specifica.quizId && l.innestoId && prima ? prima.misure : [...(l.specifica.quizId && prima?.misure ? prima.misure : []), ...(l.checkpoint || []).flatMap(c => c.misure || [])] } as QCreato);   // 07/12: misure dei lotti nel quiz dell'unità
    if (l.specifica.carte && typeof FineQuiz !== 'undefined') carteUnita(pianoId, uid, testo(l.specifica.argomento).split(' · ')[0] || uid, sue);   // le carte solo dalle domande di questo lavoro
    // le domande sono già nel quiz: se intanto un'altra finestra ha tolto il lavoro dalla coda non è un errore (CI del 31/12, carta_aggiunta)
    return CodaQuiz.segnaInnesto(l.account, l.id, id, undefined, (l.risultati || []).map(q => String(q.id))).catch((e: Error) => { if (/non trovato/.test(e.message)) return { ...l, innestoId: id }; throw e; });
  }
  /** N78.g (31/12): domande pronte, già pagate, di un lavoro finito o in pausa che non sono mai arrivate nel quiz (l'innesto era caduto): entrano adesso. Prima contavano come pronte e il quiz non le aveva.
   *  Chi ha `innestoId` senza l'elenco `innestate` è nato prima di N78 ed era a posto: rifarlo riporterebbe le domande tolte a mano. */
  async function ferme(L: LavoroQuiz[]): Promise<void> {
    for (let l of L) try {
      const nuove = (l.risultati || []).filter(q => l.innestate ? !l.innestate.includes(String(q.id)) : !l.innestoId);
      if (!nuove.length || !/^(completato|in_pausa|annullato)$/.test(l.stato) || !l.specifica.microstep || CodaQuiz.inVolo.has(l.id) || Stato.rec.get('pk-' + l.specifica.pianoId)?.deleted) continue;
      // intanto un altro dispositivo può aver scritto la stessa domanda con altre parole: stesso confronto della generazione. La doppia esce dal lavoro, così non si riprova a ogni apertura
      await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined'); const altre = CervelloQuiz.dellaMateria(l);
      const via = nuove.filter(q => doppia(q, CervelloQuiz.confrontabili(q, altre)) || CervelloQuiz.tolta(String(q.id))); if (via.length) l = await CodaQuiz.senza(l.account, l.id, via);
      // senza un quiz suo entra in quello che l'argomento ha già (di un altro dispositivo): se no ne restavano due (D, 31/12)
      const q = l.innestoId || l.specifica.quizId ? null : ArchivioQuiz.quizTutti().filter(r => r.codaId && r.pianoId === l.specifica.pianoId && ArchivioQuiz.uidDi(r) === l.specifica.microstep && r.domande.length).map(r => r.id).sort()[0];
      if (q && l.stato === 'annullato') continue;   // N123: annullato e poi rifatto: l'argomento ha già il suo quiz
      await innestaUnita(q ? { ...l, specifica: { ...l.specifica, quizId: q } } : l);
    } catch (e) { console.warn('CodaQuiz: domande ancora fuori dal quiz', e); }
  }
  /** 16/12 notte («Prepara la giornata» con le flashcard): le domande pronte che stanno in piedi da sole (FineQuiz.daPronte, 0 token)
   *  → un mazzo per argomento sotto il mazzo del piano. Id fissi e Carte.riempi: rigenerare non duplica, i ripassi restano. */
  const mazzoUnita = (pianoId: string, uid?: string) => mazzoPiano(pianoId, uid);   // G-4: il calcolo sta in 07-carte (app.js)
  function carteUnita(pianoId: string, uid: string, titolo: string, domande: DomB[]): number {
    const c = FineQuiz.daPronte(domande);
    if (!c.length || Stato.rec.get('pk-' + pianoId)?.deleted) return 0;   // 21/12: un piano eliminato non si ricrea i mazzi dal lotto in volo
    const id = creaMazzoPiano(pianoId, uid, titolo);
    Carte.riempi(id, c.map(x => ({ f: x.f, r: x.r, tag: 'quiz' }))); return c.length;
  }
  /** 21/12: le unità finite mentre il piano era eliminato non hanno avuto le carte: rimesso il piano («Annulla»), si creano adesso (0 token).
   *  Un mazzo eliminato dall'utente ha la sua lapide e non torna. */
  function carteMancanti(L: LavoroQuiz[]): void {
    for (const l of L) {
      const pid = testo(l.specifica.pianoId), uid = testo(l.specifica.microstep), pk = Stato.rec.get('pk-' + pid);
      if (!l.specifica.carte || !l.innestoId || !uid || !pk || pk.deleted || Stato.rec.get(mazzoUnita(pid, uid)) || typeof FineQuiz === 'undefined') continue;
      const q = ArchivioQuiz.quiz(l.innestoId);
      if (q && !q.deleted) carteUnita(pid, uid, testo(l.specifica.argomento).split(' · ')[0] || uid, q.domande);
    }
  }
  return { firma, gemella, doppia, daAltri, pagineCitate, allineaFonteLocale, validaDomande, perStudio, rapporto, promptCorrezione, applicaCorrezioni, pacchetto, domandeProva, innesta, innestaUnita, ferme, carteUnita, carteMancanti, mazzoUnita };
})();
