// test/ponte.mjs — Ponte PWA ⇄ artefatto, parte 1 (15/12/2026, docs/scouting/2026-12-15-ponte-pwa-artefatto.md).
// Contratto di Ponte (src/su-richiesta/07-ponte.ts, chunk fonti-drive.js) con Drive finto in comune fra due app finte: la PWA che scrive
// ponte/dati.pN.json e l'artefatto che le legge col connettore (sola lettura) e le unisce. Stato finto con la regola di Stato.unisci
// (vince l'updatedAt strettamente più alto, un record per id). Record di più tipi e materie, testi in italiano e in inglese.
// Uso: node test/ponte.mjs   (codice di uscita 1 se qualcosa fallisce; ultima riga «Ponte N/N»)
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const QUI = path.dirname(fileURLToPath(import.meta.url));
const SRC = path.join(QUI, '..', 'src', 'su-richiesta');
const ts = createRequire(import.meta.url)('typescript');
let ok = 0, ko = 0;
async function t(nome, fn) { try { await fn(); ok++; console.log('  ✓ ' + nome); } catch (e) { ko++; console.log('  ✗ ' + nome + ' — ' + (e && e.message)); } }
function eq(a, b, m) { const x = JSON.stringify(a), y = JSON.stringify(b); if (x !== y) throw new Error((m || 'atteso') + ': ' + y.slice(0, 200) + ', ottenuto ' + x.slice(0, 200)); }
function vero(c, m) { if (!c) throw new Error(m || 'condizione falsa'); }
// 21/12: Riepilogo.conta ripara come Stato.unisci, con il riparaRec vero (03-modello.ts, da LISTE_IMP a Stato escluso)
const modello = fs.readFileSync(path.join(SRC, '../03-modello.ts'), 'utf8'), ripara = modello.slice(modello.indexOf('const LISTE_IMP'), modello.indexOf('const Stato = '))
  + modello.slice(modello.indexOf('const StatQC = '), modello.indexOf('\n};', modello.indexOf('const StatQC = ')) + 3) + '\n';   // 22/12: intero (prima si fermava al primo «};», dentro conti): serve a UnioneMem e a unisciRec
