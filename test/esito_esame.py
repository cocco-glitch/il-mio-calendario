"""Voto d'esame con questionario (22/12/2026, ruolo C; docs/scouting/2026-12-22-voto-esame.md, ok dell'utente via B).
A. Fotografia delle previsioni per argomento: presa da sola nei 3 giorni prima, mai toccata dopo l'inizio (app aperta a cavallo dell'ora,
   ripassi, ricalcolo o eliminazione del piano); se la data cambia, quella vecchia non vale per la nuova; tardiva se l'app era chiusa.
B. Due dispositivi: due fotografie, nessun conflitto; vale l'ultima presa prima dell'inizio, perché contiene più ripassi.
C. Questionario da Oggi: domande, argomenti del piano, voto in /30 (con lode) o /10 mai convertito, non superato; rimanda, salta, voto dopo.
D. Il piano resta identico; «Ripassa adesso» apre solo le carte degli argomenti andati male.
E. Progressi › Esami passati e menu: voto o «Com'è andato?»; niente Simulazione né Ripianifica sugli esami passati, sui futuri restano.
F. Quanto pesa, e che backup e ponte (stessa lista: Stato.esporta) lo portano. Artefatto. Altro account.
Due materie: Biologia (piano AI, italiano) e Statistics (corso, inglese). Orologio simulato, Roma, 360×780; rete chiusa, nessuna AI."""
import json, os, re, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, MASCOTTE_SPENTA, FERMO

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(RAD, 'dist'))
FOTO = os.environ.get('IMC_FOTO', '')
err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

DATI = """() => {
  const T = ['Membrana e trasporto', 'Mitosi', 'Meiosi', 'Trascrizione', 'Traduzione', 'Glicolisi', 'Ciclo di Krebs', 'Fosforilazione ossidativa', 'Fotosintesi', 'Genetica mendeliana', 'Mutazioni', 'Segnalazione cellulare', 'Citoscheletro', 'Apoptosi'];
  const unita = T.map((titolo, i) => ({ uid: 'u' + (i + 1), titolo, num: (i < 7 ? '1.' : '2.') + (i % 7 + 1), prereq: [], densita: 3, minutiBase: 60, concettiChiave: [] }));
  Stato.salva({ id: 'mat-BIO', type: 'materia', updatedAt: 0, codice: 'BIO', nome: 'Biologia', colore: '#2a7' }, true);
  Stato.salva({ id: 'pk-ai-bio', type: 'pacchetto', updatedAt: 0, contenuto: { formato: 'pacchetto-studio', id: 'ai-bio', tipo: 'piano', titolo: '🧠 Biologia entro 11 gen', aggiornato: '2027-01-01', giorniTeoria: 0, origine: 'ai_neuro', proprio: true,
    giorni: [{ data: '2027-01-08', voci: [] }, { data: '2027-01-11', voci: [] }], unita, capienza: 60, fonteMappa: 'toc', statoFattibilita: {}, vincoliAI: { dataTarget: '2027-01-11', materiaCodice: 'BIO', finestreSettimanali: [], maxOreGiorno: 2 } } }, true);
  const mem = (er, s, ultimo) => Stato.salva({ id: er.startsWith('carta:') ? 'mem-cr-' + er.slice(6) : 'mem-' + er.replace(/:/g, '-'), type: 'memoria', updatedAt: 0, er, d: 5, s, due: '2027-01-20', ultimo, n: 2, lapsi: 0 }, true);
  for (const [i, u] of [[1, 'u1'], [2, 'u2']]) { const m = mazzoPiano('ai-bio', u); Stato.salva({ id: m, type: 'mazzo', updatedAt: 0, nome: T[i - 1] }, true);
    for (const j of [1, 2]) { Stato.salva({ id: 'cb-' + u + j, type: 'carta', updatedAt: 0, mazzo: m, f: 'Fronte ' + u + j, r: 'Retro', tipo: 'base' }, true); mem('carta:cb-' + u + j, 10 * i, '2027-01-05'); } }
  Stato.salva({ id: 'qc-bio3', type: 'qcreato', updatedAt: 0, titolo: 'Quiz meiosi', materia: 'BIO', pianoId: 'ai-bio', uid: 'u3', domande: [], creato: '2027-01-04' }, true);
  Stato.salva({ id: 'sq-b3', type: 'statq', updatedAt: 0, sk: 'qc-bio3', n: 4, ok: 3, ultima: '2027-01-06', esito: true, neuro: { iv: 4, ease: 2.5, due: '2027-01-20', reps: 2, d: 5, s: 4, ultimo: '2027-01-06' } }, true);
  salvaPacchetto({ tipo: 'step', id: 'corso-st', step: 1901, titolo: 'Statistics', aggiornato: '2027-01-01', proprio: true, risorse: { libri: {}, quiz: {} }, materie: [{ m: 'STA', nome: 'Statistics', libro: '', sottostep:
    [['STA1', 'Sampling distributions'], ['STA2', 'Confidence intervals']].map(([k, titolo], i) => ({ k, n: String(i + 1), titolo, posizione: '', microstep: [{ n: '1.1', schede: [{ id: k + '-1-1', tipo: 'P', titolo, pag: '1' }] }] })) }] });
  mem('sub:STA1', 6, '2027-01-07');
  Stato.salva({ id: 'esame-sta', type: 'esame', updatedAt: 0, nome: 'Statistics midterm', data: '2027-01-12', ora: '14:00', materie: ['STA'] }, true);
  Stato.salva({ id: 'esame-poi', type: 'esame', updatedAt: 0, nome: 'Chimica', data: '2027-02-20', materie: [] }, true); disegna(); }"""
