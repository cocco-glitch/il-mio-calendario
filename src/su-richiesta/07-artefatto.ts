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
interface OpzSample { modelTier: LivelloSample; cache?: boolean; images?: Blob[] }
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
   *  Avanzato solo a mano; un lavoro alla volta («Subagenti: predefinito 1 con Pro»), fino a 4 in Manuale. */
  const AUTO: ScelteMotore = { modo: 'auto', genera: 'default', revisione: 'default', rapide: 'quick', paralleli: 1 };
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
  async function invia(msgs: { role: string; content: unknown }[], ruolo: string, o: { evita?: string; schema?: object; rifatta?: boolean; tronca?: boolean; livello?: string },
    comeJson: boolean, json: (t: string) => unknown): Promise<{ testo: string; prov: 'claude'; modello: string; uso: { in: number; out: number }; j?: unknown }> {
    const f = await prendiMotore();
    if (!f) throw errore('Claude non è disponibile in questa pagina.', { stato: 403 });
    const { turni, immagini, accorciato } = componi(msgs, comeJson, o.schema);
    if (accorciato && o.tronca === false) throw errore('Testo troppo lungo per una richiesta a Claude.', { stato: 413 });
    const s = scelte(), opz: OpzSample = { modelTier: livelloDi(ruolo, o, s), cache: !o.rifatta };   // «Rigenera» non deve riavere la stessa risposta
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
      modello: r.modelApplied ? String(r.modelApplied) : 'claude-' + liv, uso: { in: Math.ceil(JSON.stringify(turni).length / 4), out: Math.ceil(testo.length / 4) } };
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
        ...(s.modo === 'auto' ? [h('div.tenue.piccolo', null, 'Standard per quiz, spiegazioni e revisioni; Veloce per le risposte brevi; un lavoro alla volta.')] : [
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

  return { prendiScaricatore, invia, pannello, scelte, salvaScelte, livelloDi, componi };
})();
