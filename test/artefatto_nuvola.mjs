// test/artefatto_nuvola.mjs — 14/12 fusione F3 (docs/scouting/2026-12-14-fusione-artefatti.md, A3–A4, D2 = a): Nuvola privata e Drive dal
// connettore dentro l'artefatto (chunk artefatto.js), con `db`, `user` e `mcp` finti secondo il contratto 0.2.110. 0 token.
// Nuvola: record in data/users/<id>/p0…p63 (pacchi per hash), unione per updatedAt, migrazione una tantum da rec/ (copia, non cancella),
// solo i pacchi cambiati si riscrivono, rilettura fresca prima di scrivere, pacco pieno, cache non confermata, guasto passeggero.
// Drive: ricerca tradotta nella sintassi del connettore (title, parentId), contenuto da risorsa incorporata base64, export, metadati,
// sola lettura, errori del connettore in italiano.
// Uso: node test/artefatto_nuvola.mjs   (dopo node build.mjs; codice di uscita 1 se qualcosa fallisce; ultima riga «Nuvola N/N»)
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

let ok = 0, ko = 0;
async function t(nome, fn) { try { await fn(); ok++; console.log('  ✓ ' + nome); } catch (e) { ko++; console.log('  ✗ ' + nome + ' — ' + (e && e.message)); } }
function vero(c, m) { if (!c) throw new Error(m || 'condizione falsa'); }
const rec = (id, updatedAt, extra = {}) => ({ id, type: 'evento', updatedAt, titolo: 'R ' + id, inizio: '2026-12-15T09:00', fine: '2026-12-15T10:00', ...extra });   // con le date: Riepilogo.conta ripara come Stato.unisci

/** Database finto: documenti per percorso; una raccolta è il genitore diretto. `cache` = la prossima lettura è dalla cache. */
function dbFinto(iniziali = {}) {
  const docs = new Map(Object.entries(iniziali)), scritture = [], letture = [];
  const st = { cache: false, guasti: [], frescoExtra: null };
  const snap = (p) => ({ id: p.split('/').pop(), exists: docs.has(p), data: () => (docs.has(p) ? JSON.parse(JSON.stringify(docs.get(p))) : undefined) });
  const db = {
    collection: (coll) => ({
      async get() { letture.push(coll); const n = coll.split('/').length, d = [...docs.keys()].filter(p => p.startsWith(coll + '/') && p.split('/').length === n + 1).sort();
        const fromCache = st.cache; st.cache = false; return { docs: d.map(snap), metadata: { fromCache } }; },
      doc: (id) => ({
        async get() { const p = coll + '/' + id; if (st.frescoExtra && st.frescoExtra[p]) { const x = docs.get(p) || { r: {} }; docs.set(p, { ...x, r: { ...x.r, ...st.frescoExtra[p] } }); delete st.frescoExtra[p]; } return snap(p); },
        async set(corpo) { const g = st.guasti.shift(); if (g) throw Object.assign(new Error(g), { code: g });
          const p = coll + '/' + id; vero(JSON.stringify(corpo).length <= 262144, 'documento oltre 256 KiB'); scritture.push(p); docs.set(p, JSON.parse(JSON.stringify(corpo))); },
      }),
    }),
  };
  return { db, docs, scritture, letture, st };
}

