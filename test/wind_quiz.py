"""Wind nel quiz non copre i comandi (22/12/2026, ruolo C; scout D: a 360×780 copriva «Sicuro», nell'abbinamento una casella e «Verifica»).
Wind usa anche nel quiz la scelta del posto della lezione (un modulo solo, 07-posto.ts): prima lo spazio vuoto,
poi sopra del testo, poi più piccolo; se non c'è posto si toglie finché non si libera. Mai un comando attivo sotto di lui.
Cinque tipi di domanda × 360×780, 390×844, 844×390, 1024×768 × prima della risposta, dopo, con l'avviso «Annulla» aperto × inizio, metà e
fondo dello scorrimento. Poi: spostato a mano resta lì; tolto non prende il fuoco; con lo spazio torna; con «riduci movimento» nessun volo.
Chromium, build PWA, nessun fornitore AI (domande fisse). IMC_FOTO=cartella salva le foto."""
import multiprocessing, os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, attendi_async, attesa

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')))
FOTO = os.environ.get('IMC_FOTO', '')
err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

APRI = """async tipo => { const e = ['Primo passo della spiegazione, con il ragionamento.', 'Secondo passo: perché le altre non reggono.'], c = { lv: 'Applicativo', e };
  const Q = { mcq: { t: 'mcq', q: 'Quale grandezza è indicata dal cerchio nel grafico?', o: ['La temperatura', 'La pressione', 'Il volume', 'La massa'], img: [{ i: 'fg', cap: 'Figura 1. Schema' }] },
    fill: { t: 'fill', q: 'Quale organo filtra il sangue?', a: ['rene'], show: 'Il rene' },
    sequenza: { t: 'sequenza', q: 'Metti in ordine le fasi della mitosi.', sequenzaOk: ['Profase', 'Metafase', 'Anafase', 'Telofase'], show: 'Profase → Telofase' },
    abbinamento: { t: 'abbinamento', q: 'Abbina organo e funzione.', coppieOk: [['Cuore', 'Pompa il sangue'], ['Rene', 'Filtra il sangue'], ['Fegato', 'Produce la bile'], ['Polmone', 'Scambia i gas'], ['Milza', 'Rimuove i globuli rossi vecchi']], show: 'Cuore → Pompa' },
    aperta: { t: 'risposta_aperta_rubrica', q: 'Spiega la funzione del nefrone.', rubrica: ['filtra il plasma', 'riassorbe acqua'], show: 'Filtra il plasma e riassorbe acqua e sali.' } };
  const t = trovaScheda('C-3.1.1-1');
  await QuizApp.apri(t.pk, t.m, t.micro, t.s, () => [1, 2].map(n => ({ id: 'wq-' + tipo + n, sk: t.s.id, ...c, ...Q[tipo] })), { occh: 'Prova', titolo: 'Wind nel quiz',
    immagini: { fg: '<svg viewBox="0 0 400 300" xmlns="http://www.w3.org/2000/svg"><rect width="400" height="300" fill="none" stroke="currentColor"/><circle cx="200" cy="150" r="100" fill="none" stroke="currentColor"/></svg>' } }); }"""
# comandi attivi (parte davvero visibile, tagliata dai contenitori che scorrono) che toccano il rettangolo di Wind; null = Wind tolto
SOTTO = """() => { const D = document.querySelector('dialog.visore[open]'), w = D.querySelector('.masc-tasto'); if (!w) return ['Wind non c’è']; if (getComputedStyle(w).visibility === 'hidden') return null;
  const r = w.getBoundingClientRect();
  return [...D.querySelectorAll('button, a[href], input, select, textarea, summary, [role=button]')].filter(e => !w.contains(e) && !e.disabled && e.getClientRects().length).filter(e => { const q = e.getBoundingClientRect(); let a = q.top, z = q.bottom, s = q.left, d = q.right;
    for (let p = e.parentElement; p && p !== D; p = p.parentElement) if (/auto|scroll|hidden|clip/.test(getComputedStyle(p).overflowY)) { const c = p.getBoundingClientRect(); a = Math.max(a, c.top); z = Math.min(z, c.bottom); }
    return z - a > 2 && d > r.left + 1 && s < r.right - 1 && z > r.top + 1 && a < r.bottom - 1; }).map(e => (e.getAttribute('aria-label') || e.textContent || e.tagName).trim().slice(0, 24)); }"""
