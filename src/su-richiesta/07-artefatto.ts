// 07-artefatto.ts — 14/12 fusione F1–F2 (docs/scouting/2026-12-14-fusione-artefatti.md): funzioni del visore di claude.ai.
// Chunk artefatto.js, caricato da 09-main.ts solo se IN_ARTEFATTO (build-artefatto.mjs): nella PWA non parte mai.
// F1 (A2): download dal visore. F2 (A5, intervento 1): il motore AI è `sample`, sull'uso del piano Claude di chi guarda.
//   Unico ingresso resta IA.invia (07-ia.ts), che dentro l'artefatto passa di qui; il trasporto non sta in ai-claude.js perché
//   `sample` esiste solo nel visore. Misure del blocco 0 (iPhone): 11/12 riuscite, l'unico errore un upstream_error passato al giro dopo;
//   quick ~0,7 s, default ~0,8 s, complex ~2 s; modelApplied sempre null → si mostra il livello, non il nome del modello.

/** Capacità `downloads` del contratto degli artefatti: salva un file sul dispositivo passando dal visore. */
interface ScaricatoreClaude { save(o: { filename: string; data: Blob }): Promise<unknown> }
type LivelloSample = 'quick' | 'default' | 'complex';
type TurnoSample = { role: 'user' | 'assistant'; content: string };
interface OpzSample { modelTier: LivelloSample; cache?: boolean; images?: Blob[]; onText?: (x: { text: string }) => void }
interface RispSample { text?: string; truncated?: boolean; modelTierApplied?: string; modelApplied?: string | null }
type FnSample = (input: TurnoSample[], o: OpzSample) => Promise<RispSample>;
/** Scelte del motore: Automatica = predefiniti per il piano Pro; Manuale = livello per gruppo di funzioni e lavori in parallelo. */
type ScelteMotore = { modo: 'auto' | 'manuale'; genera: LivelloSample; revisione: LivelloSample; rapide: LivelloSample; paralleli: number };

