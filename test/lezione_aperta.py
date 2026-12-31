"""25/12/2026 (visto da A, riprodotto dai pulsanti): la lezione aperta teneva la copia letta all'apertura e a ogni tocco («Avanti», una risposta) la riscriveva: la schermata e le risposte
arrivate intanto da un altro dispositivo sparivano qui e, alla sincronizzazione, anche da Drive. Tornavano solo se l'altro dispositivo sincronizzava ancora.
Due dispositivi a 360 px, IT e EN, due materie. Simulati: Drive, l'accesso e ciò che scrive Claude (la schermata 3). Lezione, «Avanti», livelli e risposte sono i pulsanti veri.
- S «Avanti» dopo l'arrivo: schermata, risposta e parte già vista restano, qui, a video e su Drive; un terzo dispositivo le ha anche se quello che le ha scritte non sincronizza più;
- R la stessa domanda risposta altrove e poi qui: restano tutte e due le risposte; risposta qui e altrove senza sincronizzare in mezzo: i dispositivi finiscono uguali. Limite dichiarato: di quelle due risposte ne resta una (regola di UnioneLz);
- D a lezione aperta arriva un'altra generazione con altre domande: la risposta data qui (a scelta o scritta) resta, e i due finiscono uguali;
- L livello cambiato qui: una copia vecchia che arriva non lo riporta indietro; C testo corretto o riscritto qui: non torna quello di prima, e la risposta arrivata entra;
- P l'altra copia è divisa in altro modo e più scritta: si resta sul concetto aperto, anche se il suo numero cambia; se quel concetto non c'è più, la posizione è valida;
- E lezione eliminata altrove mentre è aperta: non ricompare, e lo dice.
Uso: python3 test/lezione_aperta.py"""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, MASCOTTE_SPENTA
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:300]))
    if not c: err.append(m)
src = open(os.path.join(QUI, 'sync.py'), encoding='utf8').read(); FINTO = src[src.index('FINTO = r"""') + 12:]; FINTO = FINTO[:FINTO.index('"""')]
CASI = {'it': ('Anatomia', 'Il plesso brachiale', ['Radici', 'Tronchi', 'Fasci'], ['Le radici vanno da C5 a T1.', 'I tre tronchi si dividono.', 'I fasci circondano la arteria ascellare.'], 'Da dove nasce il plesso?'),
        'en': ('Statistics', 'Sampling basics', ['Sample', 'Mean', 'Error'], ['A sample is drawn from a population.', 'The mean of the samples is normal.', 'The standard error shrinks with n.'], 'What is a sample?')}
def lezione(c):
    m, t, conc, x, q = c; dom = lambda q: [dict(q=q, opts=['uno', 'due', 'tre', 'quattro'], giusta='uno', esiti=[], spieg='')]
    s = [dict(concetto=conc[i], pagine=[i + 1], testo=x[i] if i < 2 else '', livello='media', domande=dom(q + ' %d' % i) if i < 2 else [], vista=0) for i in range(3)]; s[0]['altri'] = {'breve': {'testo': 'Breve: ' + x[0]}}
    return dict(id='lz-x', type='lezione', v=1, updatedAt=0, fileId='lib-x', pagine=[1, 2, 3], titolo=t, materia=m, livello='media', schermate=s, pos=0)
