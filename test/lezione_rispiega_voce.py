"""Rispiegazione letta (20/12/2026, richiesta dell'utente tramite B): con la voce accesa, la rispiegazione che Wind scrive dopo un
errore (o su richiesta, «Prova di nuovo») si legge ad alta voce; la domanda e la variante no. Il tts finto avanza solo quando il test
lo dice (__passo), quindi nessuna attesa fissa.
- A lettura del concetto 1 in corso (p0) quando lo studente sbaglia: la rispiegazione la interrompe, in una lettura nuova.
- B righe della rispiegazione: solo i suoi paragrafi (p0, p1), senza «[p. N]», simboli a parole (Pronuncia.detto, «delta»),
    niente domanda, opzioni, «Wind lo rispiega…», variante; lingua «it».
- C a schermo il paragrafo della rispiegazione che si sente è evidenziato (.lz-ripara p.ora); dal 21/12 l'evidenziatore avanza con la voce;
    con la voce accesa la spiegazione della risposta (.qz-box .lz-testo) resta visibile (prima era nascosta come il testo del concetto).
- D Pausa/Riprendi nella stessa frase e velocità dal vivo anche sulla rispiegazione (tts.pause/resume/setRate, nessuna lettura nuova).
- E finita la rispiegazione, il concetto riprende dal paragrafo interrotto (p0, p1); la rispiegazione non si rilegge.
- F variante sbagliata: nessuna rispiegazione nuova, nessuna lettura.
- G voce spenta: la rispiegazione resta solo a schermo; riaccesa la voce si legge il concetto, non la rispiegazione già scritta.
- I (M1, 23/12) «C'è un errore?»: aperto il foglio la voce è in pausa; salvata la correzione, «Riprendi» legge la frase nuova, mai quella vecchia.
- H su richiesta: rispiegazione fallita («Prova di nuovo»), toccato il tasto la rispiegazione arriva e si legge.
Servizi simulati: window.claude (sample della lezione e delle rispiegazioni, tts). Chromium 360×780 su dist-artefatto."""
import json, os, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

BIO = ['Il potenziale di membrana a riposo dipende dalla diversa concentrazione degli ioni ai due lati della membrana della cellula nervosa.',
       'I canali del potassio aperti a riposo lasciano uscire il potassio e rendono negativo l\'interno della cellula rispetto all\'esterno.',
       'La pompa sodio potassio usa ATP per portare fuori tre ioni sodio e dentro due ioni potassio, mantenendo i gradienti nel tempo.']
D1 = {'domande': [{'q': 'Da cosa dipende il potenziale di membrana a riposo?', 'opts': ['Dalla concentrazione degli ioni', 'Dal colore', 'Dalla temperatura', 'Dai nuclei'],
                   'giusta': 'Dalla concentrazione degli ioni', 'spieg': 'Dipende dai gradienti [p. 1].'}]}
D2 = {'domande': [{'q': 'Quanti ioni sodio porta fuori la pompa?', 'opts': ['Tre', 'Due', 'Uno', 'Quattro'], 'giusta': 'Tre', 'spieg': 'Tre fuori [p. 3].'},
                  {'q': 'Cosa consuma la pompa sodio potassio?', 'opts': ['ATP', 'Ossigeno puro', 'Calcio', 'Niente'], 'giusta': 'ATP', 'spieg': 'Usa ATP [p. 3].'}]}
VAR = {'q': 'Che cosa crea la differenza di carica a riposo?', 'opts': ['La diversa concentrazione degli ioni', 'Il colore della cellula', 'La luce', 'Il nucleo'],
       'giusta': 'La diversa concentrazione degli ioni', 'spieg': 'Sono i gradienti [p. 1].'}
