"""19/12 (voce B3 dello scout D, ruolo C): «Studia ora» con un piano ma niente da fare oggi diceva solo
«Nessuna attività disponibile. Cambia ambito, metodo o durata.» e, sotto, «Le attività escluse riportano il motivo»
senza nessun motivo (nessuna attività esclusa). Ora dice perché: il piano inizia più avanti (con la data),
il filtro «Restringi» lascia fuori tutto, oppure è tutto fatto fino a oggi. La riga sui motivi compare solo se c'è
almeno un'attività esclusa. Misura di partenza (main ad995ba): 0 motivi su 3 casi, riga orfana in 3 casi su 3."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')  # passi veri del sito: le voci del piano li richiedono
err = []
def ok(c, m):
    print(('ok  ' if c else 'KO  ') + m)
    if not c: err.append(m)

# piano con 1 voce per giorno: fra `da` giorni (da > 0 = inizia più avanti), oppure oggi
SEED = """(da) => {
  const g = d => ymd(piuGiorni(oggi(), d)), ks = Studio.pkStep()[0].materie[0].sottostep.map(s => s.k);
  Studio.pkPiani().filter(p => p.id !== 'sv-piano').forEach(p => Studio.nascondiPiano(p.id, true));   // solo il piano della prova
  Studio.importa({formato:'pacchetto-studio', tipo:'piano', id:'sv-piano', titolo:'Piano SV', aggiornato:g(0), giorniTeoria:3,
    giorni:[0, 1, 2].map(i => ({data:g(da + i), voci:[{k:ks[i], t:'Unità ' + (i + 1), min:40}]}))});
  document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove()); }"""
APRI = "() => { document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove()); apriStudiaOra(); }"
LEGGI = """() => { const c = document.querySelector('.studia-sess'); if (!c) return null;
  const t = c.innerText, esclusi = c.querySelector('details summary.tenue')?.textContent || '';
  return { t, esclusi, orfana: /Le attività escluse riportano il motivo/.test(t) && !esclusi,
    lavoro: [...c.querySelectorAll('.widget-riga .nome')].filter(n => !/Richiamo|Pausa/.test(n.textContent)).length,
    generico: /Nessuna attività disponibile\\. Cambia ambito, metodo o durata\\./.test(t),
    sw: document.documentElement.scrollWidth }; }"""

def foglio(pg):
    pg.evaluate(APRI)
    pg.wait_for_selector('.studia-sess .gruppo-titolo')
    return pg.evaluate(LEGGI)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 360, 'height': 780})
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function('() => Studio.pkStep().length >= 3 && Studio.pkPiani().length >= 1', timeout=20000)
    pg.evaluate("() => { window.__aiutiAuto = false; }")

    # A. Il piano inizia fra 2 giorni: motivo con la data dell'inizio
    pg.evaluate(SEED, 2)
    inizio = pg.evaluate("() => fmt(piuGiorni(oggi(), 2), { day: 'numeric', month: 'long' })")
    r = foglio(pg)
    ok(r and not r['generico'] and 'inizia' in r['t'] and inizio in r['t'], 'A. piano che inizia più avanti: dice quando (%s) · %s' % (inizio, r and r['t'][:300]))
    ok(r and not r['orfana'], 'A. niente riga «Le attività escluse riportano il motivo» senza esclusi')
    ok(r and r['sw'] <= 360, 'A. nessuno scorrimento orizzontale a 360 px (%s)' % (r and r['sw']))
    pg.screenshot(path=os.path.join(os.environ.get('IMC_FOTO', '/tmp'), 'studia_ora_vuoto_A.png'))

    # B. Il piano ha lavoro oggi, ma «Restringi» sceglie una materia che non c'è oggi: lo dice e propone di togliere il filtro
    pg.evaluate(SEED, 0)
    r = foglio(pg)
    ok(r and not r['generico'] and not r['orfana'] and r['esclusi'] == '' and r['lavoro'] > 0, 'B0. con lavoro oggi la sessione elenca attività (nessuna regressione) · %s' % (r and r['t'][-200:]))
    pg.evaluate("""() => { const s = document.querySelector('select[aria-label="Materia della sessione"]');
      const o = document.createElement('option'); o.value = 'ZZ'; o.textContent = 'Altra'; s.append(o); s.value = 'ZZ'; s.dispatchEvent(new Event('change')); }""")
    r = pg.evaluate(LEGGI)
    ok(r and not r['generico'] and ('materia' in r['t'].lower() or 'filtro' in r['t'].lower()), 'B. filtro che lascia fuori tutto: lo dice · %s' % (r and r['t'][-300:]))
    ok(r and not r['orfana'], 'B. niente riga orfana sui motivi')

    # C. Tutto fatto fino a oggi (le voci di oggi segnate come fatte): lo dice
    pg.evaluate(SEED, 0)
    pg.evaluate("() => { const p = Studio.pkPiani().find(x => x.id === 'sv-piano'); Studio.segnaStepAMano(p.giorni[0].voci[0].k, p, true); }")
    r = foglio(pg)
    ok(r and not r['generico'] and ('fatto' in r['t'].lower() or 'finito' in r['t'].lower()), 'C. tutto fatto fino a oggi: lo dice · %s' % (r and r['t'][:300]))
    ok(r and not r['orfana'], 'C. niente riga orfana sui motivi')
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
