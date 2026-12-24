// 07-memoria.ts — Motore dei ripassi (F2): ripetizione spaziata con FSRS.
//
// Ogni scheda fatta ha un record 'memoria' (id 'mem-<idScheda>') con difficoltà D (1–10), stabilità S
// (giorni) e data del prossimo ripasso. Formule pubbliche di FSRS-5 (open-spaced-repetition), parametri
// predefiniti: probabilità di ricordare dopo t giorni R = (1 + F·t/S)^-0,5; intervallo = giorni in cui R
// scende alla ritenzione desiderata (0,90; 0,95 nei 14 giorni prima di un esame).
//
// Voto ricavato dal punteggio della scheda: <50 → 1 (Di nuovo), 50–69 → 2 (Difficile), 70–89 → 3 (Bene),
// ≥90 → 4 (Facile). Il voto si registra quando cambia la data della scheda (ripasso nuovo) o il punteggio
// nello stesso giorno (correzione: si riparte dallo stato precedente).
// Motore unificato, blocco 3: formule in 07-fsrs.ts (nucleo unico, condiviso con i quiz). Un sotto-step con
// le prioritarie spuntate SENZA alcun punteggio entra come «esposto»: primo controllo il giorno dopo,
// nessun voto inventato (prima valeva «Bene» e la stabilità partiva da 3,17 giorni).
//
// "Ripassi di oggi": SOTTO-STEP con data ≤ oggi, prima le più a rischio (R più bassa), con un tetto di
// minuti al giorno (impostazione ripassoMinuti, predefinito 30) e minuti stimati per scheda (10).

interface MemoriaPrima { d: number; s: number; due: string; ultimo?: string; n: number; lapsi: number; esposto?: boolean; }
interface MemoriaV extends Memoria { prima?: MemoriaPrima; esposto?: boolean; }

