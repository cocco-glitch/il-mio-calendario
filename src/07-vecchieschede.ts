// 07-vecchieschede.ts — archivio delle «vecchie schede» (Step 1, 2, 3…), chiesto dall'utente il 22/12/2026: «quelle vecchie non le voglio vedere».
// È solo un filtro in LETTURA, in un posto solo: Stato.tutti() salta i record archiviati, quindi escono insieme da Progressi, ripassi, Oggi, calendario,
// ricerca, Preparazione e domande dell'AI. I record restano: sync, backup e ponte leggono Stato.esporta(), che dà tutto. Rimettendo «Visibili»
// (Altro › Studio e AI) torna ogni cosa com'era. Chi cerca un record per non crearne un doppione usa Stato.tutti(tipo, true). Test: test/vecchie_schede.py.
//
// Vecchio = pacchetto a step non creato dall'utente (`proprio`), i due piani del sito, gli innesti che ci si agganciano e i dati di quegli argomenti
// («B1.1») e di quelle schede («B-1.1.1-1»): quelli scritti nei pacchetti e, per le stesse materie, quelli con la stessa numerazione (Step non caricati).
// Un argomento che sta anche in un corso dell'utente NON è vecchio; un quiz importato in una materia che i pacchetti a step non hanno, nemmeno.
// Un quiz importato quando l'archivio è già attivo (InnestoRec.nuovo) o fatto con la coda dell'app è dell'utente e si vede.
// Restano: appunti e mappe (le carte di un appunto agganciato no: peserebbero su «ricordo oggi»; nel testo restano), quiz creati, lezioni, piani intelligenti e generati, minuti del timer, voti ed esami.
const VecchieSchede = (() => {
  const PIANI = new Set(['piano', 'piano-raffinamento']), ARG = /^[A-Z]+\d+(\.\d+)+$/, SCHEDA = /^[A-Z]+-\d+(\.\d+)+-\d+$/;
  type R = Rec & { contenuto?: { tipo: string; id: string; proprio?: boolean; materie?: MateriaS[] }; k?: string; cod?: string; corso?: string; sk?: string; schedaId?: string; er?: string; sub?: string; padre?: string; mazzo?: string; origine?: { scheda?: string };
    chiusa?: number; scheda?: SchedaS; voci?: VoceSessione[] };
  let memo = { ver: -1, acc: '', loro: new Set<string>(), codici: new Set<string>(), mie: new Set<string>(), corsi: new Set<string>(), mazzi: new Map<string, boolean>() };
  const mio = (x: InnestoRec) => x.nuovo || /^coda:/.test(x.file || '');
  function chiavi(): typeof memo {
    if (memo.ver === Stato.ver) return memo;
    memo = { ver: Stato.ver, acc: '', loro: new Set(), codici: new Set(), mie: new Set(), corsi: new Set(), mazzi: new Map() };
    const argomento = (s: Set<string>, a: SottoS) => { s.add(a.k); for (const mi of a.microstep || []) for (const x of mi.schede || []) s.add(x.id); };
    for (const r of Stato.rec.values()) {
      memo.acc ||= (r as { acc?: string }).acc || '';
      if (r.type === 'innesto' && mio(r as InnestoRec) && !r.deleted) argomento(memo.mie, (r as InnestoRec).sub);
      const c = r.type === 'pacchetto' && !r.deleted ? (r as R).contenuto : undefined; if (!c || c.tipo !== 'step') continue;
      const s = c.proprio ? memo.mie : memo.loro; if (c.proprio) memo.corsi.add(c.id);
      for (const m of c.materie || []) { if (!c.proprio) memo.codici.add(m.m); for (const a of m.sottostep || []) argomento(s, a); }
    }
    return memo;
  }
  /** La chiave di un argomento o di una scheda è delle vecchie. */
  const chiave = (k?: string): boolean => { if (!k) return false; const c = chiavi(); return !c.mie.has(k) && (c.loro.has(k) || c.codici.has(materiaDi(k)) && (ARG.test(k) || SCHEDA.test(k))); };
  /** Il mazzo è agganciato, da solo o dal mazzo che lo contiene, a un argomento vecchio. */
  function mazzo(id?: string, giro = 0): boolean {
    if (!id || giro > 20) return false;
    const l = chiavi().mazzi, v = l.get(id); if (v !== undefined) return v;
    const m = Stato.rec.get(id) as R | undefined, si = !!m && (m.sub ? chiave(m.sub) : mazzo(m.padre, giro + 1)); l.set(id, si); return si;
  }
  /** Una carta è vecchia per il suo mazzo o perché nata dagli errori di una scheda vecchia. */
  const carta = (r?: R): boolean => !!r && (mazzo(r.mazzo) || chiave(r.origine?.scheda));
  function memoria(r: R): boolean {
    const i = (r.er || '').indexOf(':'), t = (r.er || '').slice(0, i), x = (r.er || '').slice(i + 1);
    return t === 'carta' ? carta(Stato.rec.get(x.replace(/:r$/, '')) as R | undefined) : t === 'con' ? chiave(r.sk) : (t === 'sub' || t === 'pag') && chiave(x);
  }
  const TIPI: Record<string, (r: R) => boolean> = {
    pacchetto: r => { const c = r.contenuto; return !!c && (c.tipo === 'step' ? !c.proprio : PIANI.has(c.id)); },
    innesto: r => !mio(r as unknown as InnestoRec) && chiavi().codici.has(r.cod || '') && !chiavi().corsi.has(r.corso || ''),
    progresso: r => chiave(r.id.replace(/^prog-(step-(raff-)?)?/, '')),
    memoria, mazzo: r => mazzo(r.id), carta, domanda: r => chiave(r.schedaId),
    statq: r => chiave(r.sk), modq: r => chiave(r.sk), propq: r => chiave(r.sk), bancaimc: r => chiave(r.sk),
    quizsessione: r => chiave(r.scheda?.id),
    sessioneora: r => !r.chiusa && (r.voci || []).some(v => !v.fatto && (chiave(v.k) || chiave(v.id))),
  };
  /** Il codice di chi arriva adesso con il numero di una vecchia scheda (B → BNU). Dipende solo dal vecchio: è lo stesso su ogni dispositivo, anche mai sincronizzato.
   *  Il nome della materia resta lo stesso, quindi nei menu e nei conti le due sono una materia sola (stessaMateria). */
  const nuovo = (cod: string): string => cod + 'NU';
  /** Senza una scelta: archiviate sui dati del proprietario, che l'ha chiesto; visibili per chiunque altro. Si calcola, non si scrive: vale anche
   *  nell'artefatto senza accesso né ponte, perché ogni record porta l'account che l'ha salvato (`acc`). */
  const attivo = () => { const v = imp()?.vecchieSchede, chi = v ? '' : Drive.stato.email || chiavi().acc; return v ? v === 'archiviate' : !!chi && hashEmail(chi) === HASH_PROPRIETARIO; };
  const vecchio = (r: Rec): boolean => TIPI[r.type]?.(r as R) || false;
  return {
    chiave, attivo, vecchio, nuovo,
    /** Il mazzo è archiviato: niente comandi per ripassarlo. */ mazzo: (id: string): boolean => attivo() && mazzo(id),
    /** I corsi a step anche se archiviati: dicono ancora nome e colore di una materia (minuti, esami, appunti). */
    pacchetti: (): PkStep[] => attivo() ? Stato.tutti<Rec>('pacchetto', true).map(r => r.contenuto).filter(x => x?.tipo === 'step') : [],
    /** Il filtro per Stato.tutti: null se non c'è niente da togliere (archivio spento, tipo che non riguarda le schede). */
    filtro: (tipo: string): ((r: Rec) => boolean) | null => TIPI[tipo] && attivo() ? r => !vecchio(r) : null,
    /** C'è qualcosa di vecchio da archiviare o da mostrare (la riga in Altro compare solo allora). */
    ci: (): boolean => { for (const r of Stato.rec.values()) if (r.type === 'pacchetto' && !r.deleted && vecchio(r)) return true; return false; },
  };
})();
