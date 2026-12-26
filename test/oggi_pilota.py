"""19/12 (Fase 1 della critica, punto 1, scelte dell'utente): Oggi a 3 elementi fissi, disegnati una volta sola da vistaOggi.
Riepilogo (tessere esame / ripassi / step + righello), «Adesso» (l'unico pulsante pieno; dentro quiz da riprendere, mattino e
fine giornata) e Agenda di oggi (impegni e promemoria in un solo elenco per ora, col campo «Chiedi o aggiungi»). Tolti i riquadri
piegati del pilota, la loro personalizzazione in Aspetto e il secondo campo dei promemoria. Restano da D4: ritorno con il tasto
Indietro, righello sotto le tessere (l'interruttore «Nuovo aspetto» è tolto del tutto il 19/12 sera).
Cricchetti della misura a 360×780 (profilo: piano con 3 voci, esame, 1 impegno oggi e 1 domani, 3 promemoria di cui 1 scaduto):
prima 8 blocchi, 26 controlli, 899 px con 3 voci; ora 4 blocchi, ≤ 16 controlli, ≤ 880 px con 4 voci e la riga di domani.
19/12 sera (Oggi senza scorrere, scelte dell'utente): ≤ 719 px = l'area che scorre a 360×780 (61 px di testata, la barra copre 66 px
già compresi nel margine sotto la pagina). Prima 821 la mattina e 867 la sera; tolta la riga «Niente in scadenza…», il rito della
giornata e «Domani» nelle righe dei titoli, righe dell'agenda a 4 px, margine sotto le pagine 78 px, elenco dell'agenda al più 4 righe (da 5 voci: 3 + «Altri N»)."""
import datetime, os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('ok  ' if c else 'KO  ') + m)
    if not c: err.append(m)
SEED = """() => {
  const g = ymd(oggi()), ieri = ymd(piuGiorni(oggi(), -1)), dom = ymd(piuGiorni(oggi(), 1));
  const voci = [{k:'B3.3', t:'Membrane', ora:'09:00', min:48}, {k:'C2.1', t:'Legame chimico', ora:'10:00', min:48}, {k:'F1.2', t:'Cinematica', ora:'15:00', min:48}];
  Studio.importa({formato:'pacchetto-studio', tipo:'piano', id:'o3-piano', titolo:'Piano O3', aggiornato:g, giorniTeoria:1, giorni:[{data:g, voci}]});
  Stato.salva({id:'esame-o3', type:'esame', updatedAt:0, nome:'Primo semestre filtro', data:ymd(piuGiorni(oggi(), 23))});
  Stato.salva({id:'ev-o3', type:'evento', updatedAt:0, titolo:'Lezione di anatomia', inizio:g+'T14:00', fine:g+'T16:00'});
  Stato.salva({id:'ev-o3d', type:'evento', updatedAt:0, titolo:'Laboratorio', inizio:dom+'T09:00', fine:dom+'T11:00'});
  Stato.salva({id:'t-o3a', type:'task', updatedAt:0, titolo:'Stampare dispense', priorita:0, fatto:false, scadenza:g});
  Stato.salva({id:'t-o3b', type:'task', updatedAt:0, titolo:'Pagare tassa', priorita:1, fatto:false, scadenza:g+'T12:00'});
  Stato.salva({id:'t-o3c', type:'task', updatedAt:0, titolo:'Mail al tutor', priorita:0, fatto:false, scadenza:ieri});
  document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove()); vai('oggi'); }"""
