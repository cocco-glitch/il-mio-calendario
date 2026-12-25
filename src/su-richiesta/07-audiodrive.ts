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
      const su: Su = id ? await D.api('files/' + id, { query: { fields: 'size,trashed,sha256Checksum' } }).catch((e: Error) => { if (/^Drive 404/.test(e.message)) return null; throw e; }) : null, c = su && !su.trashed;
      if (c) {
        if (!su.size || m.agg && +su.size > b.size) return false;   // senza misura si riprova più tardi; e da qui si toglie solo se è identica
        const pari = +su.size === b.size, cert = pari && su.sha256Checksum;
        if (+su.size > b.size || pari && (!cert || cert === await sha())) return await segna(m.id, { drive: id, driveN: m.n, mis: b.size }) && !(m.agg && !cert);   // più lunga di qui: non si tocca. Senza impronta di Drive: copiata, ma da qui non si toglie
      } else if (!id || su || usato) {
        id = (await D.api('files/generateIds', { query: { count: '1' } })).ids[0] as string; usato = false;
        if (!await segna(m.id, { drive: id, driveN: 0, mis: 0 })) return false;
      }
      await D.carica(nome, cart, b, m.tipo, c ? id : undefined, c ? undefined : id).catch((e: Error) => { if (!/^Drive 409/.test(e.message)) throw e; usato = true; });   // 409: l'ha appena creato un'altra finestra (si rilegge), o non è più nostro (se ne chiede un altro)
    }
    return false;
  }
  async function carica(D: typeof Drive, reg: RegAudio[]): Promise<number> {
    let fatte = 0; const cart = await D.sottocartella('Lezioni audio');
    for (const m of reg) try {   // una che Drive rifiuta non ferma le altre
      if (!await una(D, cart, m)) continue;
      fatte++; if (m.agg) await Proteggi.togli(m.id);   // R3 (sì dell'utente): testo già nell'appunto e copia confermata adesso
    } catch (e) { console.warn(e); }
    return fatte;
  }
  return { carica };
})();
