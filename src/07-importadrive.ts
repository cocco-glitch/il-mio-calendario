// ============================================================
// v0.58.1 — «📥 Importa quiz da Drive»: elenca i .json delle cartelle «<materia> quiz».
// v0.58.2 — INNESTI: un pacchetto quiz non crea più un percorso a parte «a caso». Si riconosce dove va
//   (riconosci: corso con lo stesso sotto-step o la stessa UD, piano che lo prevede già o con lo step che lo
//   precede) e si INNESTA lì: record 'innesto' (id 'inn-<chiave>') con il sotto-step, il corso e il piano
//   di destinazione e il giorno. Studio applica gli innesti in lettura (applicaCorsi / applicaPiani):
//   i pacchetti originali non vengono toccati, quindi un aggiornamento dal sito non li cancella e il
//   percorso si può CAMBIARE quando si vuole (sposta) senza duplicare nulla. Id scheda invariati.
//   Schemi letti: «schemaVersion 2» (meta.sottoStep, pianoStrutturato.sottoSchede) e «versioneSchema 0.58»
//   (meta.stepId, sottoSchede[].rangeId, quiz[].categoria).
// v0.58.3 — formato AMPLIATO (per domanda: scheda «biologia-3.3-S05», sottoStep, categoria, livello «L1».."L4",
//   spiegazioneDistrattori[3], distractorTypes[3], sourceRef) e import A PARTI (07-importadrive-parti.ts).
//   Una SCHEDA Gemini (18 domande) = una scheda dell'app: id «<cod>-<sottoStep>-<n>» con n = numero della
//   scheda nello step (S05 → 5), stabile qualunque parte arrivi prima. Opzioni ≠ 4 o esatta fuori 0..3: scartata.
// ============================================================

/** Una domanda nello schema dei pacchetti Drive (campi in italiano). */
interface QuizDrive { id?: string; livelloCognitivo?: number | string; livello?: number | string; tipoItem?: string; domanda?: string; opzioni?: string[]; esatta?: number; spiegazione?: string; fonte?: string; erroreTipico?: string; concetto?: string;
  sottoStep?: string; categoria?: string; stepId?: string; scheda?: string | number; coppiaGemellaId?: string;
  spiegazioneDistrattori?: string[] | Record<string, string>; distractorTypes?: string[] | Record<string, string>; sourceRef?: string | SourceRefN;
  // v0.64 quiz-v4 (solo tipi: nessun peso in app.js)
  tipo?: string; risposte?: string[]; elementi?: string[]; rubrica?: string[]; rispostaModello?: string; linguaggio?: string; }
interface SottoSchedaDrive { codice?: string; sottoStep?: string; titolo?: string; durataMin?: number; durataBracMin?: number;
  schedePrioritarie?: string[]; schedeRaffinamento?: string[]; rangeId?: string[]; fonte?: string; didattica?: MicroPianoDidattico; }
interface PacchettoDrive {
  meta?: { materia?: string; codiceMateria?: string; unitaDidattica?: string; unita?: string; sottoStep?: string; stepId?: string; titolo?: string; domandeTotali?: number; ripartizioneSchede?: { totale?: number } };
  programmaCalendario?: { formatoGeneraMjs?: string[]; pianoStrutturato?: { durataTotaleMin?: number; sottoSchede?: SottoSchedaDrive[];
    didattica?: ObiettivoPianoDidattico; ancoraggiRipassoFSRS?: { intervallo?: string; target?: string[] }[] } };
  sottoSchede?: SottoSchedaDrive[];
  quiz?: QuizDrive[];
  parte?: string;
}
/** Il pacchetto letto e tradotto, indipendente dalla destinazione. */
interface TraduzioneDrive { k: string; cod: string; nome: string; sotto: string; ud: string; titolo: string; min: number; dataPacchetto: string;
  sub: SottoS; banche: { sk: string; domande: DomB[] }[]; ripassi: RipassoDrive[]; domande: number; scartate: number; }
