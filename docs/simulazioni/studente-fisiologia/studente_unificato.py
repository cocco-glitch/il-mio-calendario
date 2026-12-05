"""Simulazione (motore unico, 05/12): uno studente NUOVO (ospite, app vuota) con un manuale di 418 pagine e il programma d'esame.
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


# AI simulata, iniettata a ogni caricamento (sopravvive alla chiusura dell'app) solo quando localStorage._sim = '1'.
# Scrittore: 5 opzioni (corretta prima), passo-passo, ew, citazione copiata dalle pagine inviate.
# Revisore cieco: risponde giusto, tranne 1 domanda su 7 (sbaglio casuale) e TUTTE quelle su pagine «difficili» (_simDifficile).
MOCK = r'''(() => { if (window._simOn || localStorage.getItem('_sim') !== '1') return; window._simOn = true;
  localStorage.setItem('imc-groq-chiave', 'gsk_simulata');
  window._chiamateAI = [];
  const conta = k => localStorage.setItem(k, String(+(localStorage.getItem(k) || 0) + 1));
  window.fetch = (orig => async (u, o) => {
    if (typeof u !== 'string' || !/groq|openai|chat\/completions|mock/.test(u) || !o || !o.body) return orig(u, o);
    const b = JSON.parse(o.body), sys = b.messages[0].content, us = b.messages[b.messages.length - 1].content;
    _chiamateAI.push({ model: b.model, sys: sys.slice(0, 80), n: us.length, t: Date.now() }); conta('_simChiamate'); const tl = JSON.parse(localStorage.getItem('_simTempi') || '[]'); tl.push(Date.now()); localStorage.setItem('_simTempi', JSON.stringify(tl.slice(-400)));
    const rit = +(localStorage.getItem('_simRitardo') || 0); if (rit) await new Promise(r => setTimeout(r, rit));
    const diff = JSON.parse(localStorage.getItem('_simDifficile') || '[]'), difficile = diff.some(x => us.includes(x));
    const frasi = ((us.split('FONTI:')[1] || us).match(/[A-ZÈ][^.\n]{50,220}\./g) || []).filter(f => !/Scrivi|domand|JSON|risposta|revisore|FONTI|regole/i.test(f));
    const cita = i => frasi.length ? frasi[i % frasi.length] : 'nessuna frase';
    let out;
    if (sys.includes('revisore delle correzioni')) { conta('_simRevCorr'); const dati = JSON.parse(us.split('\n')[1]); out = { correzioni: dati.map(d => ({ i: d.i, problema: '' })) }; }
    else if (sys.includes('revisore')) { conta('_simRevisore');
      const blocchi = us.split('DOMANDE:')[1].split('FONTI:')[0].trim().split(/\n\n(?=\d+\))/);
      out = { esiti: blocchi.map(bl => { const i = +bl.match(/^(\d+)\)/)[1]; const m = bl.match(/\n\s+([A-E])\) Giusta/), g = m ? m[1] : (/\[completamento\]/.test(bl) ? 'omeostasi' : 'A');
        conta('_simRevisionate'); const sbaglia = difficile || (+localStorage.getItem('_simRevisionate')) % 7 === 0;
        return { i, applicazione_verificata: true, risposta: sbaglia ? (g === 'A' ? 'B' : 'A') : g, ambigua: false, errori_contenuto: '', errori_italiano: '' }; }) };
    } else { conta('_simScritture');
      let k = +(localStorage.getItem('_simK') || 0);
      const nm = (us.match(/Scrivi (\d+) domande a risposta multipla/) || [])[1], nf = (us.match(/(\d+) completamenti/) || [])[1];
      const mcq = i => ({ lv: ['Sbarramento','Applicativo','Trabocchetto','Problema'][i % 4], q: 'Quale affermazione su x' + i + 'a y' + i + 'b z' + i + 'c v' + i + 'd risulta corretta secondo il brano «' + cita(i).slice(0, 30) + '»?',
        o: ['Giusta ' + i, 'Sbagliata A' + i + ' più lunga', 'Sbagliata B' + i + ' più lunga', 'Sbagliata C' + i + ' più lunga', 'Sbagliata D' + i + ' più lunga'],
        e: ['Cosa chiede: x', 'Il concetto: y', 'Passaggio 1: z', 'In sintesi: w'], ew: ['a','b','c','d'], r: 'Fisiologia', cit: [{ t: cita(i), f: 'Fisiologia umana' }] });
      const fill = i => ({ q: 'Nel caso x' + i + 'a y' + i + 'b z' + i + 'c v' + i + 'd il valore regolato si chiama ……', a: ['omeostasi'], show: 'omeostasi', e: ['Cosa chiede: a', 'Il concetto: b', 'In sintesi: c'], ew: ['x'], r: 'Fisiologia', cit: [{ t: cita(i + 3), f: 'Fisiologia umana' }] });
      out = { domande: nm ? Array.from({ length: +nm }, () => mcq(k++)) : Array.from({ length: +(nf || 0) }, () => fill(k++)) };
      localStorage.setItem('_simK', String(k));
    }
    return new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify(out) } }] }), { status: 200 });
  })(window.fetch);
})()'''
def contatori(pg): return pg.evaluate("Object.fromEntries(['_simChiamate','_simScritture','_simRevisore','_simRevCorr','_simRevisionate'].map(k => [k.slice(4), +(localStorage.getItem(k) || 0)]))")

def norm(s): return re.sub(r'\s+', ' ', re.sub(r"[^a-z0-9àèéìòù' ]", ' ', s.lower())).strip()
with sync_playwright() as p:
    import tempfile
    ctx = p.chromium.launch_persistent_context(tempfile.mkdtemp(), args=['--host-resolver-rules=MAP studente.test 127.0.0.1', '--unsafely-treat-insecure-origin-as-secure=' + ORIGINE],
        viewport={'width': 390, 'height': 844}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', has_touch=True)
    b = ctx; ctx.add_init_script(MOCK)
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


    def mostra_piano():
        pg.evaluate("(id) => { document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove()); UI.studioVista = 'piano'; UI.studioPiano = id; vai('studio'); }", piano.get('id')); corrente.tocchi += 2; corrente.mentali += 1; pg.wait_for_timeout(600)
    risultati_extra = {}

    # ---------------- 4. Crea quiz sull'unità (motore unico: passa dalla coda) ----------------
    def quiz_piano():
        inizia('4. Crea quiz sulla prima unità del piano (20/20?)')
        pg.evaluate("localStorage.setItem('_sim', '1')"); pg.evaluate(MOCK)
        pg.wait_for_timeout(600); corrente.extra += T_LEGGI * 10
        if not pg.locator('button[aria-label^="Quiz su "]').count(): mostra_piano()
        foto(pg, '40-piano-aperto')
        q = pg.locator('button[aria-label^="Quiz su "]')
        if not q.count(): errore('4', 'nel piano aperto non c’è il pulsante «Quiz» sulle voci'); return
        print('   prima voce:', q.first.get_attribute('aria-label'))
        tocca(q.first); pg.wait_for_selector('.qp .voce-lista'); corrente.extra += T_LEGGI * 6
        tocca(pg.locator('.qp .voce-lista', has_text='Automatica'))
        try: pg.get_by_role('button', name='Genera il quiz', exact=True).wait_for(timeout=15000)
        except Exception: errore('4', '«Automatica» non arriva alla conferma', pg.locator('.foglio').inner_text()[:300]); return
        conf = pg.locator('.qp').inner_text(); print('   conferma:', conf.replace('\n', ' | ')[:240]); foto(pg, '42-conferma')
        campo_n = pg.locator('.qp input[type=number]'); atteso = int(campo_n.first.input_value()) if campo_n.count() else None
        c0 = contatori(pg); t0 = time.time(); tocca(pg.get_by_role('button', name='Genera il quiz', exact=True))
        try: pg.wait_for_function("() => Stato.tutti('qcreato').some(r => r.domande && r.domande.length && !r.ripresa)", timeout=240000)
        except Exception:
            errore('4', 'il quiz non è stato generato', ' | '.join(pg.locator('.audio-pillola, #avvisi .avviso').all_text_contents())[:400]); foto(pg, '43-quiz-non-generato'); return
        dt = time.time() - t0
        r = pg.evaluate("(() => { const q = Stato.tutti('qcreato').find(r => r.domande && r.domande.length && !r.ripresa); return { n: q.domande.length, cinque: q.domande.filter(d => d.t !== 'mcq' || (d.o || []).length === 5).length, passi: q.domande.filter(d => Array.isArray(d.e) && d.e.length >= 3).length, cit: q.domande.filter(d => (d.cit || []).length).length, scartate: q.scartate, rivedere: (q.daRivedere || []).length, motivi: (q.daRivedere || []).map(x => x.motivo).slice(0, 6), unici: new Set(q.domande.map(d => d.q)).size }; })()")
        c1 = contatori(pg); d = {k: c1[k] - c0[k] for k in c1}
        print('   quiz generato in %.1f s: %s · chiamate AI %s' % (dt, r, d))
        risultati_extra['crea_quiz'] = {'atteso': atteso, **r, 'secondi': round(dt, 1), 'chiamate': d}
        if atteso and r['n'] < atteso: errore('4', 'quiz incompleto', '%d/%d' % (r['n'], atteso))
        if r['unici'] < r['n']: errore('4', 'domande doppie', '%d uniche su %d' % (r['unici'], r['n']))
        if r['cinque'] < r['n']: errore('4', 'domande senza 5 opzioni', str(r['n'] - r['cinque']))
        if r['rivedere']: attrito('4', '%d domande da rivedere a mano nel quiz' % r['rivedere'])
        pg.wait_for_timeout(1200); foto(pg, '43-quiz-generato')
    if '4' not in os.environ.get('SIM_SALTA', ''): passo_sicuro(quiz_piano, '4')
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
    if '5' not in os.environ.get('SIM_SALTA', ''): passo_sicuro(svolgi, '5')

    # ---------------- 6. quiz dall'indice su un altro argomento ----------------
    def quiz_indice():
        inizia('6. Quiz dall’indice «Elettrocardiogramma» + chiudo l’app a metà')
        pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove())")
        tocca(pg.locator('.tabbar button, .tabbar a').filter(has_text='Biblioteca')); pg.wait_for_timeout(500)
        if not pg.locator('.bib-dettaglio').count(): tocca(pg.locator('.bib-apri').first)
        seg = pg.locator('.bib-dettaglio .segmenti button', has_text='Indice')
        if seg.count(): tocca(seg)
        pg.wait_for_timeout(300)
        voce = pg.locator('button.bib-quiz[aria-label*="Elettrocardiogramma"]')
        if not voce.count(): errore('6', 'nella scheda Indice non c’è «Quiz» su Elettrocardiogramma'); return
        voce.first.scroll_into_view_if_needed(); corrente.mentali += 1; corrente.extra += T_LEGGI * 8   # scorro l'indice fino alla voce
        tocca(voce.first)
        try: pg.get_by_role('button', name='Genera il quiz', exact=True).wait_for(timeout=20000)
        except Exception: errore('6', 'il capitolo dell’indice non arriva alla conferma', pg.locator('.qp').inner_text()[:300]); foto(pg, '60-errore'); return
        conf = pg.locator('.qp').inner_text(); print('   conferma:', conf.replace('\n', ' | ')[:160])
        v = next(v for v in VER['voci'] if v['titolo'] == 'Elettrocardiogramma'); nxt = VER['voci'][VER['voci'].index(v) + 1]
        atteso = '%d–%d' % (v['stampata'] + VER['scarto'], nxt['stampata'] - 1 + VER['scarto'])
        if atteso not in conf: errore('6', 'pagine del capitolo sbagliate nella conferma', 'attese pp. %s; lette: %s' % (atteso, conf.replace('\n', ' | ')[:160]))
        foto(pg, '61-conferma-ecg')
        # motore unico B2: genero, chiudo l'app a metà (ricarica) e controllo che riprenda da sola, senza tocchi e senza doppioni
        pg.evaluate("localStorage.setItem('_simRitardo', '700')")
        campo_n = pg.locator('.qp input[type=number]'); atteso = int(campo_n.first.input_value()) if campo_n.count() else None
        ids0 = pg.evaluate("Stato.tutti('qcreato').map(r => r.id)")
        t0 = time.time(); tocca(pg.get_by_role('button', name='Genera il quiz', exact=True))
        pg.wait_for_function("(ids) => Stato.tutti('qcreato').some(r => !ids.includes(r.id) && r.domande.length >= 3)", arg=ids0, timeout=120000)
        n_prima = pg.evaluate("(ids) => Stato.tutti('qcreato').find(r => !ids.includes(r.id)).domande.length", ids0)
        print('   chiudo l’app con %d/%s domande pronte (%.1f s)' % (n_prima, atteso, time.time() - t0))
        pg.reload(); pg.wait_for_selector('.tabbar', timeout=30000); corrente.tocchi += 1; corrente.mentali += 1   # riapro l'app
        t1 = time.time()
        try: pg.wait_for_function("(ids) => { const r = Stato.tutti('qcreato').find(r => !ids.includes(r.id)); return r && !r.ripresa && r.domande.length; }", arg=ids0, timeout=240000)
        except Exception: errore('6', 'dopo la riapertura la generazione non riprende da sola', pg.evaluate("(ids) => JSON.stringify(Stato.tutti('qcreato').filter(r => !ids.includes(r.id)).map(r => [r.domande.length, !!r.ripresa]))", ids0)); return
        r = pg.evaluate("(ids) => { const q = Stato.tutti('qcreato').find(r => !ids.includes(r.id)); return { n: q.domande.length, unici: new Set(q.domande.map(d => d.q)).size }; }", ids0)
        print('   ripresa automatica: %d/%s in %.1f s dopo la riapertura, %d uniche' % (r['n'], atteso, time.time() - t1, r['unici']))
        risultati_extra['ripresa'] = {'atteso': atteso, 'prima_della_chiusura': n_prima, **r, 'secondi_dopo_riapertura': round(time.time() - t1, 1), 'tocchi_dopo_riapertura': 0}
        if atteso and r['n'] < atteso: errore('6', 'quiz ripreso ma incompleto', '%d/%d' % (r['n'], atteso))
        if r['unici'] < r['n']: errore('6', 'doppioni dopo la ripresa', '%d/%d' % (r['unici'], r['n']))
        pg.evaluate("localStorage.setItem('_simRitardo', '0')")
    if '6' not in os.environ.get('SIM_SALTA', ''): passo_sicuro(quiz_indice, '6')

    # ---------------- 7. quiz di tutto il piano (coda dei piani, stesso cervello) ----------------
    lavori_piano = []
    def stato_coda():
        return pg.evaluate("""async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).filter(l => l.sorgente.tipo !== 'qcreato').map(l => ({ id: l.id, stato: l.stato,
          pronte: (l.risultati || []).length, tot: +l.specifica.quantita || 0, cervello: (l.risultati || []).filter(d => d.motore === 'cervello' && (d.opzioni || []).length === 5).length,
          coda: (l.revisioni || []).filter(r => r.domanda && r.domanda.motore === 'cervello' && !r.chiusa && r.stato !== 'chiusa').length, giri: l.rigenerazioni || 0, cp: (l.checkpoint || []).length, innesto: l.innestoId || '' }))""")
    def attendi_coda(limite=int(os.environ.get('SIM_LIMITE', '240'))):
        t0 = time.time(); ultimo = ''
        while time.time() - t0 < limite:
            s = stato_coda()
            if os.environ.get('SIM_DEBUG'):
                st = pg.evaluate("((document.querySelector('.foglio p[role=status]') || {}).textContent || '') + ' || ' + [...document.querySelectorAll('[data-coda-id] p.piccolo')].map(x => x.textContent).slice(0, 2).join(' / ')")
                if st != ultimo: print('   [%5.1f s] %s' % (time.time() - t0, st[:300])); ultimo = st
            if s and not any(x['stato'] in ('in_coda', 'in_esecuzione') for x in s) and not pg.evaluate("/in corso|Continuo|Rigenero|Leggo/.test((document.querySelector('.foglio p[role=status]') || {}).textContent || '')"): return s
            pg.wait_for_timeout(1000)
        return stato_coda()
    def quiz_tutto_piano():
        inizia('7. Quiz di tutte le prossime unità del piano (coda)'); pg.evaluate("localStorage.setItem('_sim', '1')"); pg.evaluate(MOCK)
        mostra_piano(); foto(pg, '70-piano')
        b_ = pg.locator('button[aria-label="Genera i quiz delle unità del piano"]')
        if not b_.count(): errore('7', 'nel piano non c’è «🧩 Quiz del piano»'); return
        tocca(b_); pg.get_by_role('button', name='Genera nella coda').wait_for(timeout=20000); corrente.extra += T_LEGGI * 14; pg.wait_for_timeout(800)
        sel = pg.evaluate("[...document.querySelectorAll('[data-unita-piano] input[type=checkbox]')].map(c => ({ v: c.value, on: c.checked, t: c.parentElement.textContent.trim() }))")
        prop = pg.locator('[data-piano-quantita]').inner_text(); print('   unità: %d, preselezionate %d · proposta: %s' % (len(sel), sum(x['on'] for x in sel), prop.replace('\n', ' | ')[:240]))
        foto(pg, '71-foglio-coda')
        if pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"): errore('7', 'scorrimento orizzontale nel foglio Genera quiz')
        # pagine «difficili»: la seconda unità preselezionata (il revisore sbaglia sempre lì) → la vista di revisione deve comparire
        on = [x for x in sel if x['on']]
        segni = []
        for u in on[1:4:2]:   # 2ª e 4ª unità preselezionate «difficili»: il revisore sbaglia sempre lì
            mm = re.search(r'pp?\.\s*(\d+)\s*[–-]\s*(\d+)', u['t']) or re.search(r'pp?\.\s*(\d+)', u['t'])
            if mm:
                da = int(mm.group(1)); a = int(mm.group(2)) if mm.lastindex > 1 else da
                segni += ['p. %d]]' % k for k in range(da, a + 1)]; print('   unità «difficile» (simulata):', u['t'][:80])
        pg.evaluate("(x) => localStorage.setItem('_simDifficile', JSON.stringify(x))", segni)
        c0 = contatori(pg); t0 = time.time(); tocca(pg.get_by_role('button', name='Genera nella coda'))
        s = attendi_coda(); dt = time.time() - t0; c1 = contatori(pg); d = {k: c1[k] - c0[k] for k in c1}
        lavori_piano[:] = s
        if os.environ.get('SIM_DEBUG'):
            print('   QUOTE:', json.dumps(pg.evaluate("(() => { const q = IA.snapshotQuote(); return { groq: q.provider.groq, altri: Object.keys(q.provider) }; })()"), ensure_ascii=False)[:2500])
            print('   ERRORE LAVORO:', pg.evaluate("async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l => l.ultimoErrore || '').filter(Boolean).slice(0, 3)"))
        print('   coda finita in %.1f s · chiamate AI %s' % (dt, d))
        tl = [x / 1000 for x in pg.evaluate("JSON.parse(localStorage.getItem('_simTempi') || '[]')") if x / 1000 >= t0]
        gaps = [round(b - a, 1) for a, b in zip(tl, tl[1:])]
        print('   prima chiamata dopo %.1f s; intervalli tra chiamate (s): %s' % ((tl[0] - t0) if tl else -1, gaps[:40]))
        risultati_extra['coda_piano_tempi'] = {'prima_chiamata_s': round((tl[0] - t0), 1) if tl else None, 'intervalli': gaps}
        for x in s: print('    ', x)
        foto(pg, '72-coda-finita')
        risultati_extra['coda_piano'] = {'unita': len(sel), 'preselezionate': len(on), 'lavori': len(s), 'pronte': sum(x['pronte'] for x in s), 'richieste': sum(x['tot'] for x in s),
            'cervello_5_opzioni': sum(x['cervello'] for x in s), 'in_coda': sum(x['coda'] for x in s), 'secondi': round(dt, 1), 'chiamate': d}
        if any(x['stato'] != 'completato' for x in s): attrito('7', 'lavori non completati: ' + ', '.join('%s %d/%d' % (x['stato'], x['pronte'], x['tot']) for x in s if x['stato'] != 'completato'))
    passo_sicuro(quiz_tutto_piano, '7')

    # ---------------- 8. vista di revisione unica: Rigenera tutte → Scrivila tu / Elimina ----------------
    def revisione():
        inizia('8. Rivedo le domande in coda (vista unica)')
        blocco = pg.locator('[data-coda-rivedere]')
        if not blocco.count(): print('   nessuna domanda in coda: niente da rivedere'); return
        corrente.extra += T_LEGGI * 6; foto(pg, '80-coda-rivedere'); print('   ', blocco.first.inner_text().split('\n')[0], '· blocchi:', blocco.count())
        giri = 0
        while giri < 4:
            tutte = pg.locator('[data-rigenera-unita] button')
            if tutte.count(): bott = tutte.first; print('   «%s»' % bott.inner_text())
            elif blocco.count() and blocco.first.get_by_role('button', name=re.compile(r'^Rigenera tutte')).count(): bott = blocco.first.get_by_role('button', name=re.compile(r'^Rigenera tutte'))
            else: break
            giri += 1; tocca(bott); pg.wait_for_timeout(800); attendi_coda(300); pg.wait_for_timeout(500)
            print('   dopo il giro %d:' % giri, ' / '.join(x.split('\n')[0] for x in blocco.all_inner_texts()) or 'coda vuota')
        foto(pg, '81-dopo-rigenera')
        scritte = elim = 0
        if blocco.count() and blocco.first.get_by_role('button', name=re.compile(r'^Elimina tutte')).count():
            tocca(blocco.first.locator('details.coda-scritte > summary')); pg.wait_for_timeout(300)
            tocca(blocco.first.get_by_role('button', name='Scrivila tu').first); pg.wait_for_timeout(600); corrente.extra += T_LEGGI * 12; corrente.car += 40   # correggo la domanda (stima 40 caratteri)
            foto(pg, '82-scrivila-tu'); tocca(pg.locator('.foglio, .visore').last.get_by_role('button', name='Salva', exact=False).first); pg.wait_for_timeout(800); scritte = 1
            while blocco.count() and blocco.first.get_by_role('button', name=re.compile(r'^Elimina tutte')).count() and elim < 5:
                tocca(blocco.first.get_by_role('button', name=re.compile(r'^Elimina tutte'))); pg.wait_for_timeout(400)
                tocca(pg.get_by_role('button', name='Elimina tutte', exact=True).last, False); pg.wait_for_timeout(800); elim += 1
            print('   1 scritta a mano, «Elimina tutte» toccato %d volte · blocchi rimasti: %d' % (elim, blocco.count()))
        risultati_extra['revisione'] = {'giri_rigenera': giri, 'scritte_a_mano': scritte, 'elimina_tutte': elim, 'blocchi_rimasti': blocco.count()}
        foto(pg, '83-dopo-revisione')
    passo_sicuro(revisione, '8')

    # ---------------- 9. i quiz delle unità sono già nel piano (innesto automatico) ----------------
    def innesto():
        inizia('9. Ritrovo i quiz delle unità nel piano')
        manuali = pg.get_by_role('button', name='Innestalo nel piano').count()
        if manuali: attrito('9', '«Innestalo nel piano» ancora presente su %d lavori del piano' % manuali)
        r = pg.evaluate("""async (pid) => { const l = (await CodaQuiz.lista(CodaQuiz.accountAttuale())).filter(x => x.sorgente.tipo !== 'qcreato');
          const q = Stato.tutti('qcreato').filter(x => x.pianoId === pid && x.uid);
          return { lavori: l.length, completati: l.filter(x => x.stato === 'completato').length, conPronte: l.filter(x => x.stato === 'completato' && (x.risultati || []).length).length,
            innestati: l.filter(x => x.innestoId).length, quiz: q.length, domande: q.reduce((t, x) => t + x.domande.length, 0), pronte: l.reduce((t, x) => t + (x.risultati || []).length, 0) }; }""", piano.get('id'))
        print('   innesto automatico:', r)
        if r['quiz'] < r['conPronte']: errore('9', 'unità completate senza quiz nel piano', '%d/%d' % (r['quiz'], r['conPronte']))
        if r['domande'] != r['pronte']: errore('9', 'domande nel piano diverse dalle pronte', '%d/%d' % (r['domande'], r['pronte']))
        # lo studente apre la 3ª unità dal piano: il quiz già pronto deve comparire (0 generazioni)
        mostra_piano()
        voce = pg.locator('button[aria-label^="Quiz su Membrane e trasporto"]')
        if voce.count():
            tocca(voce.first); pg.wait_for_selector('.qp .voce-lista'); pg.wait_for_timeout(400); corrente.extra += T_LEGGI * 6
            testo = pg.locator('.qp').inner_text(); print('   foglio Quiz della voce:', testo.replace('\n', ' | ')[:220]); foto(pg, '90-quiz-unita-pronto')
            if not re.search(r'1[45] domande|Membrane e trasporto.*\d+', testo): attrito('9', 'nel foglio Quiz della voce il quiz della coda non si vede')
        risultati_extra['innesto'] = {**r, 'tocchi_innesto': 0}
    passo_sicuro(innesto, '9')
    if corrente: chiudi()
    for s in ['oggi', 'studio', 'biblioteca']:
        pg.evaluate("(s) => { document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove()); vai(s); }", s); pg.wait_for_timeout(400)
        if pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"): errore('trasversale', 'scorrimento orizzontale a 390 px', s)
    b.close()
srv.shutdown()
tot = {'macchina_s': round(sum(x['macchina_s'] for x in passi), 1), 'tocchi': sum(x['tocchi'] for x in passi), 'caratteri': sum(x['caratteri'] for x in passi), 'umano_s': round(sum(x['umano_s'] for x in passi), 1)}
json.dump({'passi': passi, 'totale': tot, 'extra': risultati_extra, 'errori': errori, 'attriti': attriti}, open(os.path.join(OUT, 'risultati.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\nPASSI'); [print('  %-55s macchina %6.1f s · tocchi %3d · car %4d · umano ~%5.1f s' % (x['passo'], x['macchina_s'], x['tocchi'], x['caratteri'], x['umano_s'])) for x in passi]
print('TOTALE', tot); print('EXTRA', json.dumps(risultati_extra, ensure_ascii=False)); print('ERRORI', len(errori)); print('ATTRITI', len(attriti))
