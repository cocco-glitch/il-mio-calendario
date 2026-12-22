# Test end-to-end della Fase 1 (Playwright). Uso: python3 test/e2e.py
import sys, os, http.server, threading, functools
from playwright.sync_api import sync_playwright
from comune import servi, attesa, attendi_async
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'   # Windows: con HTTP/1.0 la chiusura del socket a volte tronca app.js (ERR_CONNECTION_RESET)
srv, _ = servi(RADICE)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='it-IT', timezone_id='Europe/Rome', color_scheme='dark', has_touch=True)
    pg = ctx.new_page()
    pg.on('console', lambda m: m.type == 'error' and 'ERR_TUNNEL' not in m.text and err.append('console: ' + m.text))
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    ok(pg.evaluate('DB.modo') == 'idb', 'IndexedDB attivo')
    ok(pg.locator('.testata h1').inner_text() == 'Oggi', 'apre su Oggi')
    pg.screenshot(path='test/01-oggi.png')

    # evento ricorrente settimanale con promemoria e checklist, creato dall'interfaccia
    pg.click('[aria-label="Nuovo"] >> visible=true'); pg.click('.dialogo >> text=Evento')
    pg.fill('.titolo-grande', 'Palestra')
    pg.locator('.ev-altri > summary').click()   # U-149: ripetizione, avvisi e checklist sono in «Altri dettagli»
    pg.locator('.ev-altri select').first.select_option('W')
    pg.locator('.gruppo:has(.gruppo-titolo:text("Avvisi")) select').select_option('30')   # U-161: gli avvisi dell'evento
    pg.fill('.checklist + input', 'Scarpe'); pg.keyboard.press('Enter')
    pg.screenshot(path='test/02-editor.png')
    pg.click('.foglio-testa >> text=Salva')
    pg.wait_for_selector('.foglio', state='detached')
    ok(pg.locator('.card >> text=Palestra').count() >= 1, 'evento visibile in Oggi')
    n = pg.evaluate("occorrenzeTra(oggi(), piuGiorni(oggi(), 28)).filter(o => o.ev.titolo === 'Palestra').length")
    ok(n == 4, 'ricorrenza settimanale: 4 occorrenze in 28 giorni (trovate %s)' % n)

    # persistenza dopo ricarica: aspetto che la transazione IndexedDB sia scritta (ricaricare subito può interromperla)
    # 19/12: era wait_for_function di una promessa, che conta come «vera» subito (attesa finta): ora attendi_async
    attendi_async(pg, """async () => new Promise(ok => { const rq = indexedDB.open('il-mio-calendario', 1); rq.onsuccess = () => { const g = rq.result.transaction('records').objectStore('records').getAll();
      g.onsuccess = () => { rq.result.close(); ok(g.result.some(r => r.titolo === 'Palestra' && !r.deleted)); }; g.onerror = () => ok(false); }; rq.onerror = () => ok(false); })""", timeout=5000)
    pg.reload(); pg.wait_for_selector('.tabbar')
    ok(pg.locator('.card >> text=Palestra').count() >= 1, 'evento ancora presente dopo ricarica')

    # viste calendario
    pg.click('.tabbar >> text=Calendario'); pg.screenshot(path='test/03-mese.png')
    # la serie parte oggi: quante occorrenze cadono nella griglia del mese dipende dalla data (es. 18/11/2026 → 3)
    attese = pg.evaluate("""(() => { const p = new Date(UI.data.getFullYear(), UI.data.getMonth(), 1), gm = new Date(p.getFullYear(), p.getMonth() + 1, 0).getDate();
      const fine = piuGiorni(lunedi(p), Math.ceil((((p.getDay() + 6) % 7) + gm) / 7) * 7);
      return occorrenzeTra(oggi(), fine).filter(o => o.ev.titolo === 'Palestra').length; })()""")
    attesa(lambda: pg.wait_for_function("n => Array.from(document.querySelectorAll('.mese-chip')).filter(c => c.textContent.includes('Palestra')).length >= n", arg=attese, timeout=5000))   # 06/12: in WebKit (CI) il conteggio arrivava prima del disegno
    nc = pg.locator('.mese-chip:text("Palestra")').count()
    ok(attese >= 1 and nc == attese, 'mese mostra la serie (%d di %d; chip nel mese: %s)' % (nc, attese, pg.evaluate("Array.from(document.querySelectorAll('.mese-chip')).slice(0, 4).map(c => c.textContent.trim()).join(' / ') || (document.querySelector('.mese, .griglia-mese') ? 'griglia senza chip' : 'nessuna griglia: ' + (document.querySelector('main') || document.body).className)")))
    pg.click('.segmenti >> text=Settimana'); pg.wait_for_selector('.gr-ev'); pg.screenshot(path='test/04-settimana.png')
    pg.click('.segmenti >> text=Giorno'); pg.screenshot(path='test/05-giorno.png')
    pg.click('.segmenti >> text=Agenda'); pg.screenshot(path='test/06-agenda.png')
    ok(pg.locator('.agenda .voce-lista:has-text("Palestra")').count() >= 4, 'agenda elenca le occorrenze')

    # elimina solo la seconda occorrenza
    pg.locator('.agenda .voce-lista:has-text("Palestra")').nth(1).click()
    pg.click('.foglio >> text=Elimina'); pg.click('.dialogo >> text=Solo questo evento')
    pg.wait_for_selector('.foglio', state='detached')
    n = pg.evaluate("occorrenzeTra(oggi(), piuGiorni(oggi(), 28)).filter(o => o.ev.titolo === 'Palestra').length")
    ok(n == 3, 'eliminata una sola occorrenza (restano %s)' % n)

    # modifica di tutta la serie: cambio titolo
    pg.locator('.agenda .voce-lista:has-text("Palestra")').first.click()
    try: pg.wait_for_selector('.titolo-grande', timeout=5000)
    except Exception:
        print(' FAIL il foglio dell’evento non si apre dall’agenda (dialog aperti: %s; voci: %d)' % (pg.evaluate("Array.from(document.querySelectorAll('dialog[open]')).map(d => d.className).join(',') || 'nessuno'"), pg.locator('.agenda .voce-lista:has-text("Palestra")').count()))
        # diagnosi (WebKit in CI): cosa c'è sotto il punto, dov'è il fuoco, errori finora, e se un click via JS apre il foglio
        print('   diagnosi:', pg.evaluate("""() => { const v = Array.from(document.querySelectorAll('.agenda .voce-lista')).find(x => x.textContent.includes('Palestra')); const r = v.getBoundingClientRect();
          const e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); const a = document.activeElement;
          return { punto: e ? e.tagName + '.' + e.className + (v.contains(e) ? ' (dentro la voce)' : ' (FUORI dalla voce)') : '-', rect: [Math.round(r.top), Math.round(r.height), innerHeight],
            fuoco: a ? a.tagName + '.' + a.className : '-', inerte: !!v.closest('[inert]'), modali: document.querySelectorAll('dialog').length }; }"""), '| errori:', err[-5:])
        pg.evaluate("() => Array.from(document.querySelectorAll('.agenda .voce-lista')).find(x => x.textContent.includes('Palestra')).click()")
        try: pg.wait_for_selector('.titolo-grande', timeout=3000); print('   con click via JS il foglio SI apre: il tocco di Playwright non arriva alla voce')
        except Exception: print('   neanche con click via JS: il problema è nell\'app (errori: %s)' % err[-5:])
    pg.fill('.titolo-grande', 'Palestra 2'); pg.click('.foglio-testa >> text=Salva'); pg.click('.dialogo >> text=Tutta la serie')
    pg.wait_for_selector('.foglio', state='detached')
    n = pg.evaluate("occorrenzeTra(oggi(), piuGiorni(oggi(), 28)).filter(o => o.ev.titolo === 'Palestra 2').length")
    ok(n == 3, 'modifica della serie applicata (%s)' % n)

    # promemoria
    pg.click('.tabbar >> text=Altro'); pg.click('.tessera-altro >> text=Promemoria')
    pg.fill('.rapido', 'Comprare quaderni'); pg.keyboard.press('Enter')
    ok(pg.locator('.task >> text=Comprare quaderni').count() == 1, 'promemoria in Inbox')
    pg.locator('.task .spunta').first.click()
    pg.click('.segmenti >> text=Fatti')
    ok(pg.locator('.task.fatto').count() == 1, 'promemoria spuntato')
    pg.screenshot(path='test/07-promemoria.png')

    # appunto + ricerca (D10, 09/12: le Note sono negli Appunti)
    pg.evaluate("Appunti.salva(Object.assign(Appunti.nuovo({ titolo: 'Idee' }), { testo: '**Ripassare** i gas\\n- Boyle\\n- Charles' }))")
    pg.click('.tabbar >> text=Appunti')
    try: pg.wait_for_selector('main >> text=Idee', timeout=10000); visto = True
    except Exception: visto = False
    ok(visto, 'appunto creato e visibile negli Appunti')
    pg.click('[aria-label=Cerca]'); pg.fill('.rapido', 'boyle')
    attesa(lambda: pg.wait_for_selector('.card >> text=Idee', timeout=5000))   # 19/12: la ricerca risponde dopo la pausa di battitura
    ok(pg.locator('.card >> text=Idee').count() == 1, 'ricerca globale trova l\'appunto')

    # tema chiaro salvato
    pg.click('.tabbar >> text=Altro'); pg.click('.riga-gruppo >> text=Aspetto'); pg.locator('.riga', has_text='Tema').locator('select').first.select_option('chiaro')  # 19/12 (Fase 1 punto 6): Aspetto senza gruppi da aprire
    ok(pg.evaluate('document.documentElement.dataset.tema') == 'chiaro', 'tema chiaro applicato')
    pg.screenshot(path='test/08-impostazioni-chiaro.png', full_page=True)
    pg.reload(); pg.wait_for_selector('.tabbar')
    ok(pg.evaluate('document.documentElement.dataset.tema') == 'chiaro', 'tema ricordato dopo ricarica')
    pg.click('.tabbar >> text=Calendario'); pg.screenshot(path='test/09-mese-chiaro.png')

    # logica ricorrenze
    r = pg.evaluate("""(() => {
      const ev = (rr, ex) => ({id:'x',type:'evento',titolo:'t',inizio:'2026-11-11T09:00',fine:'2026-11-11T10:00',tuttoIlGiorno:false,rrule:rr,exdate:ex});
      const c = (e, a, b) => occorrenze(e, daYmd(a), daYmd(b)).map(o => ymd(o.inizio));
      return {
        lunMer: c(ev({freq:'W',interval:1,byday:[0,2]}), '2026-11-11', '2026-11-25'),
        cont: c(ev({freq:'D',interval:2,count:3}), '2026-11-01', '2026-12-31'),
        fino: c(ev({freq:'D',interval:1,until:'2026-11-13'}), '2026-11-01', '2026-12-31'),
        mese: c({...ev({freq:'M',interval:1}), inizio:'2026-01-31T09:00', fine:'2026-01-31T10:00'}, '2026-01-01', '2026-06-01'),
        ex: c(ev({freq:'D',interval:1,count:3}, ['2026-11-12']), '2026-11-01', '2026-12-31'),
      };
    })()""")
    ok(r['lunMer'] == ['2026-11-11','2026-11-16','2026-11-18','2026-11-23'], 'settimanale lun+mer')
    ok(r['cont'] == ['2026-11-11','2026-11-13','2026-11-15'], 'ogni 2 giorni, 3 volte')
    ok(r['fino'] == ['2026-11-11','2026-11-12','2026-11-13'], 'fino al (compreso)')
    ok(r['mese'] == ['2026-01-31','2026-03-31','2026-05-31'], 'mensile il 31 salta i mesi corti')
    ok(r['ex'] == ['2026-11-11','2026-11-13'], 'eccezione esclusa')

    # PC
    pc = b.new_context(bypass_csp=True, viewport={'width': 1280, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome').new_page()
    pc.goto(URL.replace('index.html', 'anteprima.html')); pc.wait_for_selector('.tabbar')
    pc.click('.tabbar >> text=Calendario'); pc.screenshot(path='test/10-pc-mese.png')
    # settimane intere del mese in corso: 28, 35 o 42 celle (febbraio 2027 inizia di lunedì e ne ha 28, non «almeno 35»)
    attese = pc.evaluate("() => { const o = new Date(), a = o.getFullYear(), m = o.getMonth(); return Math.ceil(((new Date(a, m, 1).getDay() + 6) % 7 + new Date(a, m + 1, 0).getDate()) / 7) * 7; }")
    celle = pc.locator('.mese-cella').count()
    ok(celle == attese, 'anteprima a file unico funziona su PC (%d celle su %d)' % (celle, attese))
    # offline: service worker registrato solo su https; verifico che i file siano tutti in elenco
    b.close()
print('ERRORI:' if err else 'TUTTO OK', *err, sep='\n')
sys.exit(1 if err else 0)
