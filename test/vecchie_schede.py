"""Archivio delle «vecchie schede» (Step 1, 2, 3…), chiesto dall'utente il 22/12/2026. Dati sintetici: test/semina_vecchie.js + semina_studio.js.
- V1 archiviate: nessun dato vecchio (schede, ricordo, a rischio, punti deboli, errori, coda, ritardi, carte, piani del sito) nelle letture dell'app;
- V2 restano: appunto intero (le sue carte escono dai ripassi, B 22/12), mappa, quiz creati, lezioni, minuti, esami, corso dell'utente, piani intelligenti e generati, quiz importato in un'altra materia;
- V3 nessuna etichetta «Bio 1.1» nelle schermate, con la nuova Studio accesa e spenta, a 360 px, senza errori né sporgenze;
- V4 i record non cambiano: Stato.esporta() e il backup sono identici prima e dopo; «Visibili» riporta ogni numero com'era;
- V5 il sito e il Drive non le fanno ricomparire; V6 un quiz importato dopo, nella stessa materia, si vede;
- V7 la materia rimasta senza dati lo dice, senza zeri né «basso»; V8 «N punti deboli»: si vedono tutti; V9 riga in Altro solo a chi ne ha, e funziona al tocco;
- V10 senza una scelta: archiviate solo sui dati del proprietario (account collegato, o account scritto nei record); mai su chi apre da nuovo né su altri; «Visibili» resta;
- V11 artefatto aperto da solo, con i dati già nella nuvola, senza ponte né accesso: archiviate, e niente viene scritto;
- V12 cerca-o-crea: con l'archivio attivo si segna un passo di un piano generato, si riscrive e si elimina un appunto, si guardano i mazzi orfani: nessuna storia persa, nessun doppione;
- V13 due dispositivi con la scelta diversa: dopo la sync gli stessi record di prima, byte per byte; V14 di che cosa è fatta la coda che resta;
- V15 un quiz fatto con la coda dell'app resta; V16 un corso nuovo in Biologia, creato nell'app, non eredita «fatto» né ricordo della vecchia 1.1.
Uso: python3 test/vecchie_schede.py (IMC_TEST_DIST = un'altra build)"""
from playwright.sync_api import sync_playwright
import json, os, re, subprocess
from comune import servi, ruolo_url, chiudi_rete
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')); err = []
leggi = lambda n: open(os.path.join(QUI, n), encoding='utf8').read()
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
TIPI = ['pacchetto', 'innesto', 'progresso', 'memoria', 'statq', 'domanda', 'modq', 'bancaimc', 'mazzo', 'carta', 'appunto', 'mappa', 'sessione', 'qcreato', 'lezione', 'esame', 'quizsessione', 'sessioneora']
FOTO = """tipi => { const o = { ids: Object.fromEntries(tipi.map(t => [t, Stato.tutti(t).map(r => r.id).sort()])) };
  o.corsi = Studio.pkStep().map(p => p.id); o.piani = Studio.pkPiani().map(p => p.id); o.schede = tutteLeSchede().map(x => x.s.id); o.ritardo = Studio.inRitardo().length; o.coda = CodaRipasso.conta(); o.errori = Domande.aperte().length;
  o.ricordo = Object.fromEntries(materieStudiate().map(m => [m, Ripassi.ricordoMateria(m)])); o.deboli = tipiDeboli().map(d => [d.m, d.tipo, d.ok, d.tot]); o.minuti = minutiStudio(piuGiorni(oggi(), -9), oggi()); return o; }"""
METTI = "v => { const i = imp(); i.vecchieSchede = v; Stato.salva(i); }"
GREZZI = "() => JSON.stringify(Stato.esporta().filter(r => r.id !== 'impostazioni'))"
SCRITTE = r"""() => { const re = /\b(Chi|Bio|Fis) ?\d|\b[CBF]-?\d\.\d|Vecchi|Piano di (studio|raffinamento)/, o = [], w = document.createTreeWalker(document.querySelector('main'), 4);
  while (w.nextNode()) if (re.test(w.currentNode.textContent.replace(/^Fis 8\.3/, '')) && !w.currentNode.parentElement.closest('.tenue')) o.push(w.currentNode.textContent.trim().slice(0, 60)); return o; }"""
