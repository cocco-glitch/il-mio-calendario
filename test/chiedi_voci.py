"""23/12/2026 (revisione completa di «Chiedi a Wind»): le voci dell'elenco che nessun test provava. Stessa pagina finta di chiedi_barra.py (chiedi_comune.py).
3 Wind spento; 5 la freccia; 6 campo vuoto; 7 domanda troppo lunga; 11 tasto Tab e lettore di schermo; 13, 15, 16, 19, 22, 23, 49 gli esiti a schermo; 34 app in secondo piano o
ricaricata; 36 e 37 la voce che rispiega o che si guasta; N83 il numero dello studente e il riquadro che non cita il libro; 42 mazzo eliminato; 44 che cosa finisce in appunto e carta; 52 il file a richiesta che non arriva; 53 due schede; 56 iPad in verticale.
Uso: python3 test/chiedi_voci.py"""
from chiedi_comune import *

PRONTA = "() => { const r = document.querySelector('.lz-risp'); return r && !r.hidden && !r.querySelector('.scheletro'); }"
FUOCO = "() => { const a = document.activeElement; return a.getAttribute('aria-label') || a.textContent.trim() || a.className; }"
CARTE = "() => Stato.tutti('carta').map(c => c.f).sort()"
NOTE = "() => Stato.tutti('appunto').filter(a => a.titolo.startsWith('Domande a Wind')).map(a => a.testo)"
def risposta(pg, q, *ris):
    chiedi(pg, q, *ris); pg.wait_for_function(PRONTA); return pg.locator(RISP).inner_text().replace('\n', ' ')
def az(pg, t): return pg.locator('.lz-azioni .btn', has_text=t)
def apri(ctx, url, dopo=METTI):
    pg = ctx.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e))); pg.goto(ruolo_url(url + 'index.html', 'owner') if url == base else url + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())"); pg.evaluate(dopo, PAG); pg.locator('.lz-testo', has_text='avvolge').wait_for(); return pg
def con(**x): return {**BENE, **x}

