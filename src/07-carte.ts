// 07-carte.ts — Flashcard (v0.18, F3).
//
// Ispirazione (ricerca 12/11): Anki (FSRS, 4 tasti con l'intervallo scritto, import da testo con
// intestazioni "#separator:tab"), Quizlet (export "termine TAB definizione", una carta per riga; modalità
// scelta multipla e scrivi), Mochi (Markdown con "---" tra i lati, completamenti {{…}}, una cartella di
// file = un mazzo), Kahoot (opzioni con colore + forma), app moderne (tocca per girare, scorri per giudicare,
// ma sempre anche i pulsanti).
//
// Dati: 'mazzo' (id 'mz-…', nome, padre?, sub? = sotto-step collegato, micro?, fonte Drive?) e 'carta'
// (id 'cr-<hash mazzo+fronte>' così una reimportazione non perde i ripassi). Memoria FSRS per carta (e per
// il verso inverso) in record 'memoria' con id 'mem-cr-<id>' / 'mem-cr-<id>-r'.
//
// Formati importati (file dal telefono, file Drive, cartella Drive = mazzo con sotto-mazzi):
//  - testo / CSV / TSV: "fronte<sep>retro[<sep>tag]" per riga; separatore tab, ";" o "," (rilevato o da
//    "#separator:"); righe che iniziano con "#" ignorate; cloze di Anki {{c1::testo}} → {{testo}};
//  - Markdown: carte separate da una riga "===" (o "***"), lati separati da "---"; oppure righe
//    "domanda :: risposta"; un file .md senza "===" e con un solo "---" = una carta (stile Mochi);
//  - JSON: { "tipo": "carte", "mazzo": "…", "micro": "2.2.4", "carte": [ { "f": "…", "r": "…" } ] } o un array.
// Immagini: "![testo](nome.png)" se nome.png è nella cartella Drive importata → "![testo](drive:ID)".

interface Mazzo extends Rec { type: 'mazzo'; nome: string; padre?: string; sub?: string; micro?: string; fonte?: { id: string; tipo: 'file' | 'cartella'; agg?: string }; /** impronta del file di un compagno (CondividiMazzo): non si importa due volte in silenzio */ condiviso?: string;
  /** mazzo di un piano eliminato che l'utente ha scelto di tenere (MazziPiani, 21/12): non lo si chiede più, su nessun dispositivo */ tenuto?: boolean; }
interface Carta extends Rec { type: 'carta'; mazzo: string; f: string; r: string; tipo: 'base' | 'cloze'; inversa?: boolean; tag?: string; ctx?: string;
  /** blocco 5–6: concetto, domande del quiz da cui è nata e impronta del testo generato (diversa = modificata dall'utente). */
  concetto?: string; origine?: { domande: string[]; scheda?: string }; gen?: string; /** sulla carta eliminata perché la domanda è stata corretta: l'id di quella che ne ha preso i ripassi */ verso?: string; }
type ModoCarte = 'gira' | 'scelta' | 'scrivi';