METTI = "async ([l, m]) => { await Stato.salva({ id: 'lib-x', type: 'libro', updatedAt: 0, nome: 'Libro ' + m, materia: m, fonte: 'auto', mappa: null, pdf: [{ nome: 'x.pdf', id: 'locale-x', versione: 'v', pagine: 3 }] }); await Stato.salva(l); await Stato.scritto(); }"
STATO = "() => { const l = Stato.prendi('lz-x'); return l ? { t3: l.schermate[2].testo, e: l.schermate[0].domande[0].esiti || [], v: l.schermate[1].vista || 0, pos: l.pos } : null; }"
CLAUDE = "async t => { const l = JSON.parse(JSON.stringify(Stato.prendi('lz-x'))); l.schermate[2].testo = t; l.schermate[1].vista = 777; await Stato.salva(l); }"
with sync_playwright() as p:
    b = p.chromium.launch()
    def banco(c):
        drive = {'files': {}, 'next': 1, 'log': []}
        def acceso():
            k = b.new_context(bypass_csp=True, service_workers='block', viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome')
            for u in ('**/accounts.google.com/**', '**/apis.google.com/**'): k.route(u, lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
            k.add_init_script(MASCOTTE_SPENTA); g = k.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.add_init_script('window.__drive = ' + json.dumps(drive) + ';' + FINTO); g.goto(ruolo_url(BASE + 'index.html', 'owner')); g.wait_for_selector('.tabbar'); return g
        def sync(x):
            x.evaluate("d => { Object.assign(window.__drive, d); window.__drive.log = []; }", drive); x.evaluate("() => Drive.sincronizza(true)"); x.wait_for_function("() => Drive.stato.sync === 'ok'")
            d = x.evaluate("() => window.__drive"); drive.update(files=d['files'], next=d['next'])
        A = acceso(); A.evaluate(METTI, [lezione(c), c[0]]); sync(A); C = acceso(); sync(C); return acceso, sync, A, C
    def apri(x, segno='.visore .qz-lett'):
        x.locator('.tabbar button', has_text='Biblioteca').click(); x.locator('.bv-viste').click(); x.locator('.tendina-menu button', has_text='Lezioni').click()
        x.locator('section[aria-label="Lezioni"] .bib-apri').click(); x.locator('.visore button', has_text='Avanti').wait_for(); x.wait_for_selector(segno)
    def tocca(x, t): x.locator('.visore button', has_text=t).first.click()
    def rispondi(x, t): x.locator('.visore .qz-opz-b', has_text=t).first.click(); x.wait_for_selector('.visore .qz-verdetto')

    for lin, c in CASI.items():
        # S
        acceso, sync, A, C = banco(c); apri(A); C.evaluate(CLAUDE, c[3][2]); apri(C); rispondi(C, 'uno'); sync(C); sync(A); r = A.evaluate(STATO)
        ok(r['t3'] == c[3][2] and r['e'] == [1] and A.locator('.visore').count() == 1, 'S %s: arrivate a lezione aperta' % lin, r)
        tocca(A, 'Avanti'); A.locator('.lz-pos', has_text=c[2][1]).wait_for(); r = A.evaluate(STATO); ok(r == {'t3': c[3][2], 'e': [1], 'v': 777, 'pos': 1}, 'S %s: dopo «Avanti» schermata, risposta e parte vista restano' % lin, r)
        tocca(A, 'Avanti'); A.locator('.lz-pos', has_text=c[2][2]).wait_for(); r = A.locator('.lz-testo').first.inner_text(); ok(c[3][2] in r, 'S %s: la schermata arrivata si legge' % lin, r)
        sync(A); T = acceso(); sync(T); r = T.evaluate(STATO); ok(r and r['t3'] == c[3][2] and r['e'] == [1], 'S %s: un terzo dispositivo la riceve, anche se chi l’ha scritta non sincronizza più' % lin, r)
        for x in (A, C, T): x.context.close()
        # R
        acceso, sync, A, C = banco(c); apri(A); apri(C); rispondi(C, 'uno'); sync(C); sync(A); rispondi(A, 'due'); r = A.evaluate(STATO)['e']; ok(r == [1, 0], 'R %s: risposta altrove e poi qui: restano tutte e due' % lin, r)
        for x in (A, C): sync(x)
        r = [x.evaluate(STATO)['e'] for x in (A, C)]; ok(r == [[1, 0], [1, 0]], 'R %s: uguali sui due dispositivi' % lin, r); A.context.close(); C.context.close()
        acceso, sync, A, C = banco(c); apri(A); apri(C); rispondi(C, 'uno'); rispondi(A, 'due')
        for x in (C, A, C, A): sync(x)
        r = [x.evaluate(STATO)['e'] for x in (A, C)]; ok(r[0] == r[1] and len(r[0]) == 1, 'R %s: risposte date senza sincronizzare in mezzo: stessa copia sui due' % lin, r); A.context.close(); C.context.close()
        # D (31/12, trovato da D): a lezione aperta arriva un'altra generazione, con altre domande e più risposte. La risposta data alla domanda che si ha davanti spariva
        for come in ('scelta', 'perche'):
            acceso, sync, A, C = banco(c)
            if come == 'perche': A.evaluate("async () => { const l = JSON.parse(JSON.stringify(Stato.prendi('lz-x'))); l.schermate[0].domande = [{ q: 'Perché qui?', giusta: 'Così.', perche: true, esiti: [] }]; await Stato.salva(l); }")
            apri(A, '.visore .qz-lett' if come == 'scelta' else '.visore .qz-elabora textarea')
            C.evaluate("async () => { const l = JSON.parse(JSON.stringify(Stato.prendi('lz-x'))); l.schermate.forEach((s, i) => { if (!s.testo) return; s.testo = 'Altra versione ' + i + '.'; delete s.altri; s.domande = [{ q: 'Altra domanda ' + i + '?', opts: ['uno', 'due', 'tre', 'quattro'], giusta: 'uno', esiti: [1, 1], spieg: '' }]; }); await Stato.salva(l); }"); sync(C); sync(A)
            if come == 'scelta': rispondi(A, 'due')
            else: A.locator('.visore .qz-elabora textarea').fill('La mia risposta.'); A.locator('.visore .qz-elabora button', has_text='Confronta').click(); A.locator('.visore button', has_text='Ci sono').click(); A.wait_for_selector('.visore .qz-verdetto')
            D_ = "() => Stato.prendi('lz-x').schermate[0].domande.map(d => [d.q, d.esiti || [], d.risposta || '']).sort()"; mia = ['Perché qui?', [1], 'La mia risposta.'] if come == 'perche' else [c[4] + ' 0', [0], '']; r = A.evaluate(D_)
            ok(r == sorted([['Altra domanda 0?', [1, 1], ''], mia]), 'D %s, %s: la risposta resta, con quelle arrivate' % (lin, come), r); tocca(A, 'Avanti'); tocca(A, 'Indietro'); r = A.locator('.visore').inner_text(); ok(mia[0] in r and 'Altra domanda 0?' in r and 'Altra versione 0.' in r, 'D %s, %s: tornando si vedono tutte e due' % (lin, come), r[:300])
            for x in (A, C, A, C): sync(x)
            r = [x.evaluate(D_) for x in (A, C)]; ok(r[0] == r[1] and mia in r[0] and len(r[0]) == 2, 'D %s, %s: uguali sui due dispositivi' % (lin, come), r); A.context.close(); C.context.close()
        # D2: la copia arriva nello stesso istante del tocco, prima che la lezione aperta se ne accorga; due risposte di fila
        acceso, sync, A, C = banco(c); A.evaluate("async () => { const l = JSON.parse(JSON.stringify(Stato.prendi('lz-x'))); l.schermate[0].domande.push({ q: 'Seconda mia?', opts: ['uno', 'due', 'tre', 'quattro'], giusta: 'uno', esiti: [], spieg: '' }); await Stato.salva(l); }"); apri(A)
        r = A.evaluate("""async () => { const l = JSON.parse(JSON.stringify(Stato.prendi('lz-x'))); l.updatedAt += 1000; const s = l.schermate[0]; s.testo = 'Altra versione.'; delete s.altri; s.domande = [{ q: 'Altra domanda 0?', opts: ['uno', 'due'], giusta: 'uno', esiti: [1, 1, 1], spieg: '' }];
          const q = [...document.querySelectorAll('.visore .lz-q')].map(x => x.querySelector('.qz-opz-b')); Stato.unisci([l]); q[0].click(); q[1].click(); await Stato.scritto(); return Stato.prendi('lz-x').schermate[0].domande.map(d => [d.q, d.esiti]).sort(); }""")
        ok(r == sorted([['Altra domanda 0?', [1, 1, 1]], [c[4] + ' 0', [1]], ['Seconda mia?', [1]]]), 'D2 %s: arrivo e due risposte nello stesso istante: restano tutte' % lin, r); A.context.close(); C.context.close()
        # D3 (31/12, trovato da D): un terzo dispositivo ha ancora la prima copia, senza risposte, e sincronizza dopo: non riporta le domande scartate. Poi risponde lui a una sua: resta anche quella
        acceso, sync, A, C = banco(c); A.evaluate("async () => { const l = JSON.parse(JSON.stringify(Stato.prendi('lz-x'))); l.schermate[0].domande.push({ q: 'Seconda mia?', opts: ['uno', 'due', 'tre', 'quattro'], giusta: 'uno', esiti: [], spieg: '' }); await Stato.salva(l); }"); sync(A); sync(C); T = acceso(); sync(T); apri(A); apri(T)
        C.evaluate("async () => { const l = JSON.parse(JSON.stringify(Stato.prendi('lz-x'))); l.schermate.forEach((s, i) => { if (!s.testo) return; s.testo = 'Altra versione ' + i + '.'; delete s.altri; s.domande = [{ q: 'Altra domanda ' + i + '?', opts: ['uno', 'due', 'tre', 'quattro'], giusta: 'uno', esiti: [1, 1], spieg: '' }]; }); await Stato.salva(l); }"); sync(C); sync(A); rispondi(A, 'due')
        T.evaluate("async () => { const l = JSON.parse(JSON.stringify(Stato.prendi('lz-x'))); l.schermate[1].vista = 5; await Stato.salva(l); }")
        for x in (A, T, C, A, T, C, A): sync(x)
        D3 = "() => { const s = Stato.prendi('lz-x').schermate[0]; return [s.testo, s.domande.map(d => [d.q, d.esiti || []]).sort()]; }"; att = ['Altra versione 0.', sorted([['Altra domanda 0?', [1, 1]], [c[4] + ' 0', [0]]])]; r = [x.evaluate(D3) for x in (A, C, T)]
        ok(all(y == att for y in r), 'D3 %s: tre dispositivi: niente domande scartate, la risposta c’è ovunque' % lin, r)
        T.locator('.visore .lz-q', has_text='Seconda mia?').locator('.qz-opz-b', has_text='uno').click()
        for x in (T, A, C, T, A, C): sync(x)
        att[1] = sorted(att[1] + [['Seconda mia?', [1]]]); r = [x.evaluate(D3) for x in (A, C, T)]; ok(all(y == att for y in r), 'D3 %s: il terzo risponde a una domanda che ha ancora davanti: resta ovunque' % lin, r)
        for x in (A, C, T): x.context.close()
        # D4 (31/12, scelta dell'utente): le domande già risposte della versione scartata si vedono, con risposta e spiegazione, in fondo alle altre; 6 e 9 domande a 360 px
        for tot in (6, 9):
            acceso, sync, A, C = banco(c); QS = """async ([k, n, r]) => { const l = JSON.parse(JSON.stringify(Stato.prendi('lz-x'))), s = l.schermate[0]; s.testo = 'Versione ' + k + '.'; delete s.altri;
              s.domande = Array.from({ length: n }, (_, i) => ({ q: k + ' domanda ' + (i + 1) + '?', opts: ['uno', 'due', 'tre', 'quattro'], giusta: 'uno', spieg: 'Spiegazione ' + k + (i + 1) + '.', scelta: r ? 'due' : undefined, esiti: Array(r).fill(0) })); await Stato.salva(l); }"""
            A.evaluate(QS, ['A', tot - 3, 1]); C.evaluate(QS, ['C', 3, 3])
            for x in (A, C, A, C): sync(x)
            for x in (A, C):
                apri(x); t = x.locator('.visore').inner_text(); r = x.evaluate("() => [document.querySelectorAll('.visore .lz-q').length, document.documentElement.scrollWidth, Math.max(...[...document.querySelectorAll('.visore *')].map(e => e.getBoundingClientRect().right))]")
                ok(r[0] == tot and r[1] <= 360 and r[2] <= 360.5 and all('%s domanda %d?' % (k, i + 1) in t and 'Spiegazione %s%d.' % (k, i + 1) in t for k, m in (('C', 3), ('A', tot - 3)) for i in range(m)), 'D4 %s: %d domande a 360 px, tutte con risposta e spiegazione' % (lin, tot), [r, t[:200]])
            if os.environ.get('FOTO'): A.locator('.visore .lz-q').nth(3).scroll_into_view_if_needed(); A.screenshot(path=os.environ['FOTO'] + '/d4-%s-%d.png' % (lin, tot))
            A.context.close(); C.context.close()
        # L
        acceso, sync, A, C = banco(c); apri(A); tocca(A, 'Semplice'); A.locator('.lz-testo', has_text='Breve: ').first.wait_for(); C.evaluate(CLAUDE, c[3][2]); sync(C); sync(A); tocca(A, 'Avanti'); tocca(A, 'Indietro')
        r = A.evaluate("() => { const l = Stato.prendi('lz-x'); return [l.livello, l.schermate[0].testo, l.schermate[0].altri?.media?.testo, l.schermate[2].testo]; }"); ok(r == ['breve', 'Breve: ' + c[3][0], c[3][0], c[3][2]], 'L %s: il livello scelto qui resta, con l’altro da parte' % lin, r)
        # C
        r = A.evaluate("""([l, q]) => { if (!UnioneLz.accogli) return null; const k = x => JSON.parse(JSON.stringify(x)), vecchia = k(l), corr = { t: 5, p: 1, da: l.schermate[0].testo, a: 'Corretto.' }; vecchia.schermate[0].domande[0].esiti = [1]; const out = [];
          for (const cc of [[corr], null]) { const mia = k(l), sc = mia.schermate[0], d = sc.domande[0]; sc.testo = 'Corretto.'; sc.vista = 9; if (cc) sc.corr = cc; UnioneLz.accogli(mia, k(vecchia)); out.push([sc.testo, mia.schermate[0] === sc, sc.domande[0] === d, d.esiti, sc.vista]); } return out; }""", [lezione(c), c[4]])
        ok(r == [['Corretto.', True, True, [1], 9]] * 2, 'C %s: corretto o riscritto qui: resta, la risposta entra, gli oggetti in mano alla schermata sono gli stessi' % lin, r)
        # P
        r = A.evaluate("""l => { if (!UnioneLz.accogli) return null; const k = x => JSON.parse(JSON.stringify(x)), out = [];
          for (const c_e of [1, 0]) { const mia = k(l), sua = k(l), qui = mia.schermate[1]; mia.pos = 1; sua.schermate[2].testo = 'Scritta.'; sua.schermate.unshift({ concetto: 'Prima', pagine: [9], testo: 'Aggiunta.', livello: 'media', domande: [], vista: 0 });
            if (!c_e) sua.schermate.splice(2, 1); UnioneLz.accogli(mia, sua); out.push([mia.schermate.length, mia.schermate[mia.pos] === qui, !!mia.schermate[mia.pos]]); } return out; }""", lezione(c))
        ok(r and r[0] == [4, True, True] and r[1][0] == 3 and r[1][2], 'P %s: una schermata aggiunta prima: si resta sul concetto aperto' % lin, r)
        # E
        C.evaluate("async () => { Stato.elimina('lz-x'); await Stato.scritto(); }"); sync(C); sync(A); tocca(A, 'Avanti'); A.locator('.lz-pos', has_text=c[2][1]).wait_for(); r = [A.evaluate(STATO), A.locator('#avvisi').inner_text()]
        ok(r[0] is None and 'Questa lezione non c’è più: è stata eliminata da un altro dispositivo.' in r[1], 'E %s: eliminata altrove: non ricompare, e lo dice' % lin, r)
        for x in (A, C): sync(x)
        r = [x.evaluate(STATO) for x in (A, C)]; ok(r == [None, None], 'E %s: resta eliminata sui due' % lin, r); A.context.close(); C.context.close()
    b.close()
srv.shutdown(); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); raise SystemExit(1 if err else 0)
