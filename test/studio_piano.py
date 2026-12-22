"""«Studio unico», pezzo 4 (22/12/2026, via B): Studio › Piano con i pallini e il foglio della voce.
- P1 spento: righe con «Gestisci» e ⋯ di sempre; P2 pallini uguali a Materiali.stato, detti a parole; legenda; corsi a schede senza pallini;
- P3 il tocco apre il foglio: prossimo passo giusto (sbagliate, carte, lezione a metà, strumento del livello, fatto), materiali e che cosa manca;
- P4 le azioni del foglio partono e il foglio si chiude; «Segna fatto» segna il passo; «Altre azioni» = tocco prolungato;
- P5 un menu solo sul nome del piano: piani, corsi, Ricalcola, elimina; P6 orizzontale: due colonne, la voce scelta a destra;
- P7 da Progressi › Memoria un argomento senza carte apre il suo foglio; P8 niente fuori schermo a 360 px."""
from playwright.sync_api import sync_playwright
import os
from comune import servi, ruolo_url, chiudi_rete
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
    pg.evaluate(open(os.path.join(QUI, 'semina_studio.js'), encoding='utf-8').read()); testo = lambda s: ' '.join(pg.inner_text(s).split())
    pg.evaluate("() => vaiStudio('piano')"); pg.wait_for_selector('#piano-oggi')
    ok(pg.evaluate("() => [document.querySelectorAll('.sn-pal').length, !!document.querySelector('#piano-oggi .st-azioni')]") == [0, True] and 'Gestisci' in testo('.piano-testa') and 'Fis · L3' in testo('#piano-oggi'), 'P1 spento: titoli, ⋯ e «Gestisci» di sempre')
    pg.evaluate("() => { const i = imp(); i.strutturaNuova = true; Stato.salva(i); }"); pg.evaluate("() => vaiStudio('piano')"); pg.wait_for_selector('#piano-oggi .sn-pal')
    pal = pg.evaluate("""() => [...document.querySelectorAll('#piano-oggi .voce-lista')].map(r => [r.querySelector('.voce-titolo').textContent, r.querySelector('.voce-sotto').textContent, [...r.querySelectorAll('.sn-pal i')].map(i => i.className === 'piena' ? 2 : i.className === 'meta' ? 1 : 0), r.querySelector('.sn-pal').getAttribute('aria-label')])""")
    att = pg.evaluate("() => ['fis~U1', 'fis~U2'].map(u => [Object.values(Materiali.stato(u)), Materiali.aParole(Materiali.stato(u))])")
    ok([x[2:] for x in pal] == att and pal[0][:2] == ['Membrana e trasporto', 'L3 Applicazione'] and att[0][0] == [2, 1, 1, 2] and 'Pieno a posto, metà da riprendere, vuoto manca' in testo('.sn-legenda'), 'P2 quattro pallini veri, anche a parole; titolo e livello separati (%s)' % pal)
    ok(pg.evaluate("() => document.querySelectorAll('#piano-oggi .st-azioni').length") == 0, 'P2 un posto solo per le azioni: il foglio (niente ⋯ sulla riga)')
    # P3: foglio
    CHIUSO = "() => !document.querySelector('dialog[open]')"
    def apri(tit, liv):
        pg.locator('.piano-lista .voce-lista:not(.fatto)', has=pg.locator('.voce-titolo', has_text=tit)).filter(has=pg.locator('.voce-sotto', has_text=liv)).locator('.voce-corpo').first.click(); pg.wait_for_selector('dialog[open] .sn-foglio'); return testo('dialog[open]')
    def chiudi(): pg.locator('dialog[open]').get_by_role('button', name='Chiudi').click(); pg.wait_for_function(CHIUSO)
    f1 = apri('Membrana', 'L3'); chiudi(); f4 = apri('Contrazione', 'L1'); chiudi(); f3 = apri('Sinapsi', 'L3'); chiudi()
    ok('Rifai 5 domande' in f1 and '12 domande · 7 giuste' in f1 and '14 carte · 6 da ripassare' in f1 and 'Pompa sodio-potassio' in f1 and 'oggi · da fare' in f1, 'P3 prima le domande sbagliate; i materiali dell’argomento sotto (%s)' % f1[:160])
    ok('Ripassa 6 carte' in f3 and 'Prova a freddo' in f4 and 'Quiz da creare' in f4 and 'Appunti nessuno' in f4, 'P3 senza errori le carte; argomento mai aperto: il primo strumento del piano, e che cosa manca (%s)' % f4[:160])
    caso = """async a => { const u = 'fis~U1', p = Studio.pkPiani().find(x => x.id === 'ai-fis'); let v, g; for (const x of p.giorni) for (const y of x.voci) if (y.k === 'FIS~fis~U1~L3-1') { v = y; g = x; }
        const s = r => Stato.salva({ updatedAt: 0, ...r }, true); if (a.q) for (const q of Stato.tutti('statq').filter(q => q.id.startsWith('sq-qc-f1'))) s({ ...q, esito: true, neuro: { ...q.neuro, due: ymd(piuGiorni(oggi(), 9)) } });
        if (a.c) { for (const c of Carte.carteDi(mazzoPiano('ai-fis', 'U1'))) { const m = Stato.prendi('mem-cr-' + c.id); if (m) s({ ...m, due: ymd(piuGiorni(oggi(), 9)) }); } } if (a.pos != null) s({ ...Stato.prendi('lz-1'), pos: a.pos }); if (a.via) Stato.elimina('lz-1');
        if (a.f) Studio.segnaStepAMano(v.k, p, true);
        disegna(); StudioNuovo.voce(v, p, g).apri(); const t = document.querySelector('dialog[open] .sn-foglio .card').innerText.replace(/\\s+/g, ' '); document.querySelector('dialog[open]').close(); return t; }"""
    r = [pg.evaluate(caso, a) for a in ({'q': 1}, {'c': 1, 'pos': 1}, {'pos': 3}, {'f': 1})]
    ok('Ripassa 6 carte' in r[0] and 'Riprendi la lezione' in r[1] and 'Parte 2 di 4' in r[1] and 'Quiz' in r[2] and 'livello L3' in r[2] and 'Tutto a posto' in r[3], 'P3 poi carte, lezione a metà, il quiz del livello, e a passo fatto «Tutto a posto» (%s)' % r)
    altri = pg.evaluate("""() => { const p = Studio.pkPiani().find(x => x.id === 'ai-fis'), s = r => Stato.salva({ updatedAt: 0, ...r }, true), vg = k => { for (const g of p.giorni) for (const v of g.voci) if (v.k === k) return [v, g]; }, dopo = ymd(piuGiorni(oggi(), 9)), out = [], leggi = (v, g) => { StudioNuovo.voce(v, p, g).apri(); out.push(document.querySelector('dialog[open] .sn-foglio .sn-grande + .tenue ~ .card .sn-grande').textContent); document.querySelector('dialog[open]').close(); };
        const prima = Stato.tutti('memoria').concat(Stato.tutti('statq'), Stato.tutti('lezione')).map(r => structuredClone(r)), [v3, g3] = vg('FIS~fis~U3~L3-1'), [v2, g2] = vg('FIS~fis~U2~L1-1'), f = Freddo.rec, r2 = v2.sorgenteRef;
        for (const c of Carte.carteDi(mazzoPiano('ai-fis', 'U3')).concat(Carte.carteDi(mazzoPiano('ai-fis', 'U2')))) s({ ...(Stato.prendi('mem-cr-' + c.id) || { id: 'mem-cr-' + c.id, type: 'memoria', er: 'carta:' + c.id, s: 9, d: 5, reps: 1, ultimo: ymd(oggi()) }), due: dopo });
        leggi(v3, g3);
        for (const q of Stato.tutti('statq').filter(q => q.id.startsWith('sq-qc-f2'))) s({ ...q, esito: true, neuro: { ...q.neuro, due: dopo } }); s({ ...Stato.prendi('lz-2'), pos: 3 }); Freddo.rec = () => ({}); v2.sorgenteRef = { fileId: 'x', nomeFile: 'x', pagine: [21, 22] }; IA.unaChiave || Object.defineProperty(IA, 'unaChiave', { value: true, configurable: true });
        leggi(v2, g2); Stato.elimina('lz-2'); leggi(v2, g2); Freddo.rec = f; v2.sorgenteRef = r2; prima.forEach(r => s(r)); return out; }""")
    ok(altri[0] == 'Fai il quiz' and altri[1].startswith('Richiamo') and altri[2] == 'Lezione con Wind', 'P3 quiz mai fatto; la lezione si propone solo se manca (%s)' % altri)
    # P4
    pg.evaluate("() => { document.querySelectorAll('dialog').forEach(d => d.close()); disegna(); }"); apri('Potenziale', 'L1'); pg.locator('dialog[open] .sn-foglio .card .btn').click(); pg.wait_for_selector('.visore [data-k], .visore .qz-cert'); q = testo('.visore')
    ok('Da rifare' in q and 'Domande · 5' in q and pg.evaluate("() => !document.querySelector('.sn-foglio')"), 'P4 «Inizia» apre le 5 sbagliate e chiude il foglio (%s)' % q[:90]); pg.keyboard.press('Escape'); pg.wait_for_function(CHIUSO)
    apri('Potenziale', 'L1'); pg.locator('dialog[open]').get_by_role('button', name='Altre azioni').click(); alt = pg.locator('.tendina-menu [role=menuitem]').all_inner_texts(); at = pg.evaluate("() => { const p = Studio.pkPiani().find(x => x.id === 'ai-fis'), g = p.giorni.find(x => x.voci.some(v => v.k === 'FIS~fis~U2~L1-1')); return MenuLungo.voce(g.voci.find(v => v.k === 'FIS~fis~U2~L1-1'), p, g).map(x => x.t); }")
    ok([a.split('\n')[0].strip() for a in alt] == at and 'Sposta' in at, 'P4 «Altre azioni» = le stesse voci del tocco prolungato (%s)' % at); pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.tendina-menu')")
    pg.locator('dialog[open]').get_by_role('button', name='Segna fatto').click(); pg.wait_for_function(CHIUSO); ok(pg.evaluate("() => Studio.stepFatto('FIS~fis~U2~L1-1', Studio.pkPiani().find(x => x.id === 'ai-fis'))") is True, 'P4 «Segna fatto» segna il passo e chiude')
    # P5
    pg.locator('.piano-testa .tendina-btn').click(); m = testo('.tendina-menu'); ok('Gestisci' not in testo('.piano-testa') and all(x in m for x in ('I tuoi piani', 'Economics', 'Crea piano', 'Ricalcola', 'Elimina il piano')), 'P5 un menu solo sul nome del piano (%s)' % m)
    pg.locator('.tendina-menu [role=menuitem]', has_text='Economics').click(); pg.wait_for_function("() => document.querySelector('.piano-testa').textContent.includes('Economics')"); ok('Elasticity' in testo('main'), 'P5 cambia piano')
    # P7 e P8
    pg.evaluate("() => { UI.progVista = 'memoria'; vai('progressi'); }"); pg.wait_for_selector('.sn .sn-punto'); pg.locator('.sn .voce-lista', has_text='Market equilibrium').click(); pg.wait_for_selector('dialog[open] .sn-foglio')
    ok('Market equilibrium' in testo('dialog[open]') and pg.evaluate("() => [UI.scheda, UI.studioVista, UI.studioPiano]") == ['studio', 'piano', 'ai-eco'], 'P7 dalla Memoria al foglio dell’argomento, nel suo piano')
    largo = "() => [...document.querySelectorAll('main *, dialog[open] *')].filter(e => e.getBoundingClientRect().right > innerWidth + 1 || e.matches('.btn, .tendina-btn') && e.offsetHeight && (e.scrollWidth > e.clientWidth + 1 || e.offsetHeight < 40)).map(e => e.className + ':' + e.textContent.slice(0, 20))"
    l = pg.evaluate(largo); chiudi(); ok(not l and not pg.evaluate(largo), 'P8 a 360 px niente fuori schermo o tagliato (%s)' % l[:4])
    # P6
    pg.set_viewport_size({'width': 1180, 'height': 820}); pg.evaluate("() => { UI.pianoVoce = ''; vaiStudio('piano', { piano: 'ai-fis' }); }"); pg.wait_for_selector('.sn-voce'); a = pg.evaluate("() => UI.pianoVoce"); prima = pg.evaluate("() => { const p = Studio.pkPiani().find(x => x.id === 'ai-fis'); for (const g of p.giorni) if (g.data >= ymd(oggi())) for (const v of g.voci) if (!Studio.stepFatto(v.k, p)) return [v.k, p.giorni.find(x => x.data === ymd(oggi())).voci[0].k]; }"); pg.locator('.piano-lista .voce-corpo', has_text='Contrazione').first.click(); pg.wait_for_function("() => document.querySelector('.sn-voce').textContent.includes('Contrazione')")
    d = pg.evaluate("() => { const x = document.querySelector('.sn-piano').getBoundingClientRect(), y = document.querySelector('.sn-voce').getBoundingClientRect(); return [x.right <= y.left, y.right <= innerWidth, document.querySelectorAll('.voce-lista.scelta').length, !!document.querySelector('dialog[open]')]; }")
    ok(d == [True, True, 1, False] and a == prima[0] != prima[1], 'P6 due colonne: a destra la prima da fare, poi quella toccata, senza foglio (%s)' % d)
    pg.set_viewport_size({'width': 780, 'height': 360}); pg.wait_for_function("() => !document.querySelector('.sn-voce')"); ok(pg.evaluate("() => [!document.querySelector('.sn-voce'), document.documentElement.scrollWidth <= innerWidth]") == [True, True], 'P6 telefono in orizzontale: una colonna, niente fuori schermo')
    pg.set_viewport_size({'width': 1180, 'height': 820}); pg.wait_for_selector('.sn-voce'); ok('Contrazione' in testo('.sn-voce'), 'P6 girando lo schermo la colonna torna da sola, sulla stessa voce')
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI: %s' % (len(err), err)))
raise SystemExit(1 if err else 0)