const Carte = (() => {
  const hash = impronta;   // U-134: stessa funzione (djb2 in base 36) di 01-util, id invariati
  // U-181 (R22): ordinamento per nome rifatto solo quando cambiano i dati (Stato.ver); fuori sempre una copia
  let mazziM: { v: number; l: Mazzo[] } | null = null;
  const mazzi = (): Mazzo[] => {
    if (!mazziM || mazziM.v !== Stato.ver) mazziM = { v: Stato.ver, l: Stato.tutti<Mazzo>('mazzo').sort((a, b) => a.nome.localeCompare(b.nome, 'it', { numeric: true })) };
    return mazziM.l.slice();
  };
  const carte = () => Stato.tutti<Carta>('carta');
  const figli = (id: string) => mazzi().filter(m => m.padre === id);
  /** Il mazzo e tutti i suoi sotto-mazzi. */
  function albero(id: string): string[] { const out = [id]; for (const f of figli(id)) out.push(...albero(f.id)); return out; }
  const carteDi = (idMazzo: string) => { const set = new Set(albero(idMazzo)); return carte().filter(c => set.has(c.mazzo)); };

  // ---------- Lettura dei formati ----------
  const isCloze = (s: string) => /\{\{[^}]+\}\}/.test(s);
  const pulisciCloze = (s: string) => s.replace(/\{\{c\d+::([^}]*?)(?:::[^}]*)?\}\}/g, '{{$1}}');
  function csvRiga(riga: string, sep: string): string[] {
    if (sep === '\t' || !riga.includes('"')) return riga.split(sep);
    const out: string[] = []; let cur = '', q = false;
    for (let i = 0; i < riga.length; i++) {
      const ch = riga[i];
      if (q) { if (ch === '"' && riga[i + 1] === '"') { cur += '"'; i++; } else if (ch === '"') q = false; else cur += ch; }
      else if (ch === '"') q = true; else if (ch === sep) { out.push(cur); cur = ''; } else cur += ch;
    }
    out.push(cur); return out;
  }
  function daTesto(txt: string): { f: string; r: string; tag?: string }[] {
    const righe = txt.replace(/^﻿/, '').split(/\r?\n/);
    let sep = '', colTag = -1;
    for (const r of righe) {
      const m = /^#separator:(.+)$/i.exec(r.trim());
      if (m) { const v = m[1].trim().toLowerCase(); sep = v === 'tab' ? '\t' : v === 'comma' ? ',' : v === 'semicolon' ? ';' : v === 'pipe' ? '|' : v.length === 1 ? v : sep; }
      const t = /^#tags column:(\d+)/i.exec(r.trim()); if (t) colTag = +t[1] - 1;
    }
    const dati = righe.filter(r => r.trim() && !r.startsWith('#'));
    if (!sep) sep = dati.some(r => r.includes('\t')) ? '\t' : dati.filter(r => r.includes(';')).length >= dati.length / 2 ? ';' : ',';
    const out: { f: string; r: string; tag?: string }[] = [];
    for (const r of dati) {
      const c = csvRiga(r, sep).map(x => x.trim());
      if (c.length < 2 && !isCloze(pulisciCloze(c[0] || ''))) continue;
      out.push({ f: pulisciCloze(c[0]), r: c[1] || '', tag: colTag >= 0 ? c[colTag] : c[2] });
    }
    return out;
  }
  function daMarkdown(txt: string): { f: string; r: string }[] {
    const t = txt.replace(/\r/g, '').trim();
    if (/^.+?(?<!:)::(?!:).+$/m.test(t) && !/^\s*---\s*$/m.test(t)) // stile RemNote: "domanda :: risposta" (U-089: anche «a::b»)
      return t.split('\n').map(rigaCarta).filter((c): c is { f: string; r: string } => !!c);
    const blocchi = /^\s*(===+|\*\*\*+)\s*$/m.test(t) ? t.split(/^\s*(?:===+|\*\*\*+)\s*$/m) : [t];
    return blocchi.map(b => b.trim()).filter(Boolean).map(b => {
      const lati = b.split(/^\s*---+\s*$/m).map(x => x.trim());
      return { f: pulisciCloze(lati[0] || ''), r: lati.slice(1).join('\n\n') };
    }).filter(x => x.f);
  }
  function daJson(txt: string): { nome?: string; micro?: string; carte: { f: string; r: string; tag?: string }[] } {
    const d = JSON.parse(txt);
    const arr = Array.isArray(d) ? d : (d.carte || d.cards || []);
    return { nome: d.mazzo || d.nome, micro: d.micro, carte: arr.map((x: any) => ({ f: pulisciCloze(String(x.f ?? x.fronte ?? x.front ?? x.term ?? '')), r: String(x.r ?? x.retro ?? x.back ?? x.definition ?? ''), tag: x.tag })).filter((x: any) => x.f) };
  }
  /** Legge un file qualsiasi (dal nome capisce il formato). */
  function leggi(nome: string, txt: string): { nome?: string; micro?: string; carte: { f: string; r: string; tag?: string }[] } {
    if (/\.json$/i.test(nome)) return daJson(txt);
    if (/\.(md|markdown)$/i.test(nome)) return { carte: daMarkdown(txt) };
    return { carte: daTesto(txt) };
  }

  type Riga = { f: string; r: string };
  /** Stessa domanda e stessa risposta, o corretta di poco. */
  const stessa = (a: Riga, b: Riga) => norm(a.f) === norm(b.f) && (a.r === b.r || vicino(a.r, b.r));
  /** La carta c ha ancora la sua riga in quel testo: le somiglia, o porta il suo id (risposta riscritta altrove, la carta si aggiorna al prossimo salvataggio). */
  const ancora = (c: Carta, righe: Riga[]) => righe.some(y => stessa(c, y)) || idDi(c.mazzo, righe).includes(c.id);
  /** 24/12 (V-3): un appunto diviso in due copie ha due mazzi; la riga passata dall'una all'altra è la stessa carta e porta con sé i ripassi. La memoria resta anche se la carta di là
   *  è già stata tolta: si ritrova così anche la storia di chi è già ripartito da zero (i due pezzi si uniscono, solo se domanda e risposta sono identiche). `altri` = mazzi delle altre copie → righe
   *  che lì ci sono ancora. Vale `stessa`, o la domanda corretta con la stessa risposta (U-012); mai la storia di una carta che qui ha già la sua riga; con più candidate non si indovina. */
  function daCopie(idMazzo: string, lista: Riga[], altri: Map<string, Riga[]>): void {
    const la: Carta[] = [], idl = idDi(idMazzo, lista), sua = (c: Riga, x: Riga) => c.r === x.r && norm(c.f) === norm(x.f);
    Stato.rec.forEach(r => { const c = r as Carta, via = r.type === 'carta' && c.f && altri.get(c.mazzo); if (via && ['', '-r'].some(v => Stato.prendi('mem-cr-' + c.id + v)) && !ancora(c, via)) la.push(c); });
    if (la.length) lista.forEach((x, k) => {
      const a = Stato.prendi<Carta>(idl[k]), l = la.filter(c => sua(c, x) || (stessa(c, x) || !!x.r && c.r === x.r && riscritta(c.f, x.f)) && !lista.some(y => sua(c, y))), e = l.filter(c => sua(c, x)), c = (e.length ? e : l)[0];
      if (!a || !c || (e.length || l.length) > 1) return;
      for (const v of e.length ? ['', '-r'] : []) { const m = Stato.prendi<Memoria>('mem-cr-' + c.id + v), n = m && Stato.prendi<Memoria>('mem-cr-' + a.id + v), u = n && UnioneMem.unisci({ ...m!, id: n.id, er: n.er }, n); if (u) { Stato.salva(u, true); Stato.elimina(m!.id); } }
      eredita(c, a); la.splice(la.indexOf(c), 1);
    });
  }
  /** Collega un mazzo a un microstep/sotto-step dal nome (es. "2.2.4 Calore" o "Chimica 2.2"). */
  function collega(nome: string, percorso = ''): { sub?: string; micro?: string } {
    const m = /(?:^|\s)(\d+\.\d+(?:\.\d+)?)(?=\s|$|[-_·])/.exec(nome); if (!m) return {};
    const testo = norm(percorso + ' ' + nome);
    const mat = /\bchim|\bchi\b|^c\s/.test(testo) ? 'C' : /\bbio/.test(testo) ? 'B' : /\bfis/.test(testo) ? 'F' : '';
    const cand: { sub: string; micro?: string }[] = [];
    for (const pk of Studio.pkStep()) for (const ma of pk.materie) for (const s of ma.sottostep) {
      if (mat && ma.m !== mat) continue;
      if (s.k === ma.m + m[1]) cand.push({ sub: s.k });
      for (const mi of s.microstep) if (mi.n === m[1]) cand.push({ sub: s.k, micro: mi.n });
    }
    // v0.31.2: se lo step non ha ancora schede ma è nel piano (es. «Chi 5.2»), collega alla voce del piano
    if (!cand.length && mat) { const k = mat + m[1].split('.').slice(0, 2).join('.'); if (Studio.pkPiani().some(p => p.giorni.some(g => g.voci.some(v => v.k === k)))) cand.push({ sub: k, ...(m[1].split('.').length > 2 ? { micro: m[1] } : {}) }); }
    return cand.length === 1 ? cand[0] : {};
  }

  /** U-012: due fronti sono la stessa carta riscritta (refuso corretto) se differiscono al più del 20% (Damerau-Levenshtein). */
  const riscritta = (a: string, b: string) => { const x = norm(a), y = norm(b), n = Math.max(x.length, y.length); return n >= 4 && Locale.damerau(x, y) <= .2 * Math.min(n, 120); };
  /** U-012: la carta nuova eredita dalla vecchia la storia FSRS (dritta e inversa), l'inversa e il contesto; la vecchia va eliminata. */
  function eredita(da: Carta, a: Carta): void {
    for (const v of ['', '-r']) { const m = Stato.prendi<Memoria>('mem-cr-' + da.id + v); if (!m || Stato.prendi('mem-cr-' + a.id + v)) continue;
      Stato.salva({ ...m, id: 'mem-cr-' + a.id + v, er: 'carta:' + a.id + (v ? ':r' : '') } as Memoria, true); Stato.elimina(m.id); }
    if (da.inversa && a.inversa === undefined) a.inversa = da.inversa;
    if (da.ctx && !a.ctx) a.ctx = da.ctx;
    Stato.salva(a, true); da = Stato.rec.get(da.id) as Carta || da; da.verso = a.id; Stato.elimina(da.id);
  }
  /** 24/12: la carta com'è adesso. Corretta la domanda, l'id cambia: una sessione aperta o un altro dispositivo hanno ancora quello di prima. Test: ripassi_spostati.py */
  function viva(c: Carta): Carta {
    for (let i = 0, x: Carta | undefined = c; x && i < 20; i++) { x = Stato.rec.get(x.id) as Carta | undefined; if (x && !x.deleted) return x; x = x?.verso ? { ...x, id: x.verso } : undefined; }
    return c;
  }
  /** I ripassi arrivati sull'id di prima passano alla carta corretta. `l` = le copie vive di memorie che altrove, o qui, sono state spostate. */
  function ricuci(l: Memoria[]): void {
    for (const m of l) {
      const [, id, rev = ''] = /^carta:(.+?)(:r)?$/.exec(m.er) || [], a = id && viva({ id } as Carta).id; if (!a || a === id) continue;
      const k = 'mem-cr-' + a + (rev && '-r'), t = Stato.prendi<Memoria>(k), n = { ...m, id: k, er: 'carta:' + a + rev };
      if (t && n.n > t.n) n.updatedAt = t.updatedAt + 1;   // chi ne ha di più fa da base: con quella che ne ha meno e più recente, UnioneMem li crede annullati
      const u = t ? UnioneMem.unisci(n, t) : n; if (u && (!t || u.n > t.n)) Stato.salva({ ...u }, true);
      if (Stato.prendi(m.id)) Stato.elimina(m.id);
    }
  }
  /** Retro corretto o completato: riscritto di poco, oppure uno contiene l'altro. */
  const vicino = (a: string, b: string) => { const x = norm(a), y = norm(b); return riscritta(a, b) || Math.min(x.length, y.length) > 3 && (x.includes(y) || y.includes(x)); };
  /** 24/12: con la domanda cambiata un po', è la stessa carta corretta solo se resta la risposta: uguale, completata, o con una lettera sbagliata. «Nervo III → oculomotore» e «nervo IV → trocleare» sono due carte.
   *  Più stretto di `vicino`: «ipotensione» e «ipertensione» si somigliano. In un completamento la risposta è la parte nascosta. */
  const stessaRisposta = (a: Riga, b: Riga) => {
    const di = (c: Riga) => norm((c.f.match(/\{\{.+?\}\}/g) || []).join(' ') + ' ' + c.r).trim(), x = di(a), y = di(b), n = Math.min(x.length, y.length), cifre = (s: string) => s.replace(/\D/g, '');
    return x === y || n > 3 && (x.startsWith(y) || y.startsWith(x)) || n > 5 && cifre(x) === cifre(y) && Locale.damerau(x, y) <= 1;
  };
  /** Gli id delle carte di un elenco. Un fronte ha l'id di sempre (mazzo + fronte: rimportato, tiene i ripassi); se più righe hanno lo stesso fronte e retro diversi
   *  («CO» e «Co») ognuna ha il suo, e quello di sempre resta alla riga con il retro della carta già salvata, o con quello corretto; se nessuna somiglia, a nessuna:
   *  i ripassi di una carta non passano a un'altra mai vista (D, 23/12). '' = identica a una già in elenco. */
  function idDi(idMazzo: string, lista: { f: string; r: string }[]): string[] {
    const chi = (x: { f: string; r: string }) => x.f + '\n' + x.r, suo = (x: { f: string; r: string }) => 'cr-' + hash(idMazzo + '|' + chi(x)) + '-b';
    const basi = lista.map(x => 'cr-' + hash(idMazzo + '|' + norm(x.f))), gruppi = new Map<string, typeof lista>(), prima = new Map<string, string>(), visti = new Set<string>();
    lista.forEach((x, i) => { const g = gruppi.get(basi[i]); if (g) g.push(x); else gruppi.set(basi[i], [x]); });
    for (const [b, g] of gruppi) { const c = Stato.prendi<Carta>(b), liberi = g.filter(x => !Stato.prendi(suo(x)));
      const t = c && g.find(x => chi(x) === chi(c)) || (c && liberi.some(x => chi(x) !== chi(liberi[0])) ? liberi.find(x => vicino(x.r, c.r)) : liberi[0]); if (t) prima.set(b, chi(t)); }
    return lista.map((x, i) => { const id = prima.get(basi[i]) === chi(x) ? basi[i] : suo(x); return visti.has(id) ? '' : (visti.add(id), id); });
  }
  /** Aggiunge a un mazzo senza toccare le carte che ci sono (24/12): stessa domanda e stessa risposta = la carta di prima; risposta diversa = una seconda carta, con la sua storia. Torna le carte, una per riga.
   *  Nei quiz («quiz») la risposta è seguita dalla spiegazione, che l'AI riscrive ogni volta: conta solo la prima, e la spiegazione si aggiorna. Test: carta_aggiunta.py */
  function aggiungi(idMazzo: string, lista: { f: string; r: string; tag?: string }[]): Carta[] {
    const di = (r: string, tag?: string) => (tag === 'quiz' ? r.split('\n\n')[0] : r).replace(/\s+/g, ' ').trim(), qui = new Map<string, Carta[]>(), metti = (c: Carta) => { const k = norm(c.f), l = qui.get(k); if (l) l.push(c); else qui.set(k, [c]); };
    for (const c of Stato.tutti<Carta>('carta', true)) if (c.mazzo === idMazzo) metti(c);
    const out = lista.map(x => {
      const c = (qui.get(norm(x.f)) || []).find(y => di(y.r, x.tag) === di(x.r, x.tag)); if (c) { if (x.tag === 'quiz' && c.r !== x.r) { c.r = x.r; Stato.salva(c, true); } return c; }
      // l'id di sempre (mazzo + fronte) ritrova i ripassi di una carta eliminata: solo se è libero, e se non era di un'altra risposta. Lo può avere anche una carta con la domanda poi corretta
      const libero = (id: string) => { const v = Stato.rec.get(id) as Carta | undefined; return !v || !!v.deleted && (v.r === undefined || norm(v.f) === norm(x.f) && di(v.r, x.tag) === di(x.r, x.tag)); };
      const h = 'cr-' + hash(idMazzo + '|' + norm(x.f)), s = 'cr-' + hash(idMazzo + '|' + x.f + '\n' + x.r) + '-b', id = libero(h) ? h : libero(s) ? s : 'cr-' + uid();
      const n = { id, type: 'carta', updatedAt: 0, mazzo: idMazzo, f: x.f, r: x.r, tipo: isCloze(x.f) ? 'cloze' : 'base', tag: x.tag || undefined } as Carta; Stato.salva(n, true); metti(n); return n;
    });
    Stato.notifica(); return out;
  }
  /** Crea/aggiorna le carte di un mazzo. Stessa domanda = stessa carta (i ripassi restano). `tutte` = la lista è il mazzo intero (appunto, file riletto): solo così una carta che non c'è più è stata
   *  tolta, e una domanda corretta di poco ne prende la storia (U-012). 24/12: chi aggiunge una carta non lo dice; prima «Cos'è l'ipertensione?» cancellava «Cos'è l'ipotensione?» e ne prendeva i ripassi. */
  function riempi(idMazzo: string, lista: { f: string; r: string; tag?: string }[], immagini?: Map<string, string>, tutte = false): number {
    if (!tutte) { const v = Stato.ver; aggiungi(idMazzo, lista); return Stato.ver - v; }
    let n = 0;
    const sost = (s: string) => !immagini ? s : s.replace(/!\[([^\]]*)\]\(([^)]+)\)/g, (tutto, alt, src) => immagini.has(src) ? '![' + alt + '](drive:' + immagini.get(src) + ')' : tutto);
    const voci = lista.map(x => ({ f: sost(x.f), r: sost(x.r), tag: x.tag })), idl = idDi(idMazzo, voci), ids = new Set(idl);
    const sole: Carta[] = [], orfane = Stato.tutti<Carta>('carta', true).filter(c => c.mazzo === idMazzo && !ids.has(c.id));   // carte del mazzo che il testo nuovo non contiene più
    const appena: Carta[] = [];   // 24/12: tolte da meno di 10 minuti, con i loro ripassi: la domanda che si sta riscrivendo, salvata a metà
    Stato.rec.forEach(x => { const c = x as Carta; if (c.type === 'carta' && c.deleted && c.mazzo === idMazzo && c.f && !c.verso && !ids.has(c.id) && c.updatedAt > Date.now() - 6e5 && ['', '-r'].some(v => Stato.prendi('mem-cr-' + c.id + v))) appena.push(c); });
    for (const [k, x] of voci.entries()) {
      const { f, r } = x, id = idl[k]; if (!id) continue;
      const prima = Stato.prendi<Carta>(id);
      if (prima && prima.f === f && prima.r === r) continue;
      const nuova = { id, type: 'carta', updatedAt: 0, mazzo: idMazzo, f, r, tipo: isCloze(f) ? 'cloze' : 'base', inversa: prima ? prima.inversa : undefined, tag: x.tag || undefined } as Carta;
      Stato.salva(nuova, true);
      // stesso fronte: solo se il retro è quello corretto; e mai la storia di una carta che nell'elenco c'è ancora, in un'altra riga
      const e = (c: Carta) => (norm(c.f) === norm(f) ? vicino(c.r, r) : riscritta(c.f, f) && stessaRisposta(c, x)) && (c.r === r || !voci.some(y => y.r === c.r && riscritta(c.f, y.f)));
      const da = prima ? undefined : [orfane, appena].find(l => l.some(e)); if (da) eredita(da.splice(da.findIndex(e), 1)[0], nuova); else if (!prima) sole.push(nuova);
      n++;
    }
    // risposta riscritta da capo: se per quel fronte avanzano una carta di prima e una nuova sono la stessa; se sono di più non si indovina, e si dice
    let zero = 0; const pari = (l: Carta[], c: Carta) => l.filter(x => norm(x.f) === norm(c.f));
    for (const c of sole.length ? orfane : []) { const s = pari(sole, c); if (s.length === 1 && pari(orfane, c).length === 1) eredita(c, s[0]); else if (s.length && ['', '-r'].some(v => Stato.prendi<Memoria>('mem-cr-' + c.id + v))) zero++; }
    if (zero) avviso((zero === 1 ? '1 carta riparte' : zero + ' carte ripartono') + ' da zero: hai riscritto la risposta.', 7000);
    Stato.notifica();
    return n;
  }
  function nuovoMazzo(nome: string, padre?: string, extra: Partial<Mazzo> = {}): Mazzo {
    const pa = padre ? Stato.prendi<Mazzo>(padre) : undefined, eredita = pa && pa.sub ? { sub: pa.sub, micro: pa.micro } : {};
    const m: Mazzo = { id: 'mz-' + uid(), type: 'mazzo', updatedAt: 0, nome, padre, ...eredita, ...collega(nome), ...extra };
    if (!m.sub && pa && pa.sub) { m.sub = pa.sub; m.micro = pa.micro; }   // il sotto-mazzo eredita il collegamento
    Stato.salva(m, true); return m;
  }

  /** Importa un file Drive come mazzo (o aggiorna il mazzo che già lo rappresenta). */
  async function importaFileDrive(id: string, nome: string, padre?: string, immagini?: Map<string, string>, percorso = ''): Promise<number> {
    const txt = await Drive.scaricaTesto(id);
    const d = leggi(nome, txt);
    let m = Stato.tutti<Mazzo>('mazzo', true).find(x => x.fonte && x.fonte.id === id);
    const nomeM = d.nome || nome.replace(/\.(txt|csv|tsv|md|markdown|json)$/i, '');
    if (!m) m = nuovoMazzo(nomeM, padre, { fonte: { id, tipo: 'file' }, ...(d.micro ? collega(d.micro + ' ' + nomeM, percorso) : collega(nomeM, percorso)) });
    return riempi(m.id, d.carte, immagini, true);
  }
  /** Importa una cartella Drive: la cartella è un mazzo, le sottocartelle sotto-mazzi, ogni file un mazzo. */
  async function importaCartellaDrive(id: string, nome: string, padre?: string, percorso = ''): Promise<{ mazzi: number; carte: number }> {
    let m = Stato.tutti<Mazzo>('mazzo', true).find(x => x.fonte && x.fonte.id === id);
    if (!m) m = nuovoMazzo(nome, padre, { fonte: { id, tipo: 'cartella' }, ...collega(nome, percorso) });
    const voci = await Drive.elencaCompleti(id);
    const immagini = new Map<string, string>();
    for (const v of voci) if (/^image\//.test(v.mimeType)) immagini.set(v.name, v.id);
    let tot = { mazzi: 1, carte: 0 };
    for (const v of voci) {
      if (v.mimeType === 'application/vnd.google-apps.folder') { const r = await importaCartellaDrive(v.id, v.name, m.id, percorso + ' ' + nome); tot.mazzi += r.mazzi; tot.carte += r.carte; }
      else if (/\.(txt|csv|tsv|md|markdown|json)$/i.test(v.name)) { tot.carte += await importaFileDrive(v.id, v.name, m.id, immagini, percorso + ' ' + nome); tot.mazzi++; }
    }
    m.fonte = { id, tipo: 'cartella', agg: ymd(new Date()) }; Stato.salva(m);
    return tot;
  }
  async function aggiornaDaDrive(m: Mazzo): Promise<number> {
    if (!m.fonte) return 0;
    if (m.fonte.tipo === 'cartella') return (await importaCartellaDrive(m.fonte.id, m.nome, m.padre)).carte;
    return importaFileDrive(m.fonte.id, m.nome + '.txt', m.padre);
  }

  // ---------- Ripasso (FSRS, stesso motore dei sotto-step) ----------
  interface Voce { c: Carta; rev: boolean; }
  const idMem = (v: Voce) => 'mem-cr-' + viva(v.c).id + (v.rev ? '-r' : '');
  const giorni = (a: string, b: string) => Math.round((inizioGiorno(daDt(b)).getTime() - inizioGiorno(daDt(a)).getTime()) / 86400000);
  function voci(ids?: string[]): Voce[] {
    const set = ids ? new Set(ids.flatMap(albero)) : null;
    const out: Voce[] = [];
    for (const c of carte()) if (!set || set.has(c.mazzo)) { out.push({ c, rev: false }); if (c.inversa && c.tipo === 'base') out.push({ c, rev: true }); }
    return out;
  }
  /** 23/12 (M4): la stabilità di una carta come la usa l'app: per k se lo studente ha accettato la taratura (07-taratura.ts), se no com'è. Mai da salvare. */
  function forza(s: number): number { const k = imp().taratura?.k; return typeof k === 'number' && k >= .5 && k <= 2 ? s * k : s; }
  function mem(v: Voce): Memoria | undefined { return Stato.prendi<Memoria>(idMem(v)); }
  // v0.60: Modalità esame — negli ultimi 3 giorni niente carte nuove, solo ripasso
  /** Negli ultimi 3 giorni prima di un esame niente carte nuove nella coda automatica; `richiesta` (v0.82.1, decisione utente
   *  07/12): ripasso chiesto a mano, es. «Ripassale ora» sulle carte appena nate dagli errori, che non sono materiale nuovo. */
  const nuovePerGiorno = (richiesta = false) => { const e = modalitaEsame(); return !richiesta && e !== null && e <= 3 ? 0 : (imp() as any).carteNuove || 20; };
  const ripassiPerGiorno = () => (imp() as any).carteRipassi || 150;
  /** Coda di oggi: carte scadute (prima le più a rischio) + nuove fino al limite, mescolate tra mazzi. */
  function coda(ids?: string[], oggiK = ymd(new Date()), richiesta = false): Voce[] {
    const tutte = voci(ids);
    const scad = tutte.map(v => ({ v, m: mem(v) })).filter(x => x.m && x.m.due <= oggiK && x.m.ultimo !== oggiK)
      .map(x => ({ v: x.v, r: Ripassi.recuperabilita(Math.max(0, giorni(x.m!.ultimo!, oggiK)), forza(x.m!.s)) })).sort((a, b) => a.r - b.r).slice(0, ripassiPerGiorno()).map(x => x.v);
    const giaNuove = Stato.tutti<Memoria>('memoria').filter(m => m.er.startsWith('carta:') && m.log && m.log[0] && m.log[0][0] === oggiK).length;
    const nuove = tutte.filter(v => !mem(v)).slice(0, Math.max(0, nuovePerGiorno(richiesta) - giaNuove));
    // alternanza: una nuova ogni 3 ripassi; mai due carte di fila dello stesso mazzo se evitabile
    const out: Voce[] = []; let i = 0, j = 0;
    while (i < scad.length || j < nuove.length) { for (let k = 0; k < 3 && i < scad.length; k++) out.push(scad[i++]); if (j < nuove.length) out.push(nuove[j++]); }
    for (let k = 1; k < out.length; k++) if (out[k].c.mazzo === out[k - 1].c.mazzo) {   // R15 (U-122): anche in fondo alla coda
      const m = out[k].c.mazzo, s = out.findIndex((x, q) => q > k && x.c.mazzo !== m);
      if (s > 0) [out[k], out[s]] = [out[s], out[k]];
      else { const p = out.findIndex((x, q) => q < k - 1 && x.c.mazzo !== m && (q === 0 || out[q - 1].c.mazzo !== m)); if (p >= 0) out.splice(p, 0, out.splice(k, 1)[0]); }   // niente dopo: la si porta indietro tra due mazzi diversi
    }
    return out;
  }
  function conta(ids?: string[]): { nuove: number; ripasso: number; totale: number } {
    const oggiK = ymd(new Date()), tutte = voci(ids);
    let nuove = 0, ripasso = 0;
    for (const v of tutte) { const m = mem(v); if (!m) nuove++; else if (m.due <= oggiK && m.ultimo !== oggiK) ripasso++; }
    return { nuove: Math.min(nuove, nuovePerGiorno()), ripasso: Math.min(ripasso, ripassiPerGiorno()), totale: tutte.length };
  }
  /** Prossimo intervallo (giorni) per ogni voto, da scrivere sui tasti. */
  function anteprima(v: Voce): number[] {
    const m = mem(v), oggiK = ymd(new Date()), t = m && m.ultimo ? giorni(m.ultimo, oggiK) : 0;
    return [1, 2, 3, 4].map(g => g === 1 ? 0 : Ripassi.intervallo(forza(Ripassi.passo(m && m.ultimo ? { d: m.d, s: m.s } : null, g, t).s), Ripassi.ritenzione(oggiK)));
  }
  /** 4a (06/12): il modo (gira/scelta/scrivi) è il 5° elemento del log: «Scelta» è riconoscimento, la calibrazione di 4b lo separa dal richiamo. */
  function valuta(v: Voce, g: number, sec?: number, mo?: ModoCarte): void {
    const oggiK = ymd(new Date()), m = mem(v), t = m && m.ultimo ? giorni(m.ultimo, oggiK) : 0;
    const st = Ripassi.passo(m && m.ultimo ? { d: m.d, s: m.s } : null, g, t);
    const iv = g === 1 ? 0 : Ripassi.intervallo(forza(st.s), Ripassi.ritenzione(oggiK));
    const d = daDt(oggiK); d.setDate(d.getDate() + iv);
    Stato.salva({ id: idMem(v), type: 'memoria', updatedAt: 0, er: 'carta:' + viva(v.c).id + (v.rev ? ':r' : ''), d: st.d, s: st.s, due: ymd(d), ultimo: oggiK,
      n: (m ? m.n : 0) + 1, lapsi: (m ? m.lapsi : 0) + (m && g === 1 ? 1 : 0), log: ((m && m.log) || []).concat([mo ? [oggiK, g, undefined, sec, mo] : [oggiK, g, undefined, sec]] as any).slice(-50) } as Memoria, true);
  }
  /**
   * v0.20.3: le domande sbagliate dei quiz diventano flashcard in automatico, nel mazzo «⚠️ Errori dei quiz»
   * con un sotto-mazzo per sotto-step (collegato: entra nei ripassi e in «Studia ora»). Stessa domanda =
   * stessa carta. Restituisce gli id delle carte NUOVE (per l'Annulla).
   */
  /** Sotto-mazzo degli errori: per step se la scheda è nel piano; i quiz creati (qcreato) a parte dalle simulazioni. */
  function mazzoErrori(schedaId: string): string {
    const t = schedaId.startsWith('sim:') ? null : trovaScheda(schedaId);
    return 'mz-err-' + (t ? t.k : Stato.prendi<Rec>(schedaId)?.type === 'qcreato' ? 'qc' : 'sim');
  }
  /** Id della carta di un errore: per CONCETTO se c'è la chiave (blocco 6), altrimenti per testo della domanda. */
  const idErrore = (idM: string, q: string, chiave?: string) => 'cr-' + hash(idM + '|' + (chiave ? 'con|' + chiave : norm(q)));
  function daErrori(lista: { schedaId: string; q: string; giusta: string; spieg?: string; f?: string; r?: string; tag?: string; qid?: string; chiave?: string; concetto?: string; qids?: string[] }[], forza = false): string[] {
    const i = imp() as Impostazioni & { carteDaErrori?: boolean };
    if (!forza && (i.carteAuto === 'mai' || (!i.carteAuto && i.carteDaErrori === false))) return [];
    const nuove: string[] = [];
    let radice = Stato.prendi<Mazzo>('mz-errori');
    for (const d of lista) {
      if (!d.q || !d.giusta) continue;
      if (!radice || radice.deleted) { radice = { id: 'mz-errori', type: 'mazzo', updatedAt: 0, nome: '⚠️ Errori dei quiz' } as Mazzo; Stato.salva(radice, true); }
      const t = d.schedaId.startsWith('sim:') ? null : trovaScheda(d.schedaId), idM = mazzoErrori(d.schedaId);
      if (!Stato.prendi<Mazzo>(idM) || Stato.prendi<Mazzo>(idM)!.deleted)
        Stato.salva({ id: idM, type: 'mazzo', updatedAt: 0, nome: t ? Studio.etichetta(t.k) + ' · errori' : idM === 'mz-err-qc' ? 'Quiz creati · errori' : 'Simulazioni · errori', padre: 'mz-errori', ...(t ? { sub: t.k, micro: t.micro } : {}) } as Mazzo, true);
      const id = idErrore(idM, d.q, d.chiave);
      if (Stato.prendi<Carta>(id) && !Stato.prendi<Carta>(id)!.deleted) continue;
      const f = d.f || d.q, r = d.r || d.giusta + (d.spieg ? '\n\n' + d.spieg : ''), dom = d.qids && d.qids.length ? d.qids : d.qid ? [d.qid] : [];
      Stato.salva({ id, type: 'carta', updatedAt: 0, mazzo: idM, f, r, tipo: 'base', tag: d.tag || 'errore', gen: hash(f + '\n' + r),
        ...(d.concetto ? { concetto: d.concetto } : {}), origine: { domande: dom, scheda: d.schedaId } } as Carta, true);
      nuove.push(id);
    }
    if (nuove.length) Stato.notifica();
    return nuove;
  }
  /** M1 (23/12): flashcard, errore o lezione arrivati da un altro dispositivo dopo una correzione («C'è un errore?»): il testo giusto passa anche lì. */
  function corrette(l: Rec[]): void {
    const c = l.filter(r => !r.deleted && (r.type === 'carta' || r.type === 'domanda' || r.type === 'lezione')) as (Rec & { origine?: { domande?: string[] }; schedaId?: string })[]; if (!c.length) return;
    const lz = Stato.tutti<LezioneRec>('lezione').filter(z => !z.deleted && UnioneLz.lista<SchermataLezione>(z.schermate).some(s => UnioneLz.attive(s.corr).length) && c.some(r => r.id === z.id || r.schedaId && r.schedaId === z.voce || UnioneLz.arr(r.origine?.domande).some(q => String(q).startsWith(z.id + '-'))));
    if (lz.length) void caricaMotoreStudio().then(() => caricaChunk('correggi.js', () => typeof Correggi !== 'undefined')).then(() => { Correggi.tardi(lz); Stato.notifica(); }).catch(() => { /* senza rete: alla prossima unione o apertura */ });
  }
  return { idDi, stessa, ancora, daCopie, viva, ricuci, corrette, daErrori, idErrore, mazzoErrori, mazzi, carte, figli, albero, carteDi, leggi, daTesto, daMarkdown, collega, riempi, aggiungi, nuovoMazzo, importaFileDrive, importaCartellaDrive, aggiornaDaDrive, coda, conta, anteprima, valuta, mem, forza, voci, isCloze, hash };
})();

