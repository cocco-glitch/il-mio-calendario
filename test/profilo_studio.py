"""D19 (06/12/2026) · Profilo di studio a schede (chunk profilo-studio.js), fuori dal modulo del piano.
Al primo «Crea» si apre da solo: 7 domande (5 rMEQ, sonno, pausa), una per schermata, puntini di avanzamento, «Perché te lo chiedo»,
«Non so», riepilogo con chip modificabili. Tocco = scelta e avanti; da tastiera le frecce scelgono soltanto (Invio o «Avanti» per andare avanti).
Il profilo salvato arriva al piano (v.profiloBio), non si richiede al «Crea» dopo, si cambia da «Modifica» e da Altro › Studio e AI.
Layout a 360 px senza scorrimento orizzontale, scelte alte almeno 44 px. Servizi simulati: Pianificatore.creaPiano (cattura i vincoli), rete chiusa.
Uso: PYTHONPATH=test python3 test/profilo_studio.py   (stampa «TUTTO OK» se verde)"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, attesa

srv, BASE = servi()
FAIL = []
def ok(cond, msg):
    print(('ok   ' if cond else 'FAIL ') + msg)
    if not cond: FAIL.append(msg)

FINTO = """async () => { await caricaChunk('motore-piano.js', () => typeof MotorePiano !== 'undefined'); window.__vincoli = []; Pianificatore.creaPiano = v => { window.__vincoli.push(JSON.parse(JSON.stringify(v))); return Promise.resolve({ piano: null, fatt: { stato: 'ok', rimedi: [] } }); }; }"""
DLG = 'dialog.foglio-sfondo[open]:has(.prof)'
# piano intelligente salvato con un profilo vecchio (serotino, < 6 h, 30′): il ricalcolo deve usare quello attuale
RICALCOLA = """() => AdattaPiano.ricalcola({ id: 'ai-x', titolo: 'X', origine: 'ai_neuro', giorni: [], unita: [], vincoliAI: { materiaCodice: 'C', archetipo: 'scienze_sperimentali',
  sorgentiDriveIds: [], dataTarget: '2099-01-01', livelloPartenza: 'da_zero', livelloObiettivo: 4, finestreSettimanali: [], maxOreGiorno: 3, livelloIntensita: 2,
  profiloBio: { cronotipo: 'serotino', oreSonnoMedie: '<6', bloccoMin: 30 } } })"""

# diagnosi del passo 2: ogni clic arrivato alla pagina (bersaglio e ms) e lo stato del modulo quando il questionario non compare
SPIA = """() => { window.__clic = []; document.querySelectorAll('.avviso').forEach(a => { a.dataset.prima = '1'; }); document.addEventListener('click', e => { const t = e.target;
  window.__clic.push(Math.round(performance.now()) + ' ' + t.tagName.toLowerCase() + '.' + [...t.classList].join('.') + ' «' + (t.textContent || '').trim().slice(0, 20) + '»'); }, true); }"""
STATO_CREA = """() => ({ ora: Math.round(performance.now()), clic: window.__clic,
  avvisi: [...document.querySelectorAll('.avviso')].map(a => (a.dataset.prima ? '(di prima) ' : '') + a.textContent.trim().slice(0, 80)),
  esito: [...document.querySelectorAll('.pai-base ~ .tenue.piccolo, .foglio .tenue.piccolo')].map(x => x.textContent.trim()).filter(t => /Piano|Calcolo|profilo/.test(t)).slice(0, 3),
  dialoghi: [...document.querySelectorAll('dialog')].map(d => (d.open ? 'aperto ' : 'chiuso ') + (d.querySelector('h2') || {}).textContent + (d.querySelector('.prof') ? ' +prof' : '')),
  data: (document.querySelector('.pai-base input[type=date]') || {}).value, chunk: typeof ProfiloStudio, profilo: localStorage.getItem('imc-profilo-bio') })"""

def apri_piano(pg):
    pg.evaluate("() => { document.querySelectorAll('dialog').forEach(x => x.remove()); PianiAI.apri(); }")
    pg.wait_for_selector('.pai-base .prof-riga')
    if pg.locator('.pai-base input.campo-materia-nuova').count() and pg.locator('.pai-base input.campo-materia-nuova').is_visible():
        pg.locator('.pai-base input.campo-materia-nuova').fill('Biochimica')

# 11/12 (CI 48837407064 e 48842705192: clic registrato su div.foglio-testa, non sul tasto): si clicca quando il tasto è davvero sotto il punto del clic
SOTTO = """() => { const t = [...document.querySelectorAll('.foglio-testa button.forte')].filter(x => /Crea/.test(x.textContent)).pop(); if (!t) return false;
  const r = t.getBoundingClientRect(), e = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); return !!e && t.contains(e); }"""
def crea(pg):
    pg.wait_for_function(SOTTO, timeout=10000)
    pg.locator('.foglio-testa button.forte', has_text='Crea').last.click()

def passo(pg):
    return pg.locator(DLG + ' .prof-testa .tenue').inner_text()

def tocca(pg, testo, atteso):
    pg.locator(DLG + ' .prof-scelta', has_text=testo).first.click()
    pg.wait_for_function("t => (document.querySelector('%s .prof-testa .tenue') || {}).textContent.startsWith(t)" % DLG, arg=atteso)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 760}, locale='it-IT'); chiudi_rete(ctx)
    pg = ctx.new_page(); errori = []
    pg.on('pageerror', lambda e: errori.append(str(e)))
    console = []; pg.on('console', lambda m: console.append(m.type + ': ' + m.text[:120]) if m.type in ('error', 'warning') else None)
    pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => localStorage.removeItem('imc-profilo-bio')"); pg.evaluate(FINTO)

    # 1. modulo del piano: niente più selettori del questionario né «3 domande sulla materia»; riga del profilo
    apri_piano(pg)
    testo = pg.inner_text('.foglio')
    ok('3 domande sulla materia' not in testo and 'lucido mentalmente' not in testo and 'Questionario facoltativo' not in testo, '1 modulo: questionario vecchio tolto')
    ok('te lo chiedo prima di creare il piano' in pg.inner_text('.pai-base .prof-riga') and pg.locator('.prof-riga button', has_text='Compila ora').count() == 1, '1 riga «Compila ora» senza profilo')

    # 1b. campi incompleti: prima l'avviso sul campo, il questionario non si apre (7 domande per poi sentirsi dire «manca la data» no)
    dt = pg.locator('.pai-base input[type=date]'); d0 = dt.input_value(); dt.fill('')
    crea(pg); pg.wait_for_selector('#avvisi .avviso:has-text("Scegli la data")')
    ok(pg.locator(DLG).count() == 0, '1b data vuota: avviso sul campo e niente questionario')
    dt.fill(d0)

    # 2. primo «Crea» → questionario a schede. In CI 1 rosso su 4 (08/12, run 47944601836): niente questionario in 30 s e causa
    # non visibile dal codice (guardia inCorso con finally, data letta al clic). Se manca, si stampa lo stato: clic arrivati,
    # avvisi, riga dell'esito, dialoghi, data, chunk del profilo e console. Il controllo resta lo stesso.
    pg.evaluate(SPIA)
    crea(pg)
    try:
        pg.wait_for_selector(DLG)
    except Exception as e:
        ok(False, '2 il secondo «Crea» apre il questionario: %s | stato %s | console %s' % (str(e).split('\n')[0], pg.evaluate(STATO_CREA), console[-8:]))
        raise SystemExit(1)
    ok(passo(pg).startswith('Domanda 1 di 7') and 'circa 1 minuto' in passo(pg), '2 «Domanda 1 di 7 · circa 1 minuto» (%s)' % passo(pg))
    ok(pg.locator(DLG + ' .prof-punti span').count() == 7 and pg.locator(DLG + ' .prof-punti .attuale').count() == 1, '2 sette puntini, uno attuale')
    ok(pg.evaluate("() => document.activeElement && document.activeElement.classList.contains('prof-tit')"), '2 fuoco sul titolo della domanda (legend)')
    ok(pg.locator(DLG + ' .prof-scelta').count() == 5 and 'Perché te lo chiedo' in pg.inner_text(DLG + ' .prof-perche') and 'rMEQ' in pg.inner_text(DLG + ' .prof-perche'), '2 cinque scelte e «Perché te lo chiedo» con la fonte')
    ok(pg.locator(DLG + ' .prof-azioni button', has_text='Salta').count() == 1 and pg.locator(DLG + ' .prof-azioni button', has_text='Non so').count() == 1, '2 «Salta» e «Non so»')
    # layout a 360 px
    m = pg.evaluate("""() => { const d = document.querySelector('%s .foglio'), s = [...d.querySelectorAll('.prof-scelta')].map(x => x.getBoundingClientRect());
      return { sw: d.scrollWidth, cw: d.clientWidth, doc: document.documentElement.scrollWidth, hmin: Math.min(...s.map(r => r.height)), wmin: Math.min(...s.map(r => r.width)) }; }""" % DLG)
    ok(m['sw'] <= m['cw'] and m['doc'] <= 360, '2 a 360 px niente scorrimento orizzontale (%s)' % m)
    ok(m['hmin'] >= 44 and m['wmin'] >= 250, '2 scelte grandi: alte ≥ 44 px, larghe quasi tutto lo schermo (%s)' % m)
    os.makedirs('/tmp/claude-0', exist_ok=True)
    pg.screenshot(path=os.environ.get('SCATTO', '/tmp/profilo-360-domanda.png'))

    # 3. rMEQ a tocchi (serotino deciso: 1+1+1+1+0 = 4/25); il tocco sceglie e va avanti
    tocca(pg, '11:00 – 12:00', 'Domanda 2')
    ok(pg.locator(DLG + ' .prof-punti .fatto').count() == 1, '3 il puntino della domanda 1 risulta fatto')
    tocca(pg, 'Molto stanco', 'Domanda 3'); tocca(pg, '2:00 – 3:00', 'Domanda 4'); tocca(pg, '22:00 – 5:00', 'Domanda 5')
    tocca(pg, 'Decisamente serotino', 'Domanda 6')
    # 4. da tastiera: le frecce scelgono e non vanno avanti; Invio va avanti
    pg.clock.install()   # tempo finto: «non va avanti» si prova facendo scorrere 400 ms d'orologio (il tocco avanza dopo 220), non aspettando
    pg.keyboard.press('Tab'); pg.keyboard.press('ArrowDown')
    pg.wait_for_function("() => !!document.querySelector('%s input:checked')" % DLG); pg.clock.run_for(400)
    ok(passo(pg).startswith('Domanda 6') and pg.evaluate("() => document.querySelector('%s input:checked').closest('label').textContent.includes('6 – 7')" % DLG), '4 freccia: sceglie «6 – 7» e resta sulla domanda 6')
    ok(pg.locator(DLG + ' .prof-azioni .btn:not(.neutro)', has_text='Avanti').is_enabled(), '4 «Avanti» attivo dopo la scelta')
    pg.keyboard.press('Enter')
    ok(attesa(lambda: pg.wait_for_function("() => document.querySelector('%s .prof-testa .tenue').textContent.startsWith('Domanda 7')" % DLG)), '4 Invio: domanda 7')
    # 5. «Non so» → valore prudente (45) e riepilogo
    pg.locator(DLG + ' .prof-azioni button', has_text='Non so').click(); pg.wait_for_selector(DLG + ' .prof-chips')
    chips = pg.locator(DLG + ' .prof-chip').all_inner_texts()
    ok(len(chips) == 3 and 'Serotino (rMEQ 4/25)' in chips[0] and '6–7 h di sonno' in chips[1] and 'pausa ogni 45' in chips[2], '5 riepilogo: %s' % chips)
    eff = pg.inner_text(DLG + ' .prof-effetti')
    ok('17:00–20:30' in eff and '45 minuti' in eff and '10 minuti di pausa' in eff, '5 «Così cambia il tuo piano» con fasce, blocchi e pausa')
    ok('13:30 e le 15:30' in eff and 'flashcard' in eff, '5 serotino: calo di dopo pranzo 13:30–15:30 nel riepilogo (D19 D)')
    # 6. chip del sonno → domanda 6 → torna al riepilogo con l'avviso
    pg.locator(DLG + ' .prof-chip').nth(1).click(); pg.wait_for_function("() => document.querySelector('%s .prof-testa .tenue').textContent.startsWith('Domanda 6')" % DLG)
    pg.locator(DLG + ' .prof-scelta', has_text='Meno di 6').click(); pg.wait_for_selector(DLG + ' .prof-chips')
    eff = pg.inner_text(DLG + ' .prof-effetti')
    ok('meno di 6 h' in pg.locator(DLG + ' .prof-chip').nth(1).inner_text() and 'almeno 7' in eff and 'prudente' in eff, '6 cambiato dal riepilogo: avviso del sonno')
    # 7. «Salva e crea il piano» → profilo salvato e passato al piano
    pg.locator(DLG + ' .prof-azioni .btn', has_text='Salva e crea il piano').click()
    pg.wait_for_function("() => (window.__vincoli || []).length === 1", timeout=5000)
    v = pg.evaluate("() => window.__vincoli[0]")
    pb = v.get('profiloBio') or {}
    ok(pb.get('cronotipo') == 'serotino' and pb.get('oreSonnoMedie') == '<6' and pb.get('bloccoMin') == 45 and pb.get('rmeq') == [1, 1, 1, 1, 0], '7 il piano riceve il profilo (%s)' % pb)
    ok(v.get('livelloIntensita', 9) <= 2 and 'pesi' not in v, '7 sonno < 6 h → livello ≤ 2; niente pesi')
    ok(pg.evaluate("() => JSON.parse(localStorage.getItem('imc-profilo-bio')).cronotipo") == 'serotino', '7 profilo salvato sul dispositivo')
    ok(pg.locator(DLG).count() == 0, '7 questionario chiuso')
    riga = pg.inner_text('.pai-base .prof-riga')
    ok('Serotino · meno di 6 h di sonno · pausa ogni 45′' in riga and 'Modifica' in riga, '7 riga del modulo aggiornata (%s)' % riga)
    # 8. secondo «Crea»: niente questionario
    crea(pg); pg.wait_for_function("() => window.__vincoli.length === 2", timeout=5000)
    ok(pg.locator(DLG).count() == 0, '8 secondo «Crea» senza questionario')
    # 9. «Modifica» apre sul riepilogo; «Chiudi» non cambia nulla
    pg.locator('.prof-riga button', has_text='Modifica').click(); pg.wait_for_selector(DLG + ' .prof-chips')
    ok(pg.locator(DLG + ' h3.prof-tit').inner_text() == 'Ecco il tuo profilo' and pg.locator(DLG + ' .prof-azioni .btn', has_text='Salva il profilo').count() == 1, '9 «Modifica» apre il riepilogo')
    pg.locator(DLG + ' .foglio-testa button', has_text='Chiudi').click(); pg.wait_for_selector(DLG, state='detached')
    ok(pg.evaluate("() => JSON.parse(localStorage.getItem('imc-profilo-bio')).oreSonnoMedie") == '<6', '9 chiuso senza salvare: profilo invariato')

    # 10. primo «Crea» chiuso senza salvare → niente piano
    pg.evaluate("() => localStorage.removeItem('imc-profilo-bio')"); apri_piano(pg)
    n = pg.evaluate("() => window.__vincoli.length"); crea(pg); pg.wait_for_selector(DLG)
    pg.keyboard.press('Escape'); pg.wait_for_selector(DLG, state='detached')
    pg.wait_for_function("() => /Piano non creato: compila il profilo/.test(document.querySelector('.foglio').textContent)")
    ok(pg.evaluate("() => window.__vincoli.length") == n, '10 chiuso senza profilo: nessun piano e messaggio chiaro')

    # 11. Altro › Studio e AI → «Compila» → «Salta»: valori prudenti salvati
    pg.evaluate("() => { document.querySelectorAll('dialog').forEach(x => x.remove()); UI.altroSez = 'studio'; vai('altro'); }")
    pg.wait_for_selector('button.prof-modifica')
    ok(pg.locator('button.prof-modifica').inner_text() == 'Compila', '11 Altro › Studio e AI: «Compila»')
    pg.locator('button.prof-modifica').click(); pg.wait_for_selector(DLG)
    pg.locator(DLG + ' .prof-azioni button', has_text='Salta').click(); pg.wait_for_selector(DLG, state='detached')
    pf = pg.evaluate("() => JSON.parse(localStorage.getItem('imc-profilo-bio'))")
    ok(pf == {'cronotipo': 'intermedio', 'oreSonnoMedie': '7-9', 'bloccoMin': 45}, '11 «Salta»: valori prudenti (%s)' % pf)
    ok(attesa(lambda: pg.wait_for_function("() => document.querySelector('button.prof-modifica').textContent === 'Modifica'")), '11 dopo il salvataggio la riga dice «Modifica»')

    # 12. allineamento B: un solo valore per blocco e pausa; il timer li prende dal profilo, Altro non ha più «Sessione di studio» e «Pausa»
    ok(pg.evaluate("() => JSON.stringify(Timer.durate())") == '{"studio":45,"pausa":10}', '12 timer dal profilo: 45 + 10')
    ok('Sessione di studio' not in pg.inner_text('.pagina') and 'Profilo di studio' in pg.inner_text('.pagina'), '12 Altro › Studio e AI: niente doppione 25+5')
    pg.evaluate("() => localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'mattutino', oreSonnoMedie: '7-9', bloccoMin: 60 }))")
    ok(pg.evaluate("() => JSON.stringify(Timer.durate())") == '{"studio":50,"pausa":10}', '12 pausa «un’ora o più» → blocchi del timer al massimo 50′')
    # 12b. l'avviso «Timer avviato» dice la durata vera (prima: sempre quella del profilo, anche con 20′ scelti da «Studia ora»)
    def avviso_timer(arg):
        pg.evaluate("a => { document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove()); Timer.avvia(a); }", arg)
        t = pg.locator('#avvisi .avviso', has_text='Timer avviato').first.inner_text()
        pg.evaluate("() => { localStorage.removeItem('imc-timer'); Timer.aggiorna(); }")
        return t
    ok('20 minuti' in avviso_timer({'titolo': 'Prova', 'durata': 20}), '12b durata scelta 20′ → l’avviso dice 20 minuti')
    ok('50 minuti' in avviso_timer({'titolo': 'Prova'}), '12b senza durata → l’avviso dice quella del profilo (50)')
    # 12c. tocco prolungato su uno step: «Avvia timer» mostra la durata del profilo (prima «25 min» scritto fisso)
    sotto = pg.evaluate("""() => { const o = Studio.trovaSotto; Studio.trovaSotto = () => ({ pk: { id: 'pk-x' }, mat: {}, sub: { k: 'CHI1.1' } });
      try { return (MenuLungo.voce({ k: 'CHI1.1', t: 'Prova' }, { id: 'p' }).find(v => v && v.t === 'Avvia timer') || {}).sotto; } finally { Studio.trovaSotto = o; } }""")   # U-056: lista unica
    ok(sotto and sotto.startswith('50 min su'), '12c «Avvia timer» dal tocco prolungato: %s' % sotto)
    # 13. allineamento A: «Ricalcola» usa il profilo attuale, non quello salvato nel piano alla creazione
    pg.evaluate("() => caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined')")
    n = pg.evaluate("() => window.__vincoli.length")
    pg.evaluate(RICALCOLA)
    pg.wait_for_function("n => window.__vincoli.length > n", arg=n)
    pb = pg.evaluate("() => window.__vincoli[window.__vincoli.length - 1].profiloBio")
    ok(pb.get('cronotipo') == 'mattutino' and pb.get('bloccoMin') == 60, '13 ricalcolo con il profilo attuale (%s)' % pb)

    ok(not errori, 'nessun errore JS (%s)' % errori[:3])
    b.close()
srv.shutdown()
print('TUTTO OK' if not FAIL else '%d FALLITI' % len(FAIL))
raise SystemExit(1 if FAIL else 0)
