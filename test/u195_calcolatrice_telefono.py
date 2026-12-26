"""U-195: la calcolatrice del quiz sul telefono.
Prima, a 360×640 il tasto «=» finiva a 770 px (sotto lo schermo, da scorrere dentro il pannello) e il pannello copriva la domanda;
anche a 360×800 «=» era a 857 px. Ora, da 360×640 a 430×932, con e senza le funzioni scientifiche (ƒx):
«=» si vede e il pannello non scorre; il pannello riporta il testo della domanda; i tasti restano ≥ 40×44 px.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

DOMANDA = 'Un corpo di 2 kg cade da 10 m: quale energia cinetica ha al suolo?'
APRI = """async (q) => { const t = trovaScheda('C-3.1.1-1');
  await QuizApp.apri(t.pk, t.m, t.micro, t.s, () => [{ id: 'u195', sk: t.s.id, t: 'mcq', lv: 'Sbarramento', q, o: ['Dieci', 'Venti', 'Trenta', 'Quaranta'], e: 'x' }],
    { occh: 'Esame', titolo: 'Calcolatrice', modo: 'esame', verifica: true }); }"""
FOGLIO = "() => [...document.styleSheets].some(s => /quiz-sessione[.]css/.test(s.href || ''))"   # 25/12 (rosso in CI 51700365360): il foglio di stile arriva insieme al quiz, a volte dopo: misurato prima, il pannello non era ancora a destra
MISURA = """() => { const d = document.querySelector('.qz-pannello'), u = d.querySelector('.calc-tasto[aria-label="Uguale"]').getBoundingClientRect();
  const t = [...d.querySelectorAll('.calc-tasto')].filter(x => x.getClientRects().length).map(x => x.getBoundingClientRect());
  const q = d.querySelector('.qz-pannello-domanda');
  return { uguale: Math.round(u.bottom), alto: innerHeight, scorre: d.scrollHeight > d.clientHeight + 1, minH: Math.round(Math.min(...t.map(r => r.height))),
    minW: Math.round(Math.min(...t.map(r => r.width))), domanda: q ? q.title : null }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for W, H in ((360, 640), (360, 800), (390, 844), (430, 932)):
        pg = b.new_page(viewport={'width': W, 'height': H}); pagina_err = []
        pg.on('pageerror', lambda e: pagina_err.append(str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        pg.wait_for_function("() => !!trovaScheda('C-3.1.1-1')")
        pg.evaluate(APRI, DOMANDA)
        pg.get_by_role('button', name='Calcolo', exact=True).click()
        pg.wait_for_selector('.qz-pannello .calc-tasto[aria-label="Uguale"]')
        pg.wait_for_function(FOGLIO, timeout=15000)
        for sci in (False, True):
            if sci: pg.locator('.qz-pannello .calc-tasto[aria-label="Funzioni scientifiche"]').click(); pg.wait_for_selector('.qz-pannello .calc-sci:not([hidden])')
            m = pg.evaluate(MISURA); et = '%d×%d%s' % (W, H, ' con ƒx' if sci else '')
            ok(m['uguale'] <= m['alto'] and not m['scorre'], '%s: «=» si vede (fondo %d su %d) e il pannello non scorre' % (et, m['uguale'], m['alto']))
            ok(m['minH'] >= 40 and m['minW'] >= 44, '%s: tasti almeno 40×44 px (%d×%d)' % (et, m['minW'], m['minH']))
        ok(m['domanda'] == DOMANDA, '%d×%d: il pannello riporta la domanda (%s)' % (W, H, m['domanda']))
        # un calcolo vero col pannello aperto
        for k in ('Funzioni scientifiche', '2', 'Per', '9', 'Virgola', '8', '1', 'Per', '1', '0', 'Uguale'):
            pg.locator('.qz-pannello .calc-tasto[aria-label="%s"]' % k).click()
        ok(pg.locator('.qz-pannello .calc-schermo').inner_text().strip() == '196,2', '%d×%d: 2 × 9,81 × 10 = 196,2' % (W, H))
        ok(not pagina_err, '%d×%d: nessun errore in pagina (%s)' % (W, H, pagina_err[:2]))
        pg.close()
    # computer: il pannello resta a destra, alto quanto la finestra (regola invariata)
    pg = b.new_page(viewport={'width': 1280, 'height': 850})
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => !!trovaScheda('C-3.1.1-1')")
    pg.evaluate(APRI, DOMANDA); pg.get_by_role('button', name='Calcolo', exact=True).click(); pg.wait_for_selector('.qz-pannello .calc-tasto[aria-label="Uguale"]'); pg.wait_for_function(FOGLIO, timeout=15000)
    r = pg.evaluate("() => { const r = document.querySelector('.qz-pannello').getBoundingClientRect(); return [Math.round(r.width), Math.round(r.right)]; }")
    ok(r[0] <= 420 and r[1] >= 1250, '1280: il pannello resta a destra, largo 400 (%s)' % r)
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
