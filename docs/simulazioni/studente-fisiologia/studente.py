"""Simulazione: uno studente NUOVO (ospite, app vuota) con un manuale di 418 pagine e il programma d'esame.
Biblioteca → indice → piano dal libro con programma → quiz su un'unità (AI simulata) → quiz dall'indice.
Misura: tempo macchina per passo, tocchi, caratteri scritti, stima del tempo umano (KLM adattato al telefono), errori.
Uso: python3 studente.py <repo> <cartella fonti> <cartella uscita>"""
import functools, http.server, json, os, re, sys, threading, time, traceback
from playwright.sync_api import sync_playwright

REPO, FONTI, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
VER = json.load(open(os.path.join(FONTI, 'verita.json'), encoding='utf-8'))
PROGRAMMA = open(os.path.join(FONTI, 'programma.txt'), encoding='utf-8').read()
PDF = os.path.join(FONTI, 'Fisiologia umana.pdf')
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=os.path.join(REPO, 'dist')))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
PORTA = srv.server_address[1]
ORIGINE = 'http://studente.localhost:%d' % PORTA   # host non locale: l'app lo tratta come un account ospite, non come il proprietario

# KLM adattato al telefono [Card, Moran, Newell 1983; valori mobili da letteratura HCI, stima]
T_TOCCO, T_MENTALE, T_CAR, T_FILE, T_INCOLLA, T_LEGGI = 1.0, 1.35, 0.35, 6.0, 2.5, 0.25   # s; leggere: s per riga di testo nuova
passi, errori, attriti = [], [], []
corrente = None
class Passo:
    def __init__(s, nome): s.nome, s.tocchi, s.car, s.extra, s.mentali, s.t0 = nome, 0, 0, 0.0, 0, time.time()
    def umano(s): return s.tocchi * T_TOCCO + s.mentali * T_MENTALE + s.car * T_CAR + s.extra
def inizia(nome):
    global corrente
    if corrente: chiudi()
    corrente = Passo(nome)
def chiudi():
    global corrente
    c = corrente; corrente = None
    passi.append({'passo': c.nome, 'macchina_s': round(time.time() - c.t0, 1), 'tocchi': c.tocchi, 'caratteri': c.car, 'decisioni': c.mentali, 'umano_s': round(c.umano() + (time.time() - c.t0) * 0, 1)})
def tocca(loc, decisione=True, **kw):
    corrente.tocchi += 1; corrente.mentali += 1 if decisione else 0
    loc.click(**kw)
def scrivi(loc, t, incolla=False):
    if incolla: corrente.extra += T_INCOLLA; corrente.tocchi += 1
    else: corrente.car += len(t)
    loc.fill(t)
def errore(passo, cosa, dettaglio=''):
    errori.append({'passo': passo, 'errore': cosa, 'dettaglio': dettaglio}); print('  ✗', passo, '—', cosa, dettaglio[:300])
def attrito(passo, cosa):
    attriti.append({'passo': passo, 'attrito': cosa}); print('  ~', passo, '—', cosa)
def foto(pg, nome): pg.screenshot(path=os.path.join(OUT, nome + '.png'))