RIP = 'Immagina due stanze con tanta gente da una parte: la Δ di ioni tra dentro e fuori crea la carica [p. 1].\n\nSe gli ioni fossero uguali ai due lati, non ci sarebbe potenziale [p. 2].\n\n===\n' + json.dumps(VAR)
from comune import provate   # qui: altre prove eseguono solo da BIO in giù
provate(D1, 'Il potenziale a riposo nasce dai gradienti degli ioni'); provate(D2, 'La pompa usa ATP per tenere i gradienti')   # N79
SAMPLE = """window.__rip = 0; window.__failRip = 0; window.claude = { use: async c => c === 'tts' ? window.__tts : c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => typeof t.content === 'string' ? t.content : JSON.stringify(t.content)).join('\\n'); let t;
  if (p.includes('ha sbagliato')) { window.__rip++; if (window.__failRip > 0) { window.__failRip--; throw Object.assign(new Error('rete assente'), { code: 'network' }); } t = %s; }
  else if (p.includes('Hai UNA frase di un libro')) t = JSON.stringify({ scelte: [/A: [^\\n]*non porta fuori/.test(p) ? 'A' : 'B'] });
  else if (p.includes('segnala che cosa non gli torna')) t = JSON.stringify({ esito: 'errore', prova: 'La pompa sodio potassio usa ATP per portare fuori tre ioni sodio', pagina: '3', perche: 'Lo dice il libro.', frasi: [{ prima: 'Senza ATP la pompa si ferma [p. 3].', dopo: 'Senza ATP la pompa non porta fuori il sodio [p. 3].' }] });
  else if (p.includes('Riscrivi SOLO le opzioni')) t = JSON.stringify({ domande: JSON.parse(p.slice(p.indexOf('[{"q":'), p.lastIndexOf(']') + 1)).map(d => ({ opts: d.opts.map(o => o === d.giusta ? o : o + ' secondo una lettura diversa'), giusta: d.giusta })) });
  else if (p.includes('domande di verifica')) t = JSON.stringify(p.includes('«potenziale di membrana»') ? %s : %s);
  else if (p.includes('«potenziale di membrana»')) t = 'Il potenziale a riposo nasce dai gradienti degli ioni [p. 1].\\n\\nI canali del potassio lo rendono negativo [p. 2].';
  else t = 'La pompa usa ATP per tenere i gradienti [p. 3].\\n\\nSenza ATP la pompa si ferma [p. 3].';
  return { text: t, modelTierApplied: o.modelTier, modelApplied: null }; } };""" % (json.dumps(RIP), json.dumps(D1), json.dumps(D2))
# tts finto (come test/lezione_lettore.py): una lettura alla volta; __passo() finisce la riga che si sente
TTS = """(() => { const S = window.__s = { letture: [], ev: [], suono: false, disegna: true }; let L = null; const h = { line: [], pos: [], sound: [] };
  const fuori = (k, e) => h[k].forEach(f => f(e));
  const inizia = () => { const r = L.r[L.k]; fuori('line', { line: L.k, id: r.id }); fuori('pos', { ms: 0, line: L.k, id: r.id }); };
  window.__passo = () => { if (!L) return false; L.k++; if (L.k < L.r.length) inizia(); else { const x = L; L = null; x.ok({ playedMs: 1 }); } return true; };
  window.__accendi = () => { S.suono = true; fuori('sound', { drawn: true, on: true }); };
  const ferma = reason => { if (L) { const x = L; L = null; x.no({ code: 'stopped', reason }); } };
  window.__tts = { speak(r, o) { ferma('replaced'); S.letture.push({ r: r.map(l => ({ ...l })), rate: o && o.rate });
      if (S.disegna && !S.suono) return Promise.reject({ code: 'stopped', reason: 'viewer_stopped' });
      return new Promise((ok, no) => { const me = L = { r, k: 0, ok, no }; setTimeout(() => L === me && inizia(), 0); }); },
    add(r, o) { return this.speak(r, o); }, stop: async () => { S.ev.push('stop'); ferma('stopped'); },
    pause: async () => { S.ev.push('pause'); }, resume: async () => { S.ev.push('resume'); }, setRate: async r => { S.ev.push('rate:' + r); },
    onLine: f => (h.line.push(f), () => {}), onPosition: f => (h.pos.push(f), () => {}), active: () => !!L,
    onSound: f => { h.sound.push(f); setTimeout(() => f({ drawn: S.disegna, on: S.suono }), 0); return () => {}; },
    soundButton: async el => S.disegna, onState: () => () => {} }; })()"""