const codice = [ts.transpileModule(ripara, { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText].concat(['../07-fsrs.ts', '../07-unionememoria.ts', '../07-unionelibro.ts', '../07-unioneparti.ts', '../07-scambio.ts', '07-fontistudiodrive.ts', '07-ponte.ts', '07-riepilogo.ts', '07-drivepwa.ts'].map(f => ts.transpileModule(fs.readFileSync(path.join(SRC, f), 'utf8'), { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText)).join('\n')
  + '\n;this.P = Ponte; this.F = FontiStudioDrive; this.R = Riepilogo; this.D = DrivePwa; this.S = Scambio;';

// ---------- Drive finto, in comune: file con cartella, versione (modifiedTime) e contenuto; la ricerca per prefisso del nome come Drive v3 ----------
let files = [], prossimo = 1, orologio = Date.parse('2026-12-15T16:00:00Z'), scaricati = 0;
const scritto = () => new Date(orologio++).toISOString();
let creaRifiuta = false, scopeVero = false, limiteInput = 0, spostaRifiuta = false, msgGrande = '', sempreGuasto = '';   // 20/12: msgGrande = come risponde il connettore a un input grande (iPad: «no reply from shell», «request failed»); sempreGuasto = ogni create_file fallisce così   // spostaRifiuta: update_file non concesso all'artefatto (18/12)   // limiteInput: il connettore vero rifiuta un input troppo grande (iPad, 17/12)   // scopeVero: la PWA (drive.file) non può modificare i file creati dal connettore di Claude
/** Il connettore di Claude: create_file (parte 3, crea e non riscrive) e update_file con parentId (18/12: sposta, mai elimina). */
const artefattoFinto = conta => ({ async strumento(nome, x) {
  if (nome === 'update_file') {
    conta.update = (conta.update || 0) + 1;
    if (spostaRifiuta) throw Object.assign(new Error('Accesso a Google Drive non concesso a questa pagina'), { codice: 'not_granted' });
    const f = files.find(y => y.id === x.fileId); vero(f && x.parentId && Object.keys(x).sort().join() === 'fileId,parentId', 'update_file: ' + JSON.stringify(x));
    conta.spostati.push(f.name); f.parent = x.parentId; return { payload: {} };
  }
  vero(nome === 'create_file' && x.contentMimeType === 'application/json' && x.disableConversionToGoogleType === true, 'create_file: ' + nome);
  if (creaRifiuta) throw new Error('Accesso a Google Drive non concesso a questa pagina');
  if (sempreGuasto) { conta.guasti = (conta.guasti || 0) + 1; throw new Error(sempreGuasto); }
  if (limiteInput && Buffer.byteLength(JSON.stringify(x)) > limiteInput) { conta.troppo = (conta.troppo || 0) + 1; throw new Error(msgGrande || 'Drive ha rifiutato la richiesta: tool input is too large or too deeply nested'); }
  vero(!files.some(f => f.name === x.title && f.parent === x.parentId), 'create_file non riscrive: ' + x.title);
  conta.create.push(x.title); files.push({ id: 'f' + prossimo++, name: x.title, parent: x.parentId, mimeType: 'application/json', testo: x.textContent, modifiedTime: scritto(), altrui: true }); return { payload: {} };
} });
function driveFinto(art, conta) {
  return {
    per() { return this; }, idCartella: () => 'app',   // 23/12: un account solo; il cambio a metà lo prova varco_account.py

    collegato: true, lettura: true,
    async cerca(testo, mime, miei) { return files.filter(f => f.name.startsWith(testo) && !(miei && f.diAltri)).sort((a, b) => (a.modifiedTime < b.modifiedTime ? 1 : -1)).map(f => ({ id: f.id, name: f.name, mimeType: f.mimeType, modifiedTime: f.modifiedTime, parents: [f.parent] })); },
    idCartella: n => 'cart-' + n,
    async cercaCartelle(t) { return [{ id: 'cart-_cestino app x', name: '_cestino app (vecchio)' }, { id: 'cart-_cestino app', name: '_cestino app' }].filter(c => c.name.includes(t)); },
    async api(url, o) {   // 18/12: la PWA non sposta più i file di Claude (lo fa l'artefatto): ogni chiamata qui è un errore
      conta.api = (conta.api || 0) + 1;
      if (art) throw new Error('sola lettura');
      const f = files.find(x => 'files/' + x.id === url);
      if (scopeVero && f.altrui) { conta.rifiutati = (conta.rifiutati || 0) + 1; throw new Error('Drive 403: insufficientFilePermissions'); }
      vero(o.method === 'PATCH' && f.parent === o.query.removeParents, 'spostamento: ' + url);
      conta.spostati.push(f.name); f.parent = o.query.addParents; return { id: f.id };
    },
    async scaricaTesto(id) { scaricati++; const f = files.find(x => x.id === id); if (!f) throw new Error('404'); if (conta.dopoLettura) conta.dopoLettura(f); return f.testo; },
    async sottocartella(n) { if (art) throw new Error('sola lettura'); return 'cart-' + n; },
    async elencaTutti(parent) { return files.filter(f => f.parent === parent).map(f => ({ id: f.id, name: f.name })); },
    async elencaCompleti(parent) { return files.filter(f => f.parent === parent).map(f => ({ id: f.id, name: f.name, mimeType: f.mimeType, modifiedTime: f.modifiedTime })); },
    async carica(nome, parent, contenuto, mime, idEsistente) {
      if (art) throw new Error('In Claude Google Drive è in sola lettura');
      conta.scritture.push({ nome, nuovo: !idEsistente, byte: Buffer.byteLength(contenuto) });
      if (idEsistente) { const f = files.find(x => x.id === idEsistente); f.testo = contenuto; f.modifiedTime = scritto(); return f.id; }
      const id = 'f' + prossimo++; files.push({ id, name: nome, parent, mimeType: mime, testo: contenuto, modifiedTime: scritto() }); return id;
    },
    programma() { conta.programma++; },
  };
}
/** Un'app finta (PWA o artefatto) con il suo Stato, la sua memoria locale e i suoi timer (registrati, non eseguiti). */
function app(art, locali = []) {
  const stato = new Map(locali.map(r => [r.id, r])), ls = {}, conta = { scritture: [], programma: 0, timer: [], avvisi: [], create: [], spostati: [] };
  const sb = {
    console: { warn() {}, log: console.log }, TextEncoder, crypto: globalThis.crypto, Date, JSON, Math, Number, String, Array, Error, Object, Promise, isNaN,
    IN_ARTEFATTO: art, SCHEMA_DATI: 2, Privacy: { accLocale: () => (art ? '' : 'io@example.com') }, Drive: driveFinto(art, conta), Artefatto: artefattoFinto(conta), setInterval: () => 1, addEventListener() {}, document: { hidden: false, querySelectorAll: () => [] },
    setTimeout: (fn, ms) => { conta.timer.push(ms); return conta.timer.length; },
    localStorage: { getItem: k => (k in ls ? ls[k] : null), setItem: (k, v) => { ls[k] = String(v); } },
    avviso: m => conta.avvisi.push(m), caricaChunk: async () => {},
    ymd: d => d.toISOString().slice(0, 10), hm: d => d.toISOString().slice(11, 16),   // per DrivePwa.rigaPonte
    Stato: {
      rec: stato,
      unisci(est) { let n = 0; for (const e of est) { const m = stato.get(e.id); if (!m || (e.updatedAt || 0) > (m.updatedAt || 0)) { stato.set(e.id, JSON.parse(JSON.stringify(e))); n++; } } return n; },
      esporta: () => Array.from(stato.values()), scritto: async () => {}, inAttesa: () => false,   // 26/12: il disco vero lo prova ponte_scrittura.py
    },
  };
  vm.createContext(sb); vm.runInContext(codice, sb);
  return { P: sb.P, F: sb.F, R: sb.R, stato, conta, ls, sb, salva(r) { stato.set(r.id, r); } };
}
const rec = (id, updatedAt, extra = {}) => ({ id, type: 'evento', updatedAt, titolo: 'Evento ' + id, inizio: '2026-12-15T09:00', fine: '2026-12-15T10:00', ...extra });
const IN = [rec('e1', 1, { titolo: 'Lezione di fisiologia: potenziale d’azione' }), rec('e2', 2, { type: 'task', titolo: 'Ripasso microeconomia — supply and demand' }),
  rec('a1', 3, { type: 'appunto', testo: 'Il cuore ha quattro camere.' }), rec('l1', 4, { type: 'libro', titolo: 'Organic Chemistry', pdf: [] }),
  rec('x1', 5, { deleted: true })];
const ponte = () => files.filter(f => /^dati\.p\d+\.json$/.test(f.name));
const parte = n => JSON.parse(files.find(f => f.name === n).testo);
const MIN = 6e4;
const datiS = () => files.filter(f => /^dati\.[\w-]+\.p\d+\.json$/.test(f.name) && f.parent === 'cart-ponte');
const dati = pos => files.filter(f => f.name.startsWith('dati.' + pos + '.p')).sort((x, y) => (x.name < y.name ? -1 : 1)).map(f => JSON.parse(f.testo));

function nuovoDrive() { files = []; prossimo = 1; scaricati = 0; }

// ---------- A. scrittura nella PWA ----------
await t('A1 prima sync: «scritto»; formato 2 a doppio buffer (20/12, vi): i record in dati.a.p1.json, poi l\'indice dati.p1.json (pos, serie, parti, uniti, nessun record) per ultimo', async () => {
  nuovoDrive(); const p = app(false, IN);
  eq(await p.P.forse(1e12), 'scritto');
  const i0 = parte('dati.p1.json');
  eq([i0.formato, i0.schemaVersion, i0.pos, i0.parti, i0.records.length], ['imc-ponte-2', 2, 'a', 1, 0], 'indice');
  vero(/^[0-9a-f]{12}-/.test(i0.serie) && i0.salvatoIl === new Date(1e12).toISOString(), 'serie e data: ' + i0.serie + ' ' + i0.salvatoIl);
  eq(p.conta.scritture.map(w => w.nome), ['dati.a.p1.json', 'dati.p1.json'], 'prima i dati, l\'indice per ultimo');
  const x = dati('a')[0];
  eq([x.formato, x.serie, x.parte, x.parti, x.da, x.records.length], ['imc-ponte-2', i0.serie, 0, 1, 0, 5]);
  eq(x.records.find(r => r.id === 'x1').deleted, true, 'la lapide viaggia come lapide');
});
await t('A2 entro 10 minuti non riscrive: «attesa» e un solo nuovo tentativo programmato allo scadere', async () => {
  nuovoDrive(); const p = app(false, IN); await p.P.forse(1e12);
  p.salva(rec('e3', 9)); const n = p.conta.scritture.length;
  eq(await p.P.forse(1e12 + 4 * MIN), 'attesa'); eq(await p.P.forse(1e12 + 5 * MIN), 'attesa');
  eq(p.conta.scritture.length, n, 'nessuna scrittura'); eq(p.conta.timer, [6 * MIN], 'un timer, a 6 minuti dalla prima attesa (scadenza dei 10)');
});
await t('A3 dopo 10 minuti senza cambi: «uguale», nessuna scrittura; con un cambio: scrive nella posizione inattiva (b) e riscrive l\'indice sul posto', async () => {
  nuovoDrive(); const p = app(false, IN); await p.P.forse(1e12); const s1 = parte('dati.p1.json').serie, n = p.conta.scritture.length;
  eq(await p.P.forse(1e12 + 10 * MIN), 'uguale'); eq(p.conta.scritture.length, n);
  p.salva(rec('e1', 7, { titolo: 'Lezione spostata' }));
  eq(await p.P.forse(1e12 + 21 * MIN), 'scritto');
  const i0 = parte('dati.p1.json');
  vero(i0.serie !== s1 && i0.pos === 'b', 'serie nuova in b'); eq(ponte().length, 1, 'un solo indice');
  eq(p.conta.scritture.slice(n).map(w => [w.nome, w.nuovo]), [['dati.b.p1.json', true], ['dati.p1.json', false]]);
  eq(dati('a')[0].serie, s1, 'la posizione a resta intera');
});
await t('A5 I1 «Sincronizza ora» (subito): entro 10 minuti scrive se è cambiato qualcosa, altrimenti «uguale»; nessun timer', async () => {
  nuovoDrive(); const p = app(false, IN); await p.P.forse(1e12); const n = p.conta.scritture.length;
  eq(await p.P.forse(1e12 + MIN, true), 'uguale'); eq(p.conta.scritture.length, n);
  p.salva(rec('e5', 50, { titolo: 'Seminario di anatomia' }));
  eq(await p.P.forse(1e12 + 2 * MIN, true), 'scritto'); eq(p.conta.timer, [], 'nessun riprova programmato');
  vero(dati(parte('dati.p1.json').pos)[0].records.some(r => r.id === 'e5'), 'il nuovo record è nel ponte');
});
await t('A4 nell\'artefatto e senza Drive collegato non scrive mai («spento»)', async () => {
  nuovoDrive(); const a = app(true, IN); eq(await a.P.forse(1e12), 'spento');
  const p = app(false, IN); p.sb.Drive.collegato = false; eq(await p.P.forse(1e12), 'spento'); eq(ponte().length, 0);
});

// ---------- B. lettura nell'artefatto ----------
await t('B1 l\'artefatto legge e unisce: stessi id, stessi contenuti, copia nella Nuvola programmata', async () => {
  nuovoDrive(); const p = app(false, IN), a = app(true); await p.P.forse(1e12);
  const e = await a.P.aggiorna();
  eq([e.stato, e.cambiati, e.totale], ['letto', 5, 5]);
  eq([...a.stato.keys()].sort(), IN.map(r => r.id).sort()); eq(a.stato.get('e2'), IN[1]);
  eq(a.conta.programma, 1);
});
await t('B2 riapertura senza novità: «uguale» senza scaricare nulla; «Aggiorna dalla PWA» (forza) riscarica e dice 0 cambiati', async () => {
  nuovoDrive(); const p = app(false, IN), a = app(true); await p.P.forse(1e12); await a.P.aggiorna();
  const prima = scaricati;
  eq((await a.P.aggiorna()).stato, 'uguale'); eq(scaricati, prima, 'nessun download');
  const e = await a.P.aggiorna(true); eq([e.stato, e.cambiati], ['letto', 0]); eq(a.conta.programma, 1, 'niente copia senza cambi');
});
await t('B3 nessun dato della PWA: «assente»; parte con un altro formato: errore spiegato, Stato intatto', async () => {
  nuovoDrive(); const a = app(true, [rec('k', 1)]);
  eq((await a.P.aggiorna(true)).stato, 'assente');
  files.push({ id: 'z', name: 'dati.p1.json', parent: 'altro', testo: JSON.stringify({ formato: 'altro', records: [rec('k', 9)] }), modifiedTime: scritto() });
  let m = ''; try { await a.P.aggiorna(true); } catch (e) { m = e.message; }
  vero(/non è leggibile/.test(m), m); eq(a.stato.get('k').updatedAt, 1);
});
await t('B4 daPwa: all\'apertura nessun avviso se non arriva niente; al tocco l\'esito a parole', async () => {
  nuovoDrive(); const p = app(false, IN), a = app(true);
  await a.P.daPwa(false); eq(a.conta.avvisi, [], 'apertura senza dati: silenzio');
  await a.P.daPwa(true); vero(/Nessun dato della PWA/.test(a.conta.avvisi[0]), a.conta.avvisi[0]);
  await p.P.forse(1e12); await a.P.daPwa(false); vero(/^Dalla PWA \(salvati il .*\): 4 nuovi · 0 aggiornati · 0 già presenti\.$/.test(a.conta.avvisi[1]), a.conta.avvisi[1]);
  await a.P.daPwa(true); vero(/: 0 nuovi · 0 aggiornati · 5 già presenti\.$/.test(a.conta.avvisi[2]), a.conta.avvisi[2]);
});

// ---------- R. I3: i 4 numeri di ogni unione (Riepilogo.conta, chunk unione.js), contati prima di Stato.unisci ----------
await t('R1 Unisci: nuovi, aggiornati, già presenti, saltati perché modificati qui dopo; lapidi di cose mai viste non contano; id ripetuti contati una volta', async () => {
  const a = app(true, [rec('a', 5), rec('b', 5), rec('c', 9, { titolo: 'qui' }), rec('d', 5)]);
  const c = a.R.conta([rec('a', 5), rec('b', 7, { titolo: 'Ripasso di biochimica' }), rec('c', 6, { titolo: 'old notes' }), rec('n', 1), rec('n', 1), rec('z', 3, { deleted: true }), rec('d', 8, { titolo: 'Lecture moved to room 4' })]);
  eq(c, { nuovi: 1, aggiornati: 2, presenti: 1, saltati: 1 });
  eq(a.R.frase(c), '1 nuovo · 2 aggiornati · 1 già presenti · 1 saltato perché modificato qui dopo');
  eq(a.R.frase({ nuovi: 0, aggiornati: 0, presenti: 7, saltati: 0 }), '0 nuovi · 0 aggiornati · 7 già presenti');
});
await t('R2 Solo mancanti: rimette solo ciò che qui è eliminato; Ripristina: tutto ciò che è diverso è aggiornato, niente saltati', async () => {
  const a = app(true, [rec('a', 9, { titolo: 'qui' }), rec('b', 9, { deleted: true }), rec('c', 1)]);
  const est = [rec('a', 2), rec('b', 2, { titolo: 'Market failure' }), rec('c', 1)];
  eq(a.R.conta(est, 'mancanti'), { nuovi: 0, aggiornati: 1, presenti: 2, saltati: 0 });
  eq(a.R.conta(est, 'ripristina'), { nuovi: 0, aggiornati: 2, presenti: 1, saltati: 0 });
});
await t('R3 la stessa unione contata due volte: alla seconda 0 nuovi e 0 aggiornati (reimport)', async () => {
  const a = app(true, [rec('a', 1)]), est = [rec('a', 4, { titolo: 'Spostato' }), rec('b', 2)];
  eq(a.R.conta(est), { nuovi: 1, aggiornati: 1, presenti: 0, saltati: 0 }); a.sb.Stato.unisci(est);
  eq(a.R.conta(est), { nuovi: 0, aggiornati: 0, presenti: 2, saltati: 0 });
});
await t('R4 (21/12, trovato da C) ciò che Stato.unisci scarta non si conta: evento esistente con date non valide e evento nuovo senza date → né aggiornati né nuovi', async () => {
  const a = app(true, [rec('a', 1), rec('b', 1)]);
  const est = [rec('a', 5, { inizio: 'domani', titolo: 'Data scritta male' }), rec('n', 5, { inizio: undefined, fine: undefined }), rec('b', 5, { titolo: 'Seminar moved' })];
  eq(a.R.conta(est), { nuovi: 0, aggiornati: 1, presenti: 0, saltati: 0 });
  eq(est[0].inizio, 'domani', 'conta non modifica i record che riceve');
});

// ---------- C. tre giri andata e ritorno: 0 doppioni, lapidi rispettate, modifiche dell'artefatto più nuove non perse ----------
await t('C1 3 giri: nuovi, modifiche, eliminazioni nella PWA e modifiche nell\'artefatto → 0 doppioni, nessuna rinascita, vince il più recente', async () => {
  nuovoDrive(); const p = app(false, IN), a = app(true); let ora = 1e12;
  for (let g = 1; g <= 3; g++) {
    ora += 11 * MIN;
    p.salva(rec('n' + g, 100 * g, { titolo: g % 2 ? 'Nuovo evento ' + g : 'New event ' + g }));   // nuovo
    p.salva(rec('e1', 100 * g + 1, { titolo: 'e1 giro ' + g }));                                    // modificato
    p.salva(rec('n' + (g - 1 || 'x'), 100 * g + 2, { deleted: true }));                               // eliminato (lapide)
    a.salva(rec('a1', 100 * g + 50, { type: 'appunto', testo: 'scritto nell’artefatto al giro ' + g }));   // più nuovo nell'artefatto
    eq(await p.P.forse(ora), 'scritto', 'giro ' + g + ' scritto');
    const e = await a.P.aggiorna(); eq(e.stato, 'letto', 'giro ' + g + ' letto');
    const ids = parte('dati.p1.json').records.map(r => r.id);
    eq(ids.length, new Set(ids).size, 'giro ' + g + ': nessun id ripetuto nel ponte');
  }
  const pwa = [...p.stato.keys()].sort(), art = [...a.stato.keys()].sort();
  eq(art, pwa, 'stessi id nei due posti, nessuno in più');
  eq([a.stato.get('n1').deleted, a.stato.get('n2').deleted, !!a.stato.get('n3').deleted], [true, true, false], 'lapidi rimaste lapidi, l\'ultimo nuovo vivo');
  eq(a.stato.get('x1').deleted, true, 'lapide iniziale');
  eq(a.stato.get('e1').titolo, 'e1 giro 3');
  eq(a.stato.get('a1').testo, 'scritto nell’artefatto al giro 3', 'la modifica più nuova dell\'artefatto resta');
  eq(ponte().length, 1, 'sempre lo stesso file');
});
await t('C2 una lapide più vecchia di una modifica dell\'artefatto non la cancella; una lapide più nuova sì (niente rinascite)', async () => {
  nuovoDrive(); const p = app(false, [rec('q', 5, { deleted: true }), rec('r', 9, { deleted: true })]), a = app(true, [rec('q', 7, { titolo: 'vivo' }), rec('r', 3, { titolo: 'vivo' })]);
  await p.P.forse(1e12); await a.P.aggiorna();
  eq([!!a.stato.get('q').deleted, !!a.stato.get('r').deleted], [false, true]);
});

// ---------- D. parti oltre i 9 MB ----------
const grande = (i, kb) => rec('g' + i, 10 + i, { type: 'appunto', testo: (i % 2 ? 'Il ciclo di Krebs produce NADH e FADH2. ' : 'Elasticity measures responsiveness. ').repeat(Math.ceil(kb * 1024 / 38)) });
await t('D1 ~20 MB di record → 3 parti di dati ≤ 9 MB e l\'indice per ultimo; l\'artefatto le legge tutte, in ordine, senza doppioni', async () => {
  nuovoDrive(); const molti = Array.from({ length: 40 }, (_, i) => grande(i, 500)), p = app(false, molti), a = app(true);
  eq(await p.P.forse(1e12), 'scritto');
  eq(p.conta.scritture.map(w => w.nome), ['dati.a.p1.json', 'dati.a.p2.json', 'dati.a.p3.json', 'dati.p1.json']);
  vero(p.conta.scritture.every(w => w.byte <= 9e6), 'byte per parte: ' + p.conta.scritture.map(w => w.byte));
  const pp = dati('a');
  eq(pp.map(x => [x.parte, x.parti]), [[0, 3], [1, 3], [2, 3]]); eq(new Set(pp.map(x => x.serie)).size, 1, 'stessa serie');
  eq(pp.map(x => x.da), [0, pp[0].records.length, pp[0].records.length + pp[1].records.length]);
  const e = await a.P.aggiorna(); eq([e.cambiati, e.totale], [40, 40]);
  eq([...a.stato.keys()], molti.map(r => r.id), 'tutti, nell\'ordine');
});
await t('D2 una scrittura più piccola dopo una grande: 2 parti nella posizione b, indice aggiornato; la posizione a resta intera e non si legge', async () => {
  nuovoDrive(); const molti = Array.from({ length: 40 }, (_, i) => grande(i, 500)), p = app(false, molti), a = app(true);
  await p.P.forse(1e12); const s1 = parte('dati.p1.json').serie;
  for (let i = 0; i < 20; i++) p.salva(rec('g' + i, 1000, { deleted: true }));   // metà eliminati: le lapidi sono piccole
  eq(await p.P.forse(1e12 + 11 * MIN), 'scritto');
  eq([parte('dati.p1.json').pos, parte('dati.p1.json').parti], ['b', 2]); eq(dati('a').map(x => x.serie), [s1, s1, s1], 'la posizione a è ancora intera');
  const e = await a.P.aggiorna(); eq(e.totale, 40);
  eq([...a.stato.values()].filter(r => r.deleted).length, 20);
});
await t('D3 (20/12, vi, doppio buffer) la PWA si interrompe a metà (una parte dei dati o l\'indice non arriva): l\'indice punta ancora alla posizione intera e l\'artefatto la legge; due dispositivi nella stessa posizione inattiva: parti di serie diverse, letta l\'altra posizione intera (21/12), «sta aggiornando» solo se nessuna è intera, poi lettura buona', async () => {
  nuovoDrive(); const molti = Array.from({ length: 40 }, (_, i) => grande(i, 500)), p = app(false, molti);
  await p.P.forse(1e12); const s1 = parte('dati.p1.json').serie;
  for (const rompi of ['dati.b.p2.json', 'dati.p1.json']) {
    p.salva(rec('n-' + rompi, 2000 + rompi.length, { titolo: 'Nuovo ' + rompi }));
    const c = p.sb.Drive.carica; p.sb.Drive.carica = async (nome, ...r) => { if (nome === rompi) throw new Error('Failed to fetch'); return c(nome, ...r); };
    eq(await p.P.forse(1e12 + (rompi.length + 20) * MIN, true), 'errore', rompi + ': scrittura interrotta'); p.sb.Drive.carica = c;
    eq([parte('dati.p1.json').serie, parte('dati.p1.json').pos], [s1, 'a'], rompi + ': l\'indice punta ancora alla posizione intera');
    const b = app(true); const e = await b.P.aggiorna(); eq([e.stato, e.totale], ['letto', 40], rompi + ': l\'artefatto legge la posizione in vigore');
  }
  // due dispositivi: l'altro ha riscritto una parte della posizione in vigore con un'altra serie mentre l'artefatto legge
  const pa = files.find(f => f.name === 'dati.a.p2.json'), buona = pa.testo, x = JSON.parse(buona); x.serie = 'altro-dispositivo'; pa.testo = JSON.stringify(x);
  // 21/12 (proposta 5): prima «sta aggiornando» finché una PWA non cambiava dati; ora l'artefatto legge l'altra posizione se è intera
  // (qui b: la scrittura completa il cui indice non è arrivato, 40 + i 2 nuovi)
  const b = app(true); const e2 = await b.P.aggiorna();
  eq([e2.stato, e2.totale], ['letto', 42], 'serie diverse fra le parti in a: niente unito a metà, letta la posizione b intera');
  const pb = files.find(f => f.name === 'dati.b.p2.json'), buonaB = pb.testo, y = JSON.parse(buonaB); y.serie = 'terzo-dispositivo'; pb.testo = JSON.stringify(y);
  const b2 = app(true); let m = ''; try { await b2.P.aggiorna(); } catch (e) { m = e.message; }
  vero(/sta aggiornando/.test(m) && b2.stato.size === 0, 'anche b mescolata: detto, niente unito a metà (' + m + ')');
  pa.testo = buona; pb.testo = buonaB; eq((await b2.P.aggiorna()).totale, 40, 'alla lettura dopo è a posto');
});
await t('V1 (20/12, vi, compatibilità) una PWA non aggiornata scrive ancora il formato 1 (record dentro dati.pN.json): l\'artefatto nuovo lo legge, poi legge anche il formato 2', async () => {
  const T = 1e12;
  nuovoDrive(); const a = app(true), sr = 'aaaaaaaaaaaa-vecchia', recs = IN.slice(0, 4);
  files.push({ id: 'old1', name: 'dati.p1.json', parent: 'cart-ponte', mimeType: 'application/json', modifiedTime: scritto(), testo: JSON.stringify({ formato: 'imc-ponte-1', schemaVersion: 2, serie: sr, salvatoIl: new Date(T).toISOString(), parte: 0, parti: 2, da: 0, records: recs.slice(0, 2), uniti: [] }) });
  files.push({ id: 'old2', name: 'dati.p2.json', parent: 'cart-ponte', mimeType: 'application/json', modifiedTime: scritto(), testo: JSON.stringify({ formato: 'imc-ponte-1', schemaVersion: 2, serie: sr, salvatoIl: new Date(T).toISOString(), parte: 1, parti: 2, da: 2, records: recs.slice(2) }) });
  let e = await a.P.aggiorna(); eq([e.stato, e.totale], ['letto', 4], 'formato 1 letto');
  files.splice(0); const p = app(false, IN); await p.P.forse(T + MIN);
  e = await a.P.aggiorna(); eq([e.stato, e.totale], ['letto', 5], 'formato 2 letto');
});
await t('V2 (20/12, vi, doppio buffer) dopo 5 scritture i file nella cartella del ponte sono gli stessi: due posizioni riscritte sul posto più l\'indice, nessun file nuovo e niente cestino', async () => {
  nuovoDrive(); const p = app(false, IN); const conta = [];
  for (let g = 0; g < 5; g++) { p.salva(rec('v' + g, 100 + g)); await p.P.forse(1e12 + g * 11 * MIN, true); conta.push(files.filter(f => f.parent === 'cart-ponte').length); }
  eq(conta, [2, 3, 3, 3, 3], 'file nel ponte dopo ogni scrittura');
  eq(files.filter(f => f.parent !== 'cart-ponte').length, 0, 'niente nel cestino'); eq(parte('dati.p1.json').pos, 'a', 'quinta scrittura di nuovo in a');
});
// ---------- C. parte 3: artefatto → PWA ----------
const claudeF = () => files.filter(f => /^claude\./.test(f.name));
const T0 = 1e12, dopo = m => T0 + m * MIN;
/** PWA con IN che scrive il ponte a T0; artefatto che lo legge. */
async function coppia() { nuovoDrive(); const p = app(false, IN), a = app(true); await p.P.forse(T0); await a.P.aggiorna(); return { p, a }; }
await t('C1 l\'artefatto manda solo ciò che è cambiato in Claude (1 modificato, 1 nuovo, 1 lapide), nella cartella del ponte, prima parte per ultima', async () => {
  const { a } = await coppia();
  a.salva(rec('e1', dopo(3), { titolo: 'Lezione di fisiologia spostata alle 10' })); a.salva(rec('n1', dopo(4), { type: 'appunto', testo: 'Supply and demand: equilibrium price.' }));
  a.salva({ ...IN[3], deleted: true, updatedAt: dopo(5) });
  eq(await a.P.versoPwa(dopo(6)), 3);
  eq(claudeF().map(f => f.parent), ['cart-ponte']); vero(/^claude\.[\w-]+\.p1\.json$/.test(claudeF()[0].name), claudeF()[0].name);
  const x = JSON.parse(claudeF()[0].testo);
  eq([x.formato, x.parte, x.parti, x.records.map(r => r.id).sort()], ['imc-ponte-claude-1', 0, 1, ['e1', 'l1', 'n1']]);
  eq(await a.P.versoPwa(dopo(7)), 0, 'niente di nuovo: nessun file'); eq(claudeF().length, 1);
});
await t('C21 25/12: ciò che si scrive in Claude mentre il file parte va al giro dopo (il record è lo stesso oggetto che la schermata cambia)', async () => {
  const { a } = await coppia(), n = rec('n1', dopo(3), { type: 'appunto', testo: 'prima parte' }), vera = JSON.stringify; a.salva(n); let una = 0;
  JSON.stringify = function (...x) { const r = vera.apply(this, x); if (x[0]?.formato === 'imc-ponte-claude-1' && !una++) { n.testo = 'prima parte e il resto'; n.updatedAt = dopo(4); } return r; };
  try { eq(await a.P.versoPwa(dopo(5)), 1); } finally { JSON.stringify = vera; }
  eq(una > 0, true, 'il caso è avvenuto'); eq(await a.P.versoPwa(dopo(6)), 1, 'la versione nuova parte'); vero(claudeF().some(f => f.testo.includes('e il resto')), 'ed è quella giusta');
});
await t('C2 la PWA unisce alla sync e lo dice coi 4 numeri; l\'artefatto, letta la lista `uniti`, sposta i file in «_cestino app»; un secondo giro non trova nulla', async () => {
  const { p, a } = await coppia();
  a.salva(rec('e1', dopo(3), { titolo: 'Lezione di fisiologia spostata alle 10' })); a.salva(rec('n1', dopo(4), { type: 'appunto', testo: 'Il nefrone filtra il plasma.' }));
  await a.P.versoPwa(dopo(6));
  await p.P.forse(dopo(12));
  eq(p.stato.get('e1').titolo, 'Lezione di fisiologia spostata alle 10'); eq(p.stato.get('n1').testo, 'Il nefrone filtra il plasma.');
  vero(p.conta.avvisi.some(m => /^Da Claude .*1 nuovo · 1 aggiornato · 0 già presenti/.test(m)), p.conta.avvisi.join(' | '));
  eq(claudeF().map(f => f.parent), ['cart-ponte'], 'la PWA non tocca i file del connettore'); eq(p.conta.api, undefined, 'nessuna chiamata di spostamento dalla PWA');
  eq(parte('dati.p1.json').uniti, [JSON.parse(claudeF()[0].testo).serie], 'la prima parte del ponte dice la serie unita');
  await a.P.aggiorna(); await a.P.pulisci();
  eq(claudeF().map(f => f.parent), ['cart-_cestino app'], 'spostato, non eliminato');
  const n = p.conta.avvisi.length; await p.P.forse(dopo(30)); eq(p.conta.avvisi.length, n, 'secondo giro muto');
});
await t('C3 tre giri andata e ritorno: 0 doppioni, e ciò che torna dalla PWA non viene rimandato', async () => {
  const { p, a } = await coppia();
  for (let g = 1; g <= 3; g++) {
    a.salva(rec('c' + g, dopo(20 * g), { type: 'appunto', testo: 'Giro ' + g + ': the action potential.' }));
    eq(await a.P.versoPwa(dopo(20 * g + 1)), 1, 'giro ' + g + ': solo il nuovo');
    await p.P.forse(dopo(20 * g + 5));           // unisce quello di Claude e riscrive il ponte con tutto
    await a.P.aggiorna();                       // l'artefatto rilegge: niente da rimandare
    eq(await a.P.versoPwa(dopo(20 * g + 8)), 0, 'giro ' + g + ': nulla torna indietro');
  }
  eq(p.stato.size, IN.length + 3); eq(a.stato.size, IN.length + 3);
  eq([...p.stato.keys()].sort(), [...a.stato.keys()].sort(), 'stessi id nei due posti');
});
await t('C4 nella PWA un record modificato dopo Claude resta quello della PWA («saltato»); una serie a metà resta dov\'è', async () => {
  const { p, a } = await coppia();
  a.salva(rec('e2', dopo(3), { type: 'task', titolo: 'Ripasso in Claude' })); await a.P.versoPwa(dopo(4));
  p.salva(rec('e2', dopo(5), { type: 'task', titolo: 'Ripasso nella PWA, più recente' }));
  await p.P.forse(dopo(15));
  eq(p.stato.get('e2').titolo, 'Ripasso nella PWA, più recente');
  vero(p.conta.avvisi.some(m => /^Da Claude .*0 nuovi · 0 aggiornati · 0 già presenti · 1 saltato perché modificato qui dopo/.test(m)), 'il saltato si dice: ' + p.conta.avvisi.join(' | '));
  files.push({ id: 'z9', name: 'claude.zzz-1.p2.json', parent: 'cart-ponte', testo: '{}', modifiedTime: scritto() });
  await p.P.forse(dopo(40)); eq(files.find(f => f.id === 'z9').parent, 'cart-ponte', 'senza la prima parte non si tocca');
});
await t('C5 una lezione fatta in Claude arriva nella PWA intera (schermate e risposte), leggibile senza AI (L7)', async () => {
  const { p, a } = await coppia();
  const lz = { id: 'lz-abc', type: 'lezione', v: 1, updatedAt: dopo(2), fileId: 'f-bio', pagine: [12, 13], titolo: 'Ciclo cellulare', livello: 'media', pos: 1,
    schermate: [{ concetto: 'Fase S', pagine: [12], testo: 'Nella fase S il DNA si replica.', livello: 'media', domande: [{ q: 'Cosa succede nella fase S?', giusta: 'Il DNA si replica', esiti: [1] }] },
      { concetto: 'Mitosis', pagine: [13], testo: 'During mitosis chromosomes separate.', livello: 'media', domande: [] }] };
  a.salva(lz); eq(await a.P.versoPwa(dopo(3)), 1); await p.P.forse(dopo(10));
  eq(p.stato.get('lz-abc'), lz);
});
await t('C7 ~20 MB cambiati in Claude → file ≤ 1 MB (17/12: il connettore vero rifiuta input grandi; la prima parte per ultima); la PWA li unisce tutti, in ordine', async () => {
  const { p, a } = await coppia(); const molti = Array.from({ length: 40 }, (_, i) => ({ ...grande(i, 500), updatedAt: dopo(2) }));
  molti.forEach(r => a.salva(r)); eq(await a.P.versoPwa(dopo(3)), 40);
  const nomi = a.conta.create.map(x => x.replace(/^claude\.[\w-]+\./, '')), n = nomi.length;
  vero(n >= 20, 'parti: ' + n); eq(nomi, [...Array.from({ length: n - 1 }, (_, i) => 'p' + (i + 2) + '.json'), 'p1.json']);
  vero(claudeF().every(f => Buffer.byteLength(f.testo) <= 1 << 20), 'byte per parte');
  await p.P.forse(dopo(10)); eq(molti.every(r => p.stato.get(r.id) && p.stato.get(r.id).testo === r.testo), true);
  eq(p.conta.avvisi.filter(m => /^Da Claude/.test(m)).length, 1, 'una serie in ' + n + ' parti: un avviso');
  await a.P.aggiorna(); await a.P.pulisci(); eq(claudeF().filter(f => f.parent === 'cart-ponte').length, 0);
});
await t('C6 artefatto senza dati della PWA su Drive: niente scritto, errore spiegato; connettore che rifiuta: errore, l\'invio si ripete dopo', async () => {
  nuovoDrive(); const a = app(true); a.salva(rec('k1', dopo(1)));
  let m = ''; try { await a.P.versoPwa(dopo(2)); } catch (e) { m = e.message; } vero(/collega Drive/.test(m), m); eq(files.length, 0);
  const c = await coppia(); c.a.salva(rec('k2', dopo(3))); creaRifiuta = true;
  m = ''; try { await c.a.P.versoPwa(dopo(4)); } catch (e) { m = e.message; } creaRifiuta = false; vero(/non concesso/.test(m), m);
  eq(await c.a.P.versoPwa(dopo(5)), 1, 'al giro dopo lo manda');
});

await t('C8 ciò che è nato in Claude prima di una scrittura più nuova della PWA arriva lo stesso (piano e quiz, IT+EN), senza rimandare ciò che la PWA ha già', async () => {
  const { p, a } = await coppia();
  const piano = rec('pk-ai-bio', dopo(3), { type: 'pacchetto', titolo: 'Piano di biologia: il ciclo cellulare' }), dom = rec('dom-eco', dopo(4), { type: 'domanda', testo: 'What shifts the supply curve?' });
  a.salva(piano); a.salva(dom); creaRifiuta = true;   // capacità create_file assente: l'invio fallisce
  try { await a.P.versoPwa(dopo(5)); } catch (_) { /* atteso */ } creaRifiuta = false;
  p.salva(rec('e2', dopo(10), { type: 'task', titolo: 'Ripasso microeconomia, spostato' })); await p.P.forse(dopo(20), true);   // la PWA riscrive il ponte più nuovo
  await a.P.aggiorna();
  eq(await a.P.versoPwa(dopo(25)), 2, 'piano e domanda partono, e2 (già della PWA) no');
  await p.P.forse(dopo(30), true);
  eq([p.stato.get('pk-ai-bio')?.titolo, p.stato.get('dom-eco')?.testo], [piano.titolo, dom.testo]);
});
await t('C9 la PWA non può spostare i file di Claude (Drive drive.file): unisce tutte le serie, non si ferma alla prima, e non le riprende ai giri dopo', async () => {
  const { p, a } = await coppia(); scopeVero = true;
  try {
    a.salva(rec('pk-ai-fis', dopo(3), { type: 'pacchetto', titolo: 'Piano di fisica: termodinamica' })); await a.P.versoPwa(dopo(4));
    a.salva(rec('dom-chem', dopo(6), { type: 'domanda', testo: 'Which bond is the strongest?' })); await a.P.versoPwa(dopo(7));
    await p.P.forse(dopo(12), true);
    eq([!!p.stato.get('pk-ai-fis'), !!p.stato.get('dom-chem')], [true, true], 'entrambe le serie unite');
    const n = p.conta.avvisi.length, r = p.conta.rifiutati, s0 = scaricati; await p.P.forse(dopo(40), true);
    eq([p.conta.avvisi.length, p.conta.rifiutati, scaricati - s0 > 1], [n, r, false], 'secondo giro: niente avvisi, niente spostamenti, solo il ponte');
  } finally { scopeVero = false; }
});

await t('S1 (21/12, trasferimento sicuro) una riga sola per ponte e file: stesso testo nelle due app, «ricevuti» e «mandati» con quanti e quando; data se non è oggi; i guasti restano prima', async () => {
  nuovoDrive(); const p = app(false, IN), a = app(true);
  eq(p.sb.D.rigaPonte(), 'Ancora nessuno scambio con l’artefatto.'); eq(a.P.esito(), 'Ancora nessuno scambio con la PWA.');
  eq(await p.P.forse(1e12), 'scritto');
  vero(/^Ultimo scambio con l’artefatto: mandati 5 il \d+\/\d+ alle \d\d:\d\d\.$/.test(p.sb.D.rigaPonte()), 'PWA dopo la scrittura (2001: con la data): ' + p.sb.D.rigaPonte());
  // una PWA collegata da prima della riga unica: l'invio è in imc-ponte, la riga lo dice al primo giro senza cambi
  delete p.ls['imc-scambio']; eq(await p.P.forse(1e12 + 7e5), 'uguale');
  vero(/^Ultimo scambio con l’artefatto: mandati 5 il /.test(p.sb.D.rigaPonte()), 'PWA già collegata, nessun cambio: ' + p.sb.D.rigaPonte());
  await a.P.aggiorna(true);
  vero(/^Ultimo scambio con la PWA: ricevuti 5 alle \d\d:\d\d\.$/.test(a.P.esito()), 'artefatto dopo la lettura (oggi: senza data): ' + a.P.esito());
  p.sb.S.segna('r', 3); vero(/^Ultimo scambio con l’artefatto: ricevuti 3 alle \d\d:\d\d, mandati 5 il /.test(p.sb.D.rigaPonte()), 'file «Prendi da Claude»: stessa riga ' + p.sb.D.rigaPonte());
  p.ls['imc-ponte'] = JSON.stringify({ m: 'Dati per Claude non scritti: un altro dispositivo li sta scrivendo insieme a questo.' });
  vero(/^Dati per Claude non scritti/.test(p.sb.D.rigaPonte()), 'il guasto di A resta prima della riga: ' + p.sb.D.rigaPonte());
});

await t('C10 invio fallito senza tocco: l\'esito resta scritto («non riuscito») e si dice una volta sola; dopo un invio riuscito l\'esito torna buono', async () => {
  const { a } = await coppia(); const pausa = () => new Promise(r => setTimeout(r, 0));
  // trasferimento sicuro (21/12): la riga unica; dopo la lettura dei dati della PWA «ricevuti», niente ancora «mandati»
  vero(/^Ultimo scambio con la PWA: ricevuti \d+ alle \d\d:\d\d\.$/.test(a.P.esito()), a.P.esito());
  // 17/12: orari nel passato: versoPwa() prende i record con updatedAt ≤ Date.now(); con «+1» nello stesso millisecondo non partiva niente (CI rossa)
  a.salva(rec('pk-ai-chim', Date.now() - 5, { type: 'pacchetto', titolo: 'Piano di chimica: legami' })); creaRifiuta = true;
  await a.P.daPwa(false); await pausa(); await a.P.daPwa(false); await pausa(); creaRifiuta = false;
  const detti = a.conta.avvisi.filter(m => /^Invio alla PWA non riuscito: .*non concesso/.test(m));
  eq(detti.length, 1, 'detto una volta: ' + a.conta.avvisi.join(' | '));
  vero(/^Ultimo invio alla PWA non riuscito: .*non concesso/.test(a.P.esito()), a.P.esito());
  a.salva(rec('dom-chem2', Date.now() - 1, { type: 'domanda', testo: 'Which bond is ionic?' })); await a.P.daPwa(true); await pausa();
  vero(/^Ultimo scambio con la PWA: ricevuti \d+ alle \d\d:\d\d, mandati [1-9]\d* alle \d\d:\d\d\.$/.test(a.P.esito()), a.P.esito());
  vero(claudeF().some(f => JSON.parse(f.testo).records.some(r => r.id === 'pk-ai-chim')), 'il piano rimasto indietro parte al primo invio riuscito');
});

await t('C11 il connettore rifiuta un input troppo grande (iPad 17/12): Claude divide in parti più piccole finché passano, la PWA unisce tutto (IT+EN), e la misura buona resta per il giro dopo', async () => {
  const { p, a } = await coppia(); limiteInput = 40000;
  try {
    const lungo = (i, en, q = 3) => rec('big-' + i, dopo(q), { type: 'domanda', testo: (en ? 'Which statement about the membrane potential is correct? ' : 'Quale affermazione sul potenziale di membrana è corretta? ').repeat(12) + i });
    for (let i = 0; i < 160; i++) a.salva(lungo(i, i % 2));
    eq(await a.P.versoPwa(dopo(4)), 160, 'tutti mandati');
    vero(a.conta.troppo > 0, 'il primo tentativo era troppo grande');
    const c = claudeF().filter(f => f.parent === 'cart-ponte');
    vero(c.every(f => Buffer.byteLength(f.testo) < 40000) && c.length > 4, 'parti piccole: ' + c.length);
    await p.P.forse(dopo(12), true);
    eq(Array.from({ length: 160 }, (_, i) => !!p.stato.get('big-' + i)).every(Boolean), true, 'la PWA ha tutto');
    const r0 = a.conta.troppo; for (let i = 0; i < 80; i++) a.salva(lungo('b' + i, i % 2, 15));
    eq(await a.P.versoPwa(dopo(20)), 80); eq(a.conta.troppo, r0, 'secondo invio: nessun rifiuto, parte già dalla misura buona');
    limiteInput = 100; a.salva(lungo('x', 0, 25)); let m = ''; try { await a.P.versoPwa(dopo(30)); } catch (e) { m = e.message; }
    vero(/too large/.test(m), 'sotto il minimo l\'errore resta detto: ' + m);
  } finally { limiteInput = 0; }
});

await t('C13 più invii di Claude non ancora uniti (24 nella prova dell\'iPad del 18/12): la PWA li unisce in una volta con UN avviso, e un record cambiato in due invii conta una volta col più nuovo (IT+EN, più materie)', async () => {
  const { p, a } = await coppia();
  const giri = [[rec('pk-ai-bio2', dopo(2), { type: 'pacchetto', titolo: 'Piano di biologia: la cellula' })],
    [rec('dom-eco2', dopo(4), { type: 'domanda', testo: 'What shifts the demand curve?' }), rec('e1', dopo(4), { titolo: 'Fisiologia: prima versione' })],
    [rec('lz-chim', dopo(6), { type: 'lezione', titolo: 'Legami chimici', schermate: [] }), rec('e1', dopo(6), { titolo: 'Fisiologia: versione finale' })]];
  for (const [g, rs] of giri.entries()) { rs.forEach(r => a.salva(r)); await a.P.versoPwa(dopo(2 * g + 3)); }
  eq(new Set(claudeF().map(f => f.name.split('.')[1])).size, 3, 'tre serie');
  const s0 = scaricati; await Promise.all([p.P.forse(dopo(12), true), p.P.forse(dopo(12), true)]);   // due sync vicine: una sola unione
  eq(scaricati - s0, 5, 'ogni serie scaricata una volta sola (più l\'indice del ponte, letto prima e dopo le parti: doppio buffer 20/12, due scrittori 21/12)');
  const da = p.conta.avvisi.filter(m => /^Da Claude/.test(m));
  eq(da.length, 1, 'un avviso: ' + da.join(' | '));
  vero(/^Da Claude \(3 invii, dal .+ al .+\): 3 nuovi · 1 aggiornato · 0 già presenti\.$/.test(da[0]), da[0]);
  eq([p.stato.get('e1').titolo, !!p.stato.get('pk-ai-bio2'), !!p.stato.get('dom-eco2'), p.stato.get('lz-chim').type], ['Fisiologia: versione finale', true, true, 'lezione']);
  eq(parte('dati.p1.json').uniti.length, 3, 'le tre serie nella lista per l\'artefatto');
  await p.P.forse(dopo(30), true); eq(p.conta.avvisi.filter(m => /^Da Claude/.test(m)).length, 1, 'secondo giro muto');
});
await t('C13b (22/12) lo stesso ripasso di partenza, due artefatti, due invii: la PWA unisce i ripassi degli invii, non tiene solo il più nuovo', async () => {
  const { p, a } = await coppia(), base = [['2026-11-01', 3], ['2026-11-04', 3]];
  const mem = (t, g, v, n) => rec('mem-pag-x', t, { type: 'memoria', er: 'pag:x', titolo: undefined, inizio: undefined, fine: undefined, d: 5, s: 10, due: '2026-12-20', ultimo: g, n, lapsi: 0, log: base.concat([[g, v]]) });
  a.salva(mem(dopo(2), '2026-11-10', 1, 3)); await a.P.versoPwa(dopo(3));
  a.salva(mem(dopo(4), '2026-11-12', 3, 3)); await a.P.versoPwa(dopo(5));
  await p.P.forse(dopo(12), true); const m = p.stato.get('mem-pag-x');
  eq([m.n, m.lapsi, m.log.map(x => x[0])], [4, 1, ['2026-11-01', '2026-11-04', '2026-11-10', '2026-11-12']]);
});
await t('C14 pulizia dall\'artefatto: sposta solo le serie unite (mai una arrivata dopo), senza permesso non sposta nulla e non riprova a vuoto; la PWA dimentica le serie spostate', async () => {
  const { p, a } = await coppia();
  a.salva(rec('pk-ai-fis2', dopo(2), { type: 'pacchetto', titolo: 'Piano di fisica: ottica' })); await a.P.versoPwa(dopo(3));
  await p.P.forse(dopo(12), true);                                          // unisce la prima serie e la scrive in `uniti`
  a.salva(rec('dom-psi', dopo(14), { type: 'domanda', testo: 'Quale area è coinvolta nella memoria a breve termine?' })); await a.P.versoPwa(dopo(15));
  const [s1, s2] = [...new Set(claudeF().map(f => f.name.split('.')[1]))].sort();
  spostaRifiuta = true;
  try {
    await a.P.aggiorna(true); await a.P.pulisci(); const u = a.conta.update;
    eq(claudeF().map(f => f.parent), ['cart-ponte', 'cart-ponte'], 'senza permesso nessuno spostamento');
    await a.P.pulisci(); eq(a.conta.update, u, 'non riprova nella stessa sessione');
  } finally { spostaRifiuta = false; }
  const b = app(true); b.ls['imc-ponte-v'] = a.ls['imc-ponte-v'];          // riapertura dell'artefatto (sessione nuova, stessa memoria)
  await b.P.aggiorna(true); await b.P.pulisci();
  eq(claudeF().filter(f => f.parent === 'cart-ponte').map(f => f.name.split('.')[1]), [s2], 'resta solo la serie non ancora unita');
  eq(claudeF().find(f => f.name.includes(s1)).parent, 'cart-_cestino app', 'nella cartella giusta, non in un omonimo');
  await p.P.forse(dopo(30), true);
  eq(JSON.parse(p.ls['imc-ponte-c']).s, [s2], 'la PWA ricorda solo ciò che è ancora nella cartella'); vero(!!p.stato.get('dom-psi'), 'e unisce la seconda');
});

await t('C15 (20/12, iPad con ~17 MB) errori di trasporto non definitivi («no reply from shell», «request failed», timeout): si dimezza e si riprova come per «too large»; la PWA riceve tutto (IT+EN)', async () => {
  for (const m of ['Drive ha rifiutato la richiesta: no reply from shell', 'Drive ha rifiutato la richiesta: request failed', 'The operation timed out', 'Claude non ha risposto: riprovo tra 10 minuti']) {
    const { p, a } = await coppia(); limiteInput = 40000; msgGrande = m;
    try {
      for (let i = 0; i < 60; i++) a.salva(rec('t-' + i, dopo(3), { type: 'domanda', testo: (i % 2 ? 'Which ion enters the cell during depolarisation? ' : 'Quale ione entra nella cellula durante la depolarizzazione? ').repeat(20) + i }));
      eq(await a.P.versoPwa(dopo(4)), 60, m + ': tutti mandati');
      vero(a.conta.troppo > 0, m + ': il primo tentativo era rifiutato');
      await p.P.forse(dopo(12), true);
      vero(Array.from({ length: 60 }, (_, i) => !!p.stato.get('t-' + i)).every(Boolean), m + ': la PWA ha tutto');
    } finally { limiteInput = 0; msgGrande = ''; }
  }
});
await t('C16 errore di permesso: definitivo, nessun nuovo tentativo; guasto di trasporto che non passa mai: si ferma dopo un tetto di tentativi e lo dice', async () => {
  const { a } = await coppia();
  a.salva(rec('q1', dopo(3), { type: 'appunto', testo: 'Il potenziale di riposo è circa −70 mV.' }));
  sempreGuasto = 'Accesso a Google Drive non concesso a questa pagina'; let m = '';
  try { await a.P.versoPwa(dopo(4)); } catch (e) { m = e.message; } finally { sempreGuasto = ''; }
  vero(/non concesso/.test(m) && a.conta.guasti === 1, 'permesso: un solo tentativo (' + a.conta.guasti + ') — ' + m);
  a.conta.guasti = 0; sempreGuasto = 'Drive ha rifiutato la richiesta: request failed'; m = '';
  try { await a.P.versoPwa(dopo(5)); } catch (e) { m = e.message; } finally { sempreGuasto = ''; }
  vero(/request failed/.test(m) && a.conta.guasti > 1 && a.conta.guasti <= 10, 'trasporto: si riprova ma con un tetto (' + a.conta.guasti + ') — ' + m);
});
await t('C17 (20/12, ponte iii) nella PWA un guasto dell\'unione delle serie di Claude non resta in console: riga del ponte e un avviso per sessione; un\'unione riuscita lo toglie', async () => {
  const { p, a } = await coppia();
  a.salva(rec('m1', dopo(3), { type: 'appunto', testo: 'Mitosis: prophase, metaphase, anaphase, telophase.' })); await a.P.versoPwa(dopo(4));
  const el = p.sb.Drive.elencaTutti; p.sb.Drive.elencaTutti = async () => { throw new Error('Drive 500: Backend Error'); };
  await p.P.forse(dopo(12), true); await p.P.forse(dopo(14), true);
  vero(/Backend Error/.test(p.sb.D.rigaPonte()), 'riga del ponte: ' + p.sb.D.rigaPonte());
  eq(p.conta.avvisi.filter(m => /Dati da Claude non uniti/.test(m)).length, 1, 'un avviso per sessione');
  vero(!p.stato.get('m1'), 'non unito');
  p.sb.Drive.elencaTutti = el; await p.P.forse(dopo(16), true);
  vero(p.stato.get('m1') && !/non uniti/.test(p.sb.D.rigaPonte()), 'dopo un\'unione riuscita: unito e riga di nuovo normale (' + p.sb.D.rigaPonte() + ')');
});
await t('C18 (20/12, caso dei piani dell\'iPad) 3 piani vecchi nella PWA; in Claude le 3 lapidi e 2 piani nuovi, anche arrivati dopo l\'ultimo invio con una data più vecchia: partono in serie complete e dopo l\'unione della PWA i nuovi ci sono e i vecchi sono morti; niente reinvii a vuoto', async () => {
  const piano = (id, u, x = {}) => ({ id, type: 'pacchetto', updatedAt: u, contenuto: { formato: 'pacchetto-studio', id: id.slice(3), tipo: 'piano', origine: 'ai_neuro', titolo: '🧠 ' + id }, ...x });
  nuovoDrive(); const vecchi = ['pk-ai-v0', 'pk-ai-v1', 'pk-ai-v2'].map(id => piano(id, 2));
  const p = app(false, IN.concat(vecchi.map(r => JSON.parse(JSON.stringify(r))))), a = app(true); await p.P.forse(T0); await a.P.aggiorna();
  eq(['pk-ai-v0', 'pk-ai-v1', 'pk-ai-v2'].map(id => !!a.stato.get(id)), [true, true, true], 'l\'artefatto ha i piani vecchi della PWA');
  a.salva(rec('n1', dopo(5), { type: 'appunto', testo: 'Primo invio.' })); eq(await a.P.versoPwa(dopo(6)), 1);
  // eliminati e creati in Claude su un altro dispositivo PRIMA dell'invio qui sopra, arrivati ora dalla nuvola
  a.sb.Stato.unisci([...vecchi.map(r => ({ ...r, deleted: true, updatedAt: dopo(3) })), piano('pk-ai-n0', dopo(4)), piano('pk-ai-n1', dopo(4))]);
  eq(await a.P.versoPwa(dopo(8)), 5, '3 lapidi e 2 piani nuovi mandati');
  await p.P.forse(dopo(12), true);
  eq(['pk-ai-v0', 'pk-ai-v1', 'pk-ai-v2'].map(id => !!p.stato.get(id).deleted), [true, true, true], 'nella PWA i vecchi sono morti');
  eq(['pk-ai-n0', 'pk-ai-n1'].map(id => !!p.stato.get(id) && !p.stato.get(id).deleted), [true, true], 'nella PWA i nuovi ci sono');
  vero(p.conta.avvisi.some(m => /^Da Claude .*3 nuovi · 3 aggiornati/.test(m)), p.conta.avvisi.join(' | '));
  eq(await a.P.versoPwa(dopo(14)), 0, 'già mandati: non si rimandano');
});
await t('C19 (20/12, ponte v-b) PWA con il solo permesso drive.file (consenso granulare): non vede i file di Claude; la riga del ponte lo dice e chiede la lettura; concessa, unisce', async () => {
  const { p, a } = await coppia();
  a.salva(rec('pk-ai-g0', dopo(3), { type: 'pacchetto', contenuto: { id: 'ai-g0', origine: 'ai_neuro', titolo: 'Genetics plan' } })); await a.P.versoPwa(dopo(4));
  p.sb.Drive.lettura = false; await p.P.forse(dopo(12), true);
  vero(/concedi la lettura di Drive/.test(p.sb.D.rigaPonte()) && !p.stato.get('pk-ai-g0'), 'senza lettura: detto e non unito (' + p.sb.D.rigaPonte() + ')');
  p.sb.Drive.lettura = true; await p.P.forse(dopo(14), true);
  vero(p.stato.get('pk-ai-g0') && !/non uniti/.test(p.sb.D.rigaPonte()), 'con la lettura: unito');
});
await t('C20 (20/12, ponte v-a) una serie di Claude con la prima parte ma una parte illeggibile non si salta in silenzio: le altre si uniscono e la riga del ponte dice quanti invii trovati, uniti e illeggibili, con il motivo', async () => {
  const { p, a } = await coppia();
  a.salva(rec('ok1', dopo(3), { type: 'appunto', testo: 'Serie buona: la glicolisi produce 2 ATP netti.' })); await a.P.versoPwa(dopo(4));
  a.salva(rec('ko1', dopo(5), { type: 'appunto', testo: 'Serie rovinata.' })); await a.P.versoPwa(dopo(6));
  const rotta = claudeF().filter(f => f.parent === 'cart-ponte').sort((x, y) => (x.name < y.name ? 1 : -1))[0];
  rotta.testo = '{ rovinato';   // la prima parte della seconda serie non è JSON
  await p.P.forse(dopo(12), true);
  vero(p.stato.get('ok1') && !p.stato.get('ko1'), 'la serie buona unita, la rovinata no');
  const r = p.sb.D.rigaPonte();
  vero(/2 invii trovati, 1 uniti, 1 illeggibili \(/.test(r), 'riga: ' + r);
});
// ---------- 22/12, caccia ai difetti: ricevuta (C-14) e unione che riparte (C-13) ----------
const ORA = 36e5;
async function giro14(guasta) {
  nuovoDrive(); const p = app(false, IN), a = app(true); await p.P.forse(1e12); await a.P.aggiorna(true); a.salva(rec('c1', 1e12 + 5, { titolo: 'fatto in Claude' })); eq(await a.P.versoPwa(1e12 + 10), 1, 'primo invio');
  guasta(); await p.P.daClaude().catch(() => 0); p.salva(rec('altro', 1e12 + 20)); return [p, a];
}
await t('C-14 file di Claude tolto da Drive prima che la PWA lo legga: il record si rimanda e arriva', async () => {
  const [p, a] = await giro14(() => { files = files.filter(f => !/^claude\./.test(f.name)); });
  await p.P.forse(1e12 + ORA, true); await a.P.aggiorna(true); eq(await a.P.versoPwa(1e12 + ORA + 5), 1, 'rimandato'); await p.P.daClaude(); eq(p.stato.get('c1')?.titolo, 'fatto in Claude');
  await p.P.forse(1e12 + 2 * ORA, true); await a.P.aggiorna(true); eq(await a.P.versoPwa(1e12 + 2 * ORA + 5), 0, 'arrivato: non si rimanda');
});
await t('C-14 file di Claude rovinato: si rimanda; un invio appena fatto no (la PWA può non averlo ancora letto)', async () => {
  const [p, a] = await giro14(() => { const f = files.find(x => /^claude\./.test(x.name)); f.testo = f.testo.slice(0, 40); });
  await p.P.forse(1e12 + 6e4, true); await a.P.aggiorna(true); eq(await a.P.versoPwa(1e12 + 6e4 + 5), 0, 'dopo 1 minuto si aspetta');
  p.salva(rec('altro2', 1e12 + ORA - 5));   // la PWA riscrive i suoi dati solo se qualcosa è cambiato
  await p.P.forse(1e12 + ORA, true); await a.P.aggiorna(true); eq(await a.P.versoPwa(1e12 + ORA + 5), 1, 'dopo un\'ora si rimanda'); await p.P.daClaude().catch(() => 0); vero(p.stato.has('c1'), 'arrivato anche con il file rovinato ancora lì');
});
await t('C-14 una PWA che non legge mai i file di Claude: al più 3 rinvii, poi basta', async () => {
  const [p, a] = await giro14(() => {}); let n = 0; p.stato.delete('c1'); p.sb.Drive.lettura = false;
  for (let k = 1; k <= 8; k++) { p.salva(rec('m' + k, 1e12 + k * ORA)); p.stato.delete('c1'); await p.P.forse(1e12 + k * ORA + 1, true); await a.P.aggiorna(true); n += await a.P.versoPwa(1e12 + k * ORA + 5); } eq(n, 3, 'rinvii');
});
await t('C-13 dati arrivati da Claude: la PWA programma la sync verso Drive; senza novità no', async () => {
  const [p] = await giro14(() => {}); eq(p.conta.programma, 1, 'dopo l\'unione'); await p.P.daClaude(); eq(p.conta.programma, 1, 'niente di nuovo');
});

await t('C-8 dal ponte niente record di un altro account, e si dice quanti', async () => {
  nuovoDrive(); const p = app(false, IN), a = app(true); await p.P.forse(1e12); await a.P.aggiorna(true); a.salva(rec('mio', 1e12 + 5)); a.salva(rec('suo', 1e12 + 6, { acc: 'altro@example.com' })); await a.P.versoPwa(1e12 + 10); await p.P.daClaude();
  vero(p.stato.has('mio') && !p.stato.has('suo') && /1 di un altro account, non presi/.test(p.conta.avvisi.at(-1)), p.conta.avvisi.at(-1));
});
await t('C-15 file del ponte condivisi da un altro account e più recenti: l\'artefatto legge i miei', async () => {
  nuovoDrive(); const p = app(false, IN), z = app(false, [rec('estraneo', 1e12)]); await p.P.forse(1e12); const miei = files; files = []; await z.P.forse(1e12 + ORA); files = miei.concat(files.map(f => ({ ...f, id: 'z' + f.id, parent: 'cart-condivisa', diAltri: true })));
  const a = app(true); await a.P.aggiorna(true); vero(!a.stato.has('estraneo') && a.stato.has('e1'), [...a.stato.keys()].join()); a.salva(rec('c1', 1e12 + 5)); await a.P.versoPwa(1e12 + 2 * ORA); vero(files.find(f => /^claude\./.test(f.name)).parent === 'cart-ponte', 'scrive nella mia cartella');
});

console.log('\nPonte ' + ok + '/' + (ok + ko));
process.exit(ko ? 1 : 0);