# AI simulata (generatore e revisore): domande che citano frasi VERE delle pagine inviate
MOCK = r'''() => {
  localStorage.setItem('imc-groq-chiave', 'gsk_simulata');
  window._chiamateAI = [];
  let k = 0;
  window.fetch = (orig => async (u, o) => {
    if (typeof u !== 'string' || !/groq|openai|chat\/completions|mock/.test(u) || !o || !o.body) return orig(u, o);
    const b = JSON.parse(o.body), sys = b.messages[0].content, us = b.messages[b.messages.length - 1].content; _chiamateAI.push({ model: b.model, sys: sys.slice(0, 80), n: us.length, us });
    const frasi = (us.match(/[A-ZÈ][^.\n]{50,220}\./g) || []).filter(f => !/Scrivi|domand|JSON|risposta|revisore|FONTI|regole/i.test(f));
    const cita = i => frasi.length ? frasi[i % frasi.length] : 'nessuna frase';
    let out;
    if (sys.includes('revisore delle correzioni')) { const dati = JSON.parse(us.split('\n')[1]); out = { correzioni: dati.map(d => ({ i: d.i, problema: '' })) }; }
    else if (sys.includes('revisore')) {
      const blocchi = us.split('DOMANDE:')[1].split('FONTI:')[0].trim().split(/\n\n(?=\d+\))/);
      out = { esiti: blocchi.map(bl => { const i = +bl.match(/^(\d+)\)/)[1]; const m = bl.match(/\n\s+([A-E])\) Giusta/); return { i, applicazione_verificata: true, risposta: m ? m[1] : 'A', ambigua: false, errori_contenuto: '', errori_italiano: '' }; }) };
    } else {
      const nm = (us.match(/Scrivi (\d+) domande a risposta multipla/) || [])[1], nf = (us.match(/(\d+) completamenti/) || [])[1];
      const mcq = i => ({ lv: ['Sbarramento','Applicativo','Trabocchetto','Problema'][i % 4], q: 'Domanda ' + i + ' su ' + cita(i).slice(0, 40) + ' w' + i + 'a w' + i + 'b: quale affermazione è corretta?',
        o: ['Giusta ' + i, 'Sbagliata A' + i + ' più lunga', 'Sbagliata B' + i + ' più lunga', 'Sbagliata C' + i + ' più lunga', 'Sbagliata D' + i + ' più lunga'],
        e: ['Cosa chiede: x', 'Il concetto: y', 'Passaggio 1: z', 'In sintesi: w'], ew: ['a','b','c','d'], r: 'Fisiologia', cit: [{ t: cita(i), f: 'Fisiologia umana' }] });
      const fill = i => ({ q: 'Completamento ' + i + ' w' + i + 'a w' + i + 'b w' + i + 'c: il valore si chiama ……', a: ['omeostasi'], show: 'omeostasi', e: ['Cosa chiede: a', 'Il concetto: b', 'In sintesi: c'], ew: ['x'], r: 'Fisiologia', cit: [{ t: cita(i + 3), f: 'Fisiologia umana' }] });
      window._gen = (window._gen || []);
      out = { domande: nm ? Array.from({ length: +nm }, () => mcq(k++)) : Array.from({ length: +(nf || 0) }, () => fill(k++)) };
    }
    return new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify(out) } }] }), { status: 200 });
  })(window.fetch);
}'''