function sandbox({ db, locali = [], id = 'u1', proprietario = true, mcp = null, memoria = {} } = {}) {
  const ls = { ...memoria }, stato = new Map(locali.map(r => [r.id, r])), unioni = [], cambi = [], avvisi = [];
  const Stato = {
    unisci(est) { unioni.push(est.length); let n = 0; for (const e of est) { if (e.deleted && e.scaduta && !stato.has(e.id)) continue;   // come Stato.unisci: lapidi scadute già ripulite
      const m = stato.get(e.id); if (!m || (e.updatedAt || 0) > (m.updatedAt || 0)) { stato.set(e.id, e); n++; } } return n; },
    esporta: () => Array.from(stato.values()), rec: stato,
  };
  const Drive = { stato: { ultimoSync: 0 }, cambia: (s, m) => cambi.push([s, m]) };
  const utente = { id: async () => id, isOwner: async () => proprietario };
  const ctx = {
    console, setTimeout, clearTimeout, Promise, JSON, Date, Math, TextEncoder, Blob, atob, Uint8Array, Error, Object, Array, String, Number, URL, Response,
    localStorage: { getItem: k => (k in ls ? ls[k] : null), setItem: (k, v) => { ls[k] = String(v); }, removeItem: k => { delete ls[k]; } },
    claudeRuntime: () => ({ use: async c => (c === 'db' ? db : c === 'user' ? utente : c === 'mcp' ? mcp : null) }),
    avviso: (m) => avvisi.push(m), h: () => ({}), riga: () => ({}), Drive,
    // 🟡 2 del ponte: unione.js vero (Riepilogo), caricato come fa caricaChunk nell'app
    caricaChunk: async (file, pronto) => { if (!pronto()) vm.runInContext(readFileSync('dist/' + file, 'utf8'), ctx); },
  };
  vm.createContext(ctx);
  // 21/12: Riepilogo.conta ripara come Stato.unisci, con il riparaRec vero di app.js (da LISTE_IMP a Stato escluso)
  const app = readFileSync('dist/app.js', 'utf8'); vm.runInContext(app.slice(app.indexOf('const LISTE_IMP'), app.search(/const Stato\s*=/)), ctx);
  vm.runInContext(app.slice(app.indexOf('const UnioneLibro'), app.indexOf('const UnioneMem')), ctx);   // unisciRec: usata dal conto dell'import (22/12)
  vm.runInContext(readFileSync('dist/artefatto.js', 'utf8') + '\n;globalThis.__A = Artefatto;', ctx);
  ctx.Stato = Stato;   // dopo il caricamento: niente sync automatica all'avvio nella sandbox
  return { A: ctx.__A, stato, unioni, cambi, ls, Drive, avvisi };
}
const C = 'data/users/u1';