/** Un innesto: il sotto-step importato e il posto dove sta (corso, piano, giorno). '' = corso/piano «da Drive». */
interface InnestoRec extends Rec { type: 'innesto'; k: string; cod: string; nome: string; ud: string; titolo: string; min: number; sub: SottoS; corso: string; piano: string; data: string;
  ripassi: RipassoDrive[]; banche: string[]; file: string; aggiornato: string; spostato?: string; rapporto?: RapportoQuiz;
  /** 22/12: importato con le vecchie schede archiviate: è una scheda nuova e si vede (VecchieSchede) */ nuovo?: boolean; }
interface RipassoDrive { giorni: number; etichetta: string; target?: string[]; }
interface DestinazioneDrive { id: string; titolo: string; punti: number; motivo: string; data?: string; }
interface SceltaDrive { corso: string; piano: string; data: string; }

const ImportaDrive = (() => {
  const s = (x: unknown) => typeof x === 'string' ? x.trim() : x == null ? '' : String(x).trim();
  const CORSO_DRV = 'drv-ud-', PIANO_DRV = 'drv-piano';
  /** «3.3» < «3.10» < «4.1»: confronto per numeri. */
  function cmpNum(a: string, b: string): number {
    const x = a.split('.').map(Number), y = b.split('.').map(Number);
    for (let i = 0; i < Math.max(x.length, y.length); i++) { const d = (x[i] || 0) - (y[i] || 0); if (d) return d; }
    return 0;
  }
  const numeroK = (k: string) => k.replace(/^[A-Z]+/, '');
  const udDi = (sotto: string) => Number(sotto.split('.')[0]) || 0;
  const piuGiorni = (data: string, n: number) => { const d = new Date(data + 'T12:00:00'); d.setDate(d.getDate() + n); return ymd(d); };
  // ---------- Innesti: applicati in lettura da Studio ----------
  const innesti = () => Stato.tutti<InnestoRec>('innesto').filter(x => x && x.sub && x.k).sort((a, b) => cmpNum(numeroK(a.k), numeroK(b.k)));
  /** I corsi con dentro i sotto-step innestati (copie: i pacchetti salvati non cambiano). */
  function applicaCorsi(base: PkStep[]): PkStep[] {
    const inn = innesti(); if (!inn.length) return base;
    const out = base.slice(), copiati = new Set<PkStep>();
    for (const x of inn) {
      let i = x.corso ? out.findIndex(p => p.id === x.corso) : -1;
      if (i < 0) {
        const ud = udDi(numeroK(x.k)), id = CORSO_DRV + ud; i = out.findIndex(p => p.id === id);
        if (i < 0) { out.push({ tipo: 'step', id, step: ud, titolo: 'Step ' + ud + (x.ud ? ' (' + x.ud + ')' : '') + ' · importati', aggiornato: x.aggiornato, proprio: true, descrizione: 'Quiz importati (Drive o Centro)', risorse: { libri: {}, quiz: {} }, materie: [] }); i = out.length - 1; copiati.add(out[i]); }
      }
      if (!copiati.has(out[i])) { out[i] = { ...out[i], materie: out[i].materie.slice() }; copiati.add(out[i]); }
      const pk = out[i];
      let mi = pk.materie.findIndex(m => m.m === x.cod);
      if (mi < 0) { pk.materie.push({ m: x.cod, nome: x.nome, libro: '', sottostep: [] }); mi = pk.materie.length - 1; }
      const mat = pk.materie[mi] = { ...pk.materie[mi], sottostep: pk.materie[mi].sottostep.slice() };
      const j = mat.sottostep.findIndex(z => z.k === x.k);
      if (j >= 0) {   // le domande vanno sulle schede per id; si aggiungono microstep o dettagli didattici mancanti
        const es = mat.sottostep[j], nuovi = x.sub.microstep.filter(m => !es.microstep.some(e => e.n === m.n));
        const microstep = es.microstep.map(m => {
          const didattica = x.sub.microstep.find(d => d.n === m.n)?.didattica;
          return didattica && !m.didattica ? { ...m, didattica } : m;
        });
        const didattica = es.didattica || x.sub.didattica;
        if (nuovi.length || didattica !== es.didattica || microstep.some((m, i) => m !== es.microstep[i])) {
          mat.sottostep[j] = { ...es, ...(didattica && { didattica }), microstep: [...microstep, ...nuovi.map(m => ({ ...m, innesto: true }))] };
        }
      } else {
        const dopo = mat.sottostep.findIndex(z => cmpNum(z.n, x.sub.n) > 0);
        mat.sottostep.splice(dopo < 0 ? mat.sottostep.length : dopo, 0, { ...x.sub, innesto: true });
      }
    }
    return out.sort((a, b) => a.step - b.step);
  }
  /** I piani con le voci innestate (lo step il giorno scelto + i ripassi del pacchetto). */
  function applicaPiani(base: PkPiano[]): PkPiano[] {
    const inn = innesti(); if (!inn.length) return base;
    const out = base.slice(), copiati = new Set<PkPiano>();
    const metti = (pid: string, data: string, v: VocePiano) => {
      let i = out.findIndex(p => p.id === pid);
      if (i < 0) { out.push({ tipo: 'piano', id: PIANO_DRV, titolo: '📥 Quiz importati', aggiornato: '', giorniTeoria: 0, proprio: true, nota: 'Quiz importati (Drive o Centro)', giorni: [] }); i = out.length - 1; copiati.add(out[i]); }
      if (!copiati.has(out[i])) { out[i] = { ...out[i], giorni: out[i].giorni.slice() }; copiati.add(out[i]); }
      const p = out[i], gi = p.giorni.findIndex(g => g.data === data);
      if (gi >= 0) p.giorni[gi] = { ...p.giorni[gi], voci: [...p.giorni[gi].voci, v] };
      else { p.giorni.push({ data, voci: [v] }); p.giorni.sort((a, b) => a.data < b.data ? -1 : a.data > b.data ? 1 : 0); }
    };
    for (const x of inn) {
      const pid = x.piano && base.some(p => p.id === x.piano) ? x.piano : PIANO_DRV;
      const dest = base.find(p => p.id === pid);
      if (!(dest && dest.giorni.some(g => g.voci.some(v => v.k === x.k && !v.speciale)))) metti(pid, x.data, { k: x.k, t: x.titolo, min: x.min || undefined, innesto: true });
      for (const r of x.ripassi || []) metti(pid, piuGiorni(x.data, r.giorni), { k: 'RIP-' + x.k + '-' + r.giorni, t: '🔁 Ripasso ' + x.nome + ' ' + numeroK(x.k) + ' (' + r.etichetta + (r.target && r.target.length ? ' · ' + r.target.length + (r.target.length === 1 ? ' scheda' : ' schede') : '') + ')', speciale: true, isRipassoFSRS: true, innesto: true });
    }
    return out;
  }

  // ---------- Salvataggio e spostamento ----------
  const pianoSalvato = (pid: string): PkPiano | null => { const r = pid ? Stato.rec.get('pk-' + pid) : undefined; return r && !r.deleted && r.contenuto && r.contenuto.tipo === 'piano' ? r.contenuto as PkPiano : null; };
  const giaNelPiano = (p: PkPiano | null, k: string) => { if (!p) return ''; for (const g of p.giorni) if (g.voci.some(v => v.k === k && !v.speciale)) return g.data; return ''; };
  /** Mette (o rimette) l'innesto nel corso/piano/giorno scelti. Se il piano prevedeva già lo step in un altro
   *  giorno lo SPOSTA (record 'spostamento', come a mano) invece di duplicarlo. */
  function applicaScelta(x: InnestoRec, sc: SceltaDrive): void {
    const corsoReale = sc.corso && !sc.corso.startsWith(CORSO_DRV) && Stato.rec.get('pk-' + sc.corso) ? sc.corso : '';
    const pianoReale = sc.piano && pianoSalvato(sc.piano) ? sc.piano : '';
    if (x.spostato) Studio.sposta(x.k, null, x.spostato);
    x.spostato = undefined;
    const gia = giaNelPiano(pianoSalvato(pianoReale), x.k);
    if (gia && gia !== sc.data) { Studio.sposta(x.k, sc.data, pianoReale); x.spostato = pianoReale; }
    x.corso = corsoReale; x.piano = pianoReale; x.data = sc.data; x.aggiornato = ymd(new Date());
    Stato.salva(x);
  }
  /** Banca: una scheda già con domande di un altro pacchetto le tiene, e riceve anche le nostre. */
  function salvaBanche(idInn: string, banche: { sk: string; domande: DomB[] }[], vecchie: string[]): string[] {
    const nuove = new Set(banche.map(b => b.sk));
    for (const b of banche) {
      const r = Stato.prendi<BancaImcRec>('bq-' + b.sk);
      if (r && r.pk !== idInn) { r.domande = (r.domande || []).filter(d => !String(d.id).startsWith('q-drv-')).concat(b.domande); Stato.salva(r, true); }
      else Stato.salva({ id: 'bq-' + b.sk, type: 'bancaimc', updatedAt: 0, sk: b.sk, pk: idInn, domande: b.domande } as BancaImcRec, true);
    }
    for (const sk of vecchie) if (!nuove.has(sk)) togliBanca(idInn, sk);
    return [...nuove];
  }
  function togliBanca(idInn: string, sk: string): void {
    const r = Stato.prendi<BancaImcRec>('bq-' + sk); if (!r) return;
    if (r.pk === idInn) { Stato.elimina(r.id); return; }
    r.domande = (r.domande || []).filter(d => !String(d.id).startsWith('q-drv-')); Stato.salva(r, true);
  }
  /** v0.58.1 → v0.58.2: il corso 'drv-<m>-<n>' e il piano 'drv-piano-<m>-<n>' a parte spariscono (le banche passano all'innesto). */
  function togliVecchio(cod: string, sotto: string, idInn: string): void {
    const c = 'drv-' + cod.toLowerCase() + '-' + sotto;
    for (const r of Stato.tutti<BancaImcRec>('bancaimc', true)) if (r.pk === c) { r.pk = idInn; Stato.salva(r, true); }
    if (Stato.prendi('pk-' + c)) Stato.elimina('pk-' + c);
    if (Stato.prendi('pk-drv-piano-' + cod.toLowerCase() + '-' + sotto)) Stato.elimina('pk-drv-piano-' + cod.toLowerCase() + '-' + sotto);
  }
  /** Importa: salva l'innesto (stesso id a ogni reimportazione: aggiorna, non duplica) e lo mette nel posto scelto. */
  /** v0.58.3 (a parti): tiene le schede già importate che questa volta mancano (parte spostata/non ancora rilevata). */
  function accumula(t: TraduzioneDrive, prima: InnestoRec): TraduzioneDrive {
    const nuove = new Set(t.banche.map(b => b.sk)), tenute = (prima.banche || []).filter(sk => !nuove.has(sk) && Stato.prendi<BancaImcRec>('bq-' + sk));
    if (!tenute.length) return t;
    const micro = t.sub.microstep.map(m => ({ ...m, schede: m.schede.slice() }));
    for (const m of prima.sub.microstep) for (const sc of m.schede) {
      if (!tenute.includes(sc.id)) continue;
      let dm = micro.find(x => x.n === m.n); if (!dm) { dm = { n: m.n, schede: [] }; micro.push(dm); }
      if (!dm.schede.some(x => x.id === sc.id)) dm.schede.push(sc);
    }
    for (const m of micro) m.schede.sort((a, b) => a.k - b.k);
    micro.sort((a, b) => cmpNum(a.n, b.n));
    const tenuteB = tenute.map(sk => ({ sk, domande: (Stato.prendi<BancaImcRec>('bq-' + sk)!.domande || []).filter(d => String(d.id).startsWith('q-drv-')) }));
    const banche = [...t.banche, ...tenuteB];
    return { ...t, sub: { ...t.sub, microstep: micro }, banche, domande: banche.reduce((a, b) => a + b.domande.length, 0) };
  }
  function salva(t: TraduzioneDrive, sc: SceltaDrive, file = '', opz: { accumula?: boolean; rapporto?: RapportoQuiz } = {}): InnestoRec {
    const id = 'inn-' + t.k, prima = Stato.prendi<InnestoRec>(id);
    togliVecchio(t.cod, t.sotto, id);
    if (prima && prima.sub && opz.accumula) t = accumula(t, prima);
    if (prima && prima.sub) t.sub.svolto = prima.sub.svolto;
    const x: InnestoRec = { ...(prima || { id, type: 'innesto', updatedAt: 0 } as InnestoRec), k: t.k, cod: t.cod, nome: t.nome, ud: t.ud, titolo: t.titolo, min: t.min, sub: t.sub,
      ripassi: t.ripassi, file: file || (prima && prima.file) || '', banche: [], corso: '', piano: '', data: sc.data, aggiornato: '' };
    if (opz.rapporto) x.rapporto = opz.rapporto; else delete x.rapporto;
    if (VecchieSchede.attivo()) x.nuovo = true;
    x.banche = salvaBanche(id, t.banche, prima ? prima.banche || [] : []);
    applicaScelta(x, sc);
    Stato.notifica();
    return x;
  }
  /** Cambia percorso a un innesto già importato. */
  function sposta(k: string, sc: SceltaDrive): boolean { const x = Stato.prendi<InnestoRec>('inn-' + k); if (!x) return false; applicaScelta(x, sc); Stato.notifica(); return true; }
  /** Toglie un innesto (le sue domande spariscono; i progressi restano, come sempre). */
  function rimuovi(k: string): void {
    const x = Stato.prendi<InnestoRec>('inn-' + k); if (!x) return;
    if (x.spostato) Studio.sposta(x.k, null, x.spostato);
    for (const sk of x.banche || []) togliBanca(x.id, sk);
    Stato.elimina(x.id); Stato.notifica();
  }
  /** 22/12 (utente: «provo a levare gli argomenti e non me lo fa fare»): un corso «importati» o un argomento innestato esiste solo in lettura, quindi
   *  «Elimina» e «Modifica» devono toccare l'innesto, non la copia del corso. */
  const importati = (pk: { id: string }) => pk.id.startsWith(CORSO_DRV);
  /** Gli innesti che si vedono in quel corso, o quello dell'argomento `k`. */
  const nelCorso = (pk: PkStep, k = ''): InnestoRec[] => innesti().filter(x => (!k || x.k === k) && pk.materie.some(m => m.m === x.cod && m.sottostep.some(s => s.k === x.k)));
  const quante = (l: InnestoRec[]) => { const n = l.reduce((s, x) => s + (x.banche || []).reduce((t, sk) => { const r = Stato.prendi<BancaImcRec>('bq-' + sk); return t + (r?.domande || []).filter(d => r!.pk === x.id || String(d.id).startsWith('q-drv-')).length; }, 0), 0); return n ? plurale(n, 'domanda', 'domande') : ''; };
  /** Che cosa sparisce, per la conferma. */
  const perdita = (l: InnestoRec[]): string => { const q = quante(l); return (q ? 'Con ' + (l.length > 1 ? 'loro' : 'lui') + (q[0] === '1' && q[1] === ' ' ? ' sparisce ' : ' spariscono ') + q + '. ' : '') + 'Punteggi e statistiche restano. Puoi annullare subito dopo.'; };
  /** Toglie gli innesti (e il corso `pid`, se c'è) con «Annulla», che rimette argomenti, domande e giorno com'erano. `cambia` tocca un corso che resta e torna
   *  come si disfa: rimettere il corso intero coprirebbe ciò che è arrivato intanto da un altro dispositivo (25/12). */
  function eliminaImportati(l: InnestoRec[], testo: string, pid = '', cambia?: () => () => unknown): void {
    const ids = l.flatMap(x => [x.id, ...(x.banche || []).map(sk => 'bq-' + sk), ...(x.spostato ? [x.spostato === 'piano' ? 'sp-' + x.k : 'sp-' + x.spostato + '-' + x.k] : [])]).concat(pid && !cambia ? 'pk-' + pid : []);
    const copie = ids.map(id => Stato.prendi(id)).filter((r): r is Rec => !!r).map(r => JSON.parse(JSON.stringify(r)) as Rec);
    for (const x of l) rimuovi(x.k);
    const disfa = cambia?.(); if (pid && !cambia) Stato.elimina('pk-' + pid);
    avviso(testo, 10000, undefined, [{ testo: 'Annulla', fn: () => { for (const c of copie) Stato.salva(c, true); const si = disfa?.(); Stato.notifica(); if (si !== false) avviso('Ripristinato.'); } }]);
  }
  /** L'argomento («B3.3») o la scheda («B-3.3.1-2») era in un quiz importato che è stato eliminato e non sta in nessun corso: i suoi punteggi
   *  restano salvati ma non contano più in ricordo, punti deboli ed errori. Reimportandolo tornano. */
  function tolto(k: string): boolean {
    const m = /^([A-Z]+)-?(\d+(?:\.\d+)+)/.exec(k || ''); if (!m) return false;
    for (let n = m[2]; n.includes('.'); n = n.slice(0, n.lastIndexOf('.'))) { const r = Stato.rec.get('inn-' + m[1] + n); if (r) return !!r.deleted && !Studio.trovaSotto(m[1] + n); }
    return false;
  }
  /** Titolo e giorno di un argomento innestato: stanno nell'innesto. */
  function ritocca(x: InnestoRec, titolo: string, data: string): void {
    x.titolo = titolo; x.sub = { ...x.sub, titolo };
    applicaScelta(x, { corso: x.corso || '', piano: x.piano || '', data });
  }
  /** I pacchetti a parte della v0.58.1 diventano innesti (corso/piano «da Drive», giorno di prima). */
  /** R1 allineamento (06/12): gira anche all'avvio dal registro MIGRAZIONI (09-main.ts), con la stessa attesa del sync se c'è un account.
   *  Idempotente: salta se l'innesto esiste e mette la lapide al vecchio pacchetto. Le chiamate all'apertura dei fogli restano
   *  (pacchetti arrivati dopo l'avvio, es. da un backup ripristinato). */
  function migraVecchi(): number {
    if (!migrazioniPronte()) return 0;
    let n = 0;
    for (const r of Stato.tutti<Rec>('pacchetto', true)) {
      const c = r.contenuto as PkStep, m = /^pk-drv-([a-z]+)-(\d+(?:\.\d+)*)$/.exec(r.id);
      if (!m || r.deleted || !c || c.tipo !== 'step' || Stato.prendi('inn-' + m[1].toUpperCase() + m[2])) continue;
      const mat = c.materie[0], sub = mat && mat.sottostep[0]; if (!sub) continue;
      const vp = Stato.prendi<Rec>('pk-drv-piano-' + m[1] + '-' + m[2]), data = giaNelPiano(vp ? vp.contenuto as PkPiano : null, sub.k) || ymd(oggi());
      const banche = Stato.tutti<BancaImcRec>('bancaimc', true).filter(b => b.pk === c.id).map(b => b.sk);
      Stato.salva({ id: 'inn-' + sub.k, type: 'innesto', updatedAt: 0, k: sub.k, cod: mat.m, nome: mat.nome, ud: (c.descrizione || '').replace(/^[^·]*·?\s*/, ''), titolo: sub.titolo, min: 0, sub: { ...sub, innesto: true },
        corso: '', piano: '', data, ripassi: [], banche, file: '', aggiornato: ymd(new Date()) } as InnestoRec);
      togliVecchio(mat.m, m[2], 'inn-' + sub.k); n++;
    }
    if (n) Stato.notifica();
    return n;
  }

  return { salva, sposta, rimuovi, importati, nelCorso, perdita, eliminaImportati, tolto, ritocca, migraVecchi, applicaCorsi, applicaPiani, CORSO_DRV, PIANO_DRV, cmpNum, innesti, numeroK, piuGiorni, s, udDi };
})();
