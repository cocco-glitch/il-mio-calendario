"""Quiz in orizzontale (21/12/2026, voce 3 di B, direzione approvata dall'utente: il foglio d'esame aperto, due pagine affiancate).
Prima, a 844×390, testata e barre prendevano 115 px e nessuna risposta era intera senza scorrere; ora domanda a sinistra, risposte a destra.
A 844×390 (telefono) e 1024×768 (tablet), con domanda e risposte lunghe e con figura, prima e dopo la risposta:
- A colonne affiancate; nessuno scorrimento laterale; Indietro e Avanti interi sullo schermo;
- B prima di rispondere «Quanto sei sicuro?» è intero in vista; dopo, il verdetto è in vista;
- C nessun tasto in vista sta sotto l'avviso o sotto Wind;
- D ciò che non ci sta si raggiunge scorrendo la sua colonna: ultima risposta, aiuti, motivo dell'errore;
- L (22/12) prima di rispondere la domanda con figura è intera in vista, di quella lunga si leggono almeno 3 righe;
- E con risposte brevi le 5 risposte sono intere senza scorrere;
- F un ridisegno dello stesso quesito non riporta in cima la colonna che si stava leggendo; la risposta sì, per la domanda.
G «Strumenti» aperto sul telefono: scorre il corpo e Avanti si raggiunge.
H 360×780 in verticale (e 640×360, sotto la soglia): le colonne non hanno riquadro (`display: contents`) e l'ordine è quello di sempre.
I 0 errori JS.
Servizi simulati: nessuno (domande fisse; fornitori AI bloccati)."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attendi_async, FERMO

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
FOTO = os.environ.get('IMC_FOTO', '')
err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
APRI = """async quale => {
  const fr = 'Una donna di 34 anni riferisce da circa sei mesi umore depresso, insonnia con risveglio precoce e difficoltà di concentrazione; gli esami della tiroide risultano nella norma. ';
  const c = { lv: 'Sbarramento', t: 'mcq', e: ['Primo passo della spiegazione, con il ragionamento che porta alla risposta.', 'Secondo passo: perché le altre opzioni non reggono.', 'Terzo passo: il concetto da ricordare.'], cit: [{ t: 'Frase del libro citata parola per parola.', f: 'Manuale, p. 42' }] };
  const lunga = { ...c, q: fr.repeat(3) + 'Quale affermazione descrive meglio il quadro?', o: ['Prima', 'Seconda', 'Terza', 'Quarta', 'Quinta'].map(n => n + ' risposta, scritta per esteso su più righe per vedere come va a capo nella sua colonna') };
  const figura = { ...c, q: 'Quale grandezza è indicata dal cerchio nel grafico?', o: ['La temperatura', 'La pressione', 'Il volume', 'La massa', 'La densità'], img: [{ i: 'fg', cap: 'Figura 1. Schema' }] };
  const t = trovaScheda('C-3.1.1-1'), q = { lunga, figura }[quale];
  await QuizApp.apri(t.pk, t.m, t.micro, t.s, () => [{ id: 'or-1', sk: t.s.id, ...q }, { id: 'or-2', sk: t.s.id, ...figura }], { occh: 'Quiz cumulativo · 2 domande', titolo: 'Tutte le materie',
    immagini: { fg: '<svg viewBox="0 0 400 300" xmlns="http://www.w3.org/2000/svg"><rect width="400" height="300" fill="none" stroke="currentColor"/><circle cx="200" cy="150" r="100" fill="none" stroke="currentColor"/></svg>' } }); }"""
# quota visibile di un elemento (0–1) dentro lo schermo e dentro ogni contenitore che scorre
VIS = """const D = document.querySelector('dialog.visore[open]'); const vis = e => { if (!e) return -1; const q = e.getBoundingClientRect(); let a = Math.max(q.top, 0), z = Math.min(q.bottom, innerHeight);
  for (let p = e.parentElement; p && p !== D; p = p.parentElement) if (/auto|scroll|hidden|clip/.test(getComputedStyle(p).overflowY)) { const r = p.getBoundingClientRect(); a = Math.max(a, r.top); z = Math.min(z, r.bottom); }
  return q.height ? Math.max(0, z - a) / q.height : 0; }; const $ = s => D.querySelector(s), $$ = s => [...D.querySelectorAll(s)];"""
MIS = "() => { " + VIS + """
  const w = $('.masc-tasto'), av = [...document.querySelectorAll('#avvisi .avviso')], r = e => { const q = e.getBoundingClientRect(); return [q.left, q.top, q.right, q.bottom]; }, c = $('.visore-corpo');
  // quota davvero leggibile: la riga fissa «Quanto sei sicuro?» copre ciò che le scorre sotto
  const libera = e => { if (!e) return -1; const q = e.getBoundingClientRect(), t = $('.qz-cert'), k = t && getComputedStyle(t).position === 'sticky' ? t.getBoundingClientRect() : null; return k && q.bottom > k.top ? Math.min(vis(e), Math.max(0, k.top - q.top) / q.height) : vis(e); };
  const copre = x => x && (w?.contains(x) || av.some(a => a.contains(x)));
  return { dom: r($('.qz-domanda')), opz: r($('.qz-opz')), nav: $$('.qz-nav button').map(vis), cert: $$('.qz-cert [data-cert]').map(vis), verd: vis($('.qz-verdetto')), intere: $$('.qz-opz-b').filter(e => vis(e) > .98).length,
    sw: Math.max(c.scrollWidth - c.clientWidth, document.documentElement.scrollWidth - innerWidth), avvisi: av.length, domanda: libera($('.qz-domanda')), figura: libera($('.qz-zoom-b')), righe: libera($('.qz-domanda')) * $('.qz-domanda').getBoundingClientRect().height / parseFloat(getComputedStyle($('.qz-domanda')).lineHeight),
    coperti: $$('button:not(:disabled), select').filter(e => !w?.contains(e) && vis(e) > .6).filter(e => { const q = e.getBoundingClientRect(); return [.1, .5, .9].some(x => { const s = document.elementFromPoint(q.left + q.width * x, q.top + q.height / 2); return !e.contains(s) && copre(s); }); }).map(e => (e.getAttribute('aria-label') || e.textContent).slice(0, 25)) }; }"""
# si raggiunge scorrendo: portato in vista è intero e il tocco al centro arriva a lui
RAGG = "s => { " + VIS + """ return $$(s).map(e => { e.scrollIntoView({ block: 'nearest' }); const q = e.getBoundingClientRect(), p = document.elementFromPoint(q.left + q.width / 2, q.top + q.height / 2); return vis(e) > .95 && !!p && (e.contains(p) || p.contains(e)); }); }"""

def apri(b, w, h, quale, scala=1):
    ctx = b.new_context(viewport={'width': w, 'height': h}, service_workers='block', locale='it-IT')
    pg = ctx.new_page(); pg.set_default_timeout(15000); pg.on('pageerror', lambda e: js.append(str(e)))
    for host in ['api.groq.com', 'generativelanguage.googleapis.com', 'api.xkiro.com', 'api.cohere.com', 'router.requesty.ai']:
        pg.route('https://' + host + '/**', lambda route: route.abort())
    pg.add_init_script("try { localStorage.setItem('imc-quiz-modo', 'neuro'); localStorage.setItem('imc-mascotte', '1'); } catch (e) {}")
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    if scala != 1: pg.evaluate("s => { const i = imp(); i.scala = s; Stato.salva(i, true); document.documentElement.style.setProperty('--scala', String(s)); }", scala)
    attendi_async(pg, "async () => { await Banca.carica(3); return !!trovaScheda('C-3.1.1-1'); }", timeout=15000)
    pg.evaluate(APRI, quale); pg.wait_for_selector('.qz-cert [data-cert]')
    pg.wait_for_function("() => [...document.styleSheets].some(s => /quiz-sessione/.test(s.href || ''))"); pg.wait_for_function(FERMO)   # lo stile arriva col primo quiz
    return ctx, pg
def foto(pg, n):
    if FOTO: pg.screenshot(path=os.path.join(FOTO, 'quiz-orizzontale-' + n + '.png'))
def comuni(m, n):
    ok(m['opz'][0] >= m['dom'][2] - 1 and m['opz'][1] < m['nav_y'], f'A {n}: risposte a destra della domanda')
    ok(m['sw'] <= 0 and min(m['nav']) > .98, f"A {n}: niente scorrimento laterale, Indietro e Avanti interi (laterale {m['sw']}, tasti {m['nav']})")
    ok(not m['coperti'], f"C {n}: nessun tasto coperto ({m['coperti']})")
def misura(pg):
    m = pg.evaluate(MIS); m['nav_y'] = pg.locator('.qz-nav').bounding_box()['y']; return m

with sync_playwright() as p:
    b = p.chromium.launch()
    for (w, h, scala) in [(844, 390, 1), (1024, 768, 1), (1024, 768, 1.25)]:   # 23/12: anche con il testo al massimo (A-2)
        for quale in ('lunga', 'figura'):
            n = f'{w}×{h} {quale}' + ('' if scala == 1 else ' a 1,25'); ctx, pg = apri(b, w, h, quale, scala)
            m = misura(pg); foto(pg, f'{w}-{scala}-{quale}-prima'); comuni(m, n + ' prima')
            ok(min(m['cert']) > .98, f"B {n}: «Quanto sei sicuro?» in vista ({m['cert']})")
            if quale == 'figura': ok(m['intere'] == 5, f"E {n}: risposte intere {m['intere']}/5")
            # L (22/12): con una figura la domanda si legge prima di rispondere, senza scorrere (era sotto «Quanto sei sicuro?»); della figura si vede almeno metà
            if quale == 'figura': ok(m['domanda'] > .98 and m['figura'] > .5, f"L {n}: domanda intera in vista ({m['domanda']:.2f}) e figura ({m['figura']:.2f})")
            else: ok(m['righe'] >= 3, f"L {n}: della domanda lunga si leggono almeno 3 righe ({m['righe']:.1f})")
            ok(all(pg.evaluate(RAGG, '.qz-opz-b, .qz-aiuti button')), f'D {n}: ogni risposta e ogni aiuto si raggiunge')
            # F: la colonna delle risposte resta dov'è quando si dichiara la certezza (ridisegno dello stesso quesito)
            prima = pg.evaluate("() => document.querySelector('.qz-dx')?.scrollTop ?? -1")
            pg.locator('.qz-cert [data-cert]').nth(1).click(); pg.wait_for_selector('.qz-cert .chip.on')
            dopo = pg.evaluate("() => document.querySelector('.qz-dx')?.scrollTop ?? -2")
            ok(abs(prima - dopo) <= 1, f'F {n}: colonna ferma al ridisegno ({prima} → {dopo})')
            pg.evaluate("() => avviso('Avviso di prova', 8000, undefined, [{ testo: 'Annulla', fn: () => {} }])")   # 22/12: «Risposta registrata» non c'è più, un avviso qualsiasi sì
            pg.locator('.qz-opz-b').nth(1).click(); pg.wait_for_selector('.qz-verdetto'); pg.wait_for_function(FERMO)
            m = misura(pg); foto(pg, f'{w}-{scala}-{quale}-dopo'); comuni(m, n + ' dopo')
            ok(m['avvisi'] >= 1, f'C {n}: la misura ha un avviso a schermo ({m["avvisi"]})')
            ok(m['verd'] > .98, f"B {n}: verdetto in vista ({m['verd']:.2f})")
            ok(m['domanda'] > .1, f"F {n}: la domanda si vede ancora ({m['domanda']:.2f})")
            ok(all(pg.evaluate(RAGG, '.qz-opz-b, .qz-aiuti button:not(:disabled), .qz-cor select')), f'D {n}: dopo la risposta tutto si raggiunge')
            if (w, quale) == (844, 'figura'):
                pg.locator('.qz-menu').click(); pg.wait_for_function(FERMO); foto(pg, 'strumenti')
                alt = pg.evaluate("() => Math.round(document.querySelector('dialog.visore[open] .visore-corpo').clientHeight)")
                ok(alt >= 140, f'G {n}: con «Strumenti» aperto al quiz restano {alt} px')
                ok(all(pg.evaluate(RAGG, '.qz-nav button:not(:disabled)')), f'G {n}: con «Strumenti» aperto Avanti si raggiunge')
            ctx.close()
    for (w, h) in [(360, 780), (640, 360)]:
        ctx, pg = apri(b, w, h, 'figura')
        ORD = """() => { const y = s => { const e = document.querySelector('dialog.visore[open] ' + s); return e && e.getClientRects().length ? Math.round(e.getBoundingClientRect().top) : null; };
          return { y: ['.qz-qtesta', '.qz-fig', '.qz-domanda', '.qz-cert', '.qz-opz', '.qz-aiuti', '#qz-why', '.qz-nav'].map(y).filter(v => v !== null), col: ['.qz-sin', '.qz-dx', '.qz-cor'].map(s => { const e = document.querySelector(s); return e ? getComputedStyle(e).display : 'manca'; }) }; }"""
        for quando, quanti in (('prima', 7), ('dopo', 7)):
            r = pg.evaluate(ORD)
            ok(r['col'] == ['contents'] * 3 and len(r['y']) == quanti and r['y'] == sorted(r['y']), f'H {w}×{h} {quando}: una colonna, ordine di sempre ({r})')
            if quando == 'prima':
                pg.locator('.qz-cert [data-cert]').nth(1).click(); pg.locator('.qz-opz-b').nth(1).click(); pg.wait_for_selector('.qz-verdetto'); pg.wait_for_function(FERMO)
        foto(pg, f'{w}'); ctx.close()
    b.close()
ok(not js, f'I nessun errore JS ({js[:2]})')
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)   # tutti.sh riconosce il verde da «TUTTO OK»
