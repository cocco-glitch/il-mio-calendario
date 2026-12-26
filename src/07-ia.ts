// =====================================================================
// 07-ia.ts — GATEWAY AI UNICO (v0.46, router v0.47 — BP1 §4)
// Tutte le chiamate ai fornitori AI passano da qui: chat JSON (`chiedi`/`json`), testo libero e visione
// (`testo`), trascrizione audio (`trascrivi`). Nessun altro file chiama direttamente i domini dei fornitori.
// Chiavi: localStorage['imc-ai-keys'] = { v:2, chiavi:{ groq, gemini } }. In 0.46 restano rispecchiate anche
// nelle vecchie voci 'imc-groq-chiave' / 'imc-gemini-chiave' (rollback a 0.44 funzionante).
// Modelli: nessun ID fisso. GET /models (ricordato 12 ore) e scelta per PATTERN di ruolo; a parità vince la
// versione più alta, le «preview/exp» solo se non c'è alternativa stabile. Senza elenco: modelli di riserva.
//   «veloce»    assistente e comandi        groq → gemini
//   «genera»    quiz, testi, spiegazioni    gemini → groq
//   «revisiona» controllo indipendente      groq → gemini (con `evita` = modello che ha generato)
//   «lungo»     fonti lunghe                gemini
//   «visione»   scrittura a mano, immagini  gemini → groq
// v0.47 (BP1 §4.4–4.5): router con controllo preventivo (token stimati vs limite del modello), lettura delle
// intestazioni x-ratelimit-*, pause dopo 429 / 5xx, chiave rifiutata (401/403) non più riprovata finché non
// cambia, massimo 2 richieste in volo per fornitore (chiavi solo in 'imc-ai-keys').
// v0.51 (BP1 §11): PROVIDER_FREE_QUOTAS con soglia di guardia all'85% e contatori locali a finestra mobile
// ('imc-ai-uso'), perché via CORS le intestazioni x-ratelimit-* spesso non arrivano. Gemini parte da flash-lite.
// Opzioni in 'imc-ai-opzioni': strictPrivacy (salta i fornitori con trainsOnFreeTier e i modelli con data_used_for_training).
// v0.53: tolti Mistral e OpenRouter; nuovo fornitore nativo xkiro (OpenAI Chat Completions, Bearer), subito dopo
// Gemini e Groq in ogni catena. Chiavi/opzioni/contatori salvati che li citano ancora vengono ignorati e ripuliti.
// v0.60: tolti anche Cerebras e SambaNova (mai verificati con una chiave vera): stessa pulizia silenziosa.
// 05/12/2026: Mistral riprovato (E2) e ritirato di nuovo per scelta dell'utente: con una chiave vera l'API risponde sempre 402
// (nessun piano API/credito), anche con il piano attivo in console. Scheda: docs/scouting/2026-12-05-pool-ai-gratuite.md.
// 12/12/2026: tolto xkiro per scelta dell'utente. Dal browser non è raggiungibile (CORS solo per l'origine «null») e la sua documentazione
// (docs.xkiro.com › Authentication) vieta le chiavi «in code that ships to a browser»; i suoi modelli gratuiti erano passati a pagamento.
// 13/12/2026: tolto Requesty per scelta dell'utente, dopo la misura vera (fisica EN, 2 unità × 5, solo Requesty): 0/10 pronte sia senza
// sia con lo streaming; 429 dopo pochi minuti, nemotron revisore con JSON malformato. Chiave e contatori salvati ripuliti in silenzio.
// 13/12/2026 notte: tolto Cohere per scelta dell'utente («solo Groq e Gemini, lo stretto necessario»). Piano di prova a 1000 chiamate al mese
// finito l'11/12; in g57 scriveva 1 domanda valida su 30. Restano Groq e Gemini; chiave e contatori salvati ripuliti in silenzio. Con lui escono
// lo streaming (serviva solo a Cohere) e il taglio di minItems/maxItems negli schemi.
// =====================================================================