FOTOGRAFIE = "() => Stato.tutti('fotoesame').map(f => ({ ...f }))"
RIGA = "() => { const t = (document.querySelector('.og-riepilogo .oggi-modo')?.innerText || '').replace(/\\s+/g, ' ').trim(); return /^(Com|Hai)/.test(t) ? t : ''; }"   # la riga della Modalità esame non conta
PIANO = "() => JSON.stringify(Stato.rec.get('pk-ai-bio'))"
def apri(b, quando, base=None, dati=DATI, w=360, h=780, dopo=''):
    ctx = b.new_context(viewport={'width': w, 'height': h}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', device_scale_factor=2 if FOTO else 1)
    chiudi_rete(ctx, forza=True); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); pg.set_default_timeout(12000); pg.on('pageerror', lambda e: js.append(str(e)))
    pg.clock.install(time=quando); pg.goto(base or ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar'); pg.clock.run_for(1500)
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    if dati: pg.evaluate(dati)
    if dopo: pg.evaluate(dopo)
    return pg
def scatta(pg):
    pg.evaluate("() => caricaChunk('esito.js', () => typeof Esito !== 'undefined').then(() => Esito.scatta())")
def vai(pg, quando, foto=True):
    """L'app si riapre a quell'ora (ritorno in primo piano)."""
    pg.clock.set_system_time(quando); pg.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))")
    if foto: scatta(pg)
    pg.evaluate("() => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); vai('oggi'); }")
def foto(pg, n):
    if FOTO: pg.wait_for_function(FERMO); pg.screenshot(path=os.path.join(FOTO, 'esito-' + n + '.png'))
def g(pg, t): return pg.locator('.foglio .esito-g[aria-label="%s"]' % t)
def tocca(pg, gruppo, *testi):
    for t in testi: g(pg, gruppo).get_by_role('button', name=t, exact=True).click()
def salva(pg): pg.locator('.foglio-testa button', has_text='Salva').click(); pg.clock.run_for(700)
def largo(pg): return pg.evaluate("() => { const f = document.querySelector('.foglio'), c = [...f.querySelectorAll('*')].filter(e => e.getClientRects().length && e.getBoundingClientRect().right > innerWidth + 1).map(e => e.textContent.slice(0, 20)); return [f.scrollWidth <= f.clientWidth + 1, c.slice(0, 3)]; }")