// ---------- Rendering di una faccia (Markdown minimale, completamenti, immagini da Drive) ----------
const immaginiDrive = new Map<string, string>();
function htmlCarta(s: string, cloze: 'nascondi' | 'mostra' | 'no' = 'no'): string {
  // U-001: alt e src restano fuori da md() (che ne farebbe HTML, es. un link dentro l'alt) e rientrano solo con esc().
  const imgs: [string, string][] = [];
  let x = md(s.replace(/[\u0001\u0002]/g, '').replace(/!\[([^\]]*)\]\(([^)]+)\)/g, (_t, alt: string, src: string) => '\u0001' + (imgs.push([src, alt]) - 1) + '\u0002'));
  if (cloze !== 'no') x = x.replace(/\{\{((?:[^{}]|\{[^{}]*\})+)\}\}/g, (_t, c) => cloze === 'nascondi' ? '<span class="cloze-buco">[ … ]</span>' : '<span class="cloze-vista">' + c + '</span>');
  x = x.replace(/_\{([^}]*)\}/g, '<sub>$1</sub>').replace(/\^\{([^}]*)\}/g, '<sup>$1</sup>');
  return x.replace(/\u0001(\d+)\u0002/g, (_t, n) => {
    if (!imgs[+n]) return '';
    const [src, alt] = imgs[+n];
    const sorg = src.startsWith('drive:') ? (immaginiDrive.get(src.slice(6)) || '') : /^https:\/\//.test(src) ? urlSicuro(src) : '';
    // R6 (U-127): un'immagine esterna non dice al suo server da quale pagina arriva la richiesta (niente Referer)
    return '<img class="carta-img" alt="' + esc(alt) + '"' + (src.startsWith('drive:') ? ' data-drive="' + esc(src.slice(6)) + '"' : '') + (sorg ? ' src="' + esc(sorg) + '"' : '') + (sorg && !src.startsWith('drive:') ? ' referrerpolicy="no-referrer" loading="lazy"' : '') + '>';
  });
}
/** Carica le immagini Drive mancanti dentro un elemento. */
function caricaImmagini(el: HTMLElement): void {
  el.querySelectorAll<HTMLImageElement>('img[data-drive]:not([src])').forEach(async img => {
    const id = img.dataset.drive!;
    try { if (!immaginiDrive.has(id)) immaginiDrive.set(id, URL.createObjectURL(await Drive.scaricaBlob(id))); img.src = immaginiDrive.get(id)!; } catch (_) { img.alt = '🖼 immagine non disponibile offline'; }
  });
}
/** 23/12: le carte nate dagli errori dei quiz hanno «risposta, riga vuota, spiegazione» in un testo solo. Qui si separano: conta la risposta, la spiegazione si apre a richiesta.
 *  Prima la risposta finiva fuori dalla carta, in «Scelta» le opzioni erano spiegazioni intere e in «Scrivi» la risposta giusta sembrava incompleta. */
