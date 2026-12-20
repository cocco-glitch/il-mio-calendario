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
  return { t, sess: t.slice(t.indexOf('La tua sessione'), t.indexOf('La tua sessione') + 260).replace(/\\n+/g, ' / '), esclusi, orfana: /Le attività escluse riportano il motivo/.test(t) && !esclusi,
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
    pg.wait_for_function("() => !document.getAnimations().some(a => a.playState === 'running')")
    pg.screenshot(path=os.path.join(os.environ.get('IMC_FOTO', '/tmp'), 'studia_ora_vuoto_A.png'))

    # B. Il piano ha lavoro oggi, ma «Restringi» sceglie una materia che non c'è oggi: lo dice e propone di togliere il filtro
    pg.evaluate(SEED, 0)
    r = foglio(pg)
    ok(r and not r['generico'] and not r['orfana'] and r['lavoro'] > 0, 'B0. con lavoro oggi la sessione elenca attività (nessuna regressione) · %s' % str(r and (r['sess'], r['lavoro'], r['orfana'], r['esclusi'])))
    pg.evaluate("""() => { const s = document.querySelector('select[aria-label="Materia della sessione"]');
      const o = document.createElement('option'); o.value = 'ZZ'; o.textContent = 'Altra'; s.append(o); s.value = 'ZZ'; s.dispatchEvent(new Event('change')); }""")
    r = pg.evaluate(LEGGI)
    ok(r and not r['generico'] and ('materia' in r['t'].lower() or 'filtro' in r['t'].lower()), 'B. filtro che lascia fuori tutto: lo dice · %s' % (r and r['sess']))
    ok(r and not r['orfana'], 'B. niente riga orfana sui motivi')

    # C. Tutto fatto fino a oggi (le voci di oggi segnate come fatte): lo dice
    pg.evaluate(SEED, 0)
    fatto = pg.evaluate("() => { const p = Studio.pkPiani().find(x => x.id === 'sv-piano'); const t = Studio.trovaSotto(p.giorni[0].voci[0].k); Studio.schedeDi(t.sub).forEach(x => Studio.segna(x.id, { fatta: true })); return Studio.stepFatto(t.sub.k, p); }")
    ok(fatto, 'C0. lo step di oggi risulta fatto (premessa del caso)')
    r = foglio(pg)
    ok(r and not r['generico'] and ('fatto' in r['t'].lower() or 'finito' in r['t'].lower()), 'C. tutto fatto fino a oggi: lo dice · %s' % (r and r['sess']))
    ok(r and not r['orfana'], 'C. niente riga orfana sui motivi')
    # A1. «Anticipa» apre lo studio della prossima voce; B1. «Togli il filtro» riporta il lavoro (verificati col clic)
    pg.evaluate(SEED, 2); foglio(pg)
    bt = pg.locator('.studia-sess .bottoni button').first
    ok(bt.inner_text().startswith('Anticipa') and bt.bounding_box()['height'] <= 48, 'A1. azione «Anticipa» su una riga (%s, %s px)' % (bt.inner_text(), round(bt.bounding_box()['height'])))
    bt.click(); pg.wait_for_selector('.foglio-sfondo h2', timeout=8000)
    ok(pg.locator('.foglio-sfondo button:has-text("Inizia a studiare")').count() == 1, 'A1. «Anticipa» apre «Inizia a studiare» della prossima voce')
    # D. Piano come B2 dello scout: solo settimana finale (voci speciali) più avanti, 1 unità fuori calendario, un libro caricato
    pg.evaluate("""() => { const g = d => ymd(piuGiorni(oggi(), d));
      Studio.importa({formato:'pacchetto-studio', tipo:'piano', id:'sv-piano', titolo:'Piano SV', aggiornato:g(0), giorniTeoria:0,
        nota:'Piano parziale. Attività fuori calendario (1): Il neurone · L1.',
        giorni:[2, 3].map(i => ({data:g(i), voci:[{k:'fin-' + i, t:'Settimana finale: quiz cumulativo + ripassi', min:60, speciale:true}]}))});
      Stato.salva({id:'lib-sv', type:'libro', updatedAt:Date.now(), nome:'Neuroscienze di prova', materia:'', pdf:[]}); }""")
    r = foglio(pg)
    ok(r and 'fuori calendario' in r['sess'] and 'allunga il tempo' in r['sess'], 'D. piano di B2: dice che 1 attività è fuori calendario · %s' % (r and r['sess']))
    az = pg.locator('.studia-sess .bottoni button')
    ok(az.count() >= 1 and 'Quiz su un capitolo del libro' in az.all_inner_texts(), 'D. almeno 1 azione che porta a studiare: %s' % az.all_inner_texts())
    pg.wait_for_function("() => !document.getAnimations().some(a => a.playState === 'running')")   # foglio fermo, per la foto
    pg.screenshot(path=os.path.join(os.environ.get('IMC_FOTO', '/tmp'), 'studia_ora_vuoto_D.png'))
    # D1. «Inizia» con niente da studiare: l'avviso dice lo stesso motivo
    pg.locator('.foglio-sfondo button:has-text("Inizia")').last.click()
    pg.wait_for_selector('.avviso', timeout=5000)
    av = pg.locator('.avviso').last.inner_text()
    ok('fuori calendario' in av, 'D1. l\'avviso di «Inizia» dice lo stesso motivo · %s' % av[:160])
    # D2. «Quiz su un capitolo del libro» apre il foglio dei quiz del libro
    pg.evaluate(APRI); pg.wait_for_selector('.studia-sess .bottoni button')
    pg.locator('.studia-sess .bottoni button:has-text("Quiz su un capitolo")').click()
    pg.wait_for_function("() => [...document.querySelectorAll('.foglio-sfondo')].some(f => !f.querySelector('.studia-sess'))", timeout=10000)
    tit = pg.evaluate("() => [...document.querySelectorAll('.foglio-sfondo')].filter(f => !f.querySelector('.studia-sess')).map(f => (f.querySelector('h2, .foglio-titolo') || f).textContent.slice(0, 80))")
    ok(len(tit) >= 1 and 'Neuroscienze di prova' in tit[0], 'D2. «Quiz su un capitolo del libro» apre il foglio dei quiz · %s' % tit)

    # E. Scout 4 (20/12): piano AI che inizia domani. «Anticipa …» chiudeva il foglio e diceva solo «Apri il dettaglio di questa
    #    attività…» (FontiStudioUI.daVoce cerca la voce tra gli step, dove le voci dei piani AI non stanno). Ora apre il menu
    #    della voce, lo stesso del ⋯ di Studio › Piano (MenuLungo.voce)
    pg.evaluate("""() => { const g = d => ymd(piuGiorni(oggi(), d));
      Studio.pkPiani().filter(p => p.id !== 'sv-ai').forEach(p => Studio.nascondiPiano(p.id, true));
      Studio.importa({formato:'pacchetto-studio', tipo:'piano', id:'sv-ai', titolo:'Piano AI SV', aggiornato:g(0), giorniTeoria:3,
        giorni:[1, 2].map(i => ({data:g(i), voci:[{k:'SVAI-' + i, t:'Il neurone ' + i, min:40, livelloCognitivo:1}]}))});
      document.querySelectorAll('.visore, .foglio-sfondo, .aiuto, .avviso').forEach(x => x.remove()); }""")
    ok(pg.evaluate("() => !Studio.trovaSotto('SVAI-1')"), 'E0. la voce del piano AI non è uno step (premessa del caso)')
    pg.evaluate(APRI); pg.wait_for_selector('.studia-sess .bottoni button')
    ant = pg.locator('.studia-sess .bottoni button:has-text("Anticipa")')
    ok(ant.count() == 1, 'E1. c\'è «Anticipa» per la prima voce del piano AI')
    ant.click()
    pg.wait_for_function("() => document.querySelector('.lungo-sfondo [role=menuitem], .lungo-sfondo button') || [...document.querySelectorAll('.avviso')].some(a => /Apri il dettaglio/.test(a.textContent))", timeout=5000)
    r = pg.evaluate("""() => ({ menu: [...document.querySelectorAll('.lungo-sfondo button')].map(b => b.textContent.trim()).filter(Boolean),
      vago: [...document.querySelectorAll('.avviso')].some(a => /Apri il dettaglio/.test(a.textContent)), sw: document.documentElement.scrollWidth })""")
    ok(r['menu'] and not r['vago'], 'E2. «Anticipa» apre le azioni della voce, non l\'avviso vago · %s' % r)
    ok(r['sw'] <= 360, 'E3. nessuno scorrimento orizzontale a 360 px (%s)' % r['sw'])
    pg.wait_for_function("() => !document.getAnimations().some(a => a.playState === 'running')")
    pg.screenshot(path=os.path.join(os.environ.get('IMC_FOTO', '/tmp'), 'studia_ora_vuoto_E.png'))
    pg.locator('.lungo-sfondo button:has-text("Sposta")').click()
    pg.wait_for_function("() => !document.querySelector('.studia-sess') && (document.querySelector('.foglio-sfondo, dialog[open], .visore'))", timeout=5000)
    r = pg.evaluate("() => [...document.querySelectorAll('.foglio-sfondo, dialog[open]')].map(f => (f.querySelector('h2, .foglio-titolo') || f).textContent.trim().slice(0, 60))")
    ok(len(r) >= 1, 'E4. scelta «Sposta», il foglio di Studia ora si chiude e si apre lo spostamento · %s' % r)
    # E5. Scout 5 (20/12): nel menu di una voce di domani «Flashcard» diceva «le carte da ripassare oggi», come se fossero quelle della voce.
    #     Il tasto apre il ripasso di oggi (tutte le carte): il sottotitolo resta solo sulle voci di oggi
    r = pg.evaluate("""() => { const g = d => ymd(piuGiorni(oggi(), d)), p = { id: 'sv-fc', giorni: [] };
      const sotto = d => { const gp = { data: g(d), voci: [] }, v = { k: 'SVFC-' + d, t: 'Unità', min: 30, livelloCognitivo: 2 };
        gp.voci.push(v); p.giorni.push(gp); return (MenuLungo.voce(v, p, gp).find(x => x && x.t === 'Flashcard') || {}).sotto ?? null; };
      return { oggi: sotto(0), domani: sotto(1) }; }""")
    ok(r['oggi'] == 'le carte da ripassare oggi' and not r['domani'], 'E5. «Flashcard» dice «oggi» solo sulle voci di oggi · %s' % r)
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
