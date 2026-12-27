// 07-audiodrive.ts — 25/12/2026 (soglie di D per 3.3.i; chunk audio-drive.js, uscito da proteggi.js): la copia delle registrazioni in «Lezioni audio».
// L'id del file si chiede a Drive e si scrive nella scheda PRIMA di caricare: se la risposta si perde, o l'app si chiude, si ritrova lo stesso file invece di farne
// un altro. È salvata solo se l'impronta (SHA-256) del file su Drive è quella dei byte di qui.
const AudioDrive = (() => {
  type Su = { size?: string; trashed?: boolean; sha256Checksum?: string } | null;
  /** Aggiorna la scheda riletta adesso (può essere cresciuta); false se non c'è più. */
  const segna = async (id: string, piu: Partial<RegAudio>) => { let c = false; const si = await Proteggi.negozio('readwrite', r => { const q = r.get(id); q.onsuccess = () => { if (q.result) { c = true; r.put({ ...q.result, ...piu }, id); } }; }); return c && si !== undefined; };
  /** true = su Drive c'è, identica. */
  async function una(D: typeof Drive, cart: string, m: RegAudio): Promise<boolean> {
    const z = await Proteggi.negozio<Blob[]>('readonly', (_, p) => p.getAll(IDBKeyRange.bound(m.id + '|', m.id + '|~')));
    if (!z || z.length < m.n) return false;   // cancellata nel frattempo, o archivio che non si legge: 0 byte prendevano il posto della copia buona
    const b = new Blob(z, { type: m.tipo }); let mia = '';
    // a pezzi (improntaPdf), solo quando serve il confronto: l'audio intero in memoria poteva far chiudere l'app su iPhone, e la copia riparte a ogni apertura
    const sha = async () => mia ||= await caricaChunk('lettore-file.js', () => typeof improntaPdf !== 'undefined').then(() => improntaPdf(b.stream(), b.size));
    const nome = (m.nome + ' ' + m.quando.slice(0, 16).replace('T', ' ')).replace(/[\\/:*?"<>|]/g, '-') + '.' + (m.tipo.split('/')[1] || 'm4a').split(';')[0];
    let id = m.drive, usato = !!m.driveN;   // usato: quell'id ha già avuto un file, e non si può riprendere
    for (let giro = 0; giro < 3; giro++) {
      const su: Su = id ? await D.api('files/' + id, { query: { fields: 'size,trashed,sha256Checksum' } }).catch((e: Error) => { if (/^Drive 404/.test(e.message)) return null; throw e; }) : null;
      // Stessa grandezza e altri byte = un altro audio, come più lunga: non si copre. Se Drive non dà l'impronta la si calcola scaricando il file, una volta sola (fino a 20 MB, come CopieVere).
      // Dal secondo giro il file l'abbiamo appena scritto noi: se l'impronta non torna si rimanda lì
      if (su && !su.trashed && +su.size! === b.size) {
        if (su.sha256Checksum) { if (!giro && su.sha256Checksum !== await sha()) su.trashed = true; }
        else if (!m.mis && b.size < 2e7) { await sha(); const x = await D.scaricaBlob(id!); if (await improntaPdf(x.stream(), x.size) !== mia) su.trashed = true; }
      }
      const c = su && !su.trashed && !(+su.size! > b.size);
      // R60 (27/12): più lunga di questa = un altro audio, non la sua copia. Si lascia lì e se ne fa una uguale accanto: valeva «copiata», e chi cancellava perdeva quella di qui senza domanda
      if (c) {
        if (!su.size) return false;   // senza misura si riprova più tardi
        const pari = +su.size === b.size, cert = pari && su.sha256Checksum;
        if (pari && (!cert || cert === await sha())) return await segna(m.id, { drive: id, driveN: m.n, mis: b.size }) && !(m.agg && !cert);   // senza impronta di Drive: copiata, ma da qui non si toglie
      } else if (!id || su || usato) {
        id = (await D.api('files/generateIds', { query: { count: '1' } })).ids[0] as string; usato = false;
        if (!await segna(m.id, { drive: id, driveN: 0, mis: 0 })) return false;
      }
      await D.carica(nome, cart, b, m.tipo, c ? id : undefined, c ? undefined : id).catch((e: Error) => { if (!/^Drive 409/.test(e.message)) throw e; usato = true; });   // 409: l'ha appena creato un'altra finestra (si rilegge), o non è più nostro (se ne chiede un altro)
    }
    return false;
  }
  /** R49 (26/12, con E): la copia di questa registrazione c'è davvero, adesso? Sola lettura: fuori dal cestino, stessa grandezza e stessa impronta. Un file senza impronta per
   *  «copiata» basta, per togliere l'ultima copia no. Se Drive non risponde lancia. */
  const mie = new Map<string, string>();   // l'impronta di qui, una volta per apertura (chi esce ricontrolla a ogni giro)
  async function impronta(k: string, b: Blob): Promise<string> {
    if (!mie.has(k)) { await caricaChunk('lettore-file.js', () => typeof improntaPdf !== 'undefined'); mie.set(k, await improntaPdf(b.stream(), b.size)); }
    return mie.get(k)!;
  }
  async function vera(D: typeof Drive, m: RegAudio, l: Map<string, Su>): Promise<boolean> {
    const su: Su = l.get(m.drive!) || (m.drive ? await D.api('files/' + m.drive, { query: { fields: 'size,trashed,sha256Checksum' } }).catch((e: Error) => { if (/^Drive 404/.test(e.message)) return null; throw e; }) as Su : null); if (!su || su.trashed || !su.sha256Checksum) return false;
    const z = await Proteggi.negozio<Blob[]>('readonly', (_, p) => p.getAll(IDBKeyRange.bound(m.id + '|', m.id + '|~'))); if (!z || z.length < m.n) throw Error(Proteggi.NON_LETTO);
    const b = new Blob(z, { type: m.tipo }), k = m.id + '|' + b.size; if (+su.size! !== b.size) return false;
    return await impronta(k, b) === su.sha256Checksum;
  }
  /** Le foto degli appunti (riferimenti «imc-img:…») che su Drive non hanno una copia uguale: assenti, vuote, troncate, con altri byte. `su` = le impronte dei file col suo nome. Si leggono una alla volta. */
  async function foto(l: string[], su: (r: string) => (string | undefined)[]): Promise<string[]> {
    const manca: string[] = [];
    for (const r of l) {
      const s = Allegati.subito(r) || await Allegati.leggi<string>(x => x.get(r)); if (s === null) throw Error(Proteggi.NON_LETTO);
      if (s && !su(r).includes(await impronta(r, new Blob([s])))) manca.push(r);   // senza `s` qui non c'è niente da perdere
    }
    return manca;
  }
  /** Toglie la conferma (`mis`) alle registrazioni la cui copia non c'è o è diversa: tornano «da caricare», e chi cancella le conta (Proteggi.daCaricare). Ritorna quante. `l` = l'elenco di «Lezioni audio», per id:
   *  una richiesta sola; chi non c'è si guarda da solo (spostato). Solo se la scheda è ancora quella guardata: un'altra finestra può aver appena finito la copia. `drive` e `driveN` restano, servono a `una` (E). */
  async function controlla(D: typeof Drive, reg: RegAudio[], l: Map<string, Su>): Promise<number> {
    let no = 0;
    for (const m of reg) if (!await vera(D, m, l)) {
      if (await Proteggi.negozio('readwrite', r => { const q = r.get(m.id); q.onsuccess = () => { const x = q.result as RegAudio; if (x && x.drive === m.drive && x.n === m.n) r.put({ ...x, mis: 0 }, m.id); }; }) === undefined) throw Error(Proteggi.NON_LETTO);
      tentate.delete(m.id + m.n); no++;   // tentata un attimo fa: si riprova lo stesso
    }
    return no;
  }
  // 25/12 (idea di D): la copia parte da sola anche all'apertura. Se l'app muore mentre copia, riprovare ogni volta la farebbe morire ogni volta. Il segno si scrive prima di
  // partire e si toglie comunque finisca (anche a rete caduta): chi lo trova, col lucchetto in mano, sa che chi copiava è morto. Mai bloccata per sempre: dalla 2ª di fila
  // aspetta 1 ora, dalla 3ª 24; intanto passano le altre. Senza localStorage si copia come se il segno non ci fosse. `v` = quante volte, `t` = l'ultima, `via` = in corso, `sf` = app in sottofondo (lì la chiude iOS o chi studia: non conta).
  type Prove = Record<string, { v: number; t: number; via?: 1; sf?: 1 }>;
  const K = 'imc-audio-prova', leggi = (): Prove => { try { return JSON.parse(localStorage.getItem(K) || '{}') || {}; } catch (_) { return {}; } };
  const cambia = (f: (s: Prove) => void) => { const s = leggi(); f(s); try { if (Object.keys(s).length) localStorage.setItem(K, JSON.stringify(s)); else localStorage.removeItem(K); } catch (_) { /* si copia lo stesso */ } return s; };
  let tentate = new Set<string>(), fine = -1e9;
  /** `solo`: l'ha chiesto chi studia («Riprova», «Aggiungi»: quella; «Esci»: '' = tutte), niente attesa. Chi esce ha appena aspettato il giro in corso: quelle
   *  tentate lì e non riuscite non si ricominciano (D, 25/12: con la rete muta l'attesa raddoppiava), solo quelle che il giro aveva saltato. */
  async function carica(D: typeof Drive, reg: RegAudio[], solo?: string): Promise<number> {
    const subito = solo !== undefined, k = (m: RegAudio) => m.id + m.n; if (solo === '' && performance.now() - fine < 5e3) reg = reg.filter(m => !tentate.has(k(m)));
    if (!reg[0]) return 0; tentate = new Set();
    let fatte = 0; const ora = Date.now(), cart = await D.sottocartella('Lezioni audio');
    const s = cambia(o => { for (const [id, x] of Object.entries(o)) { if (x.via && !x.sf) { x.v++; x.t = ora; } delete x.via; delete x.sf; if (!x.v || !subito && !reg.some(m => m.id === id)) delete o[id]; } }), v = (m: RegAudio) => s[m.id]?.v || 0;
    for (const m of [...reg].sort((a, b) => v(a) - v(b))) {   // le sospette per ultime
      const da = ora - (s[m.id]?.t || 0); if (!subito && v(m) > 1 && da >= 0 && da < (v(m) > 2 ? 864e5 : 36e5)) continue;   // da < 0: orologio spostato indietro, l'attesa non si allunga
      const segno = () => cambia(o => { const x = o[m.id] ||= { v: 0, t: 0 }; x.via = 1; if (document.hidden) x.sf = 1; else delete x.sf; }), chiusa = () => cambia(o => { if (o[m.id]) o[m.id].sf = 1; });
      tentate.add(k(m)); segno(); document.addEventListener('visibilitychange', segno); addEventListener('pagehide', chiusa);
      try {   // una che Drive rifiuta non ferma le altre
        if (await una(D, cart, m)) { fatte++; cambia(o => { delete o[m.id]; }); if (m.agg) await Proteggi.togli(m.id); }   // R3 (sì dell'utente): testo già nell'appunto e copia confermata adesso
      } catch (e) { console.warn(e); }
      finally { document.removeEventListener('visibilitychange', segno); removeEventListener('pagehide', chiusa); cambia(o => { const x = o[m.id]; if (x) { delete x.via; delete x.sf; if (!x.v) delete o[m.id]; } }); }
    }
    fine = performance.now(); return fatte;
  }
  return { carica, controlla, foto, impronta };
})();
