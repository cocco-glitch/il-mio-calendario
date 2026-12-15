// test/testo_drive.mjs — Intervento B (15/12/2026): testo dei libri di Drive salvato come JSON nella cartella «Testi» dell'app, perché
// l'artefatto di Claude (connettore Drive: sola lettura, al massimo 10 MB per file) legga anche i libri grandi.
// Contratto di FontiStudioDrive.testo/dividi/leggiTesto/salvaTesto (src/su-richiesta/07-fontistudiodrive.ts) con Drive, cache e PDF finti.
// Pagine di due materie e due lingue (fisiologia in italiano, economia in inglese): il modulo non guarda il contenuto, solo la forma.
// Uso: node test/testo_drive.mjs   (codice di uscita 1 se qualcosa fallisce; ultima riga «Testo su Drive N/N»)
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import crypto from 'node:crypto';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const QUI = path.dirname(fileURLToPath(import.meta.url));
const SRC = path.join(QUI, '..', 'src');
const ts = createRequire(import.meta.url)('typescript');
let ok = 0, ko = 0;
async function t(nome, fn) {
  try { await fn(); ok++; console.log('  ✓ ' + nome); }
  catch (e) { ko++; console.log('  ✗ ' + nome + ' — ' + (e && e.message)); }
}
function eq(a, b, m) { const x = JSON.stringify(a), y = JSON.stringify(b); if (x !== y) throw new Error((m || 'atteso') + ': ' + y.slice(0, 200) + ', ottenuto ' + x.slice(0, 200)); }
function vero(c, m) { if (!c) throw new Error(m || 'condizione falsa'); }
const pausa = () => new Promise(r => setTimeout(r, 5));

