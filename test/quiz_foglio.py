"""25/12/2026: il foglio di stile del quiz (quiz-sessione.css) si chiede insieme a quiz-sessione.js e si aspetta al massimo 1 s. Prima partiva dopo: la domanda usciva senza stile e saltava.
- A foglio lento (arriva quando il pezzo c'è già): la prima domanda è già con lo stile e la testata non si sposta. - B foglio mai arrivato: il quiz si apre dopo 1 s, si usa, e la volta dopo si richiede.
- C foglio rifiutato: si apre subito, e la volta dopo si richiede. - D chiuso mentre aspetta: non si riapre."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, MASCOTTE_SPENTA, FERMO

err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
srv, base = servi(); URL = ruolo_url(base + 'index.html', 'owner')
CSS = "[...document.styleSheets].some(s => /quiz-sessione/.test(s.href || ''))"
# alla prima domanda: c'è lo stile? quanto è alta la testata? e quanto dopo il tocco
# 26/12: si legge nell'istante in cui la domanda entra nella pagina, non al primo fotogramma. Subito dopo arriva quiz-pilota.js: sposta la domanda di 9 px e la fa entrare
# (301 → 320 → 310), anche col foglio pronto. Se il pezzo batteva il primo fotogramma si leggeva 320 (rosso in CI: «301 → 310; pronto 320 → 310»)
SPIA = """() => { window.__p = null; const t0 = performance.now(), alta = () => Math.round(document.querySelector('.qz-domanda').getBoundingClientRect().top);
  const f = () => { if (!document.querySelector('.qz-domanda')) return false; __p = { stile: %s, alta: alta(), ms: Math.round(performance.now() - t0) }; window.__alta = alta; return true; };
  if (!f()) new MutationObserver((_, o) => { if (f()) o.disconnect(); }).observe(document.body, { childList: true, subtree: true }); }""" % CSS
APRI = """() => { const t = trovaScheda('C-3.1.1-1'); window.__fatto = false; void QuizApp.apri(t.pk, t.m, t.micro, t.s, () => [{ id: 'fg', sk: t.s.id, t: 'mcq', lv: 'Sbarramento', q: 'Quanta energia?', o: ['10', '20', '30', '40', '50'], e: 'Dieci.' }], { occh: 'Prova', titolo: 'Quiz', modo: 'neuro', verifica: true }).then(() => { __fatto = true; }); }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    def pagina(gestisci):
        c = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block', bypass_csp=True); c.add_init_script(MASCOTTE_SPENTA); pg = c.new_page(); pg.chieste = []
        def via(r): pg.chieste.append(r.request.url.split('/')[-1]); gestisci(pg, r)
        pg.route('**/quiz-sessione.css*', via); pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => !!trovaScheda('C-3.1.1-1')", timeout=20000); return pg
    def fine(pg): pg.unroute_all(behavior='ignoreErrors'); pg.context.close()
    def quiz(pg, tenute=()):
        pg.evaluate(SPIA); pg.evaluate(APRI)
        if tenute != (): pg.wait_for_function("() => typeof SessioneQuiz !== 'undefined'"); pg.evaluate('() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(true))))'); tenute.pop().continue_()
        pg.wait_for_function('() => __p', timeout=15000); return pg.evaluate('__p')
    def chiudi(pg): pg.evaluate("() => document.querySelectorAll('.visore').forEach(x => x.querySelector('button').click())"); pg.wait_for_function("() => !document.querySelector('.qz-domanda')")

    def misura(pronto):
        tenute = []; pg = pagina(lambda pg, r: r.continue_() if pronto else tenute.append(r))
        if pronto: pg.evaluate("() => new Promise(ok => { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = 'quiz-sessione.css'; l.dataset.quizSessione = '1'; l.onload = ok; document.head.append(l); })")
        x = quiz(pg, () if pronto else tenute); pg.wait_for_function('() => ' + CSS); pg.wait_for_selector('.qz-carta.qz-entra'); pg.wait_for_function(FERMO); x['poi'] = pg.evaluate('__alta()'); fine(pg); return x
    # `poi` si legge a ingresso cominciato e finito: prima di quiz-pilota.js è tutto fermo, ma non è la posizione finale
    # il confronto è col foglio già pronto: 9 px di assestamento ci sono anche lì e non vengono dal foglio
    r, x = misura(True), misura(False)
    ok(x['stile'] and (x['alta'], x['poi']) == (r['alta'], r['poi']), 'A foglio lento: la prima domanda sta dove sta col foglio già pronto (stile %s, %d → %d px; pronto %d → %d; %d ms)' % (x['stile'], x['alta'], x['poi'], r['alta'], r['poi'], x['ms']))

    pg = pagina(lambda pg, r: None if len(pg.chieste) == 1 else r.continue_()); x = quiz(pg)
    ok(not x['stile'] and 900 <= x['ms'] < 2500, 'B foglio mai arrivato: si apre lo stesso dopo 1 s (%d ms)' % x['ms'])
    pg.locator('.qz-opz-b').first.click(); pg.wait_for_selector('.qz-domanda'); chiudi(pg); x = quiz(pg); ok(x['stile'] and len(pg.chieste) == 2 and pg.chieste[0] != pg.chieste[1], 'B la volta dopo si richiede, con un altro indirizzo (%s)' % pg.chieste); fine(pg)

    pg = pagina(lambda pg, r: r.abort() if len(pg.chieste) == 1 else r.continue_()); x = quiz(pg); ok(not x['stile'] and x['ms'] < 900, 'C foglio rifiutato: si apre subito (%d ms)' % x['ms'])
    chiudi(pg); x = quiz(pg); ok(x['stile'] and len(pg.chieste) == 2, 'C la volta dopo c’è (%s)' % pg.chieste); chiudi(pg); quiz(pg); ok(len(pg.chieste) == 2, 'C arrivato una volta non si richiede più'); fine(pg)

    pg = pagina(lambda pg, r: None); pg.evaluate(APRI); pg.wait_for_selector('.visore'); pg.wait_for_function("() => typeof SessioneQuiz !== 'undefined'"); pg.evaluate("() => document.querySelector('.visore button').click()"); pg.wait_for_function('() => __fatto')
    ok(not pg.evaluate("() => !!document.querySelector('.qz-domanda')"), 'D chiuso mentre aspetta: non si riapre'); fine(pg); b.close()
srv.shutdown()
print('TUTTO OK quiz_foglio' if not err else 'FALLITI: ' + ' | '.join(err)); sys.exit(1 if err else 0)
