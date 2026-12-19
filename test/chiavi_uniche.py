"""U-113 parte M (R16, 06/12/2026): UNA sola interfaccia per le chiavi AI, IA.campoChiave(p).
In Altro › Spiegazioni AI (Groq e Gemini dal 13/12) e nella guida del foglio «Genera quiz in app» (Groq, Gemini) ogni fornitore ha
lo stesso componente: riga apribile, campo con aria-label «Chiave X», Incolla/Salva/Prova con aria-label «… chiave X»,
stessa struttura, nessun campo o «Prova» fuori dal componente (niente doppioni). «Prova» offline dice «Sei offline» per
ciascuno. Comportamenti conservati: copia su Drive proposta solo dopo il Salva di una chiave Groq valida, «Incolla» dagli
appunti con ripiego, avviso di formato. Regola menu: a schermata appena aperta al massimo 5 pulsanti visibili; a 360 px
niente scorrimento laterale nemmeno con tutti i fornitori aperti."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

NOMI = {'groq': 'Groq', 'gemini': 'Gemini'}   # 13/12: Requesty e Cohere ritirati
# chiavi finte, mai vere: servono solo a riempire i campi
FINTE = {'groq': 'gsk_' + 'x' * 48, 'gemini': 'AIza' + 'y' * 35}
COMPONENTI = """(radice) => { const r = document.querySelector(radice); if (!r) return null;
  const vis = e => { const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0 && e.checkVisibility(); };
  const comp = [...r.querySelectorAll('details.chiave-ai:not(.chiave-claude)')].map(d => ({
    nome: (d.querySelector(':scope > summary') || {}).firstChild?.textContent || '',
    campo: [...d.querySelectorAll('input')].map(i => i.getAttribute('aria-label')),
    bottoni: [...d.querySelectorAll(':scope > .bottoni > button')].map(b => b.getAttribute('aria-label')),
    testi: [...d.querySelectorAll(':scope > .bottoni > button')].map(b => b.textContent.trim()),
    firma: [...d.children].map(c => c.tagName + '.' + c.className).join(' '),
    esito: !!d.querySelector('[aria-live]') }));
  const fuori = [...r.querySelectorAll('input[type=text], input[type=password], button')].filter(e => !e.closest('details.chiave-ai'))
    .filter(e => /^chiave /i.test(e.getAttribute('aria-label') || '') || /^(Prova|Salva|Incolla chiave)$/.test(e.textContent.trim())).length;
  const visibili = [...r.querySelectorAll('button')].filter(vis).length;
  return { comp, fuori, visibili }; }"""

def controlla(pg, radice, attesi, dove):
    x = pg.evaluate(COMPONENTI, radice)
    ok(x is not None and [c['nome'] for c in x['comp']] == [NOMI[p] for p in attesi], '%s: un componente per fornitore %s' % (dove, x and [c['nome'] for c in x['comp']]))
    if not x: return
    giusti = all(c['campo'] == ['Chiave ' + c['nome']] and c['bottoni'] == ['Incolla chiave ' + c['nome'], 'Salva chiave ' + c['nome'], 'Prova chiave ' + c['nome']]
                 and c['testi'] == ['Incolla chiave', 'Salva', 'Prova'] and c['esito'] for c in x['comp'])
    ok(giusti, '%s: ogni fornitore ha campo «Chiave X» e Incolla/Salva/Prova con aria-label (%s)' % (dove, [(c['campo'], c['bottoni']) for c in x['comp'] if not giusti][:2]))
    ok(len({c['firma'] for c in x['comp']}) == 1, '%s: stessa struttura per tutti i fornitori (%d forme diverse)' % (dove, len({c['firma'] for c in x['comp']})))
    ok(x['fuori'] == 0, '%s: nessun campo chiave o «Prova» fuori dal componente unico (%d)' % (dove, x['fuori']))
    ok(x['visibili'] <= 5, '%s: appena aperta al massimo 5 pulsanti visibili, regola menu (%d)' % (dove, x['visibili']))

def prova_offline(pg, radice, attesi, dove, js=False):
    pg.evaluate("r => document.querySelectorAll(r + ' details').forEach(d => d.open = true)", radice)
    ok(pg.evaluate("innerWidth >= document.documentElement.scrollWidth"), '%s: tutti aperti, a 360 px nessuno scorrimento laterale' % dove)
    fuori = pg.evaluate("r => [...document.querySelectorAll(r + ' details.chiave-ai *')].filter(e => e.getBoundingClientRect().width && e.getBoundingClientRect().right > innerWidth + 1).length", radice)
    ok(fuori == 0, '%s: nessun elemento del componente oltre il bordo a 360 px (%d)' % (dove, fuori))
    tagliati = pg.evaluate("""r => [...document.querySelectorAll(r + ' details.chiave-ai input')].filter(i => { const cs = getComputedStyle(i), c = document.createElement('canvas').getContext('2d');
      c.font = cs.font; return c.measureText(i.placeholder).width > i.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) + 1; }).map(i => i.getAttribute('aria-label'))""", radice)
    ok(not tagliati, '%s: segnaposto dei campi interi a 360 px, non tagliati (%s)' % (dove, tagliati))
    # tutti i «Prova» prima, poi gli esiti: nella guida una chiave salvata nasconde il foglio dopo 400 ms (comportamento voluto)
    if js:   # la guida si chiude da sola 400 ms dopo il primo salvataggio: tutti i «Prova» nello stesso istante (uno per volta, sotto carico in CI, il foglio spariva prima dell'ultimo)
        n = pg.evaluate("([r, nomi]) => { const b = nomi.map(n => [...document.querySelectorAll(r + ' details.chiave-ai button')].find(x => x.getAttribute('aria-label') === 'Prova chiave ' + n || x.textContent.trim() === 'Prova chiave ' + n)); b.forEach(x => x && x.click()); return b.filter(Boolean).length; }", [radice, [NOMI[p] for p in attesi]])
        ok(n == len(attesi), '%s: trovati tutti i «Prova» (%d su %d)' % (dove, n, len(attesi)))
    else:
        for p in attesi:
            d = pg.locator(radice + ' details.chiave-ai', has=pg.get_by_label('Chiave ' + NOMI[p], exact=True))
            d.get_by_role('button', name='Prova chiave ' + NOMI[p], exact=True).click()
    pg.wait_for_function("r => [...document.querySelectorAll(r + ' details.chiave-ai:not(.chiave-claude) [aria-live]')].every(e => e.textContent && !e.textContent.includes('in corso'))", arg=radice, timeout=10000)
    esiti = dict(zip(attesi, pg.evaluate("r => [...document.querySelectorAll(r + ' details.chiave-ai:not(.chiave-claude) [aria-live]')].map(e => e.textContent)", radice)))
    ok(all('Sei offline' in esiti[p] for p in attesi), '%s: «Prova» offline dice «Sei offline» per ciascun fornitore (%s)' % (dove, {p: v[:40] for p, v in esiti.items()}))

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', device_scale_factor=1)
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')

    # --- Altro › Studio e AI › Spiegazioni AI: Groq e Gemini (13/12), stesso componente ---
    pg.evaluate("ch => { for (const k in ch) IA.impostaChiave(k, ch[k]); UI.altroSez = 'studio'; vai('altro'); }", FINTE); pg.wait_for_timeout(300)
    # 19/12: il pilota delle Impostazioni (sempre attivo) piega la scheda in «Spiegazioni AI»: si aspetta la piega e la si apre
    pg.wait_for_selector('.set-piega #sez-ai', state='attached')
    pg.evaluate("() => { const s = document.querySelector('#sez-ai'); s.closest('details').open = true; s.id = 'sez-chiavi'; }")
    controlla(pg, '#sez-chiavi', list(NOMI), 'Altro › Spiegazioni AI')
    aperti = pg.evaluate("() => [...document.querySelectorAll('#sez-chiavi details.chiave-ai')].filter(d => d.open).map(d => d.querySelector('summary').firstChild.textContent)")
    ok(aperti[:1] == ['Claude (Anthropic)'] and 'Gemini' not in aperti, 'Altro: Claude aperto per primo, Gemini chiuso all’inizio (%s)' % aperti)
    # 14/12 (notte): chiave Claude davanti, le gratuite in una riga chiusa «nascoste per ora»
    cl = pg.evaluate("""() => { const d = document.querySelector('#sez-chiavi details.chiave-claude'); if (!d) return null;
      const g = document.querySelector('#sez-chiavi details.chiavi-gratuite');
      return { campi: [...d.querySelectorAll('input')].map(i => [i.getAttribute('aria-label'), i.type]),
        bottoni: [...d.querySelectorAll('button')].map(b => b.getAttribute('aria-label')).filter(Boolean),
        gratuiteChiuse: !!g && !g.open, prima: d.compareDocumentPosition(g) & Node.DOCUMENT_POSITION_FOLLOWING }; }""")
    ok(cl and ['Chiave Claude', 'password'] in cl['campi'], 'componente Claude: campo «Chiave Claude» di tipo password (%s)' % (cl and cl['campi']))
    ok(cl and all(n in cl['bottoni'] for n in ['Incolla chiave Claude', 'Salva chiave Claude', 'Prova chiave Claude', 'Elimina chiave Claude']), 'componente Claude: Incolla/Salva/Prova/Elimina con aria-label (%s)' % (cl and cl['bottoni']))
    ok(cl and cl['gratuiteChiuse'] and cl['prima'], 'chiavi gratuite dopo Claude, in una riga chiusa')
    pg.evaluate("() => document.querySelector('#sez-chiavi details.chiavi-gratuite').open = true")
    ok(pg.locator('#sez-chiavi details.chiave-ai', has_text='Gemini').locator(':scope > summary').inner_text().endswith('chiave salvata'), 'il titolo della riga dice se la chiave c’è')
    ctx.set_offline(True)
    prova_offline(pg, '#sez-chiavi', list(NOMI), 'Altro › Spiegazioni AI')
    ok(any('Sei offline' in a for a in pg.evaluate("() => [...document.querySelectorAll('#avvisi .avviso')].map(a => a.textContent)")), 'l’esito di Prova arriva anche come avviso')
    ctx.set_offline(False)

    # --- comportamenti conservati: copia su Drive solo per Groq, avviso di formato, Incolla ---
    pg.evaluate("() => { window.__drive = 0; window.__salvaDrive = Spiega.salvaSuDrive; Spiega.salvaSuDrive = async () => { window.__drive++; }; }")
    def salva(prov, valore):
        d = pg.locator('#sez-chiavi details.chiave-ai', has=pg.get_by_label('Chiave ' + NOMI[prov], exact=True))
        d.get_by_label('Chiave ' + NOMI[prov], exact=True).fill(valore)
        d.get_by_role('button', name='Salva chiave ' + NOMI[prov], exact=True).click(); pg.wait_for_timeout(800)
    salva('gemini', 'AQ.' + 'z' * 30)
    ok(pg.evaluate("window.__drive") == 0, 'Salva Gemini: nessuna copia su Drive proposta (come prima)')
    salva('groq', 'gsk_' + 'w' * 48)
    ok(pg.evaluate("window.__drive") == 1 and pg.evaluate("IA.chiave('groq')") == 'gsk_' + 'w' * 48, 'Salva Groq valida: chiave salvata e copia su Drive proposta')
    salva('groq', 'abc  def')
    av = pg.evaluate("() => [...document.querySelectorAll('#avvisi .avviso')].map(a => a.textContent).join(' | ')")
    ok(pg.evaluate("window.__drive") == 1 and pg.evaluate("IA.chiave('groq')") == 'abcdef' and 'non sembra una chiave Groq' in av and 'gsk_' in av,
       'chiave Groq di formato strano: spazi tolti, avviso di formato, niente Drive')
    salva('gemini', '')
    ok(pg.evaluate("IA.chiave('gemini')") == '' and 'Chiave Gemini rimossa' in pg.evaluate("() => document.getElementById('avvisi').textContent"), 'campo vuoto + Salva: chiave rimossa, stesso messaggio per tutti')
    pg.evaluate("() => { Spiega.salvaSuDrive = window.__salvaDrive; }")
    ctx.grant_permissions(['clipboard-read', 'clipboard-write'], origin='http://127.0.0.1:%d' % srv.server_address[1])
    pg.evaluate("() => navigator.clipboard.writeText('  AIza-dagli-appunti  ')")
    d = pg.locator('#sez-chiavi details.chiave-ai', has=pg.get_by_label('Chiave Gemini', exact=True))
    d.get_by_role('button', name='Incolla chiave Gemini', exact=True).click(); pg.wait_for_timeout(300)
    ok(pg.evaluate("IA.chiave('gemini')") == 'AIza-dagli-appunti', 'Incolla legge gli appunti e salva (anche per Gemini)')
    ctx.clear_permissions()
    pg.evaluate("() => { const c = navigator.clipboard; Object.defineProperty(navigator, 'clipboard', { configurable: true, get: () => ({ readText: () => Promise.reject(new Error('negato')) }) }); }")
    d.get_by_role('button', name='Incolla chiave Gemini', exact=True).click(); pg.wait_for_timeout(300)
    ok('Tieni premuto nel campo' in pg.evaluate("() => document.getElementById('avvisi').textContent"), 'Incolla senza permesso: ripiego «Tieni premuto nel campo e scegli Incolla»')

    # --- guida alle chiavi nel foglio «Genera quiz in app»: stesso componente ---
    pg.evaluate("() => { Object.keys(IA.tutteChiavi()).forEach(k => IA.impostaChiave(k, '')); conStrumentiQuiz(() => CodaQuizUI.apri()); }")
    pg.get_by_role('button', name='Genera nella coda').wait_for(timeout=20000); pg.wait_for_timeout(300)
    g = pg.locator('[data-guida-chiavi]'); g.locator(':scope > summary').click(); pg.wait_for_timeout(200)
    controlla(pg, '[data-guida-chiavi]', ['groq', 'gemini'], 'guida del foglio coda')
    pg.evaluate("ch => { IA.impostaChiave('groq', ch.groq); IA.impostaChiave('gemini', ch.gemini); document.querySelectorAll('[data-guida-chiavi] input').forEach(i => { i.value = i.getAttribute('aria-label') === 'Chiave Groq' ? ch.groq : ch.gemini; }); }", FINTE)
    ctx.set_offline(True)
    prova_offline(pg, '[data-guida-chiavi]', ['groq', 'gemini'], 'guida del foglio coda', True)
    ctx.set_offline(False)

    # regola menu: righe apribili → tutorial in ELENCO (07-aiuti.ts), alla prima apertura della guida
    pg.keyboard.press('Escape'); pg.wait_for_timeout(300)   # 19/12: «altreopzioni» (Quantità piegata, sempre) già visto, se no il suo fumetto viene prima
    pg.evaluate("() => { document.querySelectorAll('.foglio-sfondo, .aiuto').forEach(e => e.remove()); window.__aiutiAuto = true; const i = imp(); i.aiutiVisti = ['altreopzioni']; Stato.salva(i, true); Object.keys(IA.tutteChiavi()).forEach(k => IA.impostaChiave(k, '')); conStrumentiQuiz(() => CodaQuizUI.apri()); }")
    pg.get_by_role('button', name='Genera nella coda').wait_for(timeout=20000); pg.wait_for_timeout(300)
    pg.locator('[data-guida-chiavi]').last.locator(':scope > summary').click()
    try: pg.wait_for_selector('.aiuto[data-aiuto="chiaviai"]', timeout=6000); t = pg.locator('.aiuto[data-aiuto="chiaviai"]').inner_text()
    except Exception: t = ''
    ok('Incolla chiave' in t and 'Prova' in t, 'tutorial «chiaviai» alla prima apertura della guida (%s)' % t[:60])

    ok(not pagina_err, 'nessun errore di pagina (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
