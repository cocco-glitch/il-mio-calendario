// ============================================================
// 06-drive.ts — Google: login (Google Identity Services), Drive API v3,
// Picker, sincronizzazione, backup, allegati. Nessun backend.
//
// COME FUNZIONA LA SYNC
// - Su Drive, nella cartella dell'app, c'è `dati/dati.json`: l'elenco di
//   TUTTI i record (anche le lapidi `deleted`). È la fonte di verità.
// - Sync = scarico dati.json → Stato.unisci (vince updatedAt più alto) →
//   se ho modifiche locali più nuove, ricarico il file unito.
// - Le modifiche locali vengono accodate (coda offline = tutti i record con
//   updatedAt > ultimoSyncRiuscito) e spedite al prossimo sync.
// - Una volta al giorno, prima di sovrascrivere, copio il file in
//   `backup/dati-YYYY-MM-DD.json` e tengo gli ultimi 30.
// - L'app NON elimina mai file di Drive: al massimo li sposta in
//   `_cestino app/` dentro la sua cartella.
// ============================================================

const G_CLIENT_ID = '1032464441107-ccv99btse1o2497kckfia1ps074n1h0c.apps.googleusercontent.com';
// drive.file: scrive solo i file creati dall'app. drive.readonly: LEGGE le cartelle di studio (quiz HTML, PDF dei libri,
// pacchetti creati da Claude). L'app non può modificare né eliminare nulla fuori dalla sua cartella.
const G_SCOPE = 'https://www.googleapis.com/auth/drive.file https://www.googleapis.com/auth/drive.readonly openid email';
// Privacy "solo mia": l'app accetta solo questi account (oltre al blocco lato Google: progetto in Testing con soli utenti di test).
// v0.26: due account ammessi. Il proprietario vede anche il programma pubblicato col sito (Medicina);
// il secondo account parte vuoto e riceve i suoi pacchetti dalla sua cartella Drive.
// v0.57 (U4/A12): nel sito pubblico solo l'hash dell'email minuscola, mai l'indirizzo in chiaro.
// U-129 (v0.83.0, decisione utente 07/12): hash con sale e 2.000 iterazioni (`hashEmail`), così una lista di indirizzi
// non si confronta con un solo SHA-256 per tentativo. Per ammettere un account:
// `node -e 'const c=require("crypto"),S="imc-account-v1|";let h=c.createHash("sha256").update(S+process.argv[1]).digest("hex");for(let i=0;i<2000;i++)h=c.createHash("sha256").update(S+h).digest("hex");console.log(h)' <gmail minuscolo>`,
// aggiungere l'hash qui e l'account tra gli «utenti di prova» del progetto Google Cloud (vedi docs/SECONDA-PERSONA.md).
const HASH_PROPRIETARIO = 'ae2358673e83626852b8dbd471e27abee0c31f1abbf27fb7fb1165b8cbf3f7b0';
const HASH_AMMESSI = [HASH_PROPRIETARIO];
/** Secondo account: hash SHA-256 semplice, da rigenerare con il sale quando l'utente dà l'indirizzo (U-129, parziale). */
const HASH_AMMESSI_SENZA_SALE = ['fce4085ef1d95714e8c92ca2a8fe1ec0080ebcdb6538af6c4fac8e0d06138a1d'];
/** Costanti di SHA-256, anche per l'impronta a pezzi dei PDF (07-impronta.ts). */
const SHA_K = [0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5, 0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3,
    0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13,
    0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208,
    0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2];
const SHA_H = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19];
/** SHA-256 esadecimale (FIPS 180-4) di una stringa UTF-8. Sincrono: eProprietario() deve sempre riflettere l'email attuale. */
function sha256Hex(testo: string): string {
  const K = SHA_K, H = [...SHA_H];
  const b = Array.from(new TextEncoder().encode(testo)), bit = b.length * 8;
  b.push(0x80); while (b.length % 64 !== 56) b.push(0);
  for (let i = 7; i >= 0; i--) b.push(i > 3 ? 0 : (bit >>> (i * 8)) & 0xff);
  const r = (x: number, n: number) => (x >>> n) | (x << (32 - n)), w = new Array<number>(64);
  for (let o = 0; o < b.length; o += 64) {
    for (let i = 0; i < 16; i++) w[i] = (b[o + i * 4] << 24) | (b[o + i * 4 + 1] << 16) | (b[o + i * 4 + 2] << 8) | b[o + i * 4 + 3];
    for (let i = 16; i < 64; i++) {
      const s0 = r(w[i - 15], 7) ^ r(w[i - 15], 18) ^ (w[i - 15] >>> 3), s1 = r(w[i - 2], 17) ^ r(w[i - 2], 19) ^ (w[i - 2] >>> 10);
      w[i] = (w[i - 16] + s0 + w[i - 7] + s1) | 0;
    }
    let [a, bb, c, d, e, f, g, hh] = H;
    for (let i = 0; i < 64; i++) {
      const t1 = (hh + (r(e, 6) ^ r(e, 11) ^ r(e, 25)) + ((e & f) ^ (~e & g)) + K[i] + w[i]) | 0;
      const t2 = ((r(a, 2) ^ r(a, 13) ^ r(a, 22)) + ((a & bb) ^ (a & c) ^ (bb & c))) | 0;
      hh = g; g = f; f = e; e = (d + t1) | 0; d = c; c = bb; bb = a; a = (t1 + t2) | 0;
    }
    [a, bb, c, d, e, f, g, hh].forEach((x, i) => { H[i] = (H[i] + x) | 0; });
  }
  return H.map(x => (x >>> 0).toString(16).padStart(8, '0')).join('');
}
/** Hash dell'email (minuscola, senza spazi) con cui si confrontano gli account ammessi: sale + 2.000 iterazioni, ricordato per indirizzo. */
const SALE_ACCOUNT = 'imc-account-v1|', memoHashEmail = new Map<string, string>();
function hashEmail(email: string): string {
  const e = String(email || '').trim().toLowerCase();
  let h = memoHashEmail.get(e);
  if (!h) { h = sha256Hex(SALE_ACCOUNT + e); for (let i = 0; i < 2000; i++) h = sha256Hex(SALE_ACCOUNT + h); memoHashEmail.set(e, h); }
  return h;
}
const accountAmmesso = (email: string): boolean => HASH_AMMESSI.includes(hashEmail(email)) || HASH_AMMESSI_SENZA_SALE.includes(sha256Hex(String(email || '').trim().toLowerCase()));
const CARTELLA_APP = 'Calendario personale';
/** Permessi richiesti: si aggiunge Google Calendar solo se lo specchio è attivo. */
function scopeAttuale(): string { try { return G_SCOPE + (imp().gcal ? ' https://www.googleapis.com/auth/calendar.app.created' : '') + (imp().gcalLeggiPrimary ? ' ' + GCAL_SCOPE_LETTURA : ''); } catch (_) { return G_SCOPE; } }
const SOTTOCARTELLE = ['dati', 'allegati', 'backup', 'studio', '_cestino app'] as const;
type NomeSotto = typeof SOTTOCARTELLE[number];

declare const google: any;

type StatoSync = 'spento' | 'ok' | 'attesa' | 'incorso' | 'errore' | 'offline';

