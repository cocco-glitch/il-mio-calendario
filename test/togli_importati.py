"""«Elimina» sugli argomenti e sui corsi «importati» (22/12/2026, utente: «se provo a levare degli argomenti nella sezione progressi, come 3.3
biologia o 3.3 chimica, non me lo fa fare né per gli argomenti né per il corso»). Dati finti come i suoi: vecchie schede archiviate, quiz della coda
col numero 3.3, più un quiz innestato in un corso suo. Dalle schermate, 360 px, nuova Studio accesa e spenta. Nessun servizio vero.
- A Progressi → argomento → Modifica → Elimina: sparisce, con le sue domande dette nella conferma; «Annulla» rimette argomento E domande;
- B non resta in Progressi, ripassi, Oggi, piani, calendario, errori; i punteggi restano salvati; C la sync (la copia vecchia di un altro dispositivo) non lo riporta;
- D titolo e giorno si salvano davvero; niente «+ Aggiungi scheda», «Modifica scheda», «+ Aggiungi argomento», «Modifica corso» dove non si salverebbe;
- E «Elimina» sul corso importati toglie tutti i suoi argomenti; F un corso vero porta con sé i quiz innestati, che non ricompaiono in «Step N · importati»;
- G un argomento scritto dall'utente con domande importate: eliminato, non rinasce; gli altri argomenti restano. Uso: python3 test/togli_importati.py"""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete
srv, BASE = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
SEMINA = """() => { const o = oggi(), g = n => ymd(piuGiorni(o, n)), s = r => Stato.salva({ updatedAt: 0, ...r }, true);
  const inn = (k, cod, nome, n, titolo, corso) => { const sk = cod + '-' + n + '.1-1';
    s({ id: 'inn-' + k, type: 'innesto', k, cod, nome, ud: '', titolo, min: 30, corso: corso || '', piano: '', data: g(1), ripassi: [{ giorni: 3, etichetta: '+3g' }], banche: [sk], file: 'coda:' + k, nuovo: true, aggiornato: g(-3),
      sub: { k, n, titolo, posizione: '', microstep: [{ n: n + '.1', schede: [{ id: sk, k: 1, n: 1, titolo, tipo: 'P', problemi: false, pagine: '1', quizFile: '' }] }] } });
    s({ id: 'bq-' + sk, type: 'bancaimc', sk, pk: 'inn-' + k, domande: [1, 2, 3].map(i => ({ id: 'q-drv-' + k + i, sk, lv: 'Applicativo', t: 'mcq', q: titolo + ' ' + i + '?', op: ['a', 'b'], ok: 0, sp: 'x' })) });
    s({ id: 'prog-' + sk, type: 'progresso', fatta: true, data: g(-5), punteggio: 50, deboli: [['Applicativo', 1, 6]] });
    s({ id: 'mem-sub-' + k, type: 'memoria', er: 'sub:' + k, d: 5, s: 3, n: 2, lapsi: 0, ultimo: g(-9), due: g(-1), log: [[g(-15), 3], [g(-9), 3]] });
    s({ id: 'sq-q-drv-' + k + '1', type: 'statq', sk, n: 2, ok: 0, ultima: g(-5), esito: false, neuro: { s: 2, d: 5, ultimo: g(-5), due: g(-1) } });
    s({ id: 'dom-' + k, type: 'domanda', schedaId: sk, titolo, q: titolo + ' 1?', giusta: 'a', volte: 2, giuste: 0, ultima: g(-5), esito: 'sbagliata' }); };
  inn('BNU3.3', 'BNU', 'Biologia', '3.3', 'Epigenetica della cromatina'); inn('BNU3.4', 'BNU', 'Biologia', '3.4', 'Motivi dei fattori'); inn('CNU3.3', 'CNU', 'Chimica', '3.3', 'Equilibri');
  const c = (id, titolo, m, nome, subs) => s({ id: 'pk-' + id, type: 'pacchetto', contenuto: { formato: 'pacchetto-studio', versione: 1, tipo: 'step', id, step: 1000, titolo, aggiornato: g(0), proprio: true, risorse: { libri: {}, quiz: {} },
    materie: [{ m, nome, libro: '', sottostep: subs.map(([n, t]) => ({ k: m + n, n, titolo: t, posizione: '', microstep: [{ n: n + '.1', schede: [{ id: m + '-' + n + '.1-1', k: 1, n: 1, titolo: t, tipo: 'P', problemi: false, pagine: '1', quizFile: '' }] }] })) }] } });
  c('corso-sto', 'Storia mia', 'STO', 'Storia', [['1.1', 'Il Risorgimento'], ['1.2', 'La Grande Guerra']]); inn('STO5.1', 'STO', 'Storia', '5.1', 'La Repubblica', 'corso-sto'); inn('STO1.2', 'STO', 'Storia', '1.2', 'La Grande Guerra', 'corso-sto');
  Stato.notifica(); }"""