const Ripassi = (() => {
  const { W, recuperabilita, intervallo, passo } = Fsrs;
  const MIN_SCHEDA = 10;
  const giorni = (a: string, b: string) => Math.round((inizioGiorno(daDt(b)).getTime() - inizioGiorno(daDt(a)).getTime()) / 86400000);
  const piu = (k: string, n: number) => { const d = daDt(k); d.setDate(d.getDate() + n); return ymd(d); };
  const lim = (x: number, a: number, b: number) => Math.min(b, Math.max(a, x));

  function voto(punteggio?: number): number { return punteggio == null ? 3 : punteggio < 50 ? 1 : punteggio < 70 ? 2 : punteggio < 90 ? 3 : 4; }

  /** v0.57 (A16): UNICA fonte della ritenzione desiderata (carte, appunti, pianificatore).
   *  Ordine: scelta manuale → profilo cognitivo (Dominio) → minimo richiesto dal chiamante (es. livello
   *  d'intensità del piano) → 0,95 nei 14 giorni prima di un esame. Sempre in [0,50; 0,99].
   *  21/12: `esame` = la data d'esame di un piano non ancora salvato (alla creazione non è tra gli esami noti; prima il Ricalcola
   *  senza cambi dava più ripassi e poteva cambiare lo stato del piano). */
  function ritenzione(giorno: string, minimo = 0, esame?: string): number {
    const base = Math.max(imp().ritenzione || Dominio.ritenzioneProfilo(), minimo);   // v0.52: senza scelta manuale, la ritenzione del profilo (proprietario: 0,90 come prima)
    const vicino = [...esamiNoti().map(e => e.data), esame].some(d => { if (!d) return false; const g = giorni(giorno, d); return g >= 0 && g <= 14; });   // U-054: stessa lista di esami di tutta l'app (piani AI compresi)
    return lim(vicino ? Math.max(base, 0.95) : base, 0.5, 0.99);
  }

  // ---------- Unità di ripasso: il SOTTO-STEP (decisione dell'utente, 11/11) ----------
  // Ripassare ogni scheda costerebbe ~150 ore prima dell'esame; per sotto-step ~20 ore. Quando un
  // sotto-step è in scadenza l'app propone UNA sua scheda (la meno rifatta di recente, poi la più debole).
  // Il sotto-step entra nei ripassi quando tutte le sue PRIORITARIE sono fatte ("apprendimento").

  /** Giorno in cui il sotto-step è stato studiato: data del piano se precedente all'ultima spunta. */
  function dataApprendimento(k: string): string | null {
    const t = Studio.trovaSotto(k); if (!t) return null;
    const P = Studio.schedeDi(t.sub).filter(x => x.tipo === 'P');
    const date = P.map(x => (Studio.prog(x.id) || {} as Progresso).data).filter(Boolean) as string[];
    if (!date.length) return null;
    const ultima = date.sort()[date.length - 1];
    let piano: string | null = null;
    for (const pp of Studio.pianiAttivi()) {
      if (pp.modo === 'raffinamento') continue;
      for (const g of pp.giorni) for (const v of g.voci) if (v.k === k) piano = Studio.dataVoce(v, g, pp.id);
      if (!piano) for (const c of pp.copertura || []) {
        const mm = /(\d{2})\/(\d{2})/.exec(c.k === k ? c.quando : '');
        if (mm) { const d = new Date(); piano = d.getFullYear() + '-' + mm[2] + '-' + mm[1]; break; }
      }
    }
    return piano && piano < ultima ? piano : ultima;
  }
  /** Voto medio delle prioritarie con punteggio; null se nessuna ne ha (solo esposizione, §4-F). */
  function votoMedio(k: string): number | null {
    const t = Studio.trovaSotto(k); if (!t) return null;
    const pt = Studio.schedeDi(t.sub).filter(x => x.tipo === 'P').map(x => (Studio.prog(x.id) || {} as Progresso).punteggio).filter(v => v != null) as number[];
    return pt.length ? voto(pt.reduce((a, b) => a + b, 0) / pt.length) : null;
  }
  function salvaStato(k: string, base: MemoriaPrima | null, g: number, giorno: string, log: [string, number][], scheda?: string): void {
    const verificato = !!(base && base.ultimo && !base.esposto);   // dopo una sola esposizione il primo voto vero riparte da zero
    const t = verificato ? giorni(base!.ultimo!, giorno) : 0;
    const st = passo(verificato ? { d: base!.d, s: base!.s } : null, g, t);
    const prec = (mem(k) || {} as any).schede as string[] | undefined;
    const m: MemoriaV & { schede?: string[] } = {
      id: 'mem-sub-' + k, type: 'memoria', updatedAt: 0, er: 'sub:' + k, d: st.d, s: st.s,
      due: piu(giorno, intervallo(st.s, ritenzione(giorno))), ultimo: giorno,
      n: (base ? base.n : 0) + 1, lapsi: (base ? base.lapsi : 0) + (verificato && g === 1 ? 1 : 0),
      log: log.slice(-50), prima: base || undefined,
      schede: scheda ? (prec || []).concat([scheda]).slice(-30) : prec,   // schede usate per i ripassi (rotazione)
    };
    Stato.salva(m, true);
  }
  function mem(k: string): MemoriaV | undefined { const m = Stato.prendi<MemoriaV>('mem-sub-' + k); return m && !m.deleted ? m : undefined; }

  /** Primo ingresso nei ripassi (quando le prioritarie sono tutte fatte) o ricalcolo dell'apprendimento.
   *  Senza alcun punteggio: «esposto», log con voto 0 (= nessun voto), primo controllo il giorno dopo. */
  function apprendi(k: string): void {
    const giorno = dataApprendimento(k); if (!giorno) return;
    const g = votoMedio(k), gia = mem(k);
    if (gia && gia.n === 1 && String(gia.log?.[0]) === String([giorno, g || 0])) return;   // 22/12: stesso voto, stesso giorno → niente da riscrivere (UnioneMem)
    if (g != null) { salvaStato(k, null, g, giorno, [[giorno, g]]); return; }
    const st = Fsrs.esposizione(), mm = mem(k) as (MemoriaV & { schede?: string[] }) | undefined, prec = mm ? mm.schede : undefined;
    const m: MemoriaV & { schede?: string[] } = {
      id: 'mem-sub-' + k, type: 'memoria', updatedAt: 0, er: 'sub:' + k, d: st.d, s: st.s,
      due: piu(giorno, 1), ultimo: giorno, n: 1, lapsi: 0, log: [[giorno, 0]], esposto: true, schede: prec,
    };
    Stato.salva(m, true);
  }

  /** Chiamata da Studio.segna: una scheda è stata spuntata o ha un nuovo punteggio. */
  function registra(id: string, p: Progresso | undefined): void {
    const t = trovaScheda(id); if (!t || !p) return;
    const k = t.k, m = mem(k);
    if (!m) { if (Studio.stepFatto(k)) apprendi(k); return; }
    if (!p.fatta || p.punteggio == null || !p.data) return;
    const g = voto(p.punteggio), giorno = p.data;
    if (m.n === 1 && giorno <= (m.ultimo || '')) { apprendi(k); return; }     // correzione dell'apprendimento
    if (giorno < (m.ultimo || '')) return;                                     // data passata: ignoro
    if (giorno === m.ultimo) {                                                 // correzione del ripasso di oggi
      const log = (m.log || []).slice(0, -1) as [string, number][];
      const sc = ((m as any).schede || []) as string[], ul = (m.log || []).slice(-1)[0];
      if (ul && ul[1] === g && (sc[sc.length - 1] === id || giorno !== ymd(new Date()))) return;   // 22/12: punteggio ritoccato, stesso voto
      (m as any).schede = sc.slice(0, -1);
      Stato.salva(m, true);
      salvaStato(k, m.prima || null, g, giorno, log.concat([[giorno, g]]), id); return;
    }
    salvaStato(k, { d: m.d, s: m.s, due: m.due, ultimo: m.ultimo, n: m.n, lapsi: m.lapsi, esposto: m.esposto }, g, giorno, ((m.log || []) as [string, number][]).concat([[giorno, g]]), id);
  }

  /** Crea le memorie mancanti dei sotto-step completati (prima installazione o dati arrivati dalla sync). */
  function inizializza(): number {
    let n = 0;
    for (const pk of Studio.pkStep()) for (const mat of pk.materie) for (const sub of mat.sottostep)
      if (!mem(sub.k) && Studio.stepFatto(sub.k)) { apprendi(sub.k); n++; }
    return n;
  }

  /** Probabilità di ricordare oggi un sotto-step (0–1); null se mai verificato (solo esposto). */
  function ricordo(k: string, giorno = ymd(new Date())): number | null {
    const m = mem(k); if (!m || !m.ultimo || m.esposto) return null;
    return recuperabilita(Math.max(0, giorni(m.ultimo, giorno)), m.s);
  }
  /** Fase 1 punto 7 (19/12, decisione 4 dell'utente): «a rischio» = probabilità di ricordo sotto il 70%, il primo gradino di coloreRicordo. */
  const A_RISCHIO = Fsrs.RISCHIO;
  type ElemR = { s: number; ultimo?: string; esposto?: boolean };
  let perMat: { v: number; m: Map<string, ElemR[]> } = { v: -1, m: new Map() };
  type MemEsame = MemoriaV & { sk?: string; ripiego?: boolean };
  const diSk = (sk?: string) => { if (!sk) return undefined; const t = trovaScheda(sk); return t ? materiaDi(t.k) : PianiAI.materiaDiSk(sk); };
  /** 22/12: argomento importato ed eliminato. */
  const tolta = (r: MemEsame): boolean => { const x = r.er.slice(4); return r.er.startsWith('con:') ? ImportaDrive.tolto(r.sk || '') : ImportaDrive.tolto(x) || r.er[0] === 's' && !Studio.trovaSotto(x); };
  /** Tipo e id di «tipo:id» (anche «carta:id:r» e «appunto:id:sezione»). */
  const parti = (r: MemEsame) => String(r.er || '').split(':'), forza = (r: MemEsame) => /^carta/.test(r.er) ? Carte.forza(r.s) : r.s;
  function materiaDiMem(r: MemEsame): string | undefined {
    const [t, id] = parti(r), c = Stato.prendi(id), k = t === 'sub' ? id : t === 'carta' ? c && CodaRipasso.subCarta(c as Carta).k : t === 'appunto' && (c as Appunto)?.sub;
    return k ? materiaDi(k) : t === 'pag' ? diSk(id) : t === 'con' && !r.ripiego ? diSk(r.sk) : undefined;
  }
  /** 24/12 (scelta dell'utente): chi ha la data di ripasso oltre l'esame non tornava più prima. Negli ultimi 7 giorni torna una volta: ogni giorno la
   *  sua parte (quanti ne restano ÷ giorni rimasti), i più deboli prima; mai il giorno dell'esame. Si legge soltanto: nessuna data salvata cambia, e il risultato
   *  dipende solo dai dati, quindi è uguale su ogni dispositivo. Un esame senza materia vale per tutte, come nella priorità della coda. */
  let fin = { v: -1, g: '', s: new Set<string>() };
  function finali(g: string): Set<string> {
    if (fin.v === Stato.ver && fin.g === g) return fin.s;
    const s = new Set<string>(), es = esamiNoti().filter(e => e.data >= g && e.data <= piu(g, 7)).sort((a, b) => a.data < b.data ? -1 : 1);
    fin = { v: Stato.ver, g, s }; if (!es.length) return s;
    const gruppi = new Map<string, { da: [number, string][]; oggi: number }>();
    // le unità che il piano ripassa già in quei giorni (per mazzo, sotto-mazzi compresi): le loro carte e domande non raddoppiano.
    // Con un ripasso unico (VocePianoAI.unico) tornano lo stesso, ma solo negli ultimi 3 giorni
    const gia = new Map<string, string[]>(), soli = new Set<string>();
    for (const p of Studio.pianiAttivi()) for (const x of p.giorni) for (const v of x.voci) if (v.isRipassoFSRS && v.uid) {
      const d = Studio.dataVoce(v, x, p.id); if (d >= piu(g, -7) && d <= piu(g, 7)) for (const k of mazziArgomento(p, v.uid).flatMap(Carte.albero)) { gia.set(k, [...gia.get(k) || [], d]); if ((v as VocePianoAI).unico) soli.add(k); }
    }
    const metti = (tipo: string, id: string, r: { due?: string; ultimo?: string }, forza: number, mat = '', mazzo = '') => {
      const e = es.find(e => !mat || !e.materie?.length || traMaterie(e.materie, mat))?.data; if (!e || e === g || r.due! < e) return;
      const w = soli.has(mazzo) ? 3 : 7, da = piu(e, -w), k = tipo + w + e; if (w > 3 ? gia.get(mazzo)?.some(d => d >= da && d < e) : g < da) return;
      const x = gruppi.get(k) || { da: [], oggi: 0 }; gruppi.set(k, x);
      if (r.ultimo === g) x.oggi++; else if (r.ultimo! < da) x.da.push([recuperabilita(giorni(r.ultimo!, e), forza), id]);
    };
    const lontana = (r?: { due?: string; ultimo?: string; s?: number }) => r?.ultimo && r.due! >= es[0].data && r.s! > 0;
    for (const r of Stato.tutti<MemEsame>('memoria')) if (lontana(r)) {
      const [t, id] = parti(r), c = Stato.prendi<Carta>(id);
      if (/^(carta|appunto)$/.test(t) ? c : t === 'pag' ? trovaScheda(id) : !tolta(r) && (t === 'con' ? !r.ripiego && r.sk : schedaDaProporre(id))) metti(t, r.id, r, forza(r), materiaDiMem(r), c?.mazzo);
    }
    for (const q of Stato.tutti<StatQ>('statq')) if (lontana(q.neuro) && QuizRifare.risolvibile(q)) { const c = Stato.prendi<QCreato>(q.sk); metti('quiz', q.id, q.neuro!, q.neuro!.s!, diSk(q.sk), c?.pianoId && c.uid && mazzoPiano(c.pianoId, c.uid)); }
    gruppi.forEach((x, k) => x.da.sort((a, b) => a[0] - b[0] || (a[1] < b[1] ? -1 : 1)).slice(0, Math.max(0, Math.ceil((x.da.length + x.oggi) / giorni(g, k.slice(-10))) - x.oggi)).forEach(y => s.add(y[1])));
    return s;
  }
  /** Da ripassare il giorno `g`: scaduto, o di turno prima dell'esame. */
  const dovuta = (r: { id: string }, due: string | undefined, g: string): boolean => !!due && (due <= g || finali(g).has(r.id));
  /** Elementi FSRS di ogni materia, da tutte le fonti (decisione 1): sotto-step ('sub:'), flashcard ('carta:'), concetti ('con:', non i
   *  ripieghi), pagine a memoria ('pag:'), sezioni degli appunti ('appunto:') e domande dei quiz ('statq', anche dei piani AI con
   *  PianiAI.materiaDiSk). La materia scritta per nome («Biologia») va sul codice della card («BIO»). Rifatti solo se i dati cambiano. */
  function elementiPerMateria(): Map<string, ElemR[]> {
    if (perMat.v === Stato.ver) return perMat.m;
    const m = new Map<string, ElemR[]>();
    const metti = (mat: string | undefined, x: ElemR) => {
      if (!mat || !x.ultimo || !(x.s > 0)) return;
      const c = materiaUnica(mat), l = m.get(c); if (l) l.push(x); else m.set(c, [x]);
    };
    for (const r of Stato.tutti<MemEsame>('memoria')) {
      if (/^(sub|pag|con):/.test(r.er) && tolta(r)) continue;
      metti(materiaDiMem(r), { s: forza(r), ultimo: r.ultimo, esposto: !!r.esposto });
    }
    for (const q of Stato.tutti<StatQ>('statq')) if (q.neuro?.s) metti(diSk(q.sk), { s: q.neuro.s, ultimo: q.neuro.ultimo });
    perMat = { v: Stato.ver, m }; return m;
  }
  /** «Ricordi oggi» di una materia (o, con un giorno futuro, la previsione senza ripassi): media delle R, ogni elemento pesa 1 (decisione 2). */
  function ricordoMateria(mat: string, giorno = ymd(new Date())): { r: number; n: number; aRischio: number } | null {
    return Fsrs.ricordoMedio(elementiPerMateria().get(materiaUnica(mat)) || [], giorno, A_RISCHIO);
  }
  const materieConRicordo = (): string[] => [...elementiPerMateria().keys()];
  /** Scheda da proporre per il ripasso: una prioritaria non usata negli ultimi ripassi, la più debole (punteggio più basso). */
  function schedaDaProporre(k: string): SchedaS | null {
    const t = Studio.trovaSotto(k); if (!t) return null;
    const P = Studio.schedeDi(t.sub).filter(x => x.tipo === 'P');
    if (!P.length) return null;
    const usate = ((mem(k) || {} as any).schede || []) as string[];
    const recenti = new Set(P.length > 1 ? usate.slice(-(P.length - 1)) : []);
    const cand = P.filter(x => !recenti.has(x.id));
    const punt = (x: SchedaS) => { const p = Studio.prog(x.id); return p && p.punteggio != null ? p.punteggio : 75; };
    return (cand.length ? cand : P).slice().sort((a, b) => punt(a) - punt(b))[0];
  }
  const quanteAlGiorno = () => Math.max(1, Math.floor((imp().ripassoMinuti || 30) / MIN_SCHEDA));

  /** Ripassi di un giorno: { oggi (entro il tetto), coda, fatti, minuti }. */
  function delGiorno(giorno = ymd(new Date())) {
    const tutte = Stato.tutti<MemoriaV>('memoria').filter(m => m.er.startsWith('sub:') && schedaDaProporre(m.er.slice(4)));   // 23/12 (B-2): di un corso eliminato no, toglieva il posto ai ripassi veri
    const fatti = tutte.filter(m => m.ultimo === giorno && m.n > 1);
    const scadute = tutte.filter(m => dovuta(m, m.due, giorno) && m.ultimo !== giorno && m.ultimo)
      .map(m => ({ m, k: m.er.slice(4), r: recuperabilita(Math.max(0, giorni(m.ultimo!, giorno)), m.s), esposto: !!m.esposto }))
      .sort((a, b) => a.r - b.r);
    const posti = Math.max(0, quanteAlGiorno() - fatti.length);
    return { oggi: scadute.slice(0, posti), coda: scadute.slice(posti), fatti, minuti: Math.min(posti, scadute.length) * MIN_SCHEDA };
  }

  let ieri = { t: 0, oggi: '', max: '' };
  /** 24/12: ciò che Stato dà a chi legge un ripasso (memoria, domanda di quiz): senza i voti datati oltre domani, di quando l'orologio di un dispositivo era avanti. Prima tornavano fra anni e, per gli
   *  argomenti, i voti nuovi non si registravano. Il record salvato non cambia finché non c'è un voto nuovo: a sbagliare può essere l'orologio di adesso. */
  function letta<T extends Rec>(r: T): T {
    const t = Date.now(); if (t < ieri.t || t - ieri.t > 1e3) ieri = { t, oggi: ymd(new Date(t)), max: ymd(new Date(t + 864e5)) };
    const { oggi, max } = ieri;
    if (r.type === 'memoria') { const m = r as unknown as Memoria, c = String(m.er).startsWith('carta:'); return UnioneMem.vista(m, oggi, max, s => intervallo(c ? Carte.forza(s) : s, ritenzione(oggi))) as unknown as T; }
    const q = r as unknown as StatQ; if (!q.neuro || (q.neuro.ultimo || '') <= max) return r;
    const log = q.confidenceLog || [], b = log.filter(x => ymd(new Date(x.ts)) <= max), via = log.filter(x => !b.includes(x)); let p: SrsN | null = null, g = '';
    for (const x of b) { g = ymd(new Date(x.ts)); const { contrastivo, rimando, ...st } = Neuro.pianifica(p, x.livelloCertezza, x.corretto, g, ritenzione(g)); void contrastivo; void rimando; p = st; }
    if (p && p.due > oggi && via.some(x => !x.corretto)) p.due = oggi;
    return { ...r, ...(g ? { ultima: g } : {}), neuro: p || { ...q.neuro, ultimo: piu(oggi, -1), due: oggi } };
  }

  return { dovuta, finali, letta, W, voto, passo, recuperabilita, intervallo, ritenzione, registra, inizializza, mem, ricordo, ricordoMateria, materieConRicordo, A_RISCHIO, delGiorno, quanteAlGiorno, schedaDaProporre, dataApprendimento, MIN_SCHEDA };
})();