LIBRO = """([id, nome, mat, s]) => Promise.all([Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia: mat, fonte: 'auto', mappa: null,
    pdf: [{ nome: id + '.pdf', id: 'locale-' + id, versione: 'v1', pagine: 3 }] }), TestoPdf.inCache('bib:locale-' + id, 'eol', s)])"""
aspetta = lambda pg, js, ms=8000: pg.wait_for_function(js, timeout=ms)
nlet = lambda pg: pg.evaluate("() => __s.letture.length")
ult = lambda pg: pg.evaluate("() => __s.letture[__s.letture.length - 1].r")
ORA = "() => (document.querySelector('.lz-ripara p.ora') || {}).textContent || ''"

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script(TTS); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate(LIBRO, ['lz-bio', 'Fisiologia', 'Fisiologia', BIO])
    pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
    pg.evaluate("() => { localStorage.setItem('imc-ascolta', '1'); Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrana', concetti: ['potenziale di membrana', 'pompa sodio potassio'] }); }")
    pg.wait_for_selector('.lz-dom .lz-q', timeout=15000)
    aspetta(pg, "() => !!document.querySelector('.lz-voce')")
    pg.evaluate("() => __accendi()")
    aspetta(pg, "() => __s.letture.length === 1")
    pg.evaluate("() => __passo()")   # titolo finito: si sente p0 del concetto
    aspetta(pg, "() => (document.querySelector('.lz-testo p.ora') || {}).textContent?.startsWith('Il potenziale')")

    # A. errore durante la lettura: la rispiegazione interrompe il concetto
    pg.locator('.lz-dom .lz-q').nth(0).locator('.qz-opz-b', has_text='Dal colore').click()
    aspetta(pg, "() => __s.letture.length === 2", 15000)
    ok(pg.evaluate("() => __rip") == 1, 'A risposta sbagliata: una rispiegazione chiesta a Wind')
    ok('stop' in pg.evaluate("() => __s.ev") or nlet(pg) == 2, 'A la lettura del concetto si ferma per la rispiegazione')

    # B. righe della rispiegazione
    r = ult(pg); testi = ' '.join(x['text'] for x in r)
    ok([x.get('id') for x in r] == ['p0', 'p1'], 'B una lettura con i 2 paragrafi della rispiegazione (%s)' % [x.get('id') for x in r])
    ok(r[0]['text'].startswith('Immagina due stanze') and r[1]['text'].startswith('Se gli ioni'), 'B testo della rispiegazione (%s)' % r[0]['text'][:40])
    ok('[p.' not in testi and 'delta' in testi and 'Δ' not in testi, 'B senza «[p. N]», simboli a parole: %s' % r[0]['text'])
    ok(not any(s in testi for s in ('Da cosa dipende', 'Dal colore', 'Wind lo rispiega', 'differenza di carica', '===')), 'B niente domanda, opzioni, etichetta né variante')
    ok(all(x.get('language') == 'it' for x in r) and not r[0].get('gapBeforeMs') and (r[1].get('gapBeforeMs') or 0) > 0, 'B lingua «it», pausa tra i paragrafi')

    # C. evidenziato a schermo; spiegazione della risposta visibile con la voce accesa
    aspetta(pg, ORA + ".startsWith('Immagina')")
    st = pg.evaluate("""() => { const p = document.querySelector('.lz-ripara p.ora'), s = getComputedStyle(p), q = document.querySelector('.qz-box .lz-testo p');
      const r = CSS.highlights && [...(CSS.highlights.get('lz-detto') || [])][0];
      return { bg: s.backgroundColor, hl: r && p.contains(r.startContainer) ? r.toString().length : -1, n: p.textContent.length,
        vis: p.offsetHeight > 0, spieg: q ? getComputedStyle(q).display : 'manca', testo: [...document.querySelectorAll('.lz-ripara p.ora')].length }; }""")
    # R (21/12): l'evidenziatore avanza con la voce (CSS Custom Highlight «lz-detto» dentro il paragrafo che si sente); senza l'API, sfondo pieno
    ok(st['vis'] and (st['hl'] > 0 or st['bg'] not in ('rgba(0, 0, 0, 0)', 'transparent')) and st['testo'] == 1, 'C paragrafo della rispiegazione evidenziato (%s)' % st)
    HL = "() => { const r = [...(CSS.highlights.get('lz-detto') || [])][0]; return r ? r.toString().length : -1; }"
    try: pg.wait_for_function('n => (' + HL + ')() > n', arg=st['hl'], timeout=5000); avanzato = True
    except Exception as e: avanzato = False; print('      evidenziatore fermo per 5 s:', str(e)[:80])
    h2 = pg.evaluate(HL)
    ok(avanzato and 0 < st['hl'] < h2 < st['n'], 'C l\'evidenziatore avanza con la voce, non a blocchi (%s → %s di %s caratteri)' % (st['hl'], h2, st['n']))
    ok(st['spieg'] not in ('none', 'manca'), 'C con la voce accesa la spiegazione della risposta resta visibile (display %s)' % st['spieg'])
    tr = pg.evaluate("() => [...document.querySelectorAll('.lz-traccia span')].length")
    ok(tr == 2, 'C la barra mostra i 2 paragrafi della rispiegazione (%d)' % tr)

    # D. pausa, ripresa e velocità sulla rispiegazione
    n = nlet(pg)
    pg.locator('.lz-voce [data-az="pausa"]').click(); aspetta(pg, "() => __s.ev.includes('pause')")
    pg.locator('.lz-voce [data-az="pausa"]').click(); aspetta(pg, "() => __s.ev.includes('resume')")
    pg.locator('.lz-voce [data-az="ritmo"]').click(); aspetta(pg, "() => __s.ev.some(e => e.startsWith('rate:'))")
    ok(nlet(pg) == n, 'D pausa, ripresa e velocità dal vivo, nessuna lettura nuova (%s)' % pg.evaluate("() => __s.ev"))

    # E. fine della rispiegazione: il concetto riprende da p0
    pg.evaluate("() => __passo()"); aspetta(pg, ORA + ".startsWith('Se gli ioni')")
    pg.evaluate("() => __passo()")
    pg.wait_for_function("n => __s.letture.length === n + 1", arg=n, timeout=8000)
    ok([x.get('id') for x in ult(pg)] == ['p0', 'p1'], 'E il concetto riprende dal paragrafo interrotto (%s)' % [x.get('id') for x in ult(pg)])
    ok(pg.evaluate("() => document.querySelectorAll('.lz-ripara p.ora').length") == 0, 'E finita la rispiegazione, nessun suo paragrafo evidenziato')
    for _ in range(2): pg.evaluate("() => __passo()")
    aspetta(pg, "() => !document.querySelector('.lz-traccia span.ora')")

    # F. variante sbagliata: niente rispiegazione, niente voce
    n = nlet(pg)
    pg.locator('.lz-q.lz-variante .qz-opz-b', has_text='La luce').click()
    aspetta(pg, "() => !!document.querySelector('.lz-q.lz-variante .qz-verdetto')")
    # riparo() della variante restituisce null subito (nessuna chiamata asincrona): basta il verdetto a schermo
    ok(pg.evaluate("() => __rip") == 1 and nlet(pg) == n, 'F variante sbagliata: nessuna rispiegazione né lettura (%d chiamate, %d letture)' % (pg.evaluate("() => __rip"), nlet(pg)))

    # G. voce spenta: la rispiegazione resta a schermo; riaccesa, si legge il concetto e non la rispiegazione già scritta
    pg.locator('.visore-barra [data-az="ascolta"], [data-az="ascolta"]').first.click()
    aspetta(pg, "() => !document.querySelector('.lz-voce')")
    pg.locator('.lz-nav .btn', has_text='Avanti').click()
    pg.wait_for_selector('.lz-dom .lz-q >> text=Cosa consuma', timeout=15000)
    n = nlet(pg)
    pg.locator('.lz-dom .lz-q').nth(1).locator('.qz-opz-b', has_text='Calcio').click()
    aspetta(pg, "() => /Immagina/.test((document.querySelectorAll('.lz-ripara')[0] || {}).textContent || '')", 15000)
    ok(pg.evaluate("() => __rip") == 2 and nlet(pg) == n, 'G voce spenta: rispiegazione a schermo, nessuna lettura')
    pg.locator('[data-az="ascolta"]').first.click()
    pg.wait_for_function("n => __s.letture.length > n", arg=n, timeout=8000)
    r = ult(pg)
    ok(r[0]['id'] == 't' and r[0]['text'].startswith('Concetto 2 di 2'), 'G riaccesa la voce: si legge il concetto, non la rispiegazione già scritta (%s)' % r[0]['text'])

    # H. su richiesta: rispiegazione fallita, «Prova di nuovo» → arriva e si legge
    pg.evaluate("() => { window.__failRip = 1; }")
    pg.locator('.lz-dom .lz-q').nth(0).locator('.qz-opz-b', has_text='Due').click()
    pg.wait_for_selector('.lz-ripara button:has-text("Prova di nuovo")', timeout=8000)
    n = nlet(pg)
    ok(all(x['id'] != 'p0' or not x['text'].startswith('Immagina') for x in ult(pg)), 'H rispiegazione fallita: niente da leggere')
    pg.locator('.lz-ripara button:has-text("Prova di nuovo")').click()
    pg.wait_for_function("n => __s.letture.length > n && __s.letture[__s.letture.length - 1].r[0].text.startsWith('Immagina')", arg=n, timeout=15000)
    ok([x.get('id') for x in ult(pg)] == ['p0', 'p1'], 'H «Prova di nuovo»: la rispiegazione arrivata su richiesta si legge (%s)' % [x.get('id') for x in ult(pg)])
    aspetta(pg, ORA + ".startsWith('Immagina')")
    ok(pg.evaluate("document.documentElement.scrollWidth <= 360"), '360 px senza scorrimento laterale')
    os.makedirs(os.path.join(RAD, 'test', 'artifacts'), exist_ok=True)
    pg.locator('.lz-ripara p.ora').scroll_into_view_if_needed(); pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'lezione_rispiega_voce.png'))
    if os.environ.get('IMC_FOTO'): pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'lezione_rispiega_voce_360.png'))
    # I. correzione con la voce accesa: pausa mentre si scrive, poi si legge il testo nuovo
    for _ in range(2): pg.evaluate("() => __passo()")
    pg.wait_for_function("() => __s.letture[__s.letture.length - 1].r.some(x => x.text.includes('si ferma'))", timeout=8000); n = nlet(pg)
    pg.locator('.lz-err').click(); pg.locator('.cor textarea').fill('Non si ferma')
    ok(pg.locator('.lz-voce [data-az="pausa"]').get_attribute('aria-pressed') == 'true', 'I aperto «C\'è un errore?», la voce è in pausa')
    pg.locator('.cor > .btn').click(); pg.locator('.cor .btn', has_text='Salva la correzione').click(); pg.locator('.cor').wait_for(state='detached')
    ok(nlet(pg) == n, 'I salvata la correzione, la voce resta in pausa')
    pg.locator('.lz-voce [data-az="pausa"]').click(); pg.wait_for_function("n => __s.letture.length > n", arg=n, timeout=8000); r = [x['text'] for x in ult(pg)]
    ok(any('non porta fuori il sodio' in x for x in r) and not any('si ferma' in x for x in r), 'I «Riprendi» legge la frase corretta (%s)' % r[-2:])
    ok(not perr, 'nessun errore di pagina (%s)' % perr[:2])
    # L (23/12, D e utente): finita la lettura la barra lo dice e non resta un «Pausa» che non fa niente. Un paragrafo saltato non si legge da sé dopo una rispiegazione
    c2 = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    for x in (SAMPLE, TTS, MASCOTTE_SPENTA): c2.add_init_script(x)
    pg = c2.new_page(); e2 = []; pg.on('pageerror', lambda e: e2.append(str(e))); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate(LIBRO, ['lz-bio', 'Fisiologia', 'Fisiologia', BIO]); pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
    pg.evaluate("() => { localStorage.setItem('imc-ascolta', '1'); Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrana', concetti: ['potenziale di membrana', 'pompa sodio potassio'] }); }"); pg.wait_for_selector('.lz-dom .lz-q', timeout=15000)
    aspetta(pg, "() => !!document.querySelector('.lz-voce')"); pg.evaluate("() => __accendi()"); aspetta(pg, "() => __s.letture.length === 1 && __tts.active()")
    BARRA = "() => { const t = document.querySelector('.lz-traccia'); return [document.querySelector('.lz-voce-n').textContent, document.querySelector('.lz-voce [data-az=pausa]').textContent, t.getAttribute('aria-valuetext'), t.getAttribute('aria-valuenow'), __tts.active() || LezioneVoce.parla || !!t.querySelector('.ora')]; }"   # l'ultimo: voce, stato detto agli altri (sync, ripresa errori) e barra, tutti fermi
    FINE = ['Finito', 'Riascolta', 'Finito', '2', False]; tasto = lambda az: pg.locator('.lz-voce [data-az="%s"]' % az)
    def arriva(js, n):
        try: pg.wait_for_function(js, arg=n, timeout=6000); return True
        except Exception as e: print('      ', str(e)[:80]); return False
    def finito(m, n):
        si = arriva("n => document.querySelector('.lz-voce-n').textContent === 'Finito' && !__tts.active()", n)
        x = pg.evaluate(BARRA); ok(si and x == FINE and nlet(pg) == n, m + ' (%s, letture %d di %d)' % (x, nlet(pg), n))
    def parte(m, attesi, n):
        si = arriva("n => __s.letture.length === n && __tts.active()", n)
        x = [r.get('id') for r in ult(pg)]; ok(si and x == attesi and nlet(pg) == n and pg.evaluate(BARRA)[1] == 'Pausa', m + ' (%s, letture %d di %d, %s)' % (x, nlet(pg), n, pg.evaluate(BARRA)[:2]))
    pg.evaluate("() => __passo()"); aspetta(pg, "() => !!document.querySelector('.lz-testo p.ora')"); tasto('avanti').click(); parte('L «Paragrafo dopo» salta all\'ultimo', ['p1'], 2)
    tasto('avanti').click(); finito('L sull\'ultimo «Paragrafo dopo» finisce la lettura, in silenzio', 2)
    tasto('avanti').click(force=True); finito('L a lettura finita «Paragrafo dopo» non fa ripartire niente', 2)
    pg.locator('.lz-dom .lz-q').nth(0).locator('.qz-opz-b', has_text='Dal colore').click(); parte('L risposta sbagliata a lettura finita: si sente la rispiegazione', ['p0', 'p1'], 3)
    pg.evaluate("() => { while (__passo()); }"); finito('L finita la rispiegazione tace: i paragrafi saltati non si leggono da sé', 3)
    tasto('indietro').click(); parte('L da «Finito», «Paragrafo prima» rilegge l\'ultimo', ['p1'], 4)
    pg.locator('.lz-traccia').focus(); pg.keyboard.press('ArrowRight'); finito('L freccia → sull\'ultimo tratto: finito, come il tasto', 4)
    pg.keyboard.press('ArrowLeft'); parte('L freccia ← da «Finito»: l\'ultimo paragrafo', ['p1'], 5)
    pg.evaluate("() => { while (__passo()); }"); finito('L finita da sé', 5)
    tasto('pausa').click(); parte('L «Riascolta» rilegge dall\'inizio', ['t', 'p0', 'p1'], 6)
    pg.locator('.lz-traccia').focus(); pg.keyboard.press('End'); parte('L tasto Fine: salta all\'ultimo paragrafo', ['p1'], 7); pg.evaluate("() => LezioneVoce.sospendi()()"); parte('L interrotta dopo un salto, riparte da dove si era e non dal paragrafo saltato', ['p1'], 8)
    pg.evaluate("() => { while (__passo()); }"); finito('L finita di nuovo', 8)
    pg.locator('.lz-nav .btn', has_text='Avanti').click(); parte('L «Avanti»: il concetto dopo si legge', ['t', 'p0', 'p1'], 9)
    pg.locator('.lz-nav .btn', has_text='Indietro').click(); finito('L tornando a un concetto già ascoltato dice «Finito»', 9)
    ok(not e2, 'L nessun errore di pagina (%s)' % e2[:2]); c2.close()
    b.close()
srv.shutdown()
print('LEZIONE RISPIEGA VOCE: %d controlli falliti' % len(err) if err else 'TUTTO OK lezione rispiega voce')
raise SystemExit(1 if err else 0)