with sync_playwright() as p:
    b = p.chromium.launch(); nuovo = lambda *js: [c := b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'), [c.add_init_script(j) for j in js]][0]
    # 3
    ctx = nuovo(SAMPLE, "localStorage.setItem('imc-mascotte', '0')"); pg = apri(ctx, base); t = risposta(pg, 'Quante gemme?', BENE)
    ok('due o tre gemme' in t and not pg.locator('.masc-tasto').count() and pg.evaluate(FUORI) == [0] and not pg.errs, '3 Wind spento: il campo resta e risponde'); ctx.close()
    # 5, 6, 11
    pg = pagina(b); freccia = pg.locator('.lz-chiedi button')
    for v in ('', '   '): pg.locator(CAMPO).fill(v); freccia.click()
    ok(ch(pg) == [] and not pg.locator(RISP).is_visible() and pg.evaluate(FUOCO) == 'Chiedi a Wind', '6 campo vuoto o solo spazi: non parte niente, resti nel campo')
    pg.evaluate('r => { window.__ris = [r]; }', BENE); pg.locator(CAMPO).fill('Quante gemme?'); freccia.click(); pg.wait_for_function(PRONTA); ok(ch(pg) == ['Quante gemme?'], '5 la freccia manda la domanda, una volta')
    giro = []
    for _ in range(5): pg.keyboard.press('Tab'); giro.append(pg.evaluate(FUOCO))
    ok(giro[-3:] == ['Torna alla lezione', 'Negli appunti', 'Flashcard'] and pg.locator(RISP).get_attribute('aria-live') == 'polite', '11 col Tab si arriva alla risposta e ai suoi pulsanti; la risposta si annuncia (%s)' % giro)
    az(pg, 'Torna').click(); ok('avvolge' in pg.evaluate(FUOCO), '11 chiusa la risposta, il fuoco torna al testo')
    # 7
    pg.evaluate('() => { window.__ch = []; }'); pg.locator(CAMPO).click(); pg.keyboard.insert_text('Quante gemme ' + 'x' * 700 + ' in inverno?'); pg.keyboard.press('Enter')
    ok(attesa(pg.locator('.avviso', has_text='600').wait_for, timeout=3000) and ch(pg) == [] and pg.input_value(CAMPO).endswith('in inverno?'), '7 domanda oltre 600 caratteri: lo dice, non parte a metà e il testo resta'); pg.context.close()
    # 13, 16, 19, 22, 23
    pg = pagina(b); t = risposta(pg, 'Quante gemme e che concime?', con(esito='parte')); ok('Il resto della domanda' in t and az(pg, 'Negli appunti').count() == 1 and not az(pg, 'Flashcard').count(), '13 risposta a metà: lo dice, si salva negli appunti e non come flashcard')
    t = risposta(pg, 'Come cambio il tema?', {'esito': 'app', 'prove': [], 'risposta': ''}); ok('scegli «Scrivi»' in t and pg.locator('.lz-azioni .btn').count() == 1, '16 domanda sull\'app: rimanda a «Scrivi», niente da salvare')
    n = len(ch(pg)); t = risposta(pg, 'Quante gemme?', {}, {}); ok('meglio non dartela per certa' in t and len(ch(pg)) == n + 2 and pg.locator('.lz-azioni .btn').count() == 1, '19 risposta vuota del modello: due tentativi, poi lo dice')
    for c in ('[pag. 2]', '(p. 2)', '[Pagina 2]'):
        t = risposta(pg, 'Quante gemme?', con(risposta='Restano due o tre gemme per ramo ' + c + '.')); ok('due o tre gemme per ramo p. 2.' in t and pg.locator('.lz-rt .linguetta').count() == 1, '22 pagina scritta «%s»: una linguetta sola (%s)' % (c, t[:70]))
    t = risposta(pg, '<img src=x onerror=window.__x=1> gemme?', con(risposta='Restano <img src=x onerror=window.__x=1> due o tre gemme per ramo [p. 2].')); ok(pg.evaluate('window.__x') is None and not pg.locator(RISP + ' img').count(), '23 codice nella domanda o nella risposta: resta testo')
    # 44
    risposta(pg, 'Su 40 rami, quante :: gemme?', con(risposta='Su 40 rami restano due o tre gemme per ramo [p. 2].'))
    for x, y in (('Negli appunti', 'Salvato negli appunti'), ('Flashcard', 'Flashcard creata')): az(pg, x).click(); az(pg, y).wait_for()
    a, c = pg.evaluate(NOTE)[0], pg.evaluate("() => Stato.tutti('carta').map(c => [c.f, c.r])"); ok(all('Dal tuo messaggio, non dal libro: 40.' in x and 'Su 40 rami restano due o tre gemme per ramo.\n' in x and '«in inverno si lasciano due o tre gemme per ramo» [p. 2]' in x for x in (a, c[0][1])) and len(c) == 1 and '## Su 40 rami' in a, '44 la riga sul tuo numero arriva in appunto e carta; «::» nella domanda non crea altre carte (%d)' % len(c)); ok(not pg.errs, '44 nessun errore'); pg.context.close()
    # 15, 49
    pg = pagina(b, metti=METTI.replace(', esiti: [1]', '')); t = risposta(pg, 'Quando si pota il glicine?', {'esito': 'indizio', 'prove': [{'p': '2', 'frase': 'La potatura del glicine si fa due volte'}], 'risposta': 'Pensa alle stagioni [p. 2]. Due volte.'})
    ok('ancora aperta: rileggi p. 2 e prova tu' in t.replace('[', '').replace(']', '') and 'stagioni' not in t and 'Due volte' not in t and pg.locator('.lz-azioni .btn').count() == 1, '15 domanda di una verifica aperta: un indizio senza la soluzione, niente da salvare (%s)' % t[:80]); pg.context.close()
    pg = pagina(b, metti=METTI.replace("'eol', P)", "'eol', ['', '', ''])")); t = risposta(pg, 'Quante gemme?', BENE); ok('immagini senza testo' in t and ch(pg) == [], '49 libro scansionato: lo dice, zero chiamate'); pg.context.close()
    # N83, prova di D (31/12): il 48 dello studente sta nella pagina 1 e parla d'altro; la prova è a pagina 2
    pg = pagina(b, metti=METTI.replace("'eol', P)", "'eol', [P[0] + ' Nel vivaio ne arrivarono 48 piante.', P[1], P[2]])")); q48 = 'Quindi per il libro le gemme sono 48?'; no48 = con(risposta='Sì, 48 gemme per ramo [p. 2].'); n = len(ch(pg))
    t = risposta(pg, q48, no48, no48); ok('meglio non dartela per certa' in t and '48 gemme' not in t and len(ch(pg)) == n + 2 and pg.locator('.lz-azioni .btn').count() == 1 and pg.evaluate(FUORI) == [0], 'N83 il numero dello studente, preso da una pagina che parla d\'altro, non passa per un numero del libro (%s)' % t[-90:])
    if os.environ.get('FOTO'): pg.screenshot(path=os.environ['FOTO'])
    t = risposta(pg, q48, no48, BENE); ok('due o tre gemme per ramo' in t and '48 gemme' not in t, 'N83 la seconda richiesta porta la risposta vera')
    t = risposta(pg, 'Chi portò il glicine in Europa?', {'esito': 'manca', 'prove': [], 'risposta': '', 'cerca': [], 'fuori': 'Secondo il libro furono 48 (p. 1).'}); ok('Secondo il libro' not in t and 'Non viene dal tuo libro' not in t and 'non trovo la risposta' in t and not pg.errs, 'N83 il riquadro non cita mai il libro come fonte (%s)' % t[-90:]); pg.context.close()
    # N83: un risultato che nel libro non c'è: la riga col conto rifatto dall'app, a 360 px, in appunto e carta
    pg = pagina(b, metti=METTI.replace("'eol', P)", "'eol', [P[0], P[1] + ' Una pianta pesa 39,10 chili e costa 48 euro.', P[2]])")); t = risposta(pg, 'Quanto pesano due piante?', con(prove=[{'p': '2', 'frase': 'Una pianta pesa 39,10 chili'}], conti=['2*39.10'], risposta='Due piante pesano 78,2 chili [p. 2].')); pg.wait_for_function(FERMO)
    r = pg.locator('.lz-rt > *').all_inner_texts(); ok(len(r) == 2 and r[1].strip() == 'Calcolato dall’app: 2 × 39,10 = 78,2.' and pg.locator('.lz-rt .linguetta').count() == 1 and pg.evaluate("() => { const r = document.querySelector('.lz-rt').lastElementChild.getBoundingClientRect(); return r.right <= innerWidth && r.bottom < innerHeight && r.height > 0; }"), 'N83 il risultato calcolato dice che è un conto dell\'app (%s)' % r)
    if os.environ.get('FOTO3'): pg.screenshot(path=os.environ['FOTO3'])
    for x, y in (('Negli appunti', 'Salvato negli appunti'), ('Flashcard', 'Flashcard creata')): az(pg, x).click(); az(pg, y).wait_for()
    ok(all('Calcolato dall’app: 2 × 39,10 = 78,2.' in x for x in (pg.evaluate(NOTE)[0], pg.evaluate("() => Stato.tutti('carta').map(c => c.r)")[0])) and not pg.errs, 'N83 la riga del conto resta in appunto e carta'); pg.context.close()
    # N83: una prova lunga si accorcia, e a 360 px la risposta resta in vista sopra di lei
    pg = pagina(b, metti=METTI.replace("'eol', P)", "'eol', [P[0], P[1].replace('per ramo.', 'per ramo' + ', sempre sopra il secondo nodo'.repeat(12) + '.'), P[2]])")); t = risposta(pg, 'Ho 40 rami: quante gemme restano?', con(prove=[{'p': '2', 'frase': 'in inverno si lasciano due o tre gemme per ramo' + ', sempre sopra il secondo nodo' * 12}], risposta='Su 40 rami restano due o tre gemme per ramo [p. 2].'))
    pg.wait_for_function(FERMO); y = pg.evaluate("() => { const r = document.querySelector('.lz-rt'), p = [...r.children].map(e => e.getBoundingClientRect()); return [p[0].top >= 0 && p[0].bottom < innerHeight, p[1].top >= p[0].bottom - 1, p[1].height / parseFloat(getComputedStyle(r.children[1]).lineHeight)]; }"); ok('…» p. 2' in t and 'due o tre gemme per ramo' in t and y[0] and y[1] and y[2] < 7.5 and pg.evaluate(FUORI) == [0] and not pg.errs, 'N83 frase lunga del libro: %.1f righe, sotto la risposta (%s)' % (y[2], y[:2]))
    if os.environ.get('FOTO2'): pg.screenshot(path=os.environ['FOTO2'])
    pg.context.close()
    # 34
    pg = pagina(b); pg.evaluate("() => { for (const [k, f] of [['visibilityState', () => window.__vis || 'visible'], ['hidden', () => window.__vis === 'hidden']]) Object.defineProperty(document, k, { get: f, configurable: true }); window.__passa = v => { window.__vis = v; document.dispatchEvent(new Event('visibilitychange')); }; }")
    chiedi(pg, 'Quante gemme?', 'attendi'); pg.wait_for_function('() => window.__libera'); pg.evaluate("r => { __passa('hidden'); window.__libera(r); }", BENE); pg.evaluate("() => __passa('visible')"); pg.wait_for_function(PRONTA); ok('due o tre gemme' in pg.locator(RISP).inner_text() and len(ch(pg)) == 1, '34 risposta arrivata con l\'app in secondo piano: al ritorno c\'è, una chiamata')
    chiedi(pg, 'Quante gemme?', 'attendi'); pg.reload(); pg.wait_for_selector('.tabbar'); pg.evaluate("() => caricaMotoreStudio().then(() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')).then(() => { void Lezione.apri('l-gli', [1, 2, 3]); })"); pg.locator(CAMPO).wait_for()
    ok(not pg.locator(RISP).is_visible() and ch(pg) == [] and not pg.errs, '34 pagina ricaricata a metà: la lezione si riapre pulita, nessuna domanda riparte da sola'); pg.context.close()
    # 36: la domanda mentre la voce legge la rispiegazione; 37: la voce che si guasta
    pg = pagina(b, voce=True, metti=METTI.replace(', esiti: [1]', '')); pg.locator('.lz-voce [data-az=pausa]').wait_for(); pg.evaluate('() => __accendi()'); pg.wait_for_function('() => __s.letture.length')
    pg.evaluate('() => { window.__scrivi = true; window.__n = __s.letture.length; }'); pg.locator('dialog[open] button', has_text='Mai').first.click(); pg.wait_for_function('() => window.__testo'); pg.evaluate("() => window.__testo('Pensa a due stagioni diverse, una calda e una fredda [p. 2].')"); legge = attesa(pg.wait_for_function, "() => __s.letture.length > __n && /due stagioni/.test(JSON.stringify(__s.letture.at(-1)))", timeout=6000)
    pg.evaluate('() => { __s.ev.length = 0; }'); t = risposta(pg, 'Quante gemme?', BENE); e = pg.evaluate('__s.ev'); ok(legge and ('pause' in e or 'stop' in e) and 'due o tre gemme' in t and not pg.errs, '36 domanda durante una rispiegazione: la voce si ferma e la risposta arriva %s' % pg.errs[:1])
    pg.locator('.lz-azioni .btn').first.click(); ok(not pg.locator(RISP).is_visible() and not pg.errs, '36 poi si riprende'); pg.context.close()
    pg = pagina(b, voce=True); pg.evaluate("() => { window.__tts.speak = window.__tts.add = () => Promise.reject({ code: 'upstream_error' }); __accendi(); }"); t = risposta(pg, 'Quante gemme?', BENE); ok('due o tre gemme' in t and not pg.errs, '37 voce guasta: si chiede lo stesso %s' % pg.errs[:1]); pg.context.close()
    # 52
    for u in (base, base2):
        ctx = nuovo(*([SAMPLE] if u == base else [])); ctx.route('**/chiedi-lezione*', lambda r: r.abort()); pg = apri(ctx, u); pg.locator('.lz-nav .btn', has_text='Avanti').click(); pg.locator('.lz-testo', has_text='due volte').wait_for(); ok(not pg.locator(CAMPO).count() and pg.locator('.avviso', has_text='non si è caricato').count() == 1 and not pg.errs, '52 %s: il file della domanda non arriva: lo dice, e la lezione funziona lo stesso' % ('artefatto' if u == base else 'app')); ctx.close()
    # 53, 42
    pg = pagina(b); alt = apri(pg.context, base, "P => TestoPdf.inCache('bib:locale-l-gli', 'eol', P).then(() => caricaMotoreStudio()).then(() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')).then(() => { void Lezione.apri('l-gli', [1, 2, 3]); })"); D = ['E in estate, quante gemme?', 'Quante gemme si lasciano?']
    for g, q in ((pg, D[1]), (alt, D[0])):
        g.bring_to_front(); risposta(g, q, BENE)
        for x, y in (('Negli appunti', 'Salvato negli appunti'), ('Flashcard', 'Flashcard creata')): az(g, x).click(); az(g, y).wait_for()
    for g, n in ((pg, 'prima'), (alt, 'seconda')):
        a = attesa(g.wait_for_function, "() => { const a = Stato.tutti('appunto').filter(a => a.titolo.startsWith('Domande a Wind')); return a.length === 1 && (a[0].testo.match(/^## /gm) || []).length === 2 && Stato.tutti('carta').length === 2; }", timeout=5000); ok(a and g.evaluate(CARTE) == D and not g.errs, '53 due schede con la stessa lezione, %s: un appunto con due risposte, due carte' % n)
    pg.bring_to_front(); pg.evaluate("() => { const m = Stato.tutti('mazzo').find(m => m.nome === 'Il glicine'); for (const c of Stato.tutti('carta')) Stato.elimina(c.id); Stato.elimina(m.id); }"); risposta(pg, D[1], BENE); az(pg, 'Flashcard').click(); az(pg, 'Flashcard creata').wait_for()
    ok(pg.evaluate(CARTE) == D[1:] and pg.evaluate("() => Stato.tutti('mazzo').map(m => m.nome).sort()") == ['Dalle lezioni', 'Il glicine'], '42 mazzo eliminato: si ricrea, con la sola carta nuova'); pg.context.close()
    # 56
    for voce, scala in ((True, 1), (True, 1.25), (False, 1.25)):
        pg = pagina(b, 820, 1180, voce, scala); a = pg.evaluate(FUORI); risposta(pg, 'Quante gemme?', BENE); pg.wait_for_function(FERMO); z = pg.evaluate(FUORI); ok(a == [0] and z == [0], '56 iPad in verticale, voce %s, testo %s: niente tagliato (%s %s)' % ('accesa' if voce else 'spenta', scala, a, z)); pg.context.close()
    b.close()
print('TUTTO OK' if not err else '%d ERRORI' % len(err)); raise SystemExit(1 if err else 0)