MISURA = """() => { const pag = document.querySelector('main > .pagina'), vis = el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const blocchi = [...pag.children].filter(vis), tab = document.querySelector('.tabbar');
  const ctrl = [...pag.querySelectorAll('button, a[href], input, textarea, select, summary')].filter(vis).length;
  return { blocchi: blocchi.map(b => b.className), ctrl, alto: pag.scrollHeight, sw: document.documentElement.scrollWidth,
    pieni: [...pag.querySelectorAll('.btn:not(.neutro)')].filter(vis).map(b => b.className),
    campi: [...pag.querySelectorAll('input[type=text], textarea')].filter(vis).length,
    agenda: [...pag.querySelectorAll('.ag-riga')].map(r => [r.querySelector('.ag-ora').textContent, r.querySelector('.voce-titolo').textContent.replace(/^!+ /, '')]),
    xTitoli: [...pag.querySelectorAll('.ag-riga .voce-titolo')].map(t => Math.round(t.getBoundingClientRect().left)),
    domani: pag.querySelector('.ag-domani')?.textContent || '', adesso: pag.querySelector('.card.adesso')?.innerText || '' }; }"""

def pronto(pg):
    """Agenda disegnata e riassunto di «Adesso» calcolato (si scrive dopo il disegno: senza attesa l'altezza oscillava di 19 px)."""
    pg.wait_for_selector('.agenda-oggi .ag-riga')
    for _ in range(100):
        if pg.evaluate("() => { const r = document.querySelector('.card.adesso > .tenue.piccolo'); return !r || r.textContent !== '…'; }"): break
        pg.wait_for_timeout(50)

# 19/12 sera: sessione consigliata (3 flashcard nuove → «Adesso» con minuti e riassunto) e il riassunto più lungo visto in u142 (B)
CARTE = """() => { const m = Carte.nuovoMazzo('Mazzo O3'); Carte.riempi(m.id, [{ f: 'Uno', r: '1' }, { f: 'Due', r: '2' }, { f: 'Tre', r: '3' }]); vai('oggi'); }"""
LUNGO = ('Da rifare · Bio 1.1 · Acqua, gruppi funzionali, carboidrati e lipidi · errori aperti in questa scheda. '
         'Poi: 2 schede da rifare + 1 prova a freddo + 3 schede da studiare (Chi 2.2)')
RIASSUNTO = "() => { const r = document.querySelector('.card.adesso > .adesso-riassunto'); return r && [r.textContent, r.title, Math.round(r.getBoundingClientRect().height), r.scrollWidth > r.clientWidth]; }"

def consigliata(pg, quando):
    """Con una sessione consigliata il riassunto sta su una riga (prima fino a 4: 765 px la mattina, 781 la sera) e Oggi resta ≤ 719 px."""
    pg.evaluate(CARTE); pronto(pg)
    r = pg.evaluate(RIASSUNTO)
    ok(r and r[0].strip() and r[0] != '…' and r[0].strip() in r[1] and r[2] <= 24, '%s, sessione consigliata: riassunto su una riga, intero in title (%s)' % (quando, r))
    ok(pg.locator('.card.adesso .btn.studia-ora').bounding_box()['height'] >= 44, '%s: «Inizia» resta un bersaglio ≥ 44 px' % quando)
    ok(pg.evaluate(MISURA)['alto'] <= 719, '%s, sessione consigliata: Oggi ≤ 719 px (%d)' % (quando, pg.evaluate(MISURA)['alto']))
    pg.evaluate("t => { const r = document.querySelector('.card.adesso > .adesso-riassunto'); r.textContent = t; r.title = t; }", LUNGO)
    r = pg.evaluate(RIASSUNTO); m = pg.evaluate(MISURA)
    ok(r[2] <= 24 and r[3] and m['alto'] <= 719, '%s, riassunto lungo (u142 B): una riga con i puntini e Oggi ≤ 719 px (%d px, %d)' % (quando, r[2], m['alto']))
    pg.evaluate("vai('oggi')"); pronto(pg)

def pagina(b, ora):
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block')
    pg = ctx.new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.clock.install(time=datetime.datetime(2026, 12, 19, ora, 0))
    pg.goto(URL); pg.wait_for_selector('.tabbar')   # senza il ruolo di proprietario: il piano vero del sito arrivava a volte dopo i dati di prova
    return ctx, pg, errors

