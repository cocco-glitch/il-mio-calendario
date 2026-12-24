# Test blocco 5 (motore unificato, N4): riquadro «Consolida» a fine quiz nell'app (decisione utente 26/11: niente modale).
# Quiz C-3.1.1-1 in Allenamento Neuro: 1 illusione (certezza 3, sbagliata) → riquadro prima di «Da rivedere» con
# carte e blocco note; «Entrambi» crea la carta comparativa e apre l'appunto Cornell con origine; poi un giro tutto
# giusto: nessun riquadro e riga «Tutto solido». 0 chiamate AI.
import json, re, subprocess, sys, time, socket
from playwright.sync_api import sync_playwright

from comune import apri_pieghe, attesa, chiudi_rete, disco, ruolo_url, servi   # U-121(R15): porta scelta dal sistema (prima 8766 fissa), rete esterna chiudibile con IMC_RETE_CHIUSA=1; K-12: goto con ?ruolo=owner
srv, BASE = servi()
err, rete_ai = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
TROVA = """async () => { const B = await Banca.carica(3); const N = s => String(s).replace(/<[^>]+>/g, ' ').replace(/[^A-Za-z0-9àèéìòù]+/g, '').toLowerCase();
    const vis = N(document.querySelector('.qz-domanda').textContent);
    const c = B.domande.filter(d => d.sk==='C-3.1.1-1').map(d => ({ d, k: N(d.q).slice(0, 40) })).filter(x => x.k && vis.includes(x.k)).sort((a, b) => b.k.length - a.k.length);
    return c.length ? c[0].d : null; }"""
def rispondi(pg, giusto):
    pg.click('.qz-cert [data-cert="3"]')
    d = pg.evaluate(TROVA)
    assert d, 'domanda mostrata non trovata nella banca'
    if d['t'] == 'mcq':
        # bottone più simile (bigrammi, Dice) a ciascuna opzione: robusto a formule e markup resi diversamente
        pg.evaluate("""([o, giusto]) => { const N = s => String(s).replace(/<[^>]+>/g, ' ').replace(/[^A-Za-z0-9àèéìòù]+/g, '').toLowerCase();
            const bg = s => { const m = new Map(); for (let i = 0; i < s.length - 1; i++) { const g = s.slice(i, i + 2); m.set(g, (m.get(g) || 0) + 1); } return m; };
            const dice = (a, b) => { const A = bg(a), B = bg(b); let c = 0, n = 0; A.forEach((v, g) => { c += Math.min(v, B.get(g) || 0); n += v; }); B.forEach(v => { n += v; }); return n ? 2 * c / n : 0; };
            const b = [...document.querySelectorAll('.qz-opz-b')], t = b.map(x => N(x.textContent));
            const sim = t.map(x => o.map(y => dice(x, N(y))));
            const giu = sim.map(r => r.indexOf(Math.max(...r)) === 0);
            const i = giusto ? sim.map(r => r[0]).indexOf(Math.max(...sim.map(r => r[0]))) : giu.indexOf(false);
            b[i].click(); }""", [d['o'], giusto])
    else:
        pg.fill('#qz-ans', d['a'][0] if giusto else 'risposta volutamente sbagliata zzz'); pg.click('.qz-fill button[type=submit]')
    pg.wait_for_selector('#qz-why')
    return d
def giro(pg, sbagliate):
    prima = None
    n = pg.locator('.qz-metro span').count()
    for k in range(n):
        if k: pg.click('[data-az=avanti]')
        d = rispondi(pg, k >= sbagliate)
        if k == 0: prima = d
    pg.click('[data-az=avanti]'); pg.wait_for_selector('.qz-punti')
    return prima
