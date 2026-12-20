// test/pacchetti_data.mjs — 20/12 (sync dei piani, punto 3): «aggiornato» dei pacchetti del sito = data del contenuto, non della build.
// Prima ogni build scriveva la data di oggi: a ogni versione nuova l'app risalvava i pacchetti con updatedAt = adesso su ogni dispositivo.
// Uso: node test/pacchetti_data.mjs   (rimette i file com'erano; codice di uscita 1 se qualcosa fallisce)
import { readFileSync, writeFileSync } from 'node:fs';
import { execSync } from 'node:child_process';
const D = 'studio/pacchetti/', nomi = ['step-1.json', 'piano.json'], orig = Object.fromEntries(nomi.map(n => [n, readFileSync(D + n, 'utf8')]));
const oggi = new Date().toISOString().slice(0, 10);
let ko = 0; const ok = (c, m) => { console.log((c ? '  ✓ ' : '  ✗ ') + m); if (!c) ko++; };
try {
  const a = JSON.parse(orig['step-1.json']); a.aggiornato = '2000-01-01'; writeFileSync(D + 'step-1.json', JSON.stringify(a));   // contenuto uguale, data vecchia
  const b = JSON.parse(orig['piano.json']); b.aggiornato = '2000-01-01'; b.titolo = 'cambiato a mano'; writeFileSync(D + 'piano.json', JSON.stringify(b));   // contenuto diverso
  execSync('node studio/genera.mjs', { stdio: 'pipe' });
  const a2 = JSON.parse(readFileSync(D + 'step-1.json', 'utf8')), b2 = JSON.parse(readFileSync(D + 'piano.json', 'utf8'));
  ok(a2.aggiornato === '2000-01-01', 'contenuto invariato: resta la data del contenuto (' + a2.aggiornato + ')');
  ok(b2.aggiornato === oggi && b2.titolo !== 'cambiato a mano', 'contenuto rigenerato diverso: data di oggi (' + b2.aggiornato + ')');
} finally { for (const n of nomi) writeFileSync(D + n, orig[n]); }
console.log(ko ? '✗ pacchetti_data' : 'TUTTO OK pacchetti_data'); process.exit(ko ? 1 : 0);