/** Trova una scheda dei pacchetti dal suo id (per aprirla dai ripassi). */
let indiceSchede: { v: number; m: Map<string, { pk: PkStep; m: string; micro: string; s: SchedaS; k: string }> } = { v: -1, m: new Map() };
function trovaScheda(id: string): { pk: PkStep; m: string; micro: string; s: SchedaS; k: string } | null {
  if (indiceSchede.v !== Stato.ver) {        // v0.17: indice ricostruito solo quando i dati cambiano
    const m = new Map<string, { pk: PkStep; m: string; micro: string; s: SchedaS; k: string }>();
    for (const pk of Studio.pkStep()) for (const mat of pk.materie) for (const sub of mat.sottostep) for (const mi of sub.microstep)
      for (const s of mi.schede) if (!m.has(s.id)) m.set(s.id, { pk, m: mat.m, micro: mi.n, s, k: sub.k });
    indiceSchede = { v: Stato.ver, m };
  }
  return indiceSchede.m.get(id) || null;
}

/** Colore della probabilità di ricordare, dai token semantici (19/12, unslop): rosso = a rischio (< 70%), arancio, verde.
 *  22/12: tre colori come le tre parole di Fsrs.fascia; prima «ricordo alto» era verde o, dal 95%, blu. */
function coloreRicordo(r: number): string { return r < Ripassi.A_RISCHIO ? 'var(--sem-rosso)' : r < 0.85 ? 'var(--sem-arancio)' : 'var(--sem-verde)'; }
/** Chip del ricordo di un argomento: a parole, non con un'emoji; sotto il 70% dice anche «a rischio» (l'urgenza non solo col colore). */
function chipRicordo(k: string): HTMLElement | null {
  const r = Ripassi.ricordo(k); if (r == null) return null;
  return h('span.chip-ricordo', { style: { color: coloreRicordo(r), borderColor: coloreRicordo(r) }, title: 'Quanto ricordi oggi questo argomento: stima FSRS a fasce, con i pesi medi (non ancora tarati su di te)' }, Fsrs.parola(r));
}