with sync_playwright() as p:
    b = p.chromium.launch()

    # ---- A. fotografia ----
    pg = apri(b, '2027-01-07T10:00:00+01:00'); scatta(pg)
    ok(pg.evaluate(FOTOGRAFIE) == [], 'A a 4 giorni dall\'esame nessuna fotografia')
    vai(pg, '2027-01-10T09:00:00+01:00', False); pg.wait_for_function("() => Stato.tutti('fotoesame').length === 2")
    f = pg.evaluate(FOTOGRAFIE); bio = next(x for x in f if x['chiave'] == 'p-ai-bio'); sta = next(x for x in f if x['chiave'] == 'esame-sta')
    ok(len(bio['arg']) == 14 and [a[0] for a in bio['arg'][:3]] == ['u1', 'u2', 'u3'] and bio['nome'] == 'Biologia', 'A riaperta l\'app il giorno prima si scatta da sola: 14 argomenti del piano di Biologia')
    R = lambda s, gg: round((1 + 19 / 81 * gg / s) ** -.5, 3)
    ok(bio['arg'][0][2:6] == [R(10, 6), 2, 0, 0] and bio['arg'][1][2] == R(20, 6) and bio['arg'][2][2:6] == [R(4, 5), 1, 3, 4] and bio['arg'][5][2] is None, 'A ricordo previsto per il giorno dell\'esame, elementi e quiz giusti/totali (%s)' % bio['arg'][:3])
    ok([a[:3] for a in sta['arg']] == [['STA1', 'Sampling distributions', R(6, 5)], ['STA2', 'Confidence intervals', None]], 'A Statistics: gli argomenti del corso (%s)' % sta['arg'])
    vai(pg, '2027-01-11T07:30:00+01:00'); f2 = pg.evaluate(FOTOGRAFIE); b2 = next(x for x in f2 if x['chiave'] == 'p-ai-bio')
    ok(len(f2) == 2 and b2['presa'] > bio['presa'], 'A la mattina dell\'esame si aggiorna la stessa, non se ne aggiunge una')
    fissa = json.dumps(b2, sort_keys=True); uguale = lambda: json.dumps(next((x for x in pg.evaluate(FOTOGRAFIE) if x['chiave'] == 'p-ai-bio'), None), sort_keys=True) == fissa
    # app aperta a cavallo delle 8:00 (inizio, senza ora), poi ripassi, ricalcolo ed eliminazione del piano
    pg.clock.set_system_time('2027-01-11T07:59:50+01:00'); pg.clock.run_for(60000); scatta(pg); ok(uguale(), 'A app aperta a cavallo dell\'inizio: la fotografia non cambia')
    pg.evaluate("() => Carte.voci().filter(v => v.c.id.startsWith('cb-')).forEach(v => Carte.valuta(v, 1))"); vai(pg, '2027-01-11T17:00:00+01:00')
    ok(uguale() and pg.evaluate("() => Stato.prendi('mem-cr-cb-u11').ultimo") == '2027-01-11', 'A ripassi dopo l\'esame: la fotografia non cambia')
    ok(pg.evaluate(RIGA) == '', 'C senza ora dell\'esame non si chiede prima delle 18')
    vai(pg, '2027-01-11T18:30:00+01:00'); ok(pg.evaluate(RIGA) == 'Com’è andato l’esame di Biologia? Rispondi Più tardi', 'C dalle 18 Oggi lo chiede (%s)' % pg.evaluate(RIGA)); foto(pg, 'oggi')
    ok(pg.evaluate("() => { const r = document.querySelector('.oggi-modo'); return r.scrollWidth <= r.clientWidth + 1 && [...r.querySelectorAll('button')].every(b => b.getBoundingClientRect().height >= 44); }"), 'C la riga sta in 360 px, tasti da 44 px')

    # ---- C. questionario ----
    prima = pg.evaluate(PIANO)
    pg.locator('.oggi-modo button', has_text='Rispondi').click(); pg.wait_for_selector('.foglio .esito'); t = pg.locator('.foglio').inner_text()
    ok('L’esame di Biologia, 11 gennaio' in t and 'prima di sapere il voto' in t and all(x in t for x in ('Quanto ti sentivi pronto', 'Quali argomenti sono usciti?', 'Che cosa ti ha messo in difficoltà?', 'Che voto hai preso?')) and 'Come sono andati?' not in t, 'C le domande, senza «Come sono andati?» finché non si sceglie un argomento')
    ok(g(pg, 'Quali argomenti sono usciti?').locator('summary').all_inner_texts() == ['Capitolo 1 · 7', 'Capitolo 2 · 7'], 'C con 14 argomenti l\'elenco è per capitolo, chiuso'); foto(pg, 'domande')
    tocca(pg, 'Quanto ti sentivi pronto, prima di entrare?', 'Abbastanza'); pg.locator('.esito-cap summary').first.click(); tocca(pg, 'Quali argomenti sono usciti?', 'Mitosi', 'Meiosi', 'Membrana e trasporto')
    pg.locator('.esito-arg[aria-label="Mitosi"]').get_by_role('button', name='Male').click(); pg.locator('.esito-arg[aria-label="Membrana e trasporto"]').get_by_role('button', name='Bene').click()
    tocca(pg, 'Quali argomenti sono usciti?', 'Anche altro, fuori dal piano'); tocca(pg, 'Che cosa ti ha messo in difficoltà?', 'Poco tempo', 'Agitazione')
    w = largo(pg); ok(w[0] and not w[1], 'C a 360 px niente esce di lato %s' % w); pg.locator('.esito-arg').first.scroll_into_view_if_needed(); foto(pg, 'come')
    salva(pg); pg.wait_for_selector('.dialogo-titolo'); t = pg.locator('.dialogo-titolo').last.inner_text()
    ok(t == 'Vuoi riprendere l’argomento andato male?', 'D alla fine propone, e basta (%s)' % t); foto(pg, 'proposta')
    pg.get_by_role('button', name='Ripassa adesso').click(); pg.wait_for_selector('.carte-area')
    c = pg.locator('dialog.visore[open]').inner_text()
    ok('Fronte u2' in c and re.search(r'\b1\s*(/|di)\s*2\b', c) and pg.evaluate("() => Stato.prendi('mem-cr-cb-u21').ultimo") == '2027-01-11', 'D «Ripassa adesso»: solo le 2 carte di Mitosi, anche se non scadute (%s)' % ' '.join(c.split())[:90])
    pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    E = "() => { const { updatedAt, ...x } = Stato.tutti('esitoesame')[0]; return x; }"; x = pg.evaluate(E)
    ok(x['pronto'] == 3 and x['usciti'] == [['u2', 'Mitosi', 'male'], ['u3', 'Meiosi', ''], ['u1', 'Membrana e trasporto', 'bene']] and x['fuori'] and x['difficolta'] == ['Poco tempo', 'Agitazione'] and 'voto' not in x and x['stato'] == 'fatto', 'C risposte salvate; un argomento senza giudizio resta senza (%s)' % x)
    ok(pg.evaluate(PIANO) == prima, 'D il piano è identico byte per byte'); ok(uguale(), 'A il questionario non tocca la fotografia')
    # Statistics: ora 14:00 del 12/01
    vai(pg, '2027-01-12T17:30:00+01:00'); ok(pg.evaluate(RIGA) == '', 'C con l\'ora: a 3 h 30 dall\'inizio non si chiede ancora (25/12: prove di 2 h 30 più le pause)')
    vai(pg, '2027-01-12T18:10:00+01:00'); ok(pg.evaluate(RIGA).startswith('Com’è andato l’esame di Statistics?'), 'C 4 ore dopo l\'inizio sì')
    pg.locator('.oggi-modo button', has_text='Più tardi').click(); pg.wait_for_function('() => (' + RIGA + ')() === ""'); vai(pg, '2027-01-12T22:00:00+01:00'); r1 = pg.evaluate(RIGA); vai(pg, '2027-01-13T09:00:00+01:00')
    ok(r1 == '' and 'Statistics' in pg.evaluate(RIGA), 'C «Più tardi»: torna il giorno dopo')
    pg.locator('.oggi-modo button', has_text='Rispondi').click(); pg.locator('.foglio button', has_text='Salta questo esame').click(); pg.clock.run_for(500); vai(pg, '2027-01-14T09:00:00+01:00')
    ok(pg.evaluate(RIGA) == '', 'C «Salta»: non si chiede più')
    # voto di Biologia dopo 7 giorni
    vai(pg, '2027-01-18T09:00:00+01:00'); ok(pg.evaluate(RIGA).startswith('Hai saputo il voto dell’esame di Biologia?'), 'C dopo 7 giorni chiede solo il voto (%s)' % pg.evaluate(RIGA))
    V = 'Che voto hai preso?'; pg.locator('.oggi-modo button', has_text='Rispondi').click(); pg.wait_for_selector('.foglio .esito'); ok(pg.locator('.foglio .esito-g').count() == 1, 'C una domanda sola'); foto(pg, 'voto')
    tocca(pg, V, 'In trentesimi'); pg.locator('.esito-voto input').fill('17'); salva(pg); ok(pg.locator('.foglio .esito').count() == 1 and 'Non superato' in pg.locator('#avvisi').inner_text(), 'C 17/30 non si salva: dice di scegliere «Non superato»')
    ok(not pg.locator('.esito-voto .chip').is_visible(), 'C «e lode» solo con 30'); pg.locator('.esito-voto input').fill('30'); pg.locator('.esito-voto .chip').click(); salva(pg)
    ok('18 a 30' not in pg.locator('#avvisi').inner_text(), 'C salvato il voto giusto, l\'avviso d\'errore se ne va')
    x = pg.evaluate(E); ok(x['voto'] == {'scala': 30, 'n': 30, 'lode': True} and x['pronto'] == 3 and len(x['usciti']) == 3, 'C 30 e lode, le altre risposte restano (%s)' % x['voto']); vai(pg, '2027-01-19T09:00:00+01:00'); ok(pg.evaluate(RIGA) == '', 'C col voto non si chiede più')

    # ---- E. Progressi e menu ----
    pg.evaluate("() => vaiStudio('esami')"); pg.locator('.esami-passati summary').click(); v = pg.locator('.esame-voto').all_inner_texts()
    ok(v == ['Com’è andato?', '30 e lode'], 'E Esami passati: il voto o «Com\'è andato?», anche per l\'esame del solo piano (%s)' % v); foto(pg, 'progressi')
    ok(pg.evaluate("() => document.querySelector('.esami-sim').scrollWidth <= document.querySelector('.esami-sim').clientWidth + 1"), 'E a 360 px niente scorre di lato')
    for voto, tasto, atteso, scritto in (('7.5', 'In decimi', {'scala': 10, 'n': 7.5}, '7,5/10'), (None, 'Non superato', 'no', 'Non superato'), ('24', 'In trentesimi', {'scala': 30, 'n': 24}, '24/30')):
        pg.locator('.esame-voto').first.click(); pg.wait_for_selector('.foglio .esito'); tocca(pg, V, tasto)
        if voto: pg.locator('.esito-voto input').fill(voto)
        salva(pg); pg.wait_for_function("t => document.querySelector('.esame-voto').textContent === t", arg=scritto); x = pg.evaluate("() => Stato.tutti('esitoesame').find(x => x.chiave === 'esame-sta')")
        ok(x['voto'] == atteso and x['stato'] == 'fatto', 'E riaperto da Progressi: %s, nella sua scala' % scritto)
    m = pg.evaluate("() => [MenuLungo.esame(Stato.prendi('esame-sta')), MenuLungo.esame(Stato.prendi('esame-poi'))].map(l => l.filter(Boolean).map(v => v.t))")
    ok('Com’è andato' in m[0] and not any('Simulazione' in t or 'Ripianifica' in t for t in m[0]) and len(m[0]) <= 6 and "Simulazione d'esame" in m[1] and 'Com’è andato' not in m[1], 'E menu: passato %s, futuro %s' % tuple(m))

    # ---- F. peso, backup, ponte; poi piano eliminato ----
    k = pg.evaluate("() => { const l = Stato.esporta().filter(r => r.type === 'fotoesame' || r.type === 'esitoesame'); return [l.length, l.map(r => [r.type, new Blob([JSON.stringify(r)]).size])]; }")
    ok(k[0] == 4 and sum(x[1] for x in k[1]) < 4096, 'F dopo 2 esami: %d record, %d byte (%s), nella lista che va in backup, Drive e ponte' % (k[0], sum(x[1] for x in k[1]), k[1]))
    pg.evaluate("() => { const c = JSON.parse(JSON.stringify(Stato.prendi('pk-ai-bio').contenuto)); c.unita = c.unita.slice(2).map((u, i) => ({ ...u, uid: 'n' + i, titolo: u.titolo + ' (nuovo)' })); PianiAI.salvaPiano(c); }"); scatta(pg)
    ok(pg.evaluate("() => Studio.pkPiani()[0].unita[0].uid") == 'n0' and uguale(), 'A piano ricalcolato con altri argomenti: la fotografia tiene quelli di prima')
    pg.evaluate("() => { Stato.elimina('pk-ai-bio'); vaiStudio('esami'); document.querySelector('.esami-passati').open = true; }")
    ok(pg.locator('.esame-voto').all_inner_texts() == ['24/30', '30 e lode'] and uguale(), 'F piano eliminato: voto e fotografia restano (%s, %s)' % (pg.locator('.esame-voto').all_inner_texts(), uguale()))
    tutto = pg.evaluate("() => Stato.esporta().filter(r => /esame|materia/.test(r.type))"); pg.context.close()
    pg = apri(b, '2027-01-20T09:00:00+01:00', dati=None); pg.evaluate("l => Stato.unisci(l)", tutto); ok(pg.evaluate("() => [Stato.tutti('fotoesame').length, testoVoto(Stato.tutti('esitoesame').find(x => x.chiave === 'p-ai-bio'))]") == [2, '30 e lode'], 'F su un dispositivo nuovo arrivano tutti'); pg.context.close()

    # ---- A bis. la data cambia ----
    pg = apri(b, '2027-01-10T09:00:00+01:00'); scatta(pg); pg.evaluate("() => { const e = Stato.prendi('esame-sta'); e.data = '2027-02-15'; Stato.salva(e); }"); vai(pg, '2027-01-12T17:00:00+01:00')
    VALE = "k => { const e = esamiTutti().find(e => e.chiave === k), f = Esito.fotoDi(e); return f ? [f.data, !!f.tardiva] : null; }"
    ok(pg.evaluate(VALE, 'esame-sta') is None and 'Statistics' not in pg.evaluate(RIGA), 'A esame rinviato dopo la fotografia: la vecchia resta ma non vale per la data nuova, e il 12 non si chiede niente')
    vai(pg, '2027-02-14T09:00:00+01:00'); n = len([x for x in pg.evaluate(FOTOGRAFIE) if x['chiave'] == 'esame-sta']); ok(pg.evaluate(VALE, 'esame-sta') == ['2027-02-15', False] and n == 2, 'A vicino alla data nuova se ne scatta un\'altra, e vale quella (%d in tutto)' % n)
    vai(pg, '2027-02-15T17:00:00+01:00'); pg.evaluate("() => { const e = Stato.prendi('esame-sta'); e.data = '2027-02-16'; Stato.salva(e); }"); vai(pg, '2027-02-17T09:00:00+01:00')
    ok(pg.evaluate(VALE, 'esame-sta') == ['2027-02-15', False] and len([x for x in pg.evaluate(FOTOGRAFIE) if x['chiave'] == 'esame-sta']) == 2, 'A data corretta di un giorno a esame fatto: vale ancora la fotografia presa prima, nessuna nuova'); pg.context.close()
    pg = apri(b, '2027-01-15T09:00:00+01:00'); scatta(pg); ok(pg.evaluate(VALE, 'p-ai-bio') == ['2027-01-11', True], 'A app chiusa nei giorni prima: fotografia tardiva, segnata come tale'); pg.context.close()

    # ---- A ter. lo stesso esame nel piano e come record (revisione di B, 22/12): una voce sola, stessa fotografia, stesse risposte ----
    MIO = "() => { Stato.salva({ id: 'es-mio', type: 'esame', updatedAt: 0, nome: 'Appello di biologia', data: '2027-01-11', ora: '09:00', materie: ['BIO'] }, true); }"
    UNDICI = "() => { const l = esamiTutti().filter(e => e.data === '2027-01-11'); return l.map(e => { const f = Esito.fotoDi(e), x = esitoDi(e); return [e.nome, e.ora || '', f ? new Date(f.presa).getDate() : 0, !!f?.tardiva, f ? f.arg.length : 0, testoVoto(x)]; }); }"
    RISP = "() => Esito.apri(esamiTutti().find(e => e.data === '2027-01-11'))"
    pg = apri(b, '2027-01-10T09:00:00+01:00'); scatta(pg); pg.evaluate(MIO); vai(pg, '2027-01-11T08:30:00+01:00'); r = pg.evaluate(UNDICI)
    ok(r == [['Appello di biologia', '09:00', 11, False, 14, '']] and len([x for x in pg.evaluate(FOTOGRAFIE) if x['data'] == '2027-01-11']) == 1, 'A record con l\'ora aggiunto dopo la fotografia: una voce sola, la fotografia è la stessa e si aggiorna fino alle 9 (%s)' % r)
    vai(pg, '2027-01-11T12:00:00+01:00'); ok(pg.evaluate(UNDICI)[0][2:4] == [11, False], 'A dopo l\'inizio nessuna tardiva')
    pg.evaluate(RISP); tocca(pg, V, 'In trentesimi'); pg.locator('.esito-voto input').fill('27'); salva(pg)
    pg.evaluate("() => Stato.elimina('es-mio')"); r = pg.evaluate(UNDICI); ok(r == [['Biologia', '', 11, False, 14, '27/30']], 'A record eliminato, piano rimasto: fotografia e voto passano all\'esame del piano (%s)' % r); pg.context.close()
    pg = apri(b, '2027-01-10T09:00:00+01:00'); scatta(pg); vai(pg, '2027-01-11T19:00:00+01:00'); pg.evaluate(RISP); tocca(pg, V, 'In decimi'); pg.locator('.esito-voto input').fill('8'); salva(pg); pg.evaluate(MIO); vai(pg, '2027-01-11T20:00:00+01:00'); r = pg.evaluate(UNDICI)
    ok(r == [['Appello di biologia', '09:00', 10, False, 14, '8/10']] and pg.evaluate(RIGA) == '', 'A record aggiunto dopo le risposte: restano voto e fotografia, e non si richiede (%s)' % r)
    pg.evaluate("() => Stato.elimina('pk-ai-bio')"); r = pg.evaluate(UNDICI); ok(r == [['Appello di biologia', '09:00', 10, False, 14, '8/10']], 'A piano eliminato, record rimasto: tutto resta sul record (%s)' % r); pg.context.close()
    pg = apri(b, '2027-01-10T09:00:00+01:00'); scatta(pg); pg.evaluate("() => Stato.elimina('pk-ai-bio')"); pg.evaluate(MIO); r = pg.evaluate(UNDICI); ok(r == [['Appello di biologia', '09:00', 10, False, 14, '']], 'A piano eliminato e poi record aggiunto: la fotografia va al record per data e materia (%s)' % r); pg.context.close()
    pg = apri(b, '2027-01-10T09:00:00+01:00', dopo="() => Stato.salva({ id: 'es-sta2', type: 'esame', updatedAt: 0, nome: 'Statistics oral', data: '2027-01-11', materie: ['STA'] }, true)"); scatta(pg); r = pg.evaluate(UNDICI)
    ok(sorted([x[0], x[4]] for x in r) == [['Biologia', 14], ['Statistics oral', 2]], 'A due esami diversi lo stesso giorno restano due, ognuno con i suoi argomenti (%s)' % r); pg.context.close()

    # ---- C bis. un esame di prima della funzione ----
    pg = apri(b, '2026-12-23T19:00:00+01:00', dopo="() => { const e = Stato.prendi('esame-sta'); e.data = '2026-12-10'; Stato.salva(e, true); }"); vai(pg, '2026-12-23T19:05:00+01:00'); r = pg.evaluate(RIGA); pg.evaluate("() => { vaiStudio('esami'); document.querySelector('.esami-passati').open = true; }")
    ok(r == '' and pg.locator('.esame-voto').all_inner_texts() == ['Com’è andato?'], 'C un esame del 10/12, prima della funzione: Oggi non lo chiede, da Progressi si può'); pg.context.close()

    # ---- B. due dispositivi ----
    uno = apri(b, '2027-01-10T08:00:00+01:00'); scatta(uno); due = apri(b, '2027-01-11T07:00:00+01:00', dopo="() => { const m = Stato.rec.get('mem-cr-cb-u11'); m.s = 40; m.ultimo = '2027-01-10'; Stato.salva(m, true); }"); scatta(due)
    A, B_ = [q.evaluate("() => Stato.tutti('fotoesame').filter(f => f.chiave === 'p-ai-bio')") for q in (uno, due)]
    uno.evaluate("l => Stato.unisci(l)", B_); due.evaluate("l => Stato.unisci(l)", A)
    s = [q.evaluate("() => { const f = Esito.fotoDi(esamiTutti().find(e => e.chiave === 'p-ai-bio')); return [Stato.tutti('fotoesame').filter(f => f.chiave === 'p-ai-bio').length, f.id, f.arg[0][2]]; }") for q in (uno, due)]
    ok(A[0]['id'] != B_[0]['id'] and s[0] == s[1] == [2, B_[0]['id'], B_[0]['arg'][0][2]] and s[0][2] != A[0]['arg'][0][2], 'B due fotografie, nessuna persa; su tutti e due vale l\'ultima presa prima dell\'inizio (%s)' % s)
    # altro account: tutto va via con i dati
    uno.evaluate("() => Privacy.svuotaAccount()"); ok(uno.evaluate("() => Stato.esportaTutto().filter(r => /esame$/.test(r.type)).length") == 0, 'F cambio di account: fotografie ed esiti vanno via con gli altri dati'); uno.context.close(); due.context.close()

    # ---- F. artefatto, e in orizzontale ----
    subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True); srvA, BASE_A = servi(os.path.join(RAD, 'dist-artefatto'))
    pg = apri(b, '2027-01-11T19:00:00+01:00', BASE_A + 'index.html', w=844, h=390); vai(pg, '2027-01-11T19:01:00+01:00')
    pg.locator('.oggi-modo button', has_text='Rispondi').click(); pg.wait_for_selector('.foglio .esito'); tocca(pg, 'Quanto ti sentivi pronto, prima di entrare?', 'Molto'); w = largo(pg); foto(pg, 'orizzontale'); salva(pg)
    ok(pg.evaluate("() => IN_ARTEFATTO && Stato.tutti('esitoesame')[0].pronto") == 4 and w[0] and not w[1], 'F artefatto a 844×390: si risponde e si salva'); pg.context.close(); srvA.shutdown()
    ok(not js, 'nessun errore JS (%s)' % js[:3]); b.close()
srv.shutdown()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK')
raise SystemExit(1 if err else 0)