DOVE = """k => { const t = Studio.trovaSotto(k), sk = k.replace(/^([A-Z]+)/, '$1-') + '.1-1', p = Studio.pkPiani().flatMap(p => p.giorni.flatMap(g => g.voci)), o = [];
  if (t) o.push('corso ' + t.pk.id); if (p.some(v => v.k === k)) o.push('piano'); if (p.some(v => v.k.startsWith('RIP-' + k + '-'))) o.push('ripasso pianificato');
  if (CodaRipasso.dovuti(undefined, true).some(e => e.k === k || (e.ids || []).includes('sq-q-drv-' + k + '1'))) o.push('coda'); if (Domande.aperte().some(d => d.schedaId === sk)) o.push('errori');
  if (tutteLeSchede().some(x => x.s.id === sk)) o.push('schede'); if (Stato.prendi('bq-' + sk)) o.push('domande'); return o; }"""
with sync_playwright() as p:
    b = p.chromium.launch(); guasti = []
    def pagina(nuova=True):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx, forza=True)
        pg = ctx.new_page(); pg.set_default_timeout(8000); pg.on('pageerror', lambda e: guasti.append(str(e)[:200])); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_function('() => Studio.pkStep().length >= 3')
        pg.evaluate("() => { const i = imp(); i.vecchieSchede = 'archiviate'; Stato.salva(i); }"); pg.evaluate(SEMINA)
        pg.evaluate("n => { const i = imp(); i.strutturaNuova = n; Stato.salva(i); vaiStudio('statistiche'); }", nuova); pg.wait_for_selector('.st-argomenti'); return ctx, pg
    dove = lambda pg, k: pg.evaluate(DOVE, k)
    def apri(pg, titolo):
        """da Progressi, come l'utente: apre gli argomenti della materia e tocca quello"""
        pg.evaluate("() => { UI.studioSub = null; vaiStudio('statistiche'); }"); pg.wait_for_selector('.st-argomenti'); pg.evaluate("() => document.querySelectorAll('.st-argomenti').forEach(d => d.open = true)")
        pg.locator('.st-argomenti .voce-lista', has_text=titolo).first.click(); pg.wait_for_selector('.sub-titolo')
    def conferma(pg, eti):
        t = pg.locator('dialog[open], .foglio-sfondo').last.inner_text(); pg.get_by_role('button', name=eti, exact=True).last.click(); return ' '.join(t.split())
    def elimina(pg, titolo):
        apri(pg, titolo); pg.get_by_role('button', name='Modifica', exact=True).click(); pg.get_by_role('button', name='Elimina', exact=True).first.click(); pg.wait_for_function("() => /Eliminare/.test(document.body.innerText)"); t = conferma(pg, 'Elimina'); pg.wait_for_timeout(550); return t   # il ritmo di una persona: un secondo tocco nello stesso punto entro 500 ms è un doppio tocco (A-8)
    prova = lambda pg, js, arg=None: pg.evaluate(js, arg)
    for nuova in (True, False):
        n = 'nuova Studio' if nuova else 'vecchia Studio'; ctx, pg = pagina(nuova); prima = dove(pg, 'BNU3.3')
        ok({'corso drv-ud-3', 'piano', 'ripasso pianificato', 'coda', 'errori', 'schede', 'domande'} <= set(prima), f'{n}: prima l’argomento è ovunque ({prima})')
        t = elimina(pg, 'Epigenetica della cromatina')
        try: pg.wait_for_function("() => !Stato.prendi('inn-BNU3.3')", timeout=3000)
        except Exception as e: print('      ', str(e)[:60])
        ok(dove(pg, 'BNU3.3') == [], f'A/B {n}: eliminato da Progressi, non resta in corsi, piani, ripassi, coda, errori ({dove(pg, "BNU3.3")})')
        ok('3 domande' in t and 'Punteggi' in t, f'A {n}: la conferma dice che cosa si perde («{t[:150]}»)')
        ok(bool(prova(pg, "() => Stato.prendi('prog-BNU-3.3.1-1') && Stato.prendi('mem-sub-BNU3.3')")), f'B {n}: punteggi e memoria restano salvati')
        ok(dove(pg, 'BNU3.4') != [] and dove(pg, 'CNU3.3') != [], f'A {n}: gli altri argomenti restano')
        a = pg.locator('#avvisi button', has_text='Annulla'); c = a.count() == 1; ok(c, f'A {n}: «Annulla» nell’avviso')
        if c:
            a.click(); pg.wait_for_function("() => !!Stato.prendi('inn-BNU3.3')"); ok(dove(pg, 'BNU3.3') == prima and prova(pg, "() => Stato.prendi('bq-BNU-3.3.1-1').domande.length") == 3, f'A {n}: «Annulla» rimette argomento e 3 domande')
        ok(pg.evaluate("document.documentElement.scrollWidth <= 360"), f'{n}: 360 px senza sporgenze'); ctx.close()
    ctx, pg = pagina()
    # C. la copia di un altro dispositivo, di prima
    copia = prova(pg, "() => JSON.stringify(Stato.esporta())"); elimina(pg, 'Epigenetica della cromatina')
    try: pg.wait_for_function("() => !Stato.prendi('inn-BNU3.3')", timeout=3000)
    except Exception: print('       non eliminato')
    prova(pg, "c => { Stato.unisci(JSON.parse(c)); }", copia); ok(dove(pg, 'BNU3.3') == [], 'C una sync con la copia di prima non lo riporta (%s)' % dove(pg, 'BNU3.3'))
    # D. comandi veri
    apri(pg, 'Motivi dei fattori'); ok(pg.get_by_role('button', name='+ Aggiungi scheda').count() == 0, 'D argomento importato: niente «+ Aggiungi scheda»')
    pg.get_by_role('button', name='Modifica', exact=True).click(); pg.locator('dialog input.titolo-grande, .foglio input.titolo-grande').last.fill('Motivi, titolo nuovo'); d = prova(pg, "() => ymd(piuGiorni(oggi(), 6))"); pg.locator('.foglio input[type=date]').last.fill(d); pg.get_by_role('button', name='Salva', exact=True).last.click()
    v = prova(pg, "() => { const t = Studio.trovaSotto('BNU3.4'); return [t.sub.titolo, Studio.pkPiani().flatMap(p => p.giorni.filter(g => g.voci.some(v => v.k === 'BNU3.4')).map(g => g.data))]; }"); ok(v == ['Motivi, titolo nuovo', [d]], 'D titolo e giorno si salvano (%s)' % v)
    prova(pg, "() => { const t = trovaScheda('BNU-3.4.1-1'); apriScheda(t.pk, t.m, t.micro, t.s); }"); pg.wait_for_selector('.scheda-quiz'); ok(pg.get_by_role('button', name='Modifica scheda').count() == 0, 'D scheda importata: niente «Modifica scheda»'); pg.keyboard.press('Escape')
    pg.evaluate("() => { UI.studioSub = null; vaiStudio('statistiche'); }"); pg.wait_for_selector('.st-argomenti'); pg.evaluate("() => document.querySelectorAll('.st-argomenti').forEach(d => d.open = true)")
    chi = pg.locator('.st-argomenti', has_text='Equilibri'); ok(chi.get_by_role('button', name='Modifica corso').count() == 0 and chi.get_by_role('button', name='+ Aggiungi argomento').count() == 0, 'D corso importati: niente «Modifica corso» né «+ Aggiungi argomento»')
    # E. il corso importati, dalla materia Chimica
    e = chi.get_by_role('button', name='Elimina «')
    c = e.count() == 1; ok(c, 'E il corso importati si elimina da Progressi')
    if os.environ.get('IMC_FOTO'): pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'togli_lista.png'), full_page=True)
    if c:
        e.click(); pg.wait_for_function("() => /Eliminare il corso/.test(document.body.innerText)")
        if os.environ.get('IMC_FOTO'): pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'togli_conferma.png'))
        t = conferma(pg, 'Elimina il corso'); pg.wait_for_function("() => !Stato.prendi('inn-CNU3.3')")
        ok(dove(pg, 'CNU3.3') == [] and dove(pg, 'BNU3.4') == [] and not prova(pg, "() => Studio.pkStep().some(p => p.id === 'drv-ud-3')"), 'E tolti tutti i suoi argomenti, il corso non c’è più'); ok('2 argomenti' in t and '6 domande' in t, 'E la conferma dice quanti («%s»)' % t[:170])
        testo = pg.locator('main').inner_text(); ok('Equilibri' not in testo and 'Chimica' not in testo, 'B Progressi non nomina più l’argomento né la sola materia che aveva')
    # G. argomento dell'utente con domande importate
    t = elimina(pg, 'La Grande Guerra'); pg.wait_for_function("() => !document.querySelector('.foglio')"); ok(dove(pg, 'STO1.2') == [] and '3 domande' in t, 'G argomento mio con domande importate: eliminato, non rinasce (%s)' % dove(pg, 'STO1.2'))
    ok(dove(pg, 'STO1.1') != [] and 'corso corso-sto' in dove(pg, 'STO5.1'), 'G gli altri argomenti del corso restano')
    # F. corso vero con un quiz innestato
    pg.evaluate("() => { UI.studioSub = null; vaiStudio('statistiche'); }"); pg.wait_for_selector('.st-argomenti'); pg.evaluate("() => document.querySelectorAll('.st-argomenti').forEach(d => d.open = true)")
    pg.get_by_role('button', name='Modifica corso').first.click(); pg.get_by_role('button', name='Elimina', exact=True).first.click(); pg.wait_for_function("() => /Eliminare il corso/.test(document.body.innerText)"); t = conferma(pg, 'Elimina il corso'); pg.wait_for_function("() => !Stato.prendi('pk-corso-sto')")
    ok(dove(pg, 'STO5.1') == [] and not prova(pg, "() => Studio.pkStep().some(p => p.id.startsWith('drv-ud-'))"), 'F corso eliminato: il quiz innestato non ricompare in «importati» (%s)' % dove(pg, 'STO5.1')); ok('1 argomento importato' in t, 'F la conferma lo dice («%s»)' % t[:170])
    pg.locator('#avvisi .avviso', has_text='Corso eliminato').get_by_role('button', name='Annulla').click(); pg.wait_for_function("() => !!Stato.prendi('pk-corso-sto')"); ok('corso corso-sto' in dove(pg, 'STO5.1') and dove(pg, 'STO1.1') != [], 'F «Annulla» rimette corso e quiz')
    ok(not guasti, '0 errori di pagina %s' % guasti[:2]); b.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d FALLITI' % len(err)); sys.exit(1 if err else 0)
