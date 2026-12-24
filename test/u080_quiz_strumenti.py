"""U-080 (regola ⭐ menu): «⋯ Strumenti» del quiz in 4 gruppi con titolo, al massimo 4 azioni per gruppo,
niente riga che scorre a 360 px; «Contrassegnate» tolto perché doppione di «Rivedi dubbi», che ora mostra
anche il testo della domanda. Nessuna AI reale."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
srv, _ = servi(root)
url = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

GRUPPI = '''() => { const a = document.querySelector('.qz-altri'), out = []; let cur = null;
  for (const e of a.children) { if (e.classList.contains('qz-gruppo')) { cur = { t: e.textContent, n: 0, vis: e.offsetParent !== null }; out.push(cur); }
    else if (cur && e.tagName === 'BUTTON' && !e.hidden) cur.n++; }
  return out; }'''

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', service_workers='block', bypass_csp=True)
    ctx.add_init_script("localStorage.setItem('imc-quiz-strumenti','1')")
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    for host in ['api.groq.com', 'generativelanguage.googleapis.com', 'router.requesty.ai', 'api.cohere.com']:
        pg.route('https://' + host + '/**', lambda route: route.abort())
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    pg.evaluate('''async () => { const t = trovaScheda('C-3.1.1-1');
      await QuizApp.apri(t.pk,t.m,t.micro,t.s,()=>[
        {id:'u80-1',sk:t.s.id,t:'mcq',lv:'Sbarramento',q:'Quale organo pompa il sangue?',o:['Cuore','Fegato','Rene','Milza'],e:'Il cuore.'},
        {id:'u80-2',sk:t.s.id,t:'mcq',lv:'Sbarramento',q:'What is the unit of force?',o:['Newton','Joule','Watt','Pascal'],e:'Newton.'}
      ],{occh:'Quiz',titolo:'Strumenti U-080'}); }''')
    pg.wait_for_selector('.qz-domanda'); pg.wait_for_selector('.qz-altri:not([hidden])')
    ok(pg.get_by_role('button', name='Contrassegnate', exact=False).count() == 0, 'A «Contrassegnate» non c’è più (doppione di Rivedi dubbi)')
    g = pg.evaluate(GRUPPI)
    ok([x['t'] for x in g] == ['Domanda', 'Rivedi', 'Fonti', 'Vista'], 'B 4 gruppi con titolo: %s' % [x['t'] for x in g])
    ok(g and all(1 <= x['n'] <= 4 for x in g), 'C da 1 a 4 azioni visibili per gruppo: %s' % [(x['t'], x['n']) for x in g])
    sc = pg.evaluate("(() => { const a = document.querySelector('.qz-altri'); return [a.scrollWidth, a.clientWidth, document.documentElement.scrollWidth]; })()")
    ok(sc[0] <= sc[1] + 1 and sc[2] <= 361, 'D nessuna riga che scorre a 360 px: %s' % sc)
    pg.get_by_role('button', name='Segna', exact=True).click()
    pg.get_by_role('button', name='Rivedi dubbi (1)').click()
    dlg = pg.get_by_role('dialog', name='Revisione dei dubbi')
    ok(attesa(dlg.get_by_role('button', name='1 · Da completare · Dubbio · Quale organo pompa il sangue?', exact=True).wait_for), 'E Rivedi dubbi mostra la contrassegnata con il testo della domanda')
    dlg.get_by_role('button', name='Chiudi pannello').click()
    pg.get_by_role('button', name='Schermo pulito').click()
    vis = [x['t'] for x in pg.evaluate(GRUPPI) if x['vis']]
    ok(vis == [], 'F schermo pulito nasconde i titoli dei gruppi: %s' % vis)
    pg.get_by_role('button', name='Mostra strumenti').click()
    ok(pg.locator('.qz-altri .qz-gruppo').first.is_visible(), 'G tornano con «Mostra strumenti»')
    b.close()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
