// 07-quizapp.ts — Quiz Studio Q0+Q1 (v0.22): banca domande e quiz nativo.
//
// Banca (Q0): studio/banca/banca-step-N.json, generata dai sorgenti delle schede (quiz/build/banca.js):
// { schede: {sk: info}, immagini: {id: svg}, domande: [DomB] }. Le schede che non sono nella banca
// (Step 1, 2.1: solo HTML su Drive) si estraggono al volo: il quiz HTML gira in un iframe isolato e
// nascosto con `var q=` reso visibile, e manda le domande al genitore. Il risultato resta in
// localStorage ('imc-banca-<sk>') per non riscaricarlo.
// Quiz nativo (Q1): disegnato dall'app, stesse funzioni delle schede (suggerimento, spiegazione dalle
// fonti, correzione passo-passo, perché le altre sono sbagliate, ✨ AI, rifai gli errori) più le
// statistiche per domanda: record 'statq' (id 'sq-<id domanda>') con tentativi, giuste e distrattori
// scelti — è la base di Q4 (regole che imparano dall'esperienza).
// Il risultato finale passa da Cattura.salva come per le schede HTML (progresso, ripassi, errori).

interface CitB { t: string; f: string; l?: string; }
// v0.52 (BP2): tipi universali (sequenza, abbinamento, risposta aperta con rubrica) e archetipo — campi facoltativi
interface DomB { cat?: 'P' | 'R'; catStimata?: boolean; schedaQuiz?: number; applicazione?: string; id: string; sk: string; t: 'mcq' | 'fill' | 'sequenza' | 'abbinamento' | 'risposta_aperta_rubrica'; lv: string;
  archetipo?: string; sequenzaOk?: string[]; coppieOk?: Array<[string, string]>; rubricaPunti?: string[]; linguaCodice?: string; num?: ProblemaN; q: string; o?: string[]; a?: string[]; show?: string; e: string | string[]; ew?: string[]; r?: string; cit?: CitB[]; cl?: string; img?: { i: string; cap: string; f?: string }[]; mod?: boolean; nuova?: boolean; gen?: boolean; dk?: string[];
  // v0.54 (BP3 §1.1): metadati neuro-cognitivi, tutti facoltativi (i quiz v0.51–v0.53 restano validi così come sono)
  bloomLevel?: BloomN; distractorTypes?: Record<number, TipoDistr>; confidenceLog?: TentativoN[]; sourceRef?: SourceRefN; subtopic?: string; stepId?: string;
  spiegazione?: string; spiegazioneDistrattori?: Record<number, string> | string[];
  erroreTipico?: string; verificaStudio?:AttestazioneStudio;
  /** blocco 6: concetto della domanda (contratto AI, lista della scheda); assente nella banca storica: lo assegna Concetti. */ concetto?: string; }   // v0.59.2: l'errore di ragionamento dietro il distrattore principale (quiz da Gemini)
/** M3 (23/12): problema con calcolo (07-problemi.ts). Il risultato non c'è: lo calcola l'app dai dati e dalle formule. */
interface DatoN { n: string; v: number; u: string }
interface PassoN { t: string; n: string; f: string; u: string }
interface ProblemaN { dati: DatoN[]; passi: PassoN[]; toll?: number; /** il risultato è una differenza di temperatura: 50 K = 50 °C */ diff?: boolean; /** «ogni 10000 persone»: 10000 */ base?: number }
interface BancaFile { step: number; schede: Record<string, { titolo: string; materia: string; microstep: string; k: number; n: number; fonti?: string; focus?: string }>; immagini: Record<string, string>; domande: DomB[]; }
interface ModQ extends Rec { type: 'modq'; qid: string; sk: string; campi?: Partial<DomB>; nascosta?: boolean; nuova?: boolean; originale?: Partial<DomB>; }
interface StatQ extends Rec { type: 'statq'; sk: string; n: number; ok: number; ultima: string; esito: boolean; scelte?: Record<string, number>; c?: Record<string, ContoQ>;
  /** 24/12: istante dell'ultima risposta */ tu?: string;
  /** il suo posto fra le risposte di tutti i dispositivi (mai prima di ciò che si è già visto) */ tl?: number;
  /** risposte in tutto quando si è scritto `tl` */ tn?: number;
  /** ripasso di prima del tentativo `ts`: da lì il registro si può rigiocare */ da?: { ts: string; n?: SrsN };
  /** voti corretti o annullati (null) dopo, per istante: [quante volte, voto] */ vc?: Record<string, [number, boolean | null]>;
  /** ripasso di prima dell'ultima correzione col registro incompleto */ pr?: { ts: string; ok: boolean; n?: SrsN; da?: { ts: string; n?: SrsN }; poi?: SrsN };
  /** v0.54 (BP3): SRS per singola domanda secondo la matrice certezza × correttezza, e ultimi tentativi. */
  neuro?: SrsN; confidenceLog?: TentativoN[];
  /** v0.64: l'ultima risposta aperta ha un voto cambiato dall'utente rispetto a quello proposto dalla rubrica. */ auto?: boolean; }

const Banca = (() => {
  const file = new Map<string, Promise<BancaFile | null>>();
  const scarica = (nome: string) => fetch('studio/banca/' + nome + '.json').then(r => r.ok ? r.json() : null)
    .catch(() => { setTimeout(() => { file.clear(); indice = undefined; }, 1e4); return null; });   // 26/12: rete caduta = si riprova dopo 10 s (non subito: la lettura in blocco chiederebbe ogni file); restava «non è nella banca» fino alla riapertura
  /** U-140: schede presenti nella banca pubblicata (schede.json, scritto dal build). Senza indice (file assente, anteprima
   *  in un solo file) si prova come prima; con l'indice una scheda assente non scarica né il suo file né la banca della materia.
   *  Lo carica solo la lettura in blocco (soloLocale, Preparazione): il primo quiz scarica sempre e solo la sua scheda (U-184). */
  let indice: Promise<Set<string> | null> | undefined;
  const inBanca = async (sk: string, carica: boolean) => {
    if (carica) indice ??= scarica('schede').then(a => Array.isArray(a) ? new Set<string>(a) : null);
    const i = indice && await indice; return !i || i.has(sk); };
  /** v0.37: con la materia scarica solo la sua parte (banca-step-N-C.json, ~1/3), altrimenti il file intero. */
  function carica(step: number, mat?: string): Promise<BancaFile | null> {
    const k = step + '-' + (mat || '');
    if (!file.has(k)) file.set(k, mat ? scarica('banca-step-' + step + '-' + mat).then(b => b || carica(step)) : scarica('banca-step-' + step));
    return file.get(k)!;
  }

  /** R5 (16/12, spazio in app.js): l'estrazione dal quiz HTML è in quiz-estrai.js, solo al primo download di una scheda. */
  const estraiDaHtml = async (html: string, sk: string) => { await caricaChunk('quiz-estrai.js', () => typeof estraiQuizHtml !== 'undefined'); return estraiQuizHtml(html, sk); };

  /** Domande scritte dall'utente e rimaste fra le modifiche, che in `qui` non ci sono: quelle di una scheda, e quelle aggiunte a un quiz creato in app prima del 25/12 (si leggono, non si spostano). */
  const aggiunte = (sk: string, qui: DomB[]) => Stato.tutti<ModQ>('modq').filter(r => r.sk === sk && r.nuova && !r.nascosta && !r.deleted && r.campi && !qui.some(d => d.id === r.qid))
    .map(r => ({ ...(r.campi as DomB), id: r.qid, sk, mod: true, nuova: true }) as DomB);
  /** Q2: applica le modifiche dell'utente (record 'modq'): campi cambiati, domande nascoste, domande nuove. */
  function applica(domande: DomB[], sk: string): DomB[] {
    const mod = new Map<string, ModQ>(); for (const r of Stato.tutti<ModQ>('modq')) if (r.sk === sk && !r.deleted) mod.set(r.qid, r);
    const out = domande.map(d => { const r = mod.get(d.id); return r ? (r.nascosta ? null : { ...d, ...r.campi, id: d.id, sk, mod: true } as DomB) : d; }).filter(Boolean) as DomB[];
    return [...out, ...aggiunte(sk, out)];
  }
  const firma = (d: Partial<DomB>) => JSON.stringify([d.q, d.o, d.a, d.show, d.e, d.ew]);
  const pulisci = (d: DomB): Partial<DomB> => { const c: any = { ...d }; delete c.id; delete c.sk; delete c.mod; delete c.nuova; return c; };
  /** 24/12: la modifica dell'utente che vale per questa domanda. Se la domanda di partenza è stata riscritta dopo, vince la più nuova: null. */
  function modDi(d: DomB): ModQ | null {
    const r = Stato.prendi<ModQ>('mq-' + d.id); return r && !r.deleted && (d.mod || r.nascosta || !!r.originale && firma(r.originale) === firma(d)) ? r : null;
  }
  /** Una domanda data (quiz creato in app) con le modifiche fatte durante un quiz. */
  const conMod = (d: DomB): DomB => { const c = !d.mod && modDi(d)?.campi; return c ? { ...d, ...c, id: d.id, sk: d.sk, mod: true } : d; };
  const nascosta = (d: DomB) => !!Stato.prendi<ModQ>('mq-' + d.id)?.nascosta;
  /** Domande nascoste di una scheda (per poterle ripristinare). */
  function nascoste(sk: string): ModQ[] { return Stato.tutti<ModQ>('modq').filter(r => r.sk === sk && r.nascosta && !r.deleted); }

  // v0.57 (BP6): tetto alle copie locali delle schede estratte (localStorage è piccolo e condiviso con tutta l'app).
  // LRU: indice «imc-banca-uso» (chiave → ultimo uso); oltre MAX_COPIE o MAX_BYTE si tolgono le meno usate.
  const USO = 'imc-banca-uso', MAX_COPIE = 40, MAX_BYTE = 1.5 * 1024 * 1024;
  function indiceUso(): Record<string, number> {
    let u: Record<string, number> = {};
    try { u = JSON.parse(localStorage.getItem(USO) || '{}') || {}; } catch (e) { console.warn('Banca: indice LRU illeggibile', e); }
    for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (k && k.startsWith('imc-banca-') && k !== USO && !(k in u)) u[k] = 0; }
    return u;
  }
  function scriviUso(u: Record<string, number>): void { try { localStorage.setItem(USO, JSON.stringify(u)); } catch (e) { console.warn('Banca: indice LRU non salvato', e); } }
  function usaCopia(k: string): void { const u = indiceUso(); u[k] = Date.now(); scriviUso(u); }
  /** Toglie le copie meno usate finché restano ≤ maxCopie e ≤ maxByte (escluso «tieni»). Ritorna quante ne ha tolte. */
  function potaCopie(tieni = '', maxCopie = MAX_COPIE, maxByte = MAX_BYTE): number {
    const u = indiceUso(), ch = Object.keys(u).filter(k => localStorage.getItem(k) !== null).sort((a, b) => u[a] - u[b]);
    let byte = ch.reduce((t, k) => t + (localStorage.getItem(k) || '').length * 2, 0), n = 0;
    for (const k of ch) {
      if (ch.length - n <= maxCopie && byte <= maxByte) break;
      if (k === tieni) continue;
      byte -= (localStorage.getItem(k) || '').length * 2; localStorage.removeItem(k); delete u[k]; n++;
    }
    for (const k of Object.keys(u)) if (localStorage.getItem(k) === null) delete u[k];
    scriviUso(u);
    return n;
  }
  function salvaCopia(k: string, v: string): void {
    for (let prova = 0; prova < 2; prova++) {
      try { localStorage.setItem(k, v); usaCopia(k); potaCopie(k); return; }
      catch (e) { if (prova) { console.warn('Banca: spazio esaurito', e); return; } potaCopie(k, MAX_COPIE / 2, MAX_BYTE / 2); }
    }
  }

  /** Domande di una scheda: dalla banca pubblicata, dalla copia locale o estraendole dal quiz su Drive. */
  async function scheda(pk: PkStep, m: string, micro: string, s: SchedaS, soloLocale = false): Promise<{ domande: DomB[]; immagini: Record<string, string>; fonte: string; focus?: string }> {
    const imc = Dominio.domandeDi(s.id);   // v0.52: domande importate da un pacchetto .imcpack (record 'bancaimc')
    if (imc) return { domande: applica(imc.map(d => ({ ...d })), s.id), immagini: {}, fonte: 'imcpack' };
    // U-184 (R22): se la banca della materia non è già in memoria basta il file della scheda; se manca, la materia
    const st = parseInt(micro, 10), mat = /^[CBF]-/.test(s.id) ? s.id[0] : undefined, km = st + '-' + (mat || '');
    const pubblicata = await inBanca(s.id, soloLocale);
    if (pubblicata && !file.has(km) && !file.has(s.id)) file.set(s.id, scarica('scheda/' + s.id));
    const B = pubblicata ? (!file.has(km) && await file.get(s.id)!) || await carica(st, mat) : null;
    if (B && B.schede[s.id]) return { domande: applica(B.domande.filter(d => d.sk === s.id), s.id), immagini: B.immagini, fonte: 'banca', focus: B.schede[s.id].focus };
    const K = 'imc-banca-' + s.id;
    try { const c = localStorage.getItem(K); if (c) { const j = JSON.parse(c); usaCopia(K); return { domande: applica(j.domande, s.id), immagini: j.immagini || {}, fonte: 'copia' }; } } catch (e) { console.warn('Banca: copia locale illeggibile', e); }
    if (soloLocale) throw new Error('Banca non disponibile localmente.');
    if (!Drive.pronto) throw new Error('Questa scheda non è ancora nella banca: accedi a Google per estrarla dal quiz.');
    const html = await Drive.scaricaTesto(await Studio.idQuiz(pk, m, micro, s));
    const r = await estraiDaHtml(html, s.id);
    salvaCopia(K, JSON.stringify(r));
    return { domande: applica(r.domande, s.id), immagini: r.immagini, fonte: 'estratta' };
  }
  return { carica, scheda, estraiDaHtml, applica, aggiunte, conMod, modDi, firma, pulisci, nascosta, nascoste, potaCopie, salvaCopia };
})();