await t('prima sync: rec/ migrato (copiato, non cancellato), locali e migrati nei pacchi privati, stato «ok»', async () => {
  const f = dbFinto({ 'rec/a': rec('a', 5), 'rec/b': rec('b', 6) });
  const s = sandbox({ db: f.db, locali: [rec('c', 1), rec('d', 2), rec('e', 3)] });
  await s.A.sincronizza();
  vero(s.stato.size === 5, 'record locali ' + s.stato.size);
  const privati = [...f.docs.keys()].filter(p => p.startsWith(C + '/')), dentro = privati.flatMap(p => Object.keys(f.docs.get(p).r)).sort();
  vero(dentro.join() === 'a,b,c,d,e', dentro.join());
  vero(privati.every(p => /^data\/users\/u1\/p\d+$/.test(p)) && f.docs.has('rec/a') && f.docs.has('rec/b'), privati.join());
  vero(s.A.nuvola.migrati === 2 && s.ls['imc-nuvola-rec'] === '1' && s.cambi.at(-1)[0] === 'ok', JSON.stringify([s.A.nuvola, s.cambi.at(-1)]));
  vero(f.scritture.length === new Set(f.scritture).size, 'un pacco scritto una volta sola');
});
await t('seconda sync senza modifiche: nessuna scrittura; rec/ non si rilegge', async () => {
  const f = dbFinto({ 'rec/a': rec('a', 5) });
  const s = sandbox({ db: f.db, locali: [rec('c', 1)] });
  await s.A.sincronizza(); const n = f.scritture.length, l = f.letture.filter(x => x === 'rec').length;
  await s.A.sincronizza();
  vero(f.scritture.length === n && f.letture.filter(x => x === 'rec').length === l, JSON.stringify([f.scritture, f.letture]));
});
await t('rec/ vuoto o già migrato su questo dispositivo: si legge una volta sola', async () => {
  const f = dbFinto({});
  const s = sandbox({ db: f.db, locali: [rec('c', 1)] });
  await s.A.sincronizza(); await s.A.sincronizza();
  vero(f.letture.filter(x => x === 'rec').length === 1 && s.ls['imc-nuvola-rec'] === '1', JSON.stringify(f.letture));
});
await t('non proprietario: rec/ non si legge (era del proprietario)', async () => {
  const f = dbFinto({ 'rec/a': rec('a', 5) });
  const s = sandbox({ db: f.db, locali: [rec('c', 1)], proprietario: false });
  await s.A.sincronizza();
  vero(!f.letture.includes('rec') && !s.stato.has('a'), JSON.stringify(f.letture));
});
await t('un record più nuovo da un altro dispositivo vince; una modifica locale riscrive solo il suo pacco', async () => {
  const s0 = sandbox({ db: dbFinto().db }), pa = s0.A.paccoDi('a'), pc = s0.A.paccoDi('c');
  const f = dbFinto({ [C + '/' + pa]: { v: 1, r: { a: rec('a', 9, { titolo: 'nuovo' }) } } });
  const s = sandbox({ db: f.db, locali: [rec('a', 4), rec('c', 1)], memoria: { 'imc-nuvola-rec': '1' } });
  await s.A.sincronizza();
  vero(s.stato.get('a').titolo === 'nuovo', 'remoto più nuovo non unito');
  vero(f.scritture.length === 1 && f.scritture[0] === C + '/' + pc, 'scritture ' + f.scritture.join());
  f.scritture.length = 0; s.stato.set('c', rec('c', 20));
  await s.A.sincronizza();
  vero(f.scritture.join() === C + '/' + pc, 'solo il pacco di c: ' + f.scritture.join());
});
await t('prima di scrivere il pacco si rilegge: un record scritto da un altro dispositivo nel frattempo resta', async () => {
  const s0 = sandbox({ db: dbFinto().db }), pc = s0.A.paccoDi('c');
  const f = dbFinto(); f.st.frescoExtra = { [C + '/' + pc]: { z: rec('z', 7) } };
  const s = sandbox({ db: f.db, locali: [rec('c', 1)], memoria: { 'imc-nuvola-rec': '1' } });
  await s.A.sincronizza();
  const r = f.docs.get(C + '/' + pc).r;
  vero(r.c && r.z, Object.keys(r).join());
});
await t('lapide già ripulita qui: non torna nel pacco riscritto', async () => {
  const s0 = sandbox({ db: dbFinto().db }), pc = s0.A.paccoDi('c');
  let morto = 'm0'; for (let i = 0; s0.A.paccoDi(morto) !== pc; i++) morto = 'm' + i;
  const f = dbFinto({ [C + '/' + pc]: { v: 1, r: { [morto]: rec(morto, 1, { deleted: true, scaduta: true }) } } });
  const s = sandbox({ db: f.db, locali: [rec('c', 1)], memoria: { 'imc-nuvola-rec': '1' } });
  await s.A.sincronizza();
  vero(!f.docs.get(C + '/' + pc).r[morto] && f.docs.get(C + '/' + pc).r.c, Object.keys(f.docs.get(C + '/' + pc).r).join());
});
await t('pacco pieno (S1, 20/12): il record oltre 250 KB va a pezzi nei suoi documenti g…, ogni documento sotto i 256 KiB; un altro dispositivo lo ricompone', async () => {
  const f = dbFinto(), g = rec('g', 1, { testo: 'x"\\'.repeat(100000) });
  const s = sandbox({ db: f.db, locali: [g, rec('c', 1)], memoria: { 'imc-nuvola-rec': '1' } });
  await s.A.sincronizza();
  const nomi = [...f.docs.keys()].filter(p => /\/g[0-9a-z]+-\d+$/.test(p));
  vero(nomi.length >= 2 && s.cambi.at(-1)[0] === 'ok' && !/troppo grandi/.test(s.cambi.at(-1)[1] || ''), JSON.stringify([nomi, s.cambi.at(-1)]));
  const y = sandbox({ db: f.db, memoria: { 'imc-nuvola-rec': '1' } }); await y.A.sincronizza();
  vero(y.stato.has('c') && y.stato.get('g') && y.stato.get('g').testo === g.testo, 'ricomposto: ' + !!y.stato.get('g'));
});
await t('S1: la lapide piccola torna nel pacco e il documento grande si svuota; una versione nuova a meno pezzi svuota i pezzi in più', async () => {
  const f = dbFinto(), m = { 'imc-nuvola-rec': '1' };
  const s = sandbox({ db: f.db, locali: [rec('g', 1, { testo: 'x'.repeat(600000) })], memoria: m }); await s.A.sincronizza();
  const prima = [...f.docs.keys()].filter(p => /\/g/.test(p)).length;
  s.stato.set('g', { ...s.stato.get('g'), testo: 'x'.repeat(300000), updatedAt: 2 }); await s.A.sincronizza();
  const pieni = () => [...f.docs.entries()].filter(([p, d]) => /\/g/.test(p) && d.z).length;
  vero(prima >= 3 && pieni() === 2, 'pezzi ' + prima + ' → pieni ' + pieni());
  s.stato.set('g', { id: 'g', type: 'evento', updatedAt: 3, deleted: true }); await s.A.sincronizza();
  vero(pieni() === 0, 'documenti grandi ancora pieni: ' + pieni());
  const y = sandbox({ db: f.db, memoria: { ...m } }); await y.A.sincronizza();
  vero(y.stato.get('g') && y.stato.get('g').deleted, 'la lapide arriva');
});
await t('lettura dalla cache non confermata: si unisce, ma non si scrive', async () => {
  const f = dbFinto(); f.st.cache = true;
  const s = sandbox({ db: f.db, locali: [rec('c', 1)], memoria: { 'imc-nuvola-rec': '1' } });
  await s.A.sincronizza();
  vero(f.scritture.length === 0 && s.cambi.at(-1)[0] === 'attesa', JSON.stringify(s.cambi));
});
await t('guasto passeggero (unavailable) su una scrittura: un nuovo tentativo e si chiude «ok»', async () => {
  const f = dbFinto(); f.st.guasti = ['unavailable'];
  const s = sandbox({ db: f.db, locali: [rec('c', 1)], memoria: { 'imc-nuvola-rec': '1' } });
  await s.A.sincronizza();
  vero(f.scritture.length === 1 && s.cambi.at(-1)[0] === 'ok', JSON.stringify(s.cambi));
});
await t('spazio pieno (quota_exceeded): errore detto a parole, i dati restano qui', async () => {
  const f = dbFinto(); f.st.guasti = ['quota_exceeded'];
  const s = sandbox({ db: f.db, locali: [rec('c', 1)], memoria: { 'imc-nuvola-rec': '1' } });
  await s.A.sincronizza();
  vero(s.cambi.at(-1)[0] === 'errore' && /Spazio di Claude pieno/.test(s.cambi.at(-1)[1]) && s.stato.has('c'), JSON.stringify(s.cambi));
});
await t('senza id di chi guarda (user assente): niente sync, stato detto, nessun errore', async () => {
  const f = dbFinto();
  const s = sandbox({ db: f.db, id: null, locali: [rec('c', 1)] });
  await s.A.sincronizza();
  vero(f.scritture.length === 0 && f.letture.length === 0 && /restano su questo dispositivo/.test(s.cambi.at(-1)[1]), JSON.stringify(s.cambi));
});

