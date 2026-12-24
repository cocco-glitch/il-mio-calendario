"""24/12/2026: «Carte sostituite», l'ordine in cui si rimettono non conta (rilievo di D su 7241529d: una carta tornava coi voti di un'altra).
Catene di carte tutte simili fra loro, da 3 a 12, IT ed EN, lette in ordine di id come dopo una riapertura: tutte le permutazioni fino a 6 carte, 60 ordini con seme fisso per quelle più lunghe,
«Annulla» in un terzo dei passi. Alla fine ogni carta ha i suoi voti, nessuno perso e nessuno in due carte. Sul codice di prima: 337 ordini sbagliati su 364. Il resto sta in carte_sostituite.py."""
import json
from playwright.sync_api import sync_playwright
from comune_sostituite import RIAPRI, esito, nuovo, ok, ora
ORDINI = r"""async ([veri, tutte]) => { const copia = () => JSON.stringify([...Stato.rec]), era = copia(), torna = x => { Stato.rec.clear(); for (const [k, v] of JSON.parse(x)) Stato.rec.set(k, v); };
  const nomi = Object.keys(veri).slice(0, -1), perm = l => l.length < 2 ? [l] : l.flatMap((x, i) => perm([...l.slice(0, i), ...l.slice(i + 1)]).map(y => [x, ...y])); let a = 7; const c = () => (a = a * 48271 % 2147483647) / 2147483647;
  const giri = tutte ? perm(nomi) : Array.from({ length: 60 }, () => nomi.map(x => [c(), x]).sort((x, y) => x[0] - y[0]).map(x => x[1])), foto = () => JSON.stringify(Object.keys(veri).map(f => { const m = Stato.rec.get('mem-cr-' + G.di(f).id); return [f, !!G.di(f).deleted, m.log.map(x => x[0]), m.n, m.due]; }));
  let male = 0, primo = null; for (const [q, giro] of giri.entries()) { torna(era); let no = '';
    for (const [k, f] of giro.entries()) { const prendi = () => ImportaCarte.tolte().find(t => t.c.f === f); if (!prendi()) { no = 'manca ' + f; break; }
      if ((q + k) % 3 === 0) { const p = foto(), an = await ImportaCarte.rimetti(prendi()); await an(); if (foto() !== p) { no = '«Annulla» ' + f; break; } } await ImportaCarte.rimetti(prendi()); }
    if (!no) for (const [f, v] of Object.entries(veri)) { const m = Stato.rec.get('mem-cr-' + G.di(f).id); if (G.di(f).deleted || JSON.stringify(m.log.map(x => x[0])) !== JSON.stringify(v) || m.n !== v.length) { no = f + ' ha ' + m.log.map(x => x[0]) + ', suoi ' + v; break; } }
    if (!no && ImportaCarte.tolte().length) no = 'elenco non vuoto'; if (no) { male++; primo ||= giro.map(x => x.split(' ').pop()).join(' ') + ' → ' + no; } }
  return { giri: giri.length, male, primo }; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    # R3c: l'ordine non conta (B, D). Ogni voto ha il suo giorno: alla fine ogni carta ha i suoi giorni, nessuno perso, nessuno in due carte
    for tema, nomi in (('Which organ stores vitamin %s?', 'C B6 D K B1 B12 E A'.split()), ('Che cosa innerva il nervo %s?', 'I II III IV V VI VII VIII IX X XI XII'.split())):
        for lung in (3, 6, len(nomi)):
            q = nuovo(b); q.evaluate("() => G.mazzo('mz-n', 'Catena')"); veri = {}
            for i, x in enumerate(nomi[:lung]):
                ora(q, -3 * lung + 3 * i); f = tema % x; q.evaluate("([f, r]) => G.aggiungi('mz-n', f, r)", [f, 'Risposta ' + x]); veri[f] = []
                for g in range(1 + i % 2): ora(q, -3 * lung + 3 * i + g); veri[f].append(json.loads(q.evaluate("f => G.vota(f, 3)", f))[0])
            ora(q); q.evaluate(RIAPRI); r = q.evaluate(ORDINI, [veri, lung <= 6]); q.context.close()
            ok(r['giri'] == {3: 2, 6: 120}.get(lung, 60) and not r['male'], 'R3 «%s» × %d: %d ordini diversi, %d sbagliati %s' % (tema % '…', lung, r['giri'], r['male'], r['primo'] or ''))
    b.close()
esito()
