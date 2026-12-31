// 27/11/2026: nel chunk lezioni-audio.js (caricato al primo tocco di «Lezione audio» tramite lezioneAudio in 07-sezionispiegazione.ts).
// 07-audio.ts — v0.41: lezioni audio (registra o carica) trascritte dall'AI con autocorrezione.
// Scouting: Groq offre Whisper (large-v3-turbo e large-v3) gratis con la stessa chiave: 25 MB a file,
// ~8 ore di audio al giorno. Notability/GoodNotes legano l'audio agli appunti; Otter evidenzia le parti incerte.
// Processo in 3 passaggi:
//   1) Whisper turbo trascrive, con un «prompt» di contesto (titolo, step, termini dell'appunto) per i nomi tecnici;
//   2) l'AI testuale controlla la COERENZA con argomento e contesto e indica i segmenti dubbi
//      (aiutata dalla confidenza di Whisper: avg_logprob basso, compressione anomala);
//   3) l'audio viene ritrascritto con Whisper large-v3 (più preciso) usando il glossario trovato; per ogni
//      segmento dubbio l'AI confronta le due versioni ASCOLTATE (non inventa) e sceglie/riscrive.
// Ogni correzione resta visibile con ▶ per riascoltare quel punto e decidere.

type Segmento = { s: number; e: number; t: string; lp?: number; cr?: number };
type Pezzo = { b: Blob; da: number; nome: string };
type Gia = Record<string, Segmento[]>;   // le parti già trascritte: se Groq si ferma a metà, si riparte da lì (due ore sono tutto il suo limite di un'ora)
const Lezioni = (() => {
  const MAX = 24 * 1024 * 1024;
  async function whisper(b: Blob, nome: string, modello: string, prompt: string): Promise<Segmento[]> {
    const j = await IA.trascrivi(b, { nome, modello, prompt });   // v0.46: dal gateway IA
    return (j.segments || [{ start: 0, end: j.duration || 0, text: j.text || '' }]).map((x: any) => ({ s: x.start, e: x.end, t: String(x.text || '').trim(), lp: x.avg_logprob, cr: x.compression_ratio }));
  }
  const SOPRA = 8;   // secondi in comune fra due parti: una parola sul taglio è intera in una delle due
  const estensione = (b: Blob) => ((b.type.split('/')[1] || 'm4a').split(';')[0].replace('mpeg', 'mp3').replace('x-m4a', 'm4a'));
  const dividi = (b: Blob, max?: number) => caricaChunk('audio-dividi.js', () => typeof DividiAudio !== 'undefined').then(() => DividiAudio.dividi(b, max));
  /** WAV mono a 16 kHz, 16 bit: 44 byte d'intestazione (RIFF, WAVEfmt, data) e i campioni. */
  const wav = (x: Float32Array) => new Blob([new Uint32Array([0x46464952, 36 + x.length * 2, 0x45564157, 0x20746D66, 16, 0x10001, 16000, 32000, 0x100002, 0x61746164, x.length * 2]), Int16Array.from(x, y => Math.max(-1, Math.min(1, y)) * 0x7fff)], { type: 'audio/wav' });
  /** Le parti da mandare a Groq: il file intero se sta nel limite, se no diviso (07-audiodividi.ts). */
  async function pezzi(b: Blob, max = MAX): Promise<Pezzo[]> {
    const x = b.size > max && await dividi(b, max < MAX ? max : undefined); if (x) return x;
    return b.size <= MAX ? [{ b, da: 0, nome: 'lezione.' + estensione(b) }] : caricaChunk('audio-dividi.js', () => typeof DividiAudio !== 'undefined').then(() => DividiAudio.decodifica(b).catch(() => { throw new Error('audio troppo lungo da dividere su questo dispositivo: prova dal PC, o in più file'); }));
  }
  /** Due parti hanno qualche secondo in comune, sentito due volte. Gli orari del riconoscitore sbagliano anche di un secondo: valgono le parole. Si cerca il
   *  tratto più lungo di parole uguali, a orari vicini: fin lì la parte vecchia, poi la nuova. Si taglia a fine frase, se dentro il tratto ce n'è una. */
  function unisci(out: Segmento[], nuovi: Segmento[], da: number): void {
    const di = (x: Segmento) => x.t.split(/\s+/), piana = (y: string) => y.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '');
    const parole = (l: Segmento[], z: number) => l.flatMap((x, i) => x.e < da - 3 || x.s > z ? [] : di(x).map((w, k, v) => ({ w: piana(w), i, k, t: x.s + (x.e - x.s) * k / v.length, fine: k === v.length - 1 })));
    const A = parole(out, Infinity), B = parole(nuovi, da + SOPRA + 3); let voto = 0, fa = 0, fb = 0, n = 0, prima: number[] = [];
    A.forEach((a, i) => { prima = B.map((b, j) => { const r = a.w && a.w === b.w ? (prima[j - 1] || 0) + 1 : 0, v = r - Math.abs(a.t - b.t); if (r > 2 && v > voto) { voto = v; fa = i; fb = j; n = r; } return r; }); });
    if (n) {
      const q = Math.max(0, Array.from({ length: n }, (_, x) => x).findIndex(x => B[fb - x].fine)), a = A[fa - q], b = B[fb - q];
      out.length = a.i + 1; out[a.i] = { ...out[a.i], t: di(out[a.i]).slice(0, a.k).concat(di(nuovi[b.i])[b.k]).join(' ') };   // l'ultima parola con la punteggiatura della parte nuova
      nuovi.splice(0, b.i + 1, ...(b.fine ? [] : [{ ...nuovi[b.i], s: b.t, t: di(nuovi[b.i]).slice(b.k + 1).join(' ') }]));
      return;
    }
    // niente in comune (silenzio, voce lontana): decidono gli orari, e nel dubbio si tiene
    if (out[out.length - 1].s > da + .5) out.pop();
    const t = out.length ? out[out.length - 1].e : 0; while (nuovi.length && nuovi[0].e < t + .3) nuovi.shift();
  }
  async function trascrivi(b: Blob, prompt: string, modello: string, passo: (t: string) => void, gia: Gia, nota: () => void, solo?: Segmento[]): Promise<Segmento[]> {
    const ps = await pezzi(b, solo && 2 << 20), out: Segmento[] = [], ultima = (t: number) => { let i = ps.length - 1; while (i && ps[i].da > t) i--; return i; };
    // secondo ascolto: solo le parti (~8 minuti) coi punti dubbi, non tutta la lezione; una frase a cavallo le prende tutte e due
    const vuole = solo && new Set(solo.flatMap(x => [ultima(x.s - .5), ultima(x.e + .3 - SOPRA)]));
    for (let i = 0; i < ps.length; i++) {
      if (vuole && !vuole.has(i)) continue;
      passo((ps.length > 1 ? 'parte ' + (i + 1) + ' di ' + ps.length + ' · ' : ''));
      const k = modello + ' ' + (i + 1) + '/' + ps.length, sg = gia[k] || await whisper(ps[i].b, ps[i].nome, modello, prompt + (out.length ? ' ' + out.slice(-3).map(x => x.t).join(' ') : ''));
      if (!gia[k]) { gia[k] = sg; nota(); }
      const nuovi = sg.map(x => ({ ...x, s: x.s + ps[i].da, e: x.e + ps[i].da }));
      if (i && out.length) unisci(out, nuovi, ps[i].da);
      out.push(...nuovi);
    }
    return out.filter(x => x.t);
  }
  const mmss = (t: number) => Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2, '0');
  /** Il processo completo. Restituisce i segmenti finali e le correzioni fatte. */
  async function processa(b: Blob, contesto: { titolo: string; step: string; testo: string }, passo: (t: string) => void, gia: Gia = {}, nota = () => {}): Promise<{ seg: Segmento[]; corr: { i: number; prima: string; dopo: string; nota: string; ok: boolean }[] }> {
    const prompt = 'Lezione universitaria in italiano. Argomento: ' + contesto.titolo + (contesto.step ? ' (' + contesto.step + ')' : '') + '. ' + contesto.testo.replace(/\s+/g, ' ').slice(0, 300);
    // v0.43 memoria: i termini già incontrati entrano nel «prompt» di Whisper, che li usa durante il
    // riconoscimento dei suoni (così una parola corretta più volte viene riconosciuta giusta la volta dopo)
    const noti = MemoriaIA.migliori('audio', 'termine', 40).map(x => x.k);
    const promptM = prompt + (noti.length ? ' Termini: ' + noti.join(', ') + '.' : '');
    passo('1/3 Trascrivo…');
    const seg = await trascrivi(b, promptM, 'whisper-large-v3-turbo', t => passo('1/3 Trascrivo ' + t), gia, nota);
    if (!seg.length) throw new Error('non ho sentito parole nell\'audio');
    // correzioni confermate più volte: applicate subito, senza chiedere all'AI (meno token)
    const daMemoria: { i: number; prima: string; dopo: string; nota: string; ok: boolean }[] = [];
    seg.forEach(x => { x.t = Locale.pulisciParlato(x.t); });   // v0.44 locale: intercalari e ripetizioni via (meno token)
    seg.forEach((x, i) => { const c = MemoriaIA.correggi('audio', x.t); if (c.cambi.length) { daMemoria.push({ i, prima: x.t, dopo: c.testo, nota: 'dalla memoria: ' + c.cambi.map(z => z.prima + ' → ' + z.dopo).join(', '), ok: true }); x.t = c.testo; x.lp = 0; } });
    // 2) controllo di coerenza (blocchi da ~120 segmenti per restare nei limiti)
    passo('2/3 Controllo la coerenza del testo…');
    const dubbi = new Map<number, string>(), termini = new Set<string>();
    // v0.44 locale: nelle lezioni lunghe all'AI vanno solo i segmenti dubbi (con il vicino prima e dopo)
    const glossario = noti.concat(contesto.testo.split(/\W+/).filter(w => w.length > 6)).slice(0, 80);
    const scelti = new Set<number>();
    if (seg.length <= 40) seg.forEach((_, i) => scelti.add(i));
    else seg.forEach((x, i) => { if (Locale.segmentoDubbio(x, glossario)) { scelti.add(i); if (i) scelti.add(i - 1); if (i + 1 < seg.length) scelti.add(i + 1); } });
    const daVedere = Array.from(scelti).sort((p, q) => p - q);
    for (let a = 0; a < daVedere.length; a += 120) {
      const righe = daVedere.slice(a, a + 120).map(k => k + (seg[k].lp != null && (seg[k].lp! < -.6 || (seg[k].cr || 0) > 2.4) ? ' ⚠' : '') + ' | ' + seg[k].t).join('\n');
      const r = await Spiega.chat([{ role: 'system', content: 'Sei un revisore di trascrizioni automatiche di lezioni universitarie italiane. Rispondi SOLO in JSON.' },
        { role: 'user', content: 'Argomento: ' + contesto.titolo + (contesto.step ? ' · ' + contesto.step : '') + '\nSegmenti numerati (⚠ = il riconoscitore era poco sicuro):\n' + righe +
          (daMemoria.length ? '\nCorrezioni già applicate dalla memoria (non segnalarle): ' + daMemoria.map(z => z.nota.replace('dalla memoria: ', '')).join('; ') : '') +
          '\n\nTrova i segmenti con parole probabilmente sentite male (termini tecnici storpiati, frasi senza senso nel contesto, numeri/unità incoerenti). JSON: {"dubbi":[{"i":numero,"motivo":"breve"}],"termini":["termini tecnici corretti dell\'argomento presenti o storpiati"]}. Non segnalare lo stile parlato.' }], .2).catch(() => ({ dubbi: [], termini: [] }));
      for (const d of (r.dubbi || []).slice(0, 40)) if (seg[+d.i]) dubbi.set(+d.i, String(d.motivo || ''));
      for (const t of (r.termini || []).slice(0, 40)) termini.add(String(t));
    }
    seg.forEach((x, i) => { if (x.lp != null && x.lp < -1 && !dubbi.has(i)) dubbi.set(i, 'audio poco chiaro'); });
    if (!dubbi.size) return { seg, corr: daMemoria };
    // 3) ritrascrizione accurata con il glossario e scelta, solo sui punti dubbi
    passo('3/3 Riascolto i punti dubbi (' + dubbi.size + ')…');
    let seg2: Segmento[] = [];
    termini.forEach(t => MemoriaIA.nota('audio', 'termine', t, null, .3));
    try { seg2 = await trascrivi(b, promptM + ' ' + Array.from(termini).join(', '), 'whisper-large-v3', t => passo('3/3 Riascolto ' + t), gia, nota, [...dubbi.keys()].map(i => seg[i])); } catch (_) { /* resta la prima versione */ }
    const idx = Array.from(dubbi.keys()), corr: { i: number; prima: string; dopo: string; nota: string; ok: boolean }[] = [];
    for (let a = 0; a < idx.length; a += 25) {
      const casi = idx.slice(a, a + 25).map(i => { const x = seg[i], alt = seg2.filter(y => y.e > x.s - .3 && y.s < x.e + .3).map(y => y.t).join(' ');
        return { i, prima: (seg[i - 1] || { t: '' }).t.slice(-120), v1: x.t, v2: alt, dopo: (seg[i + 1] || { t: '' }).t.slice(0, 120), motivo: dubbi.get(i) }; });
      const r = await Spiega.chat([{ role: 'system', content: 'Correggi trascrizioni di lezioni basandoti SOLO su ciò che è stato ascoltato. Rispondi in JSON.' },
        { role: 'user', content: 'Argomento: ' + contesto.titolo + '. Glossario: ' + Array.from(termini).join(', ') + '\nPer ogni caso hai due ascolti dello stesso audio (v1 veloce, v2 accurato) e il contesto prima/dopo. Scegli o combina la versione giusta: puoi correggere un termine storpiato quando il suono è compatibile (es. «entalpia» per «in talpa»), ma NON aggiungere contenuti che nessuno dei due ascolti contiene. ' +
          'JSON: {"correzioni":[{"i":numero,"testo":"versione finale","nota":"cosa hai corretto, breve"}]} (ometti i casi già giusti).\n' + JSON.stringify(casi) }], .1).catch(() => ({ correzioni: [] }));
      for (const c of r.correzioni || []) { const i = +c.i, t = String(c.testo || '').trim(); if (seg[i] && t && t !== seg[i].t) corr.push({ i, prima: seg[i].t, dopo: t, nota: String(c.nota || ''), ok: true }); }
    }
    return { seg, corr: daMemoria.concat(corr.filter(c => !daMemoria.some(z => z.i === c.i))) };
  }
  /** Testo Markdown: paragrafi di circa un minuto con il minuto della lezione. */
  function inMarkdown(seg: Segmento[], titolo: string): string {
    const par: string[] = []; let cur = '', da = 0;
    seg.forEach((x, i) => { if (!cur) da = x.s; cur += (cur ? ' ' : '') + x.t; if (x.e - da > 60 || i === seg.length - 1) { par.push('[' + mmss(da) + '] ' + cur); cur = ''; } });
    return '## Lezione audio · ' + titolo + '\n' + par.join('\n\n') + '\n';
  }
  return { processa, inMarkdown, mmss, dividi, unisci, estensione, wav, SOPRA };
})();

