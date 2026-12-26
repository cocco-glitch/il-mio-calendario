// =====================================================================
// 07-aiclaude.ts — notte 13→14/12/2026: fornitore Claude (Anthropic) con la chiave API dell'utente. Chunk ai-claude.js.
// Si carica solo se c'è la chiave (07-ia.ts › invia) o quando si apre Altro › Studio e AI.
// - Messages API in fetch diretto dal browser (niente SDK: l'app non ha bundler né dipendenze, CONSTRAINTS).
//   Intestazioni: x-api-key, anthropic-version 2026-10-21 (niente temperature), accesso diretto dal browser.
// - Modello scelto dall'utente; predefinito Opus. Il revisore cieco vuole un modello di un'altra famiglia (`evita`): gli si dà l'altro.
//   ⭐ Regola dei modelli (21/12, AGENTS.md): esce una versione nuova → si cambia solo la riga in MODELLI. Il resto lavora per famiglia.
// - Sforzo per ruolo (output_config.effort): basso per le risposte veloci, medio per scrivere e rivedere.
// - JSON: output_config.format json_schema se il chiamante passa lo schema; se il fornitore lo rifiuta (400) si chiede JSON a parole.
// - Spesa: token veri da `usage`, prezzo del modello, tetto giornaliero in dollari (predefinito 2 $) che ferma le chiamate.
// - La chiave resta in localStorage `imc-claude-chiave`, separata dalle chiavi gratuite: non va mai nella copia su Drive.
// =====================================================================