try:
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}).new_page(); chiudi_rete(pg.context)
        pg.add_init_script("try { localStorage.setItem('imc-quiz-modo','neuro') } catch (e) {}")
        pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        for host in ['api.groq.com', 'generativelanguage.googleapis.com', 'api.xkiro.com', 'api.cohere.com', 'router.requesty.ai']:
            pg.route('https://' + host + '/**', lambda route: (rete_ai.append(route.request.url), route.abort()))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_timeout(1500)
        # v0.82.1: l'esame di esempio è il 10/12; negli ultimi 3 giorni la modalità esame non dà carte nuove. Qui non si prova quella regola
        pg.evaluate("() => Stato.salva({ ...imp(), modoEsame: 'no' }, true)")
        pg.evaluate("() => { const t = trovaScheda('C-3.1.1-1'); QuizApp.apri(t.pk, t.m, t.micro, t.s); }")
        pg.wait_for_selector('.qz-domanda', timeout=8000)
        d0 = giro(pg, 1)
        pg.wait_for_selector('.finequiz', timeout=8000)
        ok(pg.locator('.foglio').count() == 0, 'nessuna finestra modale sopra il risultato')
        pg.locator('.finequiz').scroll_into_view_if_needed(); pg.screenshot(path='test/finequiz-riquadro.png')
        ordine = pg.evaluate("(() => { const b = document.querySelector('.qz-carta'), f = b.querySelector('.finequiz'), h3 = b.querySelector(':scope > h3'); return !!h3 && !!(f.compareDocumentPosition(h3) & Node.DOCUMENT_POSITION_FOLLOWING); })()")
        ok(ordine, 'riquadro prima di «Da rivedere»')
        t = pg.inner_text('.finequiz')
        ok('1 illusione' in t and 'Flashcard mirate' in t and 'Blocco note' in t and 'Entrambi' in t and 'Lascia decidere' in t, 'riquadro: 1 illusione e le opzioni (%s)' % t.replace('\n', ' | ')[:160])
        ok(pg.locator('[data-az=errori]').is_visible() and pg.locator('.qz-carta h3').is_visible(), '«Rifai solo gli errori» e «Da rivedere» restano visibili e cliccabili')
        ok(pg.evaluate("Carte.carteDi('mz-errori').length") == 0, "carteAuto 'proponi': nessuna carta prima della scelta")
        # blocco 6: padronanza per concetto — un record memoria 'con:' per concetto toccato, tutte le risposte contate
        nq = pg.locator('.qz-lvriga').evaluate_all("rs => rs.reduce((s, r) => s + +r.lastElementChild.textContent.split('/')[1], 0)")
        cons = pg.evaluate("Stato.tutti('memoria').filter(m => m.er.startsWith('con:C-3.1.1-1|'))")
        ok(len(cons) >= 1 and sum(m['ver'][-1][2] for m in cons) == nq and all(m['n'] == 1 for m in cons), 'padronanza: %d concetti, %d risposte su %d' % (len(cons), sum(m['ver'][-1][2] for m in cons), nq))
        ok(any(not m.get('ripiego') for m in cons) and pg.locator('.qz-concetti').count() == 1 and 'Concetti verificati' in pg.inner_text('.qz-concetti'), 'concetti dal focus della banca e riga di stato nel riquadro (%s)' % (pg.inner_text('.qz-concetti') if pg.locator('.qz-concetti').count() else '—'))
        disco(pg, 'pieno'); pg.click('[data-fine=entrambi]'); pg.locator('.finequiz b', has_text='Non ancora salvato').wait_for(state='attached'); disco(pg); pg.locator('.finequiz b', has_text='1 carta creata').wait_for(state='attached')   # 23/12
        carte = pg.evaluate("Carte.carteDi('mz-errori')")
        ok(len(carte) == 1 and carte[0]['tag'] == 'illusione' and carte[0]['mazzo'] == 'mz-err-C3.1' and carte[0]['origine']['domande'] == [d0['id']], 'una carta per la domanda, nel mazzo dello step, con origine (%s)' % json.dumps(carte)[:200])
        if d0['t'] == 'mcq':
            ok(' o «' in carte[0]['f'] and 'e non «' not in carte[0]['f'] and carte[0]['f'].rstrip().endswith('»? Perché?'), 'carta comparativa «“A” o “B”? Perché?» senza dire quale (D12)')
        ap = pg.evaluate("Stato.tutti('appunto').filter(a => a.origine && a.origine.tipo === 'quiz')")
        ok(len(ap) == 1 and ap[0]['origine']['scheda'] == 'C-3.1.1-1' and ap[0]['sub'] == 'C3.1' and '## Errori e correzioni' in ap[0]['testo'] and '## Con parole mie' in ap[0]['testo'] and '::' not in ap[0]['testo'], 'appunto Cornell con origine quiz e step collegato')
        ok(pg.locator('.appunto-titolo').count() == 1, 'si apre l\'editor dell\'appunto')
        ok(pg.evaluate("Appunti.sezioni(Stato.tutti('appunto').find(a => a.origine)).some(s => s.spunti.length >= 1)"), 'la sezione degli errori ha spunti per «Copri e ricorda»')
        pg.locator('.visore button', has_text='Chiudi').last.click(); pg.wait_for_timeout(300)
        ok(pg.locator('.appunto-titolo').count() == 0 and re.search(r'cart[ae] creat', pg.inner_text('.finequiz')) is not None and pg.locator('.finequiz button', has_text='Ripassale ora').count() == 1, 'il riquadro mostra l\'esito e «Ripassale ora»')
        # fase 8: altri modelli dal riquadro, ognuno un appunto collegato; l'appunto personale non viene mai riscritto
        pg.evaluate("(() => { const a = Stato.tutti('appunto').find(a => a.origine && !a.origine.modello); Appunti.salva({ ...a, testo: a.testo + '\\nMia nota personale' }); })()")
        ok(pg.locator('.finequiz-modelli [data-modello]').count() == 5, 'cinque modelli oltre al Cornell nel riquadro')
        for m, sez in [('errori', '## Errori e correzioni'), ('guidato', '## Domande di richiamo'), ('concetti', '## Concetti affrontati'), ('formule', '## Formule e passaggi'), ('libero', '## Con parole mie')]:
            pg.click('.finequiz-modelli [data-modello=%s]' % m); pg.wait_for_timeout(300)
            ap = pg.evaluate("m => Stato.tutti('appunto').filter(a => a.origine && a.origine.modello === m && !a.deleted)", m)
            ok(len(ap) == 1 and ap[0]['origine']['scheda'] == 'C-3.1.1-1' and ap[0]['sub'] == 'C3.1' and ap[0].get('micro') and sez in ap[0]['testo'] and pg.locator('.appunto-titolo').count() == 1, 'modello %s: appunto collegato a step e micro-step, editor aperto' % m)
            pg.locator('.visore button', has_text='Chiudi').last.click(); pg.wait_for_timeout(200)
        pg.click('.finequiz-modelli [data-modello=errori]'); pg.wait_for_timeout(300); pg.locator('.visore button', has_text='Chiudi').last.click(); pg.wait_for_timeout(200)
        tutti = pg.evaluate("Stato.tutti('appunto').filter(a => a.origine && a.origine.tipo === 'quiz' && !a.deleted)")
        ok(len(tutti) == 6 and any('Mia nota personale' in a['testo'] for a in tutti if not a['origine'].get('modello')), 'un appunto per modello, nessun doppione, nota personale intatta')
        ok(pg.evaluate("Stato.tutti('appunto').filter(a => a.sub === 'C3.1' && a.origine && !a.deleted).length") == 6, 'appunti ritrovabili dallo step per i ripassi')
        ok(carte[0]['origine']['scheda'] == tutti[0]['origine']['scheda'], 'fase 15: carta e appunto puntano alla stessa scheda del quiz')
        prima = pg.evaluate("""() => JSON.stringify([Studio.pkPiani(), Stato.tutti('memoria').filter(m => m.er.startsWith('con:'))])""")
        # v0.82.1 (decisione utente 07/12): esame fra 2 giorni → la coda automatica non dà carte nuove,
        # ma «Ripassale ora» sulle carte appena nate dagli errori le apre lo stesso
        auto = pg.evaluate("""() => { Stato.salva({ ...imp(), modoEsame: undefined }, true);
          Stato.salva({ id: 'es-finequiz', type: 'esame', updatedAt: 0, nome: 'Esame vicino', data: ymd(new Date(Date.now() + 2 * 864e5)) }, true);
          return [modalitaEsame(), Carte.coda([Carte.mazzoErrori('C-3.1.1-1')]).length]; }""")
        # 09/12: modalitaEsame() è il giorno dell'esame PIÙ VICINO; l'esame di esempio del 10/12, fra l'08 e il 10/12 reali, è più vicino
        # di quello fra 2 giorni (dava [1, 0] e il test falliva per la data). Conta che si sia negli ultimi giorni e che non escano carte nuove.
        ok(auto[0] is not None and 0 <= auto[0] <= 2 and auto[1] == 0, 'esame fra 2 giorni: nessuna carta nuova nella coda automatica (%s)' % auto)
        pg.locator('.finequiz button', has_text='Ripassale ora').click()
        pg.get_by_role('button', name='Mostra risposta', exact=True).click()
        pg.get_by_role('button', name='Bene', exact=False).click()
        ok(attesa(lambda: pg.locator('.carte-fine').get_by_role('button', name='Fine', exact=True).click(timeout=5000)), '«Ripassale ora» apre le carte degli errori anche a 2 giorni dall\'esame')
        pg.evaluate("""() => { Stato.salva({ ...Stato.prendi('es-finequiz'), deleted: true }, true); Stato.salva({ ...imp(), modoEsame: 'no' }, true); }""")
        pg.evaluate("""() => {
          const a = Stato.tutti('appunto').find(x => x.origine?.modello === 'errori');
          Stato.salva({...a, creato:'2026-01-01'}, true);
          apriCornell(Stato.prendi(a.id), true);
        }""")
        pg.get_by_role('button', name='Scopri', exact=True).first.click()
        pg.get_by_role('button', name='Bene', exact=True).click()
        pg.locator('.visore button', has_text='Chiudi').last.click()
        ok(pg.evaluate("JSON.stringify([Studio.pkPiani(), Stato.tutti('memoria').filter(m => m.er.startsWith('con:'))])") == prima,
           'fase 13: ripassare la carta e l’appunto lascia intatti piano e padronanza del quiz')
        leggi_ripassi = "Stato.tutti('memoria').filter(m => /^(carta|appunto):/.test(m.er)).sort((a,b) => a.id.localeCompare(b.id)).map(m => [m.id,m.n,m.due,m.log])"
        mem_ripassi = pg.evaluate(leggi_ripassi)
        ok(len(mem_ripassi) == 2 and all(n == 1 and due and log for _, n, due, log in mem_ripassi),
           'fase 13: ciascun ripasso ha data, conteggio e storico propri')
        # secondo giro: tutto giusto → niente riquadro, «Tutto solido»
        pg.click('[data-az=tutto]'); pg.wait_for_selector('.qz-domanda')
        giro(pg, 0)
        pg.wait_for_selector('.qz-solido', timeout=8000)
        ok(pg.locator('.finequiz').count() == 0 and re.search(r'Tutto solido · prossimo ripasso (dello step|delle domande) il \d\d/\d\d', pg.inner_text('.qz-solido')) is not None, 'tutto giusto e sicuro: nessun riquadro, riga «Tutto solido» (%s)' % pg.inner_text('.qz-solido'))
        ok(pg.evaluate("Carte.carteDi('mz-errori').length") == 1, 'nessuna carta nuova al secondo giro')
        cons2 = pg.evaluate("Stato.tutti('memoria').filter(m => m.er.startsWith('con:C-3.1.1-1|'))")
        ok(all(m['n'] == 1 for m in cons2) and sum(m['ver'][-1][2] for m in cons2) == 2 * nq, 'stesso giorno: esiti sommati, un solo passo FSRS per concetto')
        pg.screenshot(path='test/finequiz.png')
        # blocco 7: correzione manuale del concetto dall'editor (record modq) e vista «Padronanza per concetto» in Statistiche
        foc = pg.evaluate("async () => (await Banca.carica(3)).schede['C-3.1.1-1'].focus")
        pg.evaluate("([d, f]) => Editor.apri(d, 'C-3.1.1-1', () => {}, false, f)", [d0, foc])
        pg.wait_for_function("() => (document.querySelectorAll('[aria-label=\"Concetto della domanda\"] option').length >= 3)", timeout=8000)
        scelta = pg.evaluate("() => { const s = document.querySelector('[aria-label=\"Concetto della domanda\"]'); s.selectedIndex = 2; return s.value; }")
        pg.locator('.foglio button', has_text='Salva').last.click(); pg.wait_for_timeout(300)
        mq = pg.evaluate("id => Stato.prendi('mq-' + id)", d0['id'])
        ok(mq and mq['campi'].get('concetto') == scelta, 'editor: concetto scelto a mano salvato nella modifica (%s)' % scelta)
        pg.wait_for_timeout(800); pg.reload(); pg.wait_for_timeout(1500)
        mem_salvata = pg.evaluate(leggi_ripassi)
        ok(mem_salvata == mem_ripassi, 'fasi 13 e 15: scadenze e storico distinti persistono alla riapertura'
           + ('' if mem_salvata == mem_ripassi else ' (%r → %r)' % (mem_ripassi, mem_salvata)))
        pg.evaluate("UI.studioVista = 'statistiche'; vai('studio')")
        apri_pieghe(pg); pg.wait_for_selector('.pad-materia', timeout=8000)   # 19/12: Progressi piega gli approfondimenti
        tp = pg.inner_text('.pad-sezione')
        ok('Padronanza per concetto' in pg.inner_text('main') and re.search(r'\d+ di \d+ concetti consolidati', tp) is not None and pg.locator('.pad-scheda').count() >= 1, 'vista padronanza: materia, «N di M», scheda')
        ok(pg.locator('.pad-barra[role=img]').count() >= 1 and '%' not in pg.inner_text('.pad-legenda') + (pg.get_attribute('.pad-barra', 'aria-label') or ''), 'barra accessibile; conteggi senza percentuali inventate')
        pg.locator('.pad-scheda summary').first.click(); pg.wait_for_timeout(200)
        ok(pg.locator('.pad-concetti li').count() >= 1 and pg.locator('.pad-scheda button', has_text='Rifai il quiz').count() >= 1, 'dettaglio: concetti con stato e motivo, azione «Rifai il quiz»')
        pg.screenshot(path='test/padronanza.png', full_page=True)
        b.close()
finally:
    srv.shutdown()
ok(not rete_ai, '0 chiamate AI (%d)' % len(rete_ai))
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
