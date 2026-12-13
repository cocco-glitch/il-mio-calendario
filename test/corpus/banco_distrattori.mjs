// test/corpus/banco_distrattori.mjs — 13/12/2026 (voce 57-quinquies, proposta 1): banco offline, 0 token, di FiltroQuiz.daTogliere.
// Riapplica la riparazione locale (togliere il distrattore assurdo o doppione) alle domande PRONTE giudicate da Opus nei giri g57 e passo 3
// (test/corpus/giudici_g57, giudici_p3: chiave.json + esito-opus-*.jsonl), ricostruite dai registri test/artifacts/coda-*.json.
// Misura: quante pronte con «distrattori» bocciati vengono toccate, quante buone vengono toccate (danno possibile), e l'elenco dei tolti.
// Non è un test di CI: è uno strumento di misura (⭐ universalità: chimica, fisica, farmacologia; libri in italiano e in inglese).
// Uso: node test/corpus/banco_distrattori.mjs [--elenco]
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { sandbox } from './banco_cantiere.mjs';

const QUI = path.dirname(fileURLToPath(import.meta.url)), ART = path.join(QUI, '..', 'artifacts');
const GIRI = {
  g57: { 'chimica-it': { BCF: 'coda-57-g57-chimica-it.json' }, fisica: { BCF: 'coda-26-g57-fisica.json' } },
  p3: { 'chimica-it': { A: 'coda-23-p2-A-chimica-it.json', BCF: 'coda-23-p2-BCF-chimica-it.json', L: 'coda-23-p2c-L-chimica-it.json' },
    fisica: { A: 'coda-26-p2-A-fisica.json', BCF: 'coda-26-p2-BCF-fisica.json', L: 'coda-26-p2d-L-fisica.json' },
    farmacologia: { BCF: 'coda-22-p2d-BCF-farmacologia.json', L: 'coda-22-p2c-L-farmacologia.json' } },
};
const F = sandbox().FiltroQuiz, cache = {}, tab = {}, righe = [];
const leggi = f => cache[f] ??= JSON.parse(fs.readFileSync(path.join(ART, f), 'utf8'));
let mancanti = 0;
for (const [giro, libri] of Object.entries(GIRI)) {
  const dir = path.join(QUI, 'giudici_' + giro), chiave = JSON.parse(fs.readFileSync(path.join(dir, 'chiave.json'), 'utf8'));
  for (const nome of fs.readdirSync(dir).filter(x => /^esito-opus-.*\.jsonl$/.test(x))) {
    for (const riga of fs.readFileSync(path.join(dir, nome), 'utf8').split('\n')) {
      if (!riga.trim()) continue;
      const e = JSON.parse(riga), k = chiave[e.id];
      if (!k || k.tipo !== 'pronta' || k.fill) continue;
      const file = libri[k.libro]?.[k.braccio];
      if (!file || !fs.existsSync(path.join(ART, file))) { mancanti++; continue; }
      const x = (leggi(file).lavori.find(l => l.argomento === k.argomento)?.risultati || [])[k.i];
      if (!x || !Array.isArray(x.opzioni) || x.opzioni.length !== 5) continue;
      const c = Number(x.esatta) || 0, o = [x.opzioni[c], ...x.opzioni.filter((_, j) => j !== c)];
      const via = F.daTogliere({ t: 'mcq', q: x.domanda, o });
      const cls = e.verdetto === 1 ? 'buone' : e.distrattori === 0 ? 'distrattori bocciati' : 'bocciate per altro', br = k.braccio === 'L' ? 'L' : 'BCF/A';
      const t = (tab[cls + ' · ' + br] ??= { n: 0, toccate: 0 }); t.n++; if (via) t.toccate++;
      if (via) righe.push([cls, giro, k.libro, k.braccio, o[via], o[0], cls === 'buone' ? '' : String(e.nota || '').slice(0, 110)]);
    }
  }
}
console.log('classe (giudice Opus) · braccio'.padEnd(36) + 'pronte  toccate');
for (const [k, v] of Object.entries(tab).sort()) console.log(k.padEnd(36) + String(v.n).padStart(6) + String(v.toccate).padStart(9));
if (mancanti) console.log('registri assenti per ' + mancanti + ' giudizi (test/artifacts non è nel repository)');
if (process.argv.includes('--elenco')) for (const r of righe.sort()) console.log('- [' + r.slice(0, 4).join(' · ') + '] tolto «' + r[4].slice(0, 80) + '» | corretta «' + r[5].slice(0, 50) + '»' + (r[6] ? ' | giudice: ' + r[6] : ''));