const IA = (() => {
  type Prov = 'groq' | 'gemini';
  type Ruolo = 'genera' | 'revisiona' | 'veloce' | 'visione' | 'lungo' | 'micro';
  type Msg = { role: string; content: any };
  type Fornitore = { nome: string; prov: Prov; modello: string; gem: boolean; riserva?: boolean };
  const PROVS: Prov[] = ['groq', 'gemini'];
  /** Fornitori facoltativi oltre Groq e Gemini: dal 13/12 nessuno (il pannello «Altri fornitori» mostra solo stato e privacy). */
  const ALTRI: Prov[] = [];
  const NOMI: Record<Prov, string> = { groq: 'Groq', gemini: 'Gemini' };
  /** Fornitori tolti (v0.53, v0.60, 12/12 xkiro, 13/12 Requesty e Cohere): le loro chiavi, opzioni e contatori salvati si ignorano e si ripuliscono in silenzio. */
  const RITIRATI = ['mistral', 'openrouter', 'xkiro', 'requesty', 'cohere'];
  const eProv = (p: string): p is Prov => (PROVS as string[]).includes(p);
  const BASE: Record<Prov, string> = {
    groq: 'https://api.groq.com/openai/v1', gemini: 'https://generativelanguage.googleapis.com/v1beta/openai' };

  // ---- Chiavi (BP1 §4.1) ----
  const KK = 'imc-ai-keys', LEG: Partial<Record<Prov, string>> = { groq: 'imc-groq-chiave', gemini: 'imc-gemini-chiave' };
  const ls = (k: string): string | null => { try { return localStorage.getItem(k); } catch (_) { return null; } };
  const CLAUDE = 'https://api.anthropic.com/v1/messages', claude = () => !!ls('imc-claude-chiave') || !!claudeRuntime();   // 14/12 F2: dentro claude.ai il motore è `sample` (chunk artefatto.js), senza chiave   // notte 13→14/12: fornitore Claude a pagamento, chiave a parte (mai su Drive)
  const lsScrivi = (k: string, v: string) => { try { if (v) localStorage.setItem(k, v); else localStorage.removeItem(k); } catch (_) { /* */ } };
  function archivio(): { v: 2; chiavi: Partial<Record<Prov, string>> } | null {
    try { const j = JSON.parse(ls(KK) || 'null'); return j && j.v === 2 && j.chiavi ? j : null; } catch (_) { return null; }
  }
  /** Allinea 'imc-ai-keys' alle vecchie voci (che in 0.46 restano la copia di riferimento per groq/gemini).
   *  La prima volta è la migrazione: crea 'imc-ai-keys' dalle chiavi già salvate. Idempotente. */
  function allinea(): Partial<Record<Prov, string>> {
    const a = archivio(), ch: Partial<Record<Prov, string>> = { ...(a ? a.chiavi : {}) };
    let cambiato = !a;
    for (const p of Object.keys(ch)) if (!eProv(p)) { delete (ch as any)[p]; cambiato = true; }   // v0.53: fornitori ritirati
    for (const p of ['groq', 'gemini'] as Prov[]) {
      const v = ls(LEG[p]!) || '';
      if (v !== (ch[p] || '')) { if (v) ch[p] = v; else delete ch[p]; cambiato = true; }
    }
    if (cambiato && (a || Object.keys(ch).length)) lsScrivi(KK, JSON.stringify({ v: 2, chiavi: ch }));
    return ch;
  }
  const chiave = (p: Prov): string => allinea()[p] || '';
  function impostaChiave(p: Prov, v: string): void {
    if (!eProv(p)) return;   // v0.53: fornitore ritirato (es. chiave Mistral recuperata da Drive) → ignorato
    v = String(v || '').replace(/\s+/g, '');
    const leg = LEG[p];
    if (leg) lsScrivi(leg, v);
    else { const a = archivio(), ch: Partial<Record<Prov, string>> = { ...(a ? a.chiavi : {}) }; if (v) ch[p] = v; else delete ch[p]; if (a || v) lsScrivi(KK, JSON.stringify({ v: 2, chiavi: ch })); }
    allinea();
    for (const k in disp) if (k.startsWith(p + ':')) delete disp[k];
    azzera(p);
  }
  const tutteChiavi = (): Partial<Record<Prov, string>> => ({ ...allinea() });
  /** Avviso (non blocco) sul formato della chiave. */
  const FORMATO: Partial<Record<Prov, RegExp>> = { groq: /^gsk_/, gemini: /^(AIza|AQ\.)/ };
  const formatoOk = (p: Prov, v: string) => { const re = FORMATO[p]; return !v || !re || re.test(v); };

  // ---- Discovery per pattern (BP1 §4.3) ----
  const PATTERN: Record<Prov, Partial<Record<Ruolo, RegExp[]>>> = {
    groq: { micro: [/gpt-oss-20b/, /gpt-oss/, /8b-instant/], genera: [/gpt-oss-120b/, /gpt-oss/], revisiona: [/gpt-oss-120b/, /gpt-oss/], veloce: [/gpt-oss-20b/, /gpt-oss/], visione: [/qwen.*(vl|\d\.\d+-\d+b)/, /scout|maverick|vision/] },
    // v0.51: flash-lite di base (500 richieste/giorno gratis contro le 20 di flash); flash resta come riserva
    gemini: { micro: [/flash-lite/], genera: [/flash-lite/, /gemini-\d.*flash(?!-lite)/], veloce: [/flash-lite/, /flash/], lungo: [/flash-lite/, /gemini-\d.*flash(?!-lite)/, /pro/], visione: [/flash-lite/, /gemini-\d.*flash(?!-lite)/], revisiona: [/hydrogen|pro/, /flash(?!-lite)/] },
  };
  /** Usati solo se /models non risponde e non c'è nulla in memoria. */
  const RISERVA: Record<Prov, Partial<Record<Ruolo, string[]>>> = {
    groq: { micro: ['openai/gpt-oss-20b', 'llama-3.1-8b-instant'], genera: ['openai/gpt-oss-120b', 'openai/gpt-oss-20b'], revisiona: ['openai/gpt-oss-120b', 'openai/gpt-oss-20b'], veloce: ['openai/gpt-oss-20b', 'openai/gpt-oss-120b'], visione: ['qwen/qwen3.8-27b'] },
    gemini: { micro: ['gemini-3.5-flash-lite', 'gemini-3.1-flash-lite'], genera: ['gemini-3.1-flash-lite', 'gemini-3.8-flash'], veloce: ['gemini-3.1-flash-lite', 'gemini-3.8-flash'], lungo: ['gemini-3.1-flash-lite', 'gemini-3.8-flash'], visione: ['gemini-3.1-flash-lite', 'gemini-3.8-flash'], revisiona: ['gemini-4-hydrogen', 'gemini-3.8-flash'] },
  };
  const CATENA: Record<Ruolo, Prov[]> = {
    veloce: ['groq', 'gemini'],
    genera: ['gemini', 'groq'],
    revisiona: ['groq', 'gemini'], lungo: ['gemini'], visione: ['gemini', 'groq'],
    // v0.54 (BP3 §2, imbuto livello 2): micro-spiegazione ≤350 token, solo fascia veloce
    micro: ['gemini', 'groq'] };
  /** 07/12: corpo di un 503 che dichiara il sovraccarico (non elaborato: RFC 9110 §15.6.4; Gemini «high demand», stato UNAVAILABLE). */
  const SOVRACCARICO = /high demand|overloaded|"UNAVAILABLE"/i;
  // 13/12 (giro U-082): lyria (musica) e nano-banana (immagini) stanno nell'elenco di Gemini e prendevano il posto del revisore («pro»)
  const ESCLUSI = /guard|whisper|tts|orpheus|playai|embed|imagen|veo|image|audio|live|aqa|learnlm|compound|moderation|ocr|rerank|lyria|banana/i;
  const versione = (id: string) => { const m = /(\d+(?:\.\d+)?)/.exec(id.replace(/^.*\//, '')); return m ? parseFloat(m[1]) : 0; };
  const instabile = (id: string) => /preview|exp/i.test(id);
  /** ID dei modelli di /models. 12/12: un gateway elenca anche modelli a pagamento e lo dichiara → esclusi (l'app usa solo quote gratuite):
   *  access.available false (piano o credito richiesto: il 403 bloccava la chiave) o un prezzo > 0 (Requesty sceglieva
   *  gemini-flash a 0,75 $/M: credito speso). Prezzo come input_price/output_price o pricing {input, output | prompt, completion}. */
  const aPagamento = (x: any) => { const p = x.pricing && !Array.isArray(x.pricing) ? x.pricing : {};
    return (x.access && x.access.available === false) || [x.input_price, x.output_price, p.input, p.output, p.prompt, p.completion].some(n => +n > 0); };
  /** Strict Privacy anche per modello: un elenco che dichiara data_used_for_training (era Requesty) → con l'opzione attiva quel modello resta fuori. */
  const idModelli = (j: any): string[] => ((j.data || j.models || []) as any[]).filter(x => x && !aPagamento(x) && !(x.data_used_for_training === true && opzioni().strictPrivacy))
    .map(x => String(x.id || x.name || '').replace(/^models\//, '')).filter(Boolean);
  /** Sceglie fino a 3 modelli per il ruolo, nell'ordine dei pattern; a parità la versione più alta. */
  function scegli(p: Prov, r: Ruolo, lista: string[] | null): string[] {
    const pat = PATTERN[p][r]; if (!pat) return [];
    if (!lista || !lista.length) return (RISERVA[p][r] || []).slice();
    const gruppi: string[][] = [];
    for (const re of pat) {
      let c = lista.filter(m => re.test(m) && !ESCLUSI.test(m) && !gruppi.some(g => g.includes(m)));
      if (!(p === 'groq' && r === 'visione') && c.some(m => !instabile(m))) c = c.filter(m => !instabile(m));
      c.sort((a, b) => versione(b) - versione(a) || a.length - b.length);
      if (c.length) gruppi.push(c);
    }
    // 07/12: al massimo 3 modelli, ma ogni pattern del ruolo ne porta almeno uno (prima 4 «flash-lite» di Gemini riempivano i 3 posti
    // e «genera» non arrivava mai a «flash»: con flash-lite sovraccarico il quiz si fermava). L'ordine di preferenza resta quello dei pattern.
    let resto = 3 - gruppi.length; const out: string[] = [];
    for (const g of gruppi) { const extra = g.slice(1, 1 + Math.max(0, resto)); out.push(g[0], ...extra); resto -= extra.length; }
    return out.slice(0, 3);
  }
  const disp: Record<string, { t: number; m: string[] } | undefined> = {};
  const ko: Record<string, number> = {};   // U-155 (R16): rete che non risponde a /models (non un 429) → niente nuova richiesta per 2 minuti con quella chiave
  async function disponibili(p: Prov | boolean): Promise<string[] | null> {
    if (typeof p === 'boolean') p = p ? 'gemini' : 'groq';
    const k = chiave(p); if (!k) return [];
    const pv = opzioni().strictPrivacy ? ':p' : '';   // 12/12: elenco filtrato anche per privacy → memoria separata se l'opzione cambia
    const ch = p + ':' + k.slice(-6) + pv, cl = (p === 'gemini' ? 'g' : p === 'groq' ? 'q' : p) + ':' + k.slice(-6) + pv;
    const c = disp[ch] || (() => { try { return JSON.parse(ls('imc-modelli-' + cl) || 'null'); } catch (_) { return null; } })();
    if (c && Date.now() - c.t < 12 * 36e5) return c.m;
    if (Date.now() - (ko[ch] || 0) < 12e4) return c ? c.m : null;
    try {
      const r = await richiesta(p, '/models', k, undefined);
      if (!r.ok) return c ? c.m : null;   // anche scaduto: meglio di niente (un 429 passa: il prossimo tentativo può riuscire)
      const j = await leggiJson(r); const m = idModelli(j);
      const v = { t: Date.now(), m }; disp[ch] = v; try { localStorage.setItem('imc-modelli-' + cl, JSON.stringify(v)); } catch (_) { /* */ }
      return m;
    } catch (_) { ko[ch] = Date.now(); return c ? c.m : null; }
  }
  /** Le chiavi Gemini nuove (prefisso «AQ.», oltre alle vecchie «AIza») si accettano tutte: provo Bearer e, se rifiutato, l'intestazione x-goog-api-key. */
  type Tempi = { primoByte: number; risposta: number; totale: number; base?: number; perToken?: number };
  // 21/12 (voce 4, scelta dell'utente): Gemini muto si lascia dopo `base` + `perToken` per ogni token d'uscita chiesto, mai oltre `primoByte` (il limite di prima).
  // Senza streaming il primo byte arriva a generazione finita: 20 s uguali per tutto taglierebbero risposte lunghe e valide, con la quota già spesa.
  // Numeri: mediane pubbliche di Artificial Analysis per i Flash 3.5 (10–17 s col ragionamento prima della risposta, poi 160–340 token/s): 1 s ogni 160 token. Non sono misure nostre.
  const TEMPI: Record<Prov, Tempi> = {
    groq: { primoByte: 30000, risposta: 90000, totale: 120000 }, gemini: { primoByte: 45000, risposta: 120000, totale: 165000, base: 20000, perToken: 6.25 },
  };
  const tempi: Record<Prov, Tempi> = Object.fromEntries(PROVS.map(p => [p, { ...TEMPI[p] }])) as Record<Prov, Tempi>;
  const metaRisposta = new WeakMap<Response, { p: Prov; m: string; iniziata: number; ac: AbortController; t: Tempi; post: boolean; v: number }>();
  function impostaTimeout(p: Prov, v: Partial<Tempi>): void {
    if (!eProv(p)) return; const t = tempi[p];
    for (const n of ['primoByte', 'risposta', 'totale', 'base', 'perToken'] as (keyof Tempi)[]) if (Number.isFinite(v[n]) && Number(v[n]) > 0) t[n] = n === 'perToken' ? Number(v[n]) : Math.max(10, Number(v[n]));
  }
  /** 11/12 (iPad, schermo spento a metà lotto): una richiesta rotta o scaduta mentre la pagina era nascosta è «sospesa»: la rete l'ha
   *  tolta il sistema, non il fornitore. Non mette in pausa il fornitore, non conta come blocco CORS e passa aspettando. */
  let nascoste = 0;
  if (typeof document !== 'undefined') document.addEventListener('visibilitychange', () => { if (document.hidden) nascoste++; });
  const sospesa = (v: number, fase: string) => document.hidden || nascoste !== v ? 'sospesa' : fase;
  async function fetchTemporizzato(p: Prov, m: string, url: string, op: RequestInit, uscita: number): Promise<Response> {
    const ac = new AbortController(), t = tempi[p], iniziata = Date.now(), post = op.method === 'POST', v = nascoste; let fase = 'timeout_primo_byte';
    const primo = t.base ? Math.min(t.primoByte, t.base + uscita * (t.perToken || 0)) : t.primoByte;
    const ms = Math.min(primo, t.totale), timer = setTimeout(() => { fase = t.totale <= primo ? 'timeout_totale' : 'timeout_primo_byte'; ac.abort(); }, ms);
    try {
      const r = await fetch(url, { ...op, signal: ac.signal }); clearTimeout(timer); metaRisposta.set(r, { p, m, iniziata, ac, t: { ...t }, post, v }); return r;
    } catch (x) {
      clearTimeout(timer); if (ac.signal.aborted) throw erroreIncerto(p, m, sospesa(v, fase), post);
      throw erroreIncerto(p, m, sospesa(v, navigator.onLine === false ? 'offline' : 'errore_rete'), post, x);
    }
  }
  /** Corpo JSON della risposta. Lo streaming SSE (D3, 07/12) serviva solo a Cohere ed è uscito con lui il 13/12. */
  const corpoJson = (res: Response): Promise<any> => res.json();
  async function leggiJson(res: Response): Promise<any> {
    const x = metaRisposta.get(res); if (!x) return corpoJson(res);
    const rimasto = x.t.totale - (Date.now() - x.iniziata), ms = Math.min(x.t.risposta, rimasto);
    if (ms <= 0) { x.ac.abort(); throw erroreIncerto(x.p, x.m, sospesa(x.v, 'timeout_totale'), x.post); }
    let timer = 0;
    try {
      return await Promise.race([corpoJson(res), new Promise((_, no) => { timer = window.setTimeout(() => { x.ac.abort(); no(erroreIncerto(x.p, x.m, sospesa(x.v, x.t.risposta <= rimasto ? 'timeout_risposta' : 'timeout_totale'), x.post)); }, ms); })]);
    } finally { clearTimeout(timer); }
  }
  /** Richiesta con timeout al primo byte (`uscita` = token chiesti: allungano l'attesa di Gemini); la lettura del corpo è temporizzata da `leggiJson`. */
  async function richiesta(p: Prov, perc: string, k: string, corpo?: any, m = '', uscita = 0): Promise<Response> {
    const gem = p === 'gemini', base = BASE[p], form = typeof FormData !== 'undefined' && corpo instanceof FormData;
    const tipo: Record<string, string> = corpo && !form ? { 'Content-Type': 'application/json' } : {};
    const op: RequestInit = { method: corpo ? 'POST' : 'GET', headers: { Authorization: 'Bearer ' + k, ...tipo }, body: corpo ? (form ? corpo : JSON.stringify(corpo)) : undefined };
    let r = await fetchTemporizzato(p, m, base + perc, op, uscita);
    if (gem && (r.status === 401 || r.status === 403)) {
      // 23/12 (D-9): niente terzo tentativo con la chiave nell'indirizzo, che resta scritta nei registri di chi sta in mezzo
      const r2 = await fetchTemporizzato(p, m, base + perc, { ...op, headers: { 'x-goog-api-key': k, ...tipo } }, uscita);
      if (r2.ok || r2.status === 429) return r2;
    }
    return r;
  }
  /** v0.52 (BP2 §2): con un archetipo disciplinare i fornitori del ruolo si riordinano secondo la sua catena preferita
   *  (solo quelli che il gateway conosce; gli altri restano dopo, nell'ordine di sempre). Senza archetipo nulla cambia. */
  function ordinePerArchetipo(lista: Prov[], archetipo?: string): Prov[] {
    const pref = archetipo ? Dominio.catenaPreferita(archetipo) : [];
    if (!pref.length) return lista;
    const pos = (p: Prov) => { const i = pref.indexOf(p); return i < 0 ? pref.length : i; };
    return lista.map((p, i) => ({ p, i })).sort((x, y) => pos(x.p) - pos(y.p) || x.i - y.i).map(x => x.p);
  }
  const provDi = new Map<string, Prov>();   // E1: modello → fornitore, per sapere quale fornitore ha generato (`evita`)
  async function catena(r: Ruolo, evita?: string, archetipo?: string): Promise<Fornitore[]> {
    const priv = !!opzioni().strictPrivacy;   // v0.51: con Strict Privacy si saltano i fornitori che addestrano sui dati gratuiti
    const provs = ordinePerArchetipo(CATENA[r], archetipo).filter(p => chiave(p) && !(priv && PROVIDER_FREE_QUOTAS[p].trainsOnFreeTier));
    const out: Fornitore[] = [];
    // 07/12: con 2+ fornitori il revisore non scende al modello piccolo (gpt-oss-20b dava esiti incompleti → 0 pronte): rivede un altro fornitore.
    // Con la sola Groq resta il 20b (decisione dell'utente: chi ha una chiave sola ha comunque i quiz; la linea guida ne misura la resa).
    // 09/12 (collaudo della coda, 3 giri): anche in scrittura il 20b ha dato 0 pronte su 80 richieste (28 lotti, ~43 s a chiamata)
    const piccolo = (m: string) => (r === 'revisiona' || r === 'genera') && provs.length > 1 && /-20b/.test(m);
    // 10/12 notte (collaudo: hydrogen, 3.8-flash e 3.7-flash in 429 «PerDay» occupavano i 3 posti del revisore Gemini mentre 3.6 e 3.5-flash rispondevano):
    // un modello fermo per più di 10 minuti non occupa un posto; se sono tutti fermi resta l'elenco intero (l'errore dice quando riprovare)
    const fermo = (p: Prov, m: string) => Math.max((RM[p + ':' + m] || { finoA: 0 }).finoA, contatori(quota(p, m).id).finoA) - Date.now() > 10 * 6e4;
    const vivi = (p: Prov, l: string[] | null) => { const v = l && l.filter(m => !fermo(p, m)); return v && v.length ? v : l; };
    // 15/12 (CI rossa dopo il ritiro di Cohere, scelta dell'utente): con 2 fornitori, se ha scritto il 120b l'unico revisore era Gemini flash
    // (5 richieste/min, 20/giorno); con Gemini sovraccarico, muto o a fine quota la coda restava ferma, mentre con la sola Groq andava avanti.
    // Il revisore piccolo resta in fondo come riserva: `invia` lo prova solo quando gli altri non hanno risposto e non conviene aspettarli.
    const riserva: Fornitore[] = [];
    for (const p of provs) for (const m of scegli(p, r, vivi(p, await disponibili(p)))) { provDi.set(m, p); if (m === evita) continue;
      const f = { nome: NOMI[p] + ' ' + m.replace(/^.*\//, ''), prov: p, modello: m, gem: p === 'gemini' };
      if (!piccolo(m)) out.push(f); else if (r === 'revisiona') riserva.push({ ...f, riserva: true }); }
    return out.concat(riserva);
  }

  // v0.45 (BP1 §4.6) → v0.57 (A15): il parser è uno solo, in 01-json.ts.
  const parseJsonSicuro = (raw: string) => JsonAI.parseSicuro(raw);
  const json = parseJsonSicuro;
  /** Accorcia i messaggi di testo più lunghi finché il totale sta sotto `lim` caratteri (i brevi restano interi; immagini intatte). */
  function accorcia<T extends { content: any }>(msgs: T[], lim: number): T[] {
    const len = (x: T) => typeof x.content === 'string' ? x.content.length : 0;
    const tot = msgs.reduce((s, x) => s + len(x), 0); if (tot <= lim) return msgs;
    const out = msgs.slice(); let eccesso = tot - lim + 30;
    while (eccesso > 0) {
      let i = 0; for (let k = 1; k < out.length; k++) if (len(out[k]) > len(out[i])) i = k;
      const c = out[i].content; if (typeof c !== 'string') break;
      const taglio = Math.min(eccesso, c.length - 200); if (taglio <= 0) break;
      out[i] = { ...out[i], content: c.slice(0, c.length - taglio) + '\n[…testo accorciato…]' }; eccesso -= taglio;
    }
    return out;
  }
  // ---- Router (BP1 §4.4–4.5, v0.47) ----
  /** Limiti di partenza (token/minuto e contesto); `tpm` si aggiorna dalle intestazioni x-ratelimit-limit-tokens e dopo un 413. */
  const LIMITI: Record<Prov, { tpm: number; ctx: number }> = {
    groq: { tpm: 8000, ctx: 131072 }, gemini: { tpm: 250000, ctx: 1e6 } };
  /** Token di risposta attesi per ruolo: contano solo nel budget (non si inviano: i token di ragionamento li consumerebbero). */
  const TOK_DOMANDA = 650;   // stima d'uscita per una domanda di quiz con spiegazione (coda e attesa di Gemini)
  const USCITA: Record<Ruolo, number> = { genera: 1500, revisiona: 1000, veloce: 500, visione: 4096, lungo: 3000, micro: 350 };

  // ---- Quote dei piani gratuiti e contatori locali (BP1 §11, v0.51) ----
  /** `rpd` assente = nessun tetto di richieste al giorno; `tpd` = token al giorno. */
  type Quota = { rpm: number; rpd?: number; tpm?: number; tpd?: number };
  /** `potenziata`: quota più alta se l'utente ha attivato l'opzione indicata (era usata per xkiro verificato con Telegram). */
  type QuotaProv = { base: Quota; perModello?: boolean; modelli?: { re: RegExp; q: Quota }[]; trainsOnFreeTier?: boolean; potenziata?: { opz: keyof OpzIA; q: Quota } };
  /** Limiti gratuiti noti. `perModello`: la quota è di ogni modello (Gemini, Groq), altrimenti dell'intero account.
   *  Il router si ferma a `SOGLIA` (85%) e passa al fornitore seguente; il resto si usa solo se non c'è alternativa. */
  const PROVIDER_FREE_QUOTAS: Record<Prov, QuotaProv> = {
    // R6 (U-041, decisione D6): sul piano gratuito Google usa prompt e risposte per migliorare i suoi prodotti → Strict Privacy lo esclude
    gemini: { perModello: true, trainsOnFreeTier: true, base: { rpm: 5, rpd: 20, tpm: 250000 }, modelli: [
      { re: /flash-lite/, q: { rpm: 12, rpd: 500, tpm: 250000 } }, { re: /flash/, q: { rpm: 5, rpd: 20, tpm: 250000 } }] },
    // 07/12 (D4): gpt-oss ha anche 200.000 token al giorno per modello: 120b misurato (429 «TPD: Limit 200000»), 20b dalla tabella di Groq, non misurato
    groq: { perModello: true, base: { rpm: 30, rpd: 1000 }, modelli: [
      { re: /gpt-oss-(120|20)b/, q: { rpm: 30, rpd: 1000, tpd: 200000 } }, { re: /8b-instant/, q: { rpm: 30, rpd: 14400 } }, { re: /70b-versatile/, q: { rpm: 30, rpd: 1000 } }, { re: /whisper/, q: { rpm: 20, rpd: 2000 } }] },
  };
  const SOGLIA = 0.85;
  /** Opzioni AI del dispositivo: Strict Privacy (salta i fornitori con `trainsOnFreeTier` e i modelli che dichiarano l'addestramento sui dati). */
  type OpzIA = { strictPrivacy?: boolean };
  const OPZ_NOTE: (keyof OpzIA)[] = ['strictPrivacy'];
  const KO = 'imc-ai-opzioni', KU = 'imc-ai-uso';
  /** Solo le opzioni note (v0.53: es. `openrouterHasCredits10Usd`, 12/12 `xkiroTelegramVerified` salvate da versioni vecchie si ignorano). */
  function opzioni(): OpzIA {
    try { const j = JSON.parse(ls(KO) || '{}'), o: OpzIA = {}; if (j && typeof j === 'object') for (const n of OPZ_NOTE) if (j[n] === true) o[n] = true; return o; } catch (_) { return {}; }
  }
  function impostaOpzione(n: keyof OpzIA, v: boolean): void {
    const o = opzioni(); if (v) o[n] = true; else delete o[n];
    lsScrivi(KO, Object.keys(o).length ? JSON.stringify(o) : '');
  }
  /** Quota e chiave dei contatori per «fornitore:modello» (o solo «fornitore» se la quota è dell'account). */
  function quota(p: Prov, m: string): { id: string; q: Quota } {
    const Q = PROVIDER_FREE_QUOTAS[p], x = Q.modelli && Q.modelli.find(e => e.re.test(m));
    const q = Q.potenziata && opzioni()[Q.potenziata.opz] ? Q.potenziata.q : x ? x.q : Q.base;
    return { id: Q.perModello ? p + ':' + m : p, q };
  }
  // Contatori a finestra mobile, salvati in localStorage['imc-ai-uso'] = { id: { g: giorno, n: richieste oggi, w: [[ora, token]…] ultimi 60 s, q?: pausa fino a } }
  type Uso = { g: string; n: number; w: [number, number][]; q?: number; t?: number };   // t = token di oggi (per `tpd`)
  const giorno = (t: number) => { const d = new Date(t); return d.getFullYear() + '-' + (d.getMonth() + 1) + '-' + d.getDate(); };
  const mezzanotte = () => { const d = new Date(Date.now()); d.setHours(24, 0, 0, 0); return d.getTime(); };
  const meseNuovo = () => { const d = new Date(Date.now()); return new Date(d.getFullYear(), d.getMonth() + 1, 1).getTime(); };
  function tuttoUso(): Record<string, Uso> { try { const j = JSON.parse(ls(KU) || '{}'); return j && typeof j === 'object' ? j : {}; } catch (_) { return {}; } }
  function contatori(id: string): { rpm60s: number; tpm60s: number; rpdToday: number; tpdToday: number; finoA: number } {
    const ora = Date.now(), u = tuttoUso()[id], w = u && Array.isArray(u.w) ? u.w.filter(x => ora - x[0] < 6e4) : [], oggi = !!u && u.g === giorno(ora);
    return { rpm60s: w.length, tpm60s: w.reduce((s, x) => s + (x[1] || 0), 0), rpdToday: oggi ? u.n || 0 : 0, tpdToday: oggi ? u.t || 0 : 0, finoA: u && u.q && u.q > ora ? u.q : 0 };
  }
  function aggiornaUso(id: string, f: (u: Uso) => void): void {
    const tutto = tuttoUso(), ora = Date.now(), g = giorno(ora), v = tutto[id];
    const u: Uso = v && v.g === g ? { ...v, w: (Array.isArray(v.w) ? v.w : []).filter(x => ora - x[0] < 6e4) } : { g, n: 0, w: [] };
    if (v && v.q && v.q > ora) u.q = v.q; else delete u.q;
    f(u); tutto[id] = u;
    for (const k of Object.keys(tutto)) { const x = tutto[k]; if ((x.g !== g && !(x.q && x.q > ora)) || RITIRATI.includes(k.split(':')[0])) delete tutto[k]; }   // via i giorni passati e i fornitori ritirati
    lsScrivi(KU, JSON.stringify(tutto));
  }
  /** Vero se la prossima richiesta porterebbe un contatore oltre `lim` (0,85 = soglia di guardia; 1 = limite vero). */
  function quotaPiena(p: Prov, m: string, tok: number, lim = SOGLIA): boolean {
    const { id, q } = quota(p, m), c = contatori(id);
    return c.rpm60s + 1 > q.rpm * lim || (!!q.rpd && c.rpdToday + 1 > q.rpd * lim) || (!!q.tpm && c.tpm60s + tok > q.tpm * lim) || (!!q.tpd && c.tpdToday + tok > q.tpd * lim);
  }
  /** Intestazioni di limite lette solo se esistono (`get(...) !== null`): via CORS molti fornitori non le espongono
   *  e allora valgono i contatori locali. Durate in millisecondi. */
  function parseRateLimitInfo(res: Response): { remainingRequests?: number; remainingTokens?: number; limitTokens?: number; resetRequests?: number; resetTokens?: number; retryAfter?: number } {
    const g = (n: string): string | null => { try { return res.headers.get(n); } catch (_) { return null; } };
    const num = (n: string) => { const v = g(n); if (v === null) return undefined; const x = parseInt(v, 10); return isNaN(x) ? undefined : x; };
    const tempo = (n: string) => { const v = g(n); return v === null ? undefined : dur(v); };
    return { remainingRequests: num('x-ratelimit-remaining-requests'), remainingTokens: num('x-ratelimit-remaining-tokens'), limitTokens: num('x-ratelimit-limit-tokens'),
      resetRequests: tempo('x-ratelimit-reset-requests'), resetTokens: tempo('x-ratelimit-reset-tokens'), retryAfter: tempo('retry-after') };
  }
  /** Attesa scritta nel corpo di un 429: `retryDelay` di Gemini (error.details[].retryDelay, es. «37s», anche nella forma ad array) oppure,
   *  07/12 (D4), «Please try again in 7m12.48s» nel messaggio di Groq (via CORS l'intestazione retry-after spesso non si legge). */
  function ritardoCorpo(j: any): number {
    const e = Array.isArray(j) ? j[0] && j[0].error : j && j.error, d = e && Array.isArray(e.details) ? e.details : [];
    for (const x of d) if (x && x.retryDelay) return dur(String(x.retryDelay));
    const m = /try again in\s+((?:\d+(?:\.\d+)?(?:ms|h|m|s))+)/i.exec(String(e && e.message || ''));
    return m ? dur(m[1]) : 0;
  }
  /** 07/12 (D4): uso del giorno dichiarato nel corpo del 429 («tokens per day (TPD): Limit 200000, Used 198765»; idem RPD). */
  function usoCorpo(j: any): { tpd?: number; rpd?: number } {
    const e = Array.isArray(j) ? j[0] && j[0].error : j && j.error, t = String(e && e.message || ''), o: { tpd?: number; rpd?: number } = {};
    for (const x of t.matchAll(/\((TPD|RPD)\):\s*Limit\s+\d+,\s*Used\s+(\d+)/gi)) o[x[1].toLowerCase() as 'tpd' | 'rpd'] = parseInt(x[2], 10);
    return o;
  }
  type StatoM = { finoA: number; k: number; tpm: number; rest?: { tok: number; finoA: number }; giu?: number };   // giu: fermo perché non risponde (503 di sovraccarico, timeout), non per quota
  let RM: Record<string, StatoM> = {};                                  // per «fornitore:modello»
  let RP: Partial<Record<Prov, { finoA: number; motivo: string }>> = {};   // pausa dell'intero fornitore
  /** U-210 (09/12): fetch rifiutati di fila per fornitore. Un fornitore senza CORS (era xkiro: preflight 404, 401 senza intestazioni) dal browser
   *  dà solo «errore di rete», che passava per transitorio e si ritentava ogni minuto: dal secondo di fila è un blocco, in pausa 5 min, poi 6 h. Tornata la rete, si riprova subito. */
  let RETE: Partial<Record<Prov, number>> = {};
  const BLOCCO = 'non raggiungibile da questo browser (blocco CORS o chiave rifiutata)';
  const AVVISO_BLOCCO = 'L\'AI non è raggiungibile da questo browser (blocco CORS o chiave rifiutata): controlla la chiave in Altro › Studio e AI › Spiegazioni AI o toglila.';
  const erroreBlocco = (coda = '') => Object.assign(new Error(AVVISO_BLOCCO + coda), { bloccoRete: true });   // la coda quiz lo mette in pausa, non lo rimanda
  /** U-210: ogni fornitore con chiave è rifiutato (chiave non valida) o bloccato dal browser: aspettare non serve. */
  function soloBloccati(): boolean {
    const ora = Date.now(), con = PROVS.filter(p => chiave(p));
    return con.length > 0 && con.every(p => (NO[p] && NO[p] === impronta(chiave(p))) || (!!RP[p] && RP[p]!.motivo === BLOCCO && RP[p]!.finoA > ora));
  }
  if (typeof addEventListener === 'function') addEventListener('online', () => { RETE = {}; for (const p of PROVS) if (RP[p] && RP[p]!.motivo === BLOCCO) delete RP[p]; });
  let NO: Partial<Record<Prov, string>> = {};                            // impronta della chiave rifiutata
  type Diag = { modello: string | null; aggiornatoIl: number | null; ultimoSuccessoIl: number | null; ripristinoIl: number | null; ultimoErroreHttp: number | null; ultimoErroreRete: string | null; ultimoFailover: string | null; misurata: number | null };
  const diag = Object.fromEntries(PROVS.map(p => [p, { modello: null, aggiornatoIl: null, ultimoSuccessoIl: null, ripristinoIl: null, ultimoErroreHttp: null, ultimoErroreRete: null, ultimoFailover: null, misurata: null }])) as Record<Prov, Diag>;
  type Passaggio = { quando: number; da: string; a: string; motivo: string };
  let passaggi: Passaggio[] = [], providerAttivo: Prov | null = null;
  const notificaDiag = (p?: Prov) => { if (p) diag[p].aggiornatoIl = Date.now(); try { window.dispatchEvent(new CustomEvent('imc-ai-diagnostica')); } catch (_) { /* */ } };
  function erroreIncerto(p: Prov, m: string, fase: string, incerto: boolean, causa?: unknown): Error {
    const e: any = new Error((incerto ? 'Esito incerto: ' : '') + (fase.startsWith('timeout') ? 'timeout della richiesta AI' : fase === 'offline' ? 'dispositivo offline' : fase === 'sospesa' ? 'richiesta interrotta con l\'app in sottofondo' : fase === 'risposta_malformata' ? 'risposta malformata' : 'errore di rete (causa non determinata)'));
    e.fase = fase; e.consumoIncerto = incerto; e.causa = causa; const d = diag[p]; d.modello = m || d.modello; d.ultimoErroreRete = fase; notificaDiag(p); return e;
  }
  function registraFailover(da: Fornitore, a: Fornitore, motivo: string): void {
    const x = { quando: Date.now(), da: da.prov + ':' + da.modello, a: a.prov + ':' + a.modello, motivo };
    passaggi.push(x); if (passaggi.length > 12) passaggi.shift(); diag[da.prov].ultimoFailover = motivo; diag[a.prov].ultimoFailover = motivo; notificaDiag(da.prov); notificaDiag(a.prov);
  }
  const impronta = (k: string) => k.slice(-6) + k.length;
  function sm(p: Prov, m: string): StatoM { const id = p + ':' + m; return RM[id] || (RM[id] = { finoA: 0, k: 0, tpm: LIMITI[p].tpm }); }
  function azzera(p?: Prov): void {
    if (!p) { for (const k of Object.keys(ko)) delete ko[k]; qual = {}; RM = {}; RP = {}; NO = {}; RETE = {}; passaggi = []; providerAttivo = null; conteggi = {}; erroriSessione = 0; ultimaRipresa = ''; saltatiLunghi = 0; for (const x of PROVS) delete credito[x]; for (const x of PROVS) Object.assign(diag[x], { modello: null, aggiornatoIl: null, ultimoSuccessoIl: null, ripristinoIl: null, ultimoErroreHttp: null, ultimoErroreRete: null, ultimoFailover: null, misurata: null }); lsScrivi(KU, ''); lsScrivi(KS, ''); return; }   // azzeramento completo: anche i contatori
    delete RP[p]; delete NO[p]; delete RETE[p]; for (const k of Object.keys(RM)) if (k.startsWith(p + ':')) delete RM[k];
    for (const k of Object.keys(ko)) if (k.startsWith(p + ':')) delete ko[k];   // U-155: chiave nuova, si riprova subito
    const t = tuttoUso(); let c = false;   // chiave nuova: via le pause salvate (i conteggi restano)
    for (const k of Object.keys(t)) if ((k === p || k.startsWith(p + ':')) && t[k].q) { delete t[k].q; c = true; }
    if (c) lsScrivi(KU, JSON.stringify(t));
  }
  /** Stima: 3,5 caratteri per token; delle immagini conta solo il testo. */
  const stimaTok = (msgs: Msg[]) => Math.ceil(msgs.reduce((s, x) => s + (typeof x.content === 'string' ? x.content.length
    : Array.isArray(x.content) ? x.content.reduce((a: number, c: any) => a + (c && typeof c.text === 'string' ? c.text.length : 0), 0) : 0), 0) / 3.5);
  /** 11/12: token veri ÷ stimati per «fornitore:modello», imparato dal 413 (≥ 1; resta anche con una chiave nuova: è del tokenizzatore). */
  const KS = 'imc-ai-scala', scale = (): Record<string, number> => { try { return JSON.parse(ls(KS) || '{}') || {}; } catch (_) { return {}; } };
  const scala = (p: Prov, m: string) => Math.max(1, +scale()[p + ':' + m] || 1);
  const budget = (p: Prov, m: string, out: number) => Math.floor((Math.min(LIMITI[p].ctx, Math.floor(0.7 * sm(p, m).tpm)) - out) / scala(p, m));
  /** Budget d'ingresso del provider/modello indicato; include solo i messaggi, non l'output. */
  const budgetCaratteriPrudente = (out: number, p: Prov, m = '') => Math.max(0, Math.floor((Math.min(LIMITI[p].ctx, Math.floor(0.7 * (m ? sm(p, m).tpm : LIMITI[p].tpm))) - out) * 3.5 / scala(p, m)));
  function budgetIngressoDisponibile(p: Prov, m: string, out: number, lim = SOGLIA): number {
    const { id, q } = quota(p, m), c = contatori(id), s = sm(p, m); let n = budget(p, m, out);
    if (q.tpm) n = Math.min(n, Math.floor(q.tpm * lim) - c.tpm60s - out);
    if (q.tpd) n = Math.min(n, Math.floor(q.tpd * lim) - c.tpdToday - out);
    if (s.rest && s.rest.finoA > Date.now()) n = Math.min(n, s.rest.tok - out);
    return Math.max(0, n);
  }
  // ---- E1 (05/12/2026): rotazione pesata sulla quota residua ----
  /** Ruoli a rotazione: i quiz (generatore e revisore) e i testi lunghi. Gli altri (assistente, visione, micro) restano in ordine fisso:
   *  lì contano la latenza e le capacità del modello, non la quota. */
  const ROTANTI: Ruolo[] = ['genera', 'revisiona'];
  /** Turno pesato «smooth» (come nei bilanciatori di carico): a ogni richiesta ogni fornitore candidato accumula il proprio peso
   *  (quota residua 0,05–1), parte quello con più credito e chi risponde paga la somma dei pesi. Con le quote piene è un giro a turno;
   *  un fornitore vicino al limite riceve meno richieste invece di essere usato fino al blocco. Stato solo in memoria. */
  const credito: Partial<Record<Prov, number>> = {};
  /** E3 (05/12/2026): qualità misurata per ruolo+fornitore = SLI (domande che passano i controlli ÷ valutate), stima bayesiana con a priori 0,75
   *  (3 buone su 4 finte): pochi campioni non spostano il peso. Error budget: con ≥ 8 campioni e tasso < 0,3 il fornitore resta solo di riserva. */
  let qual: Record<string, { a: number; n: number }> = {};
  function segnalaQualita(r: Ruolo, p: Prov, buone: number, totali: number): void { if (!eProv(p) || !(totali > 0)) return; const x = qual[r + ':' + p] || (qual[r + ':' + p] = { a: 0, n: 0 }); x.a += buone; x.n += totali; }
  const tassoQ = (r: Ruolo | undefined, p: Prov) => { const x = r && qual[r + ':' + p]; return x ? (x.a + 3) / (x.n + 4) : 0.75; };
  const campioni = (r: Ruolo | undefined, p: Prov) => { const x = r && qual[r + ':' + p]; return x ? x.n : 0; };
  const sottoBudget = (r: Ruolo | undefined, p: Prov) => (r === 'genera' || r === 'revisiona') && campioni(r, p) >= 8 && tassoQ(r, p) < 0.3;
  /** SLO della generazione (checklist #63): almeno il 90% delle domande scritte passa i controlli. `sottoSlo` con ≥ 10 campioni. */
  const SLO_QUALITA = 0.9;
  function sli(): { buone: number; totali: number; sottoSlo: boolean } {
    let buone = 0, totali = 0; for (const p of PROVS) { const x = qual['genera:' + p]; if (x) { buone += x.a; totali += x.n; } }
    return { buone, totali, sottoSlo: totali >= 10 && buone / totali < SLO_QUALITA };
  }
  /** SLI per la riga di diagnostica e la coda: domande valide ÷ valutate per fornitore (ruolo «genera»). */
  function qualita(): { prov: Prov; buone: number; totali: number; escluso: boolean }[] {
    return PROVS.filter(p => qual['genera:' + p]).map(p => ({ prov: p, buone: qual['genera:' + p].a, totali: qual['genera:' + p].n, escluso: sottoBudget('genera', p) }));
  }
  /** Peso = quota residua (richieste e token già usati), indipendente dalla richiesta: così `pianificaBudgetCaratteri` e `invia` vedono lo stesso turno. */
  function residuo(p: Prov, m: string): number {
    const { id, q } = quota(p, m), c = contatori(id), fr = [1 - c.rpm60s / (q.rpm * SOGLIA)];
    if (q.rpd) fr.push(1 - c.rpdToday / (q.rpd * SOGLIA));   // fornitori ancora intatti a pari peso: vince l'ordine della catena (e dell'archetipo)
    if (q.tpm) fr.push(1 - c.tpm60s / (q.tpm * SOGLIA));
    if (q.tpd) fr.push(1 - c.tpdToday / (q.tpd * SOGLIA));
    return Math.max(0.05, Math.min(1, ...fr));
  }
  /** Ordina i candidati per turno: fornitore con più credito prima, i suoi modelli nell'ordine dei pattern; `evitaProv` (chi ha generato) in fondo.
   *  `turno`: registra l'accumulo (richiesta vera); senza, è solo un'anteprima (pianificazione del budget). */
  function ordina(forn: Fornitore[], evitaProv?: Prov, turno = false, ruolo?: Ruolo): { forn: Fornitore[]; pesi: Partial<Record<Prov, number>> } {
    const provs = Array.from(new Set(forn.map(f => f.prov))), pesi: Partial<Record<Prov, number>> = {};
    for (const p of provs) pesi[p] = Math.max(0.02, residuo(p, forn.find(f => f.prov === p)!.modello) * Math.pow(tassoQ(ruolo, p) / 0.75, 2));   // E3: peso × qualità²
    const cr = (p: Prov) => (credito[p] || 0) + pesi[p]!, ultimo = (p: Prov) => p === evitaProv || sottoBudget(ruolo, p) ? 1 : 0;   // E3: fornitore fuori budget di qualità → solo riserva
    const ord = provs.map((p, i) => ({ p, i })).sort((a, b) => ultimo(a.p) - ultimo(b.p) || cr(b.p) - cr(a.p) || a.i - b.i).map(x => x.p);
    if (turno) for (const p of provs) credito[p] = Math.max(-5, Math.min(5, cr(p)));
    return { forn: ord.flatMap(p => forn.filter(f => f.prov === p)), pesi };
  }
  /** Chi ha risposto paga il giro (somma dei pesi dei candidati). */
  function paga(p: Prov, pesi: Partial<Record<Prov, number>>): void {
    const tot = Object.values(pesi).reduce((s, x) => s + (x || 0), 0); credito[p] = Math.max(-5, (credito[p] || 0) - tot);
  }
  // Riga di diagnostica (E1): risposte per fornitore, errori superati e ultimo passaggio, in questa sessione.
  let conteggi: Partial<Record<Prov, number>> = {}, erroriSessione = 0, ultimaRipresa = '', saltatiLunghi = 0;
  function rigaDiagnostica(): string {
    const parti = PROVS.filter(p => conteggi[p]).sort((a, b) => conteggi[b]! - conteggi[a]!).map(p => NOMI[p] + ' ' + conteggi[p]);
    // E3: non sono domande perse, sono tentativi che il failover ha già superato
    if (erroriSessione) parti.push(erroriSessione + (erroriSessione === 1 ? ' tentativo fallito' : ' tentativi falliti') + (ultimaRipresa ? ' → ripresa su ' + ultimaRipresa : ''));
    const q = sli(); if (q.totali) parti.push('domande valide ' + q.buone + '/' + q.totali + ' (' + Math.round(100 * q.buone / q.totali) + '%)');
    for (const x of qualita().filter(x => x.escluso)) parti.push(NOMI[x.prov] + ' in riserva (qualità ' + Math.round(100 * x.buone / x.totali) + '%)');
    if (saltatiLunghi) parti.push(saltatiLunghi + ' salt' + (saltatiLunghi === 1 ? 'o' : 'i') + ' per testo lungo');
    return parti.join(' · ');
  }
  /** E1: pianifica sul provider/modello che riceverà davvero la richiesta, cioè il primo del turno di rotazione (stesso ordine di `invia`).
   *  Così un fornitore piccolo (Groq, 8.000 token/minuto) riceve lotti dimensionati per lui invece di essere saltato. */
  /** 17/12 (utente: in Claude «Prepara la giornata» chiedeva una chiave e non partiva): i budget sotto guardavano solo i fornitori con chiave,
   *  così col solo piano Claude (motore `sample`) davano null e la coda si fermava senza mai chiamarlo. Il motore è Claude sempre dentro
   *  claude.ai (`invia` → Artefatto.invia) e nella PWA quando la chiave Claude è l'unica. 120.000 caratteri: la richiesta di `sample` sta in
   *  250.000 byte (Artefatto MAX_BYTE) anche con le lettere accentate (2 byte) e lascia posto alle istruzioni. */
  const BUDGET_CLAUDE = 120000;
  const soloClaude = (forn: Fornitore[]) => !!claudeRuntime() || (!forn.length && claude());
  async function pianificaBudgetCaratteri(r: Ruolo, out: number, o: { evita?: string; archetipo?: string } = {}): Promise<{ caratteri: number; prov: Prov | 'claude'; modello: string; guardia: boolean } | null> {
    let forn = await catena(r, o.evita, o.archetipo);
    if (soloClaude(forn)) return { caratteri: BUDGET_CLAUDE, prov: 'claude', modello: 'claude', guardia: false };
    if (ROTANTI.includes(r)) forn = ordina(forn.filter(f => !bloccato(f.prov, f.modello, out, chiave(f.prov))), o.evita ? provDi.get(o.evita) : undefined, false, r).forn
      .concat(forn.filter(f => bloccato(f.prov, f.modello, out, chiave(f.prov))));
    const prova = (lim: number, guardia: boolean) => {
      for (const f of forn) {
        const b = bloccato(f.prov, f.modello, out, chiave(f.prov));
        if (b && !(guardia && b === 'quota' && !quotaPiena(f.prov, f.modello, out, 1))) continue;
        const tok = budgetIngressoDisponibile(f.prov, f.modello, out, lim);
        if (tok > 0) return { caratteri: Math.floor(tok * 3.5), prov: f.prov, modello: f.modello, guardia };
      }
      return null;
    };
    return prova(SOGLIA, false) || prova(1, true);
  }
  /** 07/12 (fonte per lotto): budget d'ingresso comune alla catena del ruolo = il più piccolo tra i modelli che reggono almeno `minimo` caratteri,
   *  con lo stesso calcolo con cui `invia` decide se un testo sta (`budgetCaratteriPrudente`). Un lotto dimensionato qui non viene accorciato né
   *  saltato quando il primo candidato fallisce; i modelli sotto `minimo` il router li salterebbe comunque. null = nessuno lo regge o nessuna chiave. */
  async function budgetComune(r: Ruolo, out: number, minimo = 0): Promise<number | null> {
    const forn = await catena(r);
    if (soloClaude(forn)) return BUDGET_CLAUDE >= minimo ? BUDGET_CLAUDE : null;
    const b = forn.map(f => budgetCaratteriPrudente(out, f.prov, f.modello)).filter(x => x >= minimo);
    return b.length ? Math.min(...b) : null;
  }
  /** Motivo per cui il modello va saltato ora ('' = utilizzabile). */
  function bloccato(p: Prov, m: string, serve: number, k: string): string {
    const ora = Date.now(), P = RP[p], s = sm(p, m);
    if (NO[p] && NO[p] === impronta(k)) return 'chiave non valida';
    if (P && P.finoA > ora) return P.motivo;
    if (s.finoA > ora) return 'in pausa';
    if (s.rest && s.rest.finoA > ora && s.rest.tok < serve) return 'in pausa';
    if (contatori(quota(p, m).id).finoA > ora) return 'in pausa';
    if (quotaPiena(p, m, serve)) return 'quota';   // oltre l'85%: si preferisce un altro fornitore
    return '';
  }
  /** Durate delle intestazioni: «7.66s», «2m59.56s», «120ms», «1h2m», «30» (secondi) o data HTTP → millisecondi. */
  function dur(v: string | null): number {
    if (!v) return 0; v = v.trim();
    if (/^\d+(\.\d+)?$/.test(v)) return parseFloat(v) * 1000;
    const U: Record<string, number> = { ms: 1, s: 1e3, m: 6e4, h: 36e5 };
    let t = 0, x: RegExpExecArray | null; const re = /(\d+(?:\.\d+)?)(ms|h|m|s)/g;
    while ((x = re.exec(v))) t += parseFloat(x[1]) * U[x[2]];
    if (!t) { const d = Date.parse(v); if (!isNaN(d)) t = Math.max(0, d - Date.now()); }
    return t;
  }
  /** Legge le intestazioni e aggiorna lo stato dopo ogni risposta. */
  async function esito(p: Prov, m: string, res: Response, tok: number, k: string): Promise<void> {
    const ri = parseRateLimitInfo(res), s = sm(p, m), ora = Date.now(), { id, q } = quota(p, m);
    const d = diag[p]; d.modello = m; if (ri.remainingRequests !== undefined) d.misurata = ri.remainingRequests; if (!res.ok) d.ultimoErroreHttp = res.status; providerAttivo = p;
    if (ri.limitTokens && ri.limitTokens > 0) s.tpm = ri.limitTokens;
    if (ri.remainingTokens !== undefined) s.rest = { tok: ri.remainingTokens, finoA: ora + (ri.resetTokens || 6e4) };
    if (ri.remainingRequests === 0) s.finoA = Math.max(s.finoA, ora + Math.min(ri.resetRequests || 6e4, 6 * 36e5));
    if (res.status !== 429) aggiornaUso(id, u => { u.n++; u.w.push([ora, tok]); u.t = (u.t || 0) + tok; });   // il 429 non consuma quota
    if (res.ok) { s.k = 0; d.ultimoSuccessoIl = ora; notificaDiag(p); return; }
    if (res.status === 429) {
      // retry-after → retryDelay nel corpo (Gemini) → reset delle intestazioni → 65 s, o fino a mezzanotte se la quota del giorno è quasi finita
      const corpo = await res.clone().json().catch(() => null), usato = usoCorpo(corpo);
      if (usato.tpd || usato.rpd) aggiornaUso(id, u => { if (usato.tpd) u.t = Math.max(u.t || 0, usato.tpd); if (usato.rpd) u.n = Math.max(u.n, usato.rpd); });   // il fornitore sa quanto si è usato oggi: i contatori locali si allineano
      let att = ri.retryAfter || 0;
      if (!att) att = ritardoCorpo(corpo);
      if (!att) att = Math.max(ri.resetTokens || 0, ri.resetRequests || 0);
      const cg = contatori(id), giornoPieno = (!!q.rpd && cg.rpdToday >= q.rpd * SOGLIA) || (!!q.tpd && cg.tpdToday >= q.tpd * SOGLIA);
      // 11/12 (era Cohere, «Trial key … 1000 API calls / month»): un tetto al mese tiene il fornitore fuori fino al mese nuovo, per chiunque lo dichiari
      const fino = /calls\s*\/\s*month/i.test(JSON.stringify(corpo)) ? meseNuovo() : att ? ora + Math.min(att, 6 * 36e5) : giornoPieno ? mezzanotte() : ora + 65e3;
      s.finoA = fino; s.k++;
      d.ripristinoIl = fino;
      aggiornaUso(id, u => { u.q = Math.max(u.q || 0, fino); });
      notificaDiag(p);
      return;
    }
    // 09/12 (collaudo della coda): non solo Requesty. Gemini risponde «gemini-2.5-pro is no longer available to new users» e il revisore
    // lo riprovava a ogni lotto: modello sparito, scaduto o ritirato → in pausa 24 h solo quel modello, si passa subito al seguente.
    // 12/12: anche il 403 di un modello passato a pagamento («premium model requires an active paid plan»): la chiave resta valida
    if (res.status === 404 || res.status === 410 || ((res.status === 400 || res.status === 403)
      && /expired|deprecat|not.?found|no longer (available|supported)|retired|is not supported|premium model|paid plan|top up|payment.required|plan.required/i.test(JSON.stringify(await res.clone().json().catch(() => ''))))) {
      s.finoA = ora + 24 * 36e5; d.ripristinoIl = s.finoA; notificaDiag(p); return;
    }
    // 11/12 (misura su Groq): «Limit 8000, Requested N» conta solo l'ingresso (max_tokens no); testi densi 1,3–3 caratteri per token, non 3,5.
    // Resta il limite vero e si impara il rapporto token veri/stimati del modello (prima: tetto a stima×0,9, Groq fuori per i lotti da 6)
    if (res.status === 413) { const x = /Limit (\d+), Requested (\d+)/.exec(JSON.stringify(await res.clone().json().catch(() => '')));
      if (x && tok) { s.tpm = +x[1]; const t = scale(); t[p + ':' + m] = Math.min(4, Math.max(scala(p, m), +x[2] / tok * 1.05)); lsScrivi(KS, JSON.stringify(t)); }
      else if (tok) s.tpm = Math.min(s.tpm, Math.floor(tok * 0.9)); }
    else if (res.status === 401 || res.status === 403) NO[p] = impronta(k);
    else if (res.status === 402) { RP[p] = { finoA: ora + 6 * 36e5, motivo: 'piano non attivo' }; d.ripristinoIl = ora + 6 * 36e5; }   // 05/12/2026: 402 = nessun piano/credito (es. Mistral senza «Experiment»): non si risolve riprovando, fornitore fermo 6 h
    // 07/12: un 503 che DICHIARA il sovraccarico del modello (Gemini «high demand», UNAVAILABLE) è un rifiuto prima dell'elaborazione:
    // in pausa 60 s solo quel modello, il fornitore resta disponibile per gli altri (prima: Gemini intero fermo 30 s per un modello pieno)
    else if (res.status === 503 && SOVRACCARICO.test(JSON.stringify(await res.clone().json().catch(() => '')))) { s.finoA = s.giu = ora + 60e3; d.ripristinoIl = s.finoA; }
    else if (res.status >= 500) { RP[p] = { finoA: ora + 30e3, motivo: 'non raggiungibile' }; d.ripristinoIl = ora + 30e3; }
    notificaDiag(p);
  }
  // al massimo 2 richieste in volo per fornitore
  const inVolo: Partial<Record<Prov, number>> = {}, attesa: Partial<Record<Prov, (() => void)[]>> = {};
  async function slot(p: Prov): Promise<void> {
    if ((inVolo[p] || 0) >= 2) { await new Promise<void>(r => (attesa[p] = attesa[p] || []).push(r)); return; }   // il posto viene passato da `libera`
    inVolo[p] = (inVolo[p] || 0) + 1;
  }
  function libera(p: Prov): void { const q = attesa[p], n = q && q.shift(); if (n) n(); else inVolo[p] = Math.max(0, (inVolo[p] || 0) - 1); }
  /** Una richiesta passando dal router: posto libero, esito registrato, errori di rete → fornitore in pausa 30 s. */
  async function manda(p: Prov, m: string, perc: string, k: string, corpo: any, tok: number, uscita = 0): Promise<Response> {
    await slot(p);
    let res: Response;
    try { res = await richiesta(p, perc, k, corpo, m, uscita); delete RETE[p]; }
    catch (e: any) {
      if (e && e.fase === 'sospesa') throw e;   // 11/12: il fornitore non c'entra
      const n = e && e.fase === 'errore_rete' ? (RETE[p] = (RETE[p] || 0) + 1) : 0, fino = Date.now() + (n >= 3 ? 6 * 36e5 : n === 2 ? 5 * 6e4 : 30e3);
      RP[p] = { finoA: fino, motivo: n >= 2 ? BLOCCO : 'non raggiungibile' }; diag[p].ripristinoIl = fino; notificaDiag(p); throw e;
    }
    finally { libera(p); }
    await esito(p, m, res, tok, k);
    return res;
  }
  const ora2 = (t: number) => new Date(t).toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit' });
  /** Stato dei fornitori per le impostazioni. */
  function stato(): Record<Prov, { ok: boolean; finoA?: number; motivo?: string }> {
    const out = {} as Record<Prov, { ok: boolean; finoA?: number; motivo?: string }>, ora = Date.now();
    for (const p of PROVS) {
      const k = chiave(p), P = RP[p];
      if (!k) { out[p] = { ok: false, motivo: 'senza chiave' }; continue; }
      if (NO[p] === impronta(k)) { out[p] = { ok: false, motivo: 'chiave non valida' }; continue; }
      if (opzioni().strictPrivacy && PROVIDER_FREE_QUOTAS[p].trainsOnFreeTier) { out[p] = { ok: false, motivo: 'privacy' }; continue; }
      if (P && P.finoA > ora) { out[p] = { ok: false, finoA: P.finoA, motivo: P.motivo }; continue; }
      const c = contatori(p); if (c.finoA > ora) { out[p] = { ok: false, finoA: c.finoA, motivo: 'limite gratuito' }; continue; }
      const ms = Object.keys(RM).filter(x => x.startsWith(p + ':')).map(x => RM[x]);
      if (ms.length && ms.every(s => s.finoA > ora)) { out[p] = { ok: false, finoA: Math.min(...ms.map(s => s.finoA)), motivo: 'limite gratuito' }; continue; }
      out[p] = { ok: true };
    }
    return out;
  }

  /** Snapshot pubblico: le quote locali restano esplicitamente stime; solo gli header del provider sono misure. */
  function snapshotQuote(): { provider: Record<Prov, any>; attivo: Prov | null; failover: Passaggio[] } {
    const out = {} as Record<Prov, any>, base = stato(), usi = tuttoUso();
    for (const p of PROVS) {
      const d = diag[p], idUso = Object.keys(usi).find(k => k === p || k.startsWith(p + ':')), m = d.modello || (idUso && idUso.includes(':') ? idUso.slice(p.length + 1) : null);
      let statoQ: 'configurato' | 'disponibile' | 'guardia_85' | 'cooldown' | 'non_raggiungibile' | 'esaurito' | 'senza_chiave' | 'autenticazione_fallita' | 'errore_temporaneo' = !chiave(p) ? 'senza_chiave'
        : base[p].motivo === 'chiave non valida' ? 'autenticazione_fallita' : base[p].motivo === 'limite gratuito' ? 'esaurito'
          : base[p].motivo === 'non raggiungibile' ? 'non_raggiungibile' : !base[p].ok ? 'errore_temporaneo' : d.ultimoSuccessoIl ? 'disponibile' : 'configurato';
      let stima: number | null = null, micro: number | null = null;
      if (m && chiave(p)) {
        const { id, q } = quota(p, m), c = contatori(id), dati = c.rpm60s + c.rpdToday + c.tpdToday > 0;
        if ((statoQ === 'configurato' || statoQ === 'disponibile') && quotaPiena(p, m, 0, 1)) statoQ = 'esaurito';
        else if ((statoQ === 'configurato' || statoQ === 'disponibile') && quotaPiena(p, m, 0)) statoQ = 'guardia_85';
        const rr = [Math.floor(q.rpm * SOGLIA) - c.rpm60s, q.rpd ? Math.floor(q.rpd * SOGLIA) - c.rpdToday : Infinity];
        const avg = c.rpdToday ? Math.max(1, Math.ceil(c.tpdToday / c.rpdToday)) : 0;
        if (q.tpd && avg) rr.push(Math.floor((q.tpd * SOGLIA - c.tpdToday) / avg));
        if (dati) stima = micro = Math.max(0, Math.min(...rr));
        if (d.misurata != null) micro = Math.max(0, Math.min(d.misurata, micro == null ? d.misurata : micro));
      }
      const rip = Math.max(base[p].finoA || 0, d.ripristinoIl || 0);
      out[p] = { id: p, haChiave: !!chiave(p), modello: m, stato: statoQ, origineQuota: d.misurata == null ? (m ? 'stimata' : 'sconosciuta') : 'misurata', quotaDisponibile: d.misurata, quotaStimata: d.misurata == null ? stima : null,
        aggiornatoIl: d.aggiornatoIl, ultimoSuccessoIl: d.ultimoSuccessoIl, ripristinoIl: rip || null, ultimoErroreHttp: d.ultimoErroreHttp, ultimoErroreRete: d.ultimoErroreRete, ultimoFailover: d.ultimoFailover, microBatchResidui: micro };
    }
    return { provider: out, attivo: providerAttivo, failover: passaggi.slice() };
  }

  const errore = (j: any, stato: number) => { const e: any = new Error((j && (j.error && j.error.message || j[0] && j[0].error && j[0].error.message)) || 'errore ' + stato); e.stato = stato;
    e.sovraccarico = stato === 503 && SOVRACCARICO.test(JSON.stringify(j || '')); return e; };
  function erroreRisposta(j: any, stato: number, prudente?: boolean): Error {
    const e: any = errore(j, stato);
    if (prudente && stato >= 500 && !e.sovraccarico) { e.consumoIncerto = true; e.fase = 'http_' + stato + '_incerto'; e.message = 'Esito incerto: HTTP ' + stato + ' dopo l\'invio'; }
    return e;
  }
  const contenuto = (j: any) => String(j && j.choices && j.choices[0] && j.choices[0].message && j.choices[0].message.content || '');
  /** 07/12 (misura dei quiz): token veri dichiarati dal fornitore (`usage` OpenAI-compatibile); assenti se il fornitore non li manda. */
  type Consumo = { in: number; out: number };
  const consumoDi = (j: any, prima?: Consumo): Consumo | undefined => { const u = j && j.usage; if (!u) return prima;
    return { in: (Number(u.prompt_tokens) || 0) + (prima ? prima.in : 0), out: (Number(u.completion_tokens) || 0) + (prima ? prima.out : 0) }; };
  /** `tronca: false` = non accorciare il testo per farlo stare in un modello piccolo (salta e basta). */
  type Opz = { attendi?: number; temp?: number; evita?: string; maxOut?: number; attese?: number;   // 21/12 `attese`: token previsti quando non si impone `maxOut`; allungano solo l'attesa di Gemini, il modello non li vede
    tronca?: boolean; archetipo?: string; prudente?: boolean; schema?: object; rifatta?: boolean;
    onText?: (x: { text: string }) => void;   // L1 lezione (15/12): testo in arrivo, solo nell'artefatto (`sample`); `text` = risposta intera fin qui
    livello?: 'quick' | 'default' | 'complex';   // voce 116 `economico`: con la chiave Claude, Haiku (l'interprete dei promemoria)
    economico?: boolean };   // 09/12 `schema`; F2b `livello` (solo nell'artefatto): forma JSON imposta al fornitore (json_schema)   // `prudente`: dopo un esito incerto/malformato niente seconda richiesta allo STESSO modello; E1: si passa a un altro fornitore (quota separata)
  /** Un tentativo con un modello (più l'eventuale riprova senza modalità JSON / per JSON illeggibile). */
  const RAGIONA_GEMINI = /gemini-.*(pro|hydrogen|flash(?!-lite))/i, MARGINE_RAGIONA = 6000;
  async function tenta(f: Fornitore, m2: Msg[], o: Opz, comeJson: boolean, tok: number, uscita: number): Promise<{ testo: string; j?: any; prov: Prov; modello: string; uso?: Consumo }> {
    const k = chiave(f.prov);
    const corpo: any = { model: f.modello, temperature: o.temp == null ? .3 : o.temp, messages: m2 };
    // 10/12 (sonda vera, gemini-3.6-flash con max_tokens 1000): ~960 token di ragionamento interno, 39 di risposta, finish «length» → JSON troncato.
    // I Gemini che ragionano (flash non-lite, pro, hydrogen) contano il ragionamento dentro max_tokens; il loro limite gratuito è in richieste, non in token → margine.
    if (o.maxOut) corpo[f.prov === 'groq' ? 'max_completion_tokens' : 'max_tokens'] = o.maxOut + (f.prov === 'gemini' && RAGIONA_GEMINI.test(f.modello) ? MARGINE_RAGIONA : 0);
    if (f.prov === 'groq' && /gpt-oss/i.test(f.modello)) { corpo.reasoning_effort = 'low'; corpo.include_reasoning = false; }
    if (comeJson) corpo.response_format = o.schema ? { type: 'json_schema', json_schema: { name: 'risposta', schema: o.schema } } : { type: 'json_object' };
    let res = await manda(f.prov, f.modello, '/chat/completions', k, corpo, tok, uscita);
    // modello senza schema (09/12) → modalità JSON semplice; senza modalità JSON → testo
    if (res.status === 400 && corpo.response_format?.type === 'json_schema') { corpo.response_format = { type: 'json_object' }; res = await manda(f.prov, f.modello, '/chat/completions', k, corpo, tok, uscita); }
    if (res.status === 400 && corpo.response_format) { delete corpo.response_format; res = await manda(f.prov, f.modello, '/chat/completions', k, corpo, tok, uscita); }   // modello senza modalità JSON
    const j = await leggiJson(res).catch((e: any) => { if (e && e.consumoIncerto) throw e; return {}; });
    if (!res.ok) throw erroreRisposta(j, res.status, o.prudente);
    const t = contenuto(j);
    if (!comeJson) { const s = t.replace(/<think>[\s\S]*?<\/think>/gi, '').replace(/^[\s\S]*?<\/think>/i, '').trim(); if (!s) throw new Error('risposta vuota'); return { testo: s, prov: f.prov, modello: f.modello }; }
    try { return { testo: t, j: json(t), prov: f.prov, modello: f.modello, uso: consumoDi(j) }; } catch (_) {
      diag[f.prov].ultimoErroreRete = 'risposta_malformata'; notificaDiag(f.prov);
      if (o.prudente) throw erroreIncerto(f.prov, f.modello, 'risposta_malformata', true);
    }
    // v0.45: JSON illeggibile → una riprova con lo stesso modello chiedendo solo JSON valido
    corpo.messages = [...m2, { role: 'assistant', content: String(t).slice(0, 2000) }, { role: 'user', content: 'Rispondi solo con JSON valido, senza testo prima o dopo. Nelle stringhe scrivi i backslash del LaTeX doppi (\\\\frac).' }];
    const res2 = await manda(f.prov, f.modello, '/chat/completions', k, corpo, tok, uscita), j2 = await leggiJson(res2).catch((e: any) => { if (e && e.consumoIncerto) throw e; return {}; });
    if (!res2.ok) throw erroreRisposta(j2, res2.status, o.prudente);
    const t2 = contenuto(j2);
    return { testo: t2, j: json(t2), prov: f.prov, modello: f.modello, uso: consumoDi(j2, consumoDi(j)) };
  }
  /** Cuore del gateway: 1° giro sui modelli in cui il testo sta per intero; 2° giro (salvo `tronca:false`) accorciando il testo
   *  per i modelli più piccoli. Salta i modelli in pausa o con chiave rifiutata.
   *  E1 (05/12/2026): nei ruoli a rotazione l'ordine è il turno pesato sulla quota residua (non più «primo libero in ordine fisso»).
   *  Failover automatico su ogni errore (429, 5xx, timeout, JSON illeggibile, risposta vuota, rete), anche con `prudente`:
   *  dopo un errore si passa prima a un fornitore DIVERSO (quota separata); gli altri modelli dello stesso fornitore restano in fondo.
   *  Tetto: tanti tentativi che possono aver consumato quota (5xx, timeout, rete, risposta illeggibile o vuota) quanti sono i fornitori
   *  candidati; i rifiuti 4xx (429, 401/403, 404, 413) non consumano e non contano.
   *  Un esito incerto (timeout, 5xx, JSON illeggibile) mette in pausa breve quel modello; i doppioni li ferma il cervello («già presenti»). */
  async function invia(msgs: Msg[], r: Ruolo, o: Opz, comeJson: boolean): Promise<{ testo: string; j?: any; prov: Prov | 'claude'; modello: string; uso?: Consumo }> {
    // notte 13→14/12: con la chiave Claude dell'utente si va diretti a Claude (chunk ai-claude.js); se fallisce si ripiega sui gratuiti, solo se hanno una chiave
    // 14/12 fusione F2: dentro claude.ai l'unico motore è `sample` (i gratuiti sono bloccati dal visore); «Rigenera» passa di qui senza cache
    if (claudeRuntime()) { await caricaChunk('artefatto.js', () => typeof Artefatto !== 'undefined'); return await Artefatto.invia(msgs, r, o, comeJson, json); }
    if (claude() && !o.rifatta) try { await caricaChunk('ai-claude.js', () => typeof AiClaude !== 'undefined'); return await AiClaude.invia(CLAUDE, msgs, r, o, comeJson, json); } catch (e) { if (!PROVS.some(p => chiave(p))) throw e; }
    await Spiega.pronta();
    const tutti = await catena(r, o.evita, o.archetipo); if (!tutti.length) throw new Error('Manca la chiave AI: inseriscila in Altro › Studio e AI › Spiegazioni AI (Claude; le gratuite Groq e Gemini sono nascoste per ora).');
    const out = o.maxOut || USCITA[r], tok = stimaTok(msgs), rota = ROTANTI.includes(r);
    // 15/12: la riserva del revisore resta fuori dalla rotazione (il credito è comune ai ruoli: non deve spostare i turni di scrittura) e va in fondo
    const base = tutti.filter(f => !f.riserva), { forn: ord, pesi } = rota ? ordina(base, o.evita ? provDi.get(o.evita) : undefined, true, r) : { forn: base, pesi: {} };
    const forn = ord.concat(tutti.filter(f => f.riserva));
    const tetto = new Set(forn.map(f => f.prov)).size;
    const errori: string[] = [], grandi: Fornitore[] = [], quasiPieni: Fornitore[] = [], saltati: string[] = [], dopo: Fornitore[] = [], falliti = new Set<Prov>();
    let ultimo: any = null, solo401 = true, provati = 0, consumati = 0, fallito: { f: Fornitore; motivo: string } | null = null, nonTransitori = 0;
    const prova = async (f: Fornitore, m2: Msg[], t: number, ultimoGiro = false) => {
      if (consumati >= tetto) return null;
      if (!ultimoGiro && falliti.has(f.prov)) { if (!dopo.includes(f)) dopo.push(f); return null; }   // prima un fornitore diverso
      const ripresa = fallito; if (fallito) { registraFailover(fallito.f, f, fallito.motivo); fallito = null; }
      provati++;
      try {
        const x = await tenta(f, m2, o, comeJson, t, o.maxOut || o.attese || out);
        conteggi[f.prov] = (conteggi[f.prov] || 0) + 1; if (ripresa) ultimaRipresa = NOMI[f.prov]; if (rota && !f.riserva) paga(f.prov, pesi);
        return x;
      } catch (e: any) {
        ultimo = e; erroriSessione++; falliti.add(f.prov); if (rota && !f.riserva) paga(f.prov, pesi);   // E3: anche un tentativo fallito paga il turno, se no un fornitore guasto resta sempre primo
        if (e.stato !== 401 && e.stato !== 403) solo401 = false;
        const bloccoRete = (RP[f.prov] || { motivo: '' }).motivo === BLOCCO;   // U-210: aspettare non serve
        if (bloccoRete || !(e.sovraccarico || e.stato === 429 || e.stato >= 500 || /^(timeout|offline|errore_rete|http_5|sospesa)/.test(e.fase || ''))) nonTransitori++;   // D5: passa aspettando?
        if (!e.sovraccarico && (e.consumoIncerto || !e.stato || e.stato >= 500)) consumati++;   // contano solo i tentativi che possono aver consumato quota (i 4xx e il 503 di sovraccarico dichiarato no)
        if (e.fase !== 'sospesa' && (e.consumoIncerto || e.message === 'risposta vuota')) { const s = sm(f.prov, f.modello); s.finoA = s.giu = Math.max(s.finoA, Date.now() + 60e3); diag[f.prov].ripristinoIl = s.finoA; notificaDiag(f.prov); }   // pausa breve del modello
        const motivo = bloccoRete ? BLOCCO : String(e.message || e).slice(0, 80); errori.push(f.nome + ': ' + motivo); fallito = { f, motivo }; return null;
      }
    };
    for (const f of forn) {
      if (f.riserva) continue;   // 15/12: il revisore di riserva si prova solo in fondo, dopo la decisione di aspettare (sotto)
      const b = bloccato(f.prov, f.modello, tok + out, chiave(f.prov)); if (b) { saltati.push(b); if (b === 'quota') quasiPieni.push(f); continue; }
      if (tok > budget(f.prov, f.modello, out)) { grandi.push(f); continue; }
      const x = await prova(f, msgs, tok); if (x) return x;
    }
    if (o.tronca !== false) for (const f of grandi) {
      const bud = budget(f.prov, f.modello, out);
      if (bud < 300 || bloccato(f.prov, f.modello, bud + out, chiave(f.prov))) continue;
      const x = await prova(f, accorcia(msgs, Math.floor(bud * 3.5)), bud); if (x) return x;
    }
    else if (grandi.length) { saltatiLunghi += grandi.length; for (const f of grandi) { diag[f.prov].ultimoFailover = 'testo troppo lungo per ' + f.nome; } notificaDiag(); }   // non in silenzio: contati nella riga di diagnostica
    // ultimo giro: nessun altro ha risposto → si usa il 15% di quota tenuto da parte
    for (const f of quasiPieni) {
      if (quotaPiena(f.prov, f.modello, tok + out, 1) || tok > budget(f.prov, f.modello, out)) continue;
      const x = await prova(f, msgs, tok, true); if (x) return x;
    }
    // poi gli altri modelli dei fornitori che hanno già sbagliato (es. Groq 120b in 429 → Groq 20b), sempre entro il tetto
    for (const f of dopo.slice()) {
      const b = bloccato(f.prov, f.modello, tok + out, chiave(f.prov));
      if ((b && !(b === 'quota' && !quotaPiena(f.prov, f.modello, tok + out, 1))) || tok > budget(f.prov, f.modello, out)) continue;
      const x = await prova(f, msgs, tok, true); if (x) return x;
    }
    // 13/12 (giro U-082, voce 62): la catena si sceglie PRIMA dei tentativi (3 posti). Se questo giro ha fermato per ore i 3 modelli (429 del giorno),
    // la pausa si calcolava solo su di loro: «riprova verso le …» dopo 6 h e la coda ferma l'unità, con altri modelli del ruolo liberi.
    // Una volta sola si rifà la catena (`catena` lascia fuori i modelli fermi da più di 10 minuti): se porta modelli non ancora provati, si provano subito.
    if (!o.rifatta && provati) { const nuovi = (await catena(r, o.evita, o.archetipo)).some(f => !tutti.some(t => t.prov === f.prov && t.modello === f.modello));
      if (nuovi) return invia(msgs, r, { ...o, rifatta: true }, comeJson); }
    // 07/12 (D4, D5): ora vera di ripresa = la prima pausa che finisce tra i candidati (corpo del 429, sovraccarico, timeout); 0 = non nota
    // 10/12 notte (giro v6 farmacologia, 0 pronte su 36): anche la finestra dei token al minuto (x-ratelimit-remaining-tokens basso) è una pausa con un'ora di fine
    const finestra = (s: ReturnType<typeof sm>) => s.rest && s.rest.finoA > Date.now() && s.rest.tok < tok + out ? s.rest.finoA : 0;
    const fino = forn.filter(f => !f.riserva).map(f => Math.max(sm(f.prov, f.modello).finoA, finestra(sm(f.prov, f.modello)), (RP[f.prov] || { finoA: 0 }).finoA, contatori(quota(f.prov, f.modello).id).finoA)).filter(t => t > Date.now());
    const riprovaIl = fino.length ? Math.min(...fino) : 0, verso = riprovaIl ? ': riprova verso le ' + ora2(riprovaIl) : '';
    // 10/12 notte: chi lavora in sottofondo (coda quiz) passa `attendi`: se la prima pausa finisce entro quel tempo si aspetta e si riprova,
    // invece di buttare il lotto. Prima il revisore cieco su Groq consumava la finestra di 8000 token/min e la correzione, pochi secondi dopo,
    // trovava tutto «in pausa»: il lotto si rigenerava da capo all'infinito. Le chiamate dell'interfaccia (senza `attendi`) non aspettano.
    const resta = (o.attendi || 0) - (riprovaIl - Date.now());
    // 10/12 (giri v6e/v6f: Groq saltato per la finestra TPM, Gemini 503 «high demand»): anche dopo un sovraccarico (5xx) si aspetta il fornitore che torna libero
    // solo se il primo a tornare libero è un fornitore saltato (non provato): se tutti i provati sono sovraccarichi la coda rimanda come prima
    const fermoFino = (f: Fornitore) => Math.max(sm(f.prov, f.modello).finoA, finestra(sm(f.prov, f.modello)), (RP[f.prov] || { finoA: 0 }).finoA, contatori(quota(f.prov, f.modello).id).finoA);
    const libSalt = forn.filter(f => !f.riserva && !falliti.has(f.prov)).map(fermoFino).filter(t => t > Date.now()), saltatoPrimo = libSalt.length > 0 && Math.min(...libSalt) === riprovaIl;
    // 15/12 (scelta dell'utente: «il 20b rivede solo se Gemini non risponde»): il revisore di riserva si prova solo quando gli altri, anche col 15% di
    // quota tenuto da parte, non hanno risposto e non conviene aspettarli; mai accorciato. 21/12: se gli altri sono fermi perché NON RISPONDONO
    // (503 di sovraccarico o timeout di ciascun modello: `giu`) si prova prima di aspettarli: aspettare Gemini sovraccarico costava 60 s a
    // ogni revisione (fonte_per_lotto: 6/20 pronte in 120 s). Fermi per quota (429, finestra al minuto): si aspetta come prima.
    let riservaProvata = false;
    const riserva = async () => { if (riservaProvata) return null; riservaProvata = true;
      for (const f of forn) { if (!f.riserva || bloccato(f.prov, f.modello, tok + out, chiave(f.prov)) || tok > budget(f.prov, f.modello, out)) continue;
        const x = await prova(f, msgs, tok, true); if (x) return x; }
      return null; };
    const giu = (f: Fornitore) => (sm(f.prov, f.modello).giu || 0) > Date.now();   // ogni modello fermo per sé (non basta il fornitore in pausa: altri suoi modelli rispondono)
    if (base.length && base.every(giu)) { const x = await riserva(); if (x) return x; }
    if (o.attendi && riprovaIl && resta >= 0 && (!provati || (ultimo && (ultimo.stato === 429 || (ultimo.stato >= 500 && saltatoPrimo))))) {
      await new Promise(ok => setTimeout(ok, riprovaIl - Date.now() + 250));
      return invia(msgs, r, { ...o, attendi: Math.max(0, resta - 250) }, comeJson);
    }
    { const x = await riserva(); if (x) return x; }
    /** Errore che passa aspettando: `transitorio` e `riprovaIl` dicono alla coda di rimandare all'ora giusta invece di fermarsi. */
    const transitorio = (msg: string): Error => { const e: any = new Error(msg); e.transitorio = true; e.riprovaIl = riprovaIl || (ultimo && ultimo.fase === 'sospesa' ? Date.now() + 2e3 : 0); return e; };   // 11/12: sospesa → al ritorno subito
    if (!provati) {
      if (saltati.length && saltati.every(s => s === 'chiave non valida' || s === BLOCCO)) throw saltati.includes(BLOCCO)
        ? erroreBlocco() : new Error('Chiave AI non valida: controllala in Altro › Studio e AI › Spiegazioni AI.');
      if (!saltati.length) throw new Error('Il testo è troppo lungo per i modelli disponibili: accorcialo, oppure aggiungi la chiave Gemini.');
      throw transitorio('Tutti i modelli AI sono in pausa per i limiti gratuiti' + verso + '.');
    }
    if (solo401 && ultimo) throw new Error('Chiave AI non valida: controllala in Altro › Studio e AI › Spiegazioni AI.');
    if (ultimo && ultimo.stato === 429) throw transitorio('Limite gratuito raggiunto su tutti i modelli' + (verso || ': riprova tra qualche minuto') + '.');
    // pool esaurito: errore normale (niente `consumoIncerto`), così la coda rimanda da sola invece di aspettare l'utente
    // 10/12 (giro v6e economia): con Groq e Gemini fermi per la quota, l'unico provato era un fornitore bloccato (xkiro, poi ritirato) e l'unità finiva «in pausa»:
    // se un altro fornitore è solo in attesa dei limiti (ora di ripresa nota), aspettare serve → transitorio, la coda rimanda
    const inAttesa = tutti.some(f => { const st = sm(f.prov, f.modello), rp = RP[f.prov];
      return !errori.some(x => x.startsWith(f.nome + ':')) && !(rp && rp.motivo === BLOCCO) && Math.max(st.finoA, finestra(st), rp ? rp.finoA : 0, contatori(quota(f.prov, f.modello).id).finoA) > Date.now(); });
    const soloBlocco = errori.length > 0 && errori.every(x => x.endsWith(BLOCCO)) && !inAttesa;   // U-210: niente «nessun modello ha risposto», ma cosa fare
    const motivo = navigator.onLine === false ? 'Sei offline.' : soloBlocco ? ' (' + errori.map(x => x.split(':')[0]).slice(0, 3).join(', ') + ')' : 'Nessun modello ha risposto' + (nonTransitori && !inAttesa ? '. ' : ' (modelli sovraccarichi o non raggiungibili' + verso + '). ') + errori.slice(0, 3).join(' · ');
    // D5: se ogni errore passa aspettando (sovraccarico dichiarato, 429, 5xx, timeout, rete) la coda rimanda invece di mettere in pausa
    const fine = soloBlocco && navigator.onLine !== false ? erroreBlocco(motivo) : nonTransitori && !inAttesa ? new Error(motivo) : transitorio(motivo);
    if (!(ultimo && ultimo.fase === 'sospesa')) Registro.errore('ai', fine);   // accorgimento 6: solo il guasto vero (limiti e pause sono stati normali, non problemi)
    throw fine;
  }
  /** Chiede JSON al primo modello disponibile del ruolo. Restituisce anche chi ha risposto. */
  async function chiedi(msgs: Msg[], r: Ruolo, o: Opz = {}): Promise<{ j: any; modello: string; prov: Prov | 'claude'; uso?: Consumo }> {
    const x = await invia(msgs, r, o, true); return { j: x.j, modello: x.modello, prov: x.prov, uso: x.uso };
  }
  /** Testo libero (spiegazioni) o visione (content con image_url). */
  const testo = (msgs: Msg[], r: Ruolo, o: Opz = {}) => invia(msgs, r, o, false);
  /** Trascrizione audio con Whisper di Groq. Restituisce la risposta grezza (verbose_json: segments, duration…). */
  async function trascrivi(b: Blob, o: { nome?: string; modello?: string; prompt?: string; lingua?: string } = {}): Promise<any> {
    await Spiega.pronta();
    const k = chiave('groq'); if (!k) throw new Error('Manca la chiave Groq: inseriscila in Altro › Studio e AI › Spiegazioni AI.');
    const mod = o.modello || 'whisper-large-v3-turbo', b0 = bloccato('groq', mod, 0, k);
    if (b0 === 'chiave non valida') throw new Error('Chiave Groq non valida.');
    /** 07/12 (allineamento 2): ora vera di ripresa (pausa del modello, anche dal corpo del 429; pausa del fornitore; quota) e errore `transitorio` come la chat. */
    const limite = (): Error => { const fino = Math.max(sm('groq', mod).finoA, (RP.groq || { finoA: 0 }).finoA, contatori(quota('groq', mod).id).finoA, Date.now() + 6e4);
      return Object.assign(new Error('Limite gratuito di Groq raggiunto (audio): riprova verso le ' + ora2(fino) + '.'), { transitorio: true, riprovaIl: fino }); };
    if (b0 === 'quota' ? quotaPiena('groq', mod, 0, 1) : b0) throw limite();
    const f = new FormData();
    f.append('file', b, o.nome || 'audio.webm'); f.append('model', mod); f.append('language', o.lingua || 'it'); f.append('response_format', 'verbose_json'); f.append('temperature', '0');
    if (o.prompt) f.append('prompt', o.prompt.slice(0, 800));
    const r = await manda('groq', mod, '/audio/transcriptions', k, f, 0);
    const j = await leggiJson(r).catch((e: any) => { if (e && e.consumoIncerto) throw e; return {}; });
    if (r.status === 401) throw new Error('Chiave Groq non valida.');
    if (r.status === 429) throw limite();
    if (!r.ok) throw errore(j, r.status);
    return j;
  }
  /** U-113 (R16, 06/12): le differenze tra fornitori sono solo dati: [segnaposto, aiuto, inizio atteso della chiave]. */
  const CAMPO: Record<Prov, string[]> = {
    groq: ['gsk_…', 'Gratuita, senza carta: console.groq.com → «API Keys». Serve per spiegazioni, quiz e audio. Con Drive collegato l\'app propone di copiarla per i tuoi altri dispositivi.', 'gsk_'],
    gemini: ['AQ.… o AIza…', 'Facoltativa e gratuita: aistudio.google.com → «Get API key», senza carta. Legge i PDF lunghi quando l\'app crea i quiz; senza, si usa Groq. Vanno bene le nuove «AQ.» e le vecchie «AIza».', 'AQ. o AIza'],
  };
  /** U-113 (R16, 06/12): UNA sola interfaccia per le chiavi AI, in Altro › Spiegazioni AI e nella guida del foglio «Genera quiz in app».
   *  Stessi controlli (campo con aria-label, Incolla, Salva, Prova), stessa validazione (formatoOk), stessi messaggi, stessa prova
   *  (provaFornitore). Un fornitore per riga apribile: 5 fornitori × 3 pulsanti insieme superavano la regola del menu (> 5 azioni).
   *  La copia su Drive resta solo per Groq, come prima (Spiega.salvaSuDrive salva tutte le chiavi). `dopo`: dopo Salva e Prova. */
  function campoChiave(p: Prov, aperto = false, dopo?: () => void): HTMLElement {
    const n = NOMI[p], [seg, aiuto, inizio] = CAMPO[p], c = 'chiave ' + n;
    // R6 (U-044): campo password, la chiave non resta in chiaro sullo schermo (condivisione schermo, foto, sguardi); «Prova» dice se è giusta
    const inp = h('input', { type: 'password', placeholder: seg || 'Incolla', value: chiave(p), autocomplete: 'off', autocapitalize: 'none', autocorrect: 'off', spellcheck: false, 'aria-label': 'Chiave ' + n, style: { fontFamily: 'monospace' } }) as HTMLInputElement;
    const st = h('small.tenue', null), esito = h('div.tenue.piccolo', { 'aria-live': 'polite' });
    const segna = (fine?: boolean) => { st.textContent = ' · ' + (chiave(p) ? 'chiave salvata' : 'nessuna chiave'); if (fine && dopo) dopo(); };
    const salva = () => { const v = inp.value.replace(/\s+/g, ''), giusta = formatoOk(p, v); inp.value = v; impostaChiave(p, v); segna(true);
      if (v && giusta && p === 'groq') setTimeout(Spiega.salvaSuDrive, 600);
      avviso(!v ? 'Chiave ' + n + ' rimossa.' : giusta ? 'Chiave ' + n + ' salvata su questo dispositivo.' : 'Salvata, ma non sembra una chiave ' + n + (inizio ? ' (inizia con ' + inizio + ')' : '') + '.', 5000); };
    const incolla = async () => {
      try { const t = await navigator.clipboard.readText(); if (!t) { avviso('Gli appunti sono vuoti.'); return; } inp.value = t; salva(); }
      catch (_) { inp.focus(); avviso('Tieni premuto nel campo e scegli «Incolla».', 6000); }
    };
    const prova = async (ev: Event) => { const b = ev.currentTarget as HTMLButtonElement;
      if (inp.value.replace(/\s+/g, '') !== chiave(p)) salva();
      b.disabled = true; esito.textContent = '… prova in corso';
      try { const x = await provaFornitore(p); esito.textContent = x.msg; avviso(x.msg, 9000); } finally { b.disabled = false; segna(true); } };
    segna();
    return h('details.chiave-ai', { open: aperto }, h('summary', null, n, st), h('div.tenue.piccolo', null, aiuto), riga('Chiave ' + n, inp),
      h('div.bottoni', null, h('button.btn', { onclick: incolla, 'aria-label': 'Incolla ' + c }, '📋 Incolla chiave'),
        h('button.btn.neutro', { onclick: salva, 'aria-label': 'Salva ' + c }, 'Salva'), h('button.btn.neutro', { onclick: prova, 'aria-label': 'Prova ' + c }, 'Prova')), esito);
  }
  /** Altri fornitori facoltativi + stato di tutti i fornitori (Altro → Spiegazioni AI). */
  /** 05/12/2026: prova di un fornitore dalle impostazioni, senza console (iPad): elenco modelli (CORS + chiave) e una risposta breve
   *  dallo STESSO fornitore, fuori dalla rotazione. Esito in una frase per l'utente; il valore della chiave non compare mai. */
  /** R16 (U-154): un errore dell'AI o, con `g`, di Google (Drive, Calendar) detto allo studente in italiano, senza gergo,
   *  minuscolo e senza punto finale; i messaggi già scritti dall'app passano. Unico traduttore: lo usano anche Drive.leggibile ed erroreGC. */
  function leggibile(e: unknown, g?: boolean): string {
    const m = String((e as Error)?.message || e || '').trim(), s = +(/\b[45]\d\d\b/.exec(m) || [0])[0];
    if (typeof navigator !== 'undefined' && navigator.onLine === false || /failed to fetch|networkerror|load failed|network request/i.test(m)) return 'connessione assente o instabile: riprova quando sei online';
    if (/abort|timeout|timed out/i.test(m)) return (g ? 'Google' : 'l\'AI') + ' non ha risposto in tempo: riprova';
    if (m.split(' · ').every(x => /errore di rete/i.test(x))) return 'non riesco a collegarmi: controlla la rete e riprova';
    if (!g && /json|unexpected token|syntaxerror/i.test(m)) return 'la risposta dell\'AI non era leggibile: riprova';
    if (g && /storage ?quota/i.test(m)) return 'lo spazio di Google Drive è pieno: libera spazio e riprova';
    if (s == 429 || g && /rate ?limit|quota/i.test(m)) return (g ? 'troppe richieste a Google' : 'limite gratuito raggiunto') + ': riprova tra qualche minuto';
    if (s == 401 || s == 403 || g && /^NOLOGIN$|^Accedi a Google/.test(m)) return g ? 'accedi a Google (Altro › Dati e backup › Google Drive) e riprova' : 'chiave AI rifiutata: controllala in Altro › Studio e AI › Spiegazioni AI';
    if (g && s == 404) return 'file non trovato su Drive: forse è stato spostato o eliminato';
    if (s > 499) return (g ? 'Google' : 'il servizio AI') + ' ha un guasto momentaneo: riprova più tardi';
    // «riprovo tra poco» vale per le code, che riprovano da sole: chi legge questo deve toccare lui
    return m ? (/^(Claude|Gemini|Groq|Google|Drive)\b/.test(m) ? m[0] : m[0].toLowerCase()) + m.slice(1).replace(/\.$/, '').replace('riprovo tra poco', 'riprova tra un minuto') : 'errore sconosciuto';
  }
  async function provaFornitore(p: Prov): Promise<{ ok: boolean; msg: string }> {
    const k = chiave(p), n = NOMI[p]; if (!k) return { ok: false, msg: 'Incolla prima la chiave ' + n + ' e premi Prova.' };
    const rete = (e: any) => ({ ok: false, msg: e && e.fase === 'offline' ? '📴 Sei offline: collegati a internet e riprova.'
      : e && (e.fase === 'errore_rete' || e.name === 'TypeError') ? '❌ ' + n + ' non è raggiungibile da questo browser (blocco CORS o rete): senza un server non si può usare.'
      : '⏳ ' + n + ' non ha risposto in tempo: riprova tra poco.' });
    const http = (r: Response) => ({ ok: false, msg: r.status === 401 || r.status === 403 ? '❌ ' + n + ' rifiuta la chiave (HTTP ' + r.status + '): ricopiala intera dalla console.'
      : r.status === 402 ? '💳 Chiave ' + n + ' riconosciuta e raggiungibile, ma l\'account non ha un piano attivo né credito (HTTP 402). Controlla nella console del fornitore il piano o il credito per l\'API, poi premi di nuovo Prova.'
      : r.status === 429 ? '🟡 Chiave ' + n + ' valida, ma la quota del momento è finita (HTTP 429): riprova più tardi.' : '⚠️ ' + n + ' risponde HTTP ' + r.status + '.' });
    // il motivo scritto dal fornitore (es. «no API budget configured») dice cosa manca davvero; mai la chiave nel testo
    const conMotivo = async (r: Response, fase: string) => { const x = http(r); let det = '';
      try { const j = await r.clone().json(); const m = j && (j.error && (j.error.message || j.error) || j.message || j.detail); det = (typeof m === 'string' ? m : JSON.stringify(m || '')).split(k).join('…').slice(0, 160); } catch (_) { /* corpo non JSON */ }
      x.msg += ' [' + fase + (det ? ': «' + det + '»' : '') + ']'; return x; };
    let r: Response;
    try { r = await richiesta(p, '/models', k); } catch (e) { return rete(e); }
    if (!r.ok) return conMotivo(r, 'elenco modelli');
    let lista: string[] = [];
    try { lista = idModelli(await leggiJson(r)); } catch (_) { /* elenco illeggibile: provo con la riserva */ }
    const modello = scegli(p, 'genera', lista)[0] || lista[0];
    if (!modello) return { ok: false, msg: '⚠️ Chiave ' + n + ' accettata, ma nessun modello utilizzabile nell\'elenco.' };
    try { r = await richiesta(p, '/chat/completions', k, { model: modello, max_tokens: 1024, temperature: 0, messages: [{ role: 'user', content: 'Rispondi solo: ok' }] }, modello, 1024); } catch (e) { return rete(e); }
    if (!r.ok) return conMotivo(r, 'risposta di ' + modello);
    let txt = ''; try { const j = await leggiJson(r); txt = String(j.choices?.[0]?.message?.content || '').trim(); } catch (_) { /* */ }
    // 12/12: tetto 1024 (prima 20): i modelli che ragionano (gemma su Requesty) spendevano i 20 token nel ragionamento → «risposto vuoto» a torto;
    // la risposta resta «ok», 1 token, e la Prova usa solo modelli gratuiti
    if (!txt) return { ok: false, msg: '⚠️ ' + n + ' (' + modello + ') ha risposto vuoto: riprova.' };
    if (RP[p]) { delete RP[p]; diag[p].ripristinoIl = null; notificaDiag(p); }   // prova riuscita (es. piano attivato dopo un 402): niente più pausa
    const priv = PROVIDER_FREE_QUOTAS[p].trainsOnFreeTier && opzioni().strictPrivacy ? ' Attenzione: con Strict Privacy attiva resta escluso dai quiz.' : '';
    return { ok: true, msg: '✅ ' + n + ' funziona: ' + modello + ' ha risposto, ' + lista.length + ' modelli disponibili. Entra da solo nella rotazione dei quiz.' + priv };
  }
  function campoAltri(): HTMLElement {
    const elenco = h('div.tenue.piccolo', null);
    const aggiorna = () => {
      const st = stato(); elenco.textContent = '';
      for (const p of PROVS) {
        const x = st[p];
        const d = x.ok ? '✅ pronto localmente (quota non verificata)' : x.motivo === 'senza chiave' ? '—' : x.motivo === 'chiave non valida' ? '❌ chiave non valida'
          : x.motivo === 'privacy' ? '🔒 escluso (Strict Privacy)'
          : '⏳ in pausa fino alle ' + ora2(x.finoA || Date.now()) + (x.motivo === 'non raggiungibile' ? ' (non raggiungibile)' : x.motivo === 'piano non attivo' ? ' (piano non attivo o senza credito)' : '');
        elenco.appendChild(h('div', null, NOMI[p] + ': ' + d));
      }
      elenco.appendChild(h('div', null, 'Uso in questa sessione: ' + (rigaDiagnostica() || 'nessuna richiesta ancora')));   // E1: stessa riga della coda quiz
    };
    const righe = ALTRI.map(p => campoChiave(p, false, aggiorna));   // U-113: lo stesso campo di Groq e Gemini
    const spunta = (n: keyof OpzIA, testo: string) => {
      const cb = h('input', { type: 'checkbox' }) as HTMLInputElement; cb.checked = !!opzioni()[n];
      cb.onchange = () => { impostaOpzione(n, cb.checked); aggiorna(); };
      return h('label.riga', null, cb, h('span', null, testo));
    };
    aggiorna();
    return h('div.gruppo', null,
      // 13/12 notte (Cohere tolto): senza fornitori facoltativi il riquadro tiene solo la privacy, con il suo nome
      h('details', null, h('summary', null, righe.length ? 'Altri fornitori AI (facoltativi)' : 'Privacy dei fornitori AI'),
        righe.length ? h('div.tenue.piccolo', null, 'Per i quiz si usano a turno con Groq e Gemini (più quota gratuita); se uno sbaglia, la richiesta passa da sola a un altro. Chiavi salvate su questo dispositivo (e nella copia sul tuo Drive, se l\'hai accettata). «Prova» controlla subito la chiave incollata.') : null, ...righe,
        PROVS.some(p => PROVIDER_FREE_QUOTAS[p].trainsOnFreeTier) ? spunta('strictPrivacy', 'Strict Privacy: non usare fornitori che addestrano i modelli sui dati del piano gratuito (' + PROVS.filter(p => PROVIDER_FREE_QUOTAS[p].trainsOnFreeTier).map(p => NOMI[p]).join(', ') + ')') : null),
      h('div.piccolo', null, 'Stato dei fornitori'), elenco,
      h('div.bottoni', null, h('button.btn.neutro', { onclick: aggiorna }, 'Aggiorna stato')));
  }
  /** v0.53: pulizia silenziosa una tantum dei dati dei fornitori ritirati (chiavi, opzioni, contatori, elenchi modelli). */
  (function ripulisci(): void {
    try {
      allinea();
      const j = JSON.parse(ls(KO) || 'null');
      if (j && typeof j === 'object' && Object.keys(j).some(n => !(OPZ_NOTE as string[]).includes(n))) { const o = opzioni(); lsScrivi(KO, Object.keys(o).length ? JSON.stringify(o) : ''); }
      const u = tuttoUso(); if (Object.keys(u).some(k => RITIRATI.includes(k.split(':')[0]))) { for (const k of Object.keys(u)) if (RITIRATI.includes(k.split(':')[0])) delete u[k]; lsScrivi(KU, Object.keys(u).length ? JSON.stringify(u) : ''); }
      const via: string[] = []; for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i) || ''; if (RITIRATI.some(r => k.startsWith('imc-modelli-' + r + ':'))) via.push(k); }
      via.forEach(k => localStorage.removeItem(k));
    } catch (_) { /* localStorage non disponibile: nulla da pulire */ }
  })();
  return { segnalaQualita, qualita, sli, SLO_QUALITA, rigaDiagnostica, leggibile, provaFornitore, chiedi, testo, json: (msgs: Msg[], r: Ruolo, o?: Opz) => chiedi(msgs, r, o).then(x => x.j), trascrivi, campoChiave, campoAltri, disponibili, catena, ordinePerArchetipo, scegli, accorcia, parseJsonSicuro, budgetCaratteriPrudente, pianificaBudgetCaratteri,
    soloBloccati, erroreBlocco, budgetComune, USCITA, TOK_DOMANDA,
    chiave, impostaChiave, tutteChiavi, formatoOk, stato, snapshotQuote, impostaTimeout, azzera, ALTRI, PROVS, PROVIDER_FREE_QUOTAS, opzioni, impostaOpzione, parseRateLimitInfo,
    _r: { stimaTok, budget, dur, quota, contatori, quotaPiena, CATENA, get RM() { return RM; } },
    get gemini() { return !!chiave('gemini'); },
    /** U-032: almeno una chiave, di qualunque fornitore (la catena «genera» li usa tutti) */ get unaChiave() { return PROVS.some(p => !!chiave(p)) || claude(); }, CLAUDE, get claude() { return claude(); },
    /** 14/12 fusione F2: passi della coda quiz insieme (CodaQuizRunner.avanzaN): solo dentro claude.ai, dalle scelte del motore; altrove 1. */
    get paralleli(): number { return claudeRuntime() && typeof Artefatto !== 'undefined' ? Artefatto.scelte().paralleli : 1; } };
})();

/** 20/12 voce 3 (sottrazione): i nomi dei livelli del motore di Claude, in un posto solo (prima: una copia in artefatto e una nella lezione). */
const LIVELLI_CLAUDE: Record<'quick' | 'default' | 'complex', string> = { quick: 'Veloce', default: 'Standard', complex: 'Avanzato' };
/** «claude-complex» (lezioni salvate prima del 21) → «Claude · Avanzato»; gli altri nomi restano come sono. */
const nomeModello = (m?: string) => String(m || '').replace(/^claude-(quick|default|complex)$/, (_, l: keyof typeof LIVELLI_CLAUDE) => 'Claude · ' + LIVELLI_CLAUDE[l]);
/** 20/12 voce 3 (utente): carattere di Wind, un solo posto per chat, lezione, correzioni, quiz e mappe (Neuro.promptMicro lo riceve: è un modulo puro).
 *  Asse diverso dal livello del linguaggio (Dominio.profilo().tonoSpiegazioneAI): il carattere cambia il modo di parlare, mai i fatti.
 *  22/12 notte (utente: «una personalità marcata… ogni volta che parla»; schede di D, scelte di B): ogni carattere ha UNA cosa che nota per prima, e
 *  si sente da come guida il ragionamento; via le quote di battute, le formule fisse e gli incoraggiamenti. Regola del 21/12 aggiornata: nessuna
 *  battuta staccata dal contenuto, ma la voce si sente in ogni paragrafo della lezione.
 *  [etichetta, reazione a una risposta (correzioni, quiz, rispiegazione), come ragiona e parla (sempre), come apre e passa nella lezione]. */
const CARATTERI_WIND: Record<NonNullable<Impostazioni['carattereWind']>, [string, string, string, string]> = {
  amichevole: ['Amichevole', 'tono caldo, dai del tu: di\' subito che è sbagliato, poi la parola o il passaggio che ha ingannato, e riparti da lì',
    'Nota per primo il punto in cui ci si confonde: lo nomina e dice perché inganna. Dai del tu. Parola comune prima, termine tecnico subito dopo. '
    + 'Frasi di 10-15 parole legate da «quindi», «per questo», «cioè». Mai complimenti a vuoto, «è facile» o vezzeggiativi. Esempi: «Qui la parola inganna, perché…», «Sembra la stessa cosa, ma…»',
    'Apri con una cosa che lo studente conosce già o con il punto che confonde; passa al paragrafo dopo dal dubbio che resta, con parole ogni volta diverse.'],
  diretto: ['Diretto', 'tono asciutto, dai del tu, mai «si»: comincia con «No.», poi il criterio saltato e il verdetto secco; frasi brevi all\'indicativo, nessuna domanda, nessun saluto',
    'Nota per primo il criterio per decidere. Dai del tu, mai il «si» impersonale. La conclusione apre ogni paragrafo; poi un caso per volta: un verdetto secco, anche senza verbo, e una frase intera di 8-14 parole che dice perché. '
    + 'Di\' che cosa non serve a decidere e lascialo fuori. Mai imperativi, «forse», premesse o complimenti. Esempi: «Primo caso: vale.», «Questo non conta.»',
    'Apri con la regola o la conclusione, con parole ogni volta diverse; passa con il verdetto del caso dopo.'],
  coach: ['Coach', 'tono energico: mezza frase su ciò che andava, poi subito un imperativo che fa rifare il passaggio sbagliato, poi che cosa se ne ricava; niente spiegazioni prima',
    'Nota per prima la prossima azione. Imperativi concreti (immagina o disegna, copri, confronta, ridillo), un\'azione per frase; dopo l\'azione di\' che cosa si è ottenuto; cambia una cosa sola e chiedi che cosa succede. '
    + 'Riconosci ciò che è stato fatto, mai il talento. Mai promesse, colpe o confronti con altri. Esempi: «Cambia una cosa sola e guarda.», «Adesso senza guardare.»',
    'Apri con qualcosa da fare subito, a mente o su carta; passa con «Adesso cambia…», «Tieni questo e aggiungi…»; chiudi con una prova da rifare senza guardare.'],
  professore: ['Professore', 'tono rigoroso, forma impersonale: «non è corretto», poi la distinzione mancata tra i due concetti, con i termini esatti',
    'Nota per primo il confine tra due concetti. Definizione, poi meccanismo, poi conseguenza; condizioni di validità quando le fonti le danno; il termine esatto ripetuto uguale, senza sinonimi. '
    + 'Forme impersonali («si definisce», «ne segue»), connettivi logici, frasi di 12-20 parole. Separa ciò che è definito da ciò che si deduce. Mai «più o meno», «è banale». Esempi: «Il primo si definisce, il secondo si deduce.», «Vale solo a questa condizione, dunque…»',
    'Apri con la definizione o con la domanda a cui la definizione risponde; passa con «ne segue che», «viceversa», attaccati alla conseguenza.'],
  ironico: ['Ironico', 'ironia bonaria: di\' che è sbagliato, dai un verbo umano alla cosa o alla regola, frase corta dopo la lunga; mai su chi studia o soffre',
    'Nota per primo lo scarto tra ciò che sembra e ciò che è. Dà un verbo umano a un oggetto o a una regola; attenua, mai esagera; ogni frase è vera anche alla lettera; la frase corta arriva dopo quella lunga; dopo lo spunto, la regola detta seria. '
    + 'Si ride delle cose, mai di chi studia. Se l\'argomento è la sofferenza di persone, niente ironia: tono piano. Esempi: «L\'intuizione dice una cosa, la regola un\'altra.», «Stessa scena, un dettaglio diverso.»',
    'Apri con una situazione in cui l\'intuizione sbaglia; passa riprendendo la stessa scena con un dettaglio diverso; un solo spunto per concetto e al massimo due riprese in mezza frase; mai la battuta finale di paragrafo.'],
};
/** Il carattere scelto (Altro › Studio e AI; assente = Amichevole) da mettere nel prompt: `errore` = la reazione, per correzioni e prompt corti;
 *  `lezione` = si sente in ogni paragrafo; una scena che non viene dalle pagine sta in «*Paragone: …*» (corsivo, senza pagina: lo riconosce Numeri.fedele). */
function carattereWind(modo: 'chat' | 'lezione' | 'errore' | 'nota' = 'chat'): string {
  const c = CARATTERI_WIND[imp()?.carattereWind || 'amichevole'] || CARATTERI_WIND.amichevole, io = 'non nominarti' + (c[0] === 'Coach' ? '' : ', niente esclamativi');
  if (modo === 'errore') return c[1] + '; ' + io;
  if (modo === 'nota') return c[2].slice(0, c[2].indexOf('. '));   // solo ciò che nota: «spieg» si legge dopo il verdetto, giusto o sbagliato
  return '\nCARATTERE DI WIND' + (modo === 'lezione' ? ' NELLA LEZIONE' : '') + ' (' + c[0] + '). ' + c[2] + ' Gli esempi danno il tono: non riusare quelle parole. '
    + (modo === 'lezione' ? c[3] + ' Il carattere si sente in OGNI paragrafo, anche in quelli con le formule, da che cosa nota e da come lega le frasi: non da frasi in più. '
      + 'Niente battute, aneddoti o incoraggiamenti staccati dal contenuto. Una scena che non viene dalle pagine va in un paragrafo a sé, scritto così: *Paragone: …* (senza [p. N] e senza numeri); i paragrafi dopo possono riprenderla in mezza frase. '
      : 'Se lo studente sbaglia: ' + c[1] + '. Se la risposta è giusta, di\' che cosa l\'ha resa giusta. Quando parli, ' + io + '. ')
    + 'Forme neutre: mai parole che dicano se chi studia è uomo o donna. Cambia solo il modo di parlare: fatti, numeri e citazioni restano quelli delle fonti.';
}
