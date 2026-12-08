"""R22 U-147 (08/12): le serie ricorrenti partivano sempre dal primo giorno e srotolavano ogni data fino alla finestra
richiesta (Oggi coi dati grandi: 224 ms). Ora, senza `count`, la serie parte vicino alla finestra.
Controlli:
1. equivalenza: per 400 serie e finestre casuali (D/W/W con giorni/M/Y, intervalli, until, count, exdate, durate lunghe)
   le occorrenze sono identiche a quelle dell'algoritmo di prima (copiato qui come riferimento);
2. una serie giornaliera iniziata 10 anni fa compare oggi (prima il tetto di 3000 passi la fermava dopo ~8 anni);
3. lavoro: per una serie iniziata 5 anni fa, la finestra di oggi chiede al generatore poche date, non migliaia."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# Riferimento: dateSerie e occorrenze come erano prima di U-147 (src/03-modello.ts, v0.85.0), senza il tetto di 3000 passi
# (serve il risultato «vero» anche per le serie lunghe)
RIF = r"""
function* rifSerie(inizio, rr) {
  const intervallo = Math.max(1, rr.interval || 1), fino = rr.until ? piuGiorni(daYmd(rr.until), 1) : null;
  let emesse = 0; const H = inizio.getHours(), M = inizio.getMinutes();
  const emetti = function* (d) { if (fino && d >= fino) return; if (rr.count && emesse >= rr.count) return; emesse++; yield d; };
  const finita = (d) => (fino != null && d >= fino) || (rr.count != null && rr.count > 0 && emesse >= rr.count);
  if (rr.freq === 'W' && rr.byday && rr.byday.length) {
    const giorni = rr.byday.slice().sort((a, b) => a - b); let sett = lunedi(inizio);
    for (let i = 0; i < 20000; i++) { for (const g of giorni) { const d = piuGiorni(sett, g); d.setHours(H, M, 0, 0); if (d < inizio) continue; if (finita(d)) return; yield* emetti(d); } sett = piuGiorni(sett, 7 * intervallo); }
    return;
  }
  for (let i = 0; i < 20000; i++) {
    let d;
    if (rr.freq === 'D') d = piuGiorni(inizio, i * intervallo);
    else if (rr.freq === 'W') d = piuGiorni(inizio, i * 7 * intervallo);
    else if (rr.freq === 'M') { d = new Date(inizio.getFullYear(), inizio.getMonth() + i * intervallo, inizio.getDate(), H, M); if (d.getDate() !== inizio.getDate()) continue; }
    else { d = new Date(inizio.getFullYear() + i * intervallo, inizio.getMonth(), inizio.getDate(), H, M); if (d.getMonth() !== inizio.getMonth()) continue; }
    if (finita(d)) return; yield* emetti(d);
  }
}
function rifOcc(ev, da, a) {
  const inizio = daDt(ev.inizio), durata = Math.max(0, daDt(ev.fine).getTime() - inizio.getTime()), out = [], esclusi = new Set(ev.exdate || []);
  for (const d of rifSerie(inizio, ev.rrule)) { if (d >= a) break; const fine = new Date(d.getTime() + durata); if (fine < da) continue; const k = ymd(d); if (esclusi.has(k)) continue; out.push(k + ' ' + d.getHours() + ':' + d.getMinutes()); }
  return out;
}
"""
CONFRONTA = RIF + r"""
(() => {
  let seme = 12345; const r = () => (seme = (seme * 1103515245 + 12345) % 2147483648) / 2147483648, int = (a, b) => a + Math.floor(r() * (b - a + 1));
  const diversi = [];
  for (let n = 0; n < 400; n++) {
    const freq = ['D', 'W', 'M', 'Y'][int(0, 3)], ini = new Date(2014 + int(0, 12), int(0, 11), int(1, 31), int(0, 23), int(0, 3) * 15);
    const rr = { freq, interval: int(1, 4) };
    if (freq === 'W' && r() < 0.5) rr.byday = [...new Set([int(0, 6), int(0, 6), int(0, 6)])];
    if (r() < 0.25) rr.until = ymd(piuGiorni(ini, int(10, 4000)));
    if (r() < 0.2) rr.count = int(1, 300);
    const durMin = r() < 0.2 ? int(1, 5) * 1440 + int(0, 600) : int(15, 240);
    const fine = new Date(ini.getTime() + durMin * 60000);
    const ev = { id: 'x' + n, type: 'evento', titolo: 'T', inizio: dtStr(ini), fine: dtStr(fine), rrule: rr, exdate: r() < 0.3 ? [ymd(piuGiorni(ini, int(0, 900)))] : [] };
    const da = new Date(2015 + int(0, 13), int(0, 11), int(1, 28)), a = piuGiorni(da, int(1, 45));
    const nuove = occorrenze(ev, da, a).map(o => o.chiave + ' ' + o.inizio.getHours() + ':' + o.inizio.getMinutes()), vecchie = rifOcc(ev, da, a);
    if (JSON.stringify(nuove) !== JSON.stringify(vecchie)) diversi.push({ rr, inizio: ev.inizio, fine: ev.fine, da: ymd(da), a: ymd(a), nuove: nuove.slice(0, 4), vecchie: vecchie.slice(0, 4) });
  }
  return diversi;
})()
"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    ok(pg.evaluate("typeof dtStr === 'function' && typeof occorrenze === 'function'"), 'premessa: funzioni delle ricorrenze raggiungibili')
    diversi = pg.evaluate(CONFRONTA)
    ok(not diversi, 'equivalenza su 400 serie e finestre casuali, ora legale compresa (diverse: %d; prima: %s)' % (len(diversi), diversi[:1]))
    # serie giornaliera iniziata 10 anni fa: oggi c'è
    r = pg.evaluate("""() => { const ini = piuGiorni(oggi(), -3650); ini.setHours(9, 0, 0, 0); const f = new Date(ini.getTime() + 3600000);
      const ev = { id: 'lunga', type: 'evento', titolo: 'Lunga', inizio: dtStr(ini), fine: dtStr(f), rrule: { freq: 'D', interval: 1 }, exdate: [] };
      return occorrenze(ev, inizioGiorno(oggi()), piuGiorni(inizioGiorno(oggi()), 1)).length; }""")
    ok(r == 1, 'una serie giornaliera iniziata 10 anni fa compare oggi (%d occorrenze; prima 0 per il tetto di 3000 passi)' % r)
    # lavoro: date chieste al generatore per la finestra di oggi, serie giornaliera di 5 anni
    n = pg.evaluate("""() => { const ini = piuGiorni(oggi(), -1826); ini.setHours(9, 0, 0, 0); let k = 0;
      for (const d of dateSerie(ini, { freq: 'D', interval: 1 }, inizioGiorno(oggi()))) { k++; if (d >= piuGiorni(inizioGiorno(oggi()), 1)) break; }
      return k; }""")
    ok(n <= 5, 'serie di 5 anni: per oggi il generatore produce %d date (prima ~1827)' % n)
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
