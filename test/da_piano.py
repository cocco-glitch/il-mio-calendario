"""B1 (26/12/2026): SessioneStudioUI.daPiano() senza parametro serve al layout di oggi («Oggi nomina la prima lezione del piano»). Il parametro facoltativo, aggiunto per il layout nuovo, non deve cambiarne la risposta.
Qui accanto c'è la copia ferma della funzione com'era sul sito il 26/12 (491e0406): 280 stati di tre piani finti, sette giorni diversi, stessa risposta. Se un giorno si cambia la regola DI PROPOSITO, si aggiorna la copia nello stesso commit, dicendo perché."""
from playwright.sync_api import sync_playwright
import json, sys
from comune import servi, ruolo_url, chiudi_rete
from comune_ricalcola import CREA
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
FERMA = """() => { window.__ferma = () => { const g = ymd(oggi()), l = Studio.pianiAttivi().filter(p => p.modo !== 'raffinamento' && !Studio.esamePassato(p)).flatMap(p => p.giorni.flatMap(y => y.voci.filter(v => !v.speciale && !v.isRipassoFSRS && !Studio.stepFatto(v.k, p))
      .map(v => { const d = Studio.dataVoce(v, y, p.id); return { v, g: y, p, spostata: d !== y.data, d, o: (d === g ? 0 : d < g ? 1 : 2) + d + (Studio.oraVoce(v, p.id) || '') }; })))
      .sort((a, b) => a.o < b.o ? -1 : +(a.o > b.o)), x = l[0], liv = y => y.v.livelloCognitivo || 0;
    return { n: l.filter(y => y.d <= g).length, x: x?.v.uid ? l.filter(y => y.p === x.p && y.v.uid === x.v.uid).sort((a, b) => liv(a) - liv(b) || (a.d < b.d ? -1 : +(a.d > b.d)))[0] : x }; }; }"""
GIRO = """() => { let s = 7; const caso = () => (s = s * 16807 % 2147483647) / 2147483647, f = r => JSON.stringify([r.n, r.x && [r.x.p.id, r.x.v.k, r.x.g.data, r.x.d, r.x.o, r.x.spostata]]), o = [];
  for (let i = 0; i < 40; i++) { o.push([f(__ferma()), f(SessioneStudioUI.daPiano())]); for (let j = 0; j < 4; j++) { const l = Studio.pianiAttivi(), p = l[Math.floor(caso() * l.length)], t = p.giorni.flatMap(g => g.voci).filter(v => !v.speciale), v = t[Math.floor(caso() * t.length)]; Studio.segnaStepAMano(v.k, p, !Studio.stepFatto(v.k, p)); } } return o; }"""
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome'); chiudi_rete(c, forza=True); g = c.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    g.clock.install(time='2027-01-11T09:20:00+01:00'); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar')
    for x in (['BIO', 'Biologia', 10, 16, {'gradino': 1}, 'ai-r1'], ['CHI', 'Chimica', 8, 16, {'gradino': 1}, 'ai-r2'], ['FIS', 'Fisica', 8, 16, {'gradino': 1}, 'ai-r3']): g.evaluate(CREA, x)
    g.evaluate('async () => { await caricaMotoreStudio(); await caricaControlliSessione(); }'); g.evaluate(FERMA); r = []
    for gg in ('09', '11', '13', '17', '22', '26', '28'): g.clock.set_system_time('2027-01-%sT09:20:00+01:00' % gg); r += g.evaluate(GIRO)
    div = [x for x in r if x[0] != x[1]]; ok(len(r) == 280 and not div, 'B1 senza parametro la risposta è quella di prima in %d stati su %d' % (len(r) - len(div), len(r)), div[:3])
    ok(len({x[0] for x in r}) > 50 and any(json.loads(x[0])[1] is None for x in r) , 'B1 gli stati sono diversi davvero: %d risposte distinte, anche «non manca niente»' % len({x[0] for x in r}), len({x[0] for x in r}))
    b.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\nFALLITI: %d %s' % (len(err), err)); sys.exit(1 if err else 0)