const AVV_CERT = 'Prima dimmi quanto sei sicuro (1, 2 o 3).';
/** 14/12 effetti: spunta della risposta giusta, si disegna quando la risposta è appena data (.qz-appena). */
const SPUNTA_QZ = '<svg class="qz-spunta" viewBox="0 0 20 20" aria-hidden="true"><path pathLength="1" d="M4 10.5l4 4 8-9"/></svg>';
/** 22/12: esito di una riga (sequenza, abbinamento) a segno e a parole per i lettori di schermo, mai solo col colore. */
const segnoQz = (ok: boolean) => (ok ? SPUNTA_QZ : SPUNTA_QZ.replace('M4 10.5l4 4 8-9', 'M5 5l10 10M15 5L5 15')) + '<span class="solo-lettori">' + (ok ? 'Giusto.' : 'Sbagliato.') + '</span>';
const QuizApp = (() => {
  const L = ['A', 'B', 'C', 'D', 'E'];
  const esc = (s: any) => String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');   // v0.56.2: anche negli attributi
  const fmt = (s: any) => formule(esc(s));
  const fmtQ = (s: string) => fmt(s).replace(/(…+|\.\.\.\.+)/g, '<span class="qz-buco">________</span>');
  const AVV_UNITA = 'Scrivi solo il numero, senza unità.';
  const mescola = <T>(a: T[]) => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };

  type Voce = VoceQuiz;
  /** Tempo passato sulla domanda. `t0` può essere più avanti di adesso: è la fine di una pausa. */
  const segnaMs = (x: Voce) => { x.ms = (x.ms || 0) + (x.t0 ? Math.max(0, Date.now() - x.t0) : 0); };

  /** L'opzione sbagliata scelta, come si conta in `scelte`. */
  const distr = (v: Voce): string => { if (v.ok || v.d.t !== 'mcq' || typeof v.picked !== 'number') return ''; const oi = v.ord[v.picked]; return v.d.dk ? v.d.dk[oi - 1] : v.d.o![oi]; };
  /** 24/12: il voto di una risposta già contata cambia (la domanda è stata corretta), o la risposta si toglie (null), anche dopo un riavvio. true = era l'ultima a questa domanda. */
  function rivota(v: Voce, ok: boolean | null): boolean {
    const c = v.conto, q = c && Stato.prendi<StatQ>('sq-' + v.d.id); if (!c || !q || q.deleted) return true;
    const ultima = Rigioco.rivota(q, Privacy.idDispositivo(), c, ok, ok === null ? '' : distr(v));
    if (ok === null) delete v.conto; else if (ultima && v.cert && q.neuro) v.srs = { ...q.neuro, contrastivo: v.caso === 'illusione_competenza', rimando: v.caso === 'lacuna_nota' };
    Stato.salva(q, true); return ultima;
  }
  /** Registra la risposta (v0.48: nel contatore di questo dispositivo) e restituisce la funzione per annullarla. `gia`: è già contata, si rifà solo ciò che ne segue (piani, carte). */
  function registraStat(v: Voce, gia = false): (solo?: boolean) => void {
    if (v.consultataFonte) return () => {}; // Risultato nel tentativo, senza prova autonoma o passo FSRS.
    const id = 'sq-' + v.d.id, p = Stato.prendi<StatQ>(id), giusta = !!v.ok;
    const r: StatQ = p && !p.deleted ? p : { id, type: 'statq', updatedAt: 0, sk: v.d.sk, n: 0, ok: 0, ultima: '', esito: false, c: {} };
    if (!gia) {
      const { conto, p } = Rigioco.segna(r, Privacy.idDispositivo(), { ts: new Date().toISOString(), corretto: giusta, livelloCertezza: v.cert || undefined, tempoRispostaMs: Math.max(0, Math.round(v.ms || 0)) }, distr(v), v.auto);
      v.conto = conto; if (p) { v.srs = p; v.caso = p.ultimoCaso; }
      Stato.salva(r, true);
    }
    // v0.55 (BP4 Stadio 5): illusione di competenza / risposta fortunata → anticipo L3/L4 nei piani ai_neuro (0 token)
    let annullaPiani: (() => void) | null = null, annullaFatica: (() => void) | null = null, carteNuove: string[] = [];
    if (v.caso === 'illusione_competenza' || v.caso === 'lucky_guess') try { annullaPiani = PianiAI.dopoQuiz(v.d.sk, v.caso); } catch (e) { console.warn('dopoQuiz', e); }
    // v0.56 (BP5 §4.2): dopo un errore, Burnout Circuit Breaker sui piani con intensità (0 token)
    if (!giusta) try { annullaFatica = PianiAI.controllaFatica(); } catch (_) { /* il quiz non si blocca */ }
    const annulla = (solo?: boolean) => {
      if (!solo) rivota(v, null);
      // v0.57.1 (Q3): annulla anche la carta «trappola» appena creata e l'anticipo nei piani ai_neuro
      for (const c of carteNuove) Stato.elimina(c);
      if (annullaFatica) try { annullaFatica(); } catch (e) { console.warn('annulla fatica', e); }   // a ritroso: è venuta dopo l'anticipo
      if (annullaPiani) try { annullaPiani(); } catch (e) { console.warn('annulla piani', e); }
    };
    // v0.37: un distrattore scelto 2 volte diventa una flashcard «trappola» (domanda → giusta + perché quella sbagliata non va)
    if (!v.ok && v.d.t === 'mcq' && typeof v.picked === 'number' && !v.d.gen) {
      const oi = v.ord[v.picked], o = v.d.dk ? v.d.dk[oi - 1] : v.d.o![oi];
      if (r.scelte && r.scelte[o] === 2) {
        const perche = v.d.ew && v.d.ew[oi - 1] ? v.d.ew[oi - 1] : '';
        const n = Carte.daErrori([{ schedaId: v.d.sk, q: testoPiano(v.d.q) + '\n\nTrappola in cui sei caduto 2 volte: «' + testoPiano(v.d.o![oi]) + '»', giusta: testoPiano(v.d.o![0]), spieg: perche ? 'Perché «' + testoPiano(v.d.o![oi]) + '» è sbagliata: ' + perche : '' }]);
        carteNuove = n;
        if (n.length) avviso('🪤 Stessa trappola per la seconda volta: aggiunta alle flashcard degli errori.', 5000);
      }
    }
    return annulla;
  }

  // ---- v0.54 (BP3): modalità Allenamento Neuro / Simulazione Esame ----
  type ModoQ = 'neuro' | 'esame';
  const K_MODO = 'imc-quiz-modo';
  /** Predefinita secondo il profilo cognitivo (hypercorrection attiva → neuro); la scelta dell'utente resta. */
  function modo(): ModoQ {
    try { const v = localStorage.getItem(K_MODO); if (v === 'neuro' || v === 'esame') return v; } catch (_) { /* niente */ }
    return Dominio.profilo().attivaHypercorrection === false ? 'esame' : 'neuro';
  }
  const impostaModo = (m: ModoQ) => { try { localStorage.setItem(K_MODO, m); } catch (_) { /* niente */ } };
  const NOMI_CERT: Record<Certezza, string> = { 1: 'Tiro a indovinare', 2: 'Abbastanza sicuro', 3: 'Certo al 100%' };
  /** Il codice sta in motore-studio.js (07-quizesporta.ts), già caricato da Oggi e dal quiz. */
  const esporta = (...a: Parameters<typeof esportaQuiz>): void => conMotoreStudio(() => void esportaQuiz(...a));

  /** gen: Q3, esercizi generati (nessun salvataggio sulla scheda, «Rifai tutto» = numeri nuovi).
   *  info.prova (v0.63, Centro di creazione): prova della scheda prima dell'import — nessuno statq, nessuna sessione, nessuna carta. */
  /** 25/12: il foglio di stile del quiz parte insieme a quiz-sessione.js, non dopo: la domanda usciva senza stile e poi saltava (0,4 s in 4G lenta, 2 s su una rete pessima).
   *  Chi apre lo aspetta al massimo 1 s, poi disegna lo stesso. Non arrivato: la volta dopo si richiede, con un indirizzo diverso (quello di prima può essere ancora fermo). */
  let fogli = 0;
  function foglioQuiz(): Promise<unknown> {
    const c = document.querySelector<HTMLLinkElement>('[data-quiz-sessione]'); if (c?.sheet) return Promise.resolve(); c?.remove();
    const l = h('link', { rel: 'stylesheet', href: 'quiz-sessione.css' + (fogli++ ? '?t=' + fogli : ''), 'data-quiz-sessione': '1' }) as HTMLLinkElement;
    return new Promise(ok => { l.onload = ok; l.onerror = () => { l.remove(); ok(0); }; document.head.appendChild(l); });
  }
  async function apri(pk: PkStep, m: string, micro: string, s: SchedaS, gen?: () => DomB[], info?: InfoQuiz): Promise<void> {
    rulli.delete('qz-dom');   // 14/12 allineamento 3: un quiz nuovo parte da 1 senza scorrere
    const prova = !!(info && info.prova);
    const numeri = !!gen && !info?.statiche;   // U-028: esercizi a numeri (rigenerabili) solo se le domande non sono statiche
    const diagnostica=prova || !!info?.diagnostica;
    let appena: Voce | null = null;   // 14/12 effetti: la risposta appena data (evidenziatore, spunta, scossa una volta sola)
    let detto = '';   // NB-3: ultima lettura ad alta voce (domanda o esito), per non ripeterla a ogni ridisegno
    const via = (f?: () => void) => () => { Ascolta.ferma(); if (f) f(); };
    const v = conWind(info ? visore(info.titolo, via(info.chiudi)) : visore(micro + (gen ? ' · esercizi nuovi' : ' · scheda ' + s.k + '/' + s.n), via(() => apriScheda(pk, m, micro, s))));
    const slAsc = h('span.asc-host', { 'aria-hidden': 'true' });   // L2: spazio del tasto audio di Claude, solo con l'ascolto acceso
    v.corpo.classList.add('qz');
    v.corpo.appendChild(h('div.vuoto.centro', null, 'Preparo le domande…'));
    // 24/12 (6h.18): il visore si apre al tocco e il pezzo arriva dopo; chi lo chiude intanto non se lo vede riaprire
    const foglio = foglioQuiz();
    try { await caricaChunk('quiz-sessione.js', () => typeof SessioneQuiz !== 'undefined'); }
    catch (e) { console.warn('Sessione quiz non disponibile', e); v.chiudi(); avviso('Quiz non disponibile: serve la connessione la prima volta.'); return; }
    await Promise.race([foglio, new Promise(r => setTimeout(r, 1000))]); if (v.segnale.aborted) return;
    const daSessione = info?.sessione ? SessioneQuiz.leggi(info.sessione) : undefined;
    let dati: { domande: DomB[]; immagini: Record<string, string>; fonte: string; focus?: string };
    const intero = (l: DomB[]) => l.length === ArchivioQuiz.quiz(s.id)?.domande.length ? [...l, ...Banca.aggiunte(s.id, l)] : l;   // un quiz creato in app aperto tutto, non «Domande 6–10»
    try { dati = daSessione ? daSessione.dati : gen ? { domande: [...new Map(intero(gen()).filter(d => prova || !Banca.nascosta(d)).map(d => [d.id + d.q, Banca.conMod(d)])).values()], immagini: (info && info.immagini) || {}, fonte: 'gen' } : await Banca.scheda(pk, m, micro, s); }
    catch (e: any) { svuota(v.corpo); v.corpo.appendChild(h('div.vuoto.centro', null, String(e.message || e))); return; }
    let PR: typeof Problemi;
    if (dati.domande.some(d => d.num || d.rubricaPunti?.some(x => /\d/.test(x)) || d.t === 'fill' && d.a?.some(GiudizioQuiz.numerica))) {   // M3: il conto lo fa quiz-problemi.js; se non arriva o i dati non tornano, resta una risposta scritta
      const M = await caricaProblemi().catch(() => null);   // senza rete la prima volta
      if (M) PR = M;
      dati = { ...dati, domande: dati.domande.map(d => d.num && (!M || M.esamina(d.num, d.q).length) ? { ...d, num: undefined } : d) };
    }
    // N82: lo stesso file porta Pedici, e va chiesto PRIMA di disegnare. formule() (07-carte.ts) lo chiede a domanda gia
    // disegnata, e Pedici.pagina() ripassa carte e appunti, non il quiz: la prima domanda dell'app restava «V_A» finche
    // non si rispondeva. Si guardano i soli campi di testo, non il JSON intero: «risposta_aperta_rubrica» ha un «_» e
    // farebbe scaricare il file a ogni quiz. Se non arriva, il catch qui sotto lascia partire il quiz con «V_A» grezzo.
    if (dati.domande.some(d => d.t === 'risposta_aperta_rubrica' || /[_^]|pedice|subscript/.test('' + [d.q, d.e, d.show, d.o, d.a, d.ew, d.coppieOk, d.sequenzaOk]))) {
      // Il limite di tempo serve: caricaChunk non abbandona la richiesta (N60, scelta di D), quindi con la rete muta un
      // «await» nudo teneva chiuso il quiz invece di aprirlo con «V_A» grezzo. 2 s come il tasto «Era giusta» più sotto.
      await Promise.race([caricaChunk('studio-verifica.js', () => typeof Rubrica !== 'undefined'), new Promise(r => setTimeout(r, 2000))]).catch(() => undefined);   // se non arriva il quiz parte: nessuna proposta, il voto lo dà chi studia
    }
    if (v.segnale.aborted) return;
    if (daSessione?.stato.finito === false && dati.domande.every(Banca.nascosta) || !dati.domande.length) {
      const n = Banca.nascoste(s.id).length; svuota(v.corpo);
      v.corpo.appendChild(h('div.vuoto.centro', null, 'Nessuna domanda trovata.', n ? h('button.btn', { onclick: () => Editor.ripristina(s.id, () => { v.chiudi(); void apri(pk, m, micro, s, gen, info); }) }, '↩︎ Ripristina le domande nascoste (' + n + ')') : null)); return;
    }
    // U-029: riaprire lo stesso quiz (dal piano, da «I miei quiz», dalla scheda) riprende la sessione non finita, se ha le stesse
    // domande di adesso (lette dalla banca o date): un sottoinsieme diverso fa un quiz nuovo; una domanda nascosta o ripristinata no (25/12), la sistema `accorda`
    const giaAperta = !daSessione && !diagnostica && !info?.verifica ? SessioneQuiz.aperta(s.id, micro, info?.modo, dati.domande.map(d => d.id)) : undefined;
    const adesso = giaAperta && dati.domande;   // la domanda può essere stata corretta mentre il quiz era chiuso
    if (giaAperta) dati = giaAperta.dati;
    const ripresa = daSessione || giaAperta;
    const app = h('div.qz-app'); svuota(v.corpo);
    if (info) v.corpo.appendChild(h('div.qz-testa', null, h('div.qz-occhiello', null, info.occh)));   // redesign 15/12: il titolo è già in testata (niente h1 doppio)
    else v.corpo.appendChild(h('div.qz-testa', null, h('div.qz-occhiello', null, (mat0(pk, m).nome || m) + ' · ' + micro + ' · scheda ' + s.k + ' di ' + s.n), h('h1.qz-h1', null, s.titolo)));   // 18/12: esercizi generati tolti (Fase 1)
    v.corpo.appendChild(app);
    // R3 U-022: app.innerHTML si riscrive a ogni risposta, quindi l'esito va annunciato da una zona che resta (testo del verdetto, nessun doppione)
    const esito = h('p.solo-lettori', { role: 'status', 'aria-live': 'polite' }); v.corpo.appendChild(esito);
    let P: Voce[] = [], tolte: Voce[] = [], cur = 0, ripasso = false, apertaX = false, finito = false, consegnato = false;
    // v0.54 (BP3): certezza prima della risposta (modo neuro), tempi per la fatica attentiva (zero token)
    let mq: ModoQ = info?.modo || modo(), storia: { ms: number; ok: boolean }[] = [], faticaOn = false, faticaZitta = 0;
    const rec: SessioneQuizRec = ripresa || { id: 'qs-' + uid(), type: 'quizsessione', updatedAt: 0, versione: 1,
      dispositivo: Privacy.idDispositivo(), pk, m, micro, scheda: s, dati, generato: !!gen, inizio: Date.now(), limite: info?.limite, calcolo: '',
      strumenti: info?.strumenti || { note: mq !== 'esame', calcolo: mq !== 'esame' }, stato: {} as StatoQuiz,
      ...(info ? { info: { occh: info.occh, titolo: info.titolo, modo: info.modo, verifica: info.verifica, diagnostica:info.diagnostica, focus: info.focus, misto: info.misto, fontiStudio:info.fontiStudio, ...(info.statiche ? { statiche: true } : {}) } } : {}) };
    if (!prova && !await SessioneQuiz.blocca(v.corpo.closest('.visore') as HTMLElement)) {
      v.chiudi(); avviso('Un quiz è già aperto in un’altra finestra. Chiudilo prima di riprendere.'); return;
    }
    let strumenti: ReturnType<typeof SessioneQuiz.collega> | undefined;
    const leggi = (): StatoQuiz => {
      P.forEach(x => { x.indice = dati.domande.indexOf(x.d); });
      return { P, cur, ripasso, apertaX, finito, registrato, mq, storia, faticaOn, faticaZitta, consegnato, tolte };
    };
    const salva = (fai?: () => void) => { if (!prova && strumenti) strumenti.salva(fai); else if (fai) fai(); };
    const archM = Dominio.archetipoMateria(m);
    // v0.52 (BP2): sequenza (ordine da ricostruire), abbinamento (coppie) e risposta aperta valutata con una rubrica locale
    const NOMI_TIPO: Record<string, string> = { mcq: 'Risposta multipla', fill: 'A completamento', sequenza: 'Metti in ordine', abbinamento: 'Collegamento', risposta_aperta_rubrica: 'Risposta aperta' };
    const codice = (d: DomB) => d.t === 'risposta_aperta_rubrica' && !!d.linguaCodice;
    const nuovoTipo = (d: DomB) => d.t === 'sequenza' || d.t === 'abbinamento' || d.t === 'risposta_aperta_rubrica';
    function ordineIniziale(d: DomB): number[] {
      if (d.t === 'mcq') return mescola(d.o!.map((_, k) => k));
      const n = d.t === 'sequenza' ? (d.sequenzaOk || []).length : d.t === 'abbinamento' ? (d.coppieOk || []).length : 0;
      let o = mescola(Array.from({ length: n }, (_, k) => k));
      for (let t = 0; t < 5 && n > 1 && o.every((v, k) => v === k); t++) o = mescola(o);   // mai già in ordine
      return o;
    }
    const leggiLista = (v: any): string[] => { try { const j = JSON.parse(String(v)); return Array.isArray(j) ? j : []; } catch (_) { return []; } };
    /** Legami di «Collegamento»; da una sessione di prima (testi in `picked` o `abb`) ogni testo prende la prima casella libera uguale. */
    function legamiDi(x: Voce): number[] {
      const cp = x.d.coppieOk || []; if (x.legami?.length === cp.length) return x.legami;
      const t = x.picked !== null ? leggiLista(x.picked) : x.abb || [], usati = new Set<number>(); delete x.abb;
      return x.legami = cp.map((_, k) => { const u = (j: number) => cp[j][1] === t[k], i = x.ord.find(j => !usati.has(j) && u(j)) ?? (x.picked !== null ? x.ord.find(u) : undefined) ?? -1; usati.add(i); return i; });
    }
    let presa = '', vistaRami: ResizeObserver | undefined;   // casella scelta («s0» a sinistra, «d2» a destra), in attesa dell'altra
    /** Tocco su una casella: due caselle di lati diversi si collegano; una casella già collegata scioglie il suo legame e resta scelta. */
    function toccaCasella(x: Voce, c: string): void {
      const lg = legamiDi(x), altra = presa, sin = c[0] === 's', i = +c.slice(1), k = sin ? i : lg.indexOf(i); let nuovo = -1;
      if (k >= 0 && lg[k] >= 0) lg[k] = -1; else if (altra === c) { presa = ''; rami(x); return; }
      presa = c;
      if (altra && altra[0] !== c[0]) {
        const s = sin ? i : +altra.slice(1), j = sin ? +altra.slice(1) : i, v = lg.indexOf(j); if (v >= 0) lg[v] = -1;
        lg[s] = j; nuovo = s; presa = '';
      }
      if (differita()) { if (lg.includes(-1)) delete x.risposta; else x.risposta = testiAbb(x); }
      rami(x, nuovo); salva();
    }
    const testiAbb = (x: Voce) => JSON.stringify(legamiDi(x).map(i => x.d.coppieOk![i][1]));
    /** Rami e stato delle caselle, senza ridisegnare la domanda (fuoco e scorrimento restano): a ogni tocco, ridisegno e cambio di misura. */
    function rami(x: Voce, nuovo = -1): void {
      const f = app.querySelector<HTMLElement>('.qz-abb'); if (!f) return;
      const cp = x.d.coppieOk || [], lg = legamiDi(x), a = data(x), n = lg.filter(i => i >= 0).length, el = (c: string) => f.querySelector<HTMLElement>('[data-abb="' + c + '"]')!;
      const pos = (c: string): PosMappa => { const e = el(c); return { x: e.offsetLeft, y: e.offsetTop, w: e.offsetWidth, h: e.offsetHeight }; };
      f.querySelector('svg')!.innerHTML = lg.map((i, k) => i < 0 ? '' : '<path class="mp-linea' + (a ? cp[i][1] === cp[k][1] ? ' ok' : ' ko' : k === nuovo ? ' nuovo' : '') + '" d="' + curvaRamo(pos('s' + k), pos('d' + i), a ? 12 : 0) + '"/>').join('');
      if (a) return;
      cp.forEach((_, k) => (['s', 'd'] as const).forEach(l => {
        const e = el(l + k), v = l === 's' ? lg[k] : lg.indexOf(k), t = testoPiano(cp[k][l === 's' ? 0 : 1]);
        e.classList.toggle('scelto', presa === l + k); e.classList.toggle('unito', v >= 0); e.setAttribute('aria-pressed', String(presa === l + k));
        e.setAttribute('aria-label', t + (v >= 0 ? ', collegato a ' + testoPiano(cp[v][l === 's' ? 1 : 0]) : presa === l + k ? ', scelto: tocca la casella da collegare' : ', da collegare'));
      }));
      const p = f.querySelector('p')!, msg = n === cp.length ? 'Tutte collegate. Tocca una casella per sciogliere il legame.' : n || presa ? 'Collegate ' + n + ' di ' + cp.length : 'Tocca una voce, poi la casella che le corrisponde.';
      if (p.textContent !== msg) p.textContent = msg;
      f.querySelector<HTMLButtonElement>('.btn')!.disabled = n < cp.length;
    }
    function areaNuoviTipi(x: Voce, a: boolean): string {
      const d = x.d;
      if (d.t === 'sequenza') {
        const seq = d.sequenzaOk || [], sel = x.sel || [];
        if (a) { const sc = leggiLista(x.picked);
          return '<ol class="qz-seq">' + sc.map((t, k) => '<li class="' + (t === seq[k] ? 'ok' : 'ko') + '">' + fmt(t) + segnoQz(t === seq[k]) + (t === seq[k] ? '' : ' <span class="tenue piccolo">Al posto ' + (k + 1) + ' va «' + fmt(seq[k]) + '»</span>') + '</li>').join('') + '</ol>'; }
        return '<ol class="qz-seq">' + sel.map(i => '<li>' + fmt(seq[i]) + '</li>').join('') + '</ol>'
          + '<div class="qz-opz">' + x.ord.filter(i => !sel.includes(i)).map(i => '<button type="button" class="qz-opz-b" data-seq="' + i + '"><span>' + fmt(seq[i]) + '</span></button>').join('') + '</div>'
          + (sel.length ? '<div class="chips"><button type="button" class="chip" data-az="seqreset">↺ Ricomincia l\'ordine</button></div>' : '<p class="tenue piccolo">Tocca gli elementi nell\'ordine giusto.</p>');
      }
      if (d.t === 'abbinamento') {
        // 22/12 (utente: «una diramazione simile alle nostre mappe concettuali»): due colonne di caselle, il ramo lo traccia rami()
        const cp = d.coppieOk || [], lg = legamiDi(x), segni = a ? lg.map((i, k) => i >= 0 && cp[i][1] === cp[k][1]) : [];
        const casella = (lato: 's' | 'd', i: number, k: number) => '<button type="button" class="qz-nodo' + (a && k >= 0 ? segni[k] ? ' ok' : ' ko' : '') + '" data-abb="' + lato + i + '"' + (a ? ' disabled' : '') + '><span>' + fmt(cp[i][lato === 's' ? 0 : 1]) + '</span>'
          + (a && lato === 's' ? segnoQz(segni[i]).replace('.</span>', ', collegato a ' + esc(testoPiano(cp[lg[i]]?.[1] || 'nessuna casella')) + '.</span>') + (segni[i] ? '' : '<span class="tenue piccolo">Va con «' + fmt(cp[i][1]) + '»</span>') : '') + '</button>';
        return '<form class="qz-abb" autocomplete="off"><svg class="qz-rami" aria-hidden="true"></svg><div class="qz-abb-c" role="group" aria-label="Voci">' + cp.map((_, k) => casella('s', k, k)).join('') + '</div><div class="qz-abb-c" role="group" aria-label="Da collegare">'
          + x.ord.map(i => casella('d', i, lg.indexOf(i))).join('') + '</div>' + (a ? '' : '<p class="tenue piccolo" role="status"></p><button type="submit" class="btn">Verifica</button>') + '</form>';
      }
      // v0.64: codice in monospazio senza correttore; dopo «Verifica» la rubrica propone il voto e decide l'utente
      const cod = codice(d), chiusa = a || !!x.daConf, ta = cod ? ' class="qz-codice' + (a ? ' ' + (x.ok ? 'ok' : 'ko') : '') + '" spellcheck="false" autocapitalize="off" autocorrect="off" placeholder="Scrivi il codice (' + esc(d.linguaCodice) + ')"'
        : ' placeholder="Scrivi la tua risposta con parole tue"' + (a ? ' class="' + (x.ok ? 'ok' : 'ko') + '"' : '');
      let o = '<form class="qz-fill qz-rub" autocomplete="off"><textarea id="qz-ans" rows="' + (cod ? 8 : 5) + '"' + ta + (chiusa ? ' disabled' : '') + '>' + (chiusa ? esc(x.picked) : '') + '</textarea>'
        + (chiusa ? '' : '<button type="submit" class="btn">Verifica</button><p class="tenue piccolo">Valutata sui punti chiave, senza AI: poi confermi tu il voto.</p>') + '</form>';
      if (x.daConf && x.voto) { const k = x.voto.coperti.length, n = k + x.voto.mancanti.length, du = x.voto.dubbi || [], no = x.voto.mancanti.filter(p => !du.some(y => y[0] === p));
        o += '<div class="qz-box qz-voto" role="group" aria-label="Conferma il voto">' + (!n ? '' : '<p><b>Coperti ' + k + '/' + n + ' punti chiave</b> · ' + (x.prop === undefined ? 'da controllare' : 'proposta: ' + (x.prop ? 'giusta' : 'sbagliata')) + '</p>')
          + du.map(y => '<p class="piccolo">' + esc(y[1]) + '</p>').join('')
          + (no.length ? '<p class="tenue piccolo">Non trovati: ' + no.map(fmt).join('; ') + '</p>' : '')
          + '<p class="tenue piccolo">Confronta con la risposta modello e decidi tu:</p><p class="' + (cod ? 'qz-codice' : '') + '">' + (cod ? esc(d.show) : fmt(d.show)) + '</p>'
          + '<div class="chips"><button type="button" class="chip' + (x.prop ? ' on' : '') + '" data-voto="1">✓ Era giusta</button><button type="button" class="chip' + (x.prop === false ? ' on' : '') + '" data-voto="0">✗ Era sbagliata</button></div></div>'; }
      return o;
    }
    /** Numero giusto o no, ma con un'unità che la domanda non chiede: si dice prima di giudicare. */
    const unitaInPiu = (val: string, d: DomB) => d.t === 'fill' && !d.num && GiudizioQuiz.giudica(val, d, PR) === null;
    const annulli = new Map<Voce, (solo?: boolean) => void>();
    let registrato = false, parziale = false;
    if (info && info.ferma) info.ferma(() => { if (!finito) consegna(); });
    const voce = (d: DomB): Voce => ({ d, ord: ordineIniziale(d), picked: null, ok: null, hid: [], sel: [], cert: null });
    /** 25/12: le domande nascoste escono dal quiz e restano da parte con la loro risposta; quelle ripristinate rientrano. `lista`: le domande del quiz adesso. */
    const accorda = (lista: DomB[] = []) => {
      const via = (x: Voce) => Banca.nascosta(x.d), qui = tolte.filter(x => !via(x)), n = P.slice(0, cur).filter(x => !via(x)).length;
      for (const d of lista) if (![...dati.domande, ...tolte.map(x => x.d)].some(y => y.id === d.id)) qui.push(voce(d));
      dati.domande = [...dati.domande, ...qui.map(x => x.d)].filter(d => !Banca.nascosta(d));
      tolte = [...tolte, ...P].filter(via); P = P.filter(x => !via(x)); if (!finito) P.push(...qui);
      cur = Math.max(0, Math.min(n, P.length - 1));
    };
    const nuovo = (idx: number[], rip: boolean) => {
      if (P.length) strumenti?.nuova();
      P = idx.map(i => voce(dati.domande[i])); tolte = tolte.map(x => voce(x.d));
      annulli.clear(); registrato = parziale = false; chiede = presa = '';
      storia = []; faticaOn = false; faticaZitta = 0;
      cur = 0; ripasso = rip; apertaX = false; finito = false; consegnato = false; disegnaQ(); v.corpo.scrollTop = 0;
    };
    const data = (x: Voce) => x.picked !== null && !x.daConf, fatta = (x: Voce) => !!x.annullata || data(x);
    // 22/12 (utente: chi apre la spiegazione prima di rispondere ha «invalidata la domanda»): prima un avviso, poi la domanda non si risponde più
    // 22/12 (B, sì dell'utente): anche «Modifica», che nell'editor mostra la risposta. `chiede` = azione in attesa della conferma
    let chiede: '' | 'fonti' | 'modifica' = '';
    const libera = (x: Voce) => fatta(x) || !!x.daConf || consegnato;   // la spiegazione non rivela più nulla che serva a rispondere
    function annullaDomanda(): void {
      const x = P[cur]; if (libera(x)) return;
      salva(() => {
        x.annullata = true; segnaMs(x); delete x.t0; x.cert = null; x.sel = []; delete x.legami; delete x.abb; delete x.bozza;
        chiede = presa = ''; apertaX = true;
      });
      disegnaQ(); esito.textContent = 'Domanda annullata: 0 punti, resta da ripassare.';
      app.querySelector<HTMLElement>('[data-az=fonti]')?.focus({ preventScroll: true }); app.querySelector('.qz-spiega')?.scrollIntoView({ block: 'nearest' });
    }
    /** La domanda è cambiata: le opzioni restano dov'erano sullo schermo e una risposta già data si rigiudica con la chiave nuova (voto, statistiche, ripasso). */
    function cambia(x: Voce, nd: DomB): void {
      const vecchie = x.d.o || [], scelta = typeof x.picked === 'number' ? x.ord[x.picked] : 0, usate = new Set<number>(), prendi = (j: number) => j < 0 || j >= nd.o!.length || usate.has(j) ? -1 : (usate.add(j), j);
      if (nd.t === 'mcq') {
        if (x.ord.length !== nd.o!.length) x.ord = mescola(nd.o!.map((_, j) => j));
        else x.ord = x.ord.map(oi => prendi(nd.o!.indexOf(vecchie[oi]))).map((j, k) => j < 0 ? prendi(x.ord[k]) : j).map(j => j < 0 ? prendi(nd.o!.findIndex((_, i) => !usate.has(i))) : j);
        x.hid = [];
      }
      const resta = typeof x.picked === 'number' && nd.o!.includes(vecchie[scelta]);   // riscritto il testo scelto: quel voto non si può rifare, resta com'è
      x.d = nd; if (!data(x)) { x.picked = null; x.ok = null; return; }
      const ok = nd.t === 'mcq' ? resta ? x.ord[x.picked as number] === 0 : x.ok : nd.t === 'fill' && !nd.num ? GiudizioQuiz.giusta(String(x.picked), nd, PR) : x.ok;
      if (ok !== x.ok) correggi(x, !!ok);
    }
    /** Il voto di una risposta già data cambia: statistiche, ripasso, piani e carte seguono quello nuovo. */
    function correggi(x: Voce, ok: boolean): void {
      salva(() => {
        const k = storia.findIndex(z => z.ms === (x.ms || 0) && z.ok === x.ok), f = annulli.get(x);
        x.ok = ok; delete x.srs; delete x.avv; if (!ok) delete x.era; if (x.cert) x.caso = Neuro.caso(x.cert, ok);
        if (!rivota(x, ok)) { if (k >= 0) storia[k].ok = ok; return; }   // rifatta dopo: piani e carte seguono la risposta più recente
        if (f) f(true);
        if (k >= 0) storia.splice(k, 1);
        chiudiOra(x, false, true);
      });
    }
    // 24/12 (sì dell'utente) «Era giusta»: sotto un completamento segnato sbagliato, in Allenamento. A parole la risposta entra fra le accettate della domanda
    // (record dell'utente, come «Modifica»); con un valore (cifre, numeri a parole o romani, nella chiave o nella risposta) cambia solo questo voto, se no un valore diverso sarebbe giusto per sempre.
    const puoEra = (x: Voce) => x.ok === false && x.d.t === 'fill' && mq !== 'esame' && !GiudizioQuiz.esclusa(String(x.picked), x.d);
    /** Lo dice studio-verifica.js, chiesto quando compare il tasto; se entro 2 s non c'è, cambia solo il voto. */
    const valore = (t: string, d: DomB) => Promise.race([Editor.carica().then(() => typeof EditorDomanda === 'undefined' || EditorDomanda.valore(t, d)), new Promise<boolean>(f => setTimeout(f, 2000, true))]).catch(() => true);
    async function era(x: Voce): Promise<void> {
      if (x.era ? !x.ok : !puoEra(x)) return;
      const d = x.d, t = String(x.picked), si = !x.era, voto = si ? !!(d.num || d.gen) || await valore(t, d) : !x.era!.t;
      if (si && (x.era || !puoEra(x) || x.d !== d || finito || v.segnale.aborted)) return;   // intanto un altro tocco, «Modifica» o la fine
      salva(() => {
        if (voto) { correggi(x, si); if (si) x.era = {}; return; }
        const id = 'mq-' + d.id, r = Banca.modDi(d), a0 = r?.campi?.a || d.a!, campi = { ...r?.campi, a: si ? a0.concat(t) : a0.filter(y => y !== t) }, nd: DomB = { ...d, ...campi, mod: true }, k = dati.domande.indexOf(d);
        // il record si toglie solo se era nato con questo tocco e le risposte tornano quelle di partenza: un altro dispositivo può averne aggiunta una
        if (!si && (!r || x.era!.nuovo && Object.keys(campi).length < 2 && JSON.stringify(campi.a) === JSON.stringify(r.originale?.a))) { if (r) Stato.elimina(id); delete nd.mod; }
        else Stato.salva({ ...(r || { id, type: 'modq', updatedAt: 0, qid: d.id, sk: d.sk || s.id, originale: Banca.pulisci(d) }), campi } as ModQ, true);
        if (k >= 0) dati.domande[k] = nd;
        cambia(x, nd); if (si) x.era = { t, nuovo: !r };
      });
      if (P[cur] !== x) return;
      disegnaQ(); esito.textContent = si ? 'Corretto.' : 'Annullato: la risposta torna sbagliata.';
      app.querySelector<HTMLElement>('.qz-era button')?.focus({ preventScroll: true });
    }
    function modifica(x: Voce): void {
      Editor.con(() => { if (P[cur] === x && !finito) Editor.apri(x.d, x.d.sk || s.id, nd => {
        const k = dati.domande.indexOf(x.d);
        if (!nd) { accorda(); if (P.length) disegnaQ(); else salva(() => v.chiudi()); return; }
        if (k >= 0) dati.domande[k] = nd;
        cambia(x, nd); disegnaQ();
      }, false, dati.focus || ''); });
    }
    const differita = () => mq === 'esame' && !consegnato;
    // F4 (fusione, B19): «perché è giusta?» su ~1 giusta su 5 (scelta fissa per domanda); riquadro e tasti nel chunk quiz-perche.js
    const perche = new Map<string, StatoPerche>(), toccaPerche = (d: DomB) => parseInt(Carte.hash(String(d.id || d.q)), 36) % 5 === 0;
    const boxPerche = (d: DomB): string => typeof QuizPerche !== 'undefined' ? QuizPerche.box(d, perche) : (void caricaChunk('quiz-perche.js', () => typeof QuizPerche !== 'undefined').then(disegnaQ, () => {}), '');
    function sposta(n: number): void {
      const x = P[cur];
      if (!fatta(x) && x.t0) { segnaMs(x); delete x.t0; }
      cur = n; apertaX = false; chiede = presa = ''; disegnaQ(); v.corpo.scrollTop = 0; entra(app, app.querySelectorAll(':is(.qz-sin, .qz-dx, .qz-cor) > *'));
      const q = app.querySelector<HTMLElement>('.qz-domanda'); if (q && document.activeElement === document.body) { q.tabIndex = -1; q.focus({ preventScroll: true }); }   // tastiera e lettore di schermo ripartono dalla domanda nuova
    }
    function consegna(): void {
      if (finito) return;
      salva(() => {
        if (differita()) {
          const attuale = P[cur];
          if (attuale.t0) { segnaMs(attuale); delete attuale.t0; }
          consegnato = true;
          for (const x of P) if (x.risposta !== undefined && x.picked === null) {
            x.cert = null;   // in Esame la certezza non conta, nemmeno se scelta prima di cambiare modalità
            valuta(x, x.risposta);
            if (x.picked !== null && !x.daConf) chiudiOra(x, false);
          }
        }
        const rubrica = P.findIndex(x => x.daConf);
        if (rubrica >= 0) { cur = rubrica; avviso('Conferma il voto delle risposte aperte prima del risultato.'); }
        else finito = true;
        disegnaQ();
      });
    }
    const punti = () => P.filter(x => x.ok).length;
    const corretta = (x: Voce) => x.ord.indexOf(0);
    const passi = (e: string | string[]) => '<ol class="qz-passi">' + (Array.isArray(e) ? e : [e]).map(t => { const m2 = String(t).match(/^([^:]{2,80}):\s([\s\S]*)$/); return '<li>' + (m2 ? '<b>' + fmt(m2[1]) + ':</b> ' + fmt(m2[2]) : fmt(t)) + '</li>'; }).join('') + '</ol>';
    /** v0.59.2: confutazioni per opzione nell'ordine di o[1..3]; i quiz da Drive/Gemini le hanno in spiegazioneDistrattori, non in ew. */
    const ewDi = (d: DomB): string[] => {
      if (d.ew && d.ew.length) return d.ew;
      const sd = d.spiegazioneDistrattori;
      if (!sd || d.t !== 'mcq') return [];
      return Array.isArray(sd) ? sd.slice(0, 3).map(String) : [1, 2, 3].map(k => sd[k] || '');
    };
    /** v0.59.2: spiegazione lunga a sezioni (COSA CHIEDE / CONCETTO… / IN SINTESI) → un passo per sezione. Le opzioni sono
     *  mescolate, quindi con le confutazioni per opzione le sezioni con le lettere A–D originali vengono omesse (le lettere a video sono altre). */
    const passiDi = (d: DomB, conConfutazioni: boolean): string => {
      const sez = typeof d.e === 'string' ? sezioniSpiegazione(d.e) : [];
      if (sez.length < 2) return passi(d.e);
      const tieni = sez.filter(x => !(conConfutazioni && /^(RISPOSTA ESATTA|PERCH)/.test(x.etichetta)));
      return passi(tieni.map(x => x.etichetta ? x.etichetta.charAt(0) + x.etichetta.slice(1).toLowerCase() + ': ' + x.testo : x.testo));
    };
    const spiegFonti = (d: DomB, nulla: boolean) => '<div class="qz-box qz-spiega"><span class="qz-etich">' + (nulla ? 'Domanda annullata · spiegazione' : 'Spiegazione') + ' dalle fonti</span>'
      + (d.cit || []).map(c => '<blockquote>«' + esc(c.t) + '»<span class="qz-chi">' + esc(c.f) + (urlSicuro(c.l) ? ' · <a href="' + esc(urlSicuro(c.l)) + '" target="_blank" rel="noopener noreferrer">apri la pagina</a>' : '') + '</span></blockquote>').join('')
      + (d.cl ? '<div class="qz-mia"><b>Spiegazione di Claude</b> ' + esc(d.cl) + '</div>' : '') + (!d.cit && !d.cl ? '<p>' + fmt(Array.isArray(d.e) ? d.e.join(' ') : d.e) + '</p>' : '') + '</div>';
    function correzione(x: Voce): string {
      const d = x.d, ew = ewDi(d), mc = d.t === 'mcq', parte = !x.ok && !!d.num && (x.visti || 0) < d.num.passi.length, simbolo = x.ok && d.t === 'fill' && GiudizioQuiz.simbolo(String(x.picked), d);   // M3: dopo un errore i passaggi uno alla volta, la risposta attesa con l'ultimo
      let s2 = bannerCaso(x) + (x.avv ? '<div class="qz-avviso">' + fmt(x.avv) + '</div>' : '') + '<div class="qz-box" id="qz-why"><span class="qz-etich">Correzione passo-passo</span><p class="qz-verdetto ' + (x.ok ? 'ok' : 'ko') + '">'
        + (x.ok ? 'Corretto.' : parte ? 'Non corretto. Prova a rifarlo un passaggio alla volta.' : mc ? 'Non corretto: la risposta giusta è ' + L[corretta(x)] + '.' : 'Non corretto: la risposta attesa è «' + fmt(d.show) + '».') + '</p>'
        + (x.ok && x.era ? '<div class="qz-era"><p class="tenue piccolo">' + (x.era.t ? 'Segnata giusta. «' + esc(x.era.t) + '» ora è fra le risposte accettate di questa domanda.' : 'Segnata giusta solo per questa volta: la risposta attesa non cambia.') + '</p><button type="button" class="chip" data-az="eraannulla">Annulla</button></div>'
          : puoEra(x) ? (Editor.carica().catch(() => {}), '<div class="qz-era"><button type="button" class="chip" data-az="eragiusta">Era giusta</button></div>') : '')
        + (simbolo ? '<p class="tenue piccolo">Si scrive «' + esc(simbolo) + '», con la maiuscola.</p>' : '')
        + (d.num ? PR.passiHtml(d.num, x.ok ? 9 : x.visti || 0, fmt) : passiDi(d, mc && ew.some(Boolean)));
      if (!x.ok && mc && typeof x.picked === 'number' && ew[x.ord[x.picked] - 1]) s2 += '<div class="qz-perche"><b>Perché la tua risposta è sbagliata</b><p>Hai scelto «' + fmt(d.o![x.ord[x.picked]]) + '»: ' + fmt(ew[x.ord[x.picked] - 1]) + '</p></div>';
      if (!x.ok && d.erroreTipico) s2 += '<div class="qz-perche"><b>Errore tipico</b><p>' + fmt(d.erroreTipico) + '</p></div>';
      if (x.voto) s2 += '<div class="qz-perche"><b>Punti chiave: ' + x.voto.coperti.length + ' su ' + (x.voto.coperti.length + x.voto.mancanti.length) + '</b>' + (x.voto.mancanti.length ? '<p>Mancano: ' + x.voto.mancanti.map(fmt).join('; ') + '</p>' : '') + (x.auto ? '<p class="tenue piccolo">Voto deciso da te: la rubrica proponeva «' + (x.prop ? 'giusta' : 'sbagliata') + '».</p>' : '') + '</div>';
      if (!x.ok && mc) { /* già sopra */ } else if (!x.ok && !mc && ew[0]) s2 += '<div class="qz-perche"><b>Perché la tua risposta è sbagliata</b><p>' + (x.picked && (d.t === 'fill' || d.t === 'risposta_aperta_rubrica') ? 'Hai scritto «' + esc(x.picked) + '». ' : '') + fmt(ew[0]) + '</p></div>';
      const tua = !x.ok && typeof x.picked === 'number' ? x.ord[x.picked] : -1;   // v0.59.2: anche dopo un errore, le confutazioni delle ALTRE opzioni
      if (mc && ew.some(Boolean)) s2 += '<details class="qz-altre"><summary>Perché le altre opzioni sono sbagliate</summary>' + ew.map((t, k) => ({ t, k, pos: x.ord.indexOf(k + 1) })).filter(z => z.t && z.k + 1 !== tua).sort((a, b) => a.pos - b.pos)
        .map(z => '<p><b>' + L[z.pos] + ') «' + fmt(d.o![z.k + 1]) + '»</b> — ' + fmt(z.t) + '</p>').join('') + '</details>';
      return s2 + '</div>';
    }
    /** v0.54 (BP3 §1.2): esito della matrice certezza × correttezza; per l'illusione il confronto è obbligatorio. */
    function bannerCaso(x: Voce): string {
      if (!x.caso || x.caso === 'standard') return '';
      const d = x.d, mc = d.t === 'mcq', oi = mc && typeof x.picked === 'number' ? x.ord[x.picked] : null;
      const giustaT = mc ? d.o![0] : String(d.show || (d.a || [''])[0]), tuaT = oi != null ? d.o![oi] : String(x.picked || '');
      const rif = d.sourceRef ? [titoloCitato(d.sourceRef), d.sourceRef.capitolo && 'cap. ' + d.sourceRef.capitolo].filter(Boolean).join(', ') : '';
      const pag = d.sourceRef && d.sourceRef.pagina ? ' <span class="linguetta" title="Pagina del libro">p. ' + esc(String(d.sourceRef.pagina)) + '</span>' : '';   // R13 A: la pagina come linguetta
      const dove = rif || d.r || Neuro.stepDi(d) || '';
      if (x.caso === 'illusione_competenza') {
        const l1 = Neuro.prontaL1(d, oi), tipo = oi != null ? Neuro.tipoDistrattore(d, oi) : null;
        return '<div class="qz-neuro ko"><b>⚠️ Illusione di competenza</b> — eri certo, ma la risposta è sbagliata. La rivedrai già oggi.' + (d.num ? '</div>' : ''   // M3: il risultato arriva con l'ultimo passaggio
          + '<div class="qz-contrasto"><p><span class="qz-tag">La tua</span> ' + fmt(tuaT) + '</p><p><span class="qz-tag">Corretta</span> ' + fmt(giustaT) + '</p>'
          + (tipo ? '<p class="tenue piccolo">Tipo di trappola: ' + esc(Neuro.NOMI_DISTR[tipo]) + '</p>' : '')
          + (l1 ? '<p>' + fmt(l1) + '</p>' : '<p class="tenue piccolo">Confronta i due enunciati: cosa cambia? Poi chiedi «🎯 Perché ho sbagliato».</p>') + '</div></div>');
      }
      if (x.caso === 'lucky_guess') return '<div class="qz-neuro">🍀 <b>Risposta fortunata</b> — giusta ma tirata a indovinare: non la considero imparata, torna entro domani.</div>';
      if (x.caso === 'padronanza') return '<div class="qz-neuro ok">🎯 <b>Padronanza</b> — certa e corretta: il prossimo ripasso si allontana (×1,25).</div>';
      return '<div class="qz-neuro">📌 <b>Lacuna nota</b> — sapevi di non saperlo: ripasso domani' + (dove || pag ? '. Torna alla teoria: ' + (dove ? '<b>' + esc(dove) + '</b>' : '') + pag : ' e rileggi la scheda di teoria') + '.</div>';
    }
    function riquadroAI(x: Voce): string {
      const nessunaAI = Dominio.senzaAI();   // v0.52: modalità «100% senza AI» → solo la spiegazione breve locale (se c'è)
      if (nessunaAI && !Locale.spiegazioneBreve(x.d.e)) return '';
      const a = x.ai, b = (l: string, n: string) => '<button type="button" class="chip' + (a && a.l === l ? ' on' : '') + '" data-ai="' + l + '">' + n + '</button>';
      let o = '';
      if (a) o = a.attesa ? '<p class="tenue">Genero la spiegazione…</p>' : a.errore ? '<p class="tenue">⚠️ ' + esc(a.errore) + '</p>'
        : '<div class="qz-ai-testo">' + esc(String(a.testo).replace(/\*\*([^*\n]+)\*\*/g, '$1')) + '</div><div class="qz-ai-piede"><span>' + esc(a.modello || '') + '</span><button type="button" class="chip" data-ai="' + a.l + '" data-forza="1">↻ Rigenera</button></div>';
      return '<div class="qz-box qz-ai"><span class="qz-etich">✨ Spiegazione AI</span><div class="chips">' + (!x.ok && x.picked !== null ? b('perche', '🎯 Perché ho sbagliato') : '') + b('breve', 'Breve') + (nessunaAI ? '' : b('media', 'Media') + b('dettagliata', 'Dettagliata')) + '</div>' + (nessunaAI ? o.replace(/<button[^>]*data-forza[^>]*>[^<]*<\/button>/, '') : o) + '</div>';
    }
    /** R3 U-022: i puntini dicono a parole ciò che mostrano col colore (in Esame l'esito resta nascosto fino alla fine). */
    function metroTesto(esame: boolean): string {
      if (esame) return 'Domanda ' + (cur + 1) + ' di ' + P.length;
      const ok = P.filter(y => y.ok === true).length, ko = P.filter(y => y.ok === false).length;
      const nu = P.filter(y => y.annullata).length;
      return ok + ' corrette, ' + ko + ' sbagliate, ' + (nu ? nu + (nu > 1 ? ' annullate, ' : ' annullata, ') : '') + (P.length - ok - ko - nu) + ' da fare';
    }
    let disegnata: Voce | null = null, conRisposta = false, posto: number[] = [], inAttesa = 0;
    const colonne = () => [...app.querySelectorAll('.qz-due > div')];
    const rimetti = () => colonne().forEach((e, i) => { if (posto[i]) e.scrollTop = posto[i]; });
    function disegnaQ(): void {
      strumenti?.aggiorna();
      salva();
      if (finito) { risultato(); return; }
      const x = P[cur], d = x.d, a = data(x), nulla = !!x.annullata, mc = d.t === 'mcq';
      if (!a && !nulla && !x.t0) x.t0 = Date.now();
      const neuroQ = mq === 'neuro', esame = differita();
      let s2 = (faticaOn ? '<div class="qz-neuro qz-fatica" role="status">😮‍💨 ' + esc(Neuro.TESTO_FATICA) + '<div class="chips"><button type="button" class="chip" data-az="pausa">⏸ Pausa 3 minuti</button><button type="button" class="chip" data-az="continua">Continua</button><button type="button" class="chip" data-az="chiudisess">Chiudi la sessione</button></div></div>' : '')
        + '<div class="qz-metro" role="img" aria-label="' + esc(metroTesto(esame)) + '" style="--n:' + P.length + '">' + P.map((y, k) => '<span class="' + (esame ? (k === cur ? 'ora' : '') : y.ok === null ? (k === cur ? 'ora' : y.annullata ? 'nulla' : '') : y.ok ? 'ok' : 'ko') + '"></span>').join('') + '</div>'
        + '<div class="qz-stat"><span>Domanda <b>' + rulloHtml('qz-dom', String(cur + 1)) + '</b> di ' + P.length + (ripasso ? ' · ripasso errori' : '') + (esame ? ' · Correzione alla consegna' : '<span class="qz-punteggio"> · Punteggio <b>' + punti() + '</b></span>') + '</span>'
        + '<span class="qz-stat-az"><button type="button" class="chip piccolo" data-az="modo" title="Cambia modalità">' + (neuroQ ? '🧠 Allenamento' : '📝 Esame') + '</button>'
        + (Ascolta.puo() ? '<button type="button" class="chip piccolo' + (Ascolta.on() ? ' on' : '') + '" data-az="ascolta" aria-pressed="' + Ascolta.on() + '" aria-label="Ascolta" title="Leggi ad alta voce">🔊</button>' : '') + '</span></div>'
        + '<section class="qz-carta' + (appena === x && a ? ' qz-appena' : '') + ' qz-due"><div class="qz-sin">' + (nulla ? '<p class="qz-nulla"><b>Domanda annullata</b> 0 punti, resta da ripassare</p>' : '') + '<div class="qz-qtesta"><span class="qz-liv lv-' + esc(d.lv) + '">' + esc(d.lv) + '</span><span>' + (d.num ? 'Problema con calcolo' : NOMI_TIPO[d.t] || NOMI_TIPO.fill) + '</span>'
        // R13 A (13/12): firma «p. 42», la pagina del libro da cui viene la domanda (non in Esame: la prova resta senza rimandi)
        + (!esame && d.sourceRef?.pagina ? '<span class="linguetta" title="Pagina del libro">p. ' + esc(String(d.sourceRef.pagina)) + '</span>' : '') + '</div>';
      for (const g of d.img || []) if (dati.immagini[g.i]) s2 += '<figure class="qz-fig"><button type="button" class="qz-zoom-b" data-zoom="' + esc(g.i) + '" aria-label="Ingrandisci immagine">' + svgSicuro(dati.immagini[g.i]) + '</button><figcaption>' + esc(g.cap) + (g.f ? ' · ' + esc(g.f) : '') + '</figcaption></figure>';
      s2 += '<p class="qz-domanda">' + (d.t === 'fill' ? fmtQ(d.q) : fmt(d.q)) + '</p>';
      // redesign 15/12 (unslop, U-104): gli aiuti vanno sotto le risposte, così a 360 × 780 le risposte si vedono senza scorrere
      const vedi = apertaX && libera(x);
      let aiuti = esame ? '' : '<div class="chips qz-aiuti">';
      if (mc && !esame) { const rest = 2 - x.hid.length; aiuti += '<button type="button" class="chip" data-az="aiuto"' + (a || nulla || rest <= 0 ? ' disabled' : '') + '>💡 Suggerimento (' + rest + ')</button>'; }
      if (!esame) aiuti += '<button type="button" class="chip' + (vedi ? ' on' : '') + '" data-az="fonti" aria-expanded="' + (vedi || chiede === 'fonti') + '">📖 Spiegazione</button>' + (d.gen || d.num || nuovoTipo(d) ? '' : '<button type="button" class="chip" data-az="modifica">✏️ Modifica</button>') + (d.mod ? '<span class="qz-mod">modificata</span>' : '') + '</div>';
      if (vedi && !esame) aiuti += spiegFonti(d, nulla);
      if (chiede && !esame) aiuti += '<div class="qz-box qz-chiede" role="group" aria-labelledby="qz-chiede"><p id="qz-chiede"><b>' + (chiede === 'fonti' ? 'Aprirla' : 'Modificarla ora') + ' annulla la domanda:</b> 0 punti e non potrai più rispondere.</p><div class="chips"><button type="button" class="chip" data-az="' + chiede + '">Rispondo prima io</button><button type="button" class="chip" data-az="fontisi">Apri lo stesso</button></div></div>';
      if (neuroQ && !a && !nulla) s2 += '<div class="qz-cert" role="group" aria-label="Quanto sei sicuro?"><span class="tenue piccolo">Quanto sei sicuro?</span><div class="chips">'
        + ([1, 2, 3] as Certezza[]).map(c => '<button type="button" class="chip' + (x.cert === c ? ' on' : '') + '" aria-pressed="' + (x.cert === c) + '" aria-keyshortcuts="' + c + '" aria-label="' + NOMI_CERT[c] + ' (tasto ' + c + ')" data-cert="' + c + '">' + ['', 'Indovino', 'Abbastanza', 'Sicuro'][c] + '</button>').join('') + '</div></div>';
      s2 += '</div><div class="qz-dx">';
      if (mc) {
        s2 += '<div class="qz-opz">' + x.ord.map((oi, k) => {
          let c = 'qz-opz-b', tag = ''; const off = x.hid.includes(k);
          if (a) { if (oi === 0) { c += ' ok'; tag = '<span class="qz-tag">Risposta corretta</span>'; } else if (k === x.picked) { c += ' ko'; tag = '<span class="qz-tag"><span class="qz-esito-no">Sbagliata</span> · la tua risposta</span>'; } else c += ' spento'; }
          if (esame && x.risposta === k) { c += ' on'; tag = '<span class="qz-tag">Scelta salvata</span>'; }
          if (off && !(a && oi === 0)) c += ' escluso';
          return '<button type="button" class="' + c + '" data-k="' + k + '"' + (a || off ? ' disabled' : '') + '><span class="qz-lett">' + L[k] + '</span><span>' + fmt(d.o![oi]) + tag + '</span>' + (a && oi === 0 ? SPUNTA_QZ : '') + '</button>';
        }).join('') + '</div>';
      } else if (nuovoTipo(d)) s2 += areaNuoviTipi(x, a);
      else s2 += '<form class="qz-fill" autocomplete="off"><input id="qz-ans" type="text" enterkeyhint="done" autocapitalize="none" autocorrect="off" spellcheck="false" placeholder="La tua risposta"' + (a ? ' disabled class="' + (x.ok ? 'ok' : 'ko') + '" value="' + esc(x.picked) + '"' : '') + '>' + (a ? (x.ok ? '' : '<p class="qz-esito-no">Sbagliata</p>') : '<button type="submit" class="btn">Verifica</button><p class="tenue piccolo">' + (d.num ? PR.nota(d.num) : 'Maiuscole e accenti non contano.') + '</p>') + '</form>';
      s2 += aiuti + '</div><div class="qz-cor">';
      if (a) s2 += correzione(x) + (x.ok && !esame && toccaPerche(d) ? boxPerche(d) : '') + riquadroAI(x);
      if (esame) s2 = s2.replace(/>Verifica<\/button>/g, '>Salva risposta</button>');
      const ultima = cur === P.length - 1;
      s2 += '</div><div class="qz-nav"><button type="button" class="btn neutro" data-az="prec"' + (cur === 0 ? ' disabled' : '') + '>◀ Indietro</button><button type="button" class="btn' + (a || nulla ? '' : ' neutro') + '" data-az="avanti">' + (ultima ? 'Vedi il risultato' : a || nulla ? 'Avanti ▶' : 'Salta ▶') + '</button></div></section>';
      // 21/12 quiz in orizzontale: .qz-sin, .qz-dx e .qz-cor sono colonne con scorrimento proprio (in verticale non hanno riquadro); lo stesso quesito ridisegnato resta dov'era, appena risposto riparte dall'alto
      if (disegnata !== x || conRisposta !== !!a) posto = []; else if (!inAttesa) posto = colonne().map(e => e.scrollTop);
      disegnata = x; conRisposta = !!a;
      app.innerHTML = s2;
      // annullata: domanda, figura e risposte come il testo già passato della lezione, fuori portata anche per tastiera e lettore di schermo
      if (nulla) app.querySelectorAll<HTMLElement>('.qz-fig, .qz-domanda, .qz-dx > :not(.qz-aiuti, .qz-box)').forEach(e => { e.inert = true; e.classList.add('qz-spenta'); });
      const tAsc = app.querySelector<HTMLElement>('[data-az="ascolta"]'); if (tAsc) Ascolta.tasto(tAsc);   // 154: tenuto premuto, la voce
      if (tAsc && Ascolta.on() && claudeRuntime()) { if (!slAsc.isConnected) v.barra.prepend(slAsc); Ascolta.posto(slAsc); } else slAsc.remove();   // L2: nella testata (entro 120 px dall'alto), non sopra i tasti
      strumenti?.disegna();
      rimetti(); inAttesa = inAttesa || requestAnimationFrame(() => { inAttesa = 0; rimetti(); });   // di nuovo prima della pittura: quiz-pilota.js cambia le altezze un istante dopo
      // R5 (16/12, scelta D4): dopo la risposta, mai in Esame (nemmeno a prova consegnata), la foto della pagina citata (quiz-foto.js)
      if (a && mq !== 'esame' && d.cit) void caricaChunk('quiz-foto.js', () => typeof QuizFoto !== 'undefined').then(() => QuizFoto.metti(app, d), () => 0);
      const bozza = app.querySelector<HTMLInputElement | HTMLTextAreaElement>('#qz-ans');
      if (bozza && !a && !nulla && !x.daConf) bozza.value = x.bozza || '';
      vistaRami?.disconnect(); const abb = app.querySelector('.qz-abb');
      if (abb) { rami(x); (vistaRami = new ResizeObserver(() => rami(x))).observe(abb); }   // rotazione, finestra, testo più grande: i rami seguono le caselle
      // NB-3: con «Ascolta» la voce legge la domanda (opzioni nell'ordine a schermo) e, dopo la risposta, l'esito; in esame solo la domanda
      if (!nulla && detto !== cur + (a ? '+' : '') && (!a || !esame)) { detto = cur + (a ? '+' : '');
        Ascolta.dici(() => a ? d.num && !x.ok ? [{ app: 'Sbagliato.', en: 'Wrong.' }, x.avv || ''] : VoceStudio.esito(x.ok, mc ? d.o![0] : String(d.show || ''), Array.isArray(d.e) ? d.e.join(' ') : d.e) : VoceStudio.domanda(d.q, mc ? x.ord.map(oi => d.o![oi]) : [])); }
      if (!a && !nulla && d.t === 'fill') { const i = app.querySelector('#qz-ans') as HTMLInputElement; if (i && matchMedia('(hover:hover)').matches) i.focus({ preventScroll: true }); }
    }
    function rispondi(val: number | string): void {
      const x = P[cur]; if (finito || consegnato || fatta(x) || x.daConf) return;
      { const m = x.d.num && typeof val === 'string' && PR.manca(val, x.d.num); if (m) { avviso(m); return; } }
      if (typeof val === 'string' && unitaInPiu(val, x.d)) { avviso(AVV_UNITA); return; }
      if (differita()) {
        if (typeof val === 'string' && !GiudizioQuiz.norma(val)) { avviso('Scrivi una risposta.'); return; }
        x.risposta = val; segnaMs(x); x.t0 = Date.now();
        disegnaQ(); return;
      }
      if (mq === 'neuro' && !x.cert) { avviso(AVV_CERT); const c = app.querySelector('.qz-cert'); if (c) c.scrollIntoView({ block: 'nearest' }); return; }
      segnaMs(x);
      valuta(x, val);
      if (x.picked === null) return;
      if (x.daConf) { disegnaQ(); return; }
      chiudi(x);
    }
    function valuta(x: Voce, val: number | string): void {
      if (typeof val === 'number') { x.picked = val; x.ok = x.ord[val] === 0; }
      else {
        if (!GiudizioQuiz.norma(val)) { avviso('Scrivi una risposta.'); return; }
        const d = x.d; x.picked = val.trim();
        if (d.t === 'sequenza') { const sc = leggiLista(val); x.ok = sc.length === (d.sequenzaOk || []).length && sc.every((t, k) => t === d.sequenzaOk![k]); }
        else if (d.t === 'abbinamento') { const sc = leggiLista(val); x.ok = (d.coppieOk || []).every((c, k) => sc[k] === c[1]); }
        else if (d.t === 'risposta_aperta_rubrica') {   // v0.64: proposta della rubrica; il voto lo conferma l'utente (confermaVoto)
          const r = typeof Rubrica !== 'undefined' ? Rubrica.valuta(val, d.rubricaPunti || []) : null;
          const n = d.rubricaPunti?.length || 1; x.voto = { coperti: r?.coperti || [], mancanti: r?.mancanti || [], dubbi: r?.dubbi || [] };
          x.prop = !r || r.punteggio < 0.6 && (r.coperti.length + r.dubbi.length) / n >= 0.6 ? undefined : r.punteggio >= 0.6; x.daConf = true; x.ok = null;   // se decide un dubbio, nessuna proposta
          return;
        }
        else if (d.num) { const r = PR.valuta(val, d.num); x.ok = r.ok; x.avv = r.motivo; }
        else x.ok = GiudizioQuiz.giusta(val, d, PR);
      }
    }
    /** v0.64: voto confermato → FSRS e statq; auto:true solo se diverso da quello proposto. */
    function confermaVoto(x: Voce, ok: boolean): void {
      if (!x.daConf) return;
      // dubbio sciolto a favore: quei punti non restano fra i mancanti
      const v = x.voto, du = (ok && x.prop === undefined && v?.dubbi || []).map(y => y[0]); if (v && du.length) x.voto = { coperti: [...v.coperti, ...du], mancanti: v.mancanti.filter(p => !du.includes(p)) };
      x.daConf = false; x.ok = ok; x.auto = x.prop !== undefined && ok !== x.prop;
      chiudi(x);
      if (consegnato) consegna();
    }
    function chiudi(x: Voce): void {
      salva(() => chiudiOra(x));
    }
    function chiudiOra(x: Voce, mostra = true, gia = false): void {   // gia: il voto è stato corretto, la risposta è già contata
      const annulla = diagnostica ? null : registraStat(x, gia);
      if (annulla) annulli.set(x, annulla);
      // v0.54 (BP3 §1.3): fatica attentiva — banner non bloccante, al massimo una volta ogni 5 risposte
      storia.push({ ms: x.ms || 0, ok: !!x.ok });
      if (mostra) Tocco.suono(x.ok ? 'giusta' : 'sbagliata');
      if (mostra && x.ok === false && (x.d.cit?.length || x.d.cl)) apertaX = true;   // D3 (K-21): dopo un errore la spiegazione dalle fonti è già aperta (prima il pilota cliccava il pulsante)   // D2: in Esame (risultato a fine prova) nessun suono rivela l'esito
      if (faticaZitta > 0) faticaZitta--;
      else if (Neuro.fatica(storia.map(z => z.ms), storia.map(z => z.ok)).allarme) { faticaOn = true; faticaZitta = 5; }
      // 22/12 (B, sì dell'utente): tolto l'annullo di 8 s della singola risposta (v0.48): compariva solo con la correzione già a schermo.
      // In Esame la risposta si cambia fino alla consegna; `annulli` resta per ritirare l'intero risultato
      if (!x.ok && !x.d.num) { const dk = x.d.dk && typeof x.picked === 'number' && x.ord[x.picked] > 0 ? x.d.dk[x.ord[x.picked] - 1] : null; x.avv = Regole.avvisoRisposta(x.d, dk);
        // v0.52 (BP2 §3): diagnostica locale secondo l'archetipo della materia (zero token)
        if (x.d.t === 'mcq' || x.d.t === 'fill') {
          const sc = typeof x.picked === 'number' ? x.d.o![x.ord[x.picked]] : String(x.picked || ''), gi = x.d.t === 'mcq' ? x.d.o![0] : (x.d.a || [x.d.show || ''])[0];
          const dg = Locale.diagnosticaPerArchetipo(x.d.archetipo || Dominio.archetipoMateria(m), { scelta: sc, corretta: gi, domanda: x.d.q, opzioni: x.d.o });
          if (dg && dg !== x.avv) x.avv = x.avv ? x.avv + ' · ' + dg : dg;
        }
      }
      if (!mostra) return;
      appena = x; disegnaQ(); appena = null;
      esito.textContent = app.querySelector('.qz-verdetto')?.textContent || '';
      const w = app.querySelector('#qz-why'); if (w) w.scrollIntoView({ block: 'nearest' });
    }
    async function chiediAI(l: string, forza: boolean): Promise<void> {
      const x = P[cur], d = x.d, mc = d.t === 'mcq';
      const dd: DatiDomanda = { q: d.q, opts: mc ? x.ord.map(i => d.o![i]) : [], corretta: mc ? d.o![0] : (d.show || (d.a || [''])[0]),
        scelta: x.ok ? '' : mc ? (typeof x.picked === 'number' ? d.o![x.ord[x.picked]] : '') : String(x.picked || ''),
        cit: (d.cit || []).map(c => c.t).join('\n'), passi: (Array.isArray(d.e) ? d.e : [d.e]).join(' '), titolo: (mat0(pk, m).nome || m) + ' — ' + s.titolo,
        archetipo: d.archetipo || Dominio.archetipoMateria(m), nomeMateria: Stato.prendi<MateriaRec>('mat-' + m) ? undefined : (mat0(pk, m).nome || nomeMateria(m)) };
      const id = Spiega.idDi(dd, l), c = Stato.prendi<Spiegazione>(id);
      // v0.54 (BP3 §2): imbuto AI — livello 0 locale → livello 1 spiegazione già pronta / salvata → livello 2 micro-chiamata (≤350 token)
      if (l === 'perche' || l === 'breve') {
        const oi = mc && typeof x.picked === 'number' ? x.ord[x.picked] : null;
        // 11/12 notte, variante L blocco 3: senza AI o senza rete la frase citata dal libro, al posto dell'errore; 12/12: senza frase, la pagina della fonte
        const pg = d.sourceRef?.pagina, fonte = l === 'perche' && (dd.cit || pg) ? { l, testo: dd.cit ? '«' + dd.cit + '»' : 'Rileggi p. ' + pg + ': lì c’è la risposta.', modello: 'Dalla fonte, senza AI' } : null;
        x.ai = { l, attesa: true }; disegnaQ();
        try {
          const r = await Neuro.imbuto(d, l === 'perche' ? oi : null, {
            forza, senzaAI: Dominio.senzaAI(),
            locale: () => l === 'breve' ? Locale.spiegazioneBreve(d.e) : null,
            cache: () => c && !c.deleted ? c.testo : null,
            micro: async () => {
              const tipo = oi != null ? Neuro.tipoDistrattore(d, oi) : null;
              const p = Neuro.promptMicro({ q: testoPiano(d.q), corretta: testoPiano(dd.corretta), scelta: testoPiano(dd.scelta || ''), archetipo: dd.archetipo, tono: Dominio.profilo().tonoSpiegazioneAI, car: carattereWind('errore'), tipoDistr: tipo, cit: testoPiano(dd.cit) });
              const g = await IA.testo([{ role: 'user', content: p }], 'micro', { maxOut: Neuro.MAX_TOKEN_MICRO, temp: 0.3, archetipo: dd.archetipo });
              Stato.salva({ id, type: 'spiegazione', updatedAt: 0, q: dd.q, giusta: dd.corretta, livello: l, testo: g.testo, modello: g.modello, quiz: dd.titolo } as Spiegazione, true);
              return { testo: g.testo, modello: g.modello };
            },
          });
          x.ai = r ? { l, testo: r.testo, modello: r.modello + (r.livello < 2 ? '' : ' · micro') } : fonte || { l, errore: 'Nessuna spiegazione pronta e AI disattivata.' };
        } catch (e) { x.ai = fonte || { l, errore: maiuscola(IA.leggibile(e)) }; }
        if (P[cur] === x) disegnaQ();
        return;
      }
      if (c && !c.deleted && !forza) { x.ai = { l, testo: c.testo, modello: c.modello + ' · salvata' }; disegnaQ(); return; }
      // v0.43 memoria: se dopo una spiegazione più corta ne chiede una più lunga, la corta non bastava → lezione
      if (x.ai && x.ai.testo && (l === 'dettagliata' || (l === 'media' && x.ai.l === 'breve')) && x.ai.l !== l) MemoriaIA.nota('spiegazioni', 'lezione', 'piu-passaggi-' + norm(mat0(pk, m).nome || m), 'In ' + (mat0(pk, m).nome || m) + ' lo studente chiede spesso più dettagli: anche nelle spiegazioni brevi non saltare i passaggi intermedi.');
      x.ai = { l, attesa: true }; disegnaQ();
      try {
        const g = await Spiega.genera(dd, l);
        Stato.salva({ id, type: 'spiegazione', updatedAt: 0, q: dd.q, giusta: dd.corretta, livello: l, testo: g.testo, modello: g.modello, quiz: dd.titolo } as Spiegazione, true);
        x.ai = { l, testo: g.testo, modello: g.modello };
      } catch (e) { x.ai = { l, errore: maiuscola(IA.leggibile(e)) }; }
      if (P[cur] === x) disegnaQ();
    }
    let festeggiato = false;   // D2: il suono di fine quiz una volta sola, anche se il risultato si ridisegna
    function risultato(): void {
      if (!festeggiato) { festeggiato = true; Tocco.suono('traguardo'); }
      const { tot, ok, pct, liv, deb, sb } = disegnaRisultatoQuiz(app, P, mq === 'esame', numeri,
        numeri && !prova && !info?.sessione && !info?.verifica, Banca.nascoste(s.id).length, fmt, esc, passi, rec);
      v.corpo.scrollTop = 0;
      const r: RisultatoQuiz = { domandeSvolte: P.filter(x => !x.annullata).map(x => x.d.q), imc: 'quiz-risultato', pct, giuste: ok, totale: tot, livelli: liv, debole: deb ? deb[0] : null, errori: ripasso,
        sbagliate: sb.filter(x => !x.annullata).map(x => [x.d.q, x.d.t === 'mcq' ? x.d.o![0] : String(x.d.show || ''), (Array.isArray(x.d.e) ? x.d.e.join(' ') : x.d.e)] as [string, string, string]) };
      // blocco 5: dettagli per il riquadro «Consolida»; blocco 6: tutte le risposte, per la padronanza per concetto (esercizi a numeri esclusi)
      r.titoloScheda = s.titolo; if (dati.focus) r.focus = dati.focus;
      r.dettagli = P.filter(x => !x.d.gen && x.ok != null).map(x => {
        const oi = !x.ok && x.d.t === 'mcq' && typeof x.picked === 'number' ? x.ord[x.picked] : 0;
        return { id: x.d.id, q: x.d.q, giusta: x.d.t === 'mcq' ? x.d.o![0] : String(x.d.show || ''), spieg: Array.isArray(x.d.e) ? x.d.e.join(' ') : x.d.e, ok: !!x.ok, caso: x.caso,
          ...(x.d.concetto ? { concetto: x.d.concetto } : {}), ...(x.consultataFonte ? { consultataFonte: true } : {}),
          ...(oi ? { scelta: x.d.o![oi], perche: ewDi(x.d)[oi - 1] || undefined } : {}) };
      });
      if (registrato) return;
      salva(() => registraRisultato(r));
    }
    function registraRisultato(r: RisultatoQuiz): void {
      registrato = true;
      const mt = rec.info?.misto; if (mt) { r.rifatto = ripasso || !!mt.consegnato; mt.consegnato = true; }   // nello storico entra solo la prima consegna, anche dopo un riavvio
      r.tentativo = rec.id;r.completo = !parziale && P.every(fatta); if (parziale && !ripasso) r.verifica = true;   // chiuso prima: contano i concetti delle risposte date, non il punteggio né il ripasso della scheda
      // «Annulla» del risultato: via anche i conteggi delle singole risposte. Dopo una riapertura `annulli` è vuoto, ma ogni risposta porta il suo `conto`; rifarlo non toglie altro.
      const giu = Array.from(annulli.values()).reverse(), date = P, ritira = () => { giu.forEach(fn => fn()); date.forEach(x => rivota(x, null)); };
      if (!gen && !diagnostica) Cattura.salva(s.id, r, ritira);
      if (prova && info && info.fine) info.fine(r, ritira);   // U-073: la prova a freddo riceve il risultato (non salvato altrove)
      if (gen && !diagnostica && info && info.verifica) { r.verifica = true; if (info.focus) r.focus = info.focus; if (info.fine) info.fine(r, ritira); else Cattura.salva(s.id, r, ritira); }   // F1/F2 (S9): mini-verifica dei concetti
      if (gen && !diagnostica && Stato.prendi<QCreato>(s.id)?.type === 'qcreato') Cattura.salva(s.id, r, ritira);
    }
    app.addEventListener('input', () => {
      if (finito) return;
      const campo = app.querySelector<HTMLInputElement | HTMLTextAreaElement>('#qz-ans');
      if (campo) P[cur].bozza = campo.value;
      if (differita()) {
        const x = P[cur], val = campo ? campo.value : '';
        if (val.trim()) x.risposta = val; else delete x.risposta;
      }
      salva();
    });
    app.addEventListener('click', ev => {
      const b = (ev.target as Element).closest('button') as HTMLButtonElement | null; if (!b || b.disabled) return;
      if (b.dataset.zoom) {
        // allineamento 1 della 153 (17/12): l'unico visore delle figure (due dita, +/−, Esc), quello della lezione
        const k = h('div'); k.innerHTML = svgSicuro(dati.immagini[b.dataset.zoom] || '');
        void caricaFigure().then(() => FigureLibro.zoom(b, k.firstElementChild || k, { dida: b.closest('figure')?.querySelector('figcaption')?.textContent || 'Immagine' }), () => avviso('Visore non disponibile: riprova con la rete.'));
        return;
      }
      if (b.closest('.qz-spenta')) return;
      if (b.dataset.k != null) { rispondi(parseInt(b.dataset.k, 10)); return; }
      if (b.dataset.seq != null) {   // v0.52: sequenza, un tocco per elemento; completata → si verifica
        const x = P[cur], seq = x.d.sequenzaOk || []; x.sel = (x.sel || []).concat(parseInt(b.dataset.seq, 10));
        if (x.sel.length >= seq.length) rispondi(JSON.stringify(x.sel.map(i => seq[i]))); else disegnaQ();
        return;
      }
      if (b.dataset.abb) { toccaCasella(P[cur], b.dataset.abb); return; }
      if (b.dataset.voto) { confermaVoto(P[cur], b.dataset.voto === '1'); return; }
      if (b.dataset.ai) { chiediAI(b.dataset.ai, !!b.dataset.forza); return; }
      if (b.dataset.cert) { const x = P[cur]; if (!fatta(x)) { x.cert = +b.dataset.cert as Certezza; chiudiAvviso(AVV_CERT); disegnaQ(); } return; }
      if (b.dataset.exp) { esporta(dati.domande, b.dataset.exp as any, info ? info.titolo : s.titolo, archM); return; }
      const az = b.dataset.az, x = P[cur];
      if (az && /^pq/.test(az) && typeof QuizPerche !== 'undefined') { void QuizPerche.azione(az, x.d, perche, app, disegnaQ); return; }
      if (az === 'aiuto') { const lib = x.ord.map((oi, k) => oi !== 0 && !x.hid.includes(k) ? k : -1).filter(k => k >= 0); if (lib.length) x.hid.push(lib[Math.floor(Math.random() * lib.length)]); disegnaQ(); }
      else if (az === 'fonti' || az === 'modifica' && !libera(x)) {
        if (libera(x)) apertaX = !apertaX; else { chiede = chiede === az ? '' : az; apertaX = false; }
        disegnaQ(); if (chiede) { const c = app.querySelector<HTMLElement>('.qz-chiede'); c?.querySelector('button')?.focus({ preventScroll: true }); c?.scrollIntoView({ block: 'nearest' }); }
      }
      else if (az === 'fontisi') { const poi = chiede; annullaDomanda(); if (poi === 'modifica') modifica(x); }
      else if (az === 'modo') {
        if (consegnato || P.some(y => y.annullata || y.picked !== null || y.risposta !== undefined || y.hid.length) || info?.misto?.esame) { avviso('La modalità della simulazione resta Esame.'); return; }
        mq = mq === 'neuro' ? 'esame' : 'neuro'; rec.strumenti = { note: mq !== 'esame', calcolo: mq !== 'esame' }; impostaModo(mq);
        avviso(mq === 'neuro' ? '🧠 Allenamento neuro: prima di rispondere dici quanto sei sicuro.' : '📝 Simulazione esame: niente certezza, come all\'esame.'); disegnaQ();
      }
      else if (az === 'continua') { faticaOn = false; disegnaQ(); }
      else if (az === 'ascolta') { Ascolta.cambia(); detto = ''; disegnaQ(); }
      else if (az === 'passo') { x.visti = (x.visti || 0) + 1; salva(); disegnaQ(); (app.querySelector<HTMLElement>('[data-az="passo"]') || app.querySelector<HTMLElement>('.qz-tappe li:last-child'))?.focus({ preventScroll: true }); }
      else if (az === 'pausa') {
        // il riposo non è tempo di risposta: l'orologio riparte dopo i 3 minuti, o al primo tocco se si torna prima
        faticaOn = false;
        if (!fatta(x)) {
          segnaMs(x); x.t0 = Date.now() + 180000;
          const via = () => { for (const e of ['pointerdown', 'keydown']) app.removeEventListener(e, via, true); if (x.t0) x.t0 = Math.min(x.t0, Date.now()); };
          setTimeout(() => { for (const e of ['pointerdown', 'keydown']) app.addEventListener(e, via, true); });
        }
        disegnaQ(); avviso('⏸ Pausa: alzati, bevi un bicchiere d\'acqua, guarda lontano. Riprendi tra 3 minuti.', 8000); }
      else if (az === 'chiudisess') vediRisultato(true);
      else if (az === 'seqreset') { x.sel = []; delete x.risposta; disegnaQ(); }
      else if (az === 'prec') { if (cur > 0) sposta(cur - 1); }
      else if (az === 'avanti') {
        if (cur < P.length - 1) sposta(cur + 1);
        else vediRisultato();
      }
      else if (az === 'errori') nuovo(P.map((y, k) => y.ok ? -1 : dati.domande.indexOf(y.d)).filter(k => k >= 0), true);
      else if (az === 'tutto') { if (numeri) dati.domande = gen!(); nuovo(dati.domande.map((_, k) => k), false); }
      else if (az === 'modifica') modifica(x);
      else if (az === 'eragiusta' || az === 'eraannulla') void era(x);
      else if (az === 'nuova') Editor.apri(null, s.id, nd => { if (nd) {
        const q = ArchivioQuiz.quiz(s.id); if (q) void ArchivioQuiz.salvaQuiz({ ...q, domande: [...q.domande, nd] });   // 25/12: in un quiz creato in app entra nel quiz (prima restava fuori)
        dati.domande.push(nd); avviso('Domanda aggiunta: comparirà quando rifai il quiz.'); } }, !!ArchivioQuiz.quiz(s.id));
      else if (az === 'ripristina') Editor.ripristina(s.id, () => { accorda(); avviso('Ripristinate: rifai il quiz per vederle.'); });
    });
    app.addEventListener('submit', ev => {
      ev.preventDefault();
      if (P[cur].d.t === 'abbinamento') { if (!legamiDi(P[cur]).includes(-1)) rispondi(testiAbb(P[cur])); return; }
      const i = app.querySelector('#qz-ans') as HTMLInputElement | HTMLTextAreaElement; if (i) rispondi(i.value);
    });
    /** Fine del quiz chiesta dall'utente («Avanti» sull'ultima, «Chiudi la sessione»): con domande vuote prima si conferma. `soloFatte` (sessione chiusa per stanchezza): il voto è sulle risposte date, le domande mai viste non sono errori. */
    function vediRisultato(soloFatte = false): void {
      const u = differita() ? P.findIndex(y => typeof y.risposta === 'string' && unitaInPiu(y.risposta, y.d)) : -1;
      if (u >= 0) { if (u !== cur) sposta(u); avviso(AVV_UNITA); return; }
      const vuota = (y: Voce) => differita() ? y.risposta === undefined : !fatta(y) && !y.daConf, senza = P.filter(vuota).length;
      const fine = () => { if (soloFatte) { faticaOn = false; if (senza) { P = P.filter(y => !vuota(y)); cur = P.length - 1; parziale = true; } } consegna(); };
      if (senza && !consegnato) chiedi('Vedere il risultato?', [{ testo: 'Vedi il risultato', valore: 'si' }, { testo: 'Torna al quiz', valore: 'no' }],
        senza + ' domande senza risposta' + (soloFatte ? '.' : ': contano come errate.')).then(si => { if (si === 'si' && v.corpo.isConnected) fine(); });
      else fine();
    }
    const tasti = (e: KeyboardEvent) => {
      if (!document.body.contains(app)) { document.removeEventListener('keydown', tasti); return; }
      const mio = app.closest('dialog');   // R2: il visore del quiz è anch'esso un dialog. Qualunque cosa aperta sopra (foglio, Calcolo, Note, zoom, menu) tiene per sé i tasti
      if ((e.target as Element).closest?.('[role=menu]') || mio?.querySelector('[aria-modal=true]') || [...document.querySelectorAll('dialog[open]')].some(d => d !== mio && !!mio && !!(mio.compareDocumentPosition(d) & Node.DOCUMENT_POSITION_FOLLOWING))) return;
      if (e.metaKey || e.ctrlKey || e.altKey || /^(INPUT|TEXTAREA|SELECT)$/.test((e.target as HTMLElement).tagName) || finito) return;
      const x = P[cur]; if (!x) return;
      // v0.54: in modo neuro 1–3 = certezza e a–e = risposta; in simulazione esame resta 1–5 / a–e
      if (mq === 'neuro' && !fatta(x) && /^[1-3]$/.test(e.key)) { x.cert = +e.key as Certezza; chiudiAvviso(AVV_CERT); disegnaQ(); return; }
      if (x.d.t === 'mcq' && !fatta(x)) { let k = 'abcde'.indexOf(e.key.toLowerCase()); if (k < 0 && mq !== 'neuro' && /^[1-5]$/.test(e.key)) k = +e.key - 1; if (k >= 0 && !x.hid.includes(k)) { rispondi(k); return; } }
      if (e.key === 'ArrowRight' || (e.key === 'Enter' && fatta(x))) (app.querySelector('[data-az=avanti]') as HTMLElement).click();
      else if (e.key === 'ArrowLeft') (app.querySelector('[data-az=prec]') as HTMLElement).click();
    };
    document.addEventListener('keydown', tasti, { signal: v.segnale });   // U-157 (R2): via alla chiusura del visore (prima: solo al tasto successivo)
    // v0.54 (BP3 §1.3): mai più di 2 di fila sullo stesso micro-argomento; bande di difficoltà alternate tranne alle medie/biennio (Neuro §3)
    if (!prova) strumenti = SessioneQuiz.collega(rec, { leggi, vai: sposta, barra: v.barra, consegna });
    /** Domande corrette a quiz chiuso: dalla lista appena letta o dai record (quiz creato, modifica dell'utente). */
    const aggiornaChiavi = (lista?: DomB[]) => { if (!finito) for (const x of P) {
      const q = Stato.prendi<QCreato>(x.d.sk), base = (lista || (q?.type === 'qcreato' && !q.deleted ? q.domande : [])).find(d => d.id === x.d.id) || x.d, md = Stato.prendi<ModQ>('mq-' + x.d.id);
      const nd: DomB = q?.type === 'qcreato' ? { ...Banca.conMod(base) } : md && !md.deleted && md.campi ? { ...base, ...md.campi, id: x.d.id, sk: x.d.sk, mod: true } : { ...base }, firma = Banca.firma;
      if (nd.t !== x.d.t || firma(nd) === firma(x.d)) continue;
      if (!x.d.num) delete nd.num;   // problema aperto come risposta scritta (dati che non tornavano): resta così
      const k = dati.domande.indexOf(x.d); if (k >= 0) dati.domande[k] = nd; cambia(x, nd);
    } };
    const daCapo = () => { if (numeri && P.length) dati.domande = gen!(); nuovo(gen ? dati.domande.map((_, k) => k) : Neuro.interleave(dati.domande, Regole.ordina(dati.domande), { alterna: Dominio.profilo().modalita !== 'medie_biennio' }), false); };
    const riporta = (s: StatoQuiz) => {
      ({ P, cur, ripasso, apertaX, finito, registrato, mq, storia, faticaOn, faticaZitta } = s); consegnato = !!s.consegnato; tolte = s.tolte || [];
      P.forEach(x => { if (x.indice != null && x.indice >= 0 && x.indice < dati.domande.length) dati.domande[x.indice] = x.d; });
      if (!finito && !consegnato) accorda(adesso);
      aggiornaChiavi(adesso);
      if (P[cur] && !fatta(P[cur])) P[cur].t0 = Date.now();
      annulli.clear(); parziale = false; chiede = presa = ''; disegnaQ();
    };
    if (ripresa) {
      riporta(ripresa.stato);
      if (giaAperta) avviso('Riprendi dalla domanda ' + (cur + 1) + ' di ' + P.length + '.', 6000, undefined, [{ testo: 'Ricomincia', fn: () => {   // 24/12 (6h.17): premuto per sbaglio si annulla
        const s = leggi(), q = dati.domande; daCapo(); avviso('Quiz ricominciato.', 8000, undefined, [{ testo: 'Annulla', fn: () => { if (v.corpo.isConnected) { dati.domande = q; riporta(s); } } }]);
      } }]);
    } else daCapo();
  }

  /** Statistiche per domanda (per Q4 e per la vista Errori). */
  function stat(sk?: string): StatQ[] { return Stato.tutti<StatQ>('statq').filter(r => !sk || r.sk === sk); }
  return { apri, stat, esporta, modo };
})();

/** Q2: editor di una domanda (modifica, nascondi, ripristina l'originale, nuova): 07-editordomanda.ts, arriva al primo uso; con due tocchi si apre una volta sola, e solo se sopra c'è ancora la stessa finestra. */
const Editor = (() => {
  let n = 0;
  const sopra = () => [...document.querySelectorAll('dialog[open], .foglio-sfondo')].pop();
  const carica = () => caricaChunk('studio-verifica.js', () => typeof EditorDomanda !== 'undefined');
  const con = (fai: () => void) => { const k = ++n, s = sopra(); void carica().then(() => { if (k === n && s === sopra()) fai(); }, () => avviso('Editor non disponibile: controlla la connessione.')); };
  return { carica, con, apri: (...a: Parameters<typeof EditorDomanda.apri>) => con(() => { if (typeof EditorDomanda !== 'undefined') EditorDomanda.apri(...a); }), ripristina: (...a: Parameters<typeof EditorDomanda.ripristina>) => con(() => { if (typeof EditorDomanda !== 'undefined') EditorDomanda.ripristina(...a); }) };
})();