const Artefatto = (() => {
  let scaricatore: Promise<ScaricatoreClaude | null> | null = null;
  /** La capacità si chiede una volta sola; se il visore non risponde in 15 s si considera assente. */
  function prendiScaricatore(): Promise<ScaricatoreClaude | null> {
    const c = claudeRuntime();
    if (!c) return Promise.resolve(null);
    return scaricatore || (scaricatore = Promise.race([
      c.use('downloads').then(d => (d && typeof (d as ScaricatoreClaude).save === 'function' ? d as ScaricatoreClaude : null)),
      new Promise<null>(ok => setTimeout(() => ok(null), 15000)),
    ]).catch(() => null));
  }
  /** Un rifiuto dell'utente nella finestra del visore non è un errore da mostrare. */
  const rifiutato = (e: unknown): boolean => /declin|cancel|abort|denied/i.test(String((e as { code?: string; message?: string } | null)?.code
    || (e as { message?: string } | null)?.message || e));

  /** Tutti i download dell'app sono <a download href="blob:|data:"> + click(): nell'iframe dell'artefatto il browser li ignora,
   *  quindi il click di quei link passa dal visore. Gli altri link (e i download senza blob/data) restano come sono. */
  // I test Node caricano tutti i moduli di su-richiesta in una sandbox senza DOM: lì non si installa nulla.
  if (typeof HTMLAnchorElement !== 'undefined') installaDownload();
  function installaDownload(): void {
  const clickOriginale = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function (this: HTMLAnchorElement): void {
    const nome = this.getAttribute('download'), href = this.href || '';
    if (nome === null || !/^(blob|data):/.test(href) || !claudeRuntime()) { clickOriginale.call(this); return; }
    const dati = fetch(href).then(r => r.blob());
    void (async () => {
      const d = await prendiScaricatore();
      if (!d) { avviso('Qui non si possono scaricare file: apri l’app dal sito per salvarlo.', 6000); return; }
      await d.save({ filename: nome || 'file', data: await dati });
    })().catch(e => { if (!rifiutato(e)) avviso('Download non riuscito: ' + String((e as Error)?.message || e).slice(0, 120), 6000); });
  };
  }

  // ---------------- F2: motore `sample` ----------------
  const KM = 'imc-motore-claude', LIVELLI: LivelloSample[] = ['quick', 'default', 'complex'];
  const NOME: Record<LivelloSample, string> = { quick: 'Veloce', default: 'Standard', complex: 'Avanzato' };
  /** Profilo Claude Pro (scheda dello scouting, «Regole del profilo Pro»): Standard per scrivere e rivedere, Veloce per le risposte brevi,
   *  Avanzato solo a mano; fino a 4 in Manuale. 17/12 (foto dell'utente: 31 domande su 83 in 20 minuti): 2 lavori insieme, quanti la
   *  piattaforma ne fa girare davvero per persona (misura del 14/12, docs/scouting/2026-12-14-pwa-artefatto-claude.md); con 1 metà restava ferma. */
  const AUTO: ScelteMotore = { modo: 'auto', genera: 'default', revisione: 'default', rapide: 'quick', paralleli: 2 };
  /** Contratto 0.2.110: maxPromptBytes 262.144; si tiene un margine per le opzioni e la busta. */
  const MAX_BYTE = 250000;
  const livello = (x: unknown, d: LivelloSample): LivelloSample => LIVELLI.includes(x as LivelloSample) ? x as LivelloSample : d;
  function scelte(): ScelteMotore {
    let j: Partial<ScelteMotore> = {};
    try { j = JSON.parse(localStorage.getItem(KM) || '{}') || {}; } catch (_) { /* scelte illeggibili: predefinite */ }
    if (j.modo !== 'manuale') return { ...AUTO };
    const p = Math.round(Number(j.paralleli));
    return { modo: 'manuale', genera: livello(j.genera, AUTO.genera), revisione: livello(j.revisione, AUTO.revisione), rapide: livello(j.rapide, AUTO.rapide),
      paralleli: p >= 1 && p <= 4 ? p : AUTO.paralleli };
  }
  function salvaScelte(x: Partial<ScelteMotore>): ScelteMotore {
    try { localStorage.setItem(KM, JSON.stringify({ ...scelte(), ...x })); } catch (_) { /* memoria piena */ }
    pompa(); return scelte();
  }
  /** Ruolo del gateway → livello: chi rivede (o un revisore cieco, `evita`) usa il livello della revisione; risposte brevi il veloce. */
  function livelloDi(ruolo: string, o: { evita?: string; livello?: string }, s: ScelteMotore = scelte()): LivelloSample {
    if (LIVELLI.includes(o.livello as LivelloSample)) return o.livello as LivelloSample;   // F2b: chi chiama sceglie (giudici = complex, profilo Pro)
    if (o.evita || ruolo === 'revisiona') return s.revisione;
    return ruolo === 'veloce' || ruolo === 'micro' ? s.rapide : s.genera;
  }

  type Parte = { type?: string; text?: string; image_url?: string | { url?: string } };
  function blobDa(u: string): Blob | null {
    const m = /^data:([^;,]+)?(;base64)?,([\s\S]*)$/.exec(u);
    if (!m) return null;
    try { const b = m[2] ? atob(m[3]) : decodeURIComponent(m[3]), a = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); return new Blob([a], { type: m[1] || 'image/png' }); }
    catch (_) { return null; }
  }
  /** Messaggi del gateway (forma OpenAI) → turni di `sample`: niente ruolo «system», quindi le istruzioni vanno in testa al primo turno;
   *  turni dello stesso ruolo uniti; si chiude sempre con un turno dell'utente; immagini data: → Blob. Pura: la prova il test. */
  function componi(msgs: { role: string; content: unknown }[], comeJson: boolean, schema?: object): { turni: TurnoSample[]; immagini: Blob[]; accorciato: boolean } {
    const sistema: string[] = [], turni: TurnoSample[] = [], immagini: Blob[] = [];
    for (const m of msgs) {
      let t = '';
      if (Array.isArray(m.content)) for (const c of m.content as Parte[]) {
        if (c && c.type === 'image_url') { const u = typeof c.image_url === 'string' ? c.image_url : String(c.image_url && c.image_url.url || ''), b = blobDa(u); if (b) immagini.push(b); }
        else if (c && typeof c.text === 'string') t += (t ? '\n' : '') + c.text;
      } else t = String(m.content == null ? '' : m.content);
      if (m.role === 'system') { if (t) sistema.push(t); continue; }
      const role = m.role === 'assistant' ? 'assistant' : 'user', ult = turni[turni.length - 1];
      if (ult && ult.role === role) ult.content += '\n\n' + t; else turni.push({ role, content: t });
    }
    if (!turni.length || turni[0].role !== 'user') turni.unshift({ role: 'user', content: '' });
    if (sistema.length) turni[0].content = 'ISTRUZIONI:\n' + sistema.join('\n\n') + (turni[0].content ? '\n\n' + turni[0].content : '');
    if (turni[turni.length - 1].role !== 'user') turni.push({ role: 'user', content: 'Continua.' });
    if (comeJson) turni[turni.length - 1].content += '\n\nRispondi solo con JSON valido, senza testo prima o dopo e senza blocchi di codice.'
      + (schema ? ' Forma richiesta (JSON Schema): ' + JSON.stringify(schema) : '');
    // Oltre il tetto del contratto si accorcia il turno più lungo dalla coda (l'inizio, con le istruzioni, resta)
    let accorciato = false;
    const byte = () => new TextEncoder().encode(JSON.stringify(turni)).length;
    for (let n = byte(); n > MAX_BYTE; n = byte()) {
      const lungo = turni.reduce((a, b) => b.content.length > a.content.length ? b : a), via = Math.ceil((n - MAX_BYTE) / 2) + 200;
      if (lungo.content.length <= via + 2000) break;
      lungo.content = lungo.content.slice(0, lungo.content.length - via) + '\n[…testo accorciato per il limite della richiesta]'; accorciato = true;
    }
    return { turni, immagini, accorciato };
  }

  // Lavori in volo: al massimo `paralleli` (il contratto dice ~2 in volo per persona); con rate_limited tutti aspettano 20 s.
  let inVolo = 0, pausaFino = 0;
  const coda: (() => void)[] = [];
  function pompa(): void {
    const lim = scelte().paralleli;
    while (inVolo < lim && coda.length && Date.now() >= pausaFino) { inVolo++; (coda.shift() as () => void)(); }
    if (coda.length && Date.now() < pausaFino) setTimeout(pompa, pausaFino - Date.now() + 50);
  }
  async function conPosto<T>(fn: () => Promise<T>): Promise<T> {
    await new Promise<void>(ok => { coda.push(ok); pompa(); });
    try { return await fn(); } finally { inVolo--; pompa(); }
  }

  let motore: Promise<FnSample | null> | null = null;
  function prendiMotore(): Promise<FnSample | null> {
    const c = claudeRuntime();
    if (!c) return Promise.resolve(null);
    return motore || (motore = c.use('sample').then(f => (typeof f === 'function' ? f as FnSample : null), () => null));
  }
  type ErrSample = { code?: string; reason?: string; message?: string };
  const errore = (msg: string, extra: object = {}) => Object.assign(new Error(msg), extra);
  const stato = { chiamate: 0, errori: 0, ultimo: '', ms: 0 };
  /** Una chiamata col motore: errori del contratto tradotti per il gateway (stato, transitorio, riprovaIl). */
  async function chiama(f: FnSample, turni: TurnoSample[], o: OpzSample): Promise<RispSample> {
    for (let giro = 0; ; giro++) {
      try { return await conPosto(() => f(turni, o)); }
      catch (e) {
        const x = (e || {}) as ErrSample, cod = String(x.code || '');
        stato.errori++;
        if (cod === 'upstream_error' && giro === 0) continue;   // blocco 0: l'unico errore visto, passato al tentativo dopo
        if (cod === 'rate_limited' && x.reason === 'usage_limit') throw errore('Claude: hai raggiunto il limite di utilizzo del tuo piano. Riprova più tardi.', { stato: 429, riprovaIl: Date.now() + 30 * 60e3 });
        if (cod === 'rate_limited') { pausaFino = Date.now() + 20e3; setTimeout(pompa, 20050); throw errore('Claude: troppe richieste ravvicinate, riprovo tra poco.', { stato: 429, transitorio: true, riprovaIl: pausaFino }); }
        if (['not_granted', 'sampling_disabled', 'not_declared', 'capability_disabled'].includes(cod)) throw errore('Claude non è autorizzato in questa pagina: tocca «Consenti» quando il visore lo chiede.', { stato: 403 });
        throw errore('Claude: ' + String(x.message || cod || e).slice(0, 160), { stato: 500, transitorio: cod === 'upstream_error', riprovaIl: Date.now() + 30e3 });
      }
    }
  }
  /** Stessa forma di risposta di AiClaude.invia e dei fornitori del gateway. */
  async function invia(msgs: { role: string; content: unknown }[], ruolo: string, o: { evita?: string; schema?: object; rifatta?: boolean; tronca?: boolean; livello?: string; onText?: (x: { text: string }) => void },
    comeJson: boolean, json: (t: string) => unknown): Promise<{ testo: string; prov: 'claude'; modello: string; uso: { in: number; out: number }; j?: unknown }> {
    const f = await prendiMotore();
    if (!f) throw errore('Claude non è disponibile in questa pagina.', { stato: 403 });
    const { turni, immagini, accorciato } = componi(msgs, comeJson, o.schema);
    if (accorciato && o.tronca === false) throw errore('Testo troppo lungo per una richiesta a Claude.', { stato: 413 });
    const s = scelte(), opz: OpzSample = { modelTier: livelloDi(ruolo, o, s), cache: !o.rifatta, onText: o.onText };   // «Rigenera» non deve riavere la stessa risposta
    if (immagini.length) opz.images = immagini.slice(0, 8);
    const t0 = Date.now();
    let r = await chiama(f, turni, opz), testo = String(r.text || '').trim();
    const pulito = (t: string) => t.replace(/^```(?:json)?\s*|\s*```$/g, '');
    let j: unknown;
    if (comeJson) {
      try { j = json(pulito(testo)); }
      catch (_) {   // un solo nuovo tentativo: si rimanda la risposta chiedendo lo stesso contenuto in JSON valido
        r = await chiama(f, turni.concat([{ role: 'assistant', content: testo.slice(0, 4000) }, { role: 'user', content: 'Il JSON non era valido. Riscrivilo identico ma valido, solo JSON.' }]), { ...opz, cache: false, images: undefined });
        testo = String(r.text || '').trim();
        try { j = json(pulito(testo)); } catch (_) { throw errore('Claude ha risposto con un JSON illeggibile' + (r.truncated ? ' (risposta troncata)' : '') + '.', { stato: 500, transitorio: true, riprovaIl: Date.now() + 2e3 }); }
      }
    }
    if (!testo) throw errore('risposta vuota', { stato: 500, transitorio: true, riprovaIl: Date.now() + 5e3 });
    const liv = livello(r.modelTierApplied, opz.modelTier);
    stato.chiamate++; stato.ms = Date.now() - t0; stato.ultimo = r.modelApplied ? String(r.modelApplied) : 'livello ' + NOME[liv];
    // `sample` non dice i token: stima a ~4 caratteri per token, solo per le statistiche
    const out: { testo: string; prov: 'claude'; modello: string; uso: { in: number; out: number }; j?: unknown } = { testo, prov: 'claude',
      modello: r.modelApplied ? String(r.modelApplied) : 'Claude · ' + NOME[liv],   // 21 (voce 128): il livello col nome del Motore, non «claude-default»
      uso: { in: Math.ceil(JSON.stringify(turni).length / 4), out: Math.ceil(testo.length / 4) } };
    if (comeJson) out.j = j;
    return out;
  }

  /** Riquadro di Altro › Studio e AI dentro l'artefatto, al posto della chiave: modalità in un menu, il resto solo in Manuale (≤ 5 voci). */
  function pannello(): HTMLElement {
    const corpo = h('div'), esito = h('div.tenue.piccolo', { 'aria-live': 'polite' });
    const scegli = (etichetta: string, valori: [string, string][], att: string, salva: (v: string) => void) =>
      riga(etichetta, h('select', { 'aria-label': etichetta, onchange: (e: Event) => { salva((e.target as HTMLSelectElement).value); disegna(); } },
        ...valori.map(([v, t]) => h('option', { value: v, selected: v === att }, t))));
    const livelli: [string, string][] = LIVELLI.map(l => [l, NOME[l]]);
    function disegna(): void {
      const s = scelte();
      corpo.replaceChildren(
        scegli('Modalità', [['auto', 'Automatica'], ['manuale', 'Manuale']], s.modo, v => salvaScelte({ modo: v === 'manuale' ? 'manuale' : 'auto' })),
        ...(s.modo === 'auto' ? [h('div.tenue.piccolo', null, 'Standard per quiz, spiegazioni e revisioni; Veloce per le risposte brevi; 2 lavori insieme.')] : [
          scegli('Quiz e spiegazioni', livelli, s.genera, v => salvaScelte({ genera: livello(v, AUTO.genera) })),
          scegli('Revisione dei quiz', livelli, s.revisione, v => salvaScelte({ revisione: livello(v, AUTO.revisione) })),
          scegli('Risposte brevi', livelli, s.rapide, v => salvaScelte({ rapide: livello(v, AUTO.rapide) })),
          scegli('Lavori in parallelo', ['1', '2', '3', '4'].map(n => [n, n] as [string, string]), String(s.paralleli), v => salvaScelte({ paralleli: Number(v) })),
          // F2b: il voto costa chiamate Avanzate sul piano; si dice a parole quando è acceso
          h('div.tenue.piccolo', null, s.paralleli >= 3 ? 'Con 3 o più lavori, le domande in dubbio passano a 3 giudici (livello Avanzato): con 2 voti su 3 tornano pronte.'
            : 'Da 3 lavori in su, 3 giudici votano le domande in dubbio.')]),
        h('div.tenue.piccolo', null, stato.chiamate ? 'In questa visita: ' + stato.chiamate + (stato.chiamate === 1 ? ' risposta' : ' risposte') + ', ultima con ' + stato.ultimo + ' in ' + (stato.ms / 1000).toFixed(1).replace('.', ',') + ' s.' : 'Nessuna risposta ancora in questa visita.'));
    }
    const prova = async (ev: Event) => {
      const b = ev.currentTarget as HTMLButtonElement; b.disabled = true; esito.textContent = '… prova in corso';
      try { const x = await invia([{ role: 'user', content: 'Rispondi solo: ok' }], 'micro', { rifatta: true }, false, JSON.parse); esito.textContent = x.testo ? 'Claude risponde (' + stato.ultimo + ').' : ''; disegna(); }
      catch (e) { esito.textContent = e instanceof Error ? e.message : String(e); } finally { b.disabled = false; }
    };
    disegna();
    return h('details.chiave-ai.chiave-claude.motore-claude', { open: true }, h('summary', null, 'Motore AI: Claude'),
      h('div.tenue.piccolo', null, 'Dentro Claude l’app usa il tuo piano Claude: niente chiavi e niente costi a parte. Il visore chiede il permesso al primo uso.'),
      corpo, h('div.bottoni', null, h('button.btn.neutro', { onclick: prova, 'aria-label': 'Prova il motore Claude' }, 'Prova')), esito);
  }

  // ---------------- F3 (A3, D2 = a): Nuvola privata ----------------
  // I record dell'app in `data/users/<id>/p0…p63`: lo spazio di chi guarda, privato anche per il proprietario. Un documento per pacco
  // (hash dell'id), non per record: la sync legge 1 pagina (≤ 64 documenti) e riscrive solo i pacchi cambiati; 64 × 250 KB bastano per
  // il dati.json vero (7,7 MB al 14/12). Unione = Stato.unisci (vince l'updatedAt più alto, come la sync di Drive). Si migra una volta
  // `rec/` dell'artefatto di prima (collezione condivisa, un documento per record): si copia, non si cancella.
  type CorpoPacco = { v?: number; r?: Record<string, Rec> };
  type Snap = { id: string; data(): CorpoPacco | undefined };
  type RifDoc = { get(): Promise<{ exists: boolean; data(): CorpoPacco | undefined }>; set(d: object): Promise<void> };
  type Raccolta = { get(): Promise<{ docs: Snap[]; metadata: { fromCache: boolean } }>; doc(id: string): RifDoc };
  type NuvolaDb = { collection(p: string): Raccolta };
  type UtenteClaude = { id(): Promise<string | null>; isOwner(): Promise<boolean> };
  // S1 (20/12, sync dei piani): un record che non entra nel suo pacco va nei documenti «g<hash>-k» (1 o più pezzi ≤ 250 KB).
  // Prima si scartava il più grande: piani e loro lapidi (~50 KB) sparivano dalla nuvola o tornavano dopo l'eliminazione.
  const PACCHI = 64, TETTO = 250000, KR = 'imc-nuvola-rec', CAPIENZA = 100e6;   // CAPIENZA: spazio del db di un artefatto (db_usage, 20/12: «su 100 MB»)
  const nuvola = { stato: 'spenta', ultimo: 0, migrati: 0, messaggio: '' };
  const hash = (id: string, m: number): number => { let x = 0; for (let i = 0; i < id.length; i++) x = (Math.imul(x, m) + id.charCodeAt(i)) >>> 0; return x; };
  const paccoDi = (id: string): string => 'p' + (hash(id, 31) % PACCHI);
  const grandeDi = (id: string): string => 'g' + hash(id, 31).toString(36) + hash(id, 131).toString(36);
  type Pezzo = { id: string; u: number; k: number; n: number; s: string };
  /** Documenti di un record grande: pezzi da ≤ TETTO caratteri. */
  function documentiGrandi(x: Rec): [string, object][] {
    const g = grandeDi(x.id), testo = JSON.stringify(x);
    const pezzi: string[] = []; let i = 0; const passo = TETTO - 1000;
    while (i < testo.length) { let t = testo.slice(i, i + passo); while (JSON.stringify(t).length > TETTO - 400) t = t.slice(0, Math.floor(t.length * 0.8)); pezzi.push(t); i += t.length; }
    return pezzi.map((t, k) => [g + '-' + k, { v: 1, z: { id: x.id, u: x.updatedAt || 0, k, n: pezzi.length, s: t } }]);
  }
  const valido = (r: unknown): r is Rec => !!r && typeof (r as Rec).id === 'string' && typeof (r as Rec).type === 'string';
  const conTempo = <T>(p: Promise<T>, ms: number): Promise<T | null> => Promise.race([p, new Promise<null>(ok => setTimeout(() => ok(null), ms))]).catch(() => null);
  let spazio: Promise<{ db: NuvolaDb; coll: string; utente: UtenteClaude } | null> | null = null;
  function prendiSpazio(): Promise<{ db: NuvolaDb; coll: string; utente: UtenteClaude } | null> {
    const c = claudeRuntime();
    if (!c) return Promise.resolve(null);
    return spazio || (spazio = (async () => {
      const [db, utente] = await Promise.all([conTempo(c.use('db') as Promise<NuvolaDb | null>, 20e3), conTempo(c.use('user') as Promise<UtenteClaude | null>, 20e3)]);
      const id = db && utente ? await conTempo(utente.id(), 20e3) : null;
      return db && utente && id ? { db, coll: 'data/users/' + id, utente } : null;
    })());
  }
  /** Una scrittura con al più un nuovo tentativo: budget di chiamate (4 s) o guasto passeggero (1–2 s). */
  async function scrivi(ref: RifDoc, corpo: object): Promise<void> {
    try { await ref.set(corpo); }
    catch (e) { const c = String((e as { code?: string })?.code || ''); if (c !== 'resource_exhausted' && c !== 'unavailable') throw e;
      await new Promise(ok => setTimeout(ok, c === 'unavailable' ? 1000 + Math.random() * 1000 : 4000)); await ref.set(corpo); }
  }
  let inCorso = false, ancora = false, timer = 0;
  const segna = (s: string, m = ''): void => { nuvola.stato = s; nuvola.messaggio = m; if (typeof Drive !== 'undefined') Drive.cambia(s === 'ok' ? 'ok' : s === 'incorso' ? 'incorso' : s === 'errore' ? 'errore' : 'attesa', m); };
  async function sincronizza(): Promise<void> {
    if (inCorso) { ancora = true; return; }
    inCorso = true;
    try {
      const sp = await prendiSpazio();
      if (!sp) { segna('assente', 'Copia nella tua area di Claude non disponibile qui: i dati restano su questo dispositivo.'); return; }
      segna('incorso');
      const r = sp.db.collection(sp.coll), snap = await r.get(), remoti = new Map<string, Record<string, Rec>>(), agg = new Map<string, Rec>();
      const grandi = new Map<string, string[]>(), pezzi = new Map<string, Pezzo[]>();   // S1: id → documenti g che lo contengono
      const prendi = (x: Rec) => { const y = agg.get(x.id); if (!y || (x.updatedAt || 0) > (y.updatedAt || 0)) agg.set(x.id, x); };
      for (const d of snap.docs) {
        const c = d.data(), o = c?.r, z = (c as { z?: Pezzo } | undefined)?.z;
        if (z && typeof z.id === 'string') { pezzi.set(z.id, (pezzi.get(z.id) || []).concat(z)); grandi.set(z.id, (grandi.get(z.id) || []).concat(d.id)); }
        else if (o && typeof o === 'object') { remoti.set(d.id, o); for (const k in o) if (valido(o[k])) prendi(o[k]); }
      }
      for (const l of pezzi.values()) {   // un record a pezzi vale solo se ci sono tutti i pezzi della stessa versione
        const u = Math.max(...l.map(x => x.u)), v = l.filter(x => x.u === u).sort((a, b) => a.k - b.k);
        if (v.length && v.length === v[0].n && v.every((x, i) => x.k === i)) try { const x = JSON.parse(v.map(y => y.s).join('')); if (valido(x)) prendi(x); } catch (_) { /* pezzi rovinati: resta la copia di prima */ }
      }
      const esterni = Array.from(agg.values());
      let daRec = 0;
      const migrata = (() => { try { return !!localStorage.getItem(KR); } catch (_) { return true; } })();
      if (!migrata && await sp.utente.isOwner()) {   // migrazione da `rec/` (una volta per dispositivo; solo il proprietario l'aveva scritta)
        const q = await sp.db.collection('rec').get().catch(() => null);
        if (q && !q.metadata.fromCache) { const v = q.docs.map(d => d.data() as unknown).filter(valido); esterni.push(...v); daRec = v.length + 1; }   // +1: letta anche se vuota
      }
      const v = esterni.map(x => JSON.parse(JSON.stringify(x)) as Rec);   // 🟡 2 del ponte: alla prima lettura e alla migrazione i 4 numeri, se cambia qualcosa
      if (v.length) if (daRec || !nuvola.ultimo) await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined').then(() => Riepilogo.unisci(v, 'Dalla copia di Claude'), () => Stato.unisci(v)); else Stato.unisci(v);
      if (snap.metadata.fromCache) { segna('attesa', 'Copia di Claude non confermata: riprovo alla prossima modifica.'); return; }
      const miei = Stato.esporta(), locali = new Map(miei.map(x => [x.id, x])), sporchi = new Set<string>();
      for (const x of miei) { const y = agg.get(x.id); if (!y || (x.updatedAt || 0) > (y.updatedAt || 0) || (x.type === 'statq' && JSON.stringify(x) !== JSON.stringify(y))) sporchi.add(paccoDi(x.id)); }
      const vuoto = { v: 1 };
      for (const p of sporchi) {
        const ref = r.doc(p), fresco = await ref.get().catch(() => null), base: Record<string, Rec> = { ...((fresco && fresco.exists && fresco.data()?.r) || remoti.get(p) || {}) };
        for (const k in base) if (!locali.has(k) && base[k].deleted) delete base[k];   // lapide già ripulita qui
        for (const x of miei) if (paccoDi(x.id) === p) base[x.id] = x;
        const fuori: Rec[] = [];
        let testo = JSON.stringify({ v: 1, r: base });
        while (testo.length > TETTO) {   // S1: pacco pieno → il record più grande nel suo documento (mai scartato)
          const k = Object.keys(base).reduce((a, b) => JSON.stringify(base[b]).length > JSON.stringify(base[a]).length ? b : a);
          fuori.push(base[k]); delete base[k]; testo = JSON.stringify({ v: 1, r: base });
        }
        for (const x of fuori) {
          const y = agg.get(x.id), docs = documentiGrandi(x), nomi = new Set(docs.map(d => d[0]));
          if (y && (y.updatedAt || 0) === (x.updatedAt || 0) && JSON.stringify(y) === JSON.stringify(x) && (grandi.get(x.id) || []).every(n => nomi.has(n))) continue;   // già lì, uguale
          for (const [n, c] of docs) await scrivi(r.doc(n), c);
          for (const n of grandi.get(x.id) || []) if (!nomi.has(n)) await scrivi(r.doc(n), vuoto);   // pezzi in più della versione di prima
        }
        await scrivi(ref, JSON.parse(testo));
        for (const k in base) for (const n of grandi.get(k) || []) await scrivi(r.doc(n), vuoto);   // ora sta nel pacco (es. lapide più piccola): il documento grande si svuota
      }
      if (daRec) { nuvola.migrati = daRec - 1; try { localStorage.setItem(KR, '1'); } catch (_) { /* si ricopierà: Stato.unisci non duplica */ } }
      nuvola.ultimo = Date.now(); Drive.stato.ultimoSync = nuvola.ultimo;
      segna('ok');
    } catch (e) {
      const c = String((e as { code?: string })?.code || '');
      segna('errore', c === 'quota_exceeded' ? 'Spazio di Claude pieno: i dati restano su questo dispositivo.' : 'Copia di Claude non aggiornata: ' + String((e as Error)?.message || e).slice(0, 120));
    } finally { inCorso = false; Drive.finePrima?.(); if (ancora) { ancora = false; programma(); } }   // C2
  }
  /** Dopo una modifica: 3 s per raggruppare, come la sync di Drive. */
  function programma(): void { clearTimeout(timer); timer = setTimeout(() => { void sincronizza(); }, 3000) as unknown as number; }

  // ---------------- F3 (A4): Drive in sola lettura dal connettore di Claude ----------------
  // Nell'iframe di claude.ai Google Identity è bloccato: le letture di Drive (elenchi, metadati, contenuto, export) passano dal connettore
  // «Google Drive» di chi guarda. Unico aggancio: Drive.firma (06-drive.ts), da cui passano api() e le letture dirette. Scrivere no.
  /** Risposta di un tool del connettore (contratto: `payload`, oppure `content` con testo o risorse incorporate). */
  type RispMcp = { payload?: unknown; content?: unknown[] };
  type FileDrive = { id: string; title?: string; name?: string; mimeType?: string; modifiedTime?: string; fileSize?: string; size?: string; viewUrl?: string; webViewLink?: string; parentId?: string; parents?: string[] };
  type Mcp = { callTool(server: string, tool: string, input: object): Promise<RispMcp> };
  let mcp: Promise<Mcp | null> | null = null;
  const prendiMcp = (): Promise<Mcp | null> => { const c = claudeRuntime(); return !c ? Promise.resolve(null) : mcp || (mcp = conTempo(c.use('mcp') as Promise<Mcp | null>, 20e3)); };
  const SPIEGA: Record<string, string> = { server_not_connected: 'Google Drive non è collegato a Claude: collegalo dai connettori di Claude e riprova',
    needs_reauth: 'Ricollega Google Drive dai connettori di Claude e riprova', not_granted: 'Accesso a Google Drive non concesso a questa pagina', rate_limited: 'Troppe richieste a Drive: riprova tra un minuto' };
  async function strumento(nome: string, input: object): Promise<RispMcp> {
    const m = await prendiMcp();
    if (!m) throw errore('Il connettore Google Drive non è disponibile in questa pagina', { codice: 'assente' });
    try { return await m.callTool('Google Drive', nome, input); }
    catch (e) { const c = String((e as { code?: string })?.code || ''), t = String((e as Error)?.message || c || e);   // P-13.1 (SCOUT 13): niente errore tecnico in inglese
      throw errore(SPIEGA[c] || (/no reply|request failed/i.test(t) ? 'Claude non ha risposto: riprovo tra 10 minuti' : 'Drive ha rifiutato la richiesta: ' + t.slice(0, 160)), { codice: c }); }
  }
  /** Risposta del connettore → oggetto: `payload` se c'è, altrimenti il primo testo JSON. */
  function oggetto<T>(r: RispMcp): Partial<T> {
    if (r && r.payload && typeof r.payload === 'object') return r.payload as Partial<T>;
    for (const c of (r && r.content) || []) { const x = c as { type?: string; text?: string }; if (x && x.type === 'text' && x.text) { try { return JSON.parse(x.text); } catch (_) { /* testo libero */ } } }
    return {};
  }
  /** base64 → Blob (un ciclo semplice: Uint8Array.from su 10 MB di caratteri è molto più lento). */
  const daB64 = (x: string, tipo: string): Blob => { const s = atob(x.replace(/\s/g, '')), u = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i); return new Blob([u], { type: tipo }); };
  /** Contenuto scaricato. 15/12 (sonda f2f50cd9, voce 111): nel visore di claude.ai arriva come base64 in `payload.content`
   *  (= structuredContent) con `content` vuoto o col solo testo JSON; la risorsa incorporata `blob`/`text` è la forma vista da
   *  Claude Code (14/12), che lì mette in `payload.content` il segnaposto «(file sent separately)»: resta come seconda via. */
  function contenuto(r: RispMcp, tipo: string): Blob {
    const p = (r && r.payload || {}) as { content?: unknown; mimeType?: string };
    for (const c of (r && r.content) || []) {
      const x = (c as { resource?: { blob?: unknown; text?: unknown; mimeType?: string } }).resource;
      if (x && typeof x.blob === 'string') return daB64(x.blob, x.mimeType || tipo);
      if (x && typeof x.text === 'string') return new Blob([x.text], { type: x.mimeType || tipo });
    }
    if (typeof p.content === 'string' && p.content[0] !== '(') return daB64(p.content, p.mimeType || tipo);
    throw errore('Drive non ha restituito il contenuto del file', { codice: 'vuoto' });
  }
  /** Sintassi di ricerca di Drive v3 → quella del connettore (vista nel suo schema: title, parentId). */
  const traduci = (q: string): string => q.replace(/\bname\s+contains\b/g, 'title contains').replace(/\bname\s*(!?=)\s*/g, 'title $1 ')
    .replace(/'([^'\\]*(?:\\.[^'\\]*)*)'\s+in\s+parents/g, "parentId = '$1'");
  const daFile = (f: Partial<FileDrive>) => ({ id: f.id, name: f.title ?? f.name ?? '', mimeType: f.mimeType || '', modifiedTime: f.modifiedTime || '', size: f.fileSize ?? f.size,
    webViewLink: f.viewUrl || f.webViewLink || 'https://drive.google.com/file/d/' + f.id + '/view', parents: f.parentId ? [f.parentId] : f.parents });
  const json = (x: unknown): Response => new Response(JSON.stringify(x), { headers: { 'content-type': 'application/json' } });
  /** Una richiesta a www.googleapis.com/drive/v3 resa dal connettore, con la stessa Response che darebbe Google. */
  async function drive(indirizzo: string | URL, opz: RequestInit = {}): Promise<Response> {
    const u = new URL(String(indirizzo)), q = Object.fromEntries(u.searchParams), metodo = (opz.method || 'GET').toUpperCase();
    const m = /^\/drive\/v3\/files(?:\/([^/]+))?(\/export)?$/.exec(u.pathname);
    if (u.hostname !== 'www.googleapis.com' || !m || metodo !== 'GET') throw errore('In Claude Google Drive è in sola lettura: per salvare su Drive usa l’app dal sito.', { codice: 'sola_lettura' });
    const id = m[1] && decodeURIComponent(m[1]);
    if (!id) {
      const voluti = Math.min(Number(q.pageSize) || 100, 1000), out: ReturnType<typeof daFile>[] = [];
      let token = q.pageToken || '', giri = 0;
      do {
        const r = oggetto<{ files: FileDrive[]; nextPageToken: string }>(await strumento('search_files', { query: traduci(q.q || 'trashed = false'), pageSize: Math.min(voluti - out.length, 100), excludeContentSnippets: true,
          ...(/modifiedTime/.test(q.orderBy || '') ? { orderBy: 'modifiedTime desc' } : {}), ...(token ? { pageToken: token } : {}) }));
        out.push(...(r.files || []).map(daFile)); token = r.nextPageToken || '';
      } while (token && out.length < voluti && ++giri < 10);
      if (/^name/.test(q.orderBy || '')) out.sort((a, b) => a.name.localeCompare(b.name, 'it', { numeric: true }));
      return json({ files: out, nextPageToken: token && out.length >= voluti ? token : undefined });
    }
    if (m[2] || q.alt === 'media') return new Response(contenuto(await strumento('download_file_content', { fileId: id, ...(m[2] ? { exportMimeType: q.mimeType || 'text/plain' } : {}) }), q.mimeType || 'application/octet-stream'));
    return json(daFile(oggetto<FileDrive>(await strumento('get_file_metadata', { fileId: id, excludeContentSnippets: true }))));
  }
  /** «Collega Google Drive» dentro Claude: una ricerca di prova, che fa chiedere al visore il permesso del connettore. */
  async function provaDrive(): Promise<void> {
    try { await strumento('search_files', { query: 'trashed = false', pageSize: 1, excludeContentSnippets: true }); avviso('Google Drive collegato tramite Claude.'); }
    catch (e) { avviso(String((e as Error).message) + '.', 8000); }
  }
  /** Voce 98: corpo della scheda «Google Drive» di Altro dentro Claude (la PWA ha il suo in 08-viste.ts: accesso Google e sync). */
  function schedaDrive(box: HTMLElement): void {
    box.replaceChildren(
      h('div.tenue.piccolo', null, 'I dati si copiano nella tua area privata di Claude: li vedi solo tu, anche da un altro dispositivo con lo stesso account Claude.'),
      h('div.tenue.piccolo', null, 'Google Drive passa dal connettore di Claude, file fino a 10 MB. I dati della PWA arrivano da lì (la PWA li salva al massimo ogni 10 minuti) e ciò che fai qui torna alla PWA nella stessa cartella. Backup giornaliero, PDF e audio su Drive solo dall\'app installata.'),
      h('div.tenue.piccolo.ponte-esito', null, typeof Ponte !== 'undefined' ? Ponte.esito() : ''),
      h('div.bottoni', null,
        h('button.btn', { type: 'button', onclick: () => void sincronizza() }, 'Copia ora'),
        h('button.btn.neutro', { type: 'button', onclick: () => void provaDrive() }, 'Prova Drive')),
      h('div.bottoni', null, h('button.btn.neutro', { type: 'button', onclick: () => void caricaFontiDrive().then(() => Ponte.daPwa(true)) }, 'Sincronizza con la PWA')));
  }
  // all'avvio dentro Claude: prima unione con la Nuvola (i test Node caricano il modulo senza runtime: lì non parte)
  // ponte parte 1: poi i dati scritti dalla PWA su Drive (Ponte, in fonti-drive.js)
  if (typeof Stato !== 'undefined' && claudeRuntime()) setTimeout(() => { void sincronizza().then(caricaFontiDrive).then(() => Ponte.daPwa(false)).catch(() => 0); }, 1500);

  return { prendiScaricatore, invia, pannello, scelte, salvaScelte, livelloDi, componi, sincronizza, programma, drive, strumento, provaDrive, schedaDrive, paccoDi, nuvola, capienza: CAPIENZA };
})();