/** K-02 (09/12): la registrazione va in IndexedDB a blocchi di 10 s mentre registri e resta finché non la aggiungi all'appunto
 *  o la butti: una trascrizione fallita o l'app chiusa non la perdono più. «🎙 Lezione audio» la ripropone. */
type Reg = { id: string; nome: string; tipo: string; n: number; quando: string; viva?: number; lez?: string; gia?: Gia; app?: string; ms?: number; drive?: string; agg?: boolean };   // lez: la prima parte della stessa lezione; app: l'appunto da cui è nata; ms: durata
const Registrazioni = (() => {
  let dbc: (() => Promise<IDBDatabase | null>) | null = null;
  const db = () => (dbc ||= idbCache(dbAudio, 'reg'))();   // 17/12: riaperta se iPadOS chiude la connessione mentre registri; creata al primo uso
  async function fai<T>(modo: IDBTransactionMode, f: (r: IDBObjectStore, p: IDBObjectStore) => IDBRequest | void): Promise<T | undefined> {
    const d = await db(); if (!d) return undefined;
    return new Promise(ok => {
      try { const t = d.transaction(['reg', 'pezzi'], modo), q = f(t.objectStore('reg'), t.objectStore('pezzi')); t.oncomplete = () => ok((q ? q.result : true) as T); t.onerror = t.onabort = () => { segnalaPiena(t.error, "l'audio"); ok(undefined); }; }
      catch (_) { ok(undefined); }
    });
  }
  const tra = (id: string) => IDBKeyRange.bound(id + '|', id + '|~');
  /** Aggiunge un blocco (in ordine) e aggiorna la scheda; false se l'archivio non è scrivibile. */
  const aggiungi = async (m: Reg, b: Blob) => {
    const si = !!await fai('readwrite', (r, p) => { const q = r.get(m.id); q.onsuccess = () => {   // la scheda può avere già il suo file su Drive: si tiene
      if (m.n && !q.result) { r.transaction.abort(); return; }   // archivio svuotato mentre si registra: un seguito senza inizio non si ascolta, e i dati non sono più di quell'account
      p.put(b, m.id + '|' + String(m.n).padStart(6, '0')); r.put({ ...q.result, ...m, n: m.n + 1, viva: Date.now() }, m.id); }; });
    if (si) m.n++; return si;
  };
  const segna = (id: string, gia: Gia) => fai('readwrite', r => { const q = r.get(id); q.onsuccess = () => { if (q.result) r.put({ ...q.result, gia }, id); }; });
  const elenco = async () => ((await fai<Reg[]>('readonly', r => r.getAll())) || []).sort((a, b) => b.quando.localeCompare(a.quando));
  /** null = non si legge, e lo dice: un audio vuoto passava per buono, e «Scarica» dava un file da 0 byte che sembrava salvato. */
  const audio = async (m: Reg) => { const z = await fai<Blob[]>('readonly', (_, p) => p.getAll(tra(m.id))); if (z?.length) return new Blob(z, { type: m.tipo }); avviso('Non riesco a leggere questa registrazione. Riprova.', 6000); return null; };
  const elimina = async (id: string) => { if (typeof Proteggi !== 'undefined') await Proteggi.inCorso; return fai('readwrite', (r, p) => { r.delete(id); p.delete(tra(id)); }); };   // 25/12: prima finisce la copia su Drive
  /** Il testo è nell'appunto: con la copia su Drive accesa l'audio resta finché non è confermata, poi si toglie da solo (AudioDrive). Se no si toglie subito. */
  const aggiunta = async (id: string) => {
    if (IN_ARTEFATTO || !Drive.collegato || imp().audioSuDrive === false) return elimina(id);
    await fai('readwrite', r => { const q = r.get(id); q.onsuccess = () => { if (q.result) r.put({ ...q.result, agg: true }, id); }; });
    await Privacy.conProteggi(); return Proteggi.caricaAudio(id);
  };
  return { aggiungi, segna, elenco, audio, elimina, aggiunta };
})();

