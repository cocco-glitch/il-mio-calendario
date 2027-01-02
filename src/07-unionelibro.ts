// 07-unionelibro.ts — 22/12: le modifiche a uno stesso libro fatte su due dispositivi si uniscono, non «vince l'ultimo» (SCOUT 18, proposta 15).
// Prima, in 30 coppie di modifiche su 30, quella più vecchia spariva: un PDF aggiunto, dodici pagine lette, le pagine confermate.
// Lo usano Stato.unisci, il conto dell'import e il ponte (UnioneRec). Puro: niente DOM, Stato o rete. Test: test/libro_unione.py.
//
// - Vince updatedAt (a parità: ordine canonico); al vincitore si aggiunge ciò che non ha. Se cambia qualcosa la data è la più alta + 1 ms.
// - PDF: per id. Una versione sostituita (`precedenti`) non torna. Nel cestino di qua e attivo di là: vale il gesto più recente.
//   Eliminato per sempre: lo dice `pdfVia`, se no l'altra copia lo rimetterebbe.
// - Letture, pagine confermate, verifiche: per passo; lo stesso passo si unisce se le pagine sono le stesse, se no vale il più recente.
// - Numerazione (fonte, misura, ancore, mappa): un blocco solo, intero da una copia e mai mescolato: la mappa si calcola da misura e ancore insieme.
// - Nome, materia e cartella: quelli del vincitore (togliere la cartella cancella il campo: «manca» non vuol dire «mai scelta»).
const UnioneLibro = (() => {
  type Cestinato = PdfLibro & { via: number; pos?: number };
  type Prec = NonNullable<PdfLibro['precedenti']>[number];
  type Blocco = 'fonte' | 'mappa' | 'misurata' | 'mappaPer' | 'ancore' | 'sospesa' | 'prova' | 'pagineMano';
  const BLOCCO: Blocco[] = ['fonte', 'mappa', 'misurata', 'mappaPer', 'ancore', 'sospesa', 'prova', 'pagineMano'];
  const testo = (x: unknown): string => JSON.stringify(StatQC.canon(x)) || '';
  const lista = <T>(x: T[] | undefined): T[] => Array.isArray(x) ? x.filter(y => !!y) : [];

  // ---------- pdfVia: l'UNICO posto che legge e scrive il segno. +data = eliminato per sempre; −data = rimesso apposta (ricaricato o
  // ripristinato dal cestino). Vale la data più recente in valore assoluto; a pari data vince «rimesso», per non perdere niente. ----------
  type Via = Record<string, number>;
  const VIA_MAX = 50;
  /** Attivo e segnato «eliminato» nello stesso record: l'ha rimesso chi non scrive il segno (un dispositivo con l'app di prima del 22/12). Vale come rimesso. */
  function viaDi(l: LibroRec): Via {
    const v: Via = l.pdfVia && typeof l.pdfVia === 'object' ? { ...l.pdfVia } : {};
    for (const p of lista(l.pdf)) if (p.id && v[p.id] > 0) v[p.id] = -Math.max(v[p.id], l.updatedAt || 0);
    return v;
  }
  function unisciVia(a: Via, b: Via): Via {
    const r: Via = { ...a };
    for (const id in b) { const x = r[id] || 0, y = b[id]; if (Math.abs(y) > Math.abs(x) || Math.abs(y) === Math.abs(x) && y < x) r[id] = y; }
    return Object.fromEntries(Object.entries(r).sort((x, y) => Math.abs(y[1]) - Math.abs(x[1]) || (x[0] < y[0] ? -1 : 1)).slice(0, VIA_MAX));
  }
  /** Segna un PDF come eliminato per sempre (`via`) o rimesso apposta. */
  const segna = (l: LibroRec, id: string, via: boolean, quando: number): LibroRec => ({ ...l, pdfVia: unisciVia(viaDi(l), { [id]: via ? quando : -quando }) });

  /** Ricaricato dopo averlo eliminato per sempre: resta. Senza segno di prima il libro non cambia. */
  const rimesso = (l: LibroRec, id?: string): LibroRec => id && l.pdfVia?.[id] ? segna(l, id, false, Date.now()) : l;

  // ---------- PDF ----------
  const ver = (p: { id?: string; versione?: string }): string => (p.id || '') + '@' + (p.versione || '');
  const superata = (p: PdfLibro, da: PdfLibro): boolean => ver(p) !== ver(da) && lista(da.precedenti).some(x => ver(x) === ver(p));
  /** Tutte e due si elencano a vicenda (una è tornata alla versione di prima): vale il cambio più recente. */
  const cambiata = (p: PdfLibro, da: PdfLibro): number => Math.max(...lista(da.precedenti).filter(x => ver(x) === ver(p)).map(x => x.quando || 0));
  const precedenti = (l: Prec[]): Prec[] => {
    const m = new Map<string, Prec>();
    // 24/12: la stessa versione nelle due copie: vale la voce più recente, con ciò che sa solo l'altra (nome, copia su Drive)
    for (const x of l) { const k = ver(x), y = m.get(k); if (!y) { m.set(k, x); continue; } const [n, o] = primo(x, y), r = { ...n } as Rec & Prec; for (const c of ['nome', 'drive', 'pagine'] as const) if (r[c] === undefined && o[c] !== undefined) (r as any)[c] = o[c]; m.set(k, r); }
    return Array.from(m.values()).sort((x, y) => (y.quando || 0) - (x.quando || 0) || (ver(x) < ver(y) ? -1 : 1)).slice(0, 5);
  };
  /** Lo stesso PDF nelle due copie: la versione più nuova; se è la stessa, i campi che le mancano (copia su Drive, pagine). */
  function unPdf(p: PdfLibro, q: PdfLibro, quando: number): PdfLibro {
    const nuova = superata(p, q) && (!superata(q, p) || cambiata(p, q) > cambiata(q, p)) ? q : p, altra = nuova === p ? q : p, r: Rec = { ...nuova } as unknown as Rec, prec = lista(nuova.precedenti).concat(lista(altra.precedenti));
    if (ver(p) === ver(q)) for (const k in altra) { const c = k as keyof PdfLibro; if ((r as unknown as PdfLibro)[c] === undefined && altra[c] !== undefined) (r as any)[c] = altra[c]; }
    else if (altra.id) prec.push(versioneDi(altra, superata(altra, nuova) ? 0 : quando));   // due versioni nuove insieme: l'altra resta tra le precedenti; già superata: solo ciò che le manca
    const l = precedenti(prec).filter(x => ver(x) !== ver(nuova)); if (l.length) (r as unknown as PdfLibro).precedenti = l;
    return r as unknown as PdfLibro;
  }
  function pdf(v: LibroRec, o: LibroRec, via: Via): { pdf: PdfLibro[]; pdfCestino: Cestinato[] } {
    const attivi = lista(v.pdf).slice(), cestino = lista(v.pdfCestino).slice();
    for (const q of lista(o.pdf)) {
      let i = q.id ? attivi.findIndex(p => p.id === q.id) : -1; if (i < 0) i = attivi.findIndex(p => p.nome === q.nome);
      if (i >= 0) attivi[i] = unPdf(attivi[i], q, o.updatedAt || 0); else attivi.push(q);
    }
    for (const q of lista(o.pdfCestino)) { const i = cestino.findIndex(p => p.id === q.id); if (i < 0) cestino.push(q); else if (q.via > cestino[i].via) cestino[i] = q; }
    const viaPer = new Map(cestino.map(p => [p.id, p.via])), eliminato = (id?: string) => !!id && via[id] > 0;
    const nelCestino = (id?: string) => !!id && viaPer.has(id) && !(via[id] < 0 && -via[id] >= viaPer.get(id)!);
    const su = attivi.filter(p => !eliminato(p.id) && !nelCestino(p.id)), qui = new Set(su.map(p => p.id));
    if (su.some(p => p.segmentoDa)) su.sort((a, b) => (a.segmentoDa || 1) - (b.segmentoDa || 1));   // un libro a parti resta in ordine di pagina (U-036)
    return { pdf: su, pdfCestino: cestino.filter(p => !eliminato(p.id) && !qui.has(p.id)) };
  }

  // ---------- Numerazione ----------
  /** Quanto sa una copia: le pagine confermate dallo studente contano più della misura. −1 = è di una versione del PDF che non c'è più. */
  function sa(l: LibroRec, attivi: PdfLibro[]): number {
    const per = l.mappaPer || lista(l.pdf).map(p => [p.nome, p.id || '', p.versione || ''] as [string, string, string]);
    const n = lista(l.ancore).length * 4 + (l.misurata?.tratti?.length ? 2 : 0) + (l.mappa?.tratti?.length ? 1 : 0);
    return n && per.some(([nome, id, v]) => attivi.some(p => p.nome === nome && (!!id && (p.id || '') !== id || !!v && (p.versione || '') !== v))) ? -1 : n;
  }

  // ---------- Ciò che è diviso per passo ----------
  type Quando = { quando?: number };
  const primo = <T extends Quando>(a: T, b: T): [T, T] => ((a.quando || 0) - (b.quando || 0) || (testo(a) >= testo(b) ? 1 : -1)) > 0 ? [a, b] : [b, a];
  const insieme = (a: string[] | undefined, b: string[] | undefined): string[] => Array.from(new Set(lista(a).concat(lista(b))));
  function perPasso<T extends Quando>(a: Record<string, T> | undefined, b: Record<string, T> | undefined, due: (nuovo: T, altro: T, k: string) => T = x => x): Record<string, T> | undefined {
    if (!a || !b) return a || b;
    const r = { ...a }; for (const k in b) if (b[k]) { const x = r[k]; if (x) { const [n, o] = primo(x, b[k]); r[k] = due(n, o, k); } else r[k] = b[k]; }
    return r;
  }
  const lettura = (n: LetturaFonteStudio, o: LetturaFonteStudio): LetturaFonteStudio => n.firma !== o.firma ? n : { ...n, lette: insieme(n.lette, o.lette), segnalibri: insieme(n.segnalibri, o.segnalibri) };

  /** Le due copie unite; null = decide «vince l'ultimo» (una è eliminata, account diversi). Se non c'è niente da aggiungere torna il vincitore. Un record malformato la fa cadere: la chiama fondiRec. */
  function unisci(a: LibroRec, b: LibroRec): LibroRec | null {
    if (a.deleted || b.deleted || (a.acc && b.acc && a.acc !== b.acc)) return null;
    const [v, o] = ((a.updatedAt || 0) - (b.updatedAt || 0) || (testo(a) >= testo(b) ? 1 : -1)) > 0 ? [a, b] : [b, a];
    const via = unisciVia(viaDi(v), viaDi(o)), p = pdf(v, o, via), r: LibroRec = { ...v, pdf: p.pdf };
    if (Object.keys(via).length) r.pdfVia = via;
    if (p.pdfCestino.length || v.pdfCestino) r.pdfCestino = p.pdfCestino;
    // numerazione: dalla copia che ne sa di più, salvo una scelta esplicita del vincitore («dall'indice», «senza numeri»)
    const scelta = v.fonte === 'indice' || v.fonte === 'nessuna';
    const sv = sa(v, p.pdf), so = sa(o, p.pdf), prende = so > sv && (!scelta || sv < 0);
    if (prende) for (const k of BLOCCO) if (o[k] !== undefined) (r as any)[k] = o[k]; else delete r[k];
    // pagine confermate dell'altra copia su una versione che non c'è più: restano da riprendere, come fa MappaLibro.sospendi
    const l = prende ? v : o, ferme = (prende ? sv : so) < 0 && lista(l.ancore).length ? { misurata: l.misurata?.tratti?.length ? l.misurata : null, ancore: lista(l.ancore) } : l.sospesa;
    if (!r.sospesa && ferme && lista(ferme.ancore).some(x => !lista(r.ancore).some(y => y.pdf === x.pdf))) r.sospesa = ferme;
    if (lista(o.indice).length && (!lista(v.indice).length || (o.indiceIl || 0) > (v.indiceIl || 0))) { r.indice = o.indice; if (o.indiceIl) r.indiceIl = o.indiceIl; if (o.indicePdf) r.indicePdf = o.indicePdf; }
    const ora = r.indicePdf && !p.pdf.some(x => x.id === r.indicePdf) ? p.pdf.find(x => lista(x.precedenti).some(y => y.id === r.indicePdf)) : undefined;
    if (ora?.id) r.indicePdf = ora.id;   // segue il file, come conVersioni
    // passi: una lettura fatta su pagine diverse va in archivio, come quando la sostituisce il lettore
    const archivio: Record<string, LetturaFonteStudio> = {};
    const letture = perPasso(v.lettureStudio, o.lettureStudio, (n, x, k) => { if (n.firma !== x.firma) archivio[sha256Hex(k + '|' + x.firma)] = { ...x, chiave: k }; return lettura(n, x); });
    if (letture) r.lettureStudio = letture;
    const arch = perPasso(perPasso(v.lettureStudioArchivio, o.lettureStudioArchivio, lettura), Object.keys(archivio).length ? archivio : undefined, lettura);
    if (arch) r.lettureStudioArchivio = arch;
    const ris = perPasso(v.risoluzioniStudio, o.risoluzioniStudio); if (ris) r.risoluzioniStudio = ris;
    const vs = perPasso(v.verificheStudio, o.verificheStudio, (n, x) => n.firmaFonte !== x.firmaFonte ? n : { ...n, lavori: insieme(n.lavori, x.lavori) }); if (vs) r.verificheStudio = vs;
    if (o.pagineRecenti) {
      const m = new Map<string, PaginaRecenteStudio>();
      for (const x of lista<PaginaRecenteStudio>(v.pagineRecenti).concat(lista<PaginaRecenteStudio>(o.pagineRecenti))) { const k = x.file + '|' + x.pagina, y = m.get(k); m.set(k, y ? primo(x, y)[0] : x); }
      r.pagineRecenti = Array.from(m.values()).sort((x, y) => (y.quando || 0) - (x.quando || 0) || (testo(x) < testo(y) ? -1 : 1)).slice(0, 6);
    }
    if (r.preferito === undefined && o.preferito !== undefined) r.preferito = o.preferito;   // toglierlo scrive false: «manca» = mai scelto
    if (r.lettura === undefined && o.lettura) r.lettura = o.lettura;
    if (StatQC.magro(r) === StatQC.magro(v)) return v;   // 02/01: `pdf: []` al posto di «manca» non è una modifica, e non alza la data
    r.updatedAt = Math.max(a.updatedAt || 0, b.updatedAt || 0) + 1; return r;
  }
  return { unisci, segna, rimesso };
})();