def norm(s): return re.sub(r'\s+', ' ', re.sub(r"[^a-z0-9àèéìòù' ]", ' ', s.lower())).strip()
with sync_playwright() as p:
    import tempfile
    ctx = p.chromium.launch_persistent_context(tempfile.mkdtemp(), args=['--host-resolver-rules=MAP studente.test 127.0.0.1', '--unsafely-treat-insecure-origin-as-secure=' + ORIGINE],
        viewport={'width': 390, 'height': 844}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', has_touch=True)
    b = ctx
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errore(corrente.nome if corrente else '-', 'errore JS', str(e)))
    pg.on('console', lambda m: m.type == 'error' and not re.search(r'favicon|ERR_|net::', m.text) and errore(corrente.nome if corrente else '-', 'console.error', m.text))
    def passo_sicuro(f, nome):
        try: f()
        except Exception as e:
            errore(nome, 'passo interrotto', (str(e).split('\n')[0] + ' | ' + traceback.format_exc().splitlines()[-3])[:400]); foto(pg, 'errore-' + re.sub(r'\W+', '-', nome))
            try: pg.keyboard.press('Escape')
            except Exception: pass

    # ---------------- 0. primo avvio ----------------
    inizia('0. Primo avvio (app vuota)')
    pg.goto(ORIGINE + '/index.html'); pg.wait_for_selector('.tabbar', timeout=30000); pg.wait_for_timeout(800)
    ruolo = pg.evaluate("Dominio.ruolo()"); print('contesto sicuro:', pg.evaluate('isSecureContext && !!crypto.subtle'))
    print('ruolo:', ruolo)
    if ruolo != 'ospite': errore('0', 'la simulazione non è partita come studente nuovo', ruolo)
    corrente.extra += T_LEGGI * 10
    foto(pg, '00-avvio')
    def onboarding():
        if pg.locator('dialog, .foglio').filter(has_text=re.compile('Benvenut|profilo|Come studi', re.I)).count():
            attrito('0', 'al primo avvio parte un questionario di benvenuto (3 domande) prima di poter fare altro')
            testo = pg.locator('dialog, .foglio').first.inner_text(); print('   onboarding:', testo[:200].replace('\n', ' | '))
            for _ in range(6):
                campo = pg.locator('input[aria-label="Prima materia"]')
                if campo.count() and campo.is_visible(): scrivi(campo, 'Fisiologia')
                btn = pg.locator('dialog button, .foglio button').filter(has_text=re.compile('Avanti|Continua|Inizia|Fatto|Salva|Crea', re.I))
                if not btn.count(): break
                tocca(btn.last); pg.wait_for_timeout(400)
                if not pg.locator('dialog, .foglio').filter(has_text=re.compile('Benvenut|profilo|Come studi|materia', re.I)).count(): break
    passo_sicuro(onboarding, '0')
    guida = pg.locator('.inizia-3').inner_text() if pg.locator('.inizia-3').count() else ''
    print('   guida 3 passi:', guida.replace('\n', ' | ')[:300])
    if 'corso' in guida.lower() and 'biblioteca' not in guida.lower():
        attrito('0', 'la guida «Inizia in 3 passi» propone come passo 1 «Crea un corso» e non parla della Biblioteca né del libro')
    foto(pg, '01-dopo-onboarding')

    # ---------------- 1. libro nella Biblioteca ----------------
    def biblioteca():
        inizia('1. Aggiungo il libro alla Biblioteca')
        tocca(pg.locator('.tabbar button, .tabbar a').filter(has_text='Biblioteca'))
        pg.wait_for_selector('.pagina.bib, .bib-barra', timeout=15000); corrente.extra += T_LEGGI * 6
        tocca(pg.get_by_role('button', name=re.compile('Aggiungi$')))
        pg.wait_for_selector('.foglio', timeout=5000)
        stato = pg.locator('.foglio').inner_text()
        if 'Prima aggiungi una materia' in stato:
            errore('1', 'vicolo cieco: per aggiungere un PDF serve una materia e il foglio rimanda a Studio', stato.replace('\n', ' | ')[:200]); return
        nuova = pg.locator('.foglio .campo-materia-nuova')
        if nuova.count() and nuova.is_visible():
            corrente.mentali += 1; scrivi(nuova, 'Fisiologia'); foto(pg, '10-materia-nel-foglio')
        with pg.expect_file_chooser() as fc:
            tocca(pg.get_by_role('button', name=re.compile('Dal dispositivo')))
        fc.value.set_files(PDF); corrente.extra += T_FILE
        t0 = time.time()
        pg.wait_for_function("() => /aggiunt/i.test(document.querySelector('.foglio') ? document.querySelector('.foglio').innerText : '')", timeout=120000)
        print('   lettura del PDF: %.1f s' % (time.time() - t0)); foto(pg, '12-pdf-aggiunto')
        tocca(pg.locator('.foglio-testa button', has_text='Fatto')); pg.wait_for_timeout(300)
    passo_sicuro(biblioteca, '1')

    # ---------------- 2. indice ----------------
    indice = []
    def estrai():
        nonlocal_indice = None
        inizia('2. Estraggo l’indice')
        tocca(pg.locator('.bib-apri').first); pg.wait_for_selector('.bib-dettaglio')
        tocca(pg.locator('.bib-dettaglio .segmenti button', has_text='Indice'))
        t0 = time.time(); tocca(pg.get_by_role('button', name='Estrai indice'))
        pg.wait_for_selector('.bib-indice li', timeout=180000); corrente.extra += T_LEGGI * 15
        print('   estrazione indice: %.1f s' % (time.time() - t0)); foto(pg, '20-indice')
        l = pg.evaluate("Stato.tutti('libro').find(x => !x.deleted)")
        indice[:] = l.get('indice') or []
        vere = [v for v in VER['voci'] if v['num'] and v['livello'] == 2]
        trov = {norm(re.sub(r'^\s*[\d.]+\s*', '', x['capitolo'])): x for x in indice}
        mancano = [v['num'] + ' ' + v['titolo'] for v in vere if norm(v['titolo']) not in trov]
        pag_errate = [v['num'] + ' ' + v['titolo'] + ' (vera ' + str(v['stampata']) + ', letta ' + str(trov[norm(v['titolo'])]['pagina']) + ')' for v in vere if norm(v['titolo']) in trov and str(trov[norm(v['titolo'])]['pagina']) != str(v['stampata'])]
        estranee = [x['capitolo'] for x in indice if norm(re.sub(r'^\s*[\d.]+\s*', '', x['capitolo'])) not in {norm(v['titolo']) for v in VER['voci']}]
        print('   indice: %d voci lette, %d vere (argomenti); mancano %d, pagine errate %d, voci estranee %d' % (len(indice), len(vere), len(mancano), len(pag_errate), len(estranee)))
        if mancano: errore('2', 'argomenti dell’indice non letti', '; '.join(mancano[:8]))
        if pag_errate: errore('2', 'pagine dell’indice lette male', '; '.join(pag_errate[:8]))
        if estranee: errore('2', 'voci estranee nell’indice', '; '.join(estranee[:8]))
        m = l.get('mappa')
        if not m: errore('2', 'mappa delle pagine non creata all’estrazione')
        else:
            t = m['tratti'][0]; sc = t['pdfDa'] - int(t['stampDa'])
            print('   mappa:', m['fonte'], m['tratti'][:3])
            if sc != VER['scarto']: errore('2', 'scarto della mappa sbagliato', 'letto %d, vero %d' % (sc, VER['scarto']))
        testo = pg.locator('.bib-dettaglio').inner_text()
        if '⚠' in testo: attrito('2', 'la scheda Indice mostra avvisi: ' + ' | '.join(r for r in testo.split('\n') if '⚠' in r)[:200])
    passo_sicuro(estrai, '2')

    # ---------------- 3. piano dal libro con programma ----------------
    piano = {}
    def crea_piano():
        inizia('3. Creo il piano dal libro con il programma')
        tocca(pg.locator('.tabbar button, .tabbar a').filter(has_text='Studio')); pg.wait_for_timeout(500); corrente.extra += T_LEGGI * 6
        foto(pg, '30-studio')
        b_ = pg.get_by_role('button', name='＋ Crea piano')
        if not b_.count(): errore('3', 'in Studio non c’è «＋ Crea piano»'); return
        tocca(b_.first); pg.wait_for_selector('dialog'); corrente.extra += T_LEGGI * 4
        tocca(pg.locator('dialog button', has_text='Parto dall’indice del libro'))
        pg.wait_for_selector('.pai-base'); corrente.extra += T_LEGGI * 8; foto(pg, '31-crea-piano')
        vis = pg.evaluate("[...document.querySelectorAll('.pai-base .riga, .pai-base > textarea, .pai-base > div')].length")
        libro = pg.locator('select[aria-label="Libro della Biblioteca del piano"]')
        if not libro.count(): errore('3', 'il libro della Biblioteca non è proposto nel piano')
        elif 'Fisiologia' not in libro.evaluate("s => s.selectedOptions[0].textContent"): errore('3', 'il libro non è preselezionato')
        mat = pg.evaluate("(() => { const s = document.querySelector('.pai-base select:not([aria-label])') || document.querySelector('.campo-materia select'); return s ? s.selectedOptions[0].textContent : (document.querySelector('.campo-materia-nuova') || {}).value; })()")
        print('   materia proposta:', mat)
        if not mat or 'Fisiolog' not in str(mat): attrito('3', 'materia proposta: %s (lo studente deve correggerla)' % mat)
        scrivi(pg.get_by_label('Programma d’esame o syllabus'), PROGRAMMA, incolla=True)
        data = pg.locator('.pai-base input[type=date]'); scrivi(data, pg.evaluate("ymd(piuGiorni(new Date(), 60))")); corrente.tocchi += 2
        foto(pg, '32-piano-compilato')
        n0 = pg.evaluate("Studio.pkPiani().length"); t0 = time.time()
        tocca(pg.locator('.foglio-testa button', has_text='Crea'))
        try: pg.wait_for_function("(n) => Studio.pkPiani().length > n", arg=n0, timeout=180000)
        except Exception:
            esito = pg.locator('.foglio').inner_text() if pg.locator('.foglio').count() else ''
            errore('3', 'il piano non è stato creato', esito.replace('\n', ' | ')[-400:]); foto(pg, '33-piano-non-creato'); return
        print('   calcolo del piano: %.1f s' % (time.time() - t0)); pg.wait_for_timeout(800); foto(pg, '33-piano-creato')
        r = pg.evaluate("""() => { const p = Studio.pkPiani().filter(x => x.origine === 'ai_neuro').pop();
          return { id: p.id, titolo: p.titolo, unita: (p.unita || []).map(u => ({ t: u.titolo, pg: u.pagine, f: u.fileId, uid: u.uid })), giorni: p.giorni.length,
            voci: p.giorni.reduce((s, g) => s + g.voci.length, 0), avvisi: [].concat(p.avvisiCopertura || [], p.avvisi || []).slice(0, 6) }; }""")
        piano.update(r)
        print('   piano «%s»: %d unità, %d giorni, %d voci' % (r['titolo'], len(r['unita']), r['giorni'], r['voci']))
        vere = {norm(v['titolo']): v for v in VER['voci'] if v['num'] and v['livello'] == 2}
        dentro = set(VER['in_programma'])
        titoli_casuali = [u['t'] for u in r['unita'] if norm(u['t']) not in vere]
        pagine_sbagliate, fuori, mancanti = [], [], []
        for u in r['unita']:
            v = vere.get(norm(u['t']))
            if not v: continue
            if v['num'] not in dentro: fuori.append(v['num'] + ' ' + v['titolo'])
            atteso = v['stampata'] + VER['scarto']
            if not u['pg'] or u['pg'][0] != atteso: pagine_sbagliate.append('%s %s: PDF %s, atteso da %d' % (v['num'], v['titolo'], u['pg'], atteso))
        presi = {norm(u['t']) for u in r['unita']}
        mancanti = [n + ' ' + vere_t for n, vere_t in ((v['num'], v['titolo']) for v in vere.values()) if n in dentro and norm(vere_t) not in presi]
        if titoli_casuali: errore('3', 'unità con titoli che non sono nell’indice', '; '.join(titoli_casuali[:8]))
        if pagine_sbagliate: errore('3', 'unità con pagine PDF sbagliate', '; '.join(pagine_sbagliate[:6]))
        if fuori: errore('3', 'unità FUORI programma incluse nel piano', '%d: ' % len(fuori) + '; '.join(fuori[:8]))
        if mancanti: errore('3', 'argomenti del programma mancanti nel piano', '%d: ' % len(mancanti) + '; '.join(mancanti[:8]))
        if r['avvisi']: print('   avvisi del piano:', r['avvisi'])
    passo_sicuro(crea_piano, '3')

    # ---------------- 4. quiz su un'unità del piano ----------------
    def quiz_piano():
        inizia('4. Quiz sulla prima unità del piano (AI)')
        pg.evaluate(MOCK)
        pg.wait_for_timeout(600); corrente.extra += T_LEGGI * 10
        if not pg.locator('button[aria-label^="Quiz su "]').count():
            errore('4', 'dopo «Crea» il piano non è in vista: Studio resta su un’altra scheda'); pg.evaluate("(id) => { UI.studioVista = 'piano'; UI.studioPiano = id; vai('studio'); }", piano.get('id')); corrente.tocchi += 2; pg.wait_for_timeout(600)
        foto(pg, '40-piano-aperto')
        q = pg.locator('button[aria-label^="Quiz su "]')
        if not q.count(): errore('4', 'nel piano aperto non c’è il pulsante «Quiz» sulle voci'); return
        eti = q.first.get_attribute('aria-label'); print('   prima voce:', eti)
        tocca(q.first); pg.wait_for_selector('.qp .voce-lista'); corrente.extra += T_LEGGI * 6; foto(pg, '41-quiz-modi')
        au = pg.locator('.qp .voce-lista', has_text='Automatica')
        sotto = au.evaluate('e => e.textContent') if au.count() else ''
        print('   Automatica:', sotto)
        tocca(au)
        try: pg.get_by_role('button', name='Genera il quiz', exact=True).wait_for(timeout=15000)
        except Exception: errore('4', '«Automatica» non arriva alla conferma', pg.locator('.foglio').inner_text()[:300]); return
        conf = pg.locator('.qp').inner_text(); print('   conferma:', conf.replace('\n', ' | ')[:200]); foto(pg, '42-conferma')
        t0 = time.time(); tocca(pg.get_by_role('button', name='Genera il quiz', exact=True))
        try: pg.wait_for_function("() => Stato.tutti('qcreato').some(r => r.domande && r.domande.length && !r.ripresa)", timeout=120000)
        except Exception as ex:
            print('   eccezione:', str(ex)[:300]); print('   stato foglio:', pg.locator('.qp').inner_text()[-300:] if pg.locator('.qp').count() else '-')
            print('   diagnosi:', pg.evaluate('''async () => { const u = Studio.pkPiani().filter(x => x.origine === 'ai_neuro').pop().unita[0]; const t0 = Date.now();
              const r = await Promise.race([Biblioteca.file(u.fileId).then(f => 'file ok ' + f.blob.size + ' in ' + (Date.now() - t0) + ' ms', e => 'file errore ' + e.message), new Promise(r => setTimeout(() => r('file: nessuna risposta in 8 s'), 8000))]);
              return { u: { f: u.fileId, pg: u.pagine }, r, ai: (window._chiamateAI || []).length, pdfjs: typeof pdfjsLib }; }'''))
            errore('4', 'il quiz non è stato generato', ' | '.join(pg.locator('.audio-pillola, #avvisi .avviso').all_text_contents())[:400]); foto(pg, '43-quiz-non-generato'); return
        r = pg.evaluate("(() => { const q = Stato.tutti('qcreato').find(r => r.domande && r.domande.length); const per = {}; _chiamateAI.forEach(c => { const k = c.sys.slice(0, 40); per[k] = (per[k] || 0) + 1; }); return { n: q.domande.length, titolo: q.titolo, scartate: q.scartate, rivedere: (q.daRivedere || []).length, motivi: (q.daRivedere || []).map(x => x.motivo).slice(0, 4), chiamate: _chiamateAI.length, per, caratteriInviati: _chiamateAI.reduce((s, c) => s + c.n, 0) }; })()")
        print('   quiz generato in %.1f s: %s' % (time.time() - t0, r))
        print('   controlli locali sulle domande simulate:', pg.evaluate('''() => { const g = _chiamateAI.find(c => /docente esperto/.test(c.sys)); const testo = g.us;
          const d1 = { t: 'mcq', lv: 'Sbarramento', q: 'Domanda 0 su prova w0a w0b: quale affermazione è corretta?', o: ['Giusta 0','Sbagliata A0 più lunga','Sbagliata B0 più lunga','Sbagliata C0 più lunga','Sbagliata D0 più lunga'], e: ['Cosa chiede: x','Il concetto: y','Passaggio 1: z','In sintesi: w'], ew: ['a','b','c','d'], r: 'Fisiologia', cit: [{ t: (testo.match(/[A-Z][^.\\n]{50,220}\\./g) || ['-'])[3], f: 'Fisiologia umana' }] };
          return { esempio_citazione: d1.cit[0].t.slice(0, 90), problemi: CreaQuiz.controlla(d1, testo, []) }; }'''))
        pg.wait_for_timeout(1500); foto(pg, '43-quiz-generato')
        if r['scartate'] or r['rivedere']: attrito('4', 'domande scartate/da rivedere: %s/%s (AI simulata: frasi citate dal testo delle pagine)' % (r['scartate'], r['rivedere']))
    passo_sicuro(quiz_piano, '4')

    # ---------------- 5. svolgo il quiz ----------------
    def svolgi():
        inizia('5. Svolgo 5 domande')
        pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove()); CreaQuiz.elenco()"); pg.wait_for_timeout(500); corrente.tocchi += 2
        v = pg.locator('.voce-lista').filter(has_text=re.compile('domande', re.I)).first
        tocca(v); pg.wait_for_timeout(600)
        inizia_btn = pg.get_by_role('button', name=re.compile('^Inizia'))
        if inizia_btn.count(): tocca(inizia_btn.first)
        pg.wait_for_selector('.qz-occhiello', timeout=15000); foto(pg, '50-quiz')
        for i in range(5):
            corrente.extra += T_LEGGI * 6
            if pg.locator('.qz-cert [data-cert="2"]').count(): tocca(pg.locator('.qz-cert [data-cert="2"]'), False)
            if pg.locator('.qz-opz-b').count(): tocca(pg.locator('.qz-opz-b').first)
            elif pg.locator('#qz-ans').count(): scrivi(pg.locator('#qz-ans'), 'omeostasi'); tocca(pg.locator('[data-az="verifica"], [data-az="avanti"]').first, False)
            pg.wait_for_timeout(300)
            if pg.locator('[data-az="avanti"]').count(): tocca(pg.locator('[data-az="avanti"]').first, False)
            pg.wait_for_timeout(300)
        foto(pg, '51-quiz-dopo5')
    passo_sicuro(svolgi, '5')

    # ---------------- 6. quiz dall'indice su un altro argomento ----------------
    def quiz_indice():
        inizia('6. Quiz dall’indice su «Elettrocardiogramma»')
        pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove())")
        tocca(pg.locator('.tabbar button, .tabbar a').filter(has_text='Biblioteca')); pg.wait_for_timeout(500)
        if not pg.locator('.bib-dettaglio').count(): tocca(pg.locator('.bib-apri').first)
        quiz_btn = pg.locator('.bib-dettaglio button').filter(has_text=re.compile('Quiz', re.I))
        if not quiz_btn.count():
            attrito('6', 'dalla scheda del libro non c’è un pulsante «Quiz»: si passa da «＋ Crea» → Quiz')
            pg.evaluate("apriCrea('quiz')"); corrente.tocchi += 2; pg.wait_for_timeout(800); foto(pg, '60-crea-quiz')
            tocca(pg.locator('.voce-lista', has_text='Fisiologia umana').first)
        else: tocca(quiz_btn.first)
        pg.wait_for_selector('.qp .voce-lista'); tocca(pg.locator('.qp .voce-lista', has_text='Dall’indice del libro'))
        scrivi(pg.get_by_label('Cerca nell’indice del libro'), 'elettrocardio')
        tocca(pg.locator('.qp-indice .voce-lista').first)
        try: pg.get_by_role('button', name='Genera il quiz', exact=True).wait_for(timeout=20000)
        except Exception: errore('6', 'il capitolo dell’indice non arriva alla conferma', pg.locator('.qp').inner_text()[:300]); foto(pg, '60-errore'); return
        conf = pg.locator('.qp').inner_text(); print('   conferma:', conf.replace('\n', ' | ')[:160])
        v = next(v for v in VER['voci'] if v['titolo'] == 'Elettrocardiogramma'); nxt = VER['voci'][VER['voci'].index(v) + 1]
        atteso = '%d–%d' % (v['stampata'] + VER['scarto'], nxt['stampata'] - 1 + VER['scarto'])
        if atteso not in conf: errore('6', 'pagine del capitolo sbagliate nella conferma', 'attese pp. %s; lette: %s' % (atteso, conf.replace('\n', ' | ')[:160]))
        foto(pg, '61-conferma-ecg')
    passo_sicuro(quiz_indice, '6')
    if corrente: chiudi()
    # controlli trasversali: niente scorrimento orizzontale nelle viste principali a 390 px
    for s in ['oggi', 'studio', 'biblioteca']:
        pg.evaluate("(s) => { document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove()); vai(s); }", s); pg.wait_for_timeout(400)
        if pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"): errore('trasversale', 'scorrimento orizzontale a 390 px', s)
    b.close()
srv.shutdown()
tot = {'macchina_s': round(sum(x['macchina_s'] for x in passi), 1), 'tocchi': sum(x['tocchi'] for x in passi), 'caratteri': sum(x['caratteri'] for x in passi), 'umano_s': round(sum(x['umano_s'] for x in passi), 1)}
json.dump({'passi': passi, 'totale': tot, 'errori': errori, 'attriti': attriti}, open(os.path.join(OUT, 'risultati.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\nPASSI'); [print('  %-48s macchina %6.1f s · tocchi %3d · car %4d · umano ~%5.1f s' % (x['passo'], x['macchina_s'], x['tocchi'], x['caratteri'], x['umano_s'])) for x in passi]
print('TOTALE', tot); print('ERRORI', len(errori)); print('ATTRITI', len(attriti))