with sync_playwright() as p:
    b = p.chromium.launch()
    # ---- Mattina (10:00) ----
    ctx, pg, errors = pagina(b, 10)
    pg.evaluate(SEED); pg.clock.run_for(1500); pronto(pg)
    m = pg.evaluate(MISURA)
    ok(m['blocchi'] == ['oggi-testa', 'og-riepilogo', 'card adesso', 'card agenda-oggi'], 'Oggi: data + 3 elementi, in quest\'ordine (%s)' % m['blocchi'])
    ok(m['ctrl'] <= 16, 'Oggi: al più 16 controlli in vista (%d; prima 26)' % m['ctrl'])
    ok(m['sw'] <= 360, '360 px: niente scorrimento orizzontale (%d)' % m['sw'])
    ok(len(m['pieni']) == 1 and 'studia-ora' in m['pieni'][0], 'un solo pulsante pieno, quello di «Adesso» (%s)' % m['pieni'])
    ok(m['campi'] == 1, 'un solo campo di testo: «Chiedi o aggiungi» (prima anche «+ Promemoria veloce» e l\'appunto del giorno): %d' % m['campi'])
    ok(pg.locator('main .og-piega, main .nota-giorno, main .ripassa').count() == 0, 'niente riquadri piegati, appunto del giorno né riquadro Ripassa in Oggi')
    ok(m['agenda'] == [['scaduto', 'Mail al tutor'], ['12:00', 'Pagare tassa'], ['14:00', 'Lezione di anatomia'], ['', 'Stampare dispense']],
       'Agenda: scaduti in cima (a parole), poi per ora, i promemoria senza ora in fondo (%s)' % m['agenda'])
    ok(len(set(m['xTitoli'])) == 1, 'Agenda: i titoli di impegni e promemoria partono dalla stessa riga (%s)' % m['xTitoli'])
    ok(pg.locator('.ag-riga', has_text='Stampare dispense').locator('.voce-sotto').count() == 0, 'Agenda: «Oggi» non si ripete sotto i promemoria di oggi')
    ok(m['domani'] == '', 'la mattina niente riga di domani')
    ok('Inizia la giornata' in m['adesso'] and 'Chiudi la giornata' not in m['adesso'], 'mattina: il rituale del mattino sta in «Adesso», su una riga')
    ok(pg.evaluate("[...document.querySelectorAll('.rituale button, .adesso-quiz')].every(b => b.classList.contains('btn-testo'))"), 'rituale e quiz da riprendere sono pulsanti di testo')
    ok(pg.locator('.rapido-ai svg').count() == 1 and '✨' not in pg.locator('.rapido-ai').inner_text(), 'assistente: icona del set, non ✨')
    ok(m['alto'] <= 719, 'altezza di Oggi ≤ 719 px: sta in una schermata a 360×780 (%d; prima 821)' % m['alto'])
    ok(pg.locator('.card.adesso > .tenue.piccolo').inner_text().startswith('Dal piano di oggi: ') and pg.locator('.studia-ora').inner_text().strip() == 'Apri il piano', 'tre step di oggi da fare: «Adesso» nomina il primo (fino al 26/12 qui si aspettava «Studio libero»: attesa sbagliata, test/lezioni_da_fare.py)')
    ok(pg.locator('.adesso-testa .rituale button', has_text='Inizia la giornata').count() == 1, '«Inizia la giornata» sta nella riga del titolo di «Adesso»')
    ok(pg.evaluate("[...document.querySelectorAll('.ag-riga')].every(r => r.getBoundingClientRect().height >= 44)"), 'righe dell\'agenda più basse ma con bersaglio ≥ 44 px')
    t = pg.evaluate("[...document.querySelectorAll('.og-tessera')].map(t => t.innerText.replace(/\\s+/g, ' '))")
    ok(len(t) == 3 and t[0].endswith('all’esame') and 'ripass' in t[1] and t[2].endswith('step di oggi'), 'riepilogo in 3 tessere: %s' % t)
    ok(pg.locator('.oggi-modo').count() == 0, 'esame fra 23 giorni: nessuna riga della Modalità esame')
    pg.screenshot(path='test/artifacts/oggi-tre-360.png', full_page=True)
    # tetto dell'agenda: con 6 voci se ne vedono 4, le altre dal Calendario sul giorno; l'altezza non cresce oltre la schermata
    pg.evaluate("""() => { const g = ymd(oggi());
      Stato.salva({id:'t-o3d', type:'task', updatedAt:0, titolo:'Ritirare libro', priorita:0, fatto:false, scadenza:g+'T17:00'});
      Stato.salva({id:'t-o3e', type:'task', updatedAt:0, titolo:'Chiamare segreteria', priorita:0, fatto:false, scadenza:g+'T18:00'}); vai('oggi'); }""")
    pronto(pg); m = pg.evaluate(MISURA)
    ok(len(m['agenda']) == 3 and pg.locator('.ag-altre').inner_text().startswith('Altri 3 nel calendario'), 'agenda con 6 voci: 3 righe e «Altri 3 nel calendario», 4 righe in tutto (%s)' % m['agenda'])
    ok(m['agenda'][0] == ['scaduto', 'Mail al tutor'], 'tetto: lo scaduto resta in cima')
    ok(m['alto'] <= 719, 'tetto: con 6 voci Oggi resta ≤ 719 px (%d)' % m['alto'])
    pg.locator('.ag-altre').click(); pg.wait_for_function("() => (UI.scheda === 'cal')")
    ok(pg.evaluate("UI.vista") == 'giorno' and pg.evaluate("ymd(UI.data)") == pg.evaluate("ymd(oggi())"), '«Altri N» apre il calendario su oggi')
    pg.evaluate("""() => { for (const id of ['t-o3d', 't-o3e']) Stato.salva({ ...Stato.prendi(id), fatto: true }); vai('oggi'); }""")
    pronto(pg)
    ok(pg.locator('.ag-altre').count() == 0, 'con 4 voci niente «Altri N»')
    consigliata(pg, 'mattina')
    # tessere: ripassi → Studio › Ripassa, step → Piano, esame → Preparazione
    pg.locator('.og-tessera').nth(1).click(); pg.wait_for_function("() => (UI.scheda === 'studio')")
    ok(pg.evaluate("UI.studioVista") == 'carte', 'tessera ripassi: apre la coda in Studio › Ripassa')
    pg.evaluate("vai('oggi')"); pg.locator('.og-tessera').nth(2).click(); pg.wait_for_function("() => (UI.scheda === 'studio')")
    ok(pg.evaluate("UI.studioVista") == 'piano', 'tessera step: apre il Piano')
    pg.evaluate("vai('oggi')"); pg.locator('.og-tessera').nth(0).click()
    ok(attesa(lambda: pg.wait_for_selector('.foglio .preparazione', timeout=15000)), 'tessera esame: apre «Preparazione»')
    # ritardo a parole e Modalità esame negli ultimi 3 giorni
    pg.evaluate("""() => { document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove());
      window.__ir = Studio.inRitardo; Studio.inRitardo = () => [{ k: 'B3.3' }, { k: 'C2.1' }];
      const e = Stato.prendi('esame-o3'); Stato.salva({ ...e, data: ymd(piuGiorni(oggi(), 2)) }); vai('oggi'); }""")
    pg.wait_for_selector('.og-ritardo')
    ok(pg.locator('.og-ritardo').inner_text() == '2 in ritardo', 'ritardo detto a parole nella tessera degli step')
    ok('niente carte nuove' in pg.locator('.oggi-modo').inner_text(), 'esame fra 2 giorni: la Modalità esame dice cosa cambia')
    ok(pg.evaluate("() => { const m = document.querySelector('.og-riepilogo > .oggi-modo'), r = document.querySelector('.og-riepilogo'); return Math.abs(m.getBoundingClientRect().width - r.getBoundingClientRect().width) < 2; }"), 'la riga della Modalità esame occupa tutta la larghezza del riepilogo')
    pg.locator('.oggi-modo .btn-testo').click()
    ok(pg.evaluate("imp().modoEsame") == 'no', '«Spegni» spegne la Modalità esame')
    pg.evaluate("Studio.inRitardo = __ir")
    # una preferenza vecchia «pilota: false» (interruttore tolto il 19/12) non cambia Oggi
    pg.evaluate("""localStorage.setItem('imc-quiz-preferenze', '{"pilota":false}'); vai('oggi')""")
    ok(pg.evaluate(MISURA)['blocchi'][1:] == ['og-riepilogo', 'card adesso', 'card agenda-oggi'], 'preferenza vecchia «pilota: false» ignorata: Oggi resta a 3 elementi')
    pg.evaluate("localStorage.removeItem('imc-quiz-preferenze')")
    # Aspetto: niente più «Riquadri di Oggi»
    pg.evaluate("UI.altroSez = 'aspetto'; vai('altro')")
    ok(pg.locator('main', has_text='Riquadri di Oggi').count() == 0, 'Aspetto: tolti ordine e visibilità dei riquadri di Oggi')
    ok(not errors, 'mattina: nessun errore di pagina (%s)' % (errors or 'nessuno'))
    ctx.close()
    # ---- Sera (20:00) ----
    ctx, pg, errors = pagina(b, 20)
    pg.evaluate(SEED); pg.clock.run_for(1500); pronto(pg)
    m = pg.evaluate(MISURA)
    ok(m['agenda'][:2] == [['scaduto', 'Mail al tutor'], ['scaduto', 'Pagare tassa']], 'sera: anche il promemoria delle 12 è scaduto (%s)' % m['agenda'][:2])
    ok(m['domani'].startswith('Domani: 1 impegno'), 'sera: l\'Agenda dice cosa c\'è domani (%r)' % m['domani'])
    ok(pg.locator('.agenda-oggi .ag-testa .ag-domani').count() == 1, 'sera: «Domani» sta nella riga del titolo dell\'Agenda (prima una riga sua)')
    ok(pg.locator('.adesso-testa .rituale button', has_text='Chiudi la giornata').count() == 1, 'sera: «Chiudi la giornata» nella riga del titolo di «Adesso»')
    ok('Chiudi la giornata' in m['adesso'], 'sera: «Chiudi la giornata» sta in «Adesso»')
    ok(m['ctrl'] <= 16 and m['alto'] <= 719, 'sera: ≤ 16 controlli e ≤ 719 px (%d, %d; prima 867)' % (m['ctrl'], m['alto']))
    consigliata(pg, 'sera')
    pg.locator('.ag-domani').click(); pg.wait_for_function("() => (UI.scheda === 'cal')")
    ok(pg.evaluate("UI.vista") == 'giorno' and pg.evaluate("ymd(UI.data)") == pg.evaluate("ymd(piuGiorni(oggi(), 1))"), 'la riga di domani apre il calendario su domani')
    ok(not errors, 'sera: nessun errore di pagina (%s)' % (errors or 'nessuno'))
    ctx.close()
    # ---- Primo avvio, nessun dato: la guida al posto di «Adesso»; in Studio non c'è più ----
    ctx, pg, errors = pagina(b, 10)
    pg.evaluate("vai('oggi')"); pg.wait_for_selector('.inizia-3')
    ok(pg.locator('main .card.adesso, main .og-riepilogo').count() == 0 and pg.locator('main .agenda-oggi').count() == 1, 'senza dati: guida + Agenda, niente «Adesso» né tessere')
    pg.evaluate("vaiStudio('schede')"); pg.wait_for_timeout(300)
    ok(pg.locator('main .inizia-3').count() == 0, 'la guida sta solo in Oggi (prima anche in Studio)')
    ctx.close()
    # ---- Da D4: ritorno con il tasto Indietro e righello sotto le tessere (profilo «owner» con i corsi) ----
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    pg = ctx.new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(ruolo_url(URL, 'owner'))
    pg.wait_for_function("() => !!trovaScheda('C-3.1.1-1')")
    # Posizione e ritorno: Altro › sezione e Studio › sotto-step, tasto Indietro del telefono
    pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove()); UI.altroSez = GRUPPI_ALTRO[0][0]; vai('altro')")
    pg.wait_for_function("() => (history.state && document.querySelector('.testata .indietro'))")
    pg.go_back(); pg.wait_for_function("() => (UI.altroSez === null)")
    ok(pg.evaluate("UI.scheda") == 'altro', 'Indietro del telefono: dalla sezione torna ad Altro')
    pg.evaluate("vai('studio')"); pg.wait_for_timeout(500)
    if pg.evaluate("!!document.querySelector('.voce-lista.sotto, .voce-corpo')"):
        pg.evaluate("document.querySelectorAll('.aiuto').forEach(x => x.remove()); document.querySelector('.voce-lista.sotto, .voce-corpo').click()")
        pg.wait_for_function("() => (UI.studioSub && document.querySelector('.testata .indietro'))")
        ok(pg.locator('main .btn-testo.indietro').count() == 0, 'sotto-step: il ritorno sale nella testata')
        pg.go_back(); pg.wait_for_function("() => (UI.studioSub === null)")
        ok(pg.evaluate("UI.scheda") == 'studio', 'Indietro del telefono: dal sotto-step torna a Studio')
    # R13 A, allineamento 2 (14/12): righello del piano sotto le tessere (celle step ≤ 7, tacche dei giorni, segno di oggi)
    pg.evaluate("""() => { document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove());
      const d = g => ymd(piuGiorni(oggi(), g));
      const giorni = [-4, -2, 0, 2, 4, 6].map((g, i) => ({ data: d(g), n: i + 1, voci: [{ k: 'R13.' + i + 'a', t: 'Argomento ' + i }, { k: 'R13.' + i + 'b', t: 'Argomento ' + i + 'b' }] }));
      Stato.salva({ id: 'pk-r13-righello', type: 'pacchetto', contenuto: { tipo: 'piano', id: 'r13-righello', titolo: 'Piano righello', aggiornato: '', giorniTeoria: 2, giorni }, updatedAt: 0 }, true);
      Studio.segna('step-R13.0a', { fatta: true }); Studio.segna('step-R13.0b', { fatta: true }); Studio.segna('step-R13.1a', { fatta: true });
      vai('oggi'); }""")
    pg.wait_for_selector('.og-riepilogo .righello', timeout=8000)
    rg = pg.evaluate("""() => { const r = document.querySelector('.og-riepilogo .righello'), b = r.getBoundingClientRect();
      return { celle: r.querySelectorAll('.righello-passi i').length, piene: [...r.querySelectorAll('.righello-passi i')].map(i => +i.style.getPropertyValue('--p')),
        tacche: r.querySelectorAll('.righello-tacche s').length, lunghe: r.querySelectorAll('.righello-tacche s.lunga').length,
        oggi: parseFloat(r.querySelector('.righello-oggi').style.getPropertyValue('--oggi')), label: r.getAttribute('aria-label'),
        largo: b.width, dentro: b.right <= innerWidth + 1, sotto: b.top > document.querySelector('.og-tessera').getBoundingClientRect().bottom - 1 }; }""")
    ok(rg['celle'] == 7 and rg['piene'][0] > 0 and rg['piene'][-1] == 0, 'righello: 12 step in 7 celle, la prima piena, l\'ultima vuota (%s)' % rg['piene'])
    ok(rg['tacche'] == 11 and rg['lunghe'] == 2, 'righello: una tacca per giorno del piano, lunga ogni 7 (%d, %d)' % (rg['tacche'], rg['lunghe']))
    ok(35 <= rg['oggi'] <= 45, 'righello: oggi al 40%% del tempo del piano (%.1f)' % rg['oggi'])
    ok('3 step fatti su 12' in (rg['label'] or ''), 'righello: etichetta per i lettori di schermo (%s)' % rg['label'])
    ok(rg['dentro'] and rg['sotto'] and pg.evaluate("innerWidth >= document.documentElement.scrollWidth"), 'righello: sotto le tessere, dentro i 360 px')
    pg.locator('.og-riepilogo').screenshot(path='test/artifacts/r13-righello-oggi.png')
    ok(not errors, 'nessun errore di pagina: %s' % (errors or 'nessuno'))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