/** 22/12: i tipi che si uniscono pezzo per pezzo, in un posto solo per Stato.unisci, il conto dell'import e il ponte. null = «vince l'ultimo». b = la copia che arriva (StatQC.riparti). */
function unisciRec(a: Rec | undefined, b: Rec): Rec | null { try { return fondiRec(a, b); } catch (_) { return null; } }   // per il conto dell'import: subito dopo Stato.unisci rifà l'unione e, se cade, lo scrive nel Registro
/** Come unisciRec, ma se non riesce lo dice: Stato.unisci mette chi perde nel cestino locale e lo scrive nel Registro. */
function fondiRec(a: Rec | undefined, b: Rec): Rec | null {
  if (!a || a.type !== b.type) return null;
  const parti = b.type === 'appunto' || b.type === 'mappa', campi = b.type === 'impostazioni' || b.type === 'progresso' || b.type === 'mappa', pezzi = campi || parti || /^(memoria|libro|statq|dispositivo)$/.test(b.type);
  if (a.updatedAt === b.updatedAt && JSON.stringify(a) === JSON.stringify(b)) return pezzi ? a : null;   // quasi tutti, a ogni lettura intera: niente confronto ordinato
  const s = StatQC.stesse(a, b); if (s) return s;
  if (a.type === 'dispositivo' && !a.deleted && !b.deleted) {   // S1 (23/12): scollegare non si perde mai, nemmeno se quel dispositivo ha una scheda più nuova
    const v = (a.updatedAt === b.updatedAt ? StatQC.scelta(a, b) || a : (b.updatedAt || 0) > (a.updatedAt || 0) ? b : a) as Dispositivo, l = [a, b] as Dispositivo[], revocato = l.find(x => x.revocato === 'subito')?.revocato || l.find(x => x.revocato)?.revocato, vuoto = a.vuoto || b.vuoto, chiesto = l.map(x => x.chiesto || '').sort()[1] || undefined;
    return v.revocato === revocato && v.vuoto === vuoto && v.chiesto === chiesto ? StatQC.riparti(v, b) : { ...v, revocato, ...(vuoto ? { vuoto } : {}), ...(chiesto ? { chiesto } : {}), updatedAt: Math.max(a.updatedAt || 0, b.updatedAt || 0) + 1 };
  }
  if (!pezzi) return null;
  const u = a.type === 'statq' ? StatQC.unisci(a, b) : a.type === 'memoria' ? UnioneMem.fondi(a as Memoria, b as Memoria) : a.type === 'libro' ? UnioneLibro.unisci(a as LibroRec, b as LibroRec)
    : parti ? UnioneParti.unisci(a, b) : UnioneCampi.unisci(a, b);
  const r = u && StatQC.riparti(u as ConOre, b);
  if (r && r !== u && campi) r.mt = { ...UnioneCampi.ore(u as ConOre), '*': r.updatedAt };
  return r;
}
