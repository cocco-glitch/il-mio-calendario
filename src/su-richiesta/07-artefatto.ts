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
  // 26/12: niente memoria nostra sulle capacità: `use` la tiene già il visore, e richiederla è gratis e senza consensi. Può rispondere dopo più di 60 s: l'attesa scaduta
  // qui restava «assente» fino alla riapertura, ora vale per quella volta e il tentativo dopo riaspetta la stessa risposta. Test: guasto_una_volta.py
  function prendiScaricatore(): Promise<ScaricatoreClaude | null> {
    const c = claudeRuntime();
    if (!c) return Promise.resolve(null);
    return conTempo(c.use('downloads').then(d => (d && typeof (d as ScaricatoreClaude).save === 'function' ? d as ScaricatoreClaude : null)), 15e3);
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

  function prendiMotore(): Promise<FnSample | null> {
    const c = claudeRuntime();
    if (!c) return Promise.resolve(null);
    return c.use('sample').then(f => (typeof f === 'function' ? f as FnSample : null), () => null);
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
        if (cod === 'rate_limited' && x.reason === 'usage_limit') throw errore('Hai raggiunto il limite di utilizzo del tuo piano di Claude. Riprova più tardi.', { stato: 429, riprovaIl: Date.now() + 30 * 60e3 });
        if (cod === 'rate_limited') { pausaFino = Date.now() + 20e3; setTimeout(pompa, 20050); throw errore('Troppe richieste ravvicinate a Claude: riprovo tra poco.', { stato: 429, transitorio: true, riprovaIl: pausaFino }); }
        if (['not_granted', 'sampling_disabled', 'not_declared', 'capability_disabled'].includes(cod)) throw errore('Questa pagina non ha il permesso di usare Claude: tocca «Consenti» quando il visore lo chiede.', { stato: 403 });
        throw errore('Claude ha dato un errore: ' + String(x.message || cod || e).slice(0, 160), { stato: 500, transitorio: cod === 'upstream_error', riprovaIl: Date.now() + 30e3 });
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
    stato.chiamate++; stato.ms = Date.now() - t0; stato.ultimo = r.modelApplied ? String(r.modelApplied) : 'livello ' + LIVELLI_CLAUDE[liv];
    // `sample` non dice i token: stima a ~4 caratteri per token, solo per le statistiche
    const out: { testo: string; prov: 'claude'; modello: string; uso: { in: number; out: number }; j?: unknown } = { testo, prov: 'claude',
      modello: r.modelApplied ? String(r.modelApplied) : 'Claude · ' + LIVELLI_CLAUDE[liv],   // 21 (voce 128): il livello col nome del Motore, non «claude-default»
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
    const livelli: [string, string][] = LIVELLI.map(l => [l, LIVELLI_CLAUDE[l]]);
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
  // (hash dell'id), non per record. Unione = Stato.unisci (vince l'updatedAt più alto, come la sync di Drive). Si migra una volta
  // `rec/` dell'artefatto di prima (collezione condivisa, un documento per record): si copia, non si cancella.
  // 22/12 (utente: «lagga tanto, audio a scatti»): prima ogni salvataggio rileggeva e univa tutta la nuvola (12 MB, ~1 s di blocchi a CPU 4×).
  // Ora «indice» tiene un timbro per documento, casuale, scritto DOPO i pacchi (update: unisce campo per campo, due dispositivi non si cancellano i
  // timbri): dopo un salvataggio si leggono l'indice, i documenti col timbro cambiato e i pacchi da riscrivere. Tutta la nuvola solo
  // all'apertura, con «Copia ora» e tornando in primo piano dopo 30 minuti: così arriva anche ciò che scrive una scheda rimasta aperta con
  // la versione vecchia, che i timbri non li mette. Test: artefatto_nuvola.mjs, nuvola_leggera.py.
  // C-16 (22/12): un timbro per documento E dispositivo. Con uno solo, due dispositivi insieme sullo stesso pacco: chi veniva coperto poteva
  // ritrovare nell'indice il proprio timbro, credere che non fosse cambiato niente e non rimandare più il suo record.
  type Timbro = Record<string, string>; type Timbri = Record<string, Timbro | string>;   // stringa: indice scritto dalla versione di prima
  type Pezzo = { id: string; u: number; k: number; n: number; s: string };
  type CorpoPacco = { v?: number; g?: string; r?: Record<string, Rec>; z?: Pezzo; s?: Timbri };
  type Snap = { id: string; data(): CorpoPacco | undefined };
  type RifDoc = { get(): Promise<{ exists: boolean; data(): CorpoPacco | undefined; metadata?: { fromCache: boolean } }>; set(d: object): Promise<void>; update(d: object): Promise<void> };
  type Raccolta = { get(): Promise<{ docs: Snap[]; metadata: { fromCache: boolean } }>; doc(id: string): RifDoc };
  type NuvolaDb = { collection(p: string): Raccolta };
  type UtenteClaude = { id(): Promise<string | null>; isOwner(): Promise<boolean> };
  // S1 (20/12, sync dei piani): un record che non entra nel suo pacco va nei documenti «g<hash>-k» (1 o più pezzi ≤ 250 KB).
  // Prima si scartava il più grande: piani e loro lapidi (~50 KB) sparivano dalla nuvola o tornavano dopo l'eliminazione.
  const PACCHI = 64, TETTO = 250000, KR = 'imc-nuvola-rec', CAPIENZA = 100e6, INDICE = 'indice', KS = 'imc-nuvola-segna', VECCHIA = 1800e3, ATTESA_VOCE = 300e3;   // CAPIENZA: spazio del db di un artefatto (db_usage, 20/12: «su 100 MB»)
  const nuvola = { stato: 'spenta', ultimo: 0, migrati: 0, messaggio: '' };
  const hash = (id: string, m: number): number => { let x = 0; for (let i = 0; i < id.length; i++) x = (Math.imul(x, m) + id.charCodeAt(i)) >>> 0; return x; };
  const paccoDi = (id: string): string => 'p' + (hash(id, 31) % PACCHI);
  const grandeDi = (id: string): string => 'g' + hash(id, 31).toString(36) + hash(id, 131).toString(36);
  /** Documenti di un record grande (`testo` = il suo JSON): pezzi da ≤ TETTO caratteri. */
  function documentiGrandi(id: string, u: number, testo: string): [string, object][] {
    const pezzi: string[] = []; let i = 0; const passo = TETTO - 1000;
    while (i < testo.length) { let t = testo.slice(i, i + passo); while (JSON.stringify(t).length > TETTO - 400) t = t.slice(0, Math.floor(t.length * 0.8)); pezzi.push(t); i += t.length; }
    return pezzi.map((t, k) => [grandeDi(id) + '-' + k, { v: 1, z: { id, u, k, n: pezzi.length, s: t } }]);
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
      if (!db || !utente || !id) { spazio = null; return null; }   // in ritardo: alla prossima sync si riaspetta
      return { db, coll: 'data/users/' + id, utente };
    })());
  }
  const codice = (e: unknown) => String((e as { code?: string })?.code || '');
  /** Una scrittura con al più un nuovo tentativo: budget di chiamate (4 s) o guasto passeggero (1–2 s). */
  async function scrivi(f: () => Promise<void>): Promise<void> {
    try { await f(); }
    catch (e) { const c = codice(e); if (c !== 'resource_exhausted' && c !== 'unavailable') throw e;
      await new Promise(ok => setTimeout(ok, c === 'unavailable' ? 1000 + Math.random() * 1000 : 4000)); await f(); }
  }
  let inCorso = false, ancora = false, timer = 0, dal = 0, fetta = 0;
  /** Lascia respirare la pagina: al più ~12 ms di lavoro di fila. */
  const respira = async (): Promise<void> => { if (Date.now() - fetta > 12) { await new Promise(ok => setTimeout(ok)); fetta = Date.now(); } };
  const segna = (s: string, m = ''): void => { nuvola.stato = s; nuvola.messaggio = m; if (typeof Drive !== 'undefined') Drive.cambia(s === 'ok' ? 'ok' : s === 'incorso' ? 'incorso' : s === 'errore' ? 'errore' : 'attesa', m); };

  /** Cosa c'è nella nuvola, per quanto ne sappiamo: versione di ogni record (`g`: sta nei documenti grandi; `y`: copia, solo per statq, che si
   *  sommano senza cambiare data; `r`: record locale già trovato uguale), timbri letti, record di ogni documento grande, ultima lettura intera. */
  type Noto = { u: number; g?: boolean; y?: Rec; r?: Rec };
  let noti = new Map<string, Noto>(), timbri: Timbri = {}, dove = new Map<string, string>(), intera = 0, gen = '', daSegnare: Record<string, Timbro> = {}, io = 0;
  /** Il documento è stato scritto da qualcuno dopo l'ultima lettura di qui (vale anche per i timbri-stringa di prima: lettera per lettera). */
  const cambiato = (a: Timbro | string, b?: Timbro | string) => Object.keys(a).some(k => (a as Timbro)[k] !== (b as Timbro)?.[k]);
  const caso = () => Math.random().toString(36).slice(2), mio = (): Timbro => ({ [io ||= hash(Privacy.idDispositivo(), 31)]: caso() });   // timbro: solo «diverso da prima», nessun orologio
  /** Prima di scrivere un documento il suo nome resta segnato qui: se l'app si chiude prima dell'indice, il timbro si mette alla sync dopo. */
  function timbra(n: string): void { timbri[n] = { ...timbri[n] as Timbro, ...daSegnare[n] = mio() }; try { localStorage.setItem(KS, Object.keys(daSegnare).join()); } catch (_) { /* privata */ } }
  const data = (x: Rec) => x.updatedAt || 0;
  const pezziDi = (id: string) => [...dove].filter(x => x[1] === id).map(x => x[0]);
  const nota = (x: Rec, g: boolean, r?: Rec) => { noti.set(x.id, { u: data(x), g, y: x.type === 'statq' ? x : undefined, r }); };
  /** Qui c'è qualcosa che la nuvola non ha. */
  function sporco(x: Rec): boolean {
    const n = noti.get(x.id); if (!n || data(x) > n.u) return true;
    if (!n.y || n.r === x) return false;
    if (JSON.stringify(x) !== JSON.stringify(n.y)) return true;
    n.r = x; return false;
  }
  /** Unisce ai dati di qui i record di alcuni documenti; in silenzio, tranne la prima volta (`dillo`: i 4 numeri, 🟡 2 del ponte). */
  async function assorbi(docs: Snap[], dillo = false, altri: Rec[] = []): Promise<void> {
    const agg = new Map<string, [Rec, boolean]>(), pezzi = new Map<string, Pezzo[]>(), nuovi: Rec[] = []; let uguali = 0;
    const prendi = (x: Rec, g = false) => { const y = agg.get(x.id); if (!y || data(x) > data(y[0])) agg.set(x.id, [x, g]); };
    for (const d of docs) {
      const c = d.data(), z = c?.z;
      if (noti.size) for (const [k, n] of noti) if (n.g ? !z && dove.get(d.id) === k : paccoDi(k) === d.id) noti.delete(k);   // vale ciò che c'è ora nella nuvola, anche se un altro l'ha riportato indietro
      dove.delete(d.id);
      if (z && typeof z.id === 'string') { pezzi.set(z.id, (pezzi.get(z.id) || []).concat(z)); dove.set(d.id, z.id); }
      else if (c?.r && typeof c.r === 'object') for (const k in c.r) if (valido(c.r[k])) prendi(c.r[k]);
      await respira();
    }
    for (const l of pezzi.values()) {   // un record a pezzi vale solo se ci sono tutti i pezzi della stessa versione
      noti.set(l[0].id, { u: -1, g: true });   // C-16: pezzi che non tornano (due dispositivi insieme): chi ha il record li rilegge tutti e lo riscrive
      const u = Math.max(...l.map(x => x.u)), v = l.filter(x => x.u === u).sort((a, b) => a.k - b.k);
      if (v.length === v[0].n && v.every((x, i) => x.k === i)) try { const x = JSON.parse(v.map(y => y.s).join('')); if (valido(x)) prendi(x, true); } catch (_) { /* pezzi rovinati: resta la copia di prima */ }
      await respira();
    }
    for (const [x, g] of agg.values()) {
      const n = noti.get(x.id); if (!n || data(x) >= n.u) nota(x, g, n?.r);
      const m = Stato.rec.get(x.id) as Rec | undefined;
      if (m && data(m) === data(x) && (x.type !== 'statq' || JSON.stringify(m) === JSON.stringify(x))) uguali++; else nuovi.push(JSON.parse(JSON.stringify(x)));
      await respira();
    }
    nuovi.push(...altri); if (!nuovi.length) return;
    if (dillo) await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined').then(() => Riepilogo.unisci(nuovi, 'Dalla copia di Claude', uguali), () => Stato.unisci(nuovi, 'unisci', true)); else Stato.unisci(nuovi, 'unisci', true);
  }
  const leggi = async (r: Raccolta, nomi: string[]): Promise<Snap[]> => {
    const out: Snap[] = [];
    for (let i = 0; i < nomi.length; i += 6) out.push(...await Promise.all(nomi.slice(i, i + 6).map(async id => { const d = await r.doc(id).get(); if (d.metadata?.fromCache) throw { code: 'cache' }; return { id, data: () => d.data() }; })));
    return out;
  };
  /** Riscrive un pacco: prima unisce ciò che c'è ora (un altro dispositivo può averlo cambiato), poi mette i record di qui. */
  async function riscrivi(r: Raccolta, p: string, ids: string[]): Promise<void> {
    const metti = async (n: string, c: object) => { timbra(n); await scrivi(() => r.doc(n).set(c)); };
    const svuota = async (n: string) => { await metti(n, { v: 1 }); dove.delete(n); };
    const grandi = ids.filter(id => noti.get(id)?.g && sporco(Stato.rec.get(id) as Rec)).flatMap(pezziDi);
    const docs = await leggi(r, [p, ...grandi]); await assorbi(docs);
    const base = new Map<string, [string, number, Rec?]>(), c = docs[0].data()?.r || {}; let peso = 14;
    const via = (k: string) => { const x = base.get(k); if (x) { peso -= x[0].length + JSON.stringify(k).length + 2; base.delete(k); } };
    for (const k of new Set(Object.keys(c).concat(ids))) {
      const m = Stato.rec.get(k) as Rec | undefined, x = !m ? c[k]?.deleted ? null : c[k] : data(m) < data(c[k] || m) ? c[k] : intero(m);   // C-18: più nuovo e non leggibile da questa versione dell'app, resta com'è
        // null: lapide già ripulita qui
      if (!x || noti.get(k)?.g && !sporco(x)) continue;   // sta già, uguale, nei suoi documenti grandi
      const t = JSON.stringify(x); base.set(k, [t, data(x), x]); peso += t.length + JSON.stringify(k).length + 2; await respira();
    }
    while (peso > TETTO) {   // S1: pacco pieno → il record più grande nel suo documento (mai scartato)
      const k = [...base.keys()].reduce((a, b) => base.get(b)![0].length > base.get(a)![0].length ? b : a), [t, u, x] = base.get(k)!, nuovi = documentiGrandi(k, u, t);
      for (const [n, d] of nuovi) { await metti(n, d); dove.set(n, k); }
      for (const n of pezziDi(k)) if (!nuovi.some(d => d[0] === n)) await svuota(n);   // pezzi in più della versione di prima
      nota(JSON.parse(t), true, x); via(k);
    }
    const testo = '{"v":1,"r":{' + [...base].map(([k, x]) => JSON.stringify(k) + ':' + x[0]).join() + '}}', corpo = JSON.parse(testo) as CorpoPacco; await respira();
    await metti(p, corpo);
    for (const [k, [, , x]] of base) { nota(corpo.r![k], false, x); for (const n of pezziDi(k)) await svuota(n); }   // ora sta nel pacco (es. lapide più piccola): il documento grande si svuota
  }
  /** `tutto`: rilegge l'intera nuvola; se no solo ciò che l'indice dice cambiato. */
  async function sincronizza(tutto = false): Promise<void> {
    if (inCorso) { ancora = true; return; }
    inCorso = true; clearTimeout(timer); timer = dal = 0; fetta = Date.now();
    try {
      const sp = await prendiSpazio();
      if (!sp) { segna('assente', 'La tua area di Claude non è disponibile qui: i dati restano su questo dispositivo.'); return; }
      segna('incorso');
      const r = sp.db.collection(sp.coll); let daRec = 0;
      try { for (const n of (localStorage.getItem(KS) || '').split(',')) if (n && !daSegnare[n]) daSegnare[n] = mio(); } catch (_) { /* privata */ }
      const ind = tutto || !intera ? null : (await leggi(r, [INDICE]))[0], x = ind?.data();
      if (!ind || (x?.g || '') !== gen || gen && typeof x?.s !== 'object') {   // indice nuovo, sparito o rovinato: si rilegge tutto, mai saltare un pacco
        const snap = await r.get(), y = snap.docs.find(d => d.id === INDICE)?.data(), altri: Rec[] = [];
        const migrata = (() => { try { return !!localStorage.getItem(KR); } catch (_) { return true; } })();
        if (!migrata && await sp.utente.isOwner()) {   // migrazione da `rec/` (una volta per dispositivo; solo il proprietario l'aveva scritta)
          const q = await sp.db.collection('rec').get().catch(() => null);
          if (q && !q.metadata.fromCache) { altri.push(...q.docs.map(d => JSON.parse(JSON.stringify(d.data() ?? null)) as unknown).filter(valido)); daRec = altri.length + 1; }   // +1: letta anche se vuota
        }
        noti = new Map(); dove = new Map(); fetta = Date.now();
        await assorbi(snap.docs, !!daRec || !nuvola.ultimo, altri);
        if (snap.metadata.fromCache) { intera = 0; throw { code: 'cache' }; }
        gen = y?.g && typeof y.s === 'object' ? y.g : ''; timbri = gen ? { ...y!.s } : {}; if (JSON.stringify(timbri).length > 1e5) { gen = ''; timbri = {}; }   // troppi dispositivi passati di qui: l'indice riparte da capo
         intera = Date.now();
      } else {
        const s = x?.s || {}, nomi = Object.keys(s).filter(n => cambiato(s[n], timbri[n]));
        await assorbi(await leggi(r, nomi)); for (const n of nomi) timbri[n] = s[n];
      }
      const per = new Map<string, string[]>(), sporchi = new Set<string>();
      for (const x of Stato.esporta()) { const p = paccoDi(x.id), l = per.get(p); if (l) l.push(x.id); else per.set(p, [x.id]); if (sporco(x)) sporchi.add(p); await respira(); }
      try { for (const p of sporchi) await riscrivi(r, p, per.get(p)!); }
      finally {   // i pacchi scritti si dicono agli altri dispositivi anche se uno dopo non è passato
        // C-16: chi crea l'indice tiene «?», così la sync dopo rilegge tutto: un altro può averlo creato insieme a lui, e i suoi timbri coperti
        if (Object.keys(daSegnare).length) { const s = daSegnare; await scrivi(() => gen ? r.doc(INDICE).update({ s }) : r.doc(INDICE).set({ v: 1, g: caso(), s: { ...timbri, ...s } })); gen ||= '?'; daSegnare = {}; try { localStorage.removeItem(KS); } catch (_) { /* privata */ } }
      }
      if (daRec) { nuvola.migrati = daRec - 1; try { localStorage.setItem(KR, '1'); } catch (_) { /* si ricopierà: Stato.unisci non duplica */ } }
      nuvola.ultimo = Date.now(); Drive.stato.ultimoSync = nuvola.ultimo;
      segna('ok');
    } catch (e) {
      if (codice(e) === 'cache') segna('attesa', 'Copia di Claude non confermata: riprovo alla prossima modifica.');   // mai scrivere sopra una lettura forse vecchia
      else segna('errore', codice(e) === 'quota_exceeded' ? 'Spazio di Claude pieno: i dati restano su questo dispositivo.' : 'Copia di Claude non aggiornata: ' + String((e as Error)?.message || e).slice(0, 120));
    } finally { inCorso = false; Drive.finePrima?.(); if (ancora) { ancora = false; programma(); } }   // C2
  }
  /** Dopo una modifica: 3 s per raggruppare, come la sync di Drive. Mentre la voce della lezione parla si aspetta la pausa, al più 5 minuti. */
  function programma(): void {
    clearTimeout(timer); dal ||= Date.now();
    timer = setTimeout(() => { if (typeof LezioneVoce !== 'undefined' && LezioneVoce.parla && Date.now() - dal < ATTESA_VOCE) programma(); else void sincronizza(); }, 3000) as unknown as number;
  }
  if (typeof document !== 'undefined') document.addEventListener('visibilitychange', () => {   // in secondo piano parte subito ciò che aspettava; al ritorno si guarda se è cambiato qualcosa
    if (document.hidden ? timer : intera) void sincronizza(!document.hidden && Date.now() - intera > VECCHIA);
  });

  // ---------------- F3 (A4): Drive in sola lettura dal connettore di Claude ----------------
  // Nell'iframe di claude.ai Google Identity è bloccato: le letture di Drive (elenchi, metadati, contenuto, export) passano dal connettore
  // «Google Drive» di chi guarda. Unico aggancio: Drive.firma (06-drive.ts), da cui passano api() e le letture dirette. Scrivere no.
  /** Risposta di un tool del connettore (contratto: `payload`, oppure `content` con testo o risorse incorporate). */
  type RispMcp = { payload?: unknown; content?: unknown[] };
  type FileDrive = { id: string; title?: string; name?: string; mimeType?: string; modifiedTime?: string; fileSize?: string; size?: string; viewUrl?: string; webViewLink?: string; parentId?: string; parents?: string[]; shortcutDetails?: object };
  type Mcp = { callTool(server: string, tool: string, input: object, opz?: object): Promise<RispMcp> };
  const prendiMcp = (): Promise<Mcp | null> => { const c = claudeRuntime(); return !c ? Promise.resolve(null) : conTempo(c.use('mcp') as Promise<Mcp | null>, 20e3); };
  const SPIEGA: Record<string, string> = { server_not_connected: 'Google Drive non è collegato a Claude: collegalo dai connettori di Claude e riprova',
    needs_reauth: 'Ricollega Google Drive dai connettori di Claude e riprova', not_granted: 'Accesso a Google Drive non concesso a questa pagina', rate_limited: 'Troppe richieste a Drive: riprova tra un minuto', muto: 'Drive non ha risposto in tempo: riprova' };
  /** 23/12 (D): una lettura senza risposta non lascia più ferma la schermata che la aspetta (lezione, lettore, quiz, chat): 60 s per un contenuto (al più 10 MB),
   *  20 s per elenchi e metadati. Le scritture no: scadute qui, su Drive potrebbero essere riuscite. `scadute`: chi richiede subito la stessa cosa (un secondo
   *  tentativo interno) non aspetta un altro minuto. */
  type Viva = { da: number; /** i momenti di ALTRI, contati da qui */ quando: Promise<number>[]; ferma: AbortController; persa: Promise<unknown> };
  type Blocco = { vive: Viva[]; r?: RispMcp; arrivata: Promise<RispMcp>; ok: (r: RispMcp) => void };
  /** Quanti secondi ha il primo scarico di un blocco quando partono il secondo e il terzo; mai un quarto. Il secondo recupera un blocco perso; a 135 s, perché la
   *  piattaforma chiude da sé una chiamata senza risposta dopo circa 130 (contratto di `mcp`): prima, i due si dimezzano la velocità e un blocco sano da 120 s non arriva
   *  mai. Il terzo solo se i primi due tacciono da molto: a 12 minuti ha già finito da sé ogni blocco che da solo ne chiede fino a 7. */
  const ALTRI = [0, 135e3, 720e3];
  const scadute = new Map<string, number>(), blocchi = new Map<string, Blocco>(); let muto = 0, fermo = '';
  /** Un contenuto: chi lo chiede mentre sta già arrivando si riattacca a quello, anche dopo una scadenza («Prova di nuovo»). Persa o solo lenta, da qui non si vede:
   *  ⭐ uno scarico sano deve sempre poter finire, quindi nessuno si ferma né si dimentica prima che uno arrivi (24/12, D: dimenticati, occupavano ancora la rete e
   *  sopra i 195 s il PDF non si apriva mai). Arrivato uno, gli altri si annullano, e se nessuno lo aspettava resta 5 minuti per il prossimo tocco. `cache: false`: due richieste uguali non diventano una sola. */
  function scarica(k: string, chiedi: (o: object) => Promise<RispMcp>, serve: () => boolean): Promise<RispMcp> {
    let B = blocchi.get(k)!; const mai = new Promise<never>(() => undefined);
    if (!B) { let ok!: Blocco['ok']; const arrivata = new Promise<RispMcp>(y => { ok = y; }); blocchi.set(k, B = { vive: [], arrivata, ok }); }
    const via = () => { if (blocchi.get(k) === B) blocchi.delete(k); }, nuova = () => {
      const ferma = new AbortController(), r = chiedi({ cache: false, signal: ferma.signal });
      const x: Viva = { da: performance.now(), quando: ALTRI.map(q => new Promise(ok => setTimeout(() => ok(1), q))), ferma, persa: r.then(() => mai, () => { B.vive = B.vive.filter(y => y !== x); }) };
      B.vive.push(x); r.then(y => { B.ok(B.r = y); setTimeout(via, 300e3); for (const z of B.vive) if (z !== x) z.ferma.abort(); }, () => 0);
      return Promise.race([B.arrivata, r]);
    };
    const segui = (): Promise<RispMcp> => {
      const l = B.vive; if (!l[0]) return nuova();
      const poi = Promise.race([l[0].quando[l.length] || mai, Promise.all(l.map(x => x.persa)).then(() => 0)]).then(t => { if (B.r || !serve()) return mai; if (t && B.vive.length === l.length) nuova().catch(() => 0); return segui(); });
      return Promise.race([B.arrivata, poi]);
    };
    return B.r ? B.arrivata : segui();
  }
  async function strumento(nome: string, input: object): Promise<RispMcp> {
    const m = await prendiMcp();
    if (!m) throw errore('Il connettore Google Drive non è disponibile in questa pagina', { codice: 'assente' });
    let t = 0, finita = false; const k = nome + JSON.stringify(input), file = /^download/.test(nome), gia = scadute.get(k), chiedi = (o?: object) => m.callTool('Google Drive', nome, input, o),
      s = file ? gia ? 120e3 : 60e3 : /^(search|get)/.test(nome) ? 20e3 : 0;
    try {
      if (gia && performance.now() - gia < 1e3) throw { code: 'muto' };
      const r = file ? scarica(k, chiedi, () => !finita) : chiedi();
      const scade = (no: (e: object) => void) => {
        r.catch(() => 0); scadute.set(k, muto = performance.now()); const min = Math.floor((muto - (blocchi.get(k)?.vive[0]?.da ?? muto)) / 60e3);
        fermo = min < 5 ? '' : 'Drive non risponde da ' + min + ' minuti. Se la rete è buona, chiudi l’app e riaprila; se è lenta, aspetta: può ancora arrivare'; no({ code: 'muto' });
      };
      const x = await (s ? Promise.race([r, new Promise<never>((_, no) => { t = setTimeout(scade, s, no); })]) : r);
      scadute.delete(k); blocchi.delete(k); fermo = ''; return x;
    }
    catch (e) { const c = String((e as { code?: string })?.code || ''), t = String((e as Error)?.message || c || e);   // P-13.1 (SCOUT 13): niente errore tecnico in inglese
      throw errore(c === 'muto' && fermo || SPIEGA[c] || (/no reply|request failed/i.test(t) ? 'Claude non ha risposto: riprovo tra 10 minuti' : 'Drive ha rifiutato la richiesta: ' + t.slice(0, 160)), { codice: c }); }
    finally { finita = true; clearTimeout(t); }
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
    .replace(/'me'\s+in\s+owners/g, "owner = 'me'").replace(/'([^'\\]*(?:\\.[^'\\]*)*)'\s+in\s+parents/g, "parentId = '$1'");
  const daFile = (f: Partial<FileDrive>) => ({ id: f.id, name: f.title ?? f.name ?? '', mimeType: f.mimeType || '', modifiedTime: f.modifiedTime || '', size: f.fileSize ?? f.size,
    webViewLink: f.viewUrl || f.webViewLink || 'https://drive.google.com/file/d/' + f.id + '/view', parents: f.parentId ? [f.parentId] : f.parents, shortcutDetails: f.shortcutDetails });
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
      return json({ files: out, nextPageToken: token || undefined });
    }
    if (m[2] || q.alt === 'media') return new Response(contenuto(await strumento('download_file_content', { fileId: id, ...(m[2] ? { exportMimeType: q.mimeType || 'text/plain' } : {}) }), q.mimeType || 'application/octet-stream'));
    const f = daFile(oggetto<FileDrive>(await strumento('get_file_metadata', { fileId: id, excludeContentSnippets: true })));
    if (!/trashed/.test(q.fields)) return json(f);
    // 27/12 (R55): il connettore non dice se un file è nel cestino. Si cerca lì per titolo; se non si trova vale «c'è» (oltre 100 omonimi nel cestino, o cestinato da un attimo: si riscarica finché il cestino non si svuota)
    const nel = f.id && oggetto<{ files: FileDrive[] }>(await strumento('search_files', { query: "trashed = true and title = '" + f.name.replace(/[\\']/g, '\\$&') + "'", pageSize: 100, excludeContentSnippets: true })).files;
    return json(f.id ? { ...f, trashed: !!nel && nel.some(x => x.id === f.id) } : {});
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
      h('div.tenue.piccolo.ponte-esito', null, typeof Ponte !== 'undefined' ? Ponte.esito() : Scambio.riga()),   // trasferimento sicuro (21/12): la riga anche prima del ponte
      h('div.bottoni', null,
        h('button.btn', { type: 'button', onclick: () => void sincronizza(true) }, 'Copia ora'),
        h('button.btn.neutro', { type: 'button', onclick: () => void provaDrive() }, 'Prova Drive')),
      h('div.bottoni', null, h('button.btn.neutro', { type: 'button', onclick: () => void caricaFontiDrive().then(() => Ponte.daPwa(true)) }, 'Sincronizza con la PWA')));
  }
  // all'avvio dentro Claude: prima unione con la Nuvola (i test Node caricano il modulo senza runtime: lì non parte)
  // ponte parte 1: poi i dati scritti dalla PWA su Drive (Ponte, in fonti-drive.js)
  if (typeof Stato !== 'undefined' && claudeRuntime()) setTimeout(() => { void sincronizza().then(caricaFontiDrive).then(() => Ponte.daPwa(false)).catch(() => 0); }, 1500);

  return { /** Quando Drive ha lasciato una lettura senza risposta l'ultima volta (performance.now(); 0 = mai). */ get muto(): number { return muto; },
    /** Perché, in parole. */ get fermo(): string { return fermo || 'Drive non ha risposto in tempo'; },
    prendiScaricatore, invia, pannello, scelte, salvaScelte, livelloDi, componi, sincronizza, programma, drive, strumento, provaDrive, schedaDrive, paccoDi, nuvola, capienza: CAPIENZA };
})();
