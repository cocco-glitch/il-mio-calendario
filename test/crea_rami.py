"""N75.1 e N74 (31/12/2026, schizzo approvato dall'utente): «Crea» del layout nuovo (07-rami11crea.ts, pezzo crea-rami.js).
- C1 la prima volta: Quiz acceso, Flashcard spento, due voci grandi, «Altri modi» chiuso; almeno uno dei due tasti resta acceso; l'ultima scelta si ritrova dopo la ricarica;
- C2 DOV'ERA / DOVE VA: ogni strada del foglio di prima («Tutti i modi», «Cosa vuoi creare?») si apre ancora, dal suo posto nuovo;
- C3 un argomento: dalla lista per giorno, «Prepara» consegna alla coda proprio quell'argomento, con flashcard e quantità scelte; C4 domande pronte: «Fai il quiz» parte, le flashcard nascono senza AI;
- C5 senza pagine: i capitoli più vicini, il tocco porta alla conferma; C6 senza piani; C7 a layout spento i fogli di sempre e il pezzo nuovo mai chiesto;
- C8 44 px, niente tagliato né fuori: 320, 360, 820 px, due temi, testo normale e grande. Servizi simulati: CodaQuizUI.apri (si legge che cosa riceve), l'AI (mock_cervello, C9: le flashcard anche da un appunto e da un capitolo); rete chiusa."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete
from comune_ricalcola import CREA
from mock_cervello import MOCK_CERVELLO
srv, BASE = servi(); err = []; FOTO = os.environ.get('FOTO')
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
SEMINA = """async () => { const s = r => Stato.salva({ updatedAt: 0, ...r }, true); s({ id: 'mat-BIO', type: 'materia', codice: 'BIO', nome: 'Biologia' });
  s({ id: 'lib-b', type: 'libro', nome: 'Biologia, volume 1', materia: 'BIO', fonte: 'auto', pdf: [{ nome: 'bio.pdf', id: 'pdfB', pagine: 200 }], mappa: { fonte: 'auto-etichette', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 200, stampDa: 1 }] },
    indice: [['1 La cellula', 12], ['2 La membrana plasmatica', 41], ['3 DNA e RNA', 59], ['4 La sintesi proteica', 89], ['5 Il ciclo di Krebs e l’ATP', 119]].map(([capitolo, pagina]) => ({ capitolo, pagina })) });
  const p = JSON.parse(JSON.stringify(P())), T = [['La membrana plasmatica', 41, 58], ['Trasporto attivo', 52, 58], ['DNA e RNA', 59, 88], ['Ripasso: RNA e ATP'], ['La sintesi proteica', 89, 112], ['La cellula', 12, 40]];
  p.unita.forEach((u, i) => { u.titolo = T[i][0]; if (T[i][1]) { u.fileId = 'pdfB'; u.nomeFile = 'bio.pdf'; u.pagine = [T[i][1], T[i][2]]; } }); p.giorni.forEach(g => g.voci.forEach(v => { const u = p.unita.find(x => x.uid === v.uid); if (u) v.t = u.titolo; })); PianiAI.salvaPiano(p);
  s({ id: 'ap-1', type: 'appunto', titolo: 'Osmosi', testo: 'L’acqua passa la membrana.' }); s({ id: 'mp-1', type: 'mappa', titolo: 'Cellula', nodi: [{ id: 'a', padre: null, t: 'Cellula' }, { id: 'b', padre: 'a', t: 'Nucleo' }, { id: 'c', padre: 'a', t: 'Membrana' }] });
  quiz('U6', 8, 0); await Stato.scritto(); }"""
STATO = """() => { const d = [...document.querySelectorAll('dialog[open]')].pop(); if (!d) return null; const v = e => e.getBoundingClientRect().height > 0;
  return { tit: d.querySelector('.foglio-titolo')?.textContent, righe: [...d.querySelectorAll('.cr-r')].filter(v).map(e => e.querySelector('b').textContent), acceso: [...d.querySelectorAll('.cr-cosa button')].map(e => e.getAttribute('aria-pressed') === 'true'), testo: d.querySelector('.foglio-corpo').innerText }; }"""
MALE = """() => { const d = [...document.querySelectorAll('dialog[open]')].pop(), o = [], z = d.querySelector('.foglio').getBoundingClientRect(); for (const e of d.querySelectorAll('.cr *')) { const b = e.getBoundingClientRect(); if (!b.width || !b.height) continue;
  if (e.matches('button, select, summary') && (b.height < 43.5 || b.width < 43.5)) o.push('piccolo ' + e.textContent.slice(0, 30) + ' ' + Math.round(b.height)); if (b.right > z.right + 1 || b.left < z.left - 1) o.push('fuori ' + e.className + ' ' + e.textContent.slice(0, 20));
  if (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline' && !e.matches('select')) o.push('tagliato ' + e.textContent.slice(0, 30)); } for (const e of d.querySelectorAll('.cr-cosa button')) { const r = document.createRange(); r.selectNodeContents(e.lastChild); if (r.getClientRects().length > 1) o.push('parola spezzata ' + e.textContent); } return o; }"""
CHIUDI = "() => document.querySelectorAll('dialog[open]').forEach(d => d.close())"
with sync_playwright() as p:
    b = p.chromium.launch(); chiesti = []
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce', device_scale_factor=2 if FOTO else 1); chiudi_rete(ctx, forza=True)
    ctx.add_init_script(MOCK_CERVELLO); g = ctx.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.on('request', lambda r: chiesti.append(r.url.split('?')[0].split('/')[-1]))
    g.clock.install(time='2027-01-11T09:20:00+01:00'); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar')
    corpo = lambda: g.locator('dialog[open]').last
    def foto(n):
        if FOTO: g.screenshot(path=os.path.join(FOTO, n + '.png'))
    def riga(t): corpo().locator('.cr-r', has=g.locator('b', has_text=t)).first.click()
    def altri():   # chi ha creato da lì lo ritrova aperto (C15)
        if corpo().locator('.cr-alt').get_attribute('aria-expanded') == 'false': riga('Altri modi')
    def titolo(t): g.wait_for_function("t => [...document.querySelectorAll('dialog[open] .foglio-titolo')].pop()?.textContent === t", arg=t)
    g.evaluate(CREA, ['BIO', 'Biologia', 6, 16, {'gradino': 1}, 'ai-r1']); g.evaluate(SEMINA)

    # C7: layout spento
    g.evaluate("() => apriCrea()"); titolo('Crea'); t = g.evaluate(STATO); ok('Cosa vuoi creare?' in t['testo'] and 'Mappa' in t['testo'], 'C7 spento: «Crea» è il foglio di sempre', t); g.evaluate(CHIUDI)
    g.evaluate("() => CreaQuiz.dalPiano(P(), V('U1')[0])"); corpo().locator('text=Dall’indice del libro').wait_for(); t = g.evaluate(STATO)['testo']; ok('Crea nuove domande' in t and 'Aggiungi PDF' in t, 'C7 spento: «Quiz» di una voce, i modi di sempre', t); g.evaluate(CHIUDI)
    g.evaluate("() => CreaQuiz.dalPiano(P(), V('U6')[0])"); corpo().locator('text=Domande: 8').first.wait_for(); ok('Pronti' in g.evaluate(STATO)['testo'], 'C7 spento: i quiz pronti in cima'); g.evaluate(CHIUDI)
    ok('crea-rami.js' not in chiesti, 'C7 spento: crea-rami.js mai chiesto')

    g.evaluate("async () => { await caricaChunk('rami.js', () => typeof Rami !== 'undefined'); localStorage.setItem('imc-rami', '1'); vai('studio'); await caricaStrumentiQuiz(); window.__coda = []; CodaQuizUI.apri = o => { __coda.push(o); }; }")
    # C1
    g.evaluate("() => apriCrea('quiz')"); titolo('Crea'); g.wait_for_function("() => /Oggi: /.test(document.querySelector('dialog[open] .cr').innerText)"); t = g.evaluate(STATO); foto('1-crea')
    ok(t['acceso'] == [True, False] and t['righe'] == ['Prepara la giornata', 'Un argomento del piano', 'Altri modi'], 'C1 la prima volta: solo Quiz, due voci, «Altri modi» chiuso', t)
    corpo().locator('[data-cosa=quiz]').click(); ok(g.evaluate(STATO)['acceso'] == [True, False], 'C1 almeno uno resta acceso')
    corpo().locator('[data-cosa=carte]').click(); corpo().locator('[data-cosa=quiz]').click(); ok(g.evaluate(STATO)['acceso'] == [False, True], 'C1 solo Flashcard si può')
    altri(); foto('2-altri'); t = g.evaluate(STATO); ok(t['righe'][3:] == ['Un capitolo', 'Pagine scelte da me', 'Un appunto o una mappa', 'Domande scritte da me', 'Un quiz già pronto'] and 'Quante domande' in t['testo'], 'C2 «Altri modi»: sei strade', t)
    # C3
    riga('Un argomento del piano'); titolo('Un argomento'); corpo().locator('.cr-g').first.wait_for(); foto('3-argomenti'); t = g.evaluate(STATO); ok('Oggi' in t['testo'] and 'La membrana plasmatica' in t['righe'], 'C3 la lista per giorno', t)
    riga('La membrana plasmatica'); titolo('Crea'); foto('4-uno'); t = g.evaluate(STATO); ok('Flashcard dalle domande' in t['testo'] and 'le ritrovi nei quiz' in t['testo'], 'C3 solo Flashcard: detto che nascono dalle domande', t)
    corpo().locator('[data-cosa=quiz]').click(); ok('domande, più le flashcard' in g.evaluate(STATO)['testo'], 'C3 il conto segue i tasti')
    corpo().locator('.cr-st summary').click(); ok('richieste all’AI' in g.evaluate(STATO)['testo'], 'C3 «Quanto consuma»: la stima a un tocco'); corpo().locator('.cr-st summary').click(); prima = g.evaluate(STATO)['testo']
    altri(); corpo().locator('#cr-q').select_option('3'); ok(g.evaluate(STATO)['testo'] != prima, 'C3 «Tante» cambia il conto'); corpo().get_by_role('button', name='Genera', exact=True).click(); g.wait_for_function("() => __coda.length && !document.querySelector('dialog[open]')")
    t = g.evaluate("() => __coda"); ok(t == [{'pianoId': 'ai-r1', 'unita': ['U1'], 'carte': True, 'intensita': '3'}] and g.evaluate(STATO) is None, 'C3 «Genera»: alla coda va quell’argomento', t)
    # C4
    apri = lambda u: (g.evaluate("u => CreaQuiz.dalPiano(P(), V(u)[0])", u), corpo().locator('.cr-arg').wait_for())
    # C13 un quiz fatto a parte, più corto del necessario: non si finge di completarlo, la coda ne farebbe 25 da capo
    apri('U6'); t = g.evaluate(STATO)['testo']; corpo().locator('.cr-pronti .voce-lista').first.wait_for(); ok('da aggiungere' not in t and 'Hai già un quiz di 8 domande su «La cellula»: questo ne crea uno nuovo.' in t and corpo().get_by_role('button', name='Genera', exact=True).is_visible() and corpo().locator('.cr-pronti .voce-lista').first.is_visible(), 'C13 quiz a parte da 8: «Genera» il conto intero, quello resta a un tocco', t); g.evaluate(CHIUDI)
    g.evaluate("async () => { quiz('U6', 5, 0, 'qc-U6b'); await Stato.scritto(); }"); apri('U6'); t = g.evaluate(STATO)['testo']; ok('Hai già 2 quiz su «La cellula»: questo ne crea uno nuovo.' in t, 'C13 due quiz a parte: detto al plurale, senza un numero falso', t); g.evaluate(CHIUDI); g.evaluate("async () => { await Stato.elimina('qc-U6b'); }")
    g.evaluate("async () => { await Stato.salva({ ...Stato.prendi('qc-U6'), codaId: 'x' }); }")
    # C11 meno domande del necessario (N78): il conto dice quante ne mancano, «Completa» le aggiunge, il quiz pronto resta a un tocco
    apri('U6'); foto('5-da-completare'); t = g.evaluate(STATO)['testo']; nec = g.evaluate("() => PreparaGiornata.corti('ai-r1').then(s => [s.has('U6'), PianificazioneQuiz.calcola({ modalita: 'auto', intensita: 2, microstep: PianificazioneQuiz.daPianoAI(P()).filter(u => u.micro.id === 'U6').map(u => u.micro) }).totale])")
    ok(nec[0] and '%d domande da aggiungere, più le flashcard' % (nec[1] - 8) in t and 'Ora sono 8 su %d.' % nec[1] in t, 'C11 8 domande su %d: il conto delle mancanti' % nec[1], t); corpo().locator('.cr-pronti .voce-lista').first.wait_for(); ok(corpo().locator('.cr-pronti .voce-lista').first.is_visible(), 'C11 il quiz da 8 si può già fare')
    corpo().get_by_role('button', name='Completa', exact=True).click(); g.wait_for_function("() => __coda.length === 2 && !document.querySelector('dialog[open]')"); t = g.evaluate("() => __coda[1]"); ok(t == {'pianoId': 'ai-r1', 'unita': ['U6'], 'carte': True, 'intensita': '2'}, 'C11 «Completa»: alla coda lo stesso argomento', t)
    # C12 domande arrivate da un altro dispositivo mentre il foglio è aperto: non si paga due volte
    apri('U6'); g.evaluate("() => { CodaQuizUI.puoPartire = async () => { const q = Stato.tutti('qcreato').find(x => x.domande.length === 8), d = q.domande; await Stato.salva({ ...q, domande: Array.from({ length: %d }, (_, i) => ({ ...d[i %% 8], id: i < 8 ? d[i].id : d[i %% 8].id + '-' + i, q: d[i %% 8].q + (i < 8 ? '' : ' ' + i) })) }); return true; }; }" % nec[1])
    corpo().get_by_role('button', name='Completa', exact=True).click(); corpo().get_by_role('button', name='Prepara le flashcard').wait_for(); ok(len(g.evaluate("() => __coda")) == 2, 'C12 arrivate con la sincronizzazione: niente coda, il conto si aggiorna'); g.evaluate(CHIUDI)
    apri('U6'); foto('5-pronte'); t = g.evaluate(STATO); ok('%d domande pronte, più le flashcard' % nec[1] in t['testo'] and 'non consumano token' in t['testo'] and 'Biologia, volume 1, pp. 12–40' in t['testo'], 'C4 domande pronte e Flashcard: 0 token, detto, col nome del libro', t)
    n = "() => Carte.voci().filter(v => v.c.mazzo === mazzoPiano('ai-r1', 'U6')).length"; prima = g.evaluate(n); corpo().get_by_role('button', name='Prepara le flashcard').click(); g.wait_for_function("n => (%s)() > n" % n, arg=prima)
    ok(prima == 0 and len(g.evaluate("() => __coda")) == 2, 'C4 le flashcard nascono dalle domande pronte, niente coda (%d)' % g.evaluate(n))
    ok(corpo().locator('.cr-pronti .voce-lista').first.is_visible(), 'C4 con Flashcard acceso il quiz pronto resta a un tocco')
    corpo().locator('[data-cosa=carte]').click(); corpo().get_by_role('button', name='Fai il quiz').click(); g.wait_for_selector('.visore .qz'); ok(g.evaluate("() => !document.querySelector('dialog[open] .cr')"), 'C4 «Fai il quiz»: parte il quiz, il foglio si chiude')
    g.evaluate("() => history.back()"); g.evaluate("() => document.querySelectorAll('.visore').forEach(x => x.remove())"); g.evaluate(CHIUDI)
    # C5
    apri('U4'); corpo().locator('.cr-arg .cr-r').first.wait_for(); foto('6-senza-pagine'); t = g.evaluate(STATO); ok('Non so in quali pagine sta' in t['testo'] and t['righe'][0] in ('3 DNA e RNA', '5 Il ciclo di Krebs e l’ATP'), 'C5 senza pagine: i capitoli più vicini', t)
    corpo().locator('.cr-arg .cr-r').first.click(); corpo().get_by_role('button', name='Genera il quiz').or_(corpo().get_by_role('button', name='Le scrivo io')).first.wait_for(); foto('7-conferma'); t = g.evaluate(STATO)['testo']; ok('bio.pdf pp. ' in t and 'Tutti i modi' not in t, 'C5 il tocco porta alla conferma, con le pagine', t)
    corpo().get_by_role('button', name='‹ Indietro').click(); corpo().locator('.qp-indice').first.wait_for(); corpo().get_by_role('button', name='‹ Indietro').click(); corpo().locator('.cr-arg').wait_for(); ok('RNA e ATP' in g.evaluate(STATO)['testo'], 'C5 «Indietro» torna all’indice e poi all’argomento'); g.evaluate(CHIUDI)
    # C2 dov'era / dove va
    def strada(nome, attesa, atteso):
        g.evaluate("() => apriCrea('quiz')"); titolo('Crea'); altri(); riga(nome); corpo().locator(attesa).first.wait_for(); t = g.evaluate("() => [...document.querySelectorAll('dialog[open]')].pop().innerText"); foto('8-' + nome[:12].replace(' ', '-')); ok(all(x in t for x in atteso), 'C2 «%s»' % nome, t[:400]); g.evaluate(CHIUDI)
    strada('Un capitolo', '.qp-indice', ['Un capitolo', 'La sintesi proteica', 'pp. 89–118']); strada('Pagine scelte da me', 'input[aria-label="Dalla pagina"]', ['Pagine scelte da me', 'Libro', 'Alla pagina'])
    strada('Un appunto o una mappa', '.cr-l', ['Osmosi', 'Cellula']); strada('Domande scritte da me', 'textarea', ['Scrivi o importa domande', 'Titolo']); strada('Un quiz già pronto', '.foglio-corpo button', ['Quiz già pronti su Drive', 'Scegli file'])
    # aggiungi un PDF: ultima voce nella scelta del libro
    g.evaluate("() => apriCrea('quiz')"); titolo('Crea'); altri(); riga('Un capitolo'); corpo().locator('.qp-indice').first.wait_for(); corpo().locator('.riga select').first.select_option('+'); corpo().get_by_role('button', name='Dal dispositivo').wait_for(); ok('Da Drive' in g.evaluate(STATO)['testo'], 'C2 «Aggiungi un PDF…» nella scelta del libro'); g.evaluate(CHIUDI)
    g.evaluate("() => apriCrea()"); titolo('Crea'); t = g.evaluate(STATO)['testo']; ok('Cosa vuoi creare?' in t and all(x in t for x in ('Quiz', 'Flashcard', 'Appunti', 'Mappa')), 'C2 «+»: resta l’elenco di sempre', t)
    corpo().locator('.voce-lista', has_text='Flashcard').click(); t = g.evaluate(STATO)['testo']; ok(all(x in t for x in ('Osmosi', 'Un concetto per carta', 'Le scrivo io', 'Da file', 'cambia')), 'C2 «+» › Flashcard: le quattro fonti di sempre', t)
    corpo().locator('.crea-indietro').click(); corpo().locator('.voce-lista', has_text='Quiz').click(); corpo().locator('.cr-cosa').wait_for(); ok(g.evaluate("() => document.querySelectorAll('dialog[open]').length") == 1, 'C2 «+» › Quiz: il foglio nuovo, uno solo aperto'); g.evaluate(CHIUDI)
    g.evaluate("() => apriCrea('quiz')"); titolo('Crea'); riga('Prepara la giornata'); titolo('Prepara la giornata'); foto('9-giornata'); ok('Oggi' in g.evaluate(STATO)['testo'], 'C2 «Prepara la giornata» apre la giornata')
    # C10 la giornata: gli stessi due tasti con la stessa memoria, piede basso, la quantità resta
    due = corpo().locator('.gg-riep').inner_text(); alto = corpo().locator('.gg-piede').evaluate('e => e.offsetHeight'); prima = g.evaluate(STATO)['acceso']
    corpo().locator('[data-cosa=carte]').click(); dopo = corpo().locator('.gg-riep').inner_text(); memoria = g.evaluate("() => localStorage.getItem('imc-crea')")
    ok(prima[0] and ('flashcard' in due) == prima[1] and ('flashcard' in dopo) != prima[1] and (memoria == 'due') != prima[1], 'C10 giornata: Flashcard in alto cambia il conto e resta', [due, dopo, memoria])
    ok(alto <= 130 and corpo().locator('.gg [aria-label="Quante domande"]').is_visible() and corpo().locator('[data-carte]').count() == 0, 'C10 piede basso, «Quante domande» c’è, la casella vecchia no', alto)
    corpo().locator('[data-cosa=carte]').click(); g.evaluate(CHIUDI)
    g.evaluate("() => apriCrea('quiz')"); titolo('Crea'); altri(); riga('Un capitolo'); corpo().locator('.qp-indice').first.wait_for(); corpo().locator('input[type=search]').fill('come si fanno le proteine: sintesi'); t = corpo().locator('.qp-indice .voce-titolo').all_inner_texts(); ok(t[:1] == ['4 La sintesi proteica'], 'C2 un argomento scritto a parole mie: il capitolo più vicino', t); corpo().locator('input[type=search]').fill('zzz'); ok('Nessun capitolo con queste parole.' in g.evaluate(STATO)['testo'], 'C2 parole che non ci sono: detto'); g.evaluate(CHIUDI)
    # C15 più libri: tutti a vista, l'ultimo usato in testa la volta dopo; «Altri modi» si ritrova aperto da chi crea da lì
    g.evaluate("async () => { Stato.salva({ id: 'mat-CHI', type: 'materia', codice: 'CHI', nome: 'Chimica' }, true); Stato.salva({ id: 'lib-c', type: 'libro', updatedAt: 0, nome: 'Chimica generale', materia: 'CHI', fonte: 'auto', pdf: [{ nome: 'chi.pdf', id: 'pdfC', pagine: 90 }], mappa: { fonte: 'auto-etichette', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 90, stampDa: 1 }] }, indice: [{ capitolo: '1 Gli atomi', pagina: 5 }, { capitolo: '2 I legami', pagina: 30 }] }, true); await Stato.scritto(); localStorage.removeItem('imc-crea-altri'); localStorage.removeItem('imc-crea-libro'); }")
    g.evaluate("() => apriCrea('quiz')"); titolo('Crea'); chiuso = 'Un capitolo' not in g.evaluate(STATO)['righe']; altri(); riga('Un capitolo'); libro = corpo().locator('[aria-label="Libro"] .chip'); libro.first.wait_for(); foto('11-libri')
    t = libro.all_inner_texts(); altro = libro.filter(has_text='Chimica' if 'Biologia' in corpo().locator('.chip.attivo').inner_text() else 'Biologia'); nome = altro.inner_text(); altro.click(); primo = corpo().locator('.qp-indice .voce-titolo').first.inner_text()
    ok(chiuso and len(t) == 3 and t[-1] == 'Aggiungi un PDF…' and primo == ('1 Gli atomi' if 'Chimica' in nome else '1 La cellula'), 'C15 i libri a vista: uno si sceglie con un tocco', [t, primo]); corpo().locator('.qp-indice .voce-lista').first.click(); corpo().get_by_role('button', name='‹ Indietro').wait_for(); g.evaluate(CHIUDI)
    g.evaluate("() => apriCrea('quiz')"); titolo('Crea'); aperto = 'Un capitolo' in g.evaluate(STATO)['righe']; riga('Un capitolo'); libro.first.wait_for(); ok(aperto and corpo().locator('.chip.attivo').inner_text() == nome, 'C15 la volta dopo: «Altri modi» aperto e lo stesso libro'); g.evaluate(CHIUDI)
    g.evaluate("() => apriCrea('quiz')"); titolo('Crea'); riga('Altri modi'); g.evaluate(CHIUDI); g.evaluate("() => apriCrea('quiz')"); titolo('Crea'); ok('Un capitolo' not in g.evaluate(STATO)['righe'], 'C15 chiuso a mano: resta chiuso'); g.evaluate(CHIUDI)
    # C9 le flashcard fuori dalla coda
    FINTO = "() => { IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48)); const m = mockCervello({}); IA.chiedi = async (a, fase, o) => { const x = await m(a, { ...(o || {}), fase }); for (const [i, d] of (x.j.domande || []).entries()) if (i % 2 === 0 && d.q) d.q = d.q.replace(/^Quale affermazione su (.*?)( risulta| è|\\?).*$/, 'Che cosa indica $1 nel brano?'); return x; }; }"
    g.evaluate("() => { IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48)); const m = mockCervello({}); IA.chiedi = async (a, fase, o) => { const x = await m(a, { ...(o || {}), fase }); for (const [i, d] of (x.j.domande || []).entries()) if (i % 2 === 0 && d.q) d.q = d.q.replace(/^Quale affermazione su (.*?)( risulta| è|\\?).*$/, 'Che cosa indica $1 nel brano?'); return x; }; Stato.salva({ ...Stato.prendi('ap-1'), testo: 'La membrana plasmatica è formata da un doppio strato di fosfolipidi con proteine integrali. Il trasporto attivo primario usa ATP per spostare ioni contro gradiente. La diffusione facilitata usa proteine canale senza consumo diretto di energia.' }, true); }")
    MAZZO = "() => { const q = Stato.tutti('qcreato').find(x => x.titolo === 'Osmosi'), m = q && Stato.prendi('mz-' + q.id); return q ? [q.domande.length, m ? Carte.voci().filter(v => v.c.mazzo === m.id).length : 0] : null; }"
    for acceso in (False, True):
        g.evaluate("() => apriCrea('quiz')"); titolo('Crea')
        if acceso: corpo().locator('[data-cosa=carte]').click()
        altri(); riga('Un appunto o una mappa'); riga('Osmosi'); g.wait_for_function("() => /— Apri/.test(document.querySelector('.audio-pillola')?.innerText || '')", timeout=40000)
        if acceso: g.wait_for_function("() => (%s)()?.[1] > 0" % MAZZO, timeout=15000)
        t = g.evaluate(MAZZO); ok(t and t[0] > 0 and (t[1] > 0) == acceso, 'C9 da un appunto, Flashcard %s: %s' % ('acceso' if acceso else 'spento', t), t)
        g.evaluate("() => { document.querySelectorAll('.audio-pillola').forEach(x => x.remove()); const q = Stato.tutti('qcreato').find(x => x.titolo === 'Osmosi'); Stato.elimina(q.id); }")
    # C17 domande che senza le loro opzioni non stanno in piedi (regola di FineQuiz.daPronte, IT e EN): nessun tasto che non può fare niente
    g.evaluate("""async () => { await Stato.salva({ id: 'qc-U5', type: 'qcreato', updatedAt: 0, titolo: 'q', materia: 'x', creato: new Date().toISOString(), pianoId: 'ai-r1', uid: 'U5', domande: Array.from({ length: 40 }, (_, i) => ({ id: 'qc-U5-' + i, sk: 'qc-U5', t: 'mcq', lv: 'Comprensione', q: (i % 2 ? 'Which of the following statements is true? ' : 'Quale affermazione è corretta? ') + i, o: ['a' + i, 'b', 'c', 'd'], e: ['x', 'y', 'z', 'w'] })) }, true); await Stato.scritto(); }""")
    NIENTE = 'Da queste domande non nascono flashcard: hanno senso solo con le loro opzioni.'; tasto = lambda k: corpo().locator('[data-cosa=%s]' % k).click(); bottoni = lambda: corpo().locator('.cr-arg .btn').all_inner_texts()
    acceso = lambda: g.evaluate(STATO)['acceso']
    apri('U5'); t = g.evaluate(STATO); ok(acceso() == [True, True] and bottoni() == ['Fai il quiz'] and NIENTE in t['testo'] and 'più le flashcard' not in t['testo'], 'C17 tutti e due accesi, zero carte possibili: resta «Fai il quiz», detto perché', [bottoni(), t])
    tasto('quiz'); t = g.evaluate(STATO); ok(acceso() == [False, True] and bottoni() == [] and NIENTE in t['testo'], 'C17 solo Flashcard: la frase al posto del tasto', [bottoni(), t]); ok(corpo().locator('.cr-pronti .voce-lista').first.is_visible(), 'C17 il quiz pronto resta a un tocco')
    tasto('quiz'); corpo().get_by_role('button', name='Fai il quiz').click(); g.wait_for_selector('.visore .qz'); ok(len(g.evaluate("() => Carte.voci().filter(v => v.c.mazzo === mazzoPiano('ai-r1', 'U5'))")) == 0, 'C17 «Fai il quiz» fa il quiz, nessun mazzo vuoto')
    g.evaluate("async () => { document.querySelector('.visore')?.remove(); await Stato.elimina('qc-U5'); }"); g.evaluate(CHIUDI)
    # C16 l'app si chiude mentre genera: alla ripresa nascono anche le flashcard (la scelta sta nella richiesta salvata col quiz)
    g.evaluate("() => { window.__buono = IA.chiedi; IA.chiedi = () => new Promise(() => { window.__fermo = true; }); }"); g.evaluate("() => apriCrea('quiz')"); titolo('Crea'); acceso = g.evaluate(STATO)['acceso']; altri(); riga('Un appunto o una mappa'); riga('Osmosi'); g.wait_for_function("() => window.__fermo")
    g.evaluate("async () => { IA.impostaChiave('groq', ''); await Stato.scritto(); }"); g.reload(); g.wait_for_selector('.tabbar'); g.wait_for_function("() => typeof Rami !== 'undefined'"); g.evaluate("() => Studio.pronto()"); meta = g.evaluate(MAZZO)
    g.evaluate(FINTO); g.evaluate("() => CreaQuiz.riprendiInterrotte()"); g.wait_for_function("() => (%s)()?.[1] > 0" % MAZZO, timeout=40000); t = g.evaluate(MAZZO); ok(acceso[1] and meta == [0, 0] and t[0] > 0 and t[1] > 0, 'C16 chiusa a metà e ripresa: quiz e flashcard %s' % t, [acceso, meta, t])
    g.evaluate("() => { document.querySelectorAll('.audio-pillola').forEach(x => x.remove()); window.V = u => Studio.pkPiani().find(p => p.id === 'ai-r1').giorni.flatMap(g => g.voci).filter(v => v.uid === u && !v.isRipassoFSRS); window.P = () => Studio.pkPiani().find(p => p.id === 'ai-r1'); }")
    apri('U4'); corpo().locator('.cr-arg .cr-r').first.click(); corpo().get_by_role('button', name='Genera il quiz').wait_for(); foto('7-conferma'); t = g.evaluate(STATO); ok(t['acceso'] == [True, True] and 'Di cui Collegamento' in t['testo'] and 'Di cui con calcolo' in t['testo'], 'C9 alla conferma: i due tasti e le domande speciali', t); g.evaluate(CHIUDI)
    g.evaluate("() => { IA.impostaChiave('groq', ''); }"); g.evaluate("() => apriCrea('quiz')"); titolo('Crea'); corpo().locator('[data-cosa=carte]').click(); g.evaluate(CHIUDI)
    # C1 memoria
    g.evaluate("() => apriCrea('quiz')"); titolo('Crea'); corpo().locator('[data-cosa=carte]').click(); g.reload(); g.wait_for_selector('.tabbar'); g.wait_for_function("() => typeof Rami !== 'undefined'"); g.evaluate("() => Studio.pronto()"); g.evaluate("() => apriCrea('quiz')"); titolo('Crea'); ok(g.evaluate(STATO)['acceso'] == [True, True], 'C1 dopo la ricarica resta l’ultima scelta'); g.evaluate(CHIUDI)
    # C14 dopo la ricarica, da una voce del piano: crea.js non è mai arrivato e gli appunti si aprono lo stesso
    g.evaluate(CHIUDI); g.reload(); g.wait_for_selector('.tabbar'); g.wait_for_function("() => typeof Rami !== 'undefined'"); g.evaluate("() => Studio.pronto()"); g.evaluate("() => { const p = Studio.pkPiani().find(p => p.id === 'ai-r1'); CreaQuiz.dalPiano(p, p.giorni.flatMap(g => g.voci).find(v => v.uid === 'U1' && !v.isRipassoFSRS)); }")
    corpo().locator('.cr-arg').wait_for(); senza = g.evaluate("() => typeof Crea === 'undefined'"); altri(); riga('Un appunto o una mappa'); titolo('Un appunto o una mappa'); ok(senza and 'Osmosi' in g.evaluate(STATO)['testo'], 'C14 appunti da una voce del piano, senza crea.js già caricato', senza); g.evaluate(CHIUDI)
    # C8
    male, n = [], 0; g.evaluate("() => { window.V = u => Studio.pkPiani().find(p => p.id === 'ai-r1').giorni.flatMap(g => g.voci).filter(v => v.uid === u && !v.isRipassoFSRS); window.P = () => Studio.pkPiani().find(p => p.id === 'ai-r1'); }")
    for w, sc in ((320, 1), (320, 1.3), (360, 1), (360, 1.3), (820, 1)):
        for tema in ('chiaro', 'scuro'):
            g.set_viewport_size({'width': w, 'height': 780}); g.evaluate("([t, s]) => { Stato.salva({ ...imp(), tema: t, scala: s }); applicaTema(); }", [tema, sc])
            for nome in ('crea', 'lista', 'U1', 'U4', 'U6'):
                if nome in ('crea', 'lista'): g.evaluate("() => apriCrea('quiz')"); titolo('Crea'); altri() if nome == 'crea' else riga('Un argomento del piano'); corpo().locator('.cr-g .cr-r' if nome == 'lista' else '#cr-q').first.wait_for()
                else: apri(nome); corpo().locator('.cr-arg .btn, .cr-arg .cr-r').first.wait_for()
                n += 1; male += ['%d x%s %s %s: %s' % (w, sc, tema, nome, x) for x in g.evaluate(MALE)]; foto('m-%d-%s-%s-%s' % (w, sc, tema, nome)); g.evaluate(CHIUDI)
    ok(n == 50 and not male, 'C8 cinquanta schermate: 44 px, niente tagliato né fuori', [n, len(male), male[:6]])
    # C6
    g.evaluate("async () => { for (const p of Studio.pkPiani()) await Stato.elimina('pk-' + p.id); disegna(); }"); g.wait_for_function("() => !Studio.pkPiani().some(p => PianiAI.eAI(p))"); g.evaluate("() => apriCrea('quiz')"); titolo('Crea'); foto('10-senza-piano'); t = g.evaluate(STATO)['righe']; ok(t[:3] == ['Un capitolo', 'Crea un piano', 'Altri modi'] and t.count('Un capitolo') == 1, 'C6 senza piani: un capitolo, o crea un piano', t)
    ok(not err, 'nessun errore JS', err)
    b.close(); srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); sys.exit(bool(err))
