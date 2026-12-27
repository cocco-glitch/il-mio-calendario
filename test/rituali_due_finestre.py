"""26/12/2026: i fogli «Inizia la giornata» e «Chiudi la giornata» riscrivevano TUTTI i campi del giorno com'erano all'apertura, e cancellavano ciò che
era stato segnato intanto (nell'altra finestra, su un altro dispositivo, o in un foglio aperto sopra). Ora scrivono solo ciò che si tocca lì.
- R1 una finestra sola: scheda a memoria con voto → «Annulla» sul richiamo → «Fatto»: il ripasso serale resta segnato; tolto apposta, resta tolto;
- R2 chiusura: sonno, energia e ripasso segnati altrove restano; ciò che si tocca qui si scrive;
- R3 mattino: idem, e un campo svuotato apposta resta vuoto; l'ora proposta e mai toccata non copre quella scritta altrove;
- R4 step spostati a domani altrove: l'elenco resta, e lo step si può ancora riportare a oggi. Uso: python3 test/rituali_due_finestre.py"""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, FERMO
srv, _ = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner'); K = 'g-2026-11-12'
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:300]))
    if not c: err.append(m)
G = "() => { const g = Stato.prendi('g-2026-11-12') || {}; return Object.fromEntries(['mattino', 'chiuso', 'sonno', 'energia', 'focus', 'ora', 'dove', 'intenzione', 'ripassoSerale', 'spostati'].filter(k => g[k] !== undefined && g[k] !== '').map(k => [k, g[k]])); }"
with sync_playwright() as p:
    b = p.chromium.launch()
    def due(quando, giorno, n=2):
        c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(c); l = []
        for i in range(n):
            pg = c.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.clock.install(time='2026-11-12T%s:00+01:00' % quando); pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function('() => !!Studio.pkPiano()'); l.append(pg)
        if giorno is not None: l[0].evaluate("g => Stato.salva({ id: 'g-2026-11-12', type: 'giorno', updatedAt: 0, data: '2026-11-12', ...g })", giorno); l[-1].wait_for_function("() => !!Stato.prendi('g-2026-11-12')")
        return l
    def altrove(z, a, js):
        """Un cambiamento fatto nell'altra finestra, arrivato in questa."""
        z.evaluate("async js => { const r = { ...(Stato.prendi('g-2026-11-12') || { id: 'g-2026-11-12', type: 'giorno', updatedAt: 0, data: '2026-11-12' }) }; Object.assign(r, js); await Stato.salva(r); }", js); a.wait_for_function("([k, v]) => JSON.stringify((Stato.prendi('g-2026-11-12') || {})[k]) === JSON.stringify(v)", arg=[list(js)[0], js[list(js)[0]]])
    def apri(pg, f): pg.evaluate("f => new Promise(k => conRituali(R => { R[f](); k(); }))", f); pg.wait_for_selector('.foglio .chips'); pg.wait_for_function(FERMO); return pg.locator('.foglio').last   # 27/12: entrando sale di 56 px in 230 ms: un tocco cominciato prima finiva fuori dal pulsante (CI 52107178235)
    def fatto(pg): pg.locator('.foglio').last.locator('button', has_text='Fatto').last.click(); pg.wait_for_selector('.foglio', state='detached'); return pg.evaluate(G)
    # R1
    for togli in (False, True):
        a, = due('21:30', {'mattino': True, 'sonno': 7}, 1); a.evaluate("() => { const id = Studio.schedeDi(Studio.trovaSotto('C2.1').sub)[0].id; return Stato.salva({ id: 'prog-' + id, type: 'progresso', updatedAt: 0, fatta: true, data: '2026-11-12' }); }")
        f = apri(a, 'chiusura'); f.locator('button', has_text='Fallo adesso').click(); a.locator('button[aria-label^="A memoria: "]').click(); a.fill('textarea[aria-label="Cosa ricordi delle pagine"]', 'Membrana'); a.get_by_role('button', name='Ho finito: confronta').click(); a.get_by_role('button', name='Molto', exact=True).click()
        a.wait_for_selector('button[aria-label^="Fatto: "]'); a.locator('.foglio').last.locator('button', has_text='Annulla').click(); a.wait_for_function("() => document.querySelectorAll('.foglio').length === 1"); box = a.locator('.foglio .interruttore input'); visto = box.is_checked()
        if togli: a.locator('.foglio .interruttore').click(); r = [visto, fatto(a)]; ok(r[0] and not r[1].get('ripassoSerale'), 'R1 tolto apposta: resta tolto', r)
        else: r = [visto, fatto(a)]; ok(r[0] is True and r[1].get('ripassoSerale') is True, 'R1 scheda a memoria, «Annulla», «Fatto»: il ripasso serale resta, e si vedeva segnato', r)
        a.context.close()
    # R2
    a, z = due('21:30', {}); f = apri(a, 'chiusura'); altrove(z, a, {'ripassoSerale': True, 'sonno': 8, 'energia': 4}); f.locator('button.chip', has_text=re.compile(r' ?5$')).click(); r = fatto(a); ok(r == {'chiuso': True, 'focus': 5, 'sonno': 8, 'energia': 4, 'ripassoSerale': True, 'spostati': []}, 'R2 chiusura: ciò che è stato segnato altrove resta, la concentrazione toccata qui si scrive', r); a.context.close()
    a, z = due('21:30', {'sonno': 6}); f = apri(a, 'chiusura'); altrove(z, a, {'sonno': 8}); f.locator('button.chip', has_text='7 h').click(); r = fatto(a); ok(r.get('sonno') == 7, 'R2 stesso campo cambiato nei due posti: vale quello toccato qui, che si vede', r); a.context.close()
    # R3
    a, z = due('08:30', {}); f = apri(a, 'apriMattino'); altrove(z, a, {'sonno': 8, 'ora': '15:30', 'dove': 'biblioteca'}); f.locator('button.chip', has_text='3').first.click(); r = fatto(a)
    ok([r.get(k) for k in ('mattino', 'sonno', 'energia', 'ora', 'dove')] == [True, 8, 3, '15:30', 'biblioteca'], 'R3 mattino: sonno, ora e luogo scritti altrove restano (l’ora proposta qui non li copre)', r); ok('15:30' in r.get('intenzione', '') and 'biblioteca' in r.get('intenzione', ''), 'R3 e l’intenzione dice quelli', r); a.context.close()
    a, z = due('08:30', {'sonno': 7, 'ora': '15:30', 'dove': 'biblioteca'}); f = apri(a, 'apriMattino'); altrove(z, a, {'energia': 4}); f.locator('input[type=time]').fill(''); f.locator('button.chip', has_text='Biblioteca').click(); r = fatto(a)
    ok(r == {'mattino': True, 'sonno': 7, 'energia': 4}, 'R3 ora e luogo svuotati apposta restano vuoti', r); a.context.close()
    a, = due('08:30', None, 1); f = apri(a, 'apriMattino'); r = fatto(a); ok(r.get('ora') == '09:00' and '09' in r.get('intenzione', ''), 'R3 da soli, l’ora proposta si salva come prima', r); a.context.close()
    # R4
    a, z = due('21:30', {}); oggi = a.evaluate("() => Studio.vociDelGiorno(oggi()).filter(x => !x.v.speciale && x.p.modo !== 'raffinamento' && !Studio.stepFatto(x.v.k, x.p)).map(x => x.v.k)"); ok(len(oggi) > 0, 'R4 (preparazione) c’è uno step di oggi', oggi)
    apri(a, 'chiusura'); f = apri(z, 'chiusura'); f.locator('button.chip', has_text='Sposta a domani').first.click(); s = fatto(z)['spostati']; a.wait_for_function("() => (Stato.prendi('g-2026-11-12').spostati || []).length === 1"); r = fatto(a); ok(len(s) == 1 and r.get('spostati') == s, 'R4 step spostato altrove: l’elenco resta', [s, r])
    f = apri(a, 'chiusura'); f.locator('button.chip.attivo', has_text='→ domani').click(); r = [fatto(a).get('spostati'), a.evaluate("k => Studio.vociDelGiorno(oggi()).some(x => x.v.k === k)", s[0])]; ok(r == [[], True], 'R4 e lo step si riporta a oggi', r); b.close()
srv.shutdown(); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); raise SystemExit(1 if err else 0)