// ---------- finti: Drive (con la ricerca per prefisso del nome, come Drive v3), cache del testo, PDF ----------
let files, prossimo, cache, aperture, pdfRotto, scritture;
const PDF = { id: 'pdfA', name: 'Guyton.pdf', modifiedTime: '2026-12-01T10:00:00.000Z' };
function azzera() { files = [{ ...PDF, mimeType: 'application/pdf', parent: 'studio' }]; prossimo = 1; cache = new Map(); aperture = 0; pdfRotto = null; scritture = []; sb.IN_ARTEFATTO = false; sb.Drive.collegato = true; }
const sb = {
  console: { warn() {}, log: console.log }, TextEncoder, Blob, setTimeout, IN_ARTEFATTO: false,
  sha256Hex: s => crypto.createHash('sha256').update(s).digest('hex'),
  Drive: {
    collegato: true,
    async cerca(testo, mime) { return files.filter(f => f.name.startsWith(testo) && (!mime || f.mimeType === mime)).map(f => ({ id: f.id, name: f.name, mimeType: f.mimeType, modifiedTime: f.modifiedTime })); },
    async scaricaTesto(id) { const f = files.find(x => x.id === id); if (!f) throw new Error('assente'); return f.testo; },
    async sottocartella(n) { return 'cart-' + n; },
    async carica(nome, parent, contenuto, mime, idEsistente) {
      scritture.push({ nome, idEsistente: idEsistente || null });
      if (sb.IN_ARTEFATTO) throw new Error('sola lettura');
      if (idEsistente) { const f = files.find(x => x.id === idEsistente); f.name = nome; f.testo = contenuto; return f.id; }
      const id = 'f' + prossimo++; files.push({ id, name: nome, mimeType: mime, parent, testo: contenuto, modifiedTime: '2026-12-15T00:00:00Z' }); return id;
    },
  },
  TestoPdf: {
    async daCache(k, m) { return cache.get(k + '|' + m) || null; },
    async inCache(k, m, p) { cache.set(k + '|' + m, p); },
    async tutte(dati, k, m) { const c = cache.get(k + '|' + m); if (c) return c; await dati(); aperture++; cache.set(k + '|' + m, PAGINE); return PAGINE; },
  },
  PdfCache: { async prendi(id) { if (pdfRotto) throw new Error(pdfRotto); return new Uint8Array([37, 80, 68, 70]); } },
};
vm.createContext(sb);
vm.runInContext(ts.transpileModule(fs.readFileSync(path.join(SRC, 'su-richiesta/07-fontistudiodrive.ts'), 'utf8'), { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText + '\n;this.F = FontiStudioDrive;', sb);
const F = sb.F;
const PAGINE = ['Il potenziale di riposo della membrana è di circa -70 mV.', '', 'Market equilibrium occurs where demand meets supply.', 'La pompa sodio-potassio scambia 3 Na+ con 2 K+.'];
const pref = 'testo-pdfA-' + sb.sha256Hex(PDF.modifiedTime).slice(0, 8);
const testi = () => files.filter(f => f.name.startsWith('testo-'));

// ---------- A. divisione in parti sotto i 9 MB ----------
await t('A1 un libro piccolo resta in una sola parte che parte da pagina 0', () => { const p = F.dividi(PAGINE); eq(p.length, 1); eq(p[0].da, 0); eq(p[0].pagine, PAGINE); });
await t('A2 tre pagine da 3 MB → 2 parti (la terza sfora i 9 MB), nessuna pagina persa o ripetuta', () => {
  const g = ['a'.repeat(3e6), 'b'.repeat(3e6), 'c'.repeat(3e6)], p = F.dividi(g);
  eq(p.map(x => [x.da, x.pagine.length]), [[0, 2], [2, 1]]);
  eq(p.flatMap(x => x.pagine).join('|').length, g.join('|').length);
});
await t('A3 una pagina più grande di 9 MB sta da sola, senza parti vuote', () => {
  const p = F.dividi(['x', 'y'.repeat(95e5), 'z']); eq(p.map(x => [x.da, x.pagine.length]), [[0, 1], [1, 1], [2, 1]]);
});
await t('A4 il peso conta i byte UTF-8, non i caratteri: 2 pagine da 2,5 M di «è» (5 MB l\'una) → 2 parti', () => {
  eq(F.dividi(['è'.repeat(25e5), 'è'.repeat(25e5)]).length, 2);
});

// ---------- B. PWA: la prima estrazione salva il testo su Drive ----------
await t('B1 PWA, prima volta: apre il PDF una volta e salva testo-<id>-<versione>.json nella cartella «Testi»', async () => {
  azzera(); const p = await F.testo('Guyton.pdf'); await pausa();
  eq(p, PAGINE); eq(aperture, 1); eq(testi().map(f => [f.name, f.parent]), [[pref + '.json', 'cart-Testi']]);
  const j = JSON.parse(testi()[0].testo); eq([j.formato, j.id, j.modificato, j.parte, j.parti, j.da], ['imc-testo-1', 'pdfA', PDF.modifiedTime, 0, 1, 0]); eq(j.pagine, PAGINE);
});
await t('B2 altro dispositivo (cache vuota): legge il testo da Drive, non apre il PDF, e lo mette in cache', async () => {
  cache = new Map(); aperture = 0; const p = await F.testo('Guyton.pdf');
  eq(p, PAGINE); eq(aperture, 0); eq(cache.get('drv:pdfA@' + PDF.modifiedTime + '|eol'), PAGINE);
});
await t('B3 la seconda volta sullo stesso dispositivo basta la cache: nessuna lettura da Drive', async () => {
  const prima = sb.Drive.scaricaTesto; let letture = 0; sb.Drive.scaricaTesto = async id => { letture++; return prima(id); };
  try { await F.testo('Guyton.pdf'); eq(letture, 0); } finally { sb.Drive.scaricaTesto = prima; }
});
await t('B4 nuova versione del PDF: non usa il testo vecchio, riapre il PDF e aggiorna lo stesso file (niente doppioni)', async () => {
  const id0 = testi()[0].id; files[0].modifiedTime = '2026-12-10T08:00:00.000Z'; cache = new Map(); aperture = 0;
  await F.testo('Guyton.pdf'); await pausa();
  eq(aperture, 1); eq(testi().length, 1); eq(testi()[0].id, id0);
  eq(testi()[0].name, 'testo-pdfA-' + sb.sha256Hex('2026-12-10T08:00:00.000Z').slice(0, 8) + '.json');
  files[0].modifiedTime = PDF.modifiedTime;
});
await t('B5 senza Drive collegato, o con un PDF senza testo (scansione), non scrive nulla', async () => {
  azzera(); sb.Drive.collegato = false; await F.testo('Guyton.pdf'); await pausa(); eq(scritture.length, 0);
  azzera(); await F.salvaTesto({ id: 'pdfA', modificato: PDF.modifiedTime }, ['', '  ', '\n']); eq(scritture.length, 0);
});

// ---------- C. artefatto: legge il testo salvato, anche in più parti; non scrive mai ----------
async function salvaInParti() {
  azzera(); const grandi = ['α'.repeat(25e5) + ' fisiologia', 'β'.repeat(25e5) + ' economics', 'γ'.repeat(25e5) + ' membrana'];   // 5 MB l'una in UTF-8 → 3 parti
  await F.salvaTesto({ id: 'pdfA', modificato: PDF.modifiedTime }, grandi); return grandi;
}
await t('C1 artefatto con un PDF oltre i 10 MB: ricompone le 3 parti salvate dalla PWA, in ordine, senza aprire il PDF', async () => {
  const grandi = await salvaInParti(); eq(testi().map(f => f.name), [pref + '.json', pref + '.p2.json', pref + '.p3.json']);
  sb.IN_ARTEFATTO = true; pdfRotto = 'file troppo grande'; scritture = [];
  const p = await F.testo('Guyton.pdf'); eq(p.length, 3); eq(p.map(x => x.slice(-9)), grandi.map(x => x.slice(-9))); eq(aperture, 0); eq(scritture.length, 0);
});
await t('C2 artefatto senza testo su Drive e PDF che non passa: errore che dice dei 10 MB e di aprirlo dall\'app del sito, nessuna scrittura', async () => {
  azzera(); sb.IN_ARTEFATTO = true; pdfRotto = 'Drive non ha restituito il contenuto del file';
  let msg = ''; try { await F.testo('Guyton.pdf'); } catch (e) { msg = e.message; }
  vero(/10 MB/.test(msg) && /dal sito/.test(msg) && /Guyton\.pdf/.test(msg), 'messaggio: ' + msg); eq(scritture.length, 0);
});
await t('C3 artefatto con un PDF piccolo e niente testo salvato: legge il PDF e non prova a scrivere su Drive', async () => {
  azzera(); sb.IN_ARTEFATTO = true; const p = await F.testo('Guyton.pdf'); await pausa(); eq(p, PAGINE); eq(aperture, 1); eq(scritture.length, 0);
});
await t('C4 nella PWA un PDF che non si scarica dà l\'errore vero, non quello dell\'artefatto', async () => {
  azzera(); pdfRotto = 'rete assente'; let msg = ''; try { await F.testo('Guyton.pdf'); } catch (e) { msg = e.message; } eq(msg, 'rete assente');
});

// ---------- D. testo salvato incompleto o estraneo: si ignora e si torna al PDF ----------
await t('D1 manca la parte 2 di 3 → testo ignorato (null), la PWA riapre il PDF', async () => {
  await salvaInParti(); files = files.filter(f => !f.name.endsWith('.p2.json'));
  eq(await F.leggiTesto({ id: 'pdfA', modificato: PDF.modifiedTime }), null);
  cache = new Map(); aperture = 0; await F.testo('Guyton.pdf'); eq(aperture, 1);
});
await t('D2 una parte con id, versione, numero o inizio diversi → null', async () => {
  for (const guasto of [j => { j.id = 'altro'; }, j => { j.modificato = 'x'; }, j => { j.parte = 5; }, j => { j.da = 7; }, j => { j.formato = 'v0'; }]) {
    await salvaInParti(); const f = files.find(x => x.name === pref + '.p3.json'), j = JSON.parse(f.testo); guasto(j); f.testo = JSON.stringify(j);
    eq(await F.leggiTesto({ id: 'pdfA', modificato: PDF.modifiedTime }), null);
  }
});
await t('D3 JSON illeggibile o Drive che non risponde → null, senza eccezioni', async () => {
  await salvaInParti(); files.find(x => x.name === pref + '.json').testo = '{rotto';
  eq(await F.leggiTesto({ id: 'pdfA', modificato: PDF.modifiedTime }), null);
  const prima = sb.Drive.cerca; sb.Drive.cerca = async () => { throw new Error('offline'); };
  try { eq(await F.leggiTesto({ id: 'pdfA', modificato: PDF.modifiedTime }), null); } finally { sb.Drive.cerca = prima; }
});
await t('D4 il testo di un altro PDF con id che inizia uguale non viene preso', async () => {
  azzera(); await F.salvaTesto({ id: 'pdfAB', modificato: PDF.modifiedTime }, PAGINE);
  eq(await F.leggiTesto({ id: 'pdfA', modificato: PDF.modifiedTime }), null);
});

console.log((ko ? 'FALLITI ' + ko + ' — ' : '') + 'Testo su Drive ' + ok + '/' + (ok + ko));
process.exit(ko ? 1 : 0);