// ---------------- Drive dal connettore ----------------
function mcpFinto(risposte) {
  const chiamate = [];
  return { chiamate, mcp: { async callTool(server, tool, input) { chiamate.push({ server, tool, input }); const r = risposte[tool]; if (r instanceof Error) throw r; return typeof r === 'function' ? r(input) : r; } } };
}
const F = (id, title, extra = {}) => ({ id, title, mimeType: 'application/pdf', modifiedTime: '2026-12-01T00:00:00Z', fileSize: '10', viewUrl: 'https://drive.google.com/file/d/' + id + '/view', parentId: 'P', ...extra });

await t('Drive: elenco di una cartella tradotto (parentId, title), ordinato per nome, con i campi di Drive v3', async () => {
  const m = mcpFinto({ search_files: { payload: { files: [F('2', 'b.pdf'), F('1', 'a.pdf')] } } });   // contratto: result.payload
  const s = sandbox({ db: dbFinto().db, mcp: m.mcp });
  const u = new URL('https://www.googleapis.com/drive/v3/files'); u.searchParams.set('q', "'P' in parents and trashed = false and name contains 'cap'"); u.searchParams.set('orderBy', 'name');
  const j = await (await s.A.drive(u)).json();
  vero(m.chiamate[0].server === 'Google Drive' && m.chiamate[0].tool === 'search_files' && m.chiamate[0].input.query === "parentId = 'P' and trashed = false and title contains 'cap'", JSON.stringify(m.chiamate[0]));
  vero(!('orderBy' in m.chiamate[0].input) && j.files.map(x => x.name).join() === 'a.pdf,b.pdf' && j.files[0].webViewLink.includes('/d/1/') && j.files[0].parents[0] === 'P', JSON.stringify(j));
});
await t('Drive: più pagine del connettore fino a pageSize', async () => {
  let n = 0;
  const m = mcpFinto({ search_files: () => ({ content: [{ type: 'text', text: JSON.stringify({ files: [F('x' + n, 'f' + n)], nextPageToken: ++n < 3 ? 't' + n : '' }) }] }) });   // senza payload: il testo JSON
  const s = sandbox({ db: dbFinto().db, mcp: m.mcp });
  const j = await (await s.A.drive('https://www.googleapis.com/drive/v3/files?q=trashed%20%3D%20false&pageSize=5&orderBy=modifiedTime%20desc')).json();
  vero(j.files.length === 3 && m.chiamate.length === 3 && m.chiamate[1].input.pageToken === 't1' && m.chiamate[0].input.orderBy === 'modifiedTime desc', JSON.stringify([j, m.chiamate]));
});
await t('Drive: contenuto (alt=media) dalla risorsa incorporata in base64, export con exportMimeType, metadati', async () => {
  const b64 = Buffer.from('ciao mondo').toString('base64');
  const m = mcpFinto({ download_file_content: { content: [{ type: 'resource', resource: { uri: 'googledrive://file/1', mimeType: 'text/plain', blob: b64 } }, { type: 'text', text: '{"content":"(file sent separately)"}' }] },
    get_file_metadata: { payload: F('1', 'a.pdf') } });
  const s = sandbox({ db: dbFinto().db, mcp: m.mcp });
  vero(await (await s.A.drive('https://www.googleapis.com/drive/v3/files/1?alt=media')).text() === 'ciao mondo');
  await s.A.drive('https://www.googleapis.com/drive/v3/files/1/export?mimeType=text%2Fcsv');
  vero(m.chiamate[1].input.fileId === '1' && m.chiamate[1].input.exportMimeType === 'text/csv' && !('exportMimeType' in m.chiamate[0].input), JSON.stringify(m.chiamate));
  const meta = await (await s.A.drive('https://www.googleapis.com/drive/v3/files/1?fields=name,parents')).json();
  vero(meta.name === 'a.pdf' && meta.mimeType === 'application/pdf', JSON.stringify(meta));
});
await t('Drive: contenuto nella forma vera del visore (sonda del 15/12): base64 in payload.content, content vuoto o col testo JSON', async () => {
  // risposte viste dal vivo in claude.ai (artefatto f2f50cd9): file grande content: [], file piccolo un blocco di testo con lo stesso JSON
  const testo = '{"formato":"imc-ponte-1","città":"Perù ✓"}', b64 = Buffer.from(testo).toString('base64');
  const carico = { id: '1', title: 'dati.p1.json', mimeType: 'application/json', content: b64 };
  for (const risp of [{ content: [], structuredContent: carico, payload: carico }, { content: [{ type: 'text', text: JSON.stringify(carico) }], structuredContent: carico, payload: carico }]) {
    const s = sandbox({ db: dbFinto().db, mcp: mcpFinto({ download_file_content: risp }).mcp });
    const r = await s.A.drive('https://www.googleapis.com/drive/v3/files/1?alt=media');
    vero(await r.text() === testo, 'testo letto: ' + JSON.stringify(risp.content));
  }
  // il segnaposto «(file sent separately)» senza risorsa non è un contenuto: errore chiaro, non un file sbagliato
  const s = sandbox({ db: dbFinto().db, mcp: mcpFinto({ download_file_content: { content: [], payload: { ...carico, content: '(file sent separately)' } } }).mcp });
  let e = null; try { await s.A.drive('https://www.googleapis.com/drive/v3/files/1?alt=media'); } catch (x) { e = x; }
  vero(e && /non ha restituito il contenuto/.test(e.message), e && e.message);
});
await t('Drive: sola lettura (POST, upload, Calendar) e errori del connettore in italiano', async () => {
  const m = mcpFinto({ search_files: Object.assign(new Error('x'), { code: 'server_not_connected' }) });
  const s = sandbox({ db: dbFinto().db, mcp: m.mcp });
  for (const [u, o] of [['https://www.googleapis.com/drive/v3/files', { method: 'POST' }], ['https://www.googleapis.com/upload/drive/v3/files', {}], ['https://www.googleapis.com/calendar/v3/calendars', {}]]) {
    let e = null; try { await s.A.drive(u, o); } catch (x) { e = x; }
    vero(e && /sola lettura/.test(e.message), u + ' ' + (e && e.message));
  }
  let e = null; try { await s.A.drive('https://www.googleapis.com/drive/v3/files?q=x'); } catch (x) { e = x; }
  vero(e && /non è collegato a Claude/.test(e.message) && m.chiamate.length === 1, e && e.message);
  const s2 = sandbox({ db: dbFinto().db, mcp: null }); e = null; try { await s2.A.drive('https://www.googleapis.com/drive/v3/files'); } catch (x) { e = x; }
  vero(e && /non è disponibile/.test(e.message), e && e.message);
  // P-13.1 (SCOUT 13, 20/12): «no reply from shell» e «request failed» del connettore detti in italiano, senza il messaggio tecnico
  for (const msg of ['no reply from shell', 'request failed']) {
    const s3 = sandbox({ db: dbFinto().db, mcp: mcpFinto({ create_file: new Error(msg) }).mcp }); e = null;
    try { await s3.A.strumento('create_file', { title: 'x' }); } catch (x) { e = x; }
    vero(e && e.message === 'Claude non ha risposto: riprovo tra 10 minuti', msg + ' → ' + (e && e.message));
  }
});

