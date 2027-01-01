"""26/12/2026 (N59, D): «Inizia» nel layout nuovo. Il timer parte solo dopo che qualcosa si è aperto davvero, da Home, da Studio e da «Studia ora» di Wind.
La prima attività del piano è una comprensione (L1), in quattro stati: niente di pronto, domande pronte, lezione pronta, lezione e domande.
- I1 niente di pronto: Studio con la schermata di quell'argomento, i livelli e il comando per ciò che manca in vista, senza timer; I2 domande: si aprono e parte il timer; la prova a freddo prima chiede: «Annulla» non fa partire niente;
- I9 (N92.d) col libro collegato «Inizia» segue la scala: lezione da creare anche se le domande sono pronte, a L2 l'appunto si apre e parte il timer, fatto tutto resta «Segna fatto»; il pulsante della scala e «Inizia» dicono la stessa cosa;
- I3 con la lezione si apre la lezione e parte il timer, coi minuti scritti; I4 due tocchi veloci: una finestra sola e un timer solo; I5 un pezzo che non si scarica: nessun timer;
- I7 un ripasso del piano (R1–R4) si può sempre fare: mai fatte, da rifare o tutte giuste, con o senza data futura, le domande si riaprono col timer; senza domande Studio, senza timer. «Segna fatto» resta nella sua schermata;
- I8 comprensione col quiz tutto giusto e nessuna lezione: Studio con «Crea», senza timer; con le sole flashcard il ripasso apre quelle; I6 spento: «Studia ora» di Wind apre il foglio di sempre."""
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
    # 31/12 (N92): la schermata dell'argomento, coi suoi quattro livelli, al posto del riquadro nella mappa
    IN_MAPPA = "id => { const e = document.querySelector('.rm > .rm-sc'); return UI.scheda === 'studio' && e?.dataset.v === id && e.querySelectorAll('.rm-li[data-l]').length === 4; }"
    for da in ('Home', 'Studio', 'Wind'):
        g, at = pagina(tardi=da == 'Studio'); via(g, da); si = attesa(g.wait_for_function, IN_MAPPA, arg=at['id'], timeout=9000); g.clock.run_for(17000)
        r = g.evaluate("id => { const e = document.querySelector('.rm-sc[data-v=\"' + CSS.escape(id) + '\"] .rm-cp > .btn')?.getBoundingClientRect(); return [UI.scheda, !!e && e.top >= 0 && e.bottom < innerHeight - 80, document.querySelector('.rm-cp > .btn')?.innerText, document.querySelector('.rm-sc')?.innerText]; }", at['id'])
        ok(si and r[0] == 'studio' and r[1] and re.match('Crea |Collega il libro', r[2] or '') and all('L%d' % n in (r[3] or '') for n in (1, 2, 3, 4)) and not g.evaluate(APERTI) and g.evaluate(TIMER) is None and g.evaluate('() => __avvii') == 0, 'I1 %s, niente di pronto: Studio con la schermata dell’argomento e il comando per ciò che manca in vista, senza timer' % da, [si, r, g.evaluate(APERTI), g.evaluate(TIMER)]); g.context.close()
        g, at = pagina(dom=True, tardi=da == 'Studio'); via(g, da); q = attesa(g.wait_for_selector, 'dialog.visore', timeout=9000); g.clock.run_for(1000); t = g.evaluate(TIMER); a = g.evaluate(APERTI)
        ok(q and any('Domande pronte' in x for x in a) and t and at['id'].endswith('|' + t['k']) and g.evaluate('() => __avvii') == 1, 'I2 %s, domande pronte: si aprono e parte il timer' % da, [q, a, t]); g.context.close()
        for dom in (False, True):
            g, at = pagina(lez=True, dom=dom, tardi=da == 'Studio'); via(g, da); q = attesa(g.wait_for_selector, 'dialog.visore', timeout=9000); g.clock.run_for(1000); t = g.evaluate(TIMER); a = g.evaluate(APERTI)
            m = g.evaluate("k => Studio.pkPiani().flatMap(p => p.giorni.flatMap(g => g.voci)).find(v => v.k === k).min", at['id'].split('|')[2])
            ok(q and any('Parte 1' in x or 'Lezione pronta' in x for x in a) and t and at['id'].endswith('|' + t['k']) and t['durata'] == m and g.evaluate('() => __avvii') == 1, 'I3 %s, lezione pronta%s: si apre la lezione e parte il timer (%s min)' % (da, ' e domande' if dom else '', m), [q, a, t, m]); g.context.close()
    # I9 (N92.d): col libro collegato l'ordine è quello della scala, uno solo
    LIBRO = """async ([id, liv, lez]) => { const [, pid, k] = id.split('|'), p = JSON.parse(JSON.stringify(Studio.pkPiani().find(x => x.id === pid))), v = p.giorni.flatMap(g => g.voci).find(x => x.k === k);
      Stato.salva({ id: 'l-x', type: 'libro', updatedAt: 0, nome: 'Biologia generale', materia: 'Biologia', fonte: 'auto', mappa: null, pdf: [{ id: 'drv-lx', nome: 'Biologia.pdf', pagine: 10 }] });
      for (const y of p.giorni) for (const w of y.voci) if (w.uid === v.uid) w.sorgenteRef = { fileId: 'drv-lx', nomeFile: 'Biologia.pdf', pagine: [1, 2] };
      if (liv === 2) { v.livelloCognitivo = 1; v.livelloFino = 2; } PianiAI.salvaPiano(p);
      if (lez) Stato.salva({ id: 'lez-prova', type: 'lezione', v: 1, updatedAt: 0, fileId: 'l-x', pagine: [1, 2], piano: k, titolo: 'Lezione pronta', livello: 'media', pos: 1, schermate: [1, 2].map(n => ({ concetto: 'Parte ' + n, pagine: [n], livello: 'media', testo: 'Testo ' + n + ' [p. ' + n + '].', domande: [] })) }); await Stato.scritto(); }"""
    BTN = "() => document.querySelector('.rm-cp > .btn')?.innerText.trim()"
    for da in ('Home', 'Studio', 'Wind'):
        g, at = pagina(dom=True, tardi=da == 'Studio'); g.evaluate(LIBRO, [at['id'], 1, False]); via(g, da); q = attesa(g.wait_for_function, IN_MAPPA, arg=at['id'], timeout=9000); g.clock.run_for(17000); x = [q, g.evaluate(BTN), g.evaluate(APERTI), g.evaluate(TIMER), g.evaluate('() => __avvii')]
        ok(q and x[1] == 'Crea la lezione' and not x[2] and x[3] is None and x[4] == 0, 'I9 %s, domande pronte ma lezione da creare: Studio con «Crea la lezione», come la scala, senza timer' % da, x); g.context.close()
    g, at = pagina(dom=True); g.evaluate(LIBRO, [at['id'], 2, True]); via(g, 'Home'); q = attesa(g.wait_for_selector, '.visore', timeout=9000); g.clock.run_for(1000); t = g.evaluate(TIMER); x = [q, g.evaluate("() => document.querySelector('.visore')?.innerText.slice(0, 200)"), t, g.evaluate("() => Stato.tutti('appunto').filter(a => !a.deleted).length"), g.evaluate("() => !!document.querySelector('.visore textarea, .visore [contenteditable]')")]
    ok(q and 'Domande pronte' not in (x[1] or '') and x[4] and t and at['id'].endswith('|' + t['k']) and g.evaluate('() => __avvii') == 1, 'I9 lezione vista, tocca a L2: si apre l’appunto da scrivere e parte il timer', x); g.context.close()
    g, at = pagina(dom=True); g.evaluate(LIBRO, [at['id'], 1, True]); via(g, 'Home'); q = attesa(g.wait_for_function, IN_MAPPA, arg=at['id'], timeout=9000); g.clock.run_for(17000); x = [q, g.evaluate(BTN), g.evaluate(APERTI), g.evaluate(TIMER)]
    ok(q and x[1] == 'Segna fatto' and not x[2] and x[3] is None, 'I9 lezione vista e attività di solo L1: Studio con «Segna fatto», senza timer', x)
    # B, 1/1: le domande mai fatte non si perdono: nella stessa schermata, intere sopra la barra, un tocco e si aprono
    QZ = '.rm-li[data-l="3"] .rm-rg'; s = g.evaluate("q => { const e = [...document.querySelectorAll(q)].find(x => /Quiz/.test(x.innerText)), r = e?.getBoundingClientRect(); return e && [e.innerText, r.top >= 0 && r.bottom <= document.querySelector('.tabbar').getBoundingClientRect().top]; }", QZ); g.locator(QZ, has_text='Quiz').click(); a = attesa(g.wait_for_selector, 'dialog.visore', timeout=9000) and g.evaluate(APERTI)
    ok(s and '6 domande, da fare' in s[0] and s[1] and a and 'Domande pronte' in a[0], 'I9 lì accanto le domande mai fatte si vedono senza scorrere, e un tocco le apre', [s, a]); g.context.close()
    # senza il pezzo dei materiali (non si scarica) il primo passo è la prova a freddo, che prima chiede
    g, at = pagina(dom=True, senza='studio-nuovo.js'); via(g, 'Home'); c = attesa(g.wait_for_selector, '.dialogo-sfondo', timeout=9000); g.clock.run_for(20000); fermo = g.evaluate(TIMER) is None
    g.locator('.dialogo-sfondo button', has_text='Annulla').click(); g.clock.run_for(17000); no = g.evaluate('() => __avvii') == 0; via(g, 'Home'); g.wait_for_selector('.dialogo-sfondo'); g.locator('.dialogo-sfondo button', has_text='Inizia').click(); q = attesa(g.wait_for_selector, 'dialog.visore', timeout=9000); g.clock.run_for(3000); t = g.evaluate(TIMER)
    ok(c and fermo and no and q and t and g.evaluate('() => __avvii') == 1, 'I2 prova a freddo: mentre chiede e dopo «Annulla» nessun timer; «Inizia» la apre e parte', [c, fermo, no, q, t]); g.context.close()
    # I7: ogni stato delle domande, per i quattro ripassi dello stesso argomento
    STATI = [('nessuna domanda', None), ('mai fatte', {}), ('da rifare', {'esito': False}), ('sbagliate, data futura', {'esito': False, 'due': 1}), ('tutte giuste', {'esito': True}), ('tutte giuste, data futura', {'esito': True, 'due': 1})]
    SOLO = """async ([k, st]) => { await Studio.pronto(); const p = Studio.pkPiani()[0], q = ymd(oggi());
      for (const y of p.giorni) for (const v of y.voci) if (v.k !== k && Studio.dataVoce(v, y, p.id) <= q) Studio.segnaStepAMano(v.k, p, true);
      if (st) { Stato.salva({ id: 'qc-prova', type: 'qcreato', updatedAt: 0, creato: '2027-01-10T10:00:00', titolo: 'Domande pronte', argomento: 'Domande pronte', materia: 'Biologia', pianoId: p.id, voceId: p.giorni.flatMap(y => y.voci).find(v => v.uid === 'U1' && v.livelloCognitivo === 1 && !v.isRipassoFSRS).k, domande: [1, 2, 3, 4, 5, 6].map(n => ({ id: 'd' + n, t: 'mcq', c: 'Tema', d: 'Domanda ' + n + '?', o: ['Giusta', 'B', 'C', 'D', 'E'], r: 0, e: 'Perché sì.' })) });
        if ('esito' in st) for (let n = 1; n <= 6; n++) Stato.salva({ id: 'sq-d' + n, type: 'statq', updatedAt: 0, sk: 'qc-prova', n: 1, ok: st.esito ? 1 : 0, esito: st.esito, ...(st.due ? { neuro: { due: ymd(piuGiorni(oggi(), 3)), ultimo: ymd(piuGiorni(oggi(), -1)), iv: 4, tag: [] } } : {}) }); }
      await Stato.scritto(); return 'v|' + p.id + '|' + k; }"""
    def ripasso(k, st, extra=''):
        c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(c, forza=True); g = c.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.clock.install(time='2027-01-11T09:20:00+01:00')
        g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar'); g.evaluate(CREA, ['BIO', 'Biologia', 10, 40, {'gradino': 1}, 'ai-r1']); g.evaluate('() => Stato.scritto()'); d = g.evaluate("k => { for (const p of Studio.pkPiani()) for (const y of p.giorni) for (const v of y.voci) if (v.k === k) return Studio.dataVoce(v, y, p.id); }", k)
        g.evaluate("() => localStorage.setItem('imc-rami', '1')"); g.clock.set_system_time(d + 'T09:20:00+01:00'); g.reload(); g.wait_for_selector('.tabbar'); i = g.evaluate(SOLO, [k, st]); g.evaluate(extra or '() => 0'); g.reload(); g.wait_for_selector('.rm-min'); g.wait_for_function("i => document.querySelector('.rm-b.capo > .rm-apri')?.dataset.v === i", arg=i); return g, i
    PASSO = "() => [document.querySelector('.rm-cp > .btn')?.innerText, [...document.querySelectorAll('.tendina-menu button')].some(e => e.innerText.trim() === 'Segna fatto')]"
    for r in (1, 2, 3, 4):
        for nome, st in STATI:
            g, i = ripasso('BIO~r1~U1~R%d' % r, st); g.get_by_role('button', name='Inizia', exact=True).click(); q = attesa(g.wait_for_selector, 'dialog.visore', timeout=9000) if st is not None else attesa(g.wait_for_function, IN_MAPPA, arg=i, timeout=9000); g.clock.run_for(1000 if st is not None else 17000); t, a = g.evaluate(TIMER), g.evaluate(APERTI)
            if st is None: ok(q and t is None and not a and re.match('Crea ', g.evaluate(PASSO)[0] or ''), 'I7 R%d, %s: Studio con «Crea il quiz», senza timer' % (r, nome), [q, t, a, g.evaluate(PASSO)])
            else: ok(q and len(a) == 1 and 'omand' in a[0] and t and i.endswith('|' + t['k']), 'I7 R%d, %s: le domande si aprono e parte il timer' % (r, nome), [q, t, a, g.evaluate(PASSO)])
            if r == 1 and st and st.get('esito'):
                g.keyboard.press('Escape'); attesa(g.wait_for_function, "() => !document.querySelector('dialog.visore')", timeout=5000); g.evaluate("() => { document.querySelector('dialog.visore')?.remove(); }"); g.locator('.tabbar button', has_text='Studio').click(); g.locator('.rm-gg [data-v="%s"]' % i).first.click(); g.wait_for_selector('.rm-sc .rm-li[data-l]'); g.locator('.rm-st .tendina-btn').click(); g.wait_for_selector('.tendina-menu'); ok(g.evaluate(PASSO)[1], 'I7 «Segna fatto» resta nella schermata dell’argomento', g.evaluate(PASSO))
            g.context.close()
    g, i = ripasso('BIO~r1~U1~L1-1', {'esito': True}); g.get_by_role('button', name='Inizia', exact=True).click(); q = attesa(g.wait_for_function, IN_MAPPA, arg=i, timeout=9000); g.clock.run_for(17000); x = [q, g.evaluate(TIMER), g.evaluate(APERTI), g.evaluate(PASSO)]
    ok(q and x[1] is None and not x[2] and re.match('Crea |Nuovo |Collega il libro', x[3][0] or ''), 'I8 comprensione, quiz tutto giusto e nessuna lezione: Studio, senza timer né richiamo', x); g.context.close()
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
