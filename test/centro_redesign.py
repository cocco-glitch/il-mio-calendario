# Redesign 3 (unslop, 15/12): Centro di creazione a 360 px. Fissa ciò che il redesign ha tolto:
# campo file nativo largo (scorrimento orizzontale, «Choose Files» nella lingua del browser), emoji nel titolo e negli stati
# delle schede, passo a 12 px, «Indietro» al passo 1 che non porta da nessuna parte, triangoli nativi dei <details>.
import json, sys
from playwright.sync_api import sync_playwright
from comune import servi
srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
CRE = {'id': 'cre-biologia-3.3', 'type': 'creazione', 'updatedAt': 0, 'materia': 'bio', 'nomeMateria': 'Biologia', 'step': '3.3', 'intensita': 'standard',
       'piano': {'step': '3.3', 'blocchi': ['B1'], 'avvisi': [], 'schede': [{'n': 1, 'micro': ['3.3.1'], 'categoria': 'prioritaria', 'blocco': 'B1'},
                                                                          {'n': 2, 'micro': ['3.3.2'], 'categoria': 'prioritaria', 'blocco': 'B1'}]},
       'schede': [{'n': 1, 'stato': 'da-fare'}, {'n': 2, 'stato': 'da-fare'}], 'esiti': {},
       'fonti': {'libri': [{'nome': 'Manuale', 'pdf': ['Manuale.pdf']}], 'slide': [], 'guide': [], 'indici': [], 'quiz': [], 'vietati': []}}
EMOJI = r"/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}\u{231B}\u{23F3}]/u"
MISURA = """() => { const d = document.querySelector('dialog[open]'), W = d.getBoundingClientRect().right;
  const file = [...d.querySelectorAll('input[type=file]')];
  const testi = [...d.querySelectorAll('*')].filter(e => e.childElementCount === 0 && e.textContent.trim() && e.getClientRects().length);
  return { oltre: [...d.querySelectorAll('*')].filter(e => e.getBoundingClientRect().right > W + 1).map(e => e.tagName).slice(0, 5),
    fileNativi: file.filter(i => !i.classList.contains('solo-lettori') || !i.closest('label.chip')).length, file: file.length,
    titolo: d.querySelector('.foglio-titolo, h2') ? d.querySelector('.foglio-titolo, h2').textContent.trim() : '',
    passoPx: parseFloat(getComputedStyle(d.querySelector('.centro-passo')).fontSize),
    indietro: getComputedStyle([...d.querySelectorAll('.centro .riga-tra > button')][0]).visibility,
    piccoli: testi.filter(e => parseFloat(getComputedStyle(e).fontSize) < 13).map(e => e.textContent.trim().slice(0, 30)),
    emojiSchede: [...d.querySelectorAll('.centro-schede li')].filter(li => %s.test(li.textContent)).length,
    triangoli: [...d.querySelectorAll('summary')].filter(s => getComputedStyle(s).display === 'list-item').length } }""" % EMOJI
with sync_playwright() as p:
    b = p.chromium.launch()
    for tema in ('light', 'dark'):
        ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', color_scheme=tema, locale='it-IT')
        pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        pg.goto(BASE + 'index.html?ruolo=owner'); pg.wait_for_selector('.tabbar')
        pg.evaluate("conStrumentiQuiz(() => CentroUI.apri())"); pg.wait_for_selector('.centro-zona', timeout=10000)
        pg.locator('.centro details > summary').first.click()   # «Altre opzioni» aperta: anche i campi dentro devono stare nei 360 px
        m = pg.evaluate(MISURA)
        ok(not m['oltre'], '%s passo 1: niente esce dai 360 px (%s)' % (tema, m['oltre']))
        ok(m['titolo'] == 'Centro di creazione', '%s: titolo senza emoji (%r)' % (tema, m['titolo']))
        ok(m['passoPx'] >= 14 and not m['piccoli'], '%s: passo a %s px, nessun testo sotto i 13 px %s (prima 12)' % (tema, m['passoPx'], m['piccoli']))
        ok(m['indietro'] == 'hidden', '%s: «Indietro» non si vede al passo 1 (%s)' % (tema, m['indietro']))
        ok(m['triangoli'] == 0, '%s: nessun triangolo nativo nei details (%d)' % (tema, m['triangoli']))
        ok(pg.get_by_text('Step', exact=True).count() == 1, '%s: lo step ha un\'etichetta visibile' % tema)
        pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('dialog[open]')")
        pg.evaluate("(cre => { Stato.salva(cre, true); conStrumentiQuiz(() => CentroUI.apri()); })(%s)" % json.dumps(CRE))
        pg.wait_for_selector('.centro-schede', timeout=10000)
        m = pg.evaluate(MISURA)
        ok(not m['oltre'], '%s passo 3: niente esce dai 360 px (%s; prima il campo file usciva di 7 px)' % (tema, m['oltre']))
        ok(m['file'] >= 1 and m['fileNativi'] == 0, '%s: %d campi file, tutti dentro un chip (nativi %d)' % (tema, m['file'], m['fileNativi']))
        ok(m['emojiSchede'] == 0 and 'da fare' in pg.locator('.centro-schede').inner_text(), '%s: lo stato delle schede è a parole, senza emoji' % tema)
        ok(m['indietro'] == 'visible', '%s: «Indietro» c\'è dal passo 2 in poi' % tema)
        # il chip file si raggiunge da tastiera e mostra l'anello di focus
        pg.locator('.centro-zona input[type=file]').first.focus()
        ring = pg.evaluate("() => { const c = document.activeElement.closest('label.chip'); return c ? getComputedStyle(c).outlineStyle : 'nessun chip'; }")
        ok(ring == 'solid', '%s: il chip file mostra l\'anello di focus (%s)' % (tema, ring))
        ctx.close()
    b.close()
print('TUTTO OK centro_redesign' if not err else 'FALLITI: %d' % len(err)); sys.exit(1 if err else 0)