const Drive = (() => {
  let token = '';
  let scadenzaToken = 0;
  let chi = '';   // di chi è il token attuale, detto da Google
  let scarto: '' | 'altro' | 'ignoto' | 'rete' | 'guasto' = '';   // perché l'ultimo token arrivato non è stato preso
  let client: any = null;
  let cartelle: Record<string, string> = {};   // nome → id (cache in localStorage)
  let idDati = '';
  let timerSync = 0;
  let uscito = false;   // U-008: dopo «Esci» niente sincronizzazioni (timer in sospeso, rinnovo silenzioso del token) finché non si riaccede
  let inCorso = false;
  /** P0-3 audit 17/12: una sync chiesta mentre un'altra è in corso non si scarta: riparte appena quella finisce. */
  let ancora = false;
  let ponteSubito = false;   // I1 del ponte: «Sincronizza ora» manda subito i dati a Claude, senza aspettare i 10 minuti
  const stato = { sync: 'spento' as StatoSync, messaggio: '', email: '', ultimoSync: 0 };
  let lettura = true;   // drive.readonly concesso (letto dal token a ogni accesso)
  const haLettura = (r: { scope?: string }): boolean => !r.scope || r.scope.includes('drive.readonly');
  /** C2 (20/12, sync dei piani): la prima sync dell'avvio, riuscita o no. Le scritture automatiche dei piani e i pacchetti del sito
   *  la aspettano: su un dispositivo con la copia vecchia battevano la lapide arrivata da un altro (updatedAt più nuovo). */
  let primaFatta = false, finePrima = (): void => { /* sostituita sotto */ };
  const prima = new Promise<void>(ok => { finePrima = () => { primaFatta = true; ok(); }; });
  if (typeof setTimeout === 'function') setTimeout(() => finePrima(), 20000);   // rete lenta o sync mai partita: dopo 20 s si procede
  const fatta = (): boolean => primaFatta || (!stato.email && !IN_ARTEFATTO);   // senza Drive collegato non c'è niente da aspettare
  const primaSync = (): Promise<void> => fatta() ? Promise.resolve() : prima;
  const ascoltatori: Array<() => void> = [];

  const LS = {
    get<T>(k: string, def: T): T { try { const v = localStorage.getItem('imc-' + k); return v ? JSON.parse(v) : def; } catch (_) { return def; } },
    set(k: string, v: any) { try { localStorage.setItem('imc-' + k, JSON.stringify(v)); } catch (_) { /* niente */ } },
  };
  cartelle = LS.get('cartelle', {});
  idDati = LS.get('idDati', '');
  stato.email = LS.get('email', '');
  /** R73 (27/12, E e F): l'account è di tutte le finestre, ma ognuna lo teneva in memoria dall'apertura. Uscito UNO in un'altra, questa riscaricava i suoi dati appena cancellati, o li rimetteva al posto di
   *  quelli di DUE entrato nel frattempo. Se il disco dice un altro account la finestra è `ferma` fino alla ricarica: non sincronizza, non spedisce, non svuota, non prende l'account nuovo. `stato.email` non si
   *  azzera: dice di chi sono i dati in memoria (azzerato, le modifiche non salvate sparivano invece di andare nel cestino di UNO, e una sync ferma su Google rientrava da sola). Test: account_altrove.py
   *  `suDisco` = chi c'era quando questa finestra ha letto o scritto; null = non si confronta (localStorage vietato, o ha appena cancellato lei). */
  let suDisco: string | null = stato.email, ferma = false, detto = false;
  const CAMBIATO = 'L’account è cambiato in un’altra finestra';
  const entra = (e: string): void => { stato.email = e; LS.set('email', e); suDisco = LS.get('email', '') === e ? e : null; ferma = false; };
  /** undefined = non si legge (Safari a volte rifiuta una lettura), o tolto senza che nessuno sia uscito: «non lo so». */
  const disco = (): string | undefined => { try { const v = localStorage.getItem('imc-email'); return v === null && suDisco ? undefined : JSON.parse(v || '""'); } catch (_) { return undefined; } };
  /** Un'altra finestra ha cambiato account? undefined = non lo so. Una volta sì resta sì, fino alla ricarica. */
  function altrove(): boolean | undefined { if (ferma || suDisco === null) return ferma; const e = disco() ?? disco(); return e === undefined ? e : ferma = e !== suDisco; }
  /** true = qui non si va avanti. «Non lo so» ferma quella volta sola, e solo chi ha un account: con localStorage vietato si deve poter entrare. */
  function riguarda(): boolean {
    const x = altrove(); if (!x) return x !== false && !!stato.email;
    clearTimeout(timerSync); cambia('attesa', CAMBIATO + '.');
    DB.guarda?.(); if (Stato.fermo) return true;   // di là i dati sono stati svuotati: ricarica Stato, dopo aver messo al sicuro ciò che non si è salvato (senza, 1 volta su 4 si perdeva)
    if (Aggiornamento.libero()) location.reload(); else if (!detto) { detto = true; avviso(CAMBIATO + (stato.email ? ': ciò che scrivi qui resta solo su questo dispositivo.' : '.'), 8000); }   // una volta, non a ogni tasto. Aperta senza account, ciò che si scrive va a chi è entrato di là
    return true;
  }
  stato.ultimoSync = LS.get('ultimoSync', 0);
  if (stato.email) stato.sync = 'attesa';

  let serveAccesso = false;   // U-116: true solo quando Google chiede di accedere di nuovo (token scaduto e rinnovo silenzioso fallito)
  function cambia(s: StatoSync, msg = ''): void { if (stato.sync === s && stato.messaggio === msg) return; stato.sync = s; stato.messaggio = msg; if (s === 'ok') serveAccesso = false; ascoltatori.forEach(f => f()); }   // U-124: stesso stato, nessun avviso (ogni salvataggio ripeteva «in attesa»)

  // 16/12 (registro dell'utente, iPhone): un <script> già nella pagina non vuol dire caricato. Prima script() lo dava per pronto
  // mentre arrivava ancora (precarica all'avvio) → «ReferenceError: google» e sync in errore. Ora una promessa per indirizzo.
  // 26/12: non arrivato (app aperta senza rete) o appeso per 20 s (rete lenta), il tentativo dopo lo richiede: restava così fino alla riapertura. Chi è solo in
  // ritardo resta valido: quando arriva serve chi aspetta in quel momento, o fa ripartire la sync. Test: guasto_una_volta.py
  const js: Record<string, Promise<void>> = {};
  let arrivato: (() => void) | null = null, scaduti = 0;   // arrivato: sblocca chi aspetta adesso, qualunque richiesta arrivi per prima
  function script(src: string): Promise<void> {
    return js[src] = js[src] || new Promise((ok, ko) => {
      let tardi = false;
      const s = document.createElement('script'), si = () => { clearTimeout(t); ok(); };
      const no = () => { clearTimeout(t); if (arrivato === si) { arrivato = null; delete js[src]; } ko(Error('Impossibile caricare ' + src)); };
      const t = setTimeout(() => { tardi = true; scaduti++; no(); }, 2e4);
      arrivato = si; s.src = src + (scaduti ? '?n=' + scaduti : '');   // inserito da codice: già asincrono. Con lo stesso indirizzo il browser si aggancia alla richiesta appesa e non ne fa una nuova
      s.onload = () => { js[src] = js[src] || Promise.resolve(); arrivato?.(); arrivato = null; if (tardi) { precarica(); if (stato.email && !inCorso) void sincronizza(false); } };
      s.onerror = () => { s.remove(); no(); };
      document.head.appendChild(s);
    });
  }

  const GOOGLE_API = 'https://www.googleapis.com';
  /** 23/12 (trovato da D): un token vale solo dopo aver chiesto a Google di chi è, ogni volta. login_hint è un suggerimento: scegliendo un altro
   *  account nella finestra di Google, i dati di questo dispositivo finivano nel Drive di quell'account. L'unica strada che assegna `token`. */
  async function accogli(r: { access_token: string; expires_in: number; scope?: string }): Promise<boolean> {
    let e = '';
    try {
      const x = await fetch(GOOGLE_API + '/oauth2/v3/userinfo', { headers: { Authorization: 'Bearer ' + r.access_token }, signal: AbortSignal.timeout?.(15e3) });
      if (x.ok) e = String((await x.json()).email || '').trim(); 
      if (!e) scarto = x.status >= 500 ? 'guasto' : 'ignoto';
    } catch (_) { scarto = 'rete'; return false; }   // solo se fallisce: messo prima, la sync dell'account appena uscito lo leggeva e diceva «Rete assente» con la rete buona
    if (!e || uscito) return false;
    if (stato.email && e.toLowerCase() !== stato.email.toLowerCase()) { scarto = 'altro'; avviso(ALTRO_ACCOUNT, 8000); return false; }
    token = r.access_token; scadenzaToken = Date.now() + (r.expires_in - 60) * 1000; lettura = haLettura(r); chi = e; scarto = ''; silenziosi.forEach(f => f(true)); silenziosi.clear(); return true;
  }
  const ALTRO_ACCOUNT = 'Hai scelto un altro account Google: entra con quello di prima.';
  /** Accesso non riuscito: dice perché. */
  function senzaToken(): void {
    if (scarto === 'rete') return cambia('offline', 'Rete assente o Google non raggiungibile.');
    if (scarto === 'guasto') return cambia('errore', leggibile(Error('Drive 503')));
    serveAccesso = !!stato.email;
    cambia(stato.email ? 'attesa' : 'spento', scarto === 'altro' ? ALTRO_ACCOUNT : scarto ? 'Google non ha detto quale account hai scelto: riprova.' : stato.email ? 'Tocca per accedere di nuovo a Google.' : '');
  }

  /** 23/12: il client di Google ha una risposta sola. Con due richieste insieme (la sync e un tocco) la prima aspettava 20 secondi e poi diceva «Tocca per accedere
   *  di nuovo» con il token già buono. Un token controllato vale per tutti i rinnovi silenziosi in attesa. */
  const silenziosi = new Set<(si: boolean) => void>();
  /** Ottiene un token. interattivo=false prova in silenzio (sessione Google già attiva). */
  async function accedi(interattivo: boolean): Promise<boolean> {
    await script('https://accounts.google.com/gsi/client'); scarto = '';
    // 16/12: Google a volte non risponde al rinnovo (app installata su iPhone): senza tempo massimo «Sincronizzo…» restava per sempre
    return new Promise(ok => {
      setTimeout(() => ok(false), interattivo ? 18e4 : 2e4); if (!interattivo) silenziosi.add(ok);
      if (!client) client = google.accounts.oauth2.initTokenClient({ client_id: G_CLIENT_ID, scope: G_SCOPE, callback: () => { /* impostata sotto */ } });
      client.callback = (r: any) => {
        // 20/12 (ponte v-b): con il consenso granulare di Google si può concedere solo drive.file; allora la PWA non vede i file di Claude
        if (r && r.access_token) void accogli(r).then(ok); else ok(false);
      };
      client.error_callback = () => ok(false);
      try {
        client.requestAccessToken(interattivo ? { prompt: '', scope: scopeAttuale(), login_hint: stato.email || undefined } : { prompt: 'none', scope: scopeAttuale(), login_hint: stato.email || undefined });
      } catch (_) { ok(false); }
    });
  }

  /** v0.56.1: consenso incrementale (es. calendar.events.readonly per il wizard BP4). Chiede a Google lo scope attuale
   *  con popup; se l'utente rifiuta, il token Drive già valido resta quello di prima (accedi lo sostituisce solo in caso di successo). */
  function ampliaPermessi(): Promise<boolean> { return accedi(true); }

  async function tokenValido(interattivo = false): Promise<string> {
    if (token && Date.now() < scadenzaToken) return token;
    if (await accedi(false)) return token;
    if (interattivo && await accedi(true)) return token;
    return '';
  }

  /** R6 (U-042): l'unica strada per una richiesta con il token di Google. Il token non esce mai da questo modulo
   *  (prima `Drive.tokenValido` lo restituiva a chiunque nella pagina) e va solo a www.googleapis.com: si controlla
   *  l'origine dell'URL già interpretato, non il testo (es. «www.googleapis.com.altro.it» è un altro sito). */
  async function firma(indirizzo: string | URL, opz: RequestInit = {}): Promise<Response> {
    // 14/12 fusione F3: dentro Claude niente token Google; le letture di Drive passano dal connettore (artefatto.js)
    if (IN_ARTEFATTO) { await caricaChunk('artefatto.js', () => typeof Artefatto !== 'undefined'); return Artefatto.drive(indirizzo, opz); }
    const u = new URL(String(indirizzo));
    if (u.origin !== GOOGLE_API) throw new Error('Richiesta con l\'accesso Google verso un altro sito rifiutata (' + u.origin + ').');
    // 23/12 (difetto ALTO trovato da D): la richiesta è dell'account di quando è nata. Se mentre aspettava il token si è usciti o entrati con un altro, non parte:
    // un file di UNO finiva nel Drive di DUE. Senza un account collegato non parte niente
    const stesso = legato(); if (!stato.email) throw new Error('NOLOGIN');   // e non chiede nemmeno il token: rubava la risposta di Google a chi stava entrando
    const t = stesso(await tokenValido(false));
    if ( chi.toLowerCase() !== stato.email.toLowerCase()) token = '';   // ultimo controllo, nell'unico punto da cui si esce: due accessi insieme con due account
    if (!t || !token) throw new Error('NOLOGIN');
    // 16/12: tempo massimo solo per le richieste brevi; mai per caricare o scaricare un file (un PDF grande ci mette minuti: «Fetch is aborted»)
    // e la risposta: ciò che UNO ha chiesto non arriva a DUE, nemmeno se l'account cambia mentre il contenuto sta scendendo (D: appunti, pacchetti e chiavi AI)
    // 26/12 (6g.1.be): con Drive muto le richieste senza limite restavano appese per sempre, e la sync con loro. Un corpo di testo fino a 64 KB (cartelle, eventi) ha i suoi 45 s
    // (vuole 1,4 KB/s in salita); non «crea calendario», che rifatto ne creerebbe un altro. Chi scarica si ferma dopo un minuto senza un byte, non per la durata
    const giu = !opz.signal && (u.searchParams.has('alt') || u.pathname.endsWith('/export')) ? battito() : null, c = opz.body;
    const breve = !c || typeof c === 'string' && c.length <= 65536 && !u.pathname.endsWith('/calendars');
    let r = stesso(await fetch(u.toString(), { signal: giu ? giu.signal : breve ? AbortSignal.timeout?.(45e3) : undefined, ...opz, headers: { ...(opz.headers || {}) as Record<string, string>, Authorization: 'Bearer ' + t } }).catch(e => { giu?.basta(); throw e; }));
    if (giu) { giu.vivo(); if (r.body) r = new Response(r.body.pipeThrough(new TransformStream({ transform(x, y) { giu.vivo(); y.enqueue(x); }, flush: giu.basta })), r); else giu.basta(); }
    if (r.status === 401) token = '';
    for (const k of ['json', 'text', 'blob'] as const) { const v = r[k]; if (v) r[k] = () => v.call(r).then(stesso); }
    return r;
  }

  /** Lascia passare un valore solo finché l'account è quello di adesso. */
  function legato(): <T>(x: T) => T { const io = stato.email; return x => { if (riguarda() || stato.email !== io) throw new Error('NOLOGIN'); return x; }; }
  /** 23/12 (varco trovato da D): firma() protegge una richiesta, non un'operazione in più passaggi: chi raccoglie i dati di UNO, aspetta e poi scrive li mandava
   *  con il token di DUE entrato nel frattempo. `Drive.per()`, presa quando si raccolgono i dati, è lo stesso Drive legato all'account di quel momento: se cambia,
   *  ogni chiamata si ferma, prima di partire e quando torna. */
  function per(): typeof Drive {
    const stesso = legato();
    return new Proxy(Drive, { get: (d, k) => { const v = d[k as keyof typeof Drive] as unknown; if (typeof v !== 'function') return v;
      return (...a: unknown[]) => { stesso(0); const r = v.apply(d, a); return r instanceof Promise ? r.then(stesso) : r; }; } });
  }

  /** Chiamata REST a Drive. Rilancia l'errore con testo leggibile. `base` resta su www.googleapis.com (lo controlla firma). */
  async function api(percorso: string, opz: RequestInit & { query?: Record<string, string> } = {}, base = 'https://www.googleapis.com/drive/v3/'): Promise<any> {
    const { query, ...init } = opz;
    const url = new URL(base + percorso);
    if (query) for (const k in query) url.searchParams.set(k, query[k]);
    const r = await firma(url, init);
    if (r.status === 401) throw new Error('NOLOGIN');
    if (!r.ok) { const txt = await r.text(); throw new Error('Drive ' + r.status + ': ' + txt.slice(0, 200)); }
    if ((query && query.alt === 'media') || percorso.endsWith('/export')) return r; // download: restituisco la Response grezza
    const ct = r.headers.get('content-type') || '';
    return ct.includes('json') ? r.json() : r;
  }

  /** R16: un errore di Google (Drive, Calendar) in una frase per lo studente (traduttore unico: `IA.leggibile`). */
  const leggibile = (e: unknown): string => maiuscola(IA.leggibile(e, true)) + '.';
  /** Avviso di un errore di Google, dopo `prima` (cosa non è riuscito): «Accedi» se serve l'accesso, «Riprova» (se data) se il guasto passa. */
  function avvisa(e: unknown, riprova?: () => void, prima = ''): void {
    const t = leggibile(e), a = /^Accedi a G/.test(t) ? { testo: 'Accedi', fn: login } : riprova && /riprova/.test(t) ? { testo: 'Riprova', fn: riprova } : 0;
    avviso(prima + t, 8000, undefined, a ? [a] : undefined);
  }

  /** Id dei file (o delle cartelle) con quel nome dentro `parent`, fuori dal cestino, dal più vecchio: lo stesso ordine su ogni dispositivo. */
  async function omonimi(nome: string, parent: string, cart = false): Promise<string[]> {
    const q = "name = '" + nome.replace(/'/g, "\\'") + "' and '" + parent + "' in parents and trashed = false" + (cart ? " and mimeType = 'application/vnd.google-apps.folder'" : '');
    return ((await api('files', { query: { q, fields: 'files(id,name,createdTime)', orderBy: 'createdTime', spaces: 'drive' } })).files || []).map((f: { id: string }) => f.id);
  }
  /** C-3 (22/12): un solo dati.json per tutti i dispositivi (Doppioni, 07-doppioni.ts). Aggiorna cartelle e idDati; ritorna gli altri file da unire. */
  async function ritrova(): Promise<FileDati[]> {
    const prima = idDati, x = await caricaFontiDrive().then(() => Doppioni.trova(), () => null);
    if (!x) { await preparaCartelle(); if (!idDati) { const f = await trovaFile('dati.json', idCartella('dati')); if (f) { idDati = f.id; LS.set('idDati', idDati); } } return []; }   // file dell'app non arrivato: come prima, senza cercare doppioni
    const { app, dati } = x;
    if (app[0] !== cartelle.app) cartelle = {}; else delete cartelle.ponte;   // la cartella del ponte si ricerca: due diverse separano anche Claude
    await preparaCartelle(); idDati = dati[0] || ''; LS.set('idDati', idDati);
    return dati.slice(1).map(id => ({ id, mio: true })).concat(prima && !dati.includes(prima) ? [{ id: prima, mio: false }] : []);
  }
  /** Trova (o crea) una cartella per nome dentro `parent`. */
  async function cartella(nome: string, parent: string, D: typeof Drive): Promise<string> {
    const l = await D.omonimi(nome, parent, true); if (l.length) return l[0];
    const c = await D.api('files', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: nome, mimeType: 'application/vnd.google-apps.folder', parents: [parent] }), query: { fields: 'id' } });
    return (await D.omonimi(nome, parent, true))[0] || c.id;   // un altro dispositivo può averla creata nello stesso momento: vale la più vecchia per tutti
  }
  async function preparaCartelle(): Promise<void> {
    if (cartelle.app && cartelle['_cestino app']) return;
    const D = per(), app = await cartella(CARTELLA_APP, 'root', D);
    const nuove: Record<string, string> = { app };
    for (const n of SOTTOCARTELLE) nuove[n] = await cartella(n, app, D);
    cartelle = nuove; LS.set('cartelle', cartelle);
  }
  function idCartella(n: NomeSotto | 'app'): string { return cartelle[n]; }
  /** v0.21: sottocartella dell'app creata al bisogno (es. «Appunti»), ricordata in locale. */
  async function sottocartella(nome: string): Promise<string> {
    const D = per(); await D.preparaCartelle();
    if (!cartelle[nome]) { const id = await cartella(nome, cartelle.app, D); cartelle[nome] = id; LS.set('cartelle', cartelle); }
    return cartelle[nome];
  }

  /** Carica (crea o aggiorna) un file; contenuto testo o Blob. Ritorna l'id. */
  async function carica(nome: string, parent: string, contenuto: Blob | string, mime: string, idEsistente?: string, idNuovo?: string): Promise<string> {
    const r = await caricaMeta(nome, parent, contenuto, mime, idEsistente, idNuovo), n = (contenuto as Blob).size;
    if (n >= 0 && r.size && +r.size !== n) throw new Error('Copia incompleta su Drive: ' + r.size + ' byte su ' + n);   // 25/12: chi chiama non la segna come salvata, e ci riprova
    return r.id;
  }
  /** U-182 (R22): come carica, ma restituisce anche version e modifiedTime (la firma del file appena scritto). */
  async function caricaMeta(nome: string, parent: string, contenuto: Blob | string, mime: string, idEsistente?: string, idNuovo?: string): Promise<{ id: string; size?: string; version?: string; modifiedTime?: string }> {
    const meta = idEsistente ? { name: nome } : { name: nome, parents: [parent], id: idNuovo };
    const form = new FormData();
    form.append('metadata', new Blob([JSON.stringify(meta)], { type: 'application/json' }));
    form.append('file', contenuto instanceof Blob ? contenuto : new Blob([contenuto], { type: mime }));
    const r = await api('files' + (idEsistente ? '/' + idEsistente : ''), { method: idEsistente ? 'PATCH' : 'POST', body: form, signal: AbortSignal.timeout?.(12e4 + (contenuto instanceof Blob ? contenuto.size : contenuto.length) / 20), query: { uploadType: 'multipart', fields: 'id,name,size,modifiedTime,version' } }, 'https://www.googleapis.com/upload/drive/v3/');
    return r;
  }
  async function scaricaTesto(id: string): Promise<string> {
    const r: Response = await api('files/' + id, { query: { alt: 'media' } });
    return r.text();
  }
  async function scaricaBlob(id: string): Promise<Blob> {
    const r: Response = await api('files/' + id, { query: { alt: 'media' } });
    return r.blob();
  }
  async function trovaFile(nome: string, parent: string): Promise<{ id: string; modifiedTime: string } | null> {
    const q = "name = '" + nome.replace(/'/g, "\\'") + "' and '" + parent + "' in parents and trashed = false";
    const r = await api('files', { query: { q, fields: 'files(id,name,modifiedTime)', orderBy: 'modifiedTime desc' } });
    return r.files && r.files[0] || null;
  }
  async function elenca(parent: string, extra = ''): Promise<any[]> {
    const r = await api('files', { query: { q: "'" + parent + "' in parents and trashed = false" + extra, fields: 'files(id,name,mimeType,size,modifiedTime,webViewLink)', orderBy: 'name', pageSize: '200' } });
    return r.files || [];
  }
  /** Elenco completo (tutte le pagine) dei file di una cartella. */
  /** Cerca file nel Drive (sola lettura): per nome, opzionalmente per tipo. Più recenti prima. */
  async function cerca(testo: string, mime?: string, miei = false, quanti = 40): Promise<{ id: string; name: string; mimeType: string; webViewLink: string; modifiedTime: string }[]> {
    // v0.18: con mime = cartella cerca solo cartelle (import di mazzi), altrimenti solo file
    let q = "trashed = false";
    q += mime ? " and mimeType = '" + mime + "'" : " and mimeType != 'application/vnd.google-apps.folder'";
    if (testo.trim()) q += " and name contains '" + testo.trim().replace(/\\/g, '').replace(/'/g, "\\'") + "'";
    if (miei) q += " and 'me' in owners";   // C-15 (22/12): i file del ponte condivisi da un altro account non sono i miei
    const r = await api('files', { query: { q, fields: 'files(id,name,mimeType,webViewLink,modifiedTime)', orderBy: 'modifiedTime desc', pageSize: '' + quanti } });
    return r.files || [];
  }
  /** v0.18: contenuto di una cartella con tipo e data (sottocartelle incluse), per importare i mazzi. */
  async function elencaCompleti(parent: string): Promise<{ id: string; name: string; mimeType: string; modifiedTime: string }[]> {
    const out: { id: string; name: string; mimeType: string; modifiedTime: string }[] = []; let pageToken = '';
    do {
      const query: Record<string, string> = { q: "'" + parent + "' in parents and trashed = false", fields: 'nextPageToken,files(id,name,mimeType,modifiedTime)', pageSize: '1000' };
      if (pageToken) query.pageToken = pageToken;
      const r = await api('files', { query });
      out.push(...(r.files || [])); pageToken = r.nextPageToken || '';
    } while (pageToken);
    return out;
  }
  /** v0.11: cerca cartelle per nome (sola lettura). */
  async function cercaCartelle(testo: string, miei = false): Promise<{ id: string; name: string }[]> {
    const q = "trashed = false and mimeType = 'application/vnd.google-apps.folder' and name contains '" + testo.replace(/'/g, "\\'") + "'" + (miei ? " and 'me' in owners" : '');
    const r = await api('files', { query: { q, fields: 'files(id,name)', pageSize: '20' } });
    return r.files || [];
  }
  /** Esporta un Google Sheet (primo foglio) come CSV. */
  async function esportaCsv(id: string): Promise<string> { const r: Response = await api('files/' + id + '/export', { query: { mimeType: 'text/csv' } }); return r.text(); }

  // ---------- Backup giornaliero ----------
  let copiaKo = 0;   // C-9: quando è fallita l'ultima copia del giorno (si riprova dopo un'ora)
  /** C-9 (22/12): la copia del giorno che non riesce (di solito spazio di Drive pieno) si dice, ma non ferma la sincronizzazione. */
  async function backupSeServe(testoAttuale: string): Promise<void> {
    if (Date.now() - copiaKo < 36e5 || LS.get('ultimoBackup', '') === ymd(new Date())) return;
    try { await caricaFontiDrive(); await Doppioni.copiaDelGiorno(testoAttuale); LS.set('ultimoBackup', ymd(new Date())); }
    catch (e) {
      if (/NOLOGIN|failed to fetch/i.test(String((e as Error)?.message))) throw e;   // senza accesso o rete non passa nemmeno il resto
      copiaKo = Date.now(); Registro.errore('sync', e, 'avviso', ['copia del giorno su Drive non riuscita']);
      avviso('Copia di sicurezza di oggi non fatta su Drive: ' + IA.leggibile(e, true) + '. Le modifiche si sincronizzano lo stesso.', 9000);
    }
  }

  // ---------- Sincronizzazione ----------
  /** v0.49: schema dei dati che questa app sa scrivere (nell'involucro di dati.json, accanto a versione:1). */
  const SCHEMA = SCHEMA_DATI;   // U-138
  let avvisatoVersione = false;
  /** Firma del file su Drive: cambia a ogni scrittura, di qualunque dispositivo. */
  const firmaDi = (m: { version?: unknown; modifiedTime?: unknown }) => String(m.version || '') + '|' + String(m.modifiedTime || '');
  async function firmaDati(id: string): Promise<string> {
    const m = await api('files/' + id, { query: { fields: 'name,trashed,version,modifiedTime' } });
    if (m.trashed || m.name && m.name !== 'dati.json') throw new Error('404: nel cestino di Drive, o già unito a un altro');   // C-3: come se non ci fosse
    return firmaDi(m);
  }
  /** U-182 (R22): dati.json com'era all'ultimo sync riuscito (firma e updatedAt di ogni record). Se la firma su Drive
   *  è ancora quella, nessuno l'ha cambiato: non si riscarica né si riunisce, si carica solo se qui c'è di più nuovo.
   *  Solo in memoria: a ogni apertura il primo sync è completo. */
  /** C-2 (22/12): com'erano i record all'ultima sync riuscita (impronta di id e date, `t` = quando), in «imc-spedito»: resta dopo «Esci soltanto».
   *  Dice se qui c'è qualcosa che Drive non ha, anche con un backup importato (date vecchie) o un orologio sfasato. */
  function improntaDati(): string {
    let a = 0, b = 0; for (const r of Stato.esportaTutto()) if (r.type !== 'dispositivo' && r.type !== 'notifica') { const s = r.id + '|' + r.updatedAt; let x = 7; for (let i = 0; i < s.length; i++) x = Math.imul(x, 31) + s.charCodeAt(i) | 0; a = a + x | 0; b = b + Math.imul(x ^ x >>> 15, 0x5bd1e995) | 0; }
    return a.toString(36) + '.' + b.toString(36);
  }
  /** Quando questo dispositivo ha finito l'ultimo invio a Drive (0 = mai, Drive in sola lettura, o una data futura: l'orologio di qui era avanti): ciò che è cambiato qui dopo non l'ha ancora visto nessuno. */
  const ultimoInvio = (): number => { const s = LS.get<{ e?: string; f?: string; t?: number }>('spedito', {}); return s.f && s.e === stato.email.toLowerCase() && s.t! <= Date.now() ? s.t! : 0; };
  /** Quante modifiche di `prec` sono solo su questo dispositivo (almeno 1 se c'è una differenza). */
  function nonSpediti(prec: string): number {
    const s = LS.get<{ e?: string; f?: string; t?: number }>('spedito', {}), mia = s.e === prec.toLowerCase(), t = mia ? s.t || 0 : 1;   // 1 = i predefiniti di un dispositivo nuovo
    const n = Stato.esporta().filter(r => r.type !== 'dispositivo' && r.type !== 'notifica' && (r.updatedAt || 0) > t && [undefined, '', prec.toLowerCase()].includes(r.acc)).length;
    return s.f === improntaDati() ? 0 : mia ? Math.max(1, n) : n;   // uguale = tutto su Drive, anche se un'altra scheda ha cambiato account
  }
  let noto: { firma: string; agg: Map<string, number>; gen: number; email: string } | null = null;
  async function sincronizza(forzaLogin = false): Promise<void> {
    if (IN_ARTEFATTO) { await caricaChunk('artefatto.js', () => typeof Artefatto !== 'undefined'); return Artefatto.sincronizza(); }   // F3 (la Nuvola chiama finePrima)
    if (uscito || riguarda()) return;
    if (inCorso) { ancora = true; return; }
    if (!navigator.onLine) { cambia('offline', 'Sei offline: le modifiche partiranno appena torna la rete.'); finePrima(); return; }
    inCorso = true;
    cambia('incorso');
    try {
      if (!await tokenValido(forzaLogin)) throw new Error('NOLOGIN');
      if (riguarda()) throw new Error('NOLOGIN');   // cambiato mentre si aspettava Google: se no si rientrava da soli
      if (!stato.email) {
        const email = chi;
        const hh = hashEmail(email);
        if (!accountAmmesso(email)) {
          try { google.accounts.oauth2.revoke(token, () => { /* ok */ }); } catch (_) { /* niente */ }
          token = '';
          throw new Error('Questa app è privata: l\'account ' + email + ' non è autorizzato.');
        }
        // v0.44 privacy: se su questo dispositivo c'erano i dati di un altro account, si cancellano PRIMA di unire
        const via = await Privacy.primaDiUnire(email);
        entra(email); if (via) { location.reload(); return; }
        if (typeof Studio !== 'undefined') { if (hh !== HASH_PROPRIETARIO) Studio.togliSito(); else Studio.caricaDalSito(); }
      }
      const stesso = legato();   // uscito o cambiato account a metà: niente di ciò che segue è suo
      await preparaCartelle();

      let doppi = noto && idDati ? [] : await ritrova(), uniti = 0;   // alla prima sync dell'apertura e quando il file non c'è più
      const daRinominare: [string, string][] = [];
      let solaLettura = false, spedito = '', quando = 0;
      // v0.49: scarica → unisci → (prima di caricare) ricontrollo che il file non sia cambiato nel frattempo, max 3 giri
      for (let giro = 0; ; giro++) {
        // 1. scarico il file remoto, con la sua «firma» (version + modifiedTime di Drive)
        let remoti: Rec[] = [];
        let testoRemoto = '', firma = '';
        // U-182: scorciatoia solo al primo giro, con lo stesso account, senza record spariti qui e col backup di oggi già fatto
        const base = giro === 0 && noto && noto.email === stato.email && noto.gen === Stato.generazione
          && Privacy.accLocale() === stato.email.toLowerCase() && LS.get('ultimoBackup', '') === ymd(new Date()) ? noto : null;
        let invariato = false;
        if (idDati) {
          try { firma = await firmaDati(idDati); invariato = !!base && firma === base.firma; if (!invariato) testoRemoto = await scaricaTesto(idDati); } catch (e: any) { if (String(e.message).includes('404') && giro < 3) { doppi = await ritrova(); noto = null; continue; } throw e; }
        }
        if (testoRemoto) {
          let j: any;
          try { j = JSON.parse(testoRemoto); } catch (_) { throw new Error('Il file dati.json su Drive non è leggibile: non lo sovrascrivo.'); }
          remoti = Array.isArray(j) ? j : j.records || [];
          // file scritto da un'app più nuova: lo leggo ma non lo sovrascrivo mai
          if (!Array.isArray(j) && Number(j.schemaVersion) > SCHEMA) solaLettura = true;
        }
        stesso(0);   // «Esci» durante il download: i dati dell'account di prima non rientrano, e primaDiUnire('') non svuota
        // 2. unisco (vince l'updatedAt più alto, per record)
        // v0.44 privacy: mai unire record di un altro account; dispositivo riconosciuto; pulizia di ciò che non è suo
        // i dati locali erano di un altro account (es. un'altra scheda): svuotati, si riparte da capo
        if (Privacy.accLocale() !== stato.email.toLowerCase() && await Privacy.primaDiUnire(stato.email)) { entra(stato.email); location.reload(); return; }
        const suDrive = new Map(remoti.map(r => [r.id, +r.updatedAt < 8e15 ? +r.updatedAt : 0]));   // C-8: compresi quelli di un altro account, se no il file intero ripartiva a ogni apertura
        remoti = remoti.filter(r => !(r as any).acc || (r as any).acc === stato.email.toLowerCase());
        if (!invariato) Stato.unisci(remoti, 'unisci', true);
        await riunisciLibri(invariato && base ? new Set(base.agg.keys()) : new Set(remoti.filter(r => !r.deleted).map(r => r.id)), invariato && base ? base.agg : suDrive);   // anche se Drive non è cambiato: una lettura dell'indice finita tardi riscrive il libro già riunito
        if (Privacy.scollegato() === 'subito') {   // S1 (23/12): perso o rubato, da qui non parte più niente
          const f = idDati, dir = idCartella('dati');
          await Privacy.conAltrui().then(() => Altrui.scollega(f, dir, true), async () => {   // anche senza il chunk
            await Privacy.svuotaAccount(); localStorage.removeItem('imc-dispositivo'); logout(); avviso('Questo dispositivo è stato scollegato dal tuo account: dati locali cancellati.', 10000);
          });
          return;
        }
        if (doppi.length) { const u = await Doppioni.unisci(doppi.splice(0), stato.email); uniti += u.n; daRinominare.push(...u.dopo); }   // il file in più si rinomina solo dopo aver spedito l'unione
        const scollegato = Privacy.scollegato();   // C-6 (22/12): prima si spedisce ciò che è solo qui, poi si svuota (sotto)
        if (!scollegato) Privacy.dispositivo();
        await Privacy.pulisciAltrui(stato.email);
        // v0.57 (A14): immagini incorporate → archivio allegati (prima di ricaricare dati.json, così il file resta leggero)
        if (giro === 0 && typeof Allegati !== 'undefined') { try { await Allegati.migra(); if (!solaLettura) await Allegati.caricaInAttesa(); } catch (e) { console.warn('Allegati: sync rimandata', e); } }
        if (scollegato && !solaLettura) { if (pdfDaCopiare()) await conCopiaPdf(); await Privacy.conProteggi().then(() => Proteggi.caricaAudio(), () => 0); }
        else if (giro === 0 && !solaLettura && pdfDaCopiare()) void conCopiaPdf(true);   // intervento A: PDF del dispositivo → «Biblioteca app» (in parallelo: un libro grande non ferma la sync)
        if (giro === 0 && !solaLettura) void Privacy.conProteggi().then(() => Proteggi.caricaAudio(), () => 0);   // D: registrazioni audio → «Lezioni audio»
        if (solaLettura) { noto = null; break; }
        // 3. se ho qualcosa di più nuovo del remoto, ricarico
        const remotiMap = invariato && base ? base.agg : suDrive;
        stesso(0); quando = Date.now(); spedito = improntaDati();
        const miei = Stato.esportaTutto();   // P0-4: anche i record messi da parte, se no dati.json li perde
        const daSpedire = miei.some(r => (r.updatedAt || 0) > (remotiMap.get(r.id) || 0));
        if (!daSpedire && idDati) { noto = firma ? { firma, agg: remotiMap, gen: Stato.generazione, email: stato.email } : null; break; }
        // un altro dispositivo ha scritto dopo il mio download? riscarico e riunisco invece di sovrascriverlo
        if (idDati && firma && giro < 3 && await firmaDati(idDati) !== firma) continue;
        if (testoRemoto) await backupSeServe(testoRemoto);
        const testo = JSON.stringify({ formato: 'il-mio-calendario', versione: 1, schemaVersion: SCHEMA, salvatoIl: new Date().toISOString(), records: miei });
        // 25/12 (6g.1.at): fotografati adesso, come `testo`. I record sono vivi: chi scrive durante l'invio cambiava qui l'ora, e la versione nuova risultava già su Drive
        const inviati = new Map(miei.map(r => [r.id, r.updatedAt || 0])), gen = Stato.generazione;
        const nuovo = !idDati, scritto = await caricaMeta('dati.json', idCartella('dati'), testo, 'application/json', idDati || undefined);
        stesso(0); idDati = scritto.id;
        LS.set('idDati', idDati);
        // U-182: Drive ora contiene esattamente «miei»; senza version/modifiedTime nella risposta il prossimo sync è completo
        noto = scritto.version && scritto.modifiedTime ? { firma: firmaDi(scritto), agg: inviati, gen, email: stato.email } : null;
        if (nuovo && giro < 3 && (doppi = await ritrova()).length) { noto = null; continue; }   // un altro l'ha creato nello stesso momento
        break;
      }
      if (uniti) await Doppioni.rinomina(solaLettura ? [] : daRinominare);
      const segnaSpedito = () => LS.set('spedito', { e: stato.email.toLowerCase(), f: solaLettura ? '' : spedito, t: quando });   // Drive ha confermato: qui sopra ogni errore esce prima
      if (!solaLettura) segnaSpedito();   // 25/12: prima dello scollegamento, che guarda ciò che è cambiato da allora. In sola lettura resta l'ultima impronta buona
      if (Privacy.scollegato() && !(solaLettura && nonSpediti(stato.email))) {
        await Privacy.conAltrui(); const manca = await Altrui.scollega(idDati, idCartella('dati')); if (manca) cambia('errore', 'Dispositivo scollegato, ma non ancora su Drive: ' + manca + '. Riprovo alla prossima sincronizzazione, poi cancello i dati da qui.');
        if (manca && nonSpediti(stato.email)) programma();   // qualcosa è cambiato mentre si scollegava: fra 3 secondi si rispedisce
        return;
      }
      Blocco.entrato();
      segnaSpedito();
      applicaTema();
      if (solaLettura) {
        cambia('errore', "Aggiorna l'app: i dati su Drive sono di una versione più nuova. Le modifiche di qui restano su questo dispositivo finché non aggiorni.");
        if (!avvisatoVersione) { avvisatoVersione = true; const r = () => { if (Schermo.occupato()) { avvisatoVersione = false; avvisaBuild(); } else location.reload(); }; avviso("Aggiorna l'app: i dati su Drive vengono da una versione più nuova.", 0, r, [{ testo: 'Aggiorna', fn: r }]); }
        return;
      }
      stato.ultimoSync = Date.now(); LS.set('ultimoSync', stato.ultimoSync);
      cambia('ok');
      const subito = ponteSubito; ponteSubito = false;
      // 20/12 (ponte, punto iv): nella PWA la prima sync finisce dopo l'unione delle serie di Claude (Ponte.forse), così le scritture automatiche
      // sui piani non battono le eliminazioni fatte nell'artefatto
      void caricaFontiDrive().then(() => Ponte.forse(Date.now(), subito), () => 0).finally(finePrima);   // ponte parte 1: dati per l'artefatto, ≤ 1 volta ogni 10 min salvo «Sincronizza ora» (Ponte non lancia errori)
      if (typeof GCal !== 'undefined' && GCal.attivo()) GCal.allinea().catch(e => { if (String(e.message).includes('403') || String(e.message) === 'NOLOGIN') cambia('attesa', 'Tocca per autorizzare Google Calendar.'); else GCal.annota(e); });
    } catch (e: any) {
      const m = String(e && e.message || e);
      if (m === 'NOLOGIN') ferma || senzaToken();
      else if (m.includes('Failed to fetch') || scaduta(e)) cambia('offline', 'Rete assente o Google non raggiungibile.');
      else { cambia('errore', leggibile(e)); Registro.errore('sync', e); }   // intervento 1 (06/12): il guasto vero entra nel registro (non «non collegato» né offline)
    } finally {
      inCorso = false; if (stato.sync !== 'ok') finePrima();   // riuscita: la chiude l'unione del ponte (sopra)
      // la modifica arrivata durante il caricamento non è in «miei»: si riparte solo se la sync è andata bene (offline o accesso scaduto riprovano da sé)
      if (ancora) { ancora = false; if (stato.sync === 'ok') programma(); else if (!stato.email && token) void sincronizza(false); }   // entrato mentre finiva la sync dell'account di prima
    }
  }

  /** Sync "a breve": dopo una modifica aspetto 3 s per raggruppare. */
  function programma(): void {
    if (IN_ARTEFATTO) { if (typeof Artefatto !== 'undefined') Artefatto.programma(); return; }   // F3: la copia va nella Nuvola di Claude
    if (!stato.email) return;
    clearTimeout(timerSync);
    if (stato.sync !== 'incorso') cambia('attesa');
    timerSync = window.setTimeout(() => sincronizza(false), 3000);
  }

  /** 16/12: nella PWA su iPhone il rinnovo silenzioso del token (dura 1 ora) senza un tocco apre un popup che Safari blocca
   *  («Failed to open popup window») → pallino giallo. Il primo tocco qualsiasi nell'app, con il token scaduto
   *  (il token ha già 60 s di margine), lo rinnova dentro il gesto, dove il popup è permesso; poi la sync riparte da sola. Al massimo una prova ogni 30 s. */
  let prova = 0;   // prossima prova permessa (al massimo una ogni 30 s)
  /** Registrato da precarica (solo nella PWA); accedi chiama Google subito, ancora dentro il gesto.
   *  20/12 (C): sul `click`, non sul `pointerdown`: il popup di Google aperto alla pressione prendeva il rilascio del dito, e il tocco
   *  che lo faceva partire (es. «Unisci» di «Importare il backup?») andava perso. Al `click` il tocco è già arrivato al suo pulsante. */
  function tocca(): void {
    if (!riguarda() && stato.email && scarto !== 'altro' && Date.now() > prova && !(token && Date.now() < scadenzaToken)) {
      prova = Date.now() + 3e4;
      // O1 (21/12, ok utente via B): la finestra di Google che si apre al tocco non arriva muta. Dopo i gestori del tocco: se aprono un dialogo,
      // l'avviso va dentro di lui (zonaAvvisi), non sotto la sfocatura; Google invece si chiama subito, dentro il gesto
      setTimeout(() => avviso('Riapro l’accesso a Google…', 2500), 0);
      accedi(false).then(r => { r && sincronizza(false); });
    }
  }
  /** Precarica la libreria Google, così al tocco il popup si apre subito. */
  function precarica(): void {
    if (IN_ARTEFATTO) return;   // F3: Google Identity è bloccato dal visore
    script('https://accounts.google.com/gsi/client').then(() => {
      if (!client) client = google.accounts.oauth2.initTokenClient({ client_id: G_CLIENT_ID, scope: G_SCOPE, callback: () => { /* impostata dopo */ } });
      document.addEventListener('click', tocca, true);   // stessa funzione: registrata una volta sola anche se precarica torna
    }).catch(() => { /* offline */ });
  }
  /** DA CHIAMARE DIRETTAMENTE DAL TOCCO (niente await prima): apre il popup Google. */
  function login(): void {
    if (IN_ARTEFATTO) { void caricaChunk('artefatto.js', () => typeof Artefatto !== 'undefined').then(() => Artefatto.provaDrive()); return; }
    detto = false; if (riguarda()) return;   // ferma: lo ridice, o si sta già ricaricando
    uscito = false;
    if (!client) { precarica(); avviso('Sto caricando Google… tocca di nuovo tra un secondo.'); return; }
    const primaVolta = !stato.email;
    client.callback = async (r: any) => {
      if (!r || !r.access_token) { cambia('errore', 'Accesso annullato o non riuscito.'); return; }
      if (!await accogli(r)) { senzaToken(); return; }
      if (primaVolta) stato.email = '';
      await sincronizza(false);
      if (stato.sync === 'ok' && primaVolta) avviso('Collegato a Google Drive come ' + stato.email);
    };
    client.error_callback = (e: any) => cambia('errore', e && e.type === 'popup_failed_to_open'
      ? 'Il browser ha bloccato la finestra di Google: consenti i popup per questo sito e riprova.'
      : 'Finestra di Google chiusa.');
    client.requestAccessToken({ prompt: primaVolta || scarto === 'altro' ? 'select_account' : '', scope: scopeAttuale(), login_hint: stato.email || undefined });
  }
  /** v0.57 (A6): al cambio account le cartelle e dati.json in cache sono dell'account precedente. */
  function dimenticaCartelle(via?: true): void {
    if (via) { suDisco = null; LS.set('email', ''); }   // ha appena cancellato questa finestra: ciò che le resta da fare (la conferma di «Scollega») è suo. '' scritto apposta: tolto e basta, le altre direbbero «non lo so»
    cartelle = {}; idDati = ''; noto = null; LS.set('cartelle', {}); LS.set('idDati', ''); }
  function logout(): void {
    clearTimeout(timerSync); uscito = true; silenziosi.forEach(f => f(false)); silenziosi.clear();   // chi aspettava il token dell'account che esce non riceve quello del prossimo. U-008: prima il timer della sync restava vivo e riprendeva il token da solo
    if (token) { try { google.accounts.oauth2.revoke(token, () => { /* ok */ }); } catch (_) { /* niente */ } }
    token = chi = scarto = ''; stato.ultimoSync = 0; noto = null;
    entra(''); LS.set('ultimoSync', 0);
    cambia('spento');
  }

  // ---------- Allegati ----------
  async function caricaAllegato(file: File, parent?: string): Promise<Allegato> {
    const D = per(); if (!await tokenValido(true)) throw new Error('Accedi a Google per caricare allegati.');
    await D.preparaCartelle();
    const id = await D.carica(file.name, parent || idCartella('allegati'), file, file.type || 'application/octet-stream');
    return { id: uid(), nome: file.name, driveId: id, mime: file.type, url: 'https://drive.google.com/file/d/' + id + '/view' };
  }

  window.addEventListener('online', () => { if (stato.email) sincronizza(false); });

  return {
    stato, ascolta(f: () => void) { ascoltatori.push(f); },
    altrove, sincronizza, programma, login, logout, precarica, ampliaPermessi, cambia,
    /** U-116: «Sincronizza ora» (Altro e menu del tasto Altro): sincronizza; apre l'accesso a Google solo se serve davvero. */
    syncOra(): void { ponteSubito = true; if (serveAccesso) login(); else void sincronizza(false); },
    per, nonSpediti, ultimoInvio, caricaAllegato, dimenticaCartelle, scaricaBlob, scaricaTesto, elenca, trovaFile, carica, idCartella, sottocartella, preparaCartelle, firma,
    omonimi, firmaDati, elencaTutti: elencaCompleti, elencaCompleti, esportaCsv, cerca, cercaCartelle, api, leggibile, avvisa,
    get collegato() { return !!stato.email; },
    get lettura() { return lettura; },
    primaSync, finePrima, get primaFatta() { return fatta(); },
    /** v0.26: proprietario dell'app, o nessun account ancora collegato (anteprima, primo avvio). */
    eProprietario(): boolean { return stato.email ? hashEmail(stato.email) === HASH_PROPRIETARIO : (['localhost', '127.0.0.1'].includes(location.hostname) || location.protocol === 'file:') && /[?&]ruolo=owner(&|$)/.test(location.search); },  // v0.26.2: senza account solo in prova locale; K-12 (R15, 07/12): e solo se chiesto con ?ruolo=owner, altrimenti la prova locale è un utente qualunque
    /** true se c'è un token valido adesso (senza aprire finestre). */
    get pronto() { return IN_ARTEFATTO || !!token && Date.now() < scadenzaToken; },
  };
})();

/** Apre un allegato: link Drive in una nuova scheda (il viewer in-app arriva con la Fase 3). */
function apriAllegato(a: Allegato): void {
  const url = urlSicuro(a.url) || (a.driveId ? 'https://drive.google.com/file/d/' + encodeURIComponent(a.driveId) + '/view' : '');   // R6 (U-127): niente javascript: dai dati sincronizzati
  if (url) window.open(url, '_blank', 'noopener');
}

/** Testo e colore dell'indicatore di stato sync. */
function descrSync(): { testo: string; cls: string } {
  const s = Drive.stato;
  switch (s.sync) {
    case 'spento': return { testo: 'Drive non collegato', cls: 'sync-spento' };
    case 'ok': {   // 20/12: il giorno quando non è oggi («Sincronizzato · 17:42» di due giorni prima sembrava di oggi)
      const d = new Date(s.ultimoSync);
      return { testo: 'Sincronizzato' + (s.ultimoSync ? ' · ' + (stessoGiorno(d, new Date()) ? '' : d.toLocaleDateString('it-IT', { day: 'numeric', month: 'short' }) + ', ') + hm(d) : ''), cls: 'sync-ok' };
    }
    case 'attesa': return { testo: s.messaggio || 'In attesa di sincronizzazione', cls: 'sync-attesa' };
    case 'incorso': return { testo: 'Sincronizzo…', cls: 'sync-attesa' };
    case 'offline': return { testo: 'Offline · modifiche in coda', cls: 'sync-attesa' };
    default: return { testo: 'Errore sync: ' + s.messaggio, cls: 'sync-errore' };
  }
}

/**
 * Selettore di file del Drive dentro l'app (sostituisce il Google Picker, che richiede la chiave API).
 * Usa solo il login: cerca per nome tra i tuoi file. Restituisce i file scelti (vuoto se annulli).
 */
async function scegliFileDrive(opz: { mime?: string; multi?: boolean; titolo?: string } = {}): Promise<{ id: string; name: string; mimeType: string; url: string }[]> {
  await caricaChunk('drive-pwa.js', () => typeof selettoreFileDrive !== 'undefined');
  return selettoreFileDrive(opz);
}
