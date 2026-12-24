// =====================================================================
// 07-uso.ts — R6a (16/12/2026): registro d'uso degli strumenti di studio, base del piano calibrato (R6).
// Scheda e decisioni dell'utente: docs/scouting/2026-12-16-registro-uso.md (C ibrido, inattività 3 min, 12 mesi poi
// riassunto per settimana, solo trasparenza). Registra SOLO gli strumenti che non lasciano già traccia (lezione, lettore,
// mappe, penna, ascolto, lezione in aula registrata, riascolto della registrazione, foto della pagina nel quiz, «foto» e «foto-apri»: solo aperture); quiz, carte, verifiche, simulazioni, pre-test e timer si leggono dai loro record (niente doppioni).
// Niente testo dell'utente: codici di strumento, id di record e numeri. Un record per giorno e per dispositivo
// («uso-AAAA-MM-GG-<dispositivo>»): due dispositivi non si sovrascrivono mai alla sincronizzazione.
// Tempo attivo: conta solo a pagina visibile, sullo strumento aperto più in alto, fino a 3 min dall'ultimo tocco o scorrimento
// (soglia scritta nel record: Kovanović et al. 2015). L'ascolto conta mentre la voce parla.
// Qui sta anche il foglio «Problemi tecnici» (uscito da backup.js, che era al suo tetto): una sola scheda per i registri locali.
// Test: test/uso_registro.py
// =====================================================================
/** Riga del registro: [strumento, chiave (id del materiale), primo minuto del giorno, secondi attivi, aperture, secondi in cui contava già
 *  il timer (23/12: nel «Tempo di studio» gli stessi minuti valgono una volta; manca nelle righe di prima)]. */