VISTE = {'oggi': "vai('oggi')", 'giorno': "vai('cal', 'giorno')", 'settimana': "vai('cal', 'settimana')", 'mese': "vai('cal', 'mese')", 'agenda': "vai('cal', 'agenda')", 'appunti': "vai('appunti')", 'ripassa': "vaiStudio('carte')",
         'piano': "vaiStudio('piano')", 'piano generato': "vaiStudio('piano', { piano: 'gen-1' })", 'schede': "vaiStudio('schede')", 'progressi': "vaiStudio('statistiche')", 'errori': "vaiStudio('errori')"}
with sync_playwright() as p:
    b = p.chromium.launch(); guasti = []
    def pagina(ruolo='owner', semina=True):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx, forza=True)
        pg = ctx.new_page(); pg.on('pageerror', lambda e: guasti.append(str(e)[:200])); pg.goto(ruolo_url(BASE + 'index.html', ruolo))
        if ruolo == 'owner': pg.wait_for_function('() => Studio.pkStep().length >= 3')
        else: pg.wait_for_selector('.tabbar')
        if semina:
            pg.evaluate(leggi('semina_studio.js')); pg.evaluate(leggi('semina_vecchie.js'))
        pg.evaluate("() => Promise.all([caricaMotoreStudio(), caricaChunk('progressi.js', () => typeof puntiDeboli !== 'undefined'), caricaChunk('backup.js', () => typeof Backup !== 'undefined')])")
        return ctx, pg
    ctx, pg = pagina()
    prima, grezzi = pg.evaluate(FOTO, TIPI), pg.evaluate(GREZZI)
    ok(len(prima['schede']) > 450 and prima['errori'] == 8 and 'piano' in prima['piani'], 'semina: %d schede, %d errori, piani %s' % (len(prima['schede']), prima['errori'], prima['piani']))
    pg.evaluate(METTI, 'archiviate'); d = pg.evaluate(FOTO, TIPI); I = d['ids']
    ok(sorted(d['schede']) == ['ANA-1.1.1-1', 'F-8.3.1-1', 'STO-ab12cd34'], 'V1 schede: solo il corso dell’utente, il quiz di un’altra materia e quello fatto con la coda (V15) %s' % d['schede'][:4])
    ok(not [x for x in d['corsi'] if x.startswith('step-')] and not {'piano', 'piano-raffinamento'} & set(d['piani']), 'V1 niente Step né i due piani del sito %s %s' % (d['corsi'], d['piani']))
    ok(d['ritardo'] == 0 and d['errori'] == 0 and d['coda'] < prima['coda'], 'V1 ritardi 0, errori aperti 0, coda %d → %d' % (prima['coda'], d['coda']))
    vecchie = [x for t in ('progresso', 'memoria', 'statq', 'domanda', 'modq', 'bancaimc') for x in I[t] if re.search(r'(-|^)[CBF]-?\d|-v\d', x)]
    ok(not vecchie, 'V1 nessun progresso, memoria, statistica o domanda vecchia %s' % vecchie[:4])
    ok('mz-v' not in I['mazzo'] and 'mz-vf' not in I['mazzo'] and not [c for c in I['carta'] if c.startswith('cr-mz-v')], 'V1 mazzo agganciato, il suo sotto-mazzo e le loro carte sono fuori')
    ok('C' not in d['ricordo'] and d['ricordo'].get('F') is None and d['ricordo'].get('B') is None and not [x for x in d['deboli'] if x[0] in 'CBF'], 'V1 ricordo e punti deboli senza le materie vecchie %s' % d['deboli'])
    ok('ap-v' in I['appunto'] and 'mz-ap-v' not in I['mazzo'] and pg.evaluate("() => Stato.prendi('ap-v').testo.includes('ribosoma') && !Carte.carte().some(c => c.mazzo === 'mz-ap-v') && !Carte.coda(['mz-ap-v'], undefined, true).length"), 'V2 l’appunto resta intero, le sue 2 carte escono dai ripassi')
    ok('mp-v' in I['mappa'] and 'mz-libero' in I['mazzo'] and 'cr-mz-libero0' in I['carta'] and 'cr-err-v' not in I['carta'], 'V2 restano mappa e mazzo libero; la carta nata da un errore di una vecchia scheda no')
    coda = pg.evaluate("() => CodaRipasso.dovuti(undefined, true).map(e => [e.sorgente, e.titolo, e.n, e.k || '', e.materia || ''])")
    print('      V14 coda %d: %s' % (d['coda'], '; '.join('%s «%s» %d' % tuple(x[:3]) for x in coda)))
    ok(sum(x[2] for x in coda) == d['coda'] and not [x for x in coda if re.match(r'[CBF]-?\d', x[3]) and x[0] != 'appunti'], 'V14 nella coda che resta nessuna vecchia scheda numerata')
    ok(all(I[t] == prima['ids'][t] for t in ('appunto', 'mappa', 'sessione', 'qcreato', 'lezione', 'esame')) and d['minuti'] == prima['minuti'], 'V2 quiz creati, lezioni, esami e %s minuti invariati' % d['minuti'])
    ok({'ai-fis', 'ai-eco', 'gen-1'} <= set(d['piani']) and 'corso-mio' in d['corsi'] and 'inn-ANA1.1' in I['innesto'] and 'prog-STO-ab12cd34' in I['progresso'] and 'mem-sub-STO1.1' in I['memoria'] and 'prog-ANA-1.1.1-1' in I['progresso'] and 'sq-ana' in I['statq'], 'V2 restano piani intelligenti e generati, corso dell’utente con i suoi dati, quiz di Anatomia')
    for nuova in (True, False):
        pg.evaluate("n => { const i = imp(); i.strutturaNuova = n; Stato.salva(i); }", nuova); cattive, sporge = {}, []
        for n, js in {**VISTE, **({'memoria': "UI.progVista = 'memoria'; vai('progressi')", 'materiali': "UI.studioVista = 'materiali'; vai('studio')"} if nuova else {})}.items():
            pg.evaluate('() => { ' + js + '; }'); pg.wait_for_function("() => !document.querySelector('main .scheletro')", timeout=15000)
            pg.evaluate("() => document.querySelectorAll('main details').forEach(x => x.open = true)"); t = pg.evaluate(SCRITTE)
            if t: cattive[n] = t[:3]
            if pg.evaluate("() => document.documentElement.scrollWidth > innerWidth"): sporge.append(n)
        ok(not cattive and not sporge, 'V3 nuova Studio %s: nessuna etichetta vecchia, niente sporge a 360 px %s %s' % ('accesa' if nuova else 'spenta', cattive, sporge))
    pg.evaluate("n => { const i = imp(); i.strutturaNuova = n; Stato.salva(i); UI.progVista = 'ora'; vai('progressi'); }", True)
    bio = pg.evaluate("() => { const c = [...document.querySelectorAll('.sn > .card')].find(x => x.querySelector('h2')?.textContent === 'Biologia'); return c ? c.textContent : ''; }")
    ok('arrivano dai prossimi quiz' in bio and 'basso' not in bio and 'punti deboli0' not in bio and '0punti' not in bio, 'V7 Biologia senza dati: «%s»' % bio[:110])
    deb = pg.evaluate("""() => { const s = r => Stato.salva({ updatedAt: 0, ...r }, true); s({ id: 'prog-STO-ab12cd34', type: 'progresso', fatta: true, data: ymd(oggi()), punteggio: 40, deboli: [['Applicativo', 5, 20], ['Problema', 4, 20], ['Trabocchetto', 6, 20], ['Completamento', 7, 20]] }); Stato.notifica(); disegna();
      const c = [...document.querySelectorAll('.sn > .card')].find(x => x.querySelector('h2')?.textContent === 'Storia'); return [c.querySelector('.numeri').textContent, [...c.querySelectorAll('.voce-lista .sn-punto')].filter(x => x.checkVisibility()).length]; }""")
    ok('4punti deboli' in deb[0] and deb[1] == 4, 'V8 «4 punti deboli»: si vedono tutti e 4 %s' % deb)
    ctx.close()
    # V4: stessi record e stessi numeri dopo il giro archiviate → visibili
    ctx, pg = pagina(); prima, grezzi = pg.evaluate(FOTO, TIPI), pg.evaluate(GREZZI); pg.evaluate(METTI, 'archiviate'); pg.evaluate(FOTO, TIPI); durante = pg.evaluate(GREZZI)
    pg.evaluate(METTI, 'visibili'); dopo = pg.evaluate(FOTO, TIPI)
    ok(durante == grezzi and pg.evaluate(GREZZI) == grezzi, 'V4 nessun record cambiato, neanche mentre sono archiviate (sync e backup leggono questi)')
    ok(dopo == prima, 'V4 «Visibili» riporta ogni numero com’era %s' % [k for k in prima if prima[k] != dopo[k]])
    # V5: il sito e una rilettura non le fanno ricomparire; V6: quiz importato dopo
    pg.evaluate(METTI, 'archiviate')
    r = pg.evaluate("async () => { const n = Stato.esporta().length; await Studio.caricaDalSito(); return [Studio.pkStep().map(p => p.id).filter(x => /^step/.test(x)), Stato.esporta().length - n, Studio.pkPiani().map(p => p.id).filter(x => /^piano/.test(x))]; }")
    ok(r == [[], 0, []], 'V5 il caricamento dal sito non le riporta e non crea doppioni %s' % r)
    r = pg.evaluate("""async () => { await caricaImportaQuiz(); const p = { meta: { materia: 'Biologia', codiceMateria: 'B', stepId: 'biologia-12.1', sottoStep: '12.1', titolo: 'Sinapsi nuove' }, quiz: [1, 2, 3].map(i => ({ sottoStep: '12.1.1', domanda: 'Domanda nuova ' + i + '?', tipo: 'mcq', opzioni: ['a' + i, 'b' + i, 'c' + i, 'd' + i], esatta: 0, spiegazione: 'x' })) };
      const t = ImportaQuiz.traduci(p), x = ImportaDrive.salva(t, { corso: '', piano: '', data: ymd(oggi()) }); return [Stato.tutti('innesto').some(y => y.id === x.id), tutteLeSchede().some(y => y.sub?.k === x.k || y.s.id.startsWith('B-12.1')), Stato.tutti('bancaimc').some(y => y.sk.startsWith('B-12.1')), Stato.tutti('innesto').some(y => y.id === 'inn-B9.1')]; }""")
    ok(r == [True, True, True, False], 'V6 un quiz importato dopo in Biologia si vede, quello vecchio no %s' % r)
    # V9: la riga in Altro
    pg.evaluate("() => { UI.altroSez = 'studio'; vai('altro'); }"); sel = pg.locator('select.vecchie-schede'); ok(sel.count() == 1 and sel.input_value() == 'archiviate', 'V9 riga «Vecchie schede» in Altro › Studio e AI, su Archiviate')
    ok(sel.evaluate("s => { const c = document.createElement('canvas').getContext('2d'), k = getComputedStyle(s); c.font = k.font; return s.clientWidth - parseFloat(k.paddingLeft) - parseFloat(k.paddingRight) >= c.measureText('Archiviate').width - 1; }"), 'V9 «Archiviate» si legge intero a 360 px')
    sel.select_option('visibili'); ok(pg.evaluate("() => Studio.pkStep().some(p => p.id === 'step-1')"), 'V9 scegliendo «Visibili» tornano')
    # V10: senza una scelta. L'account vero non sta nei test: a un indirizzo finto si dà l'impronta del proprietario
    IO = "() => { memoHashEmail.set('io@example.com', HASH_PROPRIETARIO); }"
    A = """([email, acc, v]) => { const e = Drive.stato.email, i = imp(); Drive.stato.email = email; if (v) i.vecchieSchede = v; else delete i.vecchieSchede; for (const r of Stato.rec.values()) if (acc) r.acc = acc; else delete r.acc; Stato.salva(i); const n = JSON.stringify(Stato.esporta());
      const o = VecchieSchede.attivo(); Studio.pkStep(); if (JSON.stringify(Stato.esporta()) !== n) return 'scrive'; Drive.stato.email = e; return o; }"""
    pg.evaluate(IO); IOE, ALTRI = 'io@example.com', 'altri@example.com'
    r = [pg.evaluate(A, x) for x in ([IOE, None, None], ['', IOE, None], ['', None, None], [ALTRI, None, None], ['', ALTRI, None], [ALTRI, IOE, None], [IOE, IOE, 'visibili'])]
    ok(r == [True, True, False, False, False, False, False], 'V10 proprietario collegato sì, solo i suoi dati sì; nessun account, altro account, dati di altri, altro account sui suoi dati, «Visibili» scelto: no; e non scrive nulla %s' % r)
    ctx.close(); ctx, pg = pagina('ospite', False); ok(pg.evaluate('() => !VecchieSchede.attivo() && !VecchieSchede.ci()'), 'V10 chi apre l’app da nuovo, senza account: spento')
    pg.evaluate("() => { UI.altroSez = 'studio'; vai('altro'); }"); ok(pg.locator('select.vecchie-schede').count() == 0, 'V9 chi non ne ha non vede la riga'); ctx.close()
    # V12: chi cerca un record e, se non lo trova, lo crea
    ctx, pg = pagina(); pg.evaluate(METTI, 'archiviate')
    r = pg.evaluate("""() => { const st = id => JSON.parse(JSON.stringify(Stato.prendi(id) || null)), n0 = Stato.esporta().filter(x => !x.deleted).length, mem = st('mem-sub-B1.1'), carte = [...Stato.rec.values()].filter(c => c.type === 'carta' && c.mazzo === 'mz-ap-v' && !c.deleted).map(c => c.id), log = carte.map(c => st('mem-cr-' + c).log.length);
      Studio.segnaStepAMano('B1.1', { id: 'gen-1' }, true); Ripassi.inizializza(); const a = st('ap-v'); a.testo = 'nucleo :: contiene il DNA nucleare\\nribosoma :: sintetizza le proteine'; const s = Appunti.salva(a);
      const b2 = st('ap-v'); b2.testo += '\\nmitocondrio :: produce ATP'; Appunti.salva(b2); const b3 = st('ap-v'); b3.testo = b3.testo.replace(/\\nmito.*/, ''); Appunti.salva(b3);   // una riga aggiunta e poi tolta: la sua carta va via
      const dopo = [...Stato.rec.values()].filter(c => c.type === 'carta' && c.mazzo === 'mz-ap-v' && !c.deleted).map(c => c.id), i = imp(); i.vecchieSchede = 'visibili'; Stato.salva(i);
      return { storia: JSON.stringify(st('mem-sub-B1.1')) === JSON.stringify(mem) || st('mem-sub-B1.1').log.length >= mem.log.length, carte: [carte.length, dopo.length, new Set(dopo).size], log: [log, dopo.map(c => (st('mem-cr-' + c) || { log: [] }).log.length)], mazzi: Stato.tutti('mazzo').filter(m => m.nome.includes('cellula')).length, nuovi: Stato.esporta().filter(x => !x.deleted).length - n0 }; }""")
    ok(r['storia'] and r['carte'] == [2, 2, 2] and r['mazzi'] == 1 and all(x == 2 for x in r['log'][1]), 'V12 passo segnato e appunto riscritto con l’archivio attivo: la storia vecchia c’è, niente doppioni %s' % r)
    r = pg.evaluate("""async () => { Stato.salva({ id: 'mz-pg-piano', type: 'mazzo', updatedAt: 0, nome: 'Mazzo del vecchio piano' }, true); const i = imp(); i.vecchieSchede = 'archiviate'; Stato.salva(i); vaiStudio('carte'); await new Promise(r => setTimeout(r, 400)); const orf = !!document.querySelector('[data-mazzi-orfani]');
      Appunti.elimina(Stato.prendi('ap-v')); return [orf, [...Stato.rec.values()].filter(c => c.type === 'carta' && c.mazzo === 'mz-ap-v' && !c.deleted).length]; }""")
    ok(r == [False, 0], 'V12 il mazzo di un piano archiviato non è «orfano» da eliminare; eliminando l’appunto non restano carte sue %s' % r)
    ctx.close()
    # V16: un corso nuovo con il nome di una materia vecchia
    ctx, pg = pagina(); pg.evaluate(METTI, 'archiviate')
    def corso(nome, *arg):   # dal foglio vero dell'app: è lì che la materia prende il suo codice
        pg.evaluate('() => editorCorso()'); pg.locator('.foglio input.titolo-grande').fill('Corso ' + nome); c = pg.locator('.foglio input[placeholder^="+ Materia"]'); c.fill(nome); c.press('Enter'); pg.locator('.foglio-testa button.forte').click(); pg.wait_for_selector('.foglio', state='detached')
        for a in arg:
            pg.evaluate("t => editorSottostep(Studio.pkStep().find(p => p.titolo === t))", 'Corso ' + nome); pg.locator('.foglio input.titolo-grande').fill(a); pg.locator('.foglio-testa button.forte').click(); pg.wait_for_selector('.foglio', state='detached')
        return pg.evaluate("t => Studio.pkStep().find(p => p.titolo === t).materie[0].sottostep.map(s => s.k)", 'Corso ' + nome)
    LEGGE = "k => [Studio.stepFatto(k), Ripassi.ricordo(k), Stato.tutti('memoria').some(m => m.er === 'sub:' + k), VecchieSchede.chiave(k)]"
    kk = corso('Biologia', 'La cellula', 'Le membrane') + corso('Chimica', 'Atomi') + corso('Fisica', 'Moto'); nuovi = [pg.evaluate(LEGGE, k) for k in kk]
    ok(len(set(kk)) == 4 and not [k for k in kk if re.match(r'[CBF]\d', k)] and nuovi == [[False, None, False, False]] * 4, 'V16 un corso nuovo in Biologia, Chimica o Fisica ha un codice suo: non eredita «fatto» né ricordo della vecchia 1.1, e si vede (%s)' % kk)
    pg.evaluate(METTI, 'visibili'); ok(pg.evaluate("() => !!Studio.trovaSotto('B1.1') && Stato.tutti('memoria').some(m => m.er === 'sub:B1.1')") and [pg.evaluate(LEGGE, k) for k in kk] == nuovi, 'V16 con «Visibili» la vecchia 1.1 torna con i suoi dati e i nuovi restano separati'); ctx.close()
    # V13: due dispositivi con la scelta diversa
    c1, a = pagina(); base = a.evaluate(GREZZI); c2, z = pagina('ospite', False)   # senza ruolo: non si carica i pacchetti dal sito con un'altra ora
    z.evaluate("t => { Stato.unisci(JSON.parse(t)); }", base); a.evaluate(METTI, 'archiviate'); z.wait_for_function('t => Date.now() > t', arg=a.evaluate('() => imp().updatedAt')); z.evaluate(METTI, 'visibili')
    for _ in (1, 2):
        ta, tz = a.evaluate('() => JSON.stringify(Stato.esporta())'), z.evaluate('() => JSON.stringify(Stato.esporta())'); a.evaluate('t => { Stato.unisci(JSON.parse(t)); }', tz); z.evaluate('t => { Stato.unisci(JSON.parse(t)); }', ta)
    ordina = lambda t: sorted(json.dumps(x, sort_keys=True) for x in json.loads(t))
    ok(ordina(a.evaluate(GREZZI)) == ordina(base) == ordina(z.evaluate(GREZZI)), 'V13 due dispositivi, uno archiviate e uno visibili: dopo la sync gli stessi record di prima, byte per byte')
    ok(a.evaluate('() => imp().vecchieSchede') == z.evaluate('() => imp().vecchieSchede') == 'visibili', 'V13 la scelta è una sola: vale l’ultima'); c1.close(); c2.close()
    # V11: l'artefatto da solo, con i dati già nella nuvola
    if not os.environ.get('IMC_TEST_DIST'): subprocess.run(['node', 'build-artefatto.mjs'], cwd=os.path.join(QUI, '..'), check=True, capture_output=True)
    s2, B2 = servi(os.path.join(QUI, '..', 'dist-artefatto')); dati = [dict(x, acc='io@example.com', updatedAt=1700000000000) for x in json.loads(base)]
    finto = re.search(r'FINTO = """(.*?)"""', leggi('nuvola_leggera.py'), re.S).group(1)
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx, forza=True); ctx.add_init_script(finto + ';__db["data/users/u1"] = { p00: { v: 1, r: Object.fromEntries(' + json.dumps(dati) + '.map(r => [r.id, r])) } };')
    pg = ctx.new_page(); pg.on('pageerror', lambda e: guasti.append('artefatto ' + str(e)[:200])); pg.goto(B2 + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate(IO)
    pg.wait_for_function("() => typeof Artefatto !== 'undefined' && Artefatto.nuvola.stato === 'ok' && Stato.rec.has('pk-step-1')", timeout=60000)
    r = pg.evaluate("() => [Drive.stato.email, imp().vecchieSchede || '', VecchieSchede.attivo(), Studio.pkStep().map(p => p.id).filter(x => /^step/.test(x)).length, Stato.esporta().filter(x => x.type === 'pacchetto').length]")
    ok(r[:4] == ['', '', True, 0] and r[4] >= 7, 'V11 artefatto da solo, senza accesso né ponte: archiviate, i pacchetti restano nei dati, nessuna scrittura nelle impostazioni %s' % r); ctx.close()
    ok(not guasti, 'nessun errore di pagina %s' % guasti[:2]); b.close()
srv.shutdown() if hasattr(srv, 'shutdown') else None
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err)); raise SystemExit(1 if err else 0)
