// Crea soglie.html: UNA pagina senza rete che legge il backup dell'app e dice quanto spesso «forse lo sai» sarebbe giusto. Mostra solo numeri:
// mai titoli, domande o nomi. Il calcolo è quello vero (Fsrs e Concetti dai sorgenti): rifà la storia di ogni concetto (`ver`) e, PRIMA di ogni
// verifica, guarda quale stato aveva; poi conta le risposte giuste di quella verifica. Uso: node crea_soglie.mjs <file.html>
import fs from 'node:fs'; import path from 'node:path'; import ts from 'typescript';
const RAD = path.join(path.dirname(new URL(import.meta.url).pathname), '..', '..', '..');
const js = f => ts.transpileModule(fs.readFileSync(path.join(RAD, f), 'utf8'), { compilerOptions: { target: 'ES2020', module: 'None', removeComments: true } }).outputText;
function soglie(testo) {
  const j = JSON.parse(testo), l = Array.isArray(j) ? j : j.records; if (!Array.isArray(l)) throw Error('non è un backup dell’app');
  const m = new Map(); for (const r of l) if (r && r.id && r.type === 'memoria' && String(r.er || '').startsWith('con:')) { const v = m.get(r.id); if (!v || (r.updatedAt || 0) > (v.updatedAt || 0)) m.set(r.id, r); }
  const REG = { forse: 'Forse lo sai (in consolidamento o consolidato)', cons: '  di cui consolidato', nuovo: 'Da studiare o da consolidare', uno: 'Confronto: ultimo quiz almeno all’80%' }, dati = { forse: [], cons: [], nuovo: [], uno: [] };
  let concetti = 0, storie = 0, uguali = 0, confrontabili = 0, verifiche = 0;
  for (const r of m.values()) {
    if (r.deleted || r.ripiego || !Array.isArray(r.ver) || !r.ver.length) continue;
    concetti++; verifiche += r.ver.length; if (r.ver.length > 1) storie++;
    let x; r.ver.forEach(([g, giuste, tot, ill], i) => {
      if (i && tot) {
        const s = Concetti.stato(x, g).stato, v = [giuste, tot], prima = r.ver[i - 1]; const si = s === 'in_consolidamento' || s === 'consolidato';
        const metti = k => { const z = dati[k]; if (z.length && z[z.length - 1].id === r.id) z[z.length - 1].v.push(v); else z.push({ id: r.id, v: [v] }); };
        metti(si ? 'forse' : 'nuovo'); if (s === 'consolidato') metti('cons'); if (prima[2] && prima[1] / prima[2] >= .8) metti('uno');
      }
      x = Concetti.aggiorna(x, { id: 'x', chiave: 'x', sk: 'x', etichetta: 'x', ripiego: false }, Array.from({ length: tot }, (_, k) => k < giuste ? { ok: true } : { ok: false, caso: k < giuste + ill ? 'illusione_competenza' : undefined }), g);
    });
    if (r.n === r.ver.length) { confrontabili++; if (Math.abs(x.s - r.s) <= .02 * r.s) uguali++; }
  }
  // IC95% per gruppi (bootstrap sui concetti): le risposte dello stesso concetto si somigliano, contarle come indipendenti stringerebbe troppo
  let seme = 11; const caso = () => { seme = seme + 0x6D2B79F5 | 0; let t = Math.imul(seme ^ seme >>> 15, 1 | seme); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const conta = z => z.reduce(([a, b], c) => c.v.reduce(([p, q], [g, t]) => [p + g, q + t], [a, b]), [0, 0]);
  const riga = k => { const z = dati[k], [g, t] = conta(z), n = z.length; if (!t) return { nome: REG[k], k, concetti: 0, risposte: 0 };
    const b = Array.from({ length: 2000 }, () => { const [p, q] = conta(Array.from({ length: n }, () => z[Math.floor(caso() * n)])); return p / q; }).sort((p, q) => p - q);
    // Wilson: con tutto giusto (o pochi concetti) il bootstrap darebbe 100–100%. Si tiene il limite più prudente dei due
    const p = g / t, w = 1.96, c = 1 + w * w / t, m0 = (p + w * w / (2 * t)) / c, d = w * Math.sqrt(p * (1 - p) / t + w * w / (4 * t * t)) / c;
    return { nome: REG[k], k, concetti: n, risposte: t, giuste: p, da: Math.min(b[50], m0 - d), a: Math.max(b[1949], m0 + d) }; };
  const righe = Object.keys(dati).map(riga), f = righe[0];
  const esito = !f.risposte ? 'NON DECIDE: nessun concetto con questa storia' : f.concetti < 20 ? 'NON DECIDE: meno di 20 concetti' : f.giuste < .8 ? (f.a < .8 ? 'NON PASSA' : 'NON DECIDE: sotto l’80%, ma i dati sono pochi') : f.da > .7 ? 'PASSA' : 'NON DECIDE: i dati sono pochi';
  return { concetti, storie, verifiche, uguali, confrontabili, righe, esito };
}
const pagina = `<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Soglie: forse lo sai</title>
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<style>:root{color-scheme:light dark}body{font:17px/1.5 system-ui,sans-serif;max-width:42rem;margin:0 auto;padding:1.25rem}h1{font-size:1.4rem}input,button{font:inherit;min-height:44px}pre{white-space:pre-wrap;overflow-wrap:anywhere;padding:1rem;border:1px solid;border-radius:.5rem}</style></head><body>
<h1>«Forse lo sai»: la regola regge sui tuoi dati?</h1><p>Scegli il backup dell’app (calendario-backup-….json). Il file resta su questo dispositivo: la pagina non può usare la rete. Escono solo numeri, senza titoli né domande.</p>
<p><label>Backup <input type="file" id="f" accept=".json,application/json"></label></p><pre id="o" role="status">Nessun file scelto.</pre><button type="button" id="c" hidden>Copia i numeri</button>
<script>${js('src/07-fsrs.ts')}
${js('src/su-richiesta/07-concetti.ts')}
const soglie=${soglie};
const pc=x=>(100*x).toFixed(0)+'%',o=document.getElementById('o'),c=document.getElementById('c');
const scrivi=r=>'Esito: '+r.esito+'\\n\\nConcetti verificati: '+r.concetti+' (con almeno 2 giorni di verifica: '+r.storie+')\\nVerifiche: '+r.verifiche+'\\nStoria rifatta uguale all’app: '+r.uguali+' su '+r.confrontabili+'\\n\\n'+r.righe.map(x=>x.nome+': '+(x.risposte?pc(x.giuste)+' giuste (IC95% '+pc(x.da)+'–'+pc(x.a)+'), '+x.risposte+' risposte, '+x.concetti+' concetti':'nessun dato')).join('\\n')+'\\n\\nSoglia scritta prima: almeno 80% giuste, limite basso sopra il 70%, almeno 20 concetti.';
document.getElementById('f').onchange=async e=>{const f=e.target.files[0];if(!f)return;o.textContent='Leggo…';try{o.textContent=scrivi(soglie(await f.text()));c.hidden=false}catch(x){o.textContent='Non riesco a leggere il file: '+x.message;c.hidden=true}};
c.onclick=async()=>{try{await navigator.clipboard.writeText(o.textContent);c.textContent='Copiato'}catch(_){getSelection().selectAllChildren(o)}};
</script></body></html>`;
fs.writeFileSync(process.argv[2] || 'soglie.html', pagina); console.log('scritto', process.argv[2] || 'soglie.html', Buffer.byteLength(pagina), 'byte');