const AiClaude = (() => {
  const KC = 'imc-claude-chiave', KM = 'imc-claude-modello', KU = 'imc-claude-uso', KT = 'imc-claude-tetto';
  /** [id, nome, $ per milione in ingresso, $ per milione in uscita] (listino Anthropic, 12/2026). Un id per famiglia, scritto solo qui. */
  const MODELLI: [string, string, number, number][] = [
    ['claude-opus-5-6', 'Opus 5.6 · il migliore', 4, 20],
    ['claude-sonnet-5-6', 'Sonnet 5.6 · metà costo', 2, 10],
    ['claude-haiku-5-5', 'Haiku 5.5 · economico', 0.1, 0.5]];
  /** Famiglia di un id: il nome senza i numeri di versione. scelte salvate, quiz già scritti e ripieghi del server possono nominare una versione vecchia. */
  const fam = (id: string) => id.replace(/-\d.*$/, '');
  const della = (id: string) => MODELLI.find(m => fam(m[0]) === fam(id));
  const OPUS = 'claude-opus', SONNET = 'claude-sonnet', HAIKU = 'claude-haiku';
  const SFORZO: Record<string, string> = { genera: 'medium', revisiona: 'medium', lungo: 'medium', visione: 'medium', veloce: 'low', micro: 'low' };
  const ls = (k: string) => { try { return localStorage.getItem(k) || ''; } catch (_) { return ''; } };
  const chiave = () => ls(KC).trim();
  const modello = () => (della(ls(KM)) || MODELLI[0])[0];
  const tetto = () => { const n = parseFloat(ls(KT)); return isFinite(n) && n >= 0 ? n : 2; };
  const oggiK = () => ymd(new Date());
  /** `pren` = richieste in corso: [dollari al massimo, da quando]; `lavori` = quante per ruolo. In localStorage: il conto è uno solo per tutte le schede. */
  type Uso = { giorno: string; dollari: number; chiamate: number; tin: number; tout: number; pren: Record<string, [number, number]>; lavori: Record<string, number> };
  const scrivi = (u: Uso) => { try { localStorage.setItem(KU, JSON.stringify(u)); } catch (_) { /* pieno */ } };
  const num = (x: unknown) => typeof x === 'number' && x > 0 && x < 1e15 ? x : 0;
  /** La spesa di oggi. Un registro rovinato perde solo le voci che non sono numeri. Una prenotazione aperta passa la mezzanotte; scaduta (scheda chiusa a metà) vale
   *  come spesa, perché Anthropic può averla fatturata. */
  function uso(): Uso {
    let v: Partial<Uso> = {}; try { v = JSON.parse(ls(KU)) || {}; } catch (_) { /* si riparte */ }
    const o: Partial<Uso> = v.giorno === oggiK() ? v : {}, pren: Uso['pren'] = {}, lavori: Uso['lavori'] = {}; let dollari = num(o.dollari);
    for (const [k, n] of Object.entries(o.lavori || {})) if (num(n)) lavori[k] = n;
    for (const [k, x] of Object.entries(v.pren || {})) if (num(x?.[0]) && num(x[1])) { if (Math.abs(Date.now() - x[1]) < SCADE) pren[k] = x; else dollari += x[0]; }
    return { giorno: oggiK(), dollari, chiamate: num(o.chiamate), tin: num(o.tin), tout: num(o.tout), pren, lavori };
  }
  /** Leggere e riscrivere il conto è una mossa sola anche fra due schede. */
  const insieme = async <T>(f: () => T): Promise<T> => navigator.locks ? await navigator.locks.request('imc-spesa', f) as T : f();
  /** `tin` = token d'ingresso pesati come li fattura Anthropic: letti dalla cache ×0,1, scritti in cache ×1,25. */
  function conta(u: Uso, mod: string, ruolo: string, tin: number, tout: number): void {
    const p = della(mod) || MODELLI[0];
    u.dollari += (tin * p[2] + tout * p[3]) / 1e6; u.chiamate++; u.tin += tin; u.tout += tout;
    const r = LAVORI[ruolo] || 'per scrivere'; u.lavori[r] = (u.lavori[r] || 0) + 1;
  }
  const errore = (msg: string, extra: object = {}) => Object.assign(new Error(msg), extra);
  // R5 (23/12, D-7): il tetto si prenota prima di partire, per il caso peggiore (tutta la risposta permessa). Prima si guardava solo la spesa già fatta: dieci
  // richieste insieme con 0,70 $ ne spendevano 3,20. Vicino al tetto la risposta si accorcia, sotto MINIMO non si parte. Test: spesa_ai.py
  const USCITA = 16000, MINIMO = 4000, SCADE = 3e5;   // SCADE: oltre l'attesa massima di una risposta (4 minuti)
  function prenota(corpo: CorpoC, attese = 0): [string, number] {   // `attese` = token previsti dal chiamante: sotto quelli la risposta uscirebbe tagliata, e si pagherebbe lo stesso
    if (!tetto()) throw errore('Tetto di spesa a 0: Claude è spento. Lo alzi in Altro › Studio e AI.');
    const minimo = Math.min(USCITA, Math.max(MINIMO, attese));
    const u = uso(), p = corpo.fallbacks ? MODELLI[0] : della(corpo.model)!; let foto = 0;
    const testo = JSON.stringify([corpo.system, corpo.messages, corpo.output_config], (k, v) => k === 'data' ? (foto++, '') : v), dentro = (testo.length / 3 + 500 + foto * 2500) * 1.25 * p[2] / 1e6;
    const impegnati = Object.values(u.pren).reduce((n, x) => n + x[0], 0);
    const parole = (d: number) => Math.min(USCITA, Math.floor((tetto() - d - dentro) * 1e6 / p[3]));
    if (parole(u.dollari) >= MINIMO && parole(u.dollari) < minimo) throw errore('Quello che resta oggi non basta per questo lavoro (' + dollari(u.dollari) + ' spesi su ' + dollari(tetto()) + '): riprova domani, o alza il tetto.');
    if (parole(u.dollari) < minimo) throw errore('Tetto di spesa di oggi raggiunto (' + dollari(u.dollari) + ' su ' + dollari(tetto()) + '): riprova domani, o alzalo in Altro › Studio e AI.', { riprovaIl: new Date(new Date().setHours(24, 0, 5, 0)).getTime() });
    const n = parole(u.dollari + impegnati); if (n < minimo) throw errore('Tetto di spesa impegnato da altre richieste: riprovo.', { transitorio: true, riprovaIl: Date.now() + 30e3 });
    const id = uid(), d = dentro + n * p[3] / 1e6; corpo.max_tokens = n; u.pren[id] = [d, Date.now()]; scrivi(u); return [id, d];
  }
  const LAVORI: Record<string, string> = { revisiona: 'per rivedere', veloce: 'risposte brevi', micro: 'risposte brevi', visione: 'su immagini' };
  const dollari = (x: number) => x < 0.01 ? '< 0,01 $' : x.toFixed(2).replace('.', ',') + ' $';

  type Parte = { type?: string; text?: string; image_url?: { url?: string } };
  type MsgC = { role: string; content: unknown };
  type Schema = { [k: string]: unknown };
  type RispC = { model?: string; stop_reason?: string; content?: { type?: string; text?: string }[]; usage?: Record<string, number>; error?: { message?: string } };
  type CorpoC = { model: string; max_tokens: number; messages: MsgC[]; system?: string; fallbacks?: string; cache_control?: { type: 'ephemeral' }; output_config: { effort: string; format?: object } };
  /** Messaggi OpenAI-compatibili dell'app → system + messages di Claude (immagini data: in base64). */
  function traduci(msgs: MsgC[]): { system: string; messages: MsgC[] } {
    const system = msgs.filter(m => m.role === 'system').map(m => typeof m.content === 'string' ? m.content : '').join('\n\n');
    const messages = msgs.filter(m => m.role !== 'system').map(m => ({ role: m.role === 'assistant' ? 'assistant' : 'user',
      content: typeof m.content === 'string' ? m.content : ((m.content || []) as Parte[]).map((c: Parte) => {
        if (c && c.type === 'image_url') { const u = String(c.image_url && c.image_url.url || ''), x = /^data:([^;]+);base64,(.*)$/.exec(u);
          return x ? { type: 'image', source: { type: 'base64', media_type: x[1], data: x[2] } } : { type: 'image', source: { type: 'url', url: u } }; }
        return { type: 'text', text: String(c && c.text || '') }; }) }));
    if (!messages.length || messages[0].role !== 'user') messages.unshift({ role: 'user', content: '…' });
    return { system, messages };
  }
  /** Lo schema dell'app diventa «stretto» come lo vuole l'output strutturato: oggetti chiusi, tutti i campi richiesti. */
  function stretto(s: unknown): unknown {
    if (Array.isArray(s)) return s.map(stretto);
    if (!s || typeof s !== 'object') return s;
    const x = s as Schema, o: Schema = {};
    for (const k of Object.keys(x)) o[k] = k === 'properties' ? Object.fromEntries(Object.entries(x.properties as Schema).map(([n, v]) => [n, stretto(v)])) : stretto(x[k]);
    if (o.type === 'object' && o.properties) { o.additionalProperties = false; o.required = Object.keys(o.properties as Schema); }
    return o;
  }

  async function manda(url: string, corpo: CorpoC, k: string): Promise<{ res: Response; j: RispC }> {
    const ctl = new AbortController(), t = setTimeout(() => ctl.abort(), 240e3);
    const intest: Record<string, string> = { 'content-type': 'application/json', 'x-api-key': k, 'anthropic-version': '2026-10-21', 'anthropic-dangerous-direct-browser-access': 'true' };
    if (corpo.fallbacks) intest['anthropic-beta'] = 'server-side-fallback-2026-07-01';
    try {
      const res = await fetch(url, { method: 'POST', headers: intest, body: JSON.stringify(corpo), signal: ctl.signal });
      return { res, j: await res.json().catch(() => ({})) };
    } catch (e) {
      throw errore(e instanceof Error && e.name === 'AbortError' ? 'Claude non ha risposto in 4 minuti.' : 'Claude non raggiungibile (rete).', { transitorio: true, riprovaIl: Date.now() + 30e3, fase: 'errore_rete' });
    } finally { clearTimeout(t); }
  }

  /** Una chiamata per l'app: stessa forma di risposta del router (testo, j, prov, modello, uso). */
  async function invia(url: string, msgs: MsgC[], ruolo: string, o: { evita?: string; schema?: object; economico?: boolean; attese?: number } | undefined, comeJson: boolean, json: (t: string) => unknown): Promise<{ testo: string; prov: 'claude'; modello: string; uso: { in: number; out: number }; j?: unknown }> {
    const k = chiave(); if (!k) throw errore('Manca la chiave Claude: inseriscila in Altro › Studio e AI.');
    // 15/12 (voce 116, utente): l'interprete di promemoria ed eventi chiede `economico`: Haiku (≈ 0,00009 $ a frase invece di ≈ 0,0034 $ con Opus)
    let f = o && o.economico ? HAIKU : fam(modello()); if (o && o.evita && fam(o.evita) === f) f = f === SONNET ? OPUS : SONNET;   // revisore cieco: una famiglia diversa dallo scrittore
    const mod = della(f)![0];
    const { system, messages } = traduci(msgs);
    const corpo: CorpoC = { model: mod, max_tokens: USCITA, messages, output_config: { effort: SFORZO[ruolo] || 'medium' } };
    if (system) corpo.system = system;
    corpo.cache_control = { type: 'ephemeral' };   // notte 13→14/12: cache dei prompt (system e turni già visti uguali → letti a 1/10 del prezzo)
    if (f !== HAIKU) corpo.fallbacks = 'default';   // se un filtro di sicurezza rifiuta, la stessa chiamata passa a un altro modello
    if (comeJson && o && o.schema) corpo.output_config.format = { type: 'json_schema', schema: stretto(o.schema) };
    else if (comeJson) corpo.system = (system ? system + '\n\n' : '') + 'Rispondi solo con un oggetto JSON valido, senza testo prima o dopo.';
    /** Una richiesta: prenota, manda, poi conta i token veri e libera il posto nello stesso istante. */
    const paga = async () => {
      if (navigator.onLine === false) throw errore('Sei offline.', { transitorio: true, riprovaIl: Date.now() + 30e3, fase: 'errore_rete' });
      const [id, d] = await insieme(() => prenota(corpo, o?.attese)), via = Date.now(), chiudi = (f: (u: Uso) => void) => insieme(() => { const u = uso(); delete u.pren[id]; f(u); scrivi(u); });
      try {
        const x = await manda(url, corpo, k), us = x.j.usage || {};
        await chiudi(u => { if (x.res.ok) conta(u, String(x.j.model || mod), ruolo, (us.input_tokens || 0) + 0.1 * (us.cache_read_input_tokens || 0) + 1.25 * (us.cache_creation_input_tokens || 0), us.output_tokens || 0); });
        return x;
      } catch (e) { await chiudi(u => { if (Date.now() - via > 3e3) { u.dollari += d; conta(u, mod, ruolo, 0, 0); } }); throw e; }   // caduta dopo l'invio: può essere stata fatturata, resta contata per intero. Entro 3 secondi non è nemmeno partita
    };
    let { res, j } = await paga();
    const aParole = () => { delete corpo.output_config.format; corpo.system = (system ? system + '\n\n' : '') + 'Rispondi solo con un oggetto JSON valido, senza testo prima o dopo.'; };
    // 400: schema non accettato o ripiego non disponibile → stessa richiesta senza (JSON chiesto a parole)
    if (res.status === 400 && !/too long|credit|billing/i.test(j?.error?.message || '') && (corpo.output_config.format || corpo.fallbacks)) {   // 23/12 (D-9): lì ripetere non serve
      if (corpo.output_config.format) aParole();
      delete corpo.fallbacks; delete corpo.cache_control; ({ res, j } = await paga());
    }
    // Dai modelli 5.6: 200 con il JSON che non rispetta lo schema (può essere tagliato). Si scarta, si conta e si richiede una volta a parole
    if (res.ok && j.stop_reason === 'schema_enforcement_failed') { aParole(); ({ res, j } = await paga()); }
    if (!res.ok) {
      const s = res.status, msg = String(j && j.error && j.error.message || 'errore ' + s), dopo = (parseFloat(res.headers.get('retry-after') || '') || 30) * 1e3;
      if (s === 401 || s === 403) throw errore('Chiave Claude non valida o senza permessi: controllala in Altro › Studio e AI.', { stato: s });
      if (s === 402 || /credit|billing/i.test(msg)) throw errore('Credito Anthropic esaurito: ricarica su platform.claude.com › Billing.', { stato: s });
      if (s === 429 || s === 529 || s >= 500) throw errore((s === 429 ? 'Limite di Claude raggiunto' : 'Claude è sovraccarico') + ': riprovo tra poco.', { stato: s, transitorio: true, riprovaIl: Date.now() + dopo });
      throw errore('Claude: ' + msg.slice(0, 160), { stato: s });
    }
    const us = j.usage || {}, tin = (us.input_tokens || 0) + (us.cache_read_input_tokens || 0) + (us.cache_creation_input_tokens || 0), tout = us.output_tokens || 0;
    if (j.stop_reason === 'refusal') throw errore('Claude ha rifiutato questa richiesta (filtro di sicurezza).', { stato: 200 });
    const testo = (j.content || []).filter(b => b && b.type === 'text').map(b => b.text || '').join('').trim();
    if (!testo) throw errore('risposta vuota', { transitorio: true, riprovaIl: Date.now() + 5e3 });
    // rilievo di D: vicino al tetto la risposta è più corta, e un testo a metà passava per intero (e si salvava). Non si riprova da solo: si pagherebbe di nuovo
    if (!comeJson && j.stop_reason === 'max_tokens') throw errore(corpo.max_tokens < USCITA ? 'Risposta tagliata: il tetto di spesa di oggi è quasi finito.' : 'Risposta troppo lunga: è arrivata tagliata.');
    const out: { testo: string; prov: 'claude'; modello: string; uso: { in: number; out: number }; j?: unknown } = { testo, prov: 'claude', modello: String(j.model || mod), uso: { in: tin, out: tout } };
    if (comeJson) { try { out.j = json(testo); } catch (_) { throw errore('Claude ha risposto con un JSON illeggibile' + (j.stop_reason === 'max_tokens' ? ' (risposta troncata)' : '') + '.', { transitorio: true, riprovaIl: Date.now() + 2e3 }); } }
    return out;
  }

  /** Riquadro di Altro › Studio e AI: chiave, modello, tetto di spesa, spesa di oggi. Stessi controlli delle altre chiavi. */
  function campo(url: string): HTMLElement {
    const inp = h('input', { type: 'password', placeholder: 'sk-ant-…', value: chiave(), autocomplete: 'off', autocapitalize: 'none', autocorrect: 'off', spellcheck: false, 'aria-label': 'Chiave Claude', style: { fontFamily: 'monospace' } }) as HTMLInputElement;
    const st = h('small.tenue', null), esito = h('div.tenue.piccolo', { 'aria-live': 'polite' }), spesa = h('div.tenue.piccolo', null);
    const segna = () => { st.textContent = ' · ' + (chiave() ? 'chiave salvata' : 'nessuna chiave'); const x = uso();
      const voci = Object.entries(x.lavori).sort((a, b) => b[1] - a[1]).map(([t, n]) => n + ' ' + t).join(', ');
      spesa.textContent = 'Oggi: ' + x.chiamate + ' richieste' + (voci && ' (' + voci + ')') + ', spesa stimata ' + dollari(x.dollari) + ' su un tetto di ' + dollari(tetto()) + '.'; };
    const salva = () => { const v = inp.value.replace(/\s+/g, ''); inp.value = v;
      try { if (v) localStorage.setItem(KC, v); else localStorage.removeItem(KC); } catch (_) { /* pieno */ }
      segna(); avviso(!v ? 'Chiave Claude rimossa.' : /^sk-ant-/.test(v) ? 'Chiave Claude salvata su questo dispositivo.' : 'Salvata, ma non sembra una chiave Claude (inizia con sk-ant-).', 5000); };
    const incolla = async () => { try { const t = await navigator.clipboard.readText(); if (!t) { avviso('Gli appunti sono vuoti.'); return; } inp.value = t; salva(); }
      catch (_) { inp.focus(); avviso('Tieni premuto nel campo e scegli «Incolla».', 6000); } };
    const prova = async (ev: Event) => { const b = ev.currentTarget as HTMLButtonElement; if (inp.value.replace(/\s+/g, '') !== chiave()) salva();
      b.disabled = true; esito.textContent = '… prova in corso';
      try { const x = await invia(url, [{ role: 'user', content: 'Rispondi solo: ok' }], 'micro', {}, false, JSON.parse); esito.textContent = 'Claude risponde (' + x.modello + '): la chiave funziona.'; }
      catch (e) { esito.textContent = e instanceof Error ? e.message : String(e); } finally { b.disabled = false; segna(); } };
    const elimina = () => { if (!chiave() || !confirm('Eliminare la chiave Claude da questo dispositivo?')) return; inp.value = ''; salva(); };
    const sel = h('select', { 'aria-label': 'Modello Claude', onchange: (e: Event) => { try { localStorage.setItem(KM, (e.target as HTMLSelectElement).value); } catch (_) { /* pieno */ } } },
      ...MODELLI.map(m => h('option', { value: m[0], selected: m[0] === modello() }, m[1])));
    const lim = h('input', { type: 'text', inputmode: 'decimal', value: scriviNumero(tetto()), 'aria-label': 'Tetto di spesa giornaliero in dollari', style: { width: '6em' },
      onchange: (e: Event) => { const i = e.target as HTMLInputElement, n = leggiNumero(i.value);   // sono soldi: ciò che non si legge non cambia il tetto, e lo si dice
        if (!(n >= 0)) { i.value = scriviNumero(tetto()); avviso('Tetto non cambiato, resta ' + dollari(tetto()) + ': scrivi un numero, per esempio 0,5. Con 0 Claude è spento.', 6000); return; }
        try { localStorage.setItem(KT, String(n)); } catch (_) { /* pieno */ } i.value = scriviNumero(tetto()); segna(); } });
    segna();
    return h('details.chiave-ai.chiave-claude', { open: true }, h('summary', null, 'Claude (Anthropic)', st),
      h('div.tenue.piccolo', null, 'A pagamento sul tuo account Anthropic: platform.claude.com › API Keys. Con la chiave, spiegazioni, quiz e assistente usano Claude. La chiave resta solo su questo dispositivo: non viene mai copiata su Drive. Costo indicativo con ' + MODELLI[0][1].split(' · ')[0] + ': una spiegazione circa 2 centesimi, 10 domande di quiz circa 15-20 centesimi.'),
      riga('Chiave Claude', inp), riga('Modello', sel), riga('Tetto di spesa al giorno ($)', lim), spesa,
      riga('Mascotte assistente', interruttoreMascotte()),
      h('div.bottoni', null, h('button.btn', { onclick: incolla, 'aria-label': 'Incolla chiave Claude' }, 'Incolla chiave'),
        h('button.btn.neutro', { onclick: salva, 'aria-label': 'Salva chiave Claude' }, 'Salva'),
        h('button.btn.neutro', { onclick: prova, 'aria-label': 'Prova chiave Claude' }, 'Prova'),
        h('button.btn.neutro.pericolo', { onclick: elimina, 'aria-label': 'Elimina chiave Claude' }, 'Elimina')), esito);
  }
  return { invia, campo, uso, tetto, dollari, get attiva() { return !!chiave(); } };
})();
/** Notte 13→14/12: interruttore del prototipo della mascotte (chunk mascotte.js): sostituisce «Chiedi o aggiungi…» di Oggi. */
function interruttoreMascotte(): HTMLElement {
  return h('label.interruttore', null, h('input', { type: 'checkbox', checked: mascotteAccesa(), 'aria-label': 'Mascotte assistente',
    onchange: (e: Event) => { const i = e.target as HTMLInputElement, si = i.checked; void caricaChunk('mascotte.js', () => typeof Mascotte !== 'undefined').then(() => Mascotte.imposta(si), x => { i.checked = !si; throw x; }); } }), h('span'));
}