await t('🟡 2 del ponte: la prima lettura della copia di Claude dice i 4 numeri se porta qualcosa; le sync dopo restano mute', async () => {
  const f = dbFinto({ [C + '/p1']: { v: 1, r: { x: rec('x', 9), c: rec('c', 1) } } });
  const s = sandbox({ db: f.db, locali: [rec('c', 1), rec('d', 2)], memoria: { 'imc-nuvola-rec': '1' } });
  await s.A.sincronizza();
  vero(s.avvisi.length === 1 && s.avvisi[0] === 'Dalla copia di Claude: 1 nuovo · 0 aggiornati · 1 già presenti.', 'avvisi ' + JSON.stringify(s.avvisi));
  vero(s.stato.has('x'), 'il record della copia di Claude non è arrivato');
  f.docs.set(C + '/p2', { v: 1, r: { y: rec('y', 10) } });
  await s.A.sincronizza();
  vero(s.stato.has('y') && s.avvisi.length === 1, 'seconda sync: unione muta attesa, avvisi ' + JSON.stringify(s.avvisi));
});

await t('🟡 2 del ponte: prima lettura senza novità = nessun avviso', async () => {
  const f = dbFinto({ [C + '/p1']: { v: 1, r: { c: rec('c', 1) } } });
  const s = sandbox({ db: f.db, locali: [rec('c', 1)], memoria: { 'imc-nuvola-rec': '1' } });
  await s.A.sincronizza();
  vero(s.avvisi.length === 0 && s.stato.size === 1, 'avvisi ' + JSON.stringify(s.avvisi));
});

