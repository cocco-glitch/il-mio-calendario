"""03/12: «Quiz» su una voce del piano nel nuovo aspetto (chunk quiz-piano.js).
Pronti in cima, 5 modi per crearne di nuovi; PDF dal dispositivo (più file) nella Biblioteca; indice del libro e pagine scelte
finiscono nello stesso passo «Conferma»; il libro su più file si divide nelle pagine giuste di ciascun file."""
import functools, http.server, os, tempfile, threading
from playwright.sync_api import sync_playwright
from comune import servi, voce_penna, attesa

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.join(QUI, '..', 'dist'))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
src = open(os.path.join(QUI, 'v063_centro.py'), encoding='utf8').read(); ns = {}
exec(src[src.index('def pdf_libro'):src.index('PDF = os.path')], ns)
cartella = tempfile.mkdtemp(); files = [os.path.join(cartella, n) for n in ('Parte1.pdf', 'Parte2.pdf')]
ns['pdf_libro'](files[0]); ns['pdf_libro'](files[1], {7: ['Seconda parte: il ciclo di Krebs.']})   # file diversi: lo stesso file sarebbe «già presente»
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
PIANO = """() => { const voce = {k:'B3.3', t:'Membrane'}, piano = {formato:'pacchetto-studio', tipo:'piano', id:'qp-piano', titolo:'Piano QP',
  aggiornato:'2026-12-03', giorniTeoria:1, giorni:[{data:'2026-12-03', voci:[voce]}]};
  window._qp = {piano, voce}; Studio.importa(piano); }"""
