"""Lezione lunga divisa in parti: le frasi sui tagli si uniscono per parole uguali, non per orario (24/12/2026, rilievo di D).
Due parti hanno 8 s in comune. Il riconoscitore sbaglia gli orari: con ±1 s, prima si perdevano 215 parole e se ne ripetevano 443 su 600 tagli.
Lezioni finte a caso (seme fisso; SEME per altri), parole italiane d'uso e parole inventate, spezzate in frasi diverse nei due ascolti; si usa Lezioni.unisci vera.
Parole sentite diverse nei due ascolti: contano una persa e una in più, quindi si guarda quante parole sono in più o in meno nel totale.
Gli orari veri di Groq non li abbiamo misurati: qui si va fino a ±2 s."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
srv, BASE = servi(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); URL = ruolo_url(BASE + 'index.html', 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
PROVA = r"""([seme, tagli, err, div, ripete, vuoto]) => { const rnd = () => (seme = (seme * 1103515245 + 12345) % 2147483648) / 2147483648, F = 'di il la che e a un per in non è si'.split(' ');
  const V = Array.from({ length: 1500 }, () => Array.from({ length: 2 + Math.floor(rnd() * 3) }, () => 'bcdfglmnprstv'[Math.floor(rnd() * 13)] + 'aeio'[Math.floor(rnd() * 4)]).join('')), parola = () => rnd() < .42 ? F[Math.floor(rnd() * 12)] : V[Math.floor(1500 * rnd() ** 2)];
  const w = y => y.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '');
  const lezione = () => { const o = []; let t = .3; const di = x => { const d = .2 + rnd() * .35; o.push({ w: x, s: t, e: t + d }); t += d; }; while (t < 90) { if (vuoto && t > 38 && t < 50) { t = 50; continue; } if (ripete && o.length > 30 && rnd() < .04) o.slice(-4 - Math.floor(rnd() * 8)).map(x => x.w).forEach(di); else { di(parola()); if (rnd() < .06) t += rnd() * 1.2; } } return o; };
  const ascolta = (l, da, a) => { const p = l.filter(x => x.s >= da - .05 && x.e <= a + .05), o = []; for (let i = 0; i < p.length;) { const g = p.slice(i, i + 4 + Math.floor(rnd() * 14)); i += g.length; const dx = () => (rnd() * 2 - 1) * err, s = Math.max(da, g[0].s + dx());
    o.push({ s, e: Math.max(s + .2, g.at(-1).e + dx()), t: g.map((x, k) => { const y = rnd() < div ? parola() : x.w; return k ? y : y[0].toUpperCase() + y.slice(1); }).join(' ') + '.' }); } return o; };
  const comuni = (a, b) => { let p = new Uint16Array(b.length + 1); for (const x of a) { const q = new Uint16Array(b.length + 1); for (let j = 0; j < b.length; j++) q[j + 1] = x === b[j] ? p[j] + 1 : Math.max(p[j + 1], q[j]); p = q; } return p[b.length]; };
  let perse = 0, doppie = 0, spezzate = 0; for (let c = 0; c < tagli; c++) { const l = lezione(), a = ascolta(l, 0, 48), b = ascolta(l, 40, 90); Lezioni.unisci(a, b, 40); const tutte = [...a, ...b].flatMap(x => x.t.split(/\s+/).map(w)).filter(Boolean), vere = l.filter(x => x.e <= 90.05).map(x => x.w), n = comuni(vere, tutte);
    perse += vere.length - n; doppie += tutte.length - n; if (!/[.]$/.test(a.at(-1).t)) spezzate++; } return [perse, doppie, spezzate]; }"""
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(); pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate("() => caricaChunk('lezioni-audio.js', () => typeof Lezioni !== 'undefined')"); seme = int(os.environ.get('SEME', 777))
    for m, e, d, r in (('orari esatti', 0, 0, 0), ('orari ±0,3 s', .3, 0, 0), ('orari ±1 s', 1, 0, 0), ('orari ±2 s', 2, 0, 0), ('±1 s e frasi ripetute', 1, 0, 1)):
        v = pg.evaluate(PROVA, [seme, 600, e, d, r, 0]); ok(v[0] + v[1] <= 2 and v[2] <= 60, '%s: parole perse %d, doppie %d su 600 tagli; frasi lasciate a metà %d' % (m, *v))
    for m, e, d, r in (('±0,3 s e 3% di parole diverse', .3, .03, 0), ('±1 s, 3% diverse, frasi ripetute', 1, .03, 1), ('±1 s, 10% diverse, frasi ripetute', 1, .1, 1)):
        v = pg.evaluate(PROVA, [seme, 600, e, d, r, 0]); ok(abs(v[1] - v[0]) <= 150, '%s: parole in più o in meno %+d su 600 tagli' % (m, v[1] - v[0]))
    v = pg.evaluate(PROVA, [seme, 600, .3, 0, 0, 1]); ok(v[0] + v[1] <= 12, 'silenzio sul taglio: perse %d, doppie %d' % tuple(v[:2]))
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