// ---- 20/12 (voce di B, segnalazione dell'utente): «i 3 programmi salvati nell'iPad non si sincronizzano bene tra i vari device:
// a volte me ne ritrovo altri che avevo già eliminato, a volte mi spariscono». Due dispositivi X e Y sulla stessa nuvola.
// Misura vera: dati.json su Drive pesa 12,9 MB → in media ~200 KB per pacco (64 pacchi, tetto 250 KB); un piano AI di 18 giorni
// pesa ~50 KB (misurato con piani_equita) e la sua lapide lo stesso (Stato.elimina tiene tutto il contenuto, 03-modello.ts:367).
const stessoPacco = (A, id, n) => { const p = A.paccoDi(id), l = []; for (let i = 0; l.length < n; i++) if (A.paccoDi('f' + i) === p) l.push('f' + i); return l; };
const piano = (u, extra = {}) => ({ id: 'pk-ai-prova', type: 'pacchetto', updatedAt: u, contenuto: { id: 'ai-prova', origine: 'ai_neuro', giorni: 'g'.repeat(60000) }, ...extra });
const elimina = (s, id, u) => { const r = s.stato.get(id); s.stato.set(id, { ...r, deleted: true, updatedAt: u }); };   // come Stato.elimina: deleted + salva
await t('due dispositivi, (b): un piano salvato su X arriva su Y anche con il pacco quasi pieno (~200 KB, la media reale)', async () => {
  const f = dbFinto(), m = { 'imc-nuvola-rec': '1' };
  const X0 = sandbox({ db: f.db, memoria: m }), riemp = stessoPacco(X0.A, 'pk-ai-prova', 5).map((id, i) => rec(id, 1 + i, { testo: 'x'.repeat(40000) }));
  const Y = sandbox({ db: f.db, locali: riemp.map(r => ({ ...r })), memoria: { ...m } }); await Y.A.sincronizza();
  const X = sandbox({ db: f.db, locali: riemp.map(r => ({ ...r })).concat([piano(100)]), memoria: { ...m } }); await X.A.sincronizza();
  await Y.A.sincronizza();
  vero(Y.stato.has('pk-ai-prova'), 'su Y il piano non è arrivato; scartati da X: ' + X.A.nuvola.scartati);
});
await t('due dispositivi, (a): un piano eliminato su X resta eliminato su Y (la lapide arriva anche col pacco quasi pieno)', async () => {
  const f = dbFinto(), m = { 'imc-nuvola-rec': '1' };
  const X0 = sandbox({ db: f.db, memoria: m }), riemp = stessoPacco(X0.A, 'pk-ai-prova', 4).map((id, i) => rec(id, 1 + i, { testo: 'x'.repeat(40000) }));
  const comuni = () => riemp.map(r => ({ ...r })).concat([piano(10)]);
  const X = sandbox({ db: f.db, locali: comuni(), memoria: { ...m } }), Y = sandbox({ db: f.db, locali: comuni(), memoria: { ...m } });
  await X.A.sincronizza(); await Y.A.sincronizza();
  vero([...f.docs.values()].some(d => d.r && d.r['pk-ai-prova']), 'prima: il piano è nella nuvola');
  X.stato.set('f-nuovo', rec(stessoPacco(X.A, 'pk-ai-prova', 5)[4], 50, { testo: 'x'.repeat(30000) }));   // nel frattempo il pacco cresce (appunti, quiz)
  elimina(X, 'pk-ai-prova', 100); await X.A.sincronizza();
  await Y.A.sincronizza();
  const y = Y.stato.get('pk-ai-prova');
  vero(y && y.deleted, 'su Y il piano eliminato su X è ancora vivo; scartati da X: ' + X.A.nuvola.scartati);
});

await t('due dispositivi, aggiornamento: dopo una versione nuova con la memoria locale vuota il piano salvato si ritrova dalla nuvola', async () => {
  const f = dbFinto(), m = { 'imc-nuvola-rec': '1' };
  const X0 = sandbox({ db: f.db, memoria: m }), riemp = stessoPacco(X0.A, 'pk-ai-prova', 5).map((id, i) => rec(id, 1 + i, { testo: 'x'.repeat(40000) }));
  const X = sandbox({ db: f.db, locali: riemp.map(r => ({ ...r })).concat([piano(100)]), memoria: { ...m } }); await X.A.sincronizza();
  const X2 = sandbox({ db: f.db, memoria: { ...m } }); await X2.A.sincronizza();   // stesso dispositivo dopo l'aggiornamento, IndexedDB vuoto
  vero(X2.stato.has('pk-ai-prova'), 'il piano era «solo su questo dispositivo» (scartati ' + X.A.nuvola.scartati + '): con la memoria vuota è perso');
});
console.log((ko ? '✗ ' : '') + 'Nuvola ' + ok + '/' + (ok + ko));
process.exit(ko ? 1 : 0);
