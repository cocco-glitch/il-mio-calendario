"""«Studio unico», pezzo 5 (22/12/2026, via B): Oggi senza le tre tessere, con i ripassi.
- O1 spento: tessere, «Adesso», agenda, niente ripassi; O2 acceso: riga di stato (esame, ritardo), «Adesso», Ripassa, Agenda, in quest'ordine;
- O3 la riga di stato porta al Piano, e senza esami né ritardi non c'è; O4 i ripassi hanno al massimo 5 righe e si aprono;
- O5 il quiz da riprendere e il campo rapido restano; O6 archivio vuoto: «Inizia in 3 passi»; O7 niente fuori schermo a 360 px e in orizzontale."""
from playwright.sync_api import sync_playwright
import os
from comune import servi, ruolo_url, chiudi_rete
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
PEZZI = "() => [...document.querySelector('main .oggi').children].map(e => e.className)"
FUORI = "() => [...document.querySelectorAll('main *')].filter(e => e.getBoundingClientRect().right > innerWidth + 1 || e.matches('.btn, .btn-testo') && e.offsetHeight && e.scrollWidth > e.clientWidth + 1).map(e => e.className + ':' + e.textContent.slice(0, 20))"
with sync_playwright() as p:
    b = p.chromium.launch()
    def pagina(semina):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx, forza=True)
        g = ctx.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar')
        if semina: g.evaluate(open(os.path.join(QUI, 'semina_studio.js'), encoding='utf-8').read())
        return g
    accendi = "() => { const i = imp(); i.strutturaNuova = true; Stato.salva(i); vai('oggi'); }"
    pg = pagina(True); testo = lambda s: ' '.join(pg.inner_text(s).split())
    pg.evaluate("() => vai('oggi')"); a = pg.evaluate(PEZZI)
    ok('og-riepilogo' in a and not any('ripassa' in x for x in a) and pg.locator('.og-tessera').count() == 3, 'O1 spento: le tre tessere, niente ripassi (%s)' % a)
    pg.evaluate(accendi); pg.wait_for_function("() => !document.querySelector('.og-tessera')"); n = pg.evaluate(PEZZI)
    ok(n == ['oggi-testa', 'btn-testo og-stato', 'card adesso', 'card ripassa', 'card agenda-oggi'], 'O2 acceso: stato, Adesso, Ripassa, Agenda (%s)' % n)
    ok(testo('.og-stato') == 'Fisiologia, esame tra 20 giorni · 0 di 4 step oggi, tutti i piani', 'O3 l’esame più vicino in una riga, con gli step di oggi (%s)' % testo('.og-stato'))
    r = pg.evaluate("() => { const p = Studio.pkPiani().find(x => x.id === 'ai-fis'), v = p.giorni[0].voci[0]; Studio.segnaStepAMano(v.k, p, false); disegna(); return Studio.inRitardo().length; }")
    ok(r == 1 and testo('.og-stato') == 'Fisiologia, esame tra 20 giorni · 0 di 4 step oggi, tutti i piani · 1 in ritardo', 'O3 il ritardo detto a parole (%s)' % testo('.og-stato'))
    pg.click('.og-stato'); pg.wait_for_selector('#piano-oggi'); ok(pg.evaluate("() => [UI.scheda, UI.studioVista]") == ['studio', 'piano'], 'O3 la riga porta al Piano')
    pg.evaluate("() => vai('oggi')"); righe = pg.locator('.ripassa .voce-lista'); att = pg.evaluate("() => CodaRipasso.dovuti(undefined, true).slice(0, 5).map(e => e.titolo.replace(/^[^\\p{L}]+/u, ''))")
    vis = [t.split('\n')[0].strip() for t in righe.all_inner_texts()]; ok(vis == att and 1 < len(vis) <= 5, 'O4 i ripassi dovuti, al massimo 5 righe (%s)' % vis)
    righe.filter(has_text='Quiz da rifare').click(); pg.wait_for_selector('.visore .qz-cert, .visore [data-k]'); q = testo('.visore'); ok('da rifare' in q.lower(), 'O4 la riga apre il ripasso (%s)' % q[:60])
    # O5: una risposta, poi si chiude a metà: il quiz si riprende da «Adesso»
    pg.locator('.visore .qz-cert button').first.click(); pg.locator('.visore [data-k]').first.click(); pg.wait_for_function("() => typeof quizDaRiprendere === 'function' && !!quizDaRiprendere()"); pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('dialog[open]')"); pg.evaluate("() => vai('oggi')")
    ok('Riprendi' in testo('.adesso') and pg.locator('.agenda-oggi input').count() == 1, 'O5 quiz da riprendere in «Adesso», campo rapido nell’Agenda (%s)' % testo('.adesso')[:140])
    l = pg.evaluate(FUORI); pg.set_viewport_size({'width': 780, 'height': 360}); l += pg.evaluate(FUORI); pg.set_viewport_size({'width': 1180, 'height': 820}); l += pg.evaluate(FUORI); ok(not l, 'O7 niente fuori schermo o tagliato a 360, 780 e 1180 px (%s)' % l[:4])
    so = pg.evaluate("() => CodaRipasso.dovuti(undefined, true).find(e => e.sorgente === 'carte').sotto"); ok(so == '14 da ripassare + 6 nuove · ricordo più basso: medio', 'O2 il ricordo delle carte dice che è quello della più debole (%s)' % so)
    pg = pagina(False); pg.evaluate(accendi); pg.wait_for_selector('.primo-passo'); ok(pg.locator('.primo-passo').count() == 3 and pg.locator('.og-stato, .ripassa').count() == 0, 'O6 senza dati: «Inizia in 3 passi», niente stato né ripassi')
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI: %s' % (len(err), err)))
raise SystemExit(1 if err else 0)
