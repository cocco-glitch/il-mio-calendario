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
const codice = ['07-fontistudiodrive.ts', '07-ponte.ts', '07-riepilogo.ts'].map(f => ts.transpileModule(fs.readFileSync(path.join(SRC, f), 'utf8'), { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText).join('\n')
  + '\n;this.P = Ponte; this.F = FontiStudioDrive; this.R = Riepilogo;';

// ---------- Drive finto, in comune: file con cartella, versione (modifiedTime) e contenuto; la ricerca per prefisso del nome come Drive v3 ----------
let files = [], prossimo = 1, orologio = Date.parse('2026-12-15T16:00:00Z'), scaricati = 0;
const scritto = () => new Date(orologio++).toISOString();
function driveFinto(art, conta) {
  return {
    collegato: true,
    async cerca(testo) { return files.filter(f => f.name.startsWith(testo)).sort((a, b) => (a.modifiedTime < b.modifiedTime ? 1 : -1)).map(f => ({ id: f.id, name: f.name, mimeType: f.mimeType, modifiedTime: f.modifiedTime })); },
    async scaricaTesto(id) { scaricati++; const f = files.find(x => x.id === id); if (!f) throw new Error('404'); if (conta.dopoLettura) conta.dopoLettura(f); return f.testo; },
    async sottocartella(n) { if (art) throw new Error('sola lettura'); return 'cart-' + n; },
    async elencaTutti(parent) { return files.filter(f => f.parent === parent).map(f => ({ id: f.id, name: f.name })); },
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
  const stato = new Map(locali.map(r => [r.id, r])), ls = {}, conta = { scritture: [], programma: 0, timer: [], avvisi: [] };
  const sb = {
    console: { warn() {}, log: console.log }, TextEncoder, crypto: globalThis.crypto, Date, JSON, Math, Number, String, Array, Error, Object, Promise, isNaN,
    IN_ARTEFATTO: art, SCHEMA_DATI: 2, Drive: driveFinto(art, conta),
    setTimeout: (fn, ms) => { conta.timer.push(ms); return conta.timer.length; },
    localStorage: { getItem: k => (k in ls ? ls[k] : null), setItem: (k, v) => { ls[k] = String(v); } },
    avviso: m => conta.avvisi.push(m), caricaChunk: async () => {},
    Stato: {
      rec: stato,
      unisci(est) { let n = 0; for (const e of est) { const m = stato.get(e.id); if (!m || (e.updatedAt || 0) > (m.updatedAt || 0)) { stato.set(e.id, JSON.parse(JSON.stringify(e))); n++; } } return n; },
      esporta: () => Array.from(stato.values()),
    },
  };
  vm.createContext(sb); vm.runInContext(codice, sb);
  return { P: sb.P, F: sb.F, R: sb.R, stato, conta, ls, sb, salva(r) { stato.set(r.id, r); } };
}
const rec = (id, updatedAt, extra = {}) => ({ id, type: 'evento', updatedAt, titolo: 'Evento ' + id, ...extra });
const IN = [rec('e1', 1, { titolo: 'Lezione di fisiologia: potenziale d’azione' }), rec('e2', 2, { type: 'task', titolo: 'Ripasso microeconomia — supply and demand' }),
  rec('a1', 3, { type: 'appunto', testo: 'Il cuore ha quattro camere.' }), rec('l1', 4, { type: 'libro', titolo: 'Organic Chemistry', pdf: [] }),
  rec('x1', 5, { deleted: true })];
const ponte = () => files.filter(f => /^dati\.p\d+\.json$/.test(f.name));
const parte = n => JSON.parse(files.find(f => f.name === n).testo);
const MIN = 6e4;
function nuovoDrive() { files = []; prossimo = 1; scaricati = 0; }

// ---------- A. scrittura nella PWA ----------
await t('A1 prima sync: «scritto», una parte dati.p1.json nella cartella «ponte» con formato, serie, schema e tutti i record', async () => {
  nuovoDrive(); const p = app(false, IN);
  eq(await p.P.forse(1e12), 'scritto');
  eq(ponte().map(f => [f.name, f.parent]), [['dati.p1.json', 'cart-ponte']]);
  const x = parte('dati.p1.json');
  eq([x.formato, x.schemaVersion, x.parte, x.parti, x.da, x.records.length], ['imc-ponte-1', 2, 0, 1, 0, 5]);
  vero(/^[0-9a-f]{12}-/.test(x.serie) && x.salvatoIl === new Date(1e12).toISOString(), 'serie e data: ' + x.serie + ' ' + x.salvatoIl);
  eq(x.records.find(r => r.id === 'x1').deleted, true, 'la lapide viaggia come lapide');
});
await t('A2 entro 10 minuti non riscrive: «attesa» e un solo nuovo tentativo programmato allo scadere', async () => {
  nuovoDrive(); const p = app(false, IN); await p.P.forse(1e12);
  p.salva(rec('e3', 9)); const n = p.conta.scritture.length;
  eq(await p.P.forse(1e12 + 4 * MIN), 'attesa'); eq(await p.P.forse(1e12 + 5 * MIN), 'attesa');
  eq(p.conta.scritture.length, n, 'nessuna scrittura'); eq(p.conta.timer, [6 * MIN], 'un timer, a 6 minuti dalla prima attesa (scadenza dei 10)');
});
await t('A3 dopo 10 minuti senza cambi: «uguale», nessuna scrittura; con un cambio: riscrive la stessa parte (stesso file, nuova serie)', async () => {
  nuovoDrive(); const p = app(false, IN); await p.P.forse(1e12); const s1 = parte('dati.p1.json').serie, n = p.conta.scritture.length;
  eq(await p.P.forse(1e12 + 10 * MIN), 'uguale'); eq(p.conta.scritture.length, n);
  p.salva(rec('e1', 7, { titolo: 'Lezione spostata' }));
  eq(await p.P.forse(1e12 + 21 * MIN), 'scritto');
  eq(ponte().length, 1, 'nessun file nuovo'); eq(p.conta.scritture.slice(n).map(w => [w.nome, w.nuovo]), [['dati.p1.json', false]]);
  vero(parte('dati.p1.json').serie !== s1, 'serie nuova');
});
await t('A5 I1 «Sincronizza ora» (subito): entro 10 minuti scrive se è cambiato qualcosa, altrimenti «uguale»; nessun timer', async () => {
  nuovoDrive(); const p = app(false, IN); await p.P.forse(1e12); const n = p.conta.scritture.length;
  eq(await p.P.forse(1e12 + MIN, true), 'uguale'); eq(p.conta.scritture.length, n);
  p.salva(rec('e5', 50, { titolo: 'Seminario di anatomia' }));
  eq(await p.P.forse(1e12 + 2 * MIN, true), 'scritto'); eq(p.conta.timer, [], 'nessun riprova programmato');
  vero(parte('dati.p1.json').records.some(r => r.id === 'e5'), 'il nuovo record è nel ponte');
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
await t('D1 ~20 MB di record → 3 parti ≤ 9 MB, scritte dalla seconda in poi con la prima per ultima; l\'artefatto le legge tutte, in ordine, senza doppioni', async () => {
  nuovoDrive(); const molti = Array.from({ length: 40 }, (_, i) => grande(i, 500)), p = app(false, molti), a = app(true);
  eq(await p.P.forse(1e12), 'scritto');
  eq(p.conta.scritture.map(w => w.nome), ['dati.p2.json', 'dati.p3.json', 'dati.p1.json']);
  vero(p.conta.scritture.every(w => w.byte <= 9e6), 'byte per parte: ' + p.conta.scritture.map(w => w.byte));
  const pp = [1, 2, 3].map(i => parte('dati.p' + i + '.json'));
  eq(pp.map(x => [x.parte, x.parti]), [[0, 3], [1, 3], [2, 3]]); eq(new Set(pp.map(x => x.serie)).size, 1, 'stessa serie');
  eq(pp.map(x => x.da), [0, pp[0].records.length, pp[0].records.length + pp[1].records.length]);
  const e = await a.P.aggiorna(); eq([e.cambiati, e.totale], [40, 40]);
  eq([...a.stato.keys()], molti.map(r => r.id), 'tutti, nell\'ordine');
});
await t('D2 una scrittura più piccola dopo una grande: aggiorna p1–p2 sul posto, p3 vecchia resta ma non si legge', async () => {
  nuovoDrive(); const molti = Array.from({ length: 40 }, (_, i) => grande(i, 500)), p = app(false, molti), a = app(true);
  await p.P.forse(1e12); const n = p.conta.scritture.length;
  for (let i = 0; i < 20; i++) p.salva(rec('g' + i, 1000, { deleted: true }));   // metà eliminati: le lapidi sono piccole
  eq(await p.P.forse(1e12 + 11 * MIN), 'scritto');
  const nuove = p.conta.scritture.slice(n); eq(nuove.map(w => [w.nome, w.nuovo]), [['dati.p2.json', false], ['dati.p1.json', false]]);
  eq(ponte().length, 3); eq(parte('dati.p1.json').parti, 2);
  const e = await a.P.aggiorna(); eq(e.totale, 40);
  eq([...a.stato.values()].filter(r => r.deleted).length, 20);
});
await t('D3 parti di due scritture diverse (la PWA scrive mentre l\'artefatto legge): ritenta una volta; se resta così, errore spiegato e Stato intatto', async () => {
  nuovoDrive(); const molti = Array.from({ length: 40 }, (_, i) => grande(i, 500)), p = app(false, molti), a = app(true);
  await p.P.forse(1e12);
  const p2 = files.find(f => f.name === 'dati.p2.json'), buona = p2.testo, x = JSON.parse(buona); x.serie = 'altra'; p2.testo = JSON.stringify(x);
  a.conta.dopoLettura = f => { if (f.name === 'dati.p2.json' && f.testo !== buona) { a.conta.dopoLettura = null; p2.testo = buona; } };   // alla seconda lettura è a posto
  eq((await a.P.aggiorna()).totale, 40, 'secondo giro riuscito');
  const b = app(true); p2.testo = JSON.stringify(x);
  let m = ''; try { await b.P.aggiorna(); } catch (e) { m = e.message; }
  vero(/sta aggiornando/.test(m), m); eq(b.stato.size, 0, 'niente unito a metà');
});

console.log('\nPonte ' + ok + '/' + (ok + ko));
process.exit(ko ? 1 : 0);