function partiCarta(c: Carta): [string, string] {
  // solo testo scritto dall'app: carta intatta (impronta uguale) o, nelle carte vecchie, una spiegazione riconoscibile. Una risposta a paragrafi dello studente resta intera
  const x = c.tipo !== 'cloze' && c.mazzo.startsWith('mz-err') ? /\n\s*\n\s*/.exec(c.r) : null, prima = x ? c.r.slice(0, x.index) : '', poi = x ? c.r.slice(x.index).trim() : '';
  if (!testoPiano(prima) || !(c.gen === Carte.hash(c.f + '\n' + c.r) || /^(?:Cosa chiede|Il concetto|Passaggio \d+|In sintesi):|^Perché «/.test(poi))) return [c.r, ''];
  return [prima, poi.replace(/^Cosa chiede: .*?(?=Il concetto: )/s, '').replace(/\s+(?=(?:Il concetto|Passaggio \d+|In sintesi): )/g, '\n\n')];
}
const rispostaDi = (c: Carta, rev: boolean) => c.tipo === 'cloze' ? (c.f.match(/\{\{((?:[^{}]|\{[^{}]*\})+)\}\}/g) || []).map(x => x.slice(2, -2)).join(' · ') : rev ? c.f : partiCarta(c)[0];
const domandaDi = (c: Carta, rev: boolean) => c.tipo === 'cloze' ? htmlCarta(c.f, 'nascondi') : htmlCarta(rev ? partiCarta(c)[0] : c.f);
const testoPiano = (s: string) => s.replace(/!\[[^\]]*\]\([^)]*\)/g, '').replace(/[*_`#>]/g, '').replace(/\s+/g, ' ').trim();
const normRisp = (s: string) => norm(testoPiano(s)).replace(/[.;:!?]+$/, '').replace(/,/g, '.').replace(/\s+/g, ' ').trim();
/** «Scelta»: tre risposte sbagliate a caso, prima dallo stesso mazzo (stessa materia), poi dalle altre. 23/12: si ferma alla terza; preparava le risposte di tutte
 *  le carte a ogni carta (37 ms con 2.000, CPU 4×). */
function altreRisposte(c: Carta, rev: boolean, giusta: string): string[] {
  const out: string[] = [], viste = new Set([normRisp(giusta)]);
  for (const l of [() => Carte.voci([c.mazzo]), () => Carte.voci()]) for (const y of out.length < 3 ? mescolaU(l()) : []) {
    const r = y.c.id === c.id ? '' : rispostaDi(y.c, rev), n = r && normRisp(r); if (!n || viste.has(n)) continue;
    viste.add(n); if (out.push(r) === 3) break;
  }
  return out;
}

// ---------- Sessione di ripasso ----------
type VoceCarta = ReturnType<typeof Carte.coda>[number];
/** A130–A133: `opz` dal ripasso su misura (carte-ripasso.js): coda pronta, carte libere che non spostano le date, fine a tempo. */
/** `richiesta` (v0.82.1): ripasso chiesto a mano di carte appena nate dai propri errori o appunti, fuori dallo zero della modalità esame. */
/** Id fisso del mazzo di un piano AI o di un suo argomento («Prepara la giornata», 16/12): un solo calcolo per chi crea i mazzi e per chi li apre (G-4). */
const mazzoPiano = (pid: string, uid?: string): string => 'mz-pg-' + (pid + (uid ? '-' + uid : '')).replace(/[^a-z0-9-]/gi, '-').slice(-48);
/** Mazzi dei piani (21/12, brief approvato dall'utente il 20/12, via B). «Elimina il piano» di un piano AI chiede se eliminare anche
 *  i suoi mazzi (mazzoPiano: radice e figli per argomento); i mazzi di piani che non esistono più compaiono in Carte con «Tieni» ed
 *  «Elimina». Sempre lapidi (Stato.elimina) con «Annulla»; «Tieni» è un campo del mazzo, quindi vale anche sull'altro dispositivo. */
const MazziPiani = (() => {
  const pl = (n: number, a: string, b: string) => n + ' ' + (n === 1 ? a : b);
  /** Il mazzo radice del piano, se c'è, con gli id dell'albero e le carte. */
  function di(idMazzo: string): { m: Mazzo; ids: string[]; carte: Carta[] } | null {
    const m = Stato.prendi<Mazzo>(idMazzo); if (!m || m.deleted) return null;
    const ids = Carte.albero(m.id); return { m, ids, carte: Carte.carte().filter(c => ids.includes(c.mazzo)) };
  }
  const via = (x: { ids: string[]; carte: Carta[] }) => [...x.carte.map(c => c.id), ...x.ids];
  /** «Elimina il piano» di un piano AI (prima in 07-adattapiano.ts, al tetto del suo chunk). */
  async function eliminaPiano(p: { id: string; titolo: string }, dopo: () => void): Promise<void> {
    const x = di(mazzoPiano(p.id));
    const r = await chiedi('Eliminare «' + p.titolo + '»?', [{ testo: 'Elimina il piano', valore: 'si', pericolo: true },
      ...(x ? [{ testo: 'Elimina piano e ' + pl(x.ids.length, 'mazzo', 'mazzi') + ' (' + pl(x.carte.length, 'carta', 'carte') + ')', valore: 'tutto', pericolo: true }] : [])],
      'Le schede fatte e i punteggi restano: sparisce solo questo piano intelligente.' + (x ? '\n\nI suoi mazzi di flashcard restano, se non scegli di eliminarli: eliminandoli si perde anche lo storico dei ripassi delle carte.' : ''));
    if (r !== 'si' && r !== 'tutto') return;
    if (r === 'tutto' && x) eliminaConAnnulla(['pk-' + p.id, ...via(x)], 'Piano e mazzi eliminati.', () => { dopo(); void CreaQuiz.proseguiPiani(); });   // «Annulla» rimette anche il piano e la sua coda di quiz riparte
    else Stato.elimina('pk-' + p.id);
    dopo();
  }
  /** Mazzi radice di piani che non esistono più e che l'utente non ha tenuto. */
  function orfani(): Mazzo[] {
    const vivi = new Set(Stato.tutti<Rec & { contenuto?: { id?: string } }>('pacchetto', true).map(r => mazzoPiano(r.contenuto?.id || r.id.replace(/^pk-/, ''))));
    return Carte.mazzi().filter(m => m.id.startsWith('mz-pg-') && !m.padre && !m.tenuto && !vivi.has(m.id));
  }
  /** In Carte, sopra i mazzi: una riga per ogni mazzo orfano, con «Tieni» ed «Elimina». */
  function sezione(ridisegna: () => void): HTMLElement | null {
    const o = orfani(); if (!o.length) return null;
    return h('section.card', { 'data-mazzi-orfani': '' }, h('h2.card-titolo', null, 'Mazzi di piani eliminati'),
      ...o.map(m => { const x = di(m.id)!;
        return h('div.mazzo-orfano', null, h('p.piccolo', null, '«' + m.nome + '»: il piano non c’è più · ' + pl(x.carte.length, 'carta', 'carte') + '.'),
          h('div.bottoni', null,
            h('button.btn.neutro', { type: 'button', 'aria-label': 'Tieni ' + m.nome, onclick: () => { Stato.salva({ ...m, tenuto: true }); ridisegna(); } }, 'Tieni'),
            h('button.btn.pericolo', { type: 'button', 'aria-label': 'Elimina ' + m.nome, onclick: async () => {
              if (await chiedi('Eliminare «' + m.nome + '»?', [{ testo: 'Elimina mazzo e ' + pl(x.carte.length, 'carta', 'carte'), valore: 'si', pericolo: true }], 'Si perde anche lo storico dei ripassi delle carte. Potrai annullare per qualche secondo.') !== 'si') return;
              eliminaConAnnulla(via(x), 'Mazzo «' + m.nome + '» eliminato.', ridisegna); ridisegna(); } }, 'Elimina'))); }));
  }
  return { eliminaPiano, orfani, sezione };
})();
function avviaCarte(ids?: string[], titolo = 'Flashcard', opz: { coda?: VoceCarta[]; libere?: Set<VoceCarta>; fine?: number; richiesta?: boolean } = {}): void {
  const coda = opz.coda || Carte.coda(ids, undefined, opz.richiesta);
  if (!coda.length) { avviso('Nessuna carta da ripassare oggi.'); return; }
  // F4 (fusione, intervento 11): «Auto» = il modo segue la memoria della carta: riconoscere (scelta) finché la stabilità FSRS è < 3 giorni,
  // girare fino a 10, scrivere oltre (dal riconoscimento alla produzione, più difficile e più utile quando la traccia c'è già). Predefinito: Gira.
  let modo = ((imp() as any).modoCarte as ModoCarte | 'auto') || 'gira', modoOra: ModoCarte = modo === 'auto' ? 'gira' : modo;
  const modoAuto = (x: VoceCarta): ModoCarte => { const m = Carte.mem(x), s = m && m.ultimo ? Carte.forza(m.s) : 0; return s < 3 ? 'scelta' : s < 10 ? 'gira' : 'scrivi'; };
  let i = 0, giuste = 0, fatte = 0, girata = false, t0 = Date.now(), ripetute = new Map<string, number>();
  rulli.delete('carte');   // un ripasso nuovo parte da 1 senza scorrere
  const v = visore('🃏 ' + titolo, () => { Ascolta.ferma(); disegna(); });
  // NB-3: «🔊 Ascolta» (stessa preferenza del quiz): la voce legge il fronte e, girata la carta, il retro
  let leggi = (): string[] => [];
  const sl = h('span.asc-host', { 'aria-hidden': 'true' });   // L2: lo spazio del tasto audio di Claude accanto al 🔊 (nell'artefatto)
  if (Ascolta.puo()) v.barra.append(Ascolta.tasto(h('button.chip.piccolo' + (Ascolta.on() ? '.on' : ''), { type: 'button', 'data-az': 'ascolta', 'aria-pressed': String(Ascolta.on()), 'aria-label': 'Ascolta', title: 'Leggi ad alta voce',
    onclick: (e: Event) => { const b = e.currentTarget as HTMLElement, on = Ascolta.cambia(); b.setAttribute('aria-pressed', String(on)); b.classList.toggle('on', on); if (on && claudeRuntime()) { b.after(sl); Ascolta.posto(sl); } else sl.remove(); Ascolta.dici(leggi); } }, '🔊')));
  if (Ascolta.on() && claudeRuntime()) { v.barra.append(sl); Ascolta.posto(sl); }
  const contatore = h('span.carte-contatore');
  const sceltaModo = h('div.segmenti.carte-modi', null, ([['auto', 'Auto'], ['gira', 'Gira'], ['scelta', 'Scelta'], ['scrivi', 'Scrivi']] as [ModoCarte | 'auto', string][]).map(([m, t]) =>
    h('button' + (m === modo ? '.attivo' : ''), { onclick: (e: Event) => { modo = m; const i2 = imp() as any; i2.modoCarte = m; Stato.salva(i2, true); sceltaModo.querySelectorAll('button').forEach(b => b.classList.toggle('attivo', b === e.target)); mostra(); } }, t)));
  v.barra.appendChild(contatore);
  const area = h('div.carte-area');
  // D3 (K-21): l'esito esce come evento, così chi decora (pilota) non legge classi, testi o trascinamenti
  const esito = (detail: object) => area.dispatchEvent(new CustomEvent('imc:esito', { detail }));
  v.corpo.classList.add('carte-corpo');   // 15/12 redesign: margini come la testata, la carta non tocca i bordi
  v.corpo.append(h('div.carte-testa', null, sceltaModo), area);

  const avanti = (g: number) => {
    const x = coda[i]; esito({ g, gg: Carte.anteprima(x)[g - 1] }); if (!opz.libere?.has(x)) Carte.valuta(x, g, Math.round((Date.now() - t0) / 1000), modoOra);
    fatte++; if (g >= 3) giuste++;
    if (g === 1) { const n = (ripetute.get(x.c.id) || 0) + 1; ripetute.set(x.c.id, n); if (n <= 2) coda.splice(Math.min(coda.length, i + 4), 0, x); }
    i++; mostra();
  };
  function mostra(): void {
    svuota(area); girata = false; t0 = Date.now();
    if (opz.fine && Date.now() > opz.fine) coda.length = i;
    svuota(contatore); contatore.append(rullo('carte', Math.min(i + 1, coda.length) + '/' + coda.length));   // 14/12 allineamento 3
    if (i >= coda.length) {
      sceltaModo.hidden = true;   // a fine sessione il modo non serve più
      area.append(h('div.carte-fine', null, h('div.carte-fine-num', null, giuste + '/' + fatte), h('div', null, 'carte ricordate al primo colpo o dopo il ripasso'),
        h('div.tenue.piccolo', null, 'Le sbagliate torneranno domani: la fatica di ricordare è ciò che le fissa.'),
        opz.libere?.size ? h('div.tenue.piccolo', null, 'Ripasso libero: le carte fuori scadenza non hanno spostato le date.') : null,
        h('div.bottoni', null, h('button.btn', { onclick: v.chiudi }, 'Fine'))));
      return;
    }
    const x = coda[i], c = x.c = Carte.viva(x.c), mz = Stato.prendi<Mazzo>(c.mazzo);
    const fronte = h('div.carta-faccia.fronte'), retro = h('div.carta-faccia.retro', { 'aria-hidden': 'true' });
    fronte.innerHTML = domandaDi(c, x.rev);
    const [secca, perche] = partiCarta(c), risp = h('div.carta-risposta', { innerHTML: c.tipo === 'cloze' ? htmlCarta(c.f, 'mostra') + (c.r ? '<hr>' + htmlCarta(c.r) : '') : htmlCarta(x.rev ? c.f : secca) });
    retro.append(risp); for (const f of [fronte, risp]) if ((f.textContent || '').length > 160) f.classList.add('lunga');
    if (perche) retro.append(h('details.carta-perche', { ontoggle: (e: Event) => { if ((e.target as HTMLDetailsElement).open) Ascolta.dici(() => [testoPiano(perche)]); } }, h('summary', null, 'Spiegazione'), h('div', { innerHTML: htmlCarta(perche) })));
    const carta = h('div.carta', { role: 'button', tabindex: '0', 'aria-label': 'Gira la carta' }, h('div.carta-interno', null, fronte, retro));
    const etich = h('div.tenue.piccolo.carta-mazzo', null, (mz ? mz.nome : '') + (c.ctx ? ' › ' + c.ctx : '') + (x.rev ? ' · inversa' : '') + (Carte.mem(x) ? '' : ' · nuova'));
    // U-163: carte nate da un appunto (mazzo mz-ap-<id>): un tocco riapre l'appunto d'origine, la sessione resta sotto
    const k = c.mazzo.startsWith('mz-ap-') ? c.mazzo.slice(6) : '', ap = k ? Stato.prendi<Appunto>('ap-' + k) || Stato.prendi<Appunto>(k) : undefined;
    if (ap && !ap.deleted) etich.append(' · ', h('button.btn-testo.carta-appunto', { type: 'button', onclick: () => apriAppunto(ap) }, 'Apri l’appunto'));
    area.append(etich, carta);
    caricaImmagini(carta);
    const gira = () => {
      if (girata) return; girata = true; carta.classList.add('girata');
      carta.removeAttribute('role'); carta.removeAttribute('aria-label'); carta.tabIndex = -1; retro.removeAttribute('aria-hidden'); fronte.setAttribute('aria-hidden', 'true'); if (document.activeElement === document.body || area.contains(document.activeElement)) carta.focus({ preventScroll: true });
      leggi = () => [risp.textContent || '']; Ascolta.dici(leggi); };
    leggi = () => [fronte.textContent || '']; Ascolta.dici(leggi);
    const voti = () => {
      const iv = Carte.anteprima(x), nomi = ['Di nuovo', 'Difficile', 'Bene', 'Facile'];
      const testoIv = (d: number) => d === 0 ? '<10 min' : d < 30 ? d + ' g' : d < 365 ? Math.round(d / 30) + ' mesi' : '1 anno+';
      return h('div.carte-voti', null, [1, 2, 3, 4].map(g => h('button.voto.voto-' + g, { onclick: () => avanti(g) }, h('b', null, nomi[g - 1]), h('small', null, testoIv(iv[g - 1])))));
    };
    const giustaS = rispostaDi(c, x.rev), base = modo === 'auto' ? modoAuto(x) : modo;
    const altreS = base === 'scelta' ? altreRisposte(c, x.rev, giustaS) : [];
    const modoQui: ModoCarte = base === 'scelta' && altreS.length < 2 ? 'gira' : base;   // poche carte simili: questa si gira
    modoOra = modoQui;   // 4a: nel log va il modo effettivo di questa carta
    if (modo === 'auto') etich.append(' · ' + modoQui);   // con Auto si vede quale modo tocca a questa carta
    if (modoQui === 'gira') {
      const sotto = h('div.carte-sotto', null, h('button.btn.carte-mostra', { onclick: () => { gira(); svuota(sotto); sotto.appendChild(voti()); } }, 'Mostra risposta'));
      carta.addEventListener('click', () => { if (!girata) { gira(); svuota(sotto); sotto.appendChild(voti()); } });
      carta.addEventListener('keydown', e => { if (e.target === carta && !girata && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); carta.click(); } });
      // scorri: destra = Bene, sinistra = Di nuovo (dopo aver girato); in diagonale si sta leggendo, non votando
      let x0 = 0, y0 = 0, dx = 0, dy = 0, z = 1;
      carta.addEventListener('pointerdown', e => { x0 = e.clientX; y0 = e.clientY; dx = dy = 0; z = zoomDi(carta); });
      carta.addEventListener('pointermove', e => { if (!girata || !x0) return; dx = e.clientX - x0; dy = e.clientY - y0; carta.style.transform = 'translateX(' + dx / z + 'px) rotate(' + dx / 25 + 'deg)'; carta.classList.toggle('verso-ok', dx > 60); carta.classList.toggle('verso-ko', dx < -60); });
      const rilascia = () => { if (!x0) return; x0 = 0; carta.style.transform = ''; carta.classList.remove('verso-ok', 'verso-ko'); if (girata && Math.abs(dx) > 90 && Math.abs(dx) > 2 * Math.abs(dy)) avanti(dx > 0 ? 3 : 1); };
      carta.addEventListener('pointerup', rilascia); carta.addEventListener('pointercancel', rilascia);
      area.appendChild(sotto);
    } else if (modoQui === 'scelta') {
      const giusta = giustaS, opz = mescolaU([...altreS, giusta]);
      const forme = ['▲', '◆', '●', '■'];
      const lista = h('div.carte-opzioni', null, opz.map((o, k) => h('button.opzione.op-' + k, { onclick: (e: Event) => {
        const ok = o === giusta; lista.querySelectorAll('button').forEach((b, q) => { (b as HTMLButtonElement).disabled = true; if (opz[q] === giusta) b.classList.add('giusta'); });
        if (!ok) (e.currentTarget as HTMLElement).classList.add('sbagliata');
        gira(); area.appendChild(h('div.bottoni', null, h('button.btn', { onclick: () => avanti(ok ? 3 : 1) }, ok ? '✓ Avanti' : '✗ Avanti (la rivedrai)')));
        esito({ ok });
      } }, h('span.forma', null, forme[k]), h('span', null, testoPiano(o)))));
      area.appendChild(lista);
    } else {
      const giusta = rispostaDi(c, x.rev);
      const campo = h('input.carte-campo', { type: 'text', placeholder: 'Scrivi la risposta…', autocomplete: 'off', autocapitalize: 'none', spellcheck: 'false' }) as HTMLInputElement;
      const verifica = () => {
        if (girata) return;
        const ok = normRisp(campo.value) === normRisp(giusta) || (normRisp(giusta).length > 12 && normRisp(giusta).includes(normRisp(campo.value)) && normRisp(campo.value).length >= normRisp(giusta).length * .6);
        gira(); campo.disabled = true; campo.classList.add(ok ? 'giusta' : 'sbagliata');
        area.appendChild(h('div.bottoni', null,
          h('button.btn', { onclick: () => avanti(ok ? 3 : 1) }, ok ? '✓ Avanti' : '✗ Avanti'),
          ok ? null : h('button.btn.neutro', { onclick: () => avanti(3) }, 'Era giusta')));
        esito({ ok });
      };
      const form = h('form.carte-scrivi', { onsubmit: (e: Event) => { e.preventDefault(); verifica(); } }, campo, h('button.btn', { type: 'submit' }, 'Verifica'));
      area.appendChild(form); setTimeout(() => campo.focus(), 50);
    }
  }
  mostra();
}

// ---------- Viste ----------
/** `prima` = da fare al primo salvataggio (il mazzo che nasce con la carta). */
function editorCarta(idMazzo: string, c?: Carta, prima?: () => void): void {
  const f = h('textarea.campo', { rows: 3, placeholder: 'Fronte (domanda). Completamento: scrivi {{parola}} per nasconderla.' }, c ? c.f : '') as HTMLTextAreaElement;
  const r = h('textarea.campo', { rows: 3, placeholder: 'Retro (risposta). Immagini: ![](https://…)' }, c ? c.r : '') as HTMLTextAreaElement;
  const inv = h('input', { type: 'checkbox', checked: !!(c && c.inversa) }) as HTMLInputElement;
  const fg = foglio({ titolo: c ? 'Modifica carta' : 'Nuova carta', corpo: h('div.modulo', null, f, r,
    h('label.widget-riga', null, h('span.nome', null, 'Crea anche la carta inversa', h('div.tenue.piccolo', null, 'Studi anche dal retro al fronte (utile per termini e definizioni).')), h('span.interruttore', null, inv, h('span')))),
    elimina: c ? () => { fg.chiudi(); eliminaConAnnulla([c.id], 'Carta eliminata.'); } : undefined,
    salva: () => {
      if (!f.value.trim()) return;
      if (c) { Object.assign(c, { f: f.value.trim(), r: r.value.trim(), tipo: Carte.isCloze(f.value) ? 'cloze' : 'base', inversa: inv.checked || undefined }); Stato.salva(c); return; }
      prima?.(); const v = Stato.ver, [nc] = Carte.aggiungi(idMazzo, [{ f: f.value.trim(), r: r.value.trim() }]);
      if (Stato.ver === v) avviso('Questa carta c’è già nel mazzo.');
      if (inv.checked && !nc.inversa) { nc.inversa = true; Stato.salva(nc); }
      setTimeout(() => editorCarta(idMazzo), 50);   // pronta la prossima (creare deve essere veloce)
    } });
}

/** Il mazzo di un'unità sotto quello del suo piano: id fissi, creati solo se mancano (coda dei quiz, «Flashcard» della voce in Studio). */
function creaMazzoPiano(pid: string, uid: string, titolo: string): string {
  const pa = mazzoPiano(pid), id = mazzoPiano(pid, uid), vivo = (k: string) => { const m = Stato.prendi<Mazzo>(k); return !!m && !m.deleted; };
  if (!vivo(pa)) Carte.nuovoMazzo(Studio.pkPiani().find(x => x.id === pid)?.titolo || 'Piano', undefined, { id: pa });
  if (!vivo(id)) Carte.nuovoMazzo(titolo, pa, { id });
  return id;
}
/** Flashcard scritte a mano per un'unità del piano: il mazzo nasce con la prima carta salvata, non se si annulla. */
const scriviCarte = (pid: string, uid: string, titolo: string): void => editorCarta(mazzoPiano(pid, uid), undefined, () => { creaMazzoPiano(pid, uid, titolo); });

const conCondividi = () => caricaChunk('studio-verifica.js', () => typeof CondividiMazzo !== 'undefined');
async function importaCarte(padre?: string): Promise<void> {
  const fileLocale = h('input', { type: 'file', multiple: true, accept: '.txt,.csv,.tsv,.md,.markdown,.json,text/*,application/json', style: { display: 'none' }, onchange: async () => {
    const fl = (fileLocale as HTMLInputElement).files; if (!fl || !fl.length) return;
    const x = await Promise.all(Array.from(fl).map(async f => ({ name: f.name, testo: await f.text() }))); fs.chiudi();
    // il mazzo di un compagno si riconosce dal contenuto, qualunque nome abbia preso il file
    const suoi = x.filter(y => /^\s*\{\s*"formato"\s*:\s*"mazzo-flashcard"/.test(y.testo)), altri = x.filter(y => !suoi.includes(y));
    if (suoi.length) { await conCondividi(); for (const y of suoi) await CondividiMazzo.importa(y.testo, padre, disegna); }
    if (altri.length) { await caricaChunk('carte-ripasso.js', () => typeof RipassoCarte !== 'undefined'); RipassoCarte.anteprimaImport(altri, padre, disegna); }
  } }) as HTMLInputElement;
  const fs = foglio({ titolo: 'Importa flashcard', corpo: h('div.modulo', null,
    h('div.tenue.piccolo', null, 'Un mazzo mandato da un compagno, oppure testo/CSV «fronte TAB retro» (Quizlet, Anki come testo), Markdown («domanda :: risposta» o «---»/«===»), JSON. No .apkg.'),
    h('div.gruppo', null,
      h('button.voce-lista', { onclick: () => fileLocale.click() }, h('span.voce-corpo', null, h('span.voce-titolo', null, '📱 File dal telefono o dal PC'), h('span.voce-sotto', null, 'uno o più file: ogni file diventa un mazzo'))),
      h('button.voce-lista', { onclick: async () => { if (serveGoogle()) return; const sc = await scegliFileDrive({ titolo: 'File di flashcard su Drive', multi: true }); if (!sc.length) return; fs.chiudi(); avviso('Importo…');
        let n = 0; for (const x of sc) n += await Carte.importaFileDrive(x.id, x.name, padre); avviso('Importate ' + n + ' carte da ' + sc.length + ' file.'); disegna(); } },
        h('span.voce-corpo', null, h('span.voce-titolo', null, '📄 File su Drive'), h('span.voce-sotto', null, 'restano collegati: «Aggiorna da Drive» rilegge le modifiche'))),
      h('button.voce-lista', { onclick: async () => { if (serveGoogle()) return; const sc = await scegliFileDrive({ titolo: 'Cartelle di flashcard su Drive', mime: 'application/vnd.google-apps.folder', multi: true }); if (!sc.length) return; fs.chiudi(); avviso('Importo…', 4000);
        try { let m = 0, c = 0; for (const x of sc) { const r = await Carte.importaCartellaDrive(x.id, x.name, padre); m += r.mazzi; c += r.carte; } avviso('Importati ' + m + ' mazzi, ' + c + ' carte.'); } catch (e) { Drive.avvisa(e, undefined, 'Import non riuscito. '); } disegna(); } },
        h('span.voce-corpo', null, h('span.voce-titolo', null, '📁 Cartella su Drive'), h('span.voce-sotto', null, 'cartella = mazzo, sottocartelle = sotto-mazzi; le immagini della cartella si usano con ![](nome.png)')))),
    fileLocale) });
}

function opzioniMazzo(m: Mazzo): void {
  chiedi(m.nome, [
    { testo: '➕ Aggiungi carta', valore: 'carta' }, { testo: '📂 Sotto-mazzo', valore: 'sotto' },
    ...(m.fonte ? [{ testo: '🔄 Aggiorna da Drive', valore: 'agg' }] : []),
    { testo: '✏️ Rinomina', valore: 'nome' }, { testo: '📤 Condividi o esporta', valore: 'esp' },
    { testo: '🗑 Elimina mazzo e carte', valore: 'del', pericolo: true }]).then(async r => {
    if (r === 'carta') editorCarta(m.id);
    if (r === 'sotto') { const n = await chiedi('Nome del sotto-mazzo', [{ testo: 'Crea', valore: '' }], '', ''); if (n) { Carte.nuovoMazzo(n, m.id); disegna(); } }
    if (r === 'agg') { if (serveGoogle()) return; avviso('Aggiorno…'); try { const n = await Carte.aggiornaDaDrive(m); avviso(n ? n + ' carte nuove o modificate.' : 'Già aggiornato.'); } catch (e) { Drive.avvisa(e); } }
    if (r === 'nome') { const n = await chiedi('Nuovo nome', [{ testo: 'Rinomina', valore: '' }], '', m.nome); if (n) { m.nome = n; Object.assign(m, Carte.collega(n)); Stato.salva(m); } }
    if (r === 'esp') r = await chiedi('Condividi o esporta «' + m.nome + '»', [{ testo: 'A un compagno', valore: 'comp', sotto: 'Un file da mandare: solo le carte, senza i tuoi dati.' }, { testo: 'Per Anki o Quizlet', valore: 'anki', sotto: 'Un file di testo da importare lì.' }]);
    if (r === 'comp') void conCondividi().then(() => CondividiMazzo.apri(m));
    if (r === 'anki') void caricaChunk('carte-pilota.js', () => typeof esportaMazzo !== 'undefined').then(() => esportaMazzo(m));
    if (r === 'del') {   // K-05: conferma con il numero di carte, poi «Annulla»
      const mazzi = Carte.albero(m.id), carte = Carte.carte().filter(c => mazzi.includes(c.mazzo));
      if (await chiedi('Eliminare «' + m.nome + '»?', [{ testo: 'Elimina mazzo e ' + carte.length + (carte.length === 1 ? ' carta' : ' carte'), valore: 'si', pericolo: true }], 'Si perdono anche le date di ripasso delle carte. Potrai annullare per qualche secondo.') !== 'si') return;
      eliminaConAnnulla([...carte.map(c => c.id), ...mazzi], 'Mazzo «' + m.nome + '» eliminato.');
    }
  });
}

function vistaCarte(): HTMLElement {
  const aperto = UI.mazzoAperto;
  if (aperto && Stato.prendi<Mazzo>(aperto)) return vistaMazzo(Stato.prendi<Mazzo>(aperto)!);
  const tot = Carte.conta(), radici = Carte.mazzi().filter(m => !m.padre || !Stato.prendi(m.padre));
  const riga = (m: Mazzo, liv: number): HTMLElement[] => {
    const n = Carte.conta([m.id]);
    return [h('div.voce-lista.mazzo-riga', { style: { paddingLeft: (8 + liv * 16) + 'px' } },
      h('button.voce-corpo', { onclick: () => { UI.mazzoAperto = m.id; disegna(); } },
        h('span.voce-titolo', null, (liv ? '└ ' : '') + m.nome, m.sub ? h('span.chip-mini', null, Studio.etichetta(m.sub) + (m.micro ? ' ' + m.micro : '')) : null),
        h('span.voce-sotto', null, h('b.c-nuove', null, n.nuove + ' nuove'), ' · ', h('b.c-rip', null, n.ripasso + ' da ripassare'), ' · ' + n.totale + ' carte', m.fonte ? ' · ☁︎ Drive' : '')),
      h('button.icona-btn', { 'aria-label': 'Opzioni', onclick: () => opzioniMazzo(m) }, '⋯'))].concat(...Carte.figli(m.id).map(f => riga(f, liv + 1)));
  };
  const nuovoMazzo = async () => { const n = await chiedi('Nome del mazzo', [{ testo: 'Crea', valore: '' }], 'Es. «2.2.4 Calore latente» per collegarlo allo step.', ''); if (n) { const m = Carte.nuovoMazzo(n); disegna(); editorCarta(m.id); } };
  return h('div', { style: { display: 'flex', flexDirection: 'column', gap: '10px' } },
    MazziPiani.sezione(disegna),   // 21/12: mazzi di piani eliminati, «Tieni» o «Elimina»
    h('section.card', null,
      // U-101 (09/12): niente pulsante pieno disattivato. Senza mazzi l'azione piena è «＋ Nuovo mazzo»; senza carte per oggi una riga che lo dice
      tot.nuove + tot.ripasso ? h('button.btn.studia-ora', { onclick: () => avviaCarte(undefined, 'Tutti i mazzi') }, icona('play', 18), 'Ripassa ' + (tot.nuove + tot.ripasso) + ' carte')
        : radici.length ? h('p.voce-titolo.carte-niente', null, icona('spunta', 18), 'Nessuna carta per oggi') : h('button.btn.studia-ora', { onclick: nuovoMazzo }, icona('piu', 18), 'Nuovo mazzo'),
      h('div.tenue.piccolo', { style: { marginTop: '6px' } }, tot.ripasso + ' da ripassare + ' + tot.nuove + ' nuove · al massimo ' + ((imp() as any).carteNuove || 20) + ' nuove al giorno, alternando i mazzi'),
      // 19/12 (unslop di Ripassa): due azioni su una riga a 360 px; «Nuovo mazzo» sta accanto ai mazzi
      h('div.bottoni.carte-azioni', null, h('button.btn.neutro', { onclick: () => importaCarte() }, icona('carica', 16), 'Importa'),
        h('button.btn.neutro', { 'aria-label': 'Ripasso su misura', onclick: () => caricaChunk('carte-ripasso.js', () => typeof RipassoCarte !== 'undefined').then(() => RipassoCarte.apri(), (e: Error) => avviso('Ripasso su misura non disponibile: ' + e.message)) }, icona('bersaglio', 16), 'Su misura'))),
    h('section.card', null, h('div.card-testa', null, h('h2.card-titolo', null, 'Mazzi'),
        radici.length ? h('button.btn-testo', { onclick: nuovoMazzo }, icona('piu', 16), 'Nuovo mazzo') : null),
      radici.length ? radici.flatMap(m => riga(m, 0)) : vuoto('Creane uno con «＋ Nuovo mazzo» o importa da Drive (file o cartelle), da Anki o da Quizlet.', 'Nessun mazzo')),
    Carte.carte().length ? rigaTaratura() : null);
}
/** M4: il posto della taratura si riempie da solo quando arriva il file; senza rete non c'è niente da dire. */
function rigaTaratura(): HTMLElement {
  const p = h('div'), metti = () => { const r = typeof Taratura !== 'undefined' ? Taratura.riga() : null; if (r && p.isConnected) p.replaceWith(r); };
  void caricaChunk('taratura.js', () => typeof Taratura !== 'undefined').then(metti, () => undefined); return p;
}

function vistaMazzo(m: Mazzo): HTMLElement {
  const n = Carte.conta([m.id]), cc = Carte.carteDi(m.id);
  const titolo = () => h('section.card', null, h('h2.card-titolo', null, cc.length + ' carte'));
  return h('div', { style: { display: 'flex', flexDirection: 'column', gap: '10px' } },
    h('button.btn-testo', { style: { alignSelf: 'flex-start' }, onclick: () => { UI.mazzoAperto = !studioNuovo() && m.padre && Stato.prendi(m.padre) ? m.padre : undefined; disegna(); } }, studioNuovo() ? '‹ Materiali' : '‹ Mazzi'),
    h('section.card', null, h('h2.card-titolo', null, m.nome),
      m.sub ? h('div.tenue.piccolo', null, 'Collegato a ' + Studio.etichetta(m.sub) + (m.micro ? ' · microstep ' + m.micro : '') + ': compare nei ripassi e in «Studia ora».') : null,
      h('button.btn.studia-ora', { disabled: !(n.nuove + n.ripasso), onclick: () => avviaCarte([m.id], m.nome) }, n.nuove + n.ripasso ? '▶ Ripassa ' + (n.nuove + n.ripasso) + ' carte' : '✓ Niente per oggi'),
      h('div.bottoni', null, h('button.btn.neutro', { onclick: () => editorCarta(m.id) }, '＋ Carta'), h('button.btn.neutro', { onclick: () => importaCarte(m.id) }, '⤓ Importa qui'), h('button.btn.neutro', { 'data-mazzo-altro': '', onclick: () => opzioniMazzo(m) }, '⋯ Altro'))),
    // K-10 (09/12): prima «… e altre N» senza modo di vederle. Allineamento P1-9 (19/12): aBlocchi da 200, sul posto senza ridisegno
    cc.length ? aBlocchi('mazzo', m.id, [{ voci: cc, sezione: () => { const s = titolo(); return [s, s]; } }], c => { const me = Carte.mem({ c, rev: false }); return h('button.voce-lista', { onclick: () => editorCarta(c.mazzo, c) },
        h('span.voce-corpo', null, h('span.voce-titolo', { style: { whiteSpace: 'normal' } }, testoPiano(c.f.replace(/\{\{([^}]+)\}\}/g, '[$1]')).slice(0, 120)),
          h('span.voce-sotto', null, testoPiano(c.r).slice(0, 90) || (c.tipo === 'cloze' ? 'completamento' : ''), me ? ' · 🧠 ' + Fsrs.parola(Ripassi.recuperabilita(Math.max(0, Math.round((inizioGiorno(new Date()).getTime() - inizioGiorno(daDt(me.ultimo!)).getTime()) / 86400000)), Carte.forza(me.s))) : ' · nuova'))); }, { passo: 200, femm: true })
      : titolo());
}

/** Nel sotto-step: carte collegate. */
function rigaCarte(k: string): HTMLElement | null {
  const mz = Carte.mazzi().filter(m => m.sub === k);
  if (!mz.length) return h('div.bottoni', null, h('button.btn.neutro', { onclick: () => {
    const t = Studio.trovaSotto(k); const m = Carte.nuovoMazzo(Studio.etichetta(k) + (t ? ' · ' + t.sub.titolo : ''), undefined, { sub: k }); disegna(); editorCarta(m.id);
  } }, '🃏 Crea flashcard per ' + Studio.etichetta(k)));
  const n = Carte.conta(mz.map(m => m.id));
  return h('div.bottoni', null, h('button.btn.neutro', { onclick: () => avviaCarte(mz.map(m => m.id), Studio.etichetta(k)) }, '🃏 Flashcard di ' + Studio.etichetta(k) + ' (' + (n.nuove + n.ripasso) + ' oggi / ' + n.totale + ')'));
}