SCORRI = "f => { document.querySelectorAll('dialog.visore[open] .visore-corpo, dialog.visore[open] .visore-corpo *').forEach(e => { if (e.scrollHeight > e.clientHeight + 4 && /auto|scroll/.test(getComputedStyle(e).overflowY) && e.tagName !== 'TEXTAREA') e.scrollTop = f * (e.scrollHeight - e.clientHeight); }); }"
# si misura a cose ferme: libero e fermo per 350 ms di fila (Wind si sposta 200 ms dopo l'ultimo cambio; il volo fa ripartire il conto), al più 4 s; una copertura che dura resta rossa
CALMO = "async () => { const S = " + SOTTO + "; const t0 = performance.now(); let da = t0; while (performance.now() - t0 < 4000 && performance.now() - da < 350) { await new Promise(r => setTimeout(r, 50)); if ((S() || []).length || document.querySelector('dialog.visore[open] .masc-tasto').getAnimations().length) da = performance.now(); } }"
# posizione immutata per 350 ms: oltre i 200 ms in cui Wind si rimetterebbe a posto da solo
IMMOBILE = "async () => { const w = document.querySelector('dialog.visore[open] .masc-tasto'), q = () => { const r = w.getBoundingClientRect(); return r.left + ',' + r.top; }; let u = q(), da = performance.now(); while (performance.now() - da < 350) { await new Promise(r => setTimeout(r, 40)); if (q() !== u || w.getAnimations().length) { u = q(); da = performance.now(); } } }"
WIND = "() => { const w = document.querySelector('dialog.visore[open] .masc-tasto'), r = w.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.width), getComputedStyle(w).visibility]; }"