type RigaUso = [string, string, number, number, number, number?];
interface UsoRec extends Rec { type: 'uso'; g: string; dev: string; soglia: number; l: RigaUso[]; /** riassunto di una settimana (g = lunedì) */ sett?: 1; }
/** Un evento del lettore unico: giorno, strumento, record d'origine, chiave del materiale, secondi, quante volte, esito 0–1. */
interface EventoUso { g: string; s: string; f: string; k: string; sec: number; n: number; esito?: number; }
const Uso = (() => {
  const SOGLIA = 180, PASSO = 5000, NOMI: Record<string, string> = { lz: 'lezione', let: 'lettore', map: 'mappe', pen: 'penna', voc: 'ascolto', aul: 'aula', ria: 'riascolto' };
  /** vivo: true = conta adesso; false = fermo (esce dopo 3 min); 'pausa' = fermo ma resta aperto (registrazione in pausa); null = finito. */
  type Vivo = () => boolean | 'pausa' | null;
  type Seg = { s: string; k: string; el?: Element; vivo?: Vivo; ult: number };
  const segs: Seg[] = [], acc = new Map<string, RigaUso>();
  let tocco = Date.now(), prima = Date.now(), salvato = Date.now(), timer = 0, pronto = false;
  const segna = () => { tocco = Date.now(); };
  /** Al primo strumento aperto (non al caricamento: i test Node caricano i chunk senza document): ascoltatori e riassunto dei mesi vecchi. */
  function avvia(): void {
    pronto = true;
    for (const t of ['pointerdown', 'keydown', 'wheel', 'scroll', 'touchmove']) document.addEventListener(t, segna, { capture: true, passive: true });
    document.addEventListener('visibilitychange', () => { if (document.visibilityState !== 'visible') { passo(); void salva(); } else prima = Date.now(); });
    addEventListener('pagehide', () => { passo(); void salva(); });
    setTimeout(() => { try { riassumi(); } catch (e) { Registro.errore('archivio', e, 'avviso'); } }, 3000);
  }
  const idRec = (g: string) => 'uso-' + g + '-' + Privacy.idDispositivo();
  const pulita = (k: string) => String(k || '').replace(/\s+/g, ' ').slice(0, 80);
  function somma(x: Seg, sec: number, n: number): void {
    const c = x.s + '\u0000' + x.k, d = new Date(), r = acc.get(c) || [x.s, x.k, d.getHours() * 60 + d.getMinutes(), 0, 0, 0] as RigaUso;
    r[3] += sec; r[4] += n; if (Timer.attivo() && !Timer.inPausa()) r[5]! += sec; acc.set(c, r);
  }
  /** Scrive le righe in sospeso nel record di oggi di questo dispositivo (silenzioso: non ridisegna). */
  function salva(): Promise<void> {
    if (!acc.size) return Promise.resolve();
    const g = ymd(new Date()), id = idRec(g), r: UsoRec = Stato.prendi<UsoRec>(id) || { id, type: 'uso', updatedAt: 0, g, dev: Privacy.idDispositivo(), soglia: SOGLIA, l: [] };
    for (const [s, k, m0, sec, n, t] of acc.values()) {
      let y = r.l.find(z => z[0] === s && z[1] === k); if (!y) r.l.push(y = [s, k, m0, 0, 0, 0]);
      y[3] = Math.round(y[3] + sec); y[4] += n; if (y[5] != null) y[5] = Math.round(y[5] + t!);
    }
    acc.clear(); salvato = Date.now();
    return Stato.salva(r, true);
  }
  /** Un passo del cronometro: lo strumento aperto più in alto conta se la pagina è visibile e c'è stato un tocco negli ultimi 3 min. */
  function passo(): void {
    const ora = Date.now(), dal = (ora - prima) / 1000, dt = Math.min(dal, 2 * PASSO / 1000); prima = ora;
    for (let i = segs.length - 1; i >= 0; i--) {
      const x = segs[i], v = x.vivo ? x.vivo() : undefined;
      if (v === 'pausa') x.ult = ora;
      if (x.el ? !x.el.isConnected : v === null || v === false && ora - x.ult > SOGLIA * 1000) segs.splice(i, 1);
    }
    const su = [...segs].reverse().find(x => x.el);
    if (su && document.visibilityState === 'visible' && ora - tocco < SOGLIA * 1000) somma(su, dt, 0);
    for (const x of segs) if (x.vivo && x.vivo() === true) { x.ult = ora; somma(x, document.visibilityState === 'visible' ? dt : Math.min(dal, 70), 0); }   // a schermo bloccato la voce continua ma il browser sveglia la pagina una volta al minuto
    if (!segs.length) { clearInterval(timer); timer = 0; void salva(); }
    else if (acc.size && ora - salvato > 60000) void salva();
  }
  /** Apre uno strumento: `el` = la sua finestra (finisce quando esce dalla pagina), oppure `vivo` = attivo adesso (la voce). */
  function a(s: string, k: string, el?: Element, vivo?: Vivo): void {
    k = pulita(k); if (!pronto) avvia();
    const c = segs.find(x => x.s === s && x.k === k && x.el === el);
    if (c) { c.ult = Date.now(); return; }
    if (!timer) { prima = Date.now(); timer = setInterval(passo, PASSO) as unknown as number; }
    const x: Seg = { s, k, el, vivo, ult: Date.now() }; segs.push(x); tocco = Date.now(); somma(x, 0, 1);
  }
  /** Lunedì della settimana di g (AAAA-MM-GG). */
  const lunedi = (g: string) => { const d = new Date(g + 'T12:00:00'); d.setDate(d.getDate() - (d.getDay() + 6) % 7); return ymd(d); };
  /** Dopo 12 mesi i giorni di questo dispositivo diventano un riassunto per settimana (stesso tipo, sett: 1). Idempotente. */
  function riassumi(oggiG = ymd(new Date())): number {
    const d = new Date(oggiG + 'T12:00:00'); d.setFullYear(d.getFullYear() - 1); const lim = ymd(d), dev = Privacy.idDispositivo();
    const vecchi = Stato.tutti<UsoRec>('uso').filter(r => !r.sett && r.dev === dev && r.g < lim);
    for (const r of vecchi) {
      const g = lunedi(r.g), id = 'uso-s' + g + '-' + dev, w: UsoRec = Stato.prendi<UsoRec>(id) || { id, type: 'uso', updatedAt: 0, g, dev, soglia: r.soglia, l: [], sett: 1 };
      for (const [s, k, , sec, n] of r.l) { const y = w.l.find(z => z[0] === s && z[1] === k); if (y) { y[3] += sec; y[4] += n; } else w.l.push([s, k, -1, sec, n]); }
      void Stato.salva(w, true); Stato.elimina(r.id);
    }
    return vecchi.length;
  }
  interface MemoriaLog extends Rec { er: string; log?: [string, number, number?, number?, string?][]; ver?: [string, number, number, number][]; }
  interface QuizLog extends Rec { scheda?: { id?: string }; inizio: number; stato?: { P?: { ms?: number; ok?: boolean | null }[] } }
  interface VoceLog { tipo: string; metodo?: string; k?: string; id?: string; sec?: number; fatto?: boolean; esclusa?: string; }
  /** Il lettore unico (R6 passa solo da qui): registro d'uso + record che già portano tempi ed esiti. Giorni tra `da` e `a` compresi. */
  function leggi(da = '0000', a = '9999'): EventoUso[] {
    const o: EventoUso[] = [], dentro = (g: string) => g >= da && g <= a.slice(0, 10), su = (n: number) => Math.round(n * 100) / 100;
    const metti = (e: EventoUso) => { if (dentro(e.g)) o.push(e); };
    for (const r of Stato.tutti<UsoRec>('uso')) for (const [s, k, , sec, n] of r.l) metti({ g: r.g, s: NOMI[s] || s, f: 'uso', k, sec, n });
    for (const r of Stato.tutti<Sessione>('sessione')) if (!r.lz) metti({ g: r.data, s: 'timer', f: 'sessione', k: r.k || '', sec: (r.minuti || 0) * 60, n: 1 });
    for (const r of Stato.tutti<QuizLog>('quizsessione', true)) if (!r.deleted && r.inizio) {
      const P = (r.stato?.P || []).filter(v => v.ok === true || v.ok === false);
      if (P.length) metti({ g: ymd(new Date(r.inizio)), s: 'quiz', f: 'quizsessione', k: r.scheda?.id || '', sec: Math.round(P.reduce((t, v) => t + (v.ms || 0), 0) / 1000), n: P.length, esito: su(P.filter(v => v.ok).length / P.length) });
    }
    for (const r of Stato.tutti<MemoriaLog>('memoria', true)) if (!r.deleted) {
      const tipo = r.er.split(':')[0];
      if (tipo === 'con') { for (const [g, giuste, tot] of r.ver || []) if (tot) metti({ g, s: 'verifica', f: 'memoria', k: r.er, sec: 0, n: tot, esito: su(giuste / tot) }); continue; }
      for (const [g, voto, , sec] of r.log || []) metti({ g, s: tipo === 'carta' ? 'carte' : 'ripasso', f: 'memoria', k: r.er, sec: sec || 0, n: 1, esito: voto > 1 ? 1 : 0 });
    }
    for (const r of Stato.tutti<Simulazione>('simulazione')) if (!r.deleted) metti({ g: r.data, s: 'simulazione', f: 'simulazione', k: r.fileId || '', sec: (r.minuti || 0) * 60, n: r.totale || 1, esito: su((r.pct || 0) / 100) });
    for (const r of Stato.tutti<Pretest>('pretest')) if (!r.deleted) metti({ g: r.data, s: 'pretest', f: 'pretest', k: r.k, sec: 0, n: r.totale || 1, esito: su(r.pct / 100) });
    for (const r of Stato.tutti<Rec & { inizio: number; voci?: VoceLog[] }>('sessioneora', true)) if (!r.deleted && r.inizio) for (const v of r.voci || []) if (v.tipo !== 'pausa')
      metti({ g: ymd(new Date(r.inizio)), s: 'studia-' + (v.metodo || v.tipo), f: 'sessioneora', k: v.k || v.id || '', sec: v.sec || 0, n: 1, esito: v.fatto ? 1 : v.esclusa ? 0 : undefined });
    return o.sort((x, y) => x.g < y.g ? -1 : x.g > y.g ? 1 : 0);
  }
  /** R4 (16/12): minuti della lezione aperta da una voce del piano intelligente, per chiave di voce. La lezione va alla parte di L1 della
   *  stessa unità in calendario quel giorno, se no alla voce da cui è stata aperta; quanti ne valgono lo dice `minuti`.
   *  Lettore e penna no: non sanno la voce. Letto da AdattaPiano (ritmo e lavoro fatto). */
  function perVoce(minuti: (voce: string, g: string, lez: string, sec: number, tim: number) => number): Map<string, number> {
    const lz = new Map<string, string>(), m = new Map<string, number>();
    // R4-1 (16/12, scelta dell'utente): la lezione aperta dal lettore o da Wind, senza voce, conta per la voce L1 dello stesso libro
    // con più pagine in comune (pagine del PDF → numeri del libro come in Lezione.dalPiano); il giorno lo decide `voce`, come sotto.
    const vs = Studio.pkPiani().flatMap(p => p.giorni.flatMap(g => g.voci.filter(v => v.livelloCognitivo === 1 && !v.isRipassoFSRS).map(v => ({ v, d: g.data, p }))));
    for (const l of Stato.tutti<LezioneRec>('lezione')) { let k = l.piano || '', n = 0;
      if (!k) for (const { v, p } of vs) { const x = fonteUnita(p, v.sorgenteRef), c = x && x.l.id === l.fileId ? numeriOra(x.l, l, x.f.nome).filter(q => q >= x.base + x.da && q <= x.base + x.a).length : 0; if (c > n) { n = c; k = v.k; } }
      if (l.pagine.length && k) for (const c of [chiavePagine(l), chiaveLezione(l)]) lz.set(c, k); }
    if (!lz.size) return m;
    // la voce L1 della stessa unità in calendario il giorno della lezione, se no quella da cui è stata aperta (22/12: anche dopo «Ricalcola», che cambia le chiavi)
    const voce = (k0: string, g: string) => vs.find(x => x.d === g && unitaVoce(x.v.k) === unitaVoce(k0))?.v.k || k0;
    lezioniStudiate().forEach((x, g) => x.forEach(([sec, tim], lez) => { const k0 = lz.get(lez), k = k0 && voce(k0, g); if (k) m.set(k, (m.get(k) || 0) + minuti(k, g, lez, sec, tim)); }));
    m.forEach((x, k) => m.set(k, Math.round(x)));
    return m;
  }
  const giorni = () => new Set(Stato.tutti<UsoRec>('uso').filter(r => !r.sett).map(r => r.g)).size;
  function esporta(): void {
    const t = JSON.stringify(Stato.tutti<UsoRec>('uso').map(({ g, dev, soglia, l, sett }) => ({ g, dev, soglia, l, sett })));
    const x = h('a', { href: URL.createObjectURL(new Blob([t], { type: 'application/json' })), download: 'registro-uso-' + ymd(oggi()) + '.json' }) as HTMLAnchorElement;
    document.body.appendChild(x); x.click(); x.remove(); setTimeout(() => URL.revokeObjectURL(x.href), 1000);
  }
  async function svuota(): Promise<boolean> {
    if (await chiedi('Svuotare il registro d’uso?', [{ testo: 'Svuota', valore: 'si', pericolo: true }], 'Tempi e strumenti, anche i minuti di lezione, verranno cancellati da tutti i dispositivi. Quiz, flashcard e risultati restano.') !== 'si') return false;
    acc.clear(); for (const r of Stato.tutti<UsoRec>('uso')) Stato.elimina(r.id);
    return true;
  }
  /** Accorgimento 6 (06/12, decisione 3a): «Problemi tecnici» (Altro › I miei dati). Anteprima del registro locale, poi
   *  Condividi, Copia, Scarica .txt, Svuota. Nessun invio automatico: esce dal dispositivo solo se lo condividi tu.
   *  16/12 (R6a): qui da backup.js, con la riga del registro d'uso (Esporta, Svuota). */
  function problemi(): void {
    const extra = () => 'Salvataggio: ' + DB.modo + (IA.rigaDiagnostica() ? ' · AI: ' + IA.rigaDiagnostica() : '');
    const pre = h('pre.registro-anteprima', { tabindex: '0', 'aria-label': 'Anteprima del registro' }) as HTMLElement;
    const aggiorna = () => { pre.textContent = Registro.testo(extra()); };
    aggiorna();
    const condividi = async () => {
      const t = Registro.testo(extra());
      if (navigator.share) try { await navigator.share({ text: t }); return; } catch (e) { if ((e as Error).name === 'AbortError') return; }
      copia();
    };
    const copia = () => navigator.clipboard.writeText(Registro.testo(extra())).then(() => avviso('Registro copiato: incollalo nel messaggio.'), () => avviso('Non riesco a copiarlo: usa «Scarica .txt».'));
    const scarica = () => {
      const x = h('a', { href: URL.createObjectURL(new Blob([Registro.testo(extra())], { type: 'text/plain' })), download: 'registro-calendario-' + ymd(oggi()) + '.txt' }) as HTMLAnchorElement;
      document.body.appendChild(x); x.click(); x.remove(); setTimeout(() => URL.revokeObjectURL(x.href), 1000);
    };
    const svuotaR = async () => {
      if (await chiedi('Svuotare il registro?', [{ testo: 'Svuota', valore: 'si', pericolo: true }], 'Problemi e ultime azioni registrati su questo dispositivo verranno cancellati.') !== 'si') return;
      Registro.svuota(); aggiorna(); avviso('Registro svuotato.');
    };
    void salva();
    const riga = h('p.tenue.piccolo.uso-riga') as HTMLElement, conta = () => { riga.textContent = 'Registro d’uso: ' + giorni() + (giorni() === 1 ? ' giorno' : ' giorni') + '. Solo strumenti e tempi, nessun testo: serve a calibrare il piano.'; };
    conta();
    foglio({ titolo: 'Problemi tecnici', senzaBozza: true, corpo: h('div', null,
      h('p.tenue.piccolo', null, 'Errori e ultime azioni di questo dispositivo. Non contiene testi, appunti o chiavi: restano qui finché non li condividi tu.'),
      pre,
      h('div.bottoni.registro-azioni', null,
        h('button.btn', { type: 'button', onclick: () => void condividi() }, 'Condividi'),
        h('button.btn.neutro', { type: 'button', onclick: copia }, 'Copia'),
        h('button.btn.neutro', { type: 'button', onclick: scarica }, 'Scarica .txt'),
        h('button.btn.neutro', { type: 'button', onclick: () => void svuotaR() }, 'Svuota')),
      riga,
      h('div.bottoni.registro-azioni', null,
        h('button.btn.neutro', { type: 'button', onclick: esporta }, 'Esporta l’uso'),
        h('button.btn.neutro', { type: 'button', onclick: () => void svuota().then(x => { if (x) { conta(); avviso('Registro d’uso svuotato.'); } }) }, 'Svuota l’uso'))) as HTMLElement });
  }
  return { a, salva, leggi, perVoce, riassumi, giorni, problemi, attivi: () => segs.map(x => x.s + ':' + x.k), SOGLIA };
})();
/** I minuti di oggi di una lezione da proporre in «Fine sessione»: quelli del registro o, se già corretti oggi, il numero corretto più quelli fatti da allora.
 *  La correzione è una sola per lezione e giorno: si riscrive. */
function correzioneLezione(lez: string, minuti: number): { minuti: number; salva(m: number, k: string, titolo: string): void } {
  lez = chiaviLezione()(lez); const g = ymd(new Date()), gia = correzioni().prendi(g, lez), id = gia?.lz ? gia.id : 'ses-' + g + '-' + lez, [sec, tim] = lezioniStudiate(g).get(g)?.get(lez) || [minuti * 60, 0];
  const proposti = Math.round(gia ? +gia.minuti + Math.max(0, sec - (gia.lz ? +gia.lz[1] || 0 : sec)) / 60 : minuti);
  return { minuti: proposti, salva: (m, k, titolo) => { if (m > 0 && (gia || m !== proposti)) Stato.salva({ id, type: 'sessione', updatedAt: 0, data: g, inizio: dtStr(new Date()), minuti: m, k, titolo, lz: [lez, Math.round(sec), Math.round(tim)] } as Sessione); } };
}
