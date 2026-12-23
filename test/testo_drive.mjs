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
let files, prossimo, cache, aperture, pdfRotto, scritture, api = 0;
const PDF = { id: 'pdfA', name: 'Guyton.pdf', modifiedTime: '2026-12-01T10:00:00.000Z' };
function azzera() { files = [{ ...PDF, mimeType: 'application/pdf', parent: 'studio' }]; prossimo = 1; cache = new Map(); aperture = 0; pdfRotto = null; scritture = []; sb.IN_ARTEFATTO = false; sb.Drive.collegato = true; }
const sb = {
  console: { warn() {}, log: console.log }, TextEncoder, Blob, setTimeout, IN_ARTEFATTO: false,
  h: (tag, attr, ...figli) => ({ tag, attr, figli, get testo() { return figli.map(f => typeof f === 'string' ? f : f.testo).join(' '); } }),
  sha256Hex: s => crypto.createHash('sha256').update(s).digest('hex'),
  Drive: {
    per() { return this; }, idCartella: () => 'app',   // 23/12: un account solo; il cambio a metà lo prova varco_account.py
    collegato: true,
    async cerca(testo, mime) { return files.filter(f => f.name.startsWith(testo) && (!mime || f.mimeType === mime)).map(f => ({ id: f.id, name: f.name, mimeType: f.mimeType, modifiedTime: f.modifiedTime })); },
    async scaricaTesto(id) { const f = files.find(x => x.id === id); if (!f) throw new Error('assente'); return f.testo; },
    async sottocartella(n) { return 'cart-' + n; },
    async api(percorso, o) {   // B2: elenco con «name contains '…'», come Drive v3 (e il connettore, tradotto in title contains)
      api++; const t = /name contains '([^']*)'/.exec(o.query.q)[1];
      return { files: files.filter(f => f.name.includes(t)).map(f => ({ id: f.id, name: f.name })) };
    },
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
    async con(d, fn) { return fn({ numPages: PAGINE.length, async getPageLabels() { return null; } }); },
    async tutte(dati, k, m) { const c = cache.get(k + '|' + m); if (c) return c; await dati(); aperture++; cache.set(k + '|' + m, PAGINE); return PAGINE; },
  },
  PdfCache: { async prendi(id) { if (pdfRotto) throw new Error(pdfRotto); return new Uint8Array([37, 80, 68, 70]); }, async conserva() { return true; } },
  crypto: globalThis.crypto, MappaPagine: { daEtichette: () => null },
};
vm.createContext(sb);
vm.runInContext(ts.transpileModule(fs.readFileSync(path.join(SRC, 'su-richiesta/07-fontistudiodrive.ts'), 'utf8'), { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText + '\n;this.F = FontiStudioDrive;', sb);
const F = sb.F;
const PAGINE = ['Il potenziale di riposo della membrana è di circa -70 mV.', '', 'Market equilibrium occurs where demand meets supply.', 'La pompa sodio-potassio scambia 3 Na+ con 2 K+.'];
const pref = 'testo-pdfA-' + sb.sha256Hex(PDF.modifiedTime).slice(0, 8);
const testi = () => files.filter(f => f.name.startsWith('testo-'));

// ---------- A. divisione in parti sotto i 9 MB ----------
await t('A1 un libro piccolo resta in una sola parte che parte da pagina 0', () => { const p = F.dividi(PAGINE); eq(p.length, 1); eq(p[0].da, 0); eq(p[0].voci, PAGINE); });
await t('A2 tre pagine da 3 MB → 2 parti (la terza sfora i 9 MB), nessuna pagina persa o ripetuta', () => {
  const g = ['a'.repeat(3e6), 'b'.repeat(3e6), 'c'.repeat(3e6)], p = F.dividi(g);
  eq(p.map(x => [x.da, x.voci.length]), [[0, 2], [2, 1]]);
  eq(p.flatMap(x => x.voci).join('|').length, g.join('|').length);
});
await t('A3 una pagina più grande di 9 MB sta da sola, senza parti vuote', () => {
  const p = F.dividi(['x', 'y'.repeat(95e5), 'z']); eq(p.map(x => [x.da, x.voci.length]), [[0, 1], [1, 1], [2, 1]]);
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

// ---------- E. B1: pagine scelte per lo studio quando il PDF non arriva (FontiStudioDrive.alPosto / vista) ----------
const REC = { nome: 'Guyton.pdf', id: 'pdfA', versione: 'v'.repeat(64), pagine: 4, driveModificato: PDF.modifiedTime };
const errore = async fn => { try { await fn(); return null; } catch (e) { return e; } };
await t('E1 artefatto, PDF oltre i 10 MB con il testo salvato dalla PWA: pagine dal testo (3 parti ricomposte), PDF mai aperto, nessuna scrittura', async () => {
  const grandi = await salvaInParti(); sb.IN_ARTEFATTO = true; cache = new Map(); scritture = [];
  const p = await F.alPosto(REC, new Error('file troppo grande'));
  eq(p.map(x => x.slice(-9)), grandi.map(x => x.slice(-9))); eq(aperture, 0); eq(scritture.length, 0);
});
await t('E2 artefatto senza testo salvato: errore che dice dei 10 MB e dell\'app del sito, con il nome del file', async () => {
  azzera(); sb.IN_ARTEFATTO = true; const e = await errore(() => F.alPosto(REC, new Error('Drive non ha restituito il contenuto del file')));
  vero(e && /10 MB/.test(e.message) && /dal sito/.test(e.message) && /Guyton\.pdf/.test(e.message), 'messaggio: ' + (e && e.message));
});
await t('E3 PWA senza testo salvato: rilancia lo stesso errore del download (nessun messaggio dell\'artefatto)', async () => {
  azzera(); const orig = new Error('rete assente'); eq((await errore(() => F.alPosto(REC, orig))) === orig, true);
});
await t('E4 PWA offline con il testo già in cache: pagine dalla cache, nessuna ricerca su Drive', async () => {
  azzera(); cache.set('drv:pdfA@' + PDF.modifiedTime + '|eol', PAGINE); const prima = sb.Drive.cerca; let cerche = 0;
  sb.Drive.cerca = async (...a) => { cerche++; return prima(...a); };
  try { eq(await F.alPosto(REC, new Error('offline')), PAGINE); eq(cerche, 0); } finally { sb.Drive.cerca = prima; }
});
await t('E5 PDF dal dispositivo (senza versione di Drive): nessuna ricerca, errore originale nella PWA', async () => {
  azzera(); await F.salvaTesto({ id: 'pdfA', modificato: PDF.modifiedTime }, PAGINE); const prima = sb.Drive.cerca; let cerche = 0;
  sb.Drive.cerca = async (...a) => { cerche++; return prima(...a); }; const orig = new Error('PDF locale non più in cache');
  try { eq((await errore(() => F.alPosto({ nome: 'Guyton.pdf', id: 'locale-1', versione: 'x' }, orig))) === orig, true); eq(cerche, 0); } finally { sb.Drive.cerca = prima; }
});
await t('E6 versione diversa del PDF: il testo salvato della versione vecchia non si usa', async () => {
  azzera(); await F.salvaTesto({ id: 'pdfA', modificato: PDF.modifiedTime }, PAGINE); sb.IN_ARTEFATTO = true;
  const e = await errore(() => F.alPosto({ ...REC, driveModificato: '2026-12-12T00:00:00.000Z' }, new Error('troppo grande'))); vero(e && /10 MB/.test(e.message), 'doveva fallire');
});
await t('E7 vista: dice che il PDF non è arrivato, mostra il testo della pagina, lo zoom va sul carattere; pagina vuota detta a parole', () => {
  const v = F.vista(PAGINE[2], 1.5); vero(/PDF non è arrivato/.test(v.testo) && v.testo.includes(PAGINE[2]), v.testo);
  eq(v.figli[1].attr.style.fontSize, '1.5em'); vero(/senza testo/.test(F.vista('', 1).testo));
});

// ---------- F. B2: libri leggibili anche in Claude (FontiStudioDrive.leggibili) ----------
const libro = (id, pdf) => ({ id, type: 'libro', nome: id, pdf });
const conta = r => ({ n: r.n, di: r.di, mancano: r.mancano.map(l => l.id) });   // 17/12: anche quali libri mancano (Spazio li elenca)
const drv = (id, mod = PDF.modifiedTime) => ({ nome: id + '.pdf', id, versione: 'x', driveModificato: mod });
await t('F1 conta solo i libri con il testo di TUTTI i PDF di Drive: 1 su 4 (fisiologia sì; economia senza testo; misto a metà; solo dispositivo)', async () => {
  azzera(); for (const id of ['pdfA', 'pdfC1']) await F.salvaTesto({ id, modificato: PDF.modifiedTime }, PAGINE); api = 0;
  const r = await F.leggibili([libro('fisiologia', [drv('pdfA')]), libro('economics', [drv('pdfB')]), libro('misto', [drv('pdfC1'), drv('pdfC2')]), libro('dispositivo', [{ nome: 'x.pdf', id: 'locale-9', versione: 'y' }])]);
  eq(conta(r), { n: 1, di: 4, mancano: ['economics', 'misto', 'dispositivo'] }); eq(api, 1, 'una sola ricerca su Drive');
});
await t('F2 testo di una versione vecchia o di un id che inizia uguale (pdfAB per pdfA): non conta', async () => {
  azzera(); await F.salvaTesto({ id: 'pdfAB', modificato: PDF.modifiedTime }, PAGINE); await F.salvaTesto({ id: 'pdfZ', modificato: '2026-01-01T00:00:00Z' }, PAGINE);
  eq(await F.leggibili([libro('a', [drv('pdfA')]), libro('z', [drv('pdfZ')])]).then(conta), { n: 0, di: 2, mancano: ['a', 'z'] });
});
await t('F3 nessun PDF di Drive: nessuna ricerca; libri senza PDF esclusi dal totale', async () => {
  azzera(); api = 0; eq(await F.leggibili([libro('d', [{ nome: 'x.pdf', id: 'locale-1' }]), libro('vuoto', [])]).then(conta), { n: 0, di: 1, mancano: ['d'] }); eq(api, 0);
});
await t('F4 libro in più parti: basta la parte 0 col nome esatto (le altre le controlla il lettore)', async () => {
  await salvaInParti(); eq(await F.leggibili([libro('g', [drv('pdfA')])]).then(conta), { n: 1, di: 1, mancano: [] });
});

// ---------- G. allineamento 2: «Collega o aggiorna i PDF da Drive» (identifica) salva anche il testo, nella PWA, una volta per versione ----------
const attendi = async cond => { for (let i = 0; i < 100 && !cond(); i++) await pausa(); };
await t('G1 PWA: collegando il PDF il testo finisce su Drive (stesso nome e formato di B), senza bloccare il collegamento', async () => {
  azzera(); const r = await F.identifica({ nome: 'Guyton.pdf' }); eq([r.pdf.id, r.pdf.driveModificato, r.pdf.pagine], ['pdfA', PDF.modifiedTime, 4]);
  await attendi(() => testi().length); eq(testi().map(f => f.name), [pref + '.json']); eq(JSON.parse(testi()[0].testo).pagine, PAGINE);
});
await t('G2 PWA: ricollegando la stessa versione non riscrive (il testo è già su Drive)', async () => {
  scritture = []; await F.identifica({ nome: 'Guyton.pdf' }); for (let i = 0; i < 10; i++) await pausa(); eq(scritture.length, 0);
});
await t('G3 artefatto o PWA senza Drive collegato: nessuna scrittura e nessuna estrazione del testo', async () => {
  for (const prepara of [() => { sb.IN_ARTEFATTO = true; }, () => { sb.Drive.collegato = false; }]) {
    azzera(); prepara(); await F.identifica({ nome: 'Guyton.pdf' }); for (let i = 0; i < 10; i++) await pausa(); eq([scritture.length, aperture], [0, 0], 'scritture ed estrazioni');
  }
});
await t('G4 un errore nel salvataggio del testo non fa fallire il collegamento', async () => {
  azzera(); const prima = sb.Drive.carica; sb.Drive.carica = async () => { throw new Error('quota Drive piena'); };
  try { const r = await F.identifica({ nome: 'Guyton.pdf' }); eq(r.pdf.id, 'pdfA'); for (let i = 0; i < 10; i++) await pausa(); } finally { sb.Drive.carica = prima; }
});

console.log((ko ? 'FALLITI ' + ko + ' — ' : '') + 'Testo su Drive ' + ok + '/' + (ok + ko));
process.exit(ko ? 1 : 0);