def apri(b, w, h, tipo, **k):
    ctx = b.new_context(viewport={'width': w, 'height': h}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome', **k); chiudi_rete(ctx, forza=True)
    ctx.add_init_script("try { localStorage.setItem('imc-quiz-modo', 'neuro'); localStorage.setItem('imc-mascotte', '1'); } catch (e) {}")
    pg = ctx.new_page(); pg.set_default_timeout(15000); pg.on('pageerror', lambda e: js.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    attendi_async(pg, "async () => { await Banca.carica(3); return !!trovaScheda('C-3.1.1-1'); }", timeout=15000)
    pg.evaluate(APRI, tipo); pg.wait_for_selector('.qz-domanda'); pg.wait_for_selector('dialog.visore[open] .masc-tasto')
    pg.wait_for_function("() => [...document.styleSheets].some(s => /quiz-sessione/.test(s.href || '')) && typeof Rimbalzo !== 'undefined'"); return ctx, pg
def rispondi(pg, tipo):
    """Risposta sbagliata (dove si può): compaiono verdetto, «Motivo dell'errore» e l'avviso «Annulla». Click in pagina: nessuno scorrimento."""
    pg.evaluate("() => document.querySelector('.qz-cert [data-cert=\"3\"]')?.click()")
    if tipo == 'mcq': pg.evaluate("() => [...document.querySelectorAll('.qz-opz-b')].find(b => b.textContent.includes('La massa')).click()")
    elif tipo == 'sequenza':
        for t in ('Telofase', 'Anafase', 'Metafase', 'Profase'): pg.evaluate("t => [...document.querySelectorAll('[data-seq]')].find(b => b.textContent.includes(t)).click()", t)
    elif tipo == 'abbinamento':
        pg.evaluate("() => [1, 0, 2, 3, 4].forEach((d, s) => { document.querySelector('[data-abb=\"s' + s + '\"]').click(); document.querySelector('[data-abb=\"d' + d + '\"]').click(); })")
        pg.evaluate("() => document.querySelector('.qz-abb .btn').click()")
    else:
        pg.locator('#qz-ans').fill('non lo so'); pg.evaluate("() => document.querySelector('.qz-fill .btn').click()")
        if tipo == 'aperta': pg.wait_for_selector('[data-voto="0"]'); misura(pg, 'voto'); pg.evaluate("() => document.querySelector('[data-voto=\"0\"]').click()")
    pg.wait_for_function("() => /Avanti|risultat|Fine/i.test(document.querySelector('.qz-nav')?.textContent || '')")
    # le domande di prova non hanno statistica da annullare: l'avviso lo apre il test, con lo stesso testo del quiz
    pg.evaluate("() => { avviso('Risposta registrata · tocca per annullare', 8000, () => {}); }"); pg.wait_for_selector('#avvisi .avviso')
conti = {'mis': 0, 'tolto': 0, 'piccolo': 0}; dove = ''
def misura(pg, stato):
    male = []
    for f in (0, .5, 1):
        pg.evaluate(SCORRI, f)
        pg.evaluate(CALMO)
        s = pg.evaluate(SOTTO); w = pg.evaluate(WIND); conti['mis'] += 1; conti['tolto'] += s is None; conti['piccolo'] += s is not None and w[2] < 50
        if s: male.append((f, s, w))
        if FOTO: pg.screenshot(path=os.path.join(FOTO, 'wind-%s-%s-%s.png' % (dove, stato, f)))
    ok(not male, '1 %s, %s: nessun comando sotto Wind %s' % (dove, stato, male or ''))

def matrice(misure):
    """Le misure di schermo in un processo suo: (righe rosse, conti, errori JS)."""
    global dove
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w, h in misure:
            for tipo in ('mcq', 'fill', 'sequenza', 'abbinamento', 'aperta'):
                ctx, pg = apri(b, w, h, tipo); dove = '%s %dx%d' % (tipo, w, h)
                misura(pg, 'prima'); rispondi(pg, tipo); misura(pg, 'dopo, avviso aperto')
                pg.evaluate("() => document.querySelectorAll('#avvisi .avviso').forEach(a => a.remove())"); misura(pg, 'dopo'); ctx.close()
        b.close()
    return err, conti, js
def comportamento():
    with sync_playwright() as p:
        b = p.chromium.launch()
        # ---- 2. comportamento ----
        ctx, pg = apri(b, 360, 780, 'mcq'); pg.evaluate(CALMO); w0 = pg.evaluate(WIND)
        x, y = w0[0] + 26, w0[1] + 26; pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.move(x - 60, y + 40, steps=4); pg.mouse.move(180, 690, steps=6); pg.evaluate(IMMOBILE); pg.mouse.up(); pg.evaluate(IMMOBILE)
        w1 = pg.evaluate(WIND); pg.evaluate(SCORRI, .5); pg.evaluate(IMMOBILE); w2 = pg.evaluate(WIND)
        ok(abs(w1[0] - w0[0]) > 40 and w1 == w2, '2 spostato a mano resta dove l\'hai messo, anche scorrendo (%s → %s → %s)' % (w0, w1, w2)); ctx.close()
        ctx, pg = apri(b, 360, 780, 'mcq'); pg.evaluate(CALMO)
        pg.evaluate("() => { const c = document.querySelector('.visore-corpo'), d = document.createElement('div'); d.id = 'pieno'; d.style.cssText = 'position:sticky;top:0;height:3000px;z-index:1'; d.innerHTML = '<button style=\"width:100%;height:100%\">Tutto pieno</button>'; c.prepend(d); c.scrollTop = 0; }"); attesa(pg.wait_for_function, "() => getComputedStyle(document.querySelector('dialog.visore[open] .masc-tasto')).visibility === 'hidden'", timeout=4000)
        ok(pg.evaluate(WIND)[3] == 'hidden' and pg.evaluate("() => { const w = document.querySelector('dialog.visore[open] .masc-tasto'); w.focus(); return document.activeElement !== w; }"), '2 senza posto Wind si toglie e non prende il fuoco')
        pg.evaluate("() => document.querySelector('#pieno').remove()"); pg.evaluate(CALMO); w = pg.evaluate(WIND); ok(w[3] == 'visible' and w[2] == 52, '2 tornato lo spazio, Wind torna intero (%s)' % w); ctx.close()
        ctx, pg = apri(b, 360, 780, 'mcq', reduced_motion='reduce')
        pg.evaluate("() => { window.__v = 0; const a = Element.prototype.animate; Element.prototype.animate = function (...x) { if (this.matches('.masc-tasto')) window.__v++; return a.apply(this, x); }; }"); pg.evaluate(SCORRI, .5); pg.evaluate(CALMO); pg.evaluate(SCORRI, 1); pg.evaluate(CALMO)
        ok(pg.evaluate("() => window.__v") == 0 and not pg.evaluate(SOTTO), '2 con «riduci movimento» si sposta senza volo'); ctx.close()
        b.close()

if __name__ == '__main__':
    # due processi: il giro intero sta sotto i 120 s del pre-push (il server dei file resta in questo)
    with multiprocessing.get_context('fork').Pool(2) as pool: parti = pool.map(matrice, [[(360, 780), (844, 390)], [(390, 844), (1024, 768)]], chunksize=1)
    for e, c, j in parti:
        err += e; js += j
        for k in conti: conti[k] += c[k]
    comportamento()
    print('       misure %(mis)d: Wind piccolo %(piccolo)d, tolto %(tolto)d' % conti)
    ok(conti['mis'] == 192, '1 tutte le misure fatte (%d)' % conti['mis'])
    ok(conti['tolto'] <= conti['mis'] * .1, '1 Wind si toglie di rado: %d volte su %d' % (conti['tolto'], conti['mis']))
    ok(not js, 'nessun errore JS (%s)' % js[:2])
    srv.shutdown()
    print('ERRORI: %d' % len(err) if err else 'TUTTO OK')
    raise SystemExit(1 if err else 0)
