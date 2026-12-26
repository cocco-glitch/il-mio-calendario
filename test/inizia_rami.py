"""26/12/2026 (N59, D): «Inizia» nel layout nuovo. Il timer parte solo dopo che qualcosa si è aperto davvero, da Home, da Studio e da «Studia ora» di Wind.
La prima attività del piano è una comprensione (L1), in quattro stati: niente di pronto, domande pronte, lezione pronta, lezione e domande.
- I1 niente di pronto: Studio con quell'attività aperta nella mappa e gli strumenti in vista, senza timer; I2 domande: si aprono e parte il timer; la prova a freddo prima chiede: «Annulla» non fa partire niente;
- I3 con la lezione si apre la lezione e parte il timer, coi minuti scritti; I4 due tocchi veloci: una finestra sola e un timer solo; I5 un pezzo che non si scarica: nessun timer;
- I6 spento: «Studia ora» di Wind apre il foglio di sempre."""
from playwright.sync_api import sync_playwright
import re
from comune import servi, ruolo_url, chiudi_rete, attesa
from comune_ricalcola import CREA
from comune_rami import ATTESO, IN_HOME, PRONTO
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
APERTI = "() => [...document.querySelectorAll('dialog[open], .visore, .foglio-sfondo')].map(e => e.className + ': ' + e.innerText.slice(0, 60).replace(/\\n/g, ' '))"
TIMER = "() => Timer.attivo() ? JSON.parse(localStorage.getItem('imc-timer')) : null"
with sync_playwright() as p:
    b = p.chromium.launch()
    def pagina(lez=False, dom=False, acceso=True, senza='', tardi=False):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(ctx, forza=True)
        g = ctx.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.clock.install(time='2027-01-11T09:20:00+01:00'); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar')
        g.evaluate(CREA, ['BIO', 'Biologia', 10, 16, {'gradino': 1}, 'ai-r1']); g.evaluate('() => Stato.scritto()'); at = g.evaluate(ATTESO); liv = g.evaluate(PRONTO, [at['id'], lez, dom])
        g.evaluate("() => localStorage.setItem('imc-mascotte', '1')")   # nelle prove Wind parte solo se chiesto
        if senza: g.route('**/' + senza + '*', lambda r: r.abort())
        if acceso: g.evaluate("() => localStorage.setItem('imc-rami', '1')")
        if tardi:   # il giorno dopo, con le attività di quel giorno già fatte: tocca a quella rimasta indietro, che in Studio ha la riga «Adesso»
            g.clock.set_system_time('2027-01-12T09:20:00+01:00'); g.reload(); g.wait_for_selector('.tabbar'); g.evaluate("async () => { await Studio.pronto(); for (const x of studioDiOggi()) if (!x.prova) Studio.segnaStepAMano(x.v.k, x.p, true); await Stato.scritto(); }")
        g.reload(); g.wait_for_selector('.tabbar'); g.evaluate('() => Studio.pronto()')
        if acceso: g.wait_for_selector('.rm-min'); assert liv == 1 and g.evaluate(IN_HOME) == at['id'], [liv, at, g.evaluate(IN_HOME)]
        g.evaluate("() => { window.__avvii = 0; const v = Timer.avvia; Timer.avvia = function (...a) { window.__avvii++; return v.apply(Timer, a); }; }"); return g, at
    def via(g, da):
        """Il tocco su «Inizia» da tre posti diversi."""
        if da == 'Wind':
            g.wait_for_function("() => typeof Mascotte !== 'undefined' && performance.now() - lungoAppena > 600"); g.locator('.rm-wind').dispatch_event('contextmenu'); g.wait_for_selector('.lungo-menu'); g.wait_for_function('() => performance.now() - lungoAppena > 600'); g.locator('.lungo-menu button', has_text='Studia ora').click(); return
        if da == 'Studio': g.locator('.tabbar button', has_text='Studio').click(); g.locator('.rm-rg.ora').click(); return
        g.get_by_role('button', name='Inizia', exact=True).click()
    IN_MAPPA = "id => { const e = document.querySelector('.rm-gg [data-v=\"' + CSS.escape(id) + '\"]'), p = document.querySelector('.rm-pan'); return !!e && e.getAttribute('aria-expanded') === 'true' && !!p && p.querySelectorAll('.rm-nd').length > 3; }"
    for da in ('Home', 'Studio', 'Wind'):
        g, at = pagina(tardi=da == 'Studio'); via(g, da); si = attesa(g.wait_for_function, IN_MAPPA, arg=at['id'], timeout=9000); g.clock.run_for(17000)
        r = g.evaluate("id => { const e = document.querySelector('.rm-gg [data-v=\"' + CSS.escape(id) + '\"]')?.getBoundingClientRect(); return [UI.scheda, !!e && e.top >= 0 && e.bottom < innerHeight - 80, document.querySelector('.rm-pan > .btn')?.innerText, document.querySelector('.rm-pan')?.innerText]; }", at['id'])
        ok(si and r[0] == 'studio' and r[1] and re.match('Crea ', r[2] or '') and 'Da creare' in (r[3] or '') and not g.evaluate(APERTI) and g.evaluate(TIMER) is None and g.evaluate('() => __avvii') == 0, 'I1 %s, niente di pronto: Studio con l’attività aperta e gli strumenti, senza timer' % da, [si, r, g.evaluate(APERTI), g.evaluate(TIMER)]); g.context.close()
        g, at = pagina(dom=True, tardi=da == 'Studio'); via(g, da); q = attesa(g.wait_for_selector, 'dialog.visore', timeout=9000); g.clock.run_for(1000); t = g.evaluate(TIMER); a = g.evaluate(APERTI)
        ok(q and any('Domande pronte' in x for x in a) and t and at['id'].endswith('|' + t['k']) and g.evaluate('() => __avvii') == 1, 'I2 %s, domande pronte: si aprono e parte il timer' % da, [q, a, t]); g.context.close()
        for dom in (False, True):
            g, at = pagina(lez=True, dom=dom, tardi=da == 'Studio'); via(g, da); q = attesa(g.wait_for_selector, 'dialog.visore', timeout=9000); g.clock.run_for(1000); t = g.evaluate(TIMER); a = g.evaluate(APERTI)
            m = g.evaluate("k => Studio.pkPiani().flatMap(p => p.giorni.flatMap(g => g.voci)).find(v => v.k === k).min", at['id'].split('|')[2])
            ok(q and any('Parte 1' in x or 'Lezione pronta' in x for x in a) and t and at['id'].endswith('|' + t['k']) and t['durata'] == m and g.evaluate('() => __avvii') == 1, 'I3 %s, lezione pronta%s: si apre la lezione e parte il timer (%s min)' % (da, ' e domande' if dom else '', m), [q, a, t, m]); g.context.close()
    # senza il pezzo dei materiali (non si scarica) il primo passo è la prova a freddo, che prima chiede
    g, at = pagina(dom=True, senza='studio-nuovo.js'); via(g, 'Home'); c = attesa(g.wait_for_selector, '.dialogo-sfondo', timeout=9000); g.clock.run_for(20000); fermo = g.evaluate(TIMER) is None
    g.locator('.dialogo-sfondo button', has_text='Annulla').click(); g.clock.run_for(17000); no = g.evaluate('() => __avvii') == 0; via(g, 'Home'); g.wait_for_selector('.dialogo-sfondo'); g.locator('.dialogo-sfondo button', has_text='Inizia').click(); q = attesa(g.wait_for_selector, 'dialog.visore', timeout=9000); g.clock.run_for(3000); t = g.evaluate(TIMER)
    ok(c and fermo and no and q and t and g.evaluate('() => __avvii') == 1, 'I2 prova a freddo: mentre chiede e dopo «Annulla» nessun timer; «Inizia» la apre e parte', [c, fermo, no, q, t]); g.context.close()
    # I4 due tocchi nello stesso istante, e un terzo mentre il pezzo si scarica
    for nome, k in (('niente', {}), ('domande', {'dom': True}), ('lezione', {'lez': True})):
        g, at = pagina(**k); g.evaluate("() => { const b = [...document.querySelectorAll('button')].find(x => x.innerText.trim() === 'Inizia'); b.click(); b.click(); setTimeout(() => b.click(), 1200); }"); g.clock.run_for(3000)
        if k: attesa(g.wait_for_selector, 'dialog.visore', timeout=9000)
        g.clock.run_for(1500)
        a = g.evaluate(APERTI); n = g.evaluate('() => __avvii'); ok(len(a) == (0 if nome == 'niente' else 1) and n == (0 if nome == 'niente' else 1), 'I4 tre tocchi veloci, %s: %d finestre, %d timer' % (nome, len(a), n), [a, n]); g.context.close()
    g, at = pagina(lez=True, senza='lezione.js'); via(g, 'Home'); g.clock.run_for(17000); ok(g.evaluate(TIMER) is None and not g.evaluate(APERTI), 'I5 il pezzo della lezione non si scarica: nessun timer', [g.evaluate(TIMER), g.evaluate(APERTI)]); g.context.close()
    g, at = pagina(lez=True); g.evaluate("async () => { await caricaChunk('assistente.js', () => typeof AssistenteAI !== 'undefined'); AssistenteAI.esegui({ tipo: 'studia_ora' }); }"); q = attesa(g.wait_for_selector, 'dialog.visore', timeout=9000); g.clock.run_for(1000); t = g.evaluate(TIMER); ok(q and t and at['id'].endswith('|' + t['k']), 'I3 «studia ora» scritto a Wind: la stessa lezione, col timer', [q, t]); g.context.close()
    g, at = pagina(acceso=False); g.evaluate("() => apriStudiaOra()"); g.wait_for_selector('.foglio-sfondo'); atteso = g.locator('.foglio-sfondo h2, .foglio-titolo').first.inner_text(); g.keyboard.press('Escape'); g.wait_for_function("() => !document.querySelector('.foglio-sfondo')")
    g.wait_for_function("() => typeof Mascotte !== 'undefined'"); g.evaluate("() => Mascotte.scorciatoie().find(x => x && x.t === 'Studia ora').f()"); si = attesa(g.wait_for_selector, '.foglio-sfondo', timeout=9000)
    ok(si and g.locator('.foglio-sfondo h2, .foglio-titolo').first.inner_text() == atteso and g.evaluate(TIMER) is None, 'I6 spento: «Studia ora» apre il foglio di sempre («%s»)' % atteso); g.context.close(); b.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\n%d FALLITI: %s' % (len(err), err[:6])); raise SystemExit(1 if err else 0)
