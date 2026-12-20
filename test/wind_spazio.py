"""Scout (19/12), ruolo C: Wind (52 px, fissa in basso a destra) copriva a fine scorrimento il 23 % di «Salta» e «Avanti» del quiz
(1.557 px² su 6.701), a 360×780 sulla build artefatto. Nei visori con Wind (quiz, lettore, lezione) il corpo ha in fondo lo spazio
di Wind, ricavato dalle sue variabili (--wind-lato, --tab-h): a fine scorrimento nessun controllo del visore sta sotto Wind."""
import os, re, sys, json, subprocess
RAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, os.path.join(RAD, 'test'))
from playwright.sync_api import sync_playwright
from comune import servi
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
OUT = os.environ.get('IMC_FOTO')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
src_lz = open(os.path.join(RAD, 'test', 'lezione_schermate.py')).read()
ns = {}; exec(re.search(r"^ANAT = .*?(?=^with sync_playwright)", src_lz, re.S | re.M).group(0), ns)
src_lt = open(os.path.join(RAD, 'test', 'lettore.py')).read()
exec(re.search(r"^def pdf\(.*?(?=^with sync_playwright)", src_lt, re.S | re.M).group(0), ns)
MISURA = """(nome) => { const w = document.querySelector('dialog[open] .masc-tasto'); if (!w) return { nome, wind: null };
  const r = w.getBoundingClientRect(), dlg = w.closest('dialog');
  const ctl = [...dlg.querySelectorAll('button, a[href], input, select, textarea, summary, [role=button], [tabindex="0"]')].filter(e => !w.contains(e) && e.getClientRects().length);
  const cop = ctl.map(e => { const q = e.getBoundingClientRect(); const ox = Math.max(0, Math.min(q.right, r.right) - Math.max(q.left, r.left)), oy = Math.max(0, Math.min(q.bottom, r.bottom) - Math.max(q.top, r.top));
      const c = document.elementFromPoint(q.left + q.width / 2, q.top + q.height / 2);
      return { el: (e.getAttribute('aria-label') || e.textContent || e.tagName).trim().slice(0, 30), px: Math.round(ox * oy), area: Math.round(q.width * q.height), centroCoperto: !!c && w.contains(c), rect: [Math.round(q.left), Math.round(q.top), Math.round(q.right), Math.round(q.bottom)] }; })
    .filter(x => x.px > 0);
  return { nome, wind: [Math.round(r.left), Math.round(r.top), Math.round(r.right), Math.round(r.bottom)], coperti: cop }; }"""
FONDO = "() => { const d = document.querySelector('dialog[open]'); d.querySelectorAll('*').forEach(e => { if (e.scrollHeight > e.clientHeight + 4 && /auto|scroll/.test(getComputedStyle(e).overflowY)) e.scrollTop = e.scrollHeight; }); }"
ris = []
def misura(pg, nome):
    pg.wait_for_function("() => !document.getAnimations().some(a => a.playState === 'running')", timeout=10000)
    ris.append(pg.evaluate(MISURA, nome))
    if OUT: pg.screenshot(path=os.path.join(OUT, 'wind_' + nome + '.png'))
    pg.evaluate(FONDO); pg.evaluate("() => new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(ok)))")
    ris.append(pg.evaluate(MISURA, nome + '-fondo'))
    if OUT: pg.screenshot(path=os.path.join(OUT, 'wind_' + nome + '-fondo.png'))
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, device_scale_factor=2, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(ns['SAMPLE']); ctx.add_init_script("try { localStorage.setItem('imc-mascotte', '1'); } catch (e) {}")
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => typeof Mascotte !== 'undefined' && Mascotte.accesa", timeout=30000)
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    # quiz
    pg.evaluate("() => conCrea(() => CreaQuiz.leggero({ titolo: 'Prova Wind' }))")
    pg.get_by_label('Domande in JSON o testo').wait_for(timeout=15000)
    pg.get_by_placeholder("Nome della materia o dell'esame").fill('Neuroscienze')
    pg.get_by_label('Domande in JSON o testo').fill('Il neurone è la cellula che trasmette i segnali nervosi. La sinapsi è la giunzione tra due neuroni. Il dendrite riceve i segnali da altri neuroni. La mielina isola gli assoni.')
    pg.locator('.cql-leggi').click(); pg.wait_for_function("() => /Salva \\d+ domand/.test(document.querySelector('.cql-salva').textContent)", timeout=15000)
    pg.locator('.cql-salva').click(); pg.wait_for_selector('dialog.visore #qz-ans', timeout=15000)
    pg.wait_for_selector('dialog[open] .masc-tasto', timeout=10000)
    misura(pg, 'quiz-domanda')
    pg.locator('#qz-ans').fill('neurone'); pg.get_by_role('button', name='Sicuro').click(); pg.get_by_role('button', name='Verifica').click()
    pg.wait_for_function("() => /Avanti/.test(document.querySelector('dialog.visore .qz-nav')?.textContent || '')")
    pg.evaluate("() => document.querySelectorAll('#avvisi .avviso').forEach(a => a.remove())")
    misura(pg, 'quiz-risposta')
    pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())"); pg.wait_for_function("() => !document.querySelector('dialog[open]')")
    # lettore
    pdfb = ns['pdf'](ns['TESTI'])   # il PDF di prova di test/lettore.py
    pg.evaluate(ns['PREPARA'], pdfb); pg.evaluate("apriPdf('locale-lt', 3, 'Biologia.pdf')")
    pg.wait_for_function("() => (document.querySelector('.pdf-num') || {}).textContent", timeout=30000)
    pg.wait_for_selector('dialog[open] .masc-tasto', timeout=10000); pg.wait_for_function("() => document.querySelector('dialog[open] .pdf-pagina canvas, dialog[open] canvas, dialog[open] .lettore-testo')", timeout=15000)
    misura(pg, 'lettore')
    pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())"); pg.wait_for_function("() => !document.querySelector('dialog[open]')")
    # lezione
    pg.evaluate("""([a]) => Promise.all([Stato.salva({ id: 'lz-anat', type: 'libro', updatedAt: 0, nome: 'Anatomia di prova', materia: 'Anatomia', fonte: 'auto',
        mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 4, stampDa: 41 }] }, pdf: [{ nome: 'anat.pdf', id: 'locale-lzanat', versione: 'v1', pagine: 4 }] }),
      TestoPdf.inCache('bib:locale-lzanat', 'eol', a)])""", [ns['ANAT']])
    pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => Lezione.apri('lz-anat', [1, 2, 3, 4], { titolo: 'Plesso brachiale', concetti: ['radici del plesso brachiale', 'nervo mediano'] }))")
    pg.wait_for_selector('dialog[open] .masc-tasto', timeout=15000); pg.wait_for_function("() => /Avanti/.test(document.querySelector('dialog[open]').textContent) && /p\\. 41/.test(document.querySelector('dialog[open]').textContent)", timeout=15000)
    misura(pg, 'lezione')
    b.close()
srv.shutdown()
for r in ris:
    ok(r['wind'] is not None, '%s: Wind è nel visore' % r['nome'])
    ok(not r.get('coperti'), '%s: nessun controllo del visore sotto Wind %s · %s' % (r['nome'], r['wind'], [(c['el'], c['px'], c['area']) for c in r.get('coperti', [])]))
if err: print('\n'.join('FAIL ' + e for e in err)); raise SystemExit(1)
print('TUTTO OK')
