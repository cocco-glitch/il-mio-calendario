// 07-riepilogo.ts — 15/12 (allineamento del ponte, I3; scheda docs/scouting/2026-12-15-ponte-pwa-artefatto.md, «da Anki: dirlo, mai in
// silenzio»): cosa fa un'unione PRIMA di farla, in 4 numeri. Unico conteggio per ogni import: «Importa backup» (07-backup.ts), dati della
// PWA nell'artefatto (07-ponte.ts) e il pacchetto artefatto → PWA (parte 3). Chunk unione.js. Segue le regole di Stato.unisci (03-modello.ts).
type ContoUnione = { nuovi: number; aggiornati: number; presenti: number; saltati: number };
const Riepilogo = (() => {
  const senzaData = (r: Rec): string => JSON.stringify({ ...r, updatedAt: 0, acc: 0 });
  /** 27/12: gli stessi valori. Gli orari dei campi (`mt`) e i tutorial già visti delle impostazioni non sono un cambiamento: «Ripristina tutto» diceva «1 aggiornato» senza che cambiasse niente. */
  const nudo = (r: Rec) => UnioneCampi.testo({ ...r, updatedAt: 0, acc: 0, mt: 0, aiutiVisti: 0 }), uguali = (a: Rec, b: Rec) => senzaData(a) === senzaData(b) || a.type === 'impostazioni' && nudo(a) === nudo(b);
  /** Da chiamare prima di Stato.unisci(recs, modo). Nuovi: qui non c'erano (le lapidi di cose mai viste non contano). Aggiornati: l'unione li
   *  cambia. Già presenti: uguali, o lasciati com'erano da «Solo mancanti». Saltati: con «Unisci», quelli modificati qui dopo. */
  function conta(recs: Rec[], modo: 'unisci' | 'mancanti' | 'ripristina' = 'unisci', sync = false): ContoUnione {
    const c: ContoUnione = { nuovi: 0, aggiornati: 0, presenti: 0, saltati: 0 }, visti = new Set<string>(), limite = sync ? 0 : Date.now() + 86400000;
    for (const x of recs) {
      // 21/12 (trovato da C): la stessa riparazione di Stato.unisci, su una copia. Ciò che unisci scarta (evento senza date valide: va tra
      // gli opachi) non è né nuovo né aggiornato; una data oltre domani si conta come unisci la tratterà. Prima risultava «aggiornato».
      const e = x && typeof x === 'object' && x.type !== 'parte' ? riparaRec({ ...x }, limite) : null;
      if (!e || visti.has(e.id)) continue;
      visti.add(e.id);
      const m = Stato.rec.get(e.id) as Rec | undefined;
      if (!m) { if (!e.deleted) c.nuovi++; continue; }
      const ue = e.updatedAt || 0, um = m.updatedAt || 0;
      // 22/12: ripassi e libri si uniscono (unisciRec): conta ciò che ne esce, se no un ripasso aggiunto risultava «saltato»
      const u = modo === 'unisci' ? unisciRec(m, e) : e.type === 'statq' && m.type === 'statq' ? StatQC.unisci(m as StatQ, e as StatQ) : null;   // le risposte ai quiz si sommano in ogni modo
      if (uguali(e, m) || modo !== 'unisci' && u && StatQC.uguali(u, m)) c.presenti++;
      else if (u && senzaData(u) !== senzaData(m)) c.aggiornati++;
      else if (modo === 'ripristina' || (modo === 'mancanti' ? !!m.deleted && !e.deleted : ue > um)) c.aggiornati++;
      else if (modo === 'unisci' && um > ue) c.saltati++;
      else c.presenti++;
    }
    return c;
  }
  /** «3 nuovi · 5 aggiornati · 120 già presenti · 2 saltati perché modificati qui dopo» (i saltati solo se ci sono). */
  function frase(c: ContoUnione): string {
    return c.nuovi + (c.nuovi === 1 ? ' nuovo' : ' nuovi') + ' · ' + c.aggiornati + (c.aggiornati === 1 ? ' aggiornato' : ' aggiornati') + ' · '
      + c.presenti + ' già presenti' + (c.saltati ? ' · ' + c.saltati + (c.saltati === 1 ? ' saltato perché modificato' : ' saltati perché modificati') + ' qui dopo' : '');
  }
  /** Unione che si dice solo se cambia qualcosa (allineamento del ponte, 🟡 2: la copia di Claude nell'artefatto). */
  function unisci(recs: Rec[], chi: string, uguali = 0): number {   // `uguali`: già presenti, non passati (22/12, 07-artefatto.ts)
    const c = conta(recs, 'unisci', true); c.presenti += uguali; const n = Stato.unisci(recs, 'unisci', true);
    if (c.nuovi + c.aggiornati) avviso(chi + ': ' + frase(c) + '.', 8000);
    return n;
  }
  /** 27/12 (trovato da G): prima di «Ripristina tutto», anche per un elemento solo. Si rilegge e si confronta: false = non c'è, o non è uguale (memoria piena). Ciò che cambia intanto entra: si rifà. 26/12: qui da 03-copielocali.ts (spazio in app.js), serve solo a backup.js. */
  async function primaDiRipristinare(): Promise<boolean> {
    const k = 'r-' + Date.now(); for (let i = 0; i < 9; i++) { const v = Stato.ver, l = Stato.esportaTutto(), t = JSON.stringify(l); if (!await CopieLocali.scrivi('ripristino', t, CopieLocali.elementi(l), k) || JSON.stringify(await CopieLocali.leggi(k).catch(() => 0)) !== t) return false; if (v === Stato.ver) return true; }
    return false;
  }
  return { primaDiRipristinare, conta, frase, unisci };
})();