APRI = "() => { document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove()); CreaQuiz.dalPiano(_qp.piano, _qp.voce); }"
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}).new_page()
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate(PIANO)
    pg.evaluate(APRI); pg.wait_for_selector('.qp .voce-lista')
    modi = pg.evaluate("[...document.querySelectorAll('.qp .voce-lista .voce-titolo')].map(e => e.textContent)")   # textContent: il foglio entra con un'animazione
    # 18/12 (Fase 1 · 145.4): senza libri «Automatica» non c'è più (apriva il modulo libero a 12 campi, tolto)
    # 19/12 (Fase 1, 145.4): «Da un appunto» al posto di «Quiz già pronti su Drive» (resta in Crea › Quiz)
    ok(modi == ['Dall’indice del libro', 'Scelgo io le pagine', 'Aggiungi PDF', 'Da un appunto'], 'quattro modi senza libri, niente modulo a 12 campi: %s' % modi)
    ok(pg.locator('.qp input, .qp select').count() == 0, 'la prima schermata non chiede niente: solo scelte')
    ok(pg.evaluate("document.querySelector('.foglio').scrollWidth <= 360"), '360 px: niente scorrimento orizzontale')
    # nessun libro con indice → messaggio, resta sulla scelta
    pg.locator('.qp .voce-lista', has_text='Dall’indice del libro').click()
    ok('Nessun libro con l’indice' in pg.locator('.qp [role=status]').inner_text(), 'indice senza libri: spiega cosa fare')
    # «Da un appunto»: senza appunti lo dice; poi prima l'appunto della voce, quiz con l'AI legato al piano e alla voce
    pg.locator('.qp .voce-lista', has_text='Da un appunto').click()
    ok('Nessun appunto con del testo' in pg.locator('.qp [role=status]').inner_text(), 'da un appunto, senza appunti: spiega cosa fare')
    pg.evaluate("""() => { Stato.salva({ id: 'ap-qp1', type: 'appunto', updatedAt: 0, titolo: 'Trasporto attivo', testo: 'La pompa sodio-potassio usa ATP.', sub: 'B3.3' });
      Stato.salva({ id: 'ap-qp2', type: 'appunto', updatedAt: 0, titolo: 'Altro argomento', testo: 'Il diritto romano distingue res mancipi e nec mancipi.' });
      window.__dt = []; CreaQuiz.daTesto = o => __dt.push(o); window.__sa = Dominio.senzaAI; Dominio.senzaAI = () => false; Object.defineProperty(IA, 'unaChiave', { configurable: true, get: () => true }); }""")
    pg.evaluate(APRI); pg.wait_for_selector('.qp .voce-lista')
    pg.locator('.qp .voce-lista', has_text='Da un appunto').click()
    titoli = pg.evaluate("[...document.querySelectorAll('.qp .voce-lista .voce-titolo')].map(e => e.textContent)")
    ok(titoli[:2] == ['Trasporto attivo', 'Altro argomento'] and 'Di questa voce' in pg.locator('.qp .voce-lista').first.inner_text(), 'da un appunto: prima quello della voce (%s)' % titoli)
    ok(pg.evaluate("document.querySelector('.foglio').scrollWidth <= 360"), 'da un appunto, 360 px: niente scorrimento orizzontale')
    pg.locator('.qp .voce-lista', has_text='Trasporto attivo').click()
    dt = pg.evaluate("__dt")
    ok(len(dt) == 1 and dt[0]['pianoId'] == 'qp-piano' and dt[0]['voceId'] == 'B3.3' and 'ATP' in dt[0]['testoIncollato'] and dt[0]['argomento'] == 'Trasporto attivo',
       'da un appunto: quiz con l’AI legato a piano e voce (%s)' % dt)
    pg.evaluate("() => { delete IA.unaChiave; Dominio.senzaAI = __sa; Stato.elimina('ap-qp1'); Stato.elimina('ap-qp2'); }"); pg.evaluate(APRI); pg.wait_for_selector('.qp .voce-lista')
    # «Scelgo io» senza libri porta ad «Aggiungi PDF»; due file dal dispositivo vanno nella Biblioteca
    pg.locator('.qp .voce-lista', has_text='Scelgo io le pagine').click()
    pg.get_by_role('button', name='Dal dispositivo', exact=True).wait_for()
    pg.locator('.qp input[type=file]').set_input_files(files)
    pg.get_by_label('Dalla pagina', exact=True).wait_for(timeout=20000)
    libro = pg.evaluate("Stato.tutti('libro').filter(l => !l.deleted).map(l => ({id: l.id, n: l.pdf.filter(f => f.id).length, mat: l.materia}))")
    ok(len(libro) == 2 and all(l['n'] == 1 and l['mat'] == 'B' for l in libro), 'i due PDF sono nella Biblioteca, materia del piano: %s' % libro)
    ok(pg.locator('.qp select option').count() == 2, 'e si scelgono nel campo «Libro»')
    # pagine scelte → conferma
    ok(attesa(lambda: pg.wait_for_function("() => (document.querySelector('.qp').textContent.includes('Pagine stampate sul libro'))", timeout=20000)), 'PDF appena aggiunto: le etichette di pagina danno subito i numeri stampati')
    pg.get_by_label('Dalla pagina', exact=True).fill('2'); pg.get_by_label('Alla pagina', exact=True).fill('3')
    pg.get_by_role('button', name='Avanti', exact=True).click()
    pg.get_by_role('button', name='Genera il quiz', exact=True).wait_for()
    ok(pg.get_by_label('Quante domande').input_value() != '' and 'pp. 2–3' in pg.locator('.qp').inner_text(), 'conferma: pagine e quante domande')
    # «Le scrivo io» legge davvero le pagine del PDF e apre il quiz leggero col testo
    pg.get_by_role('button', name='Le scrivo io', exact=True).click()
    pg.wait_for_function("() => (!document.querySelector('.qp'))", timeout=20000)
    pg.wait_for_selector('.visore .pagina.modulo textarea')   # la schermata sta nel chunk quiz-scrivi.js (23/12)
    testo = pg.evaluate("[...document.querySelectorAll('textarea')].map(t => t.value).join(' ')")
    ok('glicolisi' in testo and '[p. 6]' in testo, '«Le scrivo io» apre il quiz leggero col testo delle pagine stampate 2–3 (PDF 6–7): %s' % testo[:80])
    # tratti: libro in due file da 24 pagine → pagine giuste di ciascun file
    t = pg.evaluate("""() => QuizPiano.tratti({pdf:[{nome:'A.pdf', id:'a', pagine:24}, {nome:'B.pdf', id:'b', pagine:24}]}, 20, 30)""")
    ok(t == [{'id': 'a', 'nome': 'A.pdf', 'da': 20, 'a': 24}, {'id': 'b', 'nome': 'B.pdf', 'da': 1, 'a': 6}], 'libro su due file: 20–30 → A 20–24 + B 1–6 (%s)' % t)
    # indice del libro: voce trovata, conferma con le pagine del capitolo
    pg.evaluate("""() => { const l = Stato.tutti('libro').find(x => !x.deleted && x.pdf.some(f => f.id));
      Stato.salva({...l, indice:[{capitolo:'1 La glicolisi', pagina:1}, {capitolo:'2 Membrane', pagina:2}, {capitolo:'3 Altro', pagina:4}],
        mappa:{fonte:'auto-etichette', tratti:[{pdfDa:5, pdfA:24, stampDa:1}]}, fonte:'indice'}); }""")
    pg.evaluate(APRI); pg.wait_for_selector('.qp .voce-lista')
    au = pg.evaluate("[...document.querySelectorAll('.qp .voce-lista')].filter(b => b.textContent.startsWith('Automatica')).pop().textContent")
    ok('Cerco' not in au and 'Parte1.pdf pp. 6–7' in au, 'automatica: trova da sola il capitolo «Membrane» nell’indice (%s)' % au.replace('\n', ' '))
    pg.locator('.qp .voce-lista', has_text='Dall’indice del libro').click()
    pg.get_by_label('Cerca nell’indice del libro').fill('glicol')
    ok(pg.locator('.qp-indice .voce-lista').count() == 1, 'la ricerca nell’indice filtra i capitoli')
    pg.locator('.qp-indice .voce-lista').first.click()
    pg.get_by_role('button', name='Genera il quiz', exact=True).wait_for()
    ok('La glicolisi' in pg.locator('.qp').inner_text(), 'capitolo dell’indice → conferma con le sue pagine')
    # pronti in cima
    pg.evaluate("""() => Stato.salva({id:'cq-qp', type:'qcreato', creato:'2026-12-03', titolo:'Membrane pronte', pianoId:'qp-piano', voceId:'B3.3', domande:[{q:'Una?', o:['a','b'], c:0}]})""")
    pg.evaluate(APRI); pg.wait_for_selector('.qp .voce-lista')
    ok('Pronti' in pg.locator('.qp').inner_text() and pg.locator('.qp .voce-lista', has_text='Membrane pronte').count() == 1, 'il quiz già creato per questa voce è in cima, in «Pronti»')
    # S1 (03/12): da «Crea» un libro della Biblioteca apre lo stesso foglio, col libro già scelto e senza il vecchio modulo
    pg.evaluate("() => { document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove()); conCrea(() => Crea.apri('quiz')); }")
    lib = pg.evaluate("Stato.tutti('libro').find(x => !x.deleted && x.indice).nome")
    pg.locator('.voce-lista', has_text=lib).first.click(); pg.wait_for_selector('.qp .voce-lista')
    modi = pg.evaluate("[...document.querySelectorAll('.qp .voce-lista .voce-titolo')].map(e => e.textContent)")
    ok(modi == ['Dall’indice del libro', 'Scelgo io le pagine', 'Aggiungi PDF'], 'Crea → libro: foglio nuovo, solo i modi sul libro (%s)' % modi)
    ok(pg.locator('.foglio', has_text='Crea un quiz').count() == 0, 'Crea → libro: niente più «Crea un quiz» a 12 campi')
    pg.locator('.qp .voce-lista', has_text='Scelgo io le pagine').click()
    ok(pg.evaluate("document.querySelector('.qp select').selectedOptions[0].textContent") == lib, 'il libro scelto in Crea è già selezionato')
    # «Un argomento» chiede il titolo e apre lo stesso foglio, con la ricerca automatica nell'indice
    pg.evaluate("() => { document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove()); CreaQuiz.perArgomento('Membrane'); }")
    pg.wait_for_selector('.qp .voce-lista')
    au = pg.evaluate("[...document.querySelectorAll('.qp .voce-lista')].filter(b => b.textContent.startsWith('Automatica')).pop().textContent")
    ok('Parte1.pdf pp. 6–7' in au and pg.locator('.qp .voce-lista', has_text='Quiz già pronti').count() == 0, 'Crea → argomento: trova il capitolo nell’indice (%s)' % au)
    for w in (768, 1280):
        pg.set_viewport_size({'width': w, 'height': 900}); pg.wait_for_timeout(150)
        bb = pg.locator('.foglio').bounding_box()
        ok(bb is not None and bb['x'] >= 0 and bb['x'] + bb['width'] <= w, '%d px: il foglio sta nello schermo' % w)
    # T4 (04/12): «Parto dall'indice del libro» apre il Piano intelligente col libro della Biblioteca e crea un PIANO
    # (prima creava un corso in Studio → Corsi), con ogni argomento da una pagina all'altra (non solo la pagina d'inizio)
    pg.set_viewport_size({'width': 360, 'height': 800})
    prima = pg.evaluate("() => ({ corsi: Studio.pkStep().filter(p => p.proprio).length, piani: Studio.pkPiani().map(p => p.id) })")
    # D19: profilo già compilato (il questionario del primo piano ha il suo test, profilo_studio.py)
    pg.evaluate("() => { localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 })); document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove()); PianiAI.apri(true); }")
    sel = pg.locator('select[aria-label="Libro della Biblioteca del piano"]'); sel.wait_for()
    ok(sel.evaluate("s => s.selectedOptions[0].textContent") == lib, 'piano dal libro: il libro con l’indice è già scelto')
    fonti = pg.locator('.foglio input[placeholder^="PDF dalla Biblioteca"]').input_value()
    ok(fonti == pg.evaluate("Stato.tutti('libro').find(x => !x.deleted && x.indice).pdf[0].id"), 'piano dal libro: il PDF del libro è già nelle fonti (%s)' % fonti)
    ok(pg.evaluate("document.querySelector('.foglio').scrollWidth <= 360"), 'piano dal libro a 360 px: niente scorrimento orizzontale')
    # P1 (04/12): 6 campi in vista (libro, programma, materia, data, ore, giorni); il resto in «Avanzate», chiuso, senza perdere nulla.
    # 21/12 (SCOUT 15 punto 4): 7 con «Ordine» sotto la data (tetto della regola dei menu: 7)
    # 156: materia, libro e programma stanno nel blocco della materia; i giorni sono 7 interruttori di un solo campo
    vis = pg.evaluate("""(() => { const b = document.querySelector('.pai-base'), si = e => e.checkVisibility();   // checkVisibility: il contenuto di un details chiuso non è in vista
      return [...b.querySelectorAll('select, textarea, input:not([type=hidden]):not([type=file]):not([type=checkbox])')].filter(si).map(e => e.getAttribute('aria-label') || e.type).concat(b.querySelector('.pai-giorni') ? ['giorni'] : []); })()""")
    ok(len(vis) == 7 and 'Ordine dei materiali' in vis and pg.locator('.pai-base textarea[aria-label="Programma d’esame o syllabus"]').is_visible(), 'Crea piano: 7 campi in vista (tetto 7), Ordine e programma/syllabus tra questi (%s)' % vis)
    av = pg.evaluate("(() => { const d = document.querySelector('details.pai-avanzate'); return { chiuso: !d.open, testo: d.textContent }; })()")
    ok(av['chiuso'] and all(x in av['testo'] for x in ('Intensità', 'Partenza', 'Obiettivo', 'Dalle', 'Google Calendar', 'Unità dall’indice', 'Mappa gli argomenti')), 'Crea piano: Intensità, Partenza, Obiettivo, orari, Calendar, profondità e AI in «Avanzate» chiuso')
    liv = []
    for o in ('5', '2', '3'):
        pg.get_by_label('Ore al giorno').fill(o); liv.append(pg.evaluate("document.querySelector('details.pai-avanzate select').value"))
    ok(liv == ['3', '1', '2'], 'Crea piano: l’intensità segue le ore al giorno (5 h → 3, 2 h → 1, 3 h → 2: %s)' % liv)
    pg.evaluate("() => { const c = [...document.querySelectorAll('.foglio label')].find(l => /Mappa gli argomenti/.test(l.textContent)); if (c) c.querySelector('input').checked = false; }")
    pg.locator('.foglio button', has_text='Crea').last.click()
    pg.wait_for_function("(n) => Studio.pkPiani().length > n", arg=len(prima['piani']), timeout=30000)
    dopo = pg.evaluate("""(ids) => { const p = Studio.pkPiani().find(x => !ids.includes(x.id));
      return { corsi: Studio.pkStep().filter(x => x.proprio).length, origine: p.origine, unita: (p.unita || []).map(u => u.titolo + ' ' + (u.pagine || []).join('-')) }; }""", prima['piani'])
    ok(dopo['origine'] == 'ai_neuro' and dopo['corsi'] == prima['corsi'], 'piano dal libro: nasce tra i piani, nessun corso nuovo (%s)' % dopo)
    ok(dopo['unita'] == ['La glicolisi 5-5', 'Membrane 6-7', 'Altro 8-8'], 'piano dal libro: argomenti con le pagine da–a del PDF (%s)' % dopo['unita'])
    pg.wait_for_timeout(300)
    ok(pg.evaluate("(ids) => UI.studioVista === 'piano' && UI.studioPiano === Studio.pkPiani().find(x => !ids.includes(x.id)).id", prima['piani']) and pg.locator('.st-azioni').count() > 0,
       'dopo «Crea» si apre Studio → Piano sul piano nuovo, con il ⋯ delle voci (Quiz, Studia…; U-056) (simulazione studente 04/12)')
    ok(pg.evaluate("() => /PianiAI\\.apri\\(true\\)/.test(String(scegliPiano))"), '«＋ Crea piano» → «Parto dall’indice del libro» apre questo wizard')
    # T5: «Genera quiz in app» prende i PDF dal libro della Biblioteca, senza sceglierli di nuovo
    pg.evaluate("() => { document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove()); conStrumentiQuiz(async () => { await CodaQuiz.svuotaTutto(); CodaQuizUI.apri(); }); }")
    sel = pg.locator('select[aria-label="Libro della Biblioteca da cui generare il quiz"]'); sel.wait_for()
    ok(sel.evaluate("s => s.selectedOptions[0].textContent") == lib, 'coda: il libro della Biblioteca è già scelto come fonte')
    ok(not pg.locator('details.cq-senza').evaluate('d => d.open'), 'coda: testo e PDF dal dispositivo piegati in «Senza libro»')
    pg.evaluate("CodaQuizRunner.avanza = async () => ({ esito: 'vuoto' })")
    # U-085 (08/12): col piano scelto (qui il primo piano AI, preselezionato) i microstep a mano sono nascosti; prima `hidden` perdeva contro il CSS
    pg.locator('select[aria-label="Piano AI da cui prendere i microstep"]').select_option('')
    pg.locator('input[aria-label="Microstep di destinazione del quiz"]').fill('3.3.1')
    pg.get_by_role('button', name='Genera nella coda').click()
    pg.locator('section.card[data-coda-id]').first.wait_for(timeout=30000)
    r = pg.evaluate("""async () => { const l = Stato.tutti('libro').find(x => !x.deleted && x.indice), ls = await CodaQuiz.lista(CodaQuiz.accountAttuale());
      return { attesi: l.pdf.map(x => x.id), presi: ls.map(x => x.sorgente.id), pagine: ls.map(x => x.input.pagine.length) }; }""")
    ok(len(r['presi']) == 1 and r['presi'] == r['attesi'] and r['pagine'][0] > 0, 'coda: il lavoro legge il PDF del libro dalla Biblioteca (%s)' % r)
    pg.wait_for_timeout(600); pg.screenshot(path=os.path.join(os.path.dirname(__file__), '..', '..', 'scratchpad', 't4-piano-dal-libro-360.png'))
    # T12: il 📎 degli Appunti propone i libri della Biblioteca e inserisce solo le pagine scelte
    pg.evaluate("() => { document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove()); apriAppunto(undefined, {titolo: 'Appunto T12'}); }")
    pg.get_by_role('button', name='A mano').first.click()
    voce_penna(pg, 'Inserisci PDF')
    pg.locator('dialog .dialogo button', has_text=lib).first.click()
    pg.locator('dialog .dialogo input').fill('6-7'); pg.get_by_role('button', name='Inserisci', exact=True).click()
    pg.wait_for_function("() => ([...document.querySelectorAll('textarea')].some(t => t.value.includes('### Pagina 7')))", timeout=30000)
    tx = pg.evaluate("[...document.querySelectorAll('textarea')].map(t => t.value).join(' ')")
    ok('### Pagina 6' in tx and '### Pagina 5' not in tx and 'glicolisi' in tx, 'Appunti → libro della Biblioteca: solo le pagine 6–7 del PDF')
    # T9: il foglio d'importazione ha lo stesso nome della voce in «Crea»
    pg.evaluate("() => { document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove()); conImportaQuiz(() => ImportaQuiz.apri()); }")
    ok(pg.locator('.foglio', has_text='Quiz già pronti su Drive').count() == 1, 'Importa: titolo «Quiz già pronti su Drive», senza emoji')
    b.close()
srv.shutdown()
if err: print('\n'.join('FAIL ' + e for e in err)); raise SystemExit(1)
print('TUTTO OK')
