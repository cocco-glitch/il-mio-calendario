"""16/12/2026 (voci 121, 118, 114 dell'handoff; scheda docs/scouting/2026-12-15-lezione-con-wind.md, D5): «A lezione con Wind», blocco L4 —
gli ingressi. Build vera dell'artefatto (dist-artefatto/, rifatta qui) in Chromium a 360 px; `sample` finto del visore, nessuna AI vera.
- A «Studia» (pagine confermate di una scheda): tasto «Lezione con Wind» accanto a «Verifica quello che hai studiato». Il tocco apre la
    lezione sulle stesse pagine (numeri del libro), legata alla scheda (voce), con i concetti della scheda presi dalla banca (focus):
    nessuna chiamata per dividere. Tieni premuto (contextmenu): al massimo 6 voci con il livello e «Ricomincia dal primo concetto»;
    il livello scelto vale per la lezione e «Ricomincia» torna alla prima schermata. 360 px: niente scorrimento orizzontale.
- B lettore della Biblioteca (modalità testo, PDF che non arriva): Wind tenuto premuto ha «Lezione con Wind da qui» (≤ 6 voci, senza
    «Quiz su questa pagina», che resta raggiungibile da «Quiz su più pagine…»). La scheda propone le pagine da quella aperta a +4 (fino alla
    fine del PDF); «Inizia» apre la lezione sul libro giusto. L'azione AI `lezione` apre la stessa scheda già compilata.
- C tutorial: voce «lezione» in ELENCO (aiuti.js) che dice del tocco prolungato.
Interventi di allineamento 11–13 (16/12, approvati dall'utente):
- 12 chiusa la lezione, il tasto di Studia dice «Riprendi la lezione · N di M»;
- 13 matrice della padronanza: «A lezione» solo sui concetti deboli, apre la lezione della scheda sul concetto; senza pagine
    confermate lo dice a parole;
- 11 menu ⋯ del lettore: «Lezione con Wind · pp. 2–3» (pagina aperta → +4, fine del PDF), anche con Wind spenta.
Pagine di due materie e due lingue (fisiologia IT, economics EN). Servizi simulati al confine: Drive (cerca, scaricaTesto, api),
PdfCache.prendi (il PDF non arriva), Banca.scheda (focus della scheda), sample del visore. Uso: python3 test/lezione_ingressi.py"""
import os, json, subprocess, hashlib
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa

QUI = os.path.dirname(os.path.abspath(__file__))
RAD = os.path.join(QUI, '..')
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
URL = ruolo_url(base + 'index.html', 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PAGINE = ['Il potenziale di riposo della membrana è di circa -70 mV nei neuroni a riposo.',
          'Market equilibrium occurs where the demand curve meets the supply curve in a competitive market.',
          'La pompa sodio-potassio scambia 3 Na+ con 2 K+ consumando una molecola di ATP.']
MOD = '2026-12-01T10:00:00.000Z'
NOME = 'testo-pdfG-' + hashlib.sha256(MOD.encode()).hexdigest()[:8] + '.json'
TESTO = json.dumps({'formato': 'imc-testo-1', 'id': 'pdfG', 'modificato': MOD, 'parte': 0, 'parti': 1, 'da': 0, 'pagine': PAGINE})
SAMPLE = """window.__chiamate = []; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => t.content).join('\\n'); window.__chiamate.push(p);
  let t;
  if (p.includes('TESTMASC')) t = JSON.stringify({ risposta: 'Preparo la lezione: controlla e tocca «Inizia».', azioni: [{ tipo: 'lezione', da: 1, a: 2 }] });
  else if (p.includes('domande di verifica')) t = JSON.stringify({ domande: [], perche: { q: 'Perché?', attesa: 'Perché sì [p. 1].' } });
  else if (p.includes('Dividi queste pagine')) t = JSON.stringify({ concetti: [{ titolo: 'Tutto', pagine: ['1', '2'] }] });
  else t = (p.includes('in modo approfondito') ? 'DETTAGLIATO ' : '') + 'Spiegazione della pagina [p. 1].';
  return { text: t, modelTierApplied: o.modelTier, modelApplied: null }; } };"""
FINTI = """async ([nome, testo, mod]) => {
  await caricaFontiStudio(); await caricaFontiDrive();
  window.__f = { files: [{ id: 'pdfG', name: 'Manuale.pdf', modifiedTime: mod }, { id: 't1', name: nome, testo }], aperture: 0 };
  Drive.cerca = async t => __f.files.filter(f => f.name.startsWith(t));
  Drive.scaricaTesto = async id => __f.files.find(f => f.id === id).testo;
  Drive.api = async (p, o) => { const t = /name contains '([^']*)'/.exec(o.query.q)[1]; return { files: __f.files.filter(f => f.name.includes(t)) }; };
  PdfCache.prendi = async () => { __f.aperture++; throw new Error('Drive non ha restituito il contenuto del file'); };
  Banca.scheda = async () => ({ domande: [], immagini: {}, fonte: 'banca', focus: 'potenziale di riposo della membrana (neuroni, -70 mV), market equilibrium' });
  Stato.salva({ id: FontiStudio.idLibro('Chimica', 'Guyton'), type: 'libro', updatedAt: 0, nome: 'Guyton', materia: 'Chimica', fonte: 'auto', mappa: null,
    pdf: [{ nome: 'Manuale.pdf', id: 'pdfG', versione: 'a'.repeat(64), pagine: 3, driveModificato: mod }] }, true);
}"""
APRI = "() => { const t = trovaScheda('C-3.1.1-1'); FontiStudioUI.apri(t.pk, t.m, t.micro, t.s, { libro: FontiStudio.idLibro('Chimica', 'Guyton') }); }"
FINESTRA = "() => performance.now() - lungoAppena >= 500"
LZ = "() => Lezione.tutte().find(x => x.voce === 'C-3.1.1-1')"

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script("try { localStorage.setItem('imc-mascotte', '1'); } catch (e) {}")   # Wind accesa (sotto webdriver è spenta)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => IN_ARTEFATTO && !!trovaScheda('C-3.1.1-1')")
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate(FINTI, [NOME, TESTO, MOD])

    # ---------- A. «Studia»: tasto «Lezione con Wind» ----------
    pg.evaluate(APRI)
    pg.get_by_label('Intervalli di pagine del PDF', exact=True).fill('1-2')
    pg.get_by_role('button', name='Controlla queste pagine', exact=True).click()
    pg.get_by_role('button', name='Conferma queste pagine', exact=True).click()
    pg.wait_for_function("() => document.querySelector('[aria-label=\"Pagina PDF corrente\"]')?.textContent.startsWith('1 · ')")
    tasto = pg.locator('.fonti-contesto .lz-entra')
    ok(tasto.count() == 1 and tasto.is_visible() and tasto.inner_text().strip() == 'Lezione con Wind', 'A «Studia» ha il tasto «Lezione con Wind» (nessuna lezione ancora)')
    ok(pg.evaluate("() => { const v = [...document.querySelectorAll('.fonti-contesto button')].map(b => b.textContent.trim()); return v.indexOf('Lezione con Wind') === v.indexOf('Verifica quello che hai studiato') + 1; }"),
       'A il tasto sta subito dopo «Verifica quello che hai studiato»')
    ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), 'A 360 px: niente scorrimento orizzontale')
    if os.environ.get('FOTO'): tasto.scroll_into_view_if_needed(); pg.screenshot(path=os.environ['FOTO'])
    # tieni premuto: livello e «Ricomincia»
    tasto.dispatch_event('contextmenu'); pg.wait_for_selector('.lungo-menu .lungo-voce')
    voci = [x.strip() for x in pg.locator('.lungo-menu .lungo-t').all_inner_texts()]
    ok(1 <= len(voci) <= 6 and 'Livello semplice' in voci and 'Livello dettagliato' in voci and 'Ricomincia dal primo concetto' in voci,
       'A tenuto premuto: ≤ 6 voci con livello e «Ricomincia» (%s)' % voci)
    ok(pg.evaluate("[...document.querySelectorAll('.lungo-menu .lungo-voce .ico svg')].every(s => s.innerHTML.length > 0)"), 'A icone del set dell\'app, non vuote')
    pg.wait_for_function(FINESTRA); pg.locator('.lungo-menu .lungo-voce', has_text='Livello dettagliato').click()
    pg.wait_for_selector('dialog.visore[open] .lz-testo', timeout=15000)
    pg.wait_for_function("() => /Spiegazione/.test(document.querySelector('.lz-testo')?.textContent || '')", timeout=15000)
    lz = pg.evaluate(LZ)
    ok(lz and lz['fileId'] == pg.evaluate("FontiStudio.idLibro('Chimica', 'Guyton')") and lz['pagine'] == [1, 2] and lz['titolo'] == pg.evaluate("trovaScheda('C-3.1.1-1').s.titolo"),
       'A la lezione è sul libro e sulle pagine 1–2 di «Studia», col titolo della scheda (%s)' % ({k: lz.get(k) for k in ('fileId', 'pagine', 'titolo')} if lz else None))
    ok(lz and lz['livello'] == 'dettagliata' and 'DETTAGLIATO' in pg.locator('.lz-testo').inner_text(), 'A «Livello dettagliato»: la lezione parte a quel livello')
    ok(lz and [s['concetto'] for s in lz['schermate']] == ['potenziale di riposo della membrana (neuroni, -70 mV)', 'market equilibrium']
       and not any('Dividi queste pagine' in c for c in pg.evaluate("window.__chiamate")),
       'A concetti della scheda (focus letto da Concetti.etichette: la virgola fra parentesi non divide), due lingue, nessuna chiamata per dividere (%s)' % ([s['concetto'] for s in lz['schermate']] if lz else None))
    tit = pg.evaluate("[...document.querySelectorAll('dialog.visore[open]')].map(d => d.dataset.titolo)")
    ok(tit[-1:] == ['Lezione · ' + pg.evaluate("trovaScheda('C-3.1.1-1').s.titolo")], 'A la lezione si apre sopra «Studia», titolo «Lezione · scheda» (%s)' % tit)
    # avanti di una schermata, poi «Ricomincia dal primo concetto» dal tasto
    pg.get_by_role('button', name='Avanti', exact=True).click()
    pg.wait_for_function("() => (Lezione.tutte().find(x => x.voce === 'C-3.1.1-1') || {}).pos === 1")
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('dialog.visore[open] .lz-testo')")
    # intervento 12: chiusa la lezione, il tasto dice dove riprende
    ok(attesa(lambda: pg.wait_for_function("() => document.querySelector('.fonti-contesto .lz-entra')?.textContent.trim() === 'Riprendi la lezione · 2 di 2'", timeout=5000)), 'A 12 chiusa la lezione, il tasto diventa «Riprendi la lezione · 2 di 2»')
    if os.environ.get('FOTO5'): tasto.scroll_into_view_if_needed(); pg.screenshot(path=os.environ['FOTO5'])
    ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), 'A 12 360 px: niente scorrimento orizzontale col testo lungo')
    tasto.dispatch_event('contextmenu'); pg.wait_for_selector('.lungo-menu .lungo-voce')
    pg.wait_for_function(FINESTRA); pg.locator('.lungo-menu .lungo-voce', has_text='Ricomincia dal primo concetto').click()
    pg.wait_for_selector('dialog.visore[open] .lz-testo', timeout=15000)
    ok(attesa(lambda: pg.wait_for_function("() => (Lezione.tutte().find(x => x.voce === 'C-3.1.1-1') || {}).pos === 0")), '«Ricomincia dal primo concetto»: la lezione torna alla prima schermata')
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('dialog.visore[open] .lz-testo')")
    # tocco normale: riprende la stessa lezione (nessun doppione)
    tasto.click(); pg.wait_for_selector('dialog.visore[open] .lz-testo', timeout=15000)
    ok(pg.evaluate("Lezione.tutte().filter(x => x.voce === 'C-3.1.1-1').length") == 1, 'A tocco: riprende la stessa lezione, nessun doppione')
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('dialog.visore[open] .lz-testo')")
    ok(attesa(lambda: pg.wait_for_function("() => document.querySelector('.fonti-contesto .lz-entra')?.textContent.trim() === 'Riprendi la lezione · 1 di 2'", timeout=5000)), 'A 12 dopo «Ricomincia» il tasto dice «Riprendi la lezione · 1 di 2»')
    pg.get_by_role('button', name='Chiudi', exact=True).click()

    # ---------- D. intervento 13: matrice della padronanza, concetto debole → «Lezione» sul suo concetto ----------
    pg.evaluate("""async () => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); await caricaMotoreStudio(); const sk = 'C-3.1.1-1', e = 'market equilibrium';
      Stato.salva(Concetti.aggiorna(undefined, { id: 'mem-lz-13', chiave: Concetti.chiave(sk, e), sk, etichetta: e, ripiego: false, nEt: 2 }, [{ ok: false }, { ok: false }, { ok: false }], ymd(new Date())), true);
      UI.studioVista = 'statistiche'; vai('studio'); }""")
    pg.wait_for_function("() => !!document.querySelector('.pad-sezione .pad-scheda')", timeout=15000)
    # nuovo aspetto dei Progressi: la padronanza è in un riquadro piegato (pr-piega); si apre toccandone il titolo, come l'utente
    pg.wait_for_function("() => !!document.querySelector('.pagina.pr-pilota details.pr-piega .pad-sezione')", timeout=15000)
    pg.locator('details.pr-piega:has(.pad-sezione) > summary').click()
    pg.locator('.pad-scheda').filter(has_text=pg.evaluate("trovaScheda('C-3.1.1-1').s.titolo")).first.locator('summary').click()
    bt = pg.get_by_role('button', name='A lezione con Wind su market equilibrium', exact=True)
    bt.wait_for(timeout=15000)
    ok(pg.get_by_role('button', name='A lezione con Wind su potenziale di riposo della membrana (neuroni, -70 mV)', exact=True).count() == 0,
       'D 13 il tasto «A lezione» c\'è solo sui concetti deboli (non sui non verificati)')
    ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), 'D 13 360 px: niente scorrimento orizzontale nella matrice')
    if os.environ.get('FOTO3'): bt.scroll_into_view_if_needed(); pg.screenshot(path=os.environ['FOTO3'])
    bt.click()
    pg.wait_for_selector('dialog.visore[open] .lz-testo', timeout=15000)
    pg.wait_for_function("() => (Lezione.tutte().find(x => x.voce === 'C-3.1.1-1') || {}).pos === 1", timeout=5000)
    ok(pg.evaluate("Lezione.tutte().filter(x => x.voce === 'C-3.1.1-1').length") == 1 and 'market equilibrium' in pg.locator('dialog.visore[open]').last.inner_text(),
       'D 13 apre la lezione della scheda (pagine di «Studia») sul concetto debole, nessun doppione')
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('dialog.visore[open] .lz-testo')")
    # senza pagine confermate in «Studia» lo dice a parole, nessuna lezione nuova
    n = pg.evaluate("Lezione.tutte().length")
    pg.evaluate("() => Lezione.perConcetto({ id: 'sk-senza-pagine', titolo: 'Scheda senza pagine' }, 'qualcosa', '')")
    pg.wait_for_function("() => /Scegli prima le pagine di questa scheda/.test(document.body.textContent)", timeout=5000)
    ok(pg.evaluate("Lezione.tutte().length") == n, 'D 13 scheda senza pagine confermate: lo dice a parole («Scegli prima le pagine…»), nessuna lezione creata')

    # ---------- B. lettore: Wind tenuto premuto → «Lezione con Wind da qui» ----------
    pg.evaluate("async () => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); await caricaChunk('lettore.js', () => typeof Lettore !== 'undefined'); const l = Stato.prendi(FontiStudio.idLibro('Chimica', 'Guyton')); void Lettore.apri(l, l.pdf[0], 2); }")
    pg.wait_for_function("() => /^2 \\/ 3/.test(document.querySelector('.pdf-num')?.textContent || '')", timeout=15000)
    pg.wait_for_selector('dialog.visore[open] .masc-tasto', timeout=5000)
    pg.locator('dialog.visore[open] .masc-tasto').dispatch_event('contextmenu'); pg.wait_for_selector('.lungo-menu .lungo-voce')
    voci = [x.strip() for x in pg.locator('.lungo-menu .lungo-t').all_inner_texts()]
    ok(len(voci) <= 6 and 'Lezione con Wind da qui' in voci and 'Quiz su più pagine…' in voci and 'Quiz su questa pagina' not in voci,
       'B lettore, Wind tenuto premuto: ≤ 6 voci con «Lezione con Wind da qui» e «Quiz su più pagine…» (%s)' % voci)
    pg.evaluate("async () => { await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'); window.__lz = []; Lezione.apri = (...a) => { window.__lz.push(a); return Promise.resolve(); }; }")   # spia
    pg.wait_for_function(FINESTRA); pg.locator('.lungo-menu .lungo-voce', has_text='Lezione con Wind da qui').click()
    pg.wait_for_selector('.masc-azione .masc-num', timeout=5000)
    val = pg.evaluate("[...document.querySelectorAll('.masc-azione:last-of-type .masc-num input')].map(i => i.value)")
    ok(val == ['2', '3'], 'B scheda: Da p. = pagina aperta, A p. = +4 fermato alla fine del PDF (%s)' % val)
    ok(pg.evaluate("(() => { const b = [...document.querySelectorAll('.masc-azione:last-of-type .bottoni:not(.masc-num) button')]; return b.length === 2 && b[0].getBoundingClientRect().top === b[1].getBoundingClientRect().top; })()"),
       'B «Inizia» e «Annulla» sulla stessa riga a 360 px')
    ok(pg.locator('.masc-azione').last.locator('b').inner_text() == 'Lezione con Wind sulle pagine di Guyton', 'B la scheda dice il nome del libro, non del file')
    if os.environ.get('FOTO2'): pg.wait_for_function("() => !document.querySelector('.lungo-menu')"); pg.screenshot(path=os.environ['FOTO2'])
    pg.locator('.masc-azione').last.get_by_role('button', name='Inizia', exact=True).click()
    pg.wait_for_function("() => window.__lz.length === 1", timeout=5000)
    a = pg.evaluate("window.__lz[0]")
    ok(a[0] == pg.evaluate("FontiStudio.idLibro('Chimica', 'Guyton')") and a[1] == [2, 3], 'B «Inizia» → Lezione.apri sul libro giusto, pagine 2–3 (%s)' % a[:2])
    # azione AI `lezione`: stessa scheda già compilata
    n0 = pg.evaluate("document.querySelectorAll('.masc-azione .masc-num').length")
    pg.get_by_label('Messaggio per la mascotte').fill('TESTMASC spiegami queste pagine'); pg.keyboard.press('Enter')
    pg.wait_for_function("n => document.querySelectorAll('.masc-azione .masc-num').length > n", arg=n0, timeout=10000)
    ok(pg.evaluate("[...[...document.querySelectorAll('.masc-azione')].pop().querySelectorAll('.masc-num input')].map(i => i.value)") == ['1', '2'],
       'B azione AI «lezione» {da: 1, a: 2}: la stessa scheda già compilata, parte solo con «Inizia»')
    ok(pg.evaluate("window.__lz.length") == 1, 'B l\'azione AI non avvia la lezione da sola')
    ok(pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), 'B 360 px: niente scorrimento orizzontale')
    # intervento 11: menu ⋯ del lettore, anche con Wind spenta
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('dialog.visore[open] .masc-chat')")
    pg.evaluate("() => localStorage.setItem('imc-mascotte', '0')")
    pg.locator('dialog.visore[open]').last.get_by_role('button', name='Azioni del lettore').click()
    voce = pg.get_by_role('menuitem', name='Lezione con Wind · pp. 2–3', exact=True)
    if os.environ.get('FOTO4'): voce.wait_for(); pg.wait_for_function("() => getComputedStyle(document.querySelector('.tendina-menu')).opacity === '1'"); pg.screenshot(path=os.environ['FOTO4'])
    ok(voce.count() == 1, 'B 11 menu ⋯ del lettore: «Lezione con Wind · pp. 2–3» (%s)' % pg.get_by_role('menuitem').all_inner_texts())
    voce.click()
    pg.wait_for_function("() => window.__lz.length === 2", timeout=5000)
    a = pg.evaluate("window.__lz[1]")
    ok(a[0] == pg.evaluate("FontiStudio.idLibro('Chimica', 'Guyton')") and a[1] == [2, 3], 'B 11 la voce apre la lezione sul libro, pagine 2–3 (%s)' % a[:2])

    # ---------- C. tutorial ----------
    t = pg.evaluate("async () => { await caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined'); return (Aiuti.ELENCO || []).find(x => x.id === 'lezione') || null; }")
    ok(t is not None and 'Tieni premuto' in t.get('testo', '') and 'lz-entra' in t.get('sel', ''), 'C tutorial «lezione» in ELENCO: dice del tocco prolungato (%s)' % t)

    ok(not errs, 'nessun errore JS (%s)' % errs[:3])
    br.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
raise SystemExit(1 if err else 0)