/** 24/12: registrazioni che si stanno facendo o trascrivendo: non si trascrivono né si buttano dal menu, neanche da un'altra scheda. Il segno per le altre schede è
 *  un lucchetto del browser, che cade da solo se la scheda muore: così una registrazione interrotta torna recuperabile. Senza lucchetti vale l'ora dell'ultimo blocco. */
const inCorso = new Map<string, () => void>();
let registra = false;   // una registrazione alla volta: due mescolavano pillole e voce
const occupa = (id: string) => { if (inCorso.has(id)) return; let via = () => {}; const p = new Promise<void>(ok => { via = ok; }); inCorso.set(id, via); navigator.locks?.request('imc-' + id, () => p).catch(e => console.warn('lucchetto audio', e)); };
const libera = (id: string) => { inCorso.get(id)?.(); inCorso.delete(id); };
/** Le lezioni salvate e libere, dalla più recente; ognuna con le sue parti dalla prima. Una parte occupata occupa la lezione. */
async function libere(l: Reg[]): Promise<Reg[][]> {
  const p = await audioPreso(), presa = (m: Reg) => inCorso.has(m.id) || p(m), g = new Map<string, Reg[]>();
  for (const m of l) { const k = m.lez || m.id; g.set(k, [m, ...(g.get(k) || [])]); }
  return [...g.values()].filter(x => !x.some(presa));
}
/** Si può trascrivere? Al più 3 s: con la rete ferma il recupero della chiave da Drive non deve impedire di registrare. */
const chiaveGroq = async () => await Promise.race([Spiega.pronta(), new Promise<boolean>(r => setTimeout(r, 3000, false))]) && (!IA.claude || !!IA.chiave('groq'));
/** Sul telefono il foglio «Condividi» (da lì «Salva su File»); se non c'è o rifiuta, lo scarico normale. */
async function scaricaAudio(l: [Blob, string][]): Promise<void> {
  const f = l.map(([b, n]) => new File([b], n.replace(/[\\/:*?"<>|]/g, '-') + '.' + Lezioni.estensione(b), { type: b.type.split(';')[0] }));
  if (matchMedia('(pointer: coarse)').matches && navigator.canShare?.({ files: f })) try { await navigator.share({ files: f }); return; } catch (e) { if ((e as Error).name === 'AbortError') return; }
  for (const x of f) { const u = URL.createObjectURL(x); h('a', { href: u, download: x.name }).click(); setTimeout(() => URL.revokeObjectURL(u), 60000); }
}
/** Interfaccia: registra o carica, trascrivi, rivedi le correzioni con ▶, aggiungi all'appunto. */
async function lezioneAudioUI(contesto: { titolo: string; step: string; testo: string }, aggiungi: Aggiungi): Promise<void> {
  const chiave = await chiaveGroq(), salvate = await libere(await Registrazioni.elenco());
  const s = await chiedi('🎙 Lezione audio', [{ testo: '🎙 Registra ora', valore: 'reg' }, { testo: '📁 Carica un file audio', valore: 'file' },
    ...(salvate.length ? [{ testo: 'Registrazioni salvate (' + salvate.length + ')', valore: 'sal' }] : [])],
    chiave ? 'Trascrizione con autocorrezione (gratis con Groq: fino a ~8 ore al giorno).' : 'Senza la chiave Groq puoi registrare: l’audio resta salvato e lo trascrivi dopo.');
  if (s === 'sal') { caricaChunk('registrazioni.js', () => typeof ElencoAudio !== 'undefined').then(() => ElencoAudio.apri(async x => { x.forEach(m => occupa(m.id)); for (const m of x) { const b = await Registrazioni.audio(m); if (b) await elabora(b, m.nome, m.id, undefined, m.gia); else libera(m.id); } }), (e: Error) => avviso('⚠️ Lezione audio non disponibile: ' + e.message)); return; }
  if (s === 'file') {
    const inp = h('input', { type: 'file', accept: 'audio/*,.m4a,.mp3,.wav,.ogg,.webm,.aac,.flac,video/mp4' }) as HTMLInputElement;
    inp.onchange = () => { const f = inp.files && inp.files[0]; if (f) elabora(f, f.name.replace(/\.[^.]+$/, '')); };
    inp.click(); return;
  }
  if (s !== 'reg') return;
  if (registra) { avviso('Stai già registrando: tocca «Fine» prima di iniziarne un\'altra.', 6000); return; }
  if (!navigator.mediaDevices || !(window as any).MediaRecorder) { avviso('Questo browser non registra audio: usa «Carica un file» (es. dal registratore di iPhone).', 6000); return; }
  const microfono = () => navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: true } as any });
  let st: MediaStream; registra = true;   // già mentre chiede il microfono
  try { st = await microfono(); } catch (_) { registra = false; avviso('Microfono non consentito: abilitalo nelle impostazioni del browser.', 6000); return; }
  // 24/12: il microfono può staccarsi (cuffie tolte, un'altra app, il sistema): il registratore si ferma da solo. Prima la pillola contava ancora e «Fine» non
  // trascriveva niente. Ora una registrazione è fatta di parti, una per ogni volta che il microfono riparte (due file audio non si possono incollare).
  type Parte = { m: Reg; pezzi: Blob[]; salvo: Promise<void>; chiusa: Promise<void> };
  const parti: Parte[] = [], base = 'Lezione ' + new Date().toLocaleDateString('it-IT');
  let rec!: MediaRecorder, finito = false, pausa = false, muto = false, staccato = false;
  // v0.41.1: registrazione IN BACKGROUND: una pillola fissa in alto, puoi continuare a scrivere appunti
  let fatti = 0, dal = Date.now();   // l'orologio conta solo mentre si registra (dal = 0: fermo)
  const orologio = h('span.audio-orologio', null, '0:00'), punto = h('span.audio-punto');
  const tempo = () => fatti + (dal ? Date.now() - dal : 0);
  const segna = () => { orologio.textContent = (muto || staccato ? 'Ferma ' : '') + Lezioni.mmss(tempo() / 1000); };
  /** Dopo ogni cambio di stato: orologio, punto e tasto dicono se si sta registrando davvero. */
  function stato(): void {
    const va = !pausa && !muto && !staccato; if (!va && dal) { fatti += Date.now() - dal; dal = 0; } else if (va && !dal) dal = Date.now();
    punto.classList.toggle('fermo', !va); const t = va || muto && !pausa ? 'Pausa' : 'Riprendi a registrare'; bPausa.textContent = t === 'Pausa' ? '⏸' : '▶'; bPausa.title = t; bPausa.setAttribute('aria-label', t); segna();
  }
  /** Un solo avviso sul microfono: il nuovo toglie quello di prima. `ms` 0: resta finché non lo tocchi. */
  const basta = () => document.querySelectorAll<HTMLElement>('#avvisi .avviso').forEach(a => { if (/^\S+ Il microfono /.test(a.dataset.testo || '')) a.remove(); });
  const dice = (t: string, ms = 0) => { basta(); avviso(t, ms); };
  /** Manda nell'archivio quello che è ancora solo in memoria, senza aspettare il blocco da 10 s. */
  const scrivi = () => { if (rec.state !== 'inactive') rec.requestData(); };
  const ferma = () => { scrivi(); rec.pause(); };
  function avvia(s: MediaStream): void {
    // 24/12: fuori da Safari webm: in mp4 Chromium tiene in memoria un blocco intero in più (fino a 20 s persi se l'app si chiude, misurato)
    const tipo = (/^Apple/.test(navigator.vendor) ? ['audio/mp4', 'audio/webm;codecs=opus'] : ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4']).find(t => (window as any).MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported(t)) || '';
    const r = new MediaRecorder(s, { ...(tipo ? { mimeType: tipo } : {}), audioBitsPerSecond: 32000 }), via = Date.now();
    const m: Reg = { id: 'reg-' + via, nome: base + (parti.length ? ' · parte ' + (parti.length + 1) : ''), tipo: r.mimeType || tipo || 'audio/mp4', n: 0, quando: new Date().toISOString(), lez: parti[0]?.m.id, app: contesto.titolo }, t0 = tempo();
    const p: Parte = { m, pezzi: [], salvo: Promise.resolve(), chiusa: new Promise(ok => { r.onstop = () => { s.getTracks().forEach(t => t.stop()); ok(); if (rec === r && !finito) void perso(Date.now() - via > 5000); }; }) };
    // K-02: blocchi scritti uno dopo l'altro, nell'ordine di arrivo
    let detto = false; const PIENA = '⚠️ Non riesco a salvare l\'audio su questo dispositivo: non chiudere l\'app prima della trascrizione.';
    r.ondataavailable = e => { if (!e.data.size) return; p.pezzi.push(e.data); m.ms = tempo() - t0;
      p.salvo = p.salvo.then(async () => {   // 24/12: con la memoria piena un blocco saltato lasciava un buco; ora si riprova da quello, e gli altri aspettano
        while (m.n < p.pezzi.length) if (!await Registrazioni.aggiungi(m, p.pezzi[m.n])) { if (!detto) avviso(PIENA, 0); detto = true; return; }
        if (detto) document.querySelectorAll<HTMLElement>('#avvisi .avviso').forEach(x => { if (x.dataset.testo === PIENA) x.remove(); }); detto = false; }); };   // tutto salvato: l'avviso non vale più
    const t = s.getAudioTracks()[0], mia = () => rec === r && !finito && r.state !== 'inactive';
    t?.addEventListener('ended', () => { if (r.state !== 'inactive') r.stop(); });
    // interruzione breve (telefonata, un'altra app): si riprende nella stessa parte quando il microfono torna
    t?.addEventListener('mute', () => { if (!mia() || muto) return; muto = true; if (r.state === 'recording') ferma(); stato(); dice('⚠️ Il microfono è occupato, forse da una telefonata: ora non registro. Riparto da solo appena si libera.'); });
    t?.addEventListener('unmute', () => { if (!mia() || !muto) return; muto = false; if (!pausa) r.resume(); stato(); dice('🎙 Il microfono è libero' + (pausa ? ': tocca ▶ quando vuoi.' : ': registro di nuovo.'), 5000); });
    parti.push(p); occupa(m.id); rec = r; r.start(10000);
  }
  /** Il registratore si è fermato da solo. `prova`: si riparte subito col microfono che c'è (non se è durato meno di 5 s: si staccherebbe all'infinito). */
  async function perso(prova: boolean): Promise<void> {
    staccato = true; muto = false; stato();
    if (prova && !pausa && await riparti()) return;
    if (!finito) dice('⚠️ Il microfono si è staccato: non sto più registrando. L\'audio di prima è salvato. Tocca ▶ per continuare o «Fine» per trascrivere.');
  }
  async function riparti(ms = 0): Promise<boolean> {
    let s: MediaStream; try { s = await microfono(); } catch (_) { return false; }
    if (finito || !staccato) { s.getTracks().forEach(t => t.stop()); return true; }
    try { avvia(s); } catch (e) { console.warn('registratore', e); s.getTracks().forEach(t => t.stop()); return false; }
    staccato = pausa = false; stato(); dice('⚠️ Il microfono si era staccato: registro di nuovo (parte ' + parti.length + '). L\'audio di prima è salvato.', ms); return true;
  }
  Schermo.tieni('registrazione');   // 11/12: richiesto di nuovo al ritorno nell'app (prima si perdeva alla prima uscita)
  const tic = setInterval(segna, 500);
  const bPausa = h('button', { type: 'button', title: 'Pausa', 'aria-label': 'Pausa', onclick: async () => {
    if (staccato) { if (!await riparti(6000)) dice('⚠️ Il microfono non risponde: controlla che sia collegato e consentito, poi riprova.', 6000); return; }
    pausa = !pausa; if (!muto) { if (pausa) ferma(); else rec.resume(); } stato(); } }, '⏸');
  const pillola = h('div.audio-pillola.registra', { role: 'status', 'aria-label': 'Registrazione in corso' }, punto, orologio,
    bPausa,
    h('button.audio-fine', { type: 'button', title: 'Fine e trascrivi', 'aria-label': 'Fine e trascrivi', onclick: () => fine(true) }, '⏹', h('span', null, 'Fine')),
    h('button', { type: 'button', title: 'Annulla la registrazione', 'aria-label': 'Annulla la registrazione', onclick: async () => { if (await chiedi('Annullare la registrazione?', [{ testo: 'Butta l\'audio', valore: 'si', pericolo: true }]) === 'si') { fine(false); avviso('Registrazione annullata.'); } } }, '🗑'));
  impila(pillola);
  const avvisoUscita = () => { if (!document.hidden) return; scrivi(); avviso('🎙 La registrazione continua solo con l\'app aperta: torna qui se iOS la mette in pausa.', 6000); };
  document.addEventListener('visibilitychange', avvisoUscita);
  function fine(usa: boolean): void {
    if (finito) return; finito = true; Ascolta.muta = 0; registra = false;
    clearInterval(tic); document.removeEventListener('visibilitychange', avvisoUscita); pillola.remove(); Schermo.tieni('registrazione', false);
    basta();
    if (rec && rec.state !== 'inactive') rec.stop();
    const D = Drive.collegato ? Drive.per() : null;
    void (async () => { for (const p of parti) {   // una trascrizione alla volta, nell'ordine
      // 27/12 (C): l'ultimo pezzo arriva quando il registratore si ferma. Si aspettavano 3 s: più tardi mancava dal testo, senza dirlo, e con «Aggiungi» era perso
      if (!await Schermo.durante(avvisoFinche(Promise.race([p.chiusa.then(() => 1), new Promise(r => setTimeout(r, 2e4))]), 'Aspetto la fine della registrazione…')) && usa) avviso('⚠️ Il registratore non risponde: possono mancare gli ultimi secondi.', 0);
      await p.salvo;
      if (usa && p.pezzi.length) await elabora(new Blob(p.pezzi, { type: p.m.tipo }), p.m.nome, p.m.id, D, {}, p.m.n >= p.pezzi.length); else { await Registrazioni.elimina(p.m.id); libera(p.m.id); }
    } })();
  }
  Ascolta.muta = 1; Ascolta.taci();   // 24/12: la voce dell'app finirebbe nella registrazione, e si sentirebbe in aula
  try { avvia(st); } catch (e) { console.warn('registratore', e); st.getTracks().forEach(t => t.stop()); fine(false); avviso('Questo microfono non si può registrare qui: usa «Carica un file».', 6000); return; }
  // R54: chi cancella prende 'imc-svuota' e poi guarda se qualcuno registra; qui si fa il contrario, così uno dei due vede sempre l'altro
  if ((await navigator.locks?.query().catch(() => null))?.held?.some(x => x.name === 'imc-svuota')) { fine(false); avviso('⚠️ Un’altra finestra sta cancellando i dati da questo dispositivo: la registrazione non parte.', 9000); return; }
  void caricaChunk('uso.js', () => typeof Uso !== 'undefined').then(() => Uso.a('aul', parti[0].m.id, undefined, () => finito ? null : rec.state === 'recording' || 'pausa'), () => undefined);   // R6a B: lezione in aula
  avviso('🎙 Registro in sottofondo: continua pure a scrivere. Tocca «Fine» in basso quando la lezione finisce.', 5000);

  async function elabora(b: Blob, nome: string, id?: string, D = Drive.collegato ? Drive.per() : null, gia: Gia = {}, salvo = true): Promise<void> {   // D: l'account di quando nasce la trascrizione
    // la trascrizione lavora in sottofondo (pillola), poi un avviso apre la revisione
    const stato = h('span.audio-stato', null, 'Preparo…'), pill = h('div.audio-pillola.lavora.lez-parte', { role: 'status' }, h('span.audio-giro'), stato);
    impila(pill); if (id) occupa(id); pill.classList.toggle('solo-mem', !salvo);
    if (!salvo) pill.id = 'imc-mem-' + id;   // R71: solo in memoria: finché non si chiude, nessun'altra finestra può cancellare e ricaricare questa (Proteggi.aperta)
    const chiudi = async () => {
      if (salvo || await chiedi('Questa lezione non è salvata: se la chiudi, l’audio si perde.', [{ testo: 'Butta l\'audio', valore: 'si', pericolo: true }]) === 'si') { pill.remove(); libera('mem-' + id); }
    };
    const tasti = () => [...(id ? [h('button', { type: 'button', onclick: () => void scaricaAudio([[b, nome]]) }, 'Scarica')] : []), h('button', { type: 'button', 'aria-label': 'Chiudi', onclick: () => void chiudi() }, '✕')];
    try {
      const r = await Lezioni.processa(b, { ...contesto, titolo: contesto.titolo || nome }, t => { stato.textContent = t; }, gia, () => { if (id) void Registrazioni.segna(id, gia); });
      try { Tocco.clic(1); } catch (_) { /* */ } if (navigator.vibrate) navigator.vibrate([10, 60, 10]);
      svuota(pill); pill.classList.remove('lavora'); pill.classList.add('pronta');   // resta finché non la apri
      pill.append(h('button.audio-fine', { type: 'button', onclick: () => { pill.remove(); rivedi(b, nome, r, id, D, salvo ? undefined : () => impila(pill)); } }, '✓ Trascrizione pronta' + (r.corr.length ? ' · ' + r.corr.length + ' correzioni' : '') + ' — Rivedi'), ...(salvo ? [] : tasti()));
    } catch (e: any) {
      pill.classList.add('errore'); stato.textContent = '⚠️ ' + (e && e.message || e) + (!id ? '' : salvo ? ' · l\'audio resta salvato' : ' · l\'audio è solo in memoria. Scaricalo prima di chiudere l\'app');
      pill.append(h('button', { type: 'button', onclick: () => { pill.remove(); void elabora(b, nome, id, D, gia, salvo); } }, '↻ Riprova'), ...tasti());
    } finally { if (!salvo) occupa('mem-' + id); if (id) libera(id); }
  }
  function rivedi(b: Blob, nome: string, r: { seg: Segmento[]; corr: { i: number; prima: string; dopo: string; nota: string; ok: boolean }[] }, id?: string, D: typeof Drive | null = null, torna?: () => void): void {   // torna: R72, l'audio è solo in memoria: chi annulla ritrova la pillola, con la trascrizione
    const url = URL.createObjectURL(b), player = h('audio', { controls: true, src: url, preload: 'metadata', style: { width: '100%' } }) as HTMLAudioElement;
    player.addEventListener('play', () => Ascolta.taci());
    player.addEventListener('play', () => void caricaChunk('uso.js', () => typeof Uso !== 'undefined').then(() => Uso.a('ria', id || '', undefined, () => player.isConnected ? !player.paused : null), () => undefined));   // R6a B: riascolto
    const lista = h('div.audio-corr', null, r.corr.length ? null : h('div.tenue', null, '✓ Nessun punto dubbio: il testo era coerente.'),
      ...r.corr.map(c => h('label.audio-c', null,
        h('input', { type: 'checkbox', checked: true, onchange: (e: Event) => c.ok = (e.target as HTMLInputElement).checked }),
        h('button.btn-testo', { type: 'button', 'aria-label': 'Riascolta', onclick: (e: Event) => { e.preventDefault(); player.currentTime = Math.max(0, r.seg[c.i].s - 1); player.play(); } }, '▶ ' + Lezioni.mmss(r.seg[c.i].s)),
        h('div', null, h('div.audio-prima', null, c.prima), h('div.audio-dopo', null, c.dopo), c.nota ? h('div.tenue.piccolo', null, c.nota) : null))));
    const fs2 = foglio({ titolo: '🎙 Trascrizione pronta', etichettaSalva: 'Aggiungi', allaChiusura: () => torna ? torna() : libera('mem-' + id), corpo: h('div.modulo', null,
      h('div.tenue.piccolo', null, r.seg.length + ' frasi · ' + Lezioni.mmss(r.seg[r.seg.length - 1].e) + ' di audio · ' + r.corr.length + ' correzioni dell\'AI (togli la spunta per tenere l\'originale; ▶ per riascoltare).'),
      player, lista,
      h('button.btn.neutro', { type: 'button', onclick: async function su(): Promise<void> { try {   // intervento D: la registrazione salvata va sullo stesso file del caricamento automatico (niente doppione)
        if (id && Drive.collegato) { await Privacy.conProteggi(); if (!await Proteggi.caricaAudio(id)) throw new Error('caricamento non riuscito'); }
        else { const A = D || Drive.per(), c = await A.sottocartella('Lezioni audio'); await A.carica(nome.replace(/[\\/:*?"<>|]/g, '-') + '.' + ((b.type.split('/')[1] || 'm4a').split(';')[0]), c, b, b.type || 'audio/mp4'); }
        avviso('☁︎ Audio salvato in «Calendario personale/Lezioni audio».'); } catch (e) { Drive.avvisa(e, su, 'Audio non salvato su Drive. '); } } }, '☁︎ Salva anche l\'audio su Drive')),
      salva: () => { torna = undefined;
        // v0.43 memoria: ogni correzione accettata insegna «come suona → come si scrive»; quelle rifiutate la indeboliscono
        for (const c of r.corr) for (const d of MemoriaIA.differenze(c.prima, c.dopo)) {
          if (c.ok) { MemoriaIA.nota('audio', 'correzione', d.prima, d.dopo); for (const w of d.dopo.split(/\s+/)) if (w.length > 5) MemoriaIA.nota('audio', 'termine', w.replace(/[.,;:!?]/g, ''), null, .5); }
          else MemoriaIA.smentisci('audio', 'correzione', d.prima);
        }
        const seg = r.seg.map((x, i) => { const c = r.corr.find(z => z.i === i && z.ok); return c ? { ...x, t: c.dopo } : x; }); void Promise.resolve(aggiungi(Lezioni.inMarkdown(seg, nome), !!id)).then(si => { if (id && si !== false) void Registrazioni.aggiunta(id); }); setTimeout(() => URL.revokeObjectURL(url), 60000); } });
    void fs2;
  }
}
