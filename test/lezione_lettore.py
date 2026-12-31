"""L2 (20/12/2026): lettore voce della lezione con la voce di Claude (capacità tts, contratto 0.2.111).
Il tts finto avanza solo quando il test lo dice (__passo: finisce la riga che si sente), quindi nessuna attesa fissa.
- A suono spento all'avvio dove l'host disegna il tasto audio (soundButton → true, onSound on:false): non si legge nulla;
    acceso il suono (onSound on:true) parte la lettura.
- B UNA lettura per concetto: righe con id t, p0, p1; pausa tra le righe (gapBeforeMs) tranne la prima; niente «[p. N]»;
    l'ultima riga è l'ultimo paragrafo (23/12, utente: via «Ora le domande sullo schermo.», in italiano e in inglese); le domande e le opzioni non si leggono mai.
- C barra a paragrafi: onLine evidenzia il paragrafo che si sente; onPosition riempie il suo tratto; una riga è «letta» (tratto
    pieno) solo quando inizia la riga dopo, non quando è stata consegnata.
- C bis (21/12) a fine riga il paragrafo detto si evidenzia fino all'ultima parola, poi (300 ms) si passa al successivo.
- D Pausa/Riprendi: tts.pause()/resume() nella stessa frase, nessuna lettura nuova.
- E velocità dal vivo: tts.setRate(1.25), nessuna lettura nuova.
- F salto: «Paragrafo prima» rilegge da p0, «Paragrafo dopo» da p1 (letture nuove con le righe da lì).
- G a fine lettura nessuna voce sulle domande; «Avanti» porta al concetto 2, letto in una lettura nuova.
- G bis: Δ e x² arrivano a speak() già in parole («delta», «x al quadrato», Pronuncia.detto).
- I barra «come nei video» (richiesta dell'utente): slider per paragrafo con area di tocco ≥ 44 px; tocco sul 3° tratto → p2;
    freccia ← → paragrafo prima; trascinando il paragrafo scelto segue il dito, al rilascio riparte da lì.
- H 360 px: barra della voce su una riga, al massimo 5 azioni (⭐ regola dei menu), nessuno scorrimento laterale.
- J (21/12, SCOUT 18 n. 12: caso d'errore) J1 tts che rifiuta con «not_granted» (permesso negato dall'host): l'ascolto si spegne da sé
    (🔊 non premuto, barra della voce tolta), nessun nuovo tentativo, nessun errore di pagina, la lezione resta usabile («Avanti»).
    J2 voce di Claude non disponibile (use('tts') → null): ripiega sulla voce del sistema (speechSynthesis finta), paragrafo per paragrafo.
Servizi simulati: window.claude (sample della lezione, tts). Chromium 360×780 su dist-artefatto."""
import json, os, re, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA, provate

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
D2 = {'domande': [{'q': 'Che cosa succede alla pompa senza ATP?', 'opts': ['Si ferma', 'Accelera', 'Si inverte', 'Niente'], 'giusta': 'Si ferma', 'spieg': 'Senza ATP non lavora [p. 3].'}]}
SAMPLE = """window.claude = { use: async c => c === 'tts' ? window.__tts : c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => typeof t.content === 'string' ? t.content : JSON.stringify(t.content)).join('\\n'); let t;
  if (p.includes('domande di verifica')) t = JSON.stringify(p.includes('«potenziale di membrana»') ? %s : %s);
  else if (p.includes('«potenziale di membrana»')) t = 'Il potenziale a riposo nasce dai gradienti degli ioni [p. 1].\\n\\nI canali del potassio lo rendono negativo [p. 2].';
  else t = 'La pompa usa ATP per tenere Δ di x² costante [p. 3].\\n\\nLa pompa lavora senza sosta [p. 3].\\n\\nSenza ATP la pompa si ferma [p. 3].';
  return { text: t, modelTierApplied: o.modelTier, modelApplied: null }; } };""" % (json.dumps(provate(D1, 'Il potenziale a riposo nasce dai gradienti degli ioni [p. 1].', 'I canali del potassio lo rendono negativo')), json.dumps(provate(D2, 'Senza ATP la pompa si ferma')))
# tts finto: una lettura alla volta; __passo() finisce la riga che si sente (onLine della dopo, o fine lettura); __pos(ms) = onPosition
TTS = """(() => { const S = window.__s = { letture: [], ev: [], slot: [], suono: false, disegna: true, sb: 0 }; let L = null; const h = { line: [], pos: [], sound: [] };
  const fuori = (k, e) => h[k].forEach(f => f(e));
  const inizia = () => { const r = L.r[L.k]; fuori('line', { line: L.k, id: r.id }); fuori('pos', { ms: 0, line: L.k, id: r.id }); };
  window.__passo = () => { if (!L) return false; L.k++; if (L.k < L.r.length) inizia(); else { const x = L; L = null; x.ok({ playedMs: 1 }); } return true; };
  window.__pos = ms => L && fuori('pos', { ms, line: L.k, id: L.r[L.k].id });
  window.__accendi = () => { S.suono = true; fuori('sound', { drawn: true, on: true }); };
  const ferma = reason => { if (L) { const x = L; L = null; x.no({ code: 'stopped', reason }); } };
  window.__tts = { speak(r, o) { ferma('replaced'); S.letture.push({ r: r.map(l => ({ ...l })), rate: o && o.rate });
      if (S.disegna && !S.suono) return Promise.reject({ code: 'stopped', reason: 'viewer_stopped' });
      return new Promise((ok, no) => { const me = L = { r, k: 0, ok, no }; setTimeout(() => L === me && inizia(), 0); }); },
    add(r, o) { return this.speak(r, o); }, stop: async () => { S.ev.push('stop'); ferma('stopped'); },
    pause: async () => { S.ev.push('pause'); }, resume: async () => { S.ev.push('resume'); }, setRate: async r => { S.ev.push('rate:' + r); },
    onLine: f => (h.line.push(f), () => {}), onPosition: f => (h.pos.push(f), () => {}), active: () => !!L,
    onSound: f => { h.sound.push(f); setTimeout(() => f({ drawn: S.disegna, on: S.suono }), 0); return () => {}; },
    soundButton: async el => { S.slot.push(!!el); S.sb++; return S.disegna; }, onState: () => () => {} }; })()"""
LIBRO = """([id, nome, mat, s]) => Promise.all([Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia: mat, fonte: 'auto', mappa: null,
    pdf: [{ nome: id + '.pdf', id: 'locale-' + id, versione: 'v1', pagine: 3 }] }), TestoPdf.inCache('bib:locale-' + id, 'eol', s)])"""
TRATTI = "() => [...document.querySelectorAll('.lz-traccia span')].map(s => [s.classList.contains('ora'), s.firstChild.style.transform])"
aspetta = lambda pg, js, ms=8000: pg.wait_for_function(js, timeout=ms)
ids = lambda pg, n: pg.evaluate("n => __s.letture[n].r.map(r => r.id)", n)

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script(TTS); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate(LIBRO, ['lz-bio', 'Fisiologia', 'Fisiologia', BIO])
    pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")

    # A. suono spento all'avvio: niente lettura finché l'host non dice on
    pg.evaluate("() => { localStorage.setItem('imc-ascolta', '1'); Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrana', concetti: ['potenziale di membrana', 'pompa sodio potassio'] }); }")
    pg.wait_for_selector('.lz-dom .lz-q', timeout=15000)
    aspetta(pg, "() => __s.sb > 0 && !!document.querySelector('.lz-voce')")
    # nessuna lettura consegnata (anche una rifiutata conterebbe): il lettore aspetta onSound, non prova a parlare
    ok(pg.evaluate("() => __s.letture.length") == 0, 'A suono spento all\'avvio: nessuna lettura prima di onSound (%s)' % pg.evaluate("() => __s.letture.length"))
    pg.evaluate("() => __accendi()")
    aspetta(pg, "() => __s.letture.length === 1")
    ok(pg.evaluate("() => __s.letture.length === 1 && __s.letture[0].r[0].id === 't'"), 'A acceso il suono dal tasto dell\'host, parte la lettura dal titolo')

    # B. una lettura per concetto
    r = pg.evaluate("() => __s.letture[0].r")
    ok([x.get('id') for x in r] == ['t', 'p0', 'p1'], 'B una lettura con le righe t, p0, p1 (%s)' % [x.get('id') for x in r])
    ok(not r[0].get('gapBeforeMs') and all((x.get('gapBeforeMs') or 0) > 0 for x in r[1:]), 'B pausa tra le righe (gapBeforeMs) tranne la prima (%s)' % [x.get('gapBeforeMs') for x in r])
    ok(r[1]['text'] == 'Il potenziale a riposo nasce dai gradienti degli ioni.' and all('[p.' not in x['text'] for x in r), 'B paragrafi senza «[p. N]» (%s)' % r[1]['text'])
    ok(r[0]['text'] == 'Concetto 1 di 2: potenziale di membrana.' and r[-1]['text'] == 'I canali del potassio lo rendono negativo.', 'B dal titolo all\'ultimo paragrafo, nessuna frase di chiusura (%s, %s)' % (r[0]['text'], r[-1]['text']))
    ok(not any('Da cosa dipende' in x['text'] or 'Dalla concentrazione' in x['text'] for x in r), 'B le domande e le opzioni non si leggono')
    ok(all(x.get('language') == 'it' for x in r), 'B lingua della lezione su ogni riga (%s)' % {x.get('language') for x in r})

    # C. barra a paragrafi e riga «letta» solo quando è detta davvero
    aspetta(pg, "() => !!document.querySelector('.lz-traccia span')")
    pg.evaluate("() => __passo()")   # finito il titolo: inizia p0
    aspetta(pg, "() => (document.querySelector('.lz-testo p.ora') || {}).textContent?.startsWith('Il potenziale')")
    pg.evaluate("() => __pos(1500)")
    aspetta(pg, "() => { const t = document.querySelector('.lz-traccia span i').style.transform; return t && t !== 'scaleX(0)'; }")
    tr = pg.evaluate(TRATTI)
    ok(len(tr) == 2 and tr[0][0] and tr[0][1] not in ('scaleX(1)', 'scaleX(0)') and tr[1][1] == 'scaleX(0)', 'C onLine evidenzia p0, onPosition riempie il suo tratto a metà (%s)' % tr)
    # C bis (21/12, utente): quando la riga finisce, il paragrafo appena detto si evidenzia fino all'ultima parola («ioni»); prima quota()
    # restava a .97 e l'onLine della riga dopo spostava subito l'evidenziatore: l'ultima parola non si vedeva mai
    hl = pg.evaluate("() => { __passo(); const h = CSS.highlights.get('lz-detto'); return h ? [...h].map(r => r.toString()).join('') : ''; }")   # finito p0: inizia p1
    ok('ioni' in hl and hl.startswith('Il potenziale'), 'C bis a fine riga p0 è evidenziato fino all\'ultima parola (%r)' % hl[-30:])
    aspetta(pg, "() => (document.querySelector('.lz-testo p.ora') || {}).textContent?.startsWith('I canali')")
    tr = pg.evaluate(TRATTI)
    ok(tr[0][1] == 'scaleX(1)' and tr[1][0] and tr[1][1] != 'scaleX(1)', 'C p0 «letto» solo all\'inizio di p1; p1 ancora no (%s)' % tr)

    # D. pausa e ripresa nella stessa frase
    pg.locator('.lz-voce [data-az="pausa"]').click()
    aspetta(pg, "() => __s.ev.includes('pause')")
    ok(pg.locator('.lz-voce [data-az="pausa"]').inner_text() == 'Riprendi' and pg.evaluate("() => __s.letture.length") == 1, 'D Pausa: tts.pause(), nessuna lettura nuova')
    pg.locator('.lz-voce [data-az="pausa"]').click()
    aspetta(pg, "() => __s.ev.includes('resume')")
    ev = pg.evaluate("() => __s.ev")
    ok(pg.evaluate("() => __s.letture.length") == 1 and 'stop' not in ev[ev.index('pause'):], 'D Riprendi: tts.resume() nella stessa frase, senza ripartire')

    # E. velocità dal vivo
    pg.locator('.lz-voce [data-az="ritmo"]').click()
    aspetta(pg, "() => __s.ev.some(e => e.startsWith('rate:'))")
    ok('rate:1.25' in pg.evaluate("() => __s.ev") and pg.evaluate("() => __s.letture.length") == 1, 'E velocità dal vivo con setRate(1.25), nessuna lettura nuova (%s)' % pg.evaluate("() => __s.ev"))

    # F. salto indietro e avanti
    pg.locator('.lz-voce [data-az="indietro"]').click()
    aspetta(pg, "() => __s.letture.length === 2")
    ok(ids(pg, 1) == ['p0', 'p1'] and pg.evaluate("() => __s.letture[1].rate") == 1.25, 'F «Paragrafo prima» rilegge da p0 alla velocità scelta (%s)' % ids(pg, 1))
    pg.locator('.lz-voce [data-az="avanti"]').click()
    aspetta(pg, "() => __s.letture.length === 3")
    ok(ids(pg, 2) == ['p1'], 'F «Paragrafo dopo» salta a p1 (%s)' % ids(pg, 2))

    # G. fine lettura: nessuna voce sulle domande; «Avanti» → concetto 2 in una lettura nuova
    aspetta(pg, "() => (document.querySelector('.lz-testo p.ora') || {}).textContent?.startsWith('I canali')")
    pg.evaluate("() => __passo()")   # p1 finito: lettura chiusa
    # p0 saltato con «Paragrafo dopo» resta da leggere; p1 detto fino in fondo è pieno, nessuno «ora»
    aspetta(pg, "() => { const t = [...document.querySelectorAll('.lz-traccia span')]; return t[1].firstChild.style.transform === 'scaleX(1)' && !t.some(s => s.classList.contains('ora')); }")
    ok(pg.evaluate(TRATTI) == [[False, 'scaleX(0)'], [False, 'scaleX(1)']], 'F p0 saltato resta da leggere, p1 detto è pieno (%s)' % pg.evaluate(TRATTI))
    pg.locator('.lz-dom .lz-q').nth(0).locator('.qz-opz-b', has_text='Dalla concentrazione').click()
    aspetta(pg, "() => Lezione.tutte()[0].schermate[0].domande[0].esiti?.length === 1")
    ok(pg.evaluate("() => __s.letture.length") == 3, 'G risposta toccata: nessuna voce su esito o domande (%d letture)' % pg.evaluate("() => __s.letture.length"))
    pg.locator('.lz-nav .btn', has_text='Avanti').click()
    aspetta(pg, "() => __s.letture.length === 4", 15000)
    r = pg.evaluate("() => __s.letture[3].r")
    ok(r[0]['text'] == 'Concetto 2 di 2: pompa sodio potassio.' and [x.get('id') for x in r] == ['t', 'p0', 'p1', 'p2'], 'G «Avanti»: concetto 2 in una lettura nuova (%s)' % [x.get('id') for x in r])
    ok('delta' in r[1]['text'] and 'x al quadrato' in r[1]['text'] and 'Δ' not in r[1]['text'] and '²' not in r[1]['text'], 'G simboli a parole prima di speak() (Pronuncia.detto): %s' % r[1]['text'])

    # I. barra «come nei video»: tocco sul 3° tratto → riparte da p2; frecce; slider accessibile, area di tocco ≥ 44 px
    aspetta(pg, "() => document.querySelectorAll('.lz-traccia span').length === 3")
    sl = pg.evaluate("() => { const t = document.querySelector('.lz-traccia'), r = t.getBoundingClientRect(); return { role: t.getAttribute('role'), max: t.getAttribute('aria-valuemax'), now: t.getAttribute('aria-valuenow'), h: r.height, hidden: t.getAttribute('aria-hidden') }; }")
    ok(sl['role'] == 'slider' and sl['max'] == '3' and sl['now'] == '1' and sl['h'] >= 44 and not sl['hidden'], 'I traccia: slider 1 di 3, area di tocco %d px (≥ 44), non nascosta (%s)' % (sl['h'], sl))
    n = pg.evaluate("() => __s.letture.length")
    pg.locator('.lz-traccia span').nth(2).click()
    pg.wait_for_function("n => __s.letture.length === n + 1", arg=n, timeout=8000)
    ok(ids(pg, n) == ['p2'], 'I tocco sul 3° tratto: la lettura riparte da p2 (%s)' % ids(pg, n))
    pg.wait_for_function("() => document.querySelector('.lz-traccia').getAttribute('aria-valuenow') === '3'", timeout=8000)
    pg.locator('.lz-traccia').focus(); pg.keyboard.press('ArrowLeft')
    pg.wait_for_function("n => __s.letture.length === n + 2", arg=n, timeout=8000)
    ok(ids(pg, n + 1) == ['p1', 'p2'], 'I freccia ← dalla traccia: riparte dal paragrafo prima, p1 (%s)' % ids(pg, n + 1))
    box = pg.locator('.lz-traccia').bounding_box()
    pg.mouse.move(box['x'] + 4, box['y'] + box['height'] / 2); pg.mouse.down()
    pg.mouse.move(box['x'] + box['width'] * 0.5, box['y'] + box['height'] / 2, steps=4)
    ok(pg.evaluate("() => document.querySelector('.lz-traccia').getAttribute('aria-valuenow')") == '2', 'I trascinando a metà il paragrafo scelto segue il dito (2 di 3)')
    pg.mouse.up()
    pg.wait_for_function("n => __s.letture.length === n + 3", arg=n, timeout=8000)
    ok(ids(pg, n + 2) == ['p1', 'p2'], 'I rilasciato a metà: riparte da p1 (%s)' % ids(pg, n + 2))

    # H. 360 px: una riga, ≤ 5 azioni, niente scorrimento
    riga = pg.evaluate("""() => { const b = document.querySelector('.lz-voce'), q = [...b.querySelectorAll(':scope > button, :scope > .lz-voce-host')].map(c => c.getBoundingClientRect()),
      y = q[0].top + q[0].height / 2; return { una: q.every(r => r.top <= y && r.bottom >= y), fuori: b.scrollWidth > b.clientWidth + 1, tasti: b.querySelectorAll(':scope > button').length, dx: b.getBoundingClientRect().right }; }""")
    ok(riga['una'] and not riga['fuori'] and riga['tasti'] <= 5 and riga['dx'] <= 360, 'H barra della voce su una riga, %d azioni (≤ 5), dentro i 360 px (%s)' % (riga['tasti'], riga))
    ok(pg.evaluate("document.documentElement.scrollWidth <= 360"), 'H 360 px senza scorrimento laterale')
    nome = pg.evaluate("() => { const n = document.querySelector('.lz-voce-n'); return { t: n.textContent, intera: n.scrollWidth <= n.clientWidth, w: Math.round(n.getBoundingClientRect().width), sw: n.scrollWidth }; }")
    # 22/12 (Wind al leggio, ok utente): la scritta «Wind legge ad alta voce» lascia il posto a Wind; resta il contatore
    ok(re.match(r'Paragrafo \d+ di \d+$', nome['t']) and nome['intera'], 'H «Paragrafo k di n» intero, sulla riga sopra i tasti (%s)' % nome)
    # J. caso d'errore della voce (21/12): permesso negato e voce di Claude assente
    NEGATO = """window.__tts.speak = (r, o) => { __s.letture.push({ r: r.map(l => ({ ...l })), rate: o && o.rate }); return Promise.reject({ code: 'not_granted' }); };"""
    SISTEMA = """(() => { window.__tts = null; window.__detto = [];
      class U { constructor(t) { this.text = t; this.lang = ''; this.rate = 1; } }
      const s = { speaking: false, speak(u) { __detto.push(u.text); setTimeout(() => u.onend && u.onend(), 5); }, cancel() {}, getVoices: () => [{ lang: 'it-IT', localService: true, name: 'it' }] };
      Object.defineProperty(window, 'speechSynthesis', { value: s, configurable: true }); window.SpeechSynthesisUtterance = U; })()"""
    # K (23/12, utente): lezione in inglese, dal titolo all'ultimo paragrafo e poi silenzio; Wind guarda le domande a lettura finita, senza una frase
    c3 = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    EN = SAMPLE.replace('Il potenziale a riposo nasce dai gradienti degli ioni [p. 1].', 'The resting potential comes from the gradients of the ions that are on the two sides [p. 1].').replace('I canali del potassio lo rendono negativo [p. 2].', 'The channels of the cell make it negative and it is stable in time [p. 2].')
    assert EN.count('The ') == 3   # i due paragrafi e la «prova» della domanda (N79)
    for x in (EN, TTS, "localStorage.setItem('imc-mascotte', '1'); localStorage.setItem('imc-ascolta', '1')"): c3.add_init_script(x)
    p3 = c3.new_page(); p3.goto(base + 'index.html'); p3.wait_for_selector('.tabbar'); p3.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    p3.evaluate(LIBRO, ['lz-bio', 'Physiology', 'Physiology', BIO])
    p3.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrane', concetti: ['potenziale di membrana', 'pompa sodio potassio'] }))")
    p3.wait_for_selector('.lz-dom .lz-q', timeout=15000); aspetta(p3, "() => __s.sb > 0 && !!document.querySelector('.lg')"); p3.evaluate("() => __accendi()"); aspetta(p3, "() => __s.letture.length === 1 && __tts.active()")
    r = p3.evaluate("() => __s.letture[0].r"); ok([x['id'] for x in r] == ['t', 'p0', 'p1'] and r[0]['text'].startswith('Concept 1 of 2') and all(x['language'] == 'en' for x in r), 'K inglese: titolo e paragrafi, nessuna frase di chiusura (%s)' % [x['text'][:24] for x in r])
    p3.evaluate("() => { while (__passo()); }")
    aspetta(p3, "() => document.querySelector('.lg').dataset.f === 'chiede'"); ok(p3.evaluate("() => !__tts.active() && __s.letture.length === 1 && document.querySelector('.lg').dataset.f === 'chiede'"), 'K finita la lettura Wind si volge alle domande, in silenzio'); c3.close()
    for nome, extra in [('J1', NEGATO), ('J2', SISTEMA)]:
        c2 = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
        for x in (SAMPLE, TTS, MASCOTTE_SPENTA, extra): c2.add_init_script(x)
        p2 = c2.new_page(); e2 = []; p2.on('pageerror', lambda e: e2.append(str(e)))
        p2.goto(base + 'index.html'); p2.wait_for_selector('.tabbar')
        p2.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
        p2.evaluate(LIBRO, ['lz-bio', 'Fisiologia', 'Fisiologia', BIO])
        p2.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => { localStorage.setItem('imc-ascolta', '1'); Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrana', concetti: ['potenziale di membrana', 'pompa sodio potassio'] }); })")
        p2.wait_for_selector('.lz-dom .lz-q', timeout=15000)
        if nome == 'J1':
            aspetta(p2, "() => __s.sb > 0"); p2.evaluate("() => __accendi()")
            aspetta(p2, "() => document.querySelector('[data-az=ascolta]')?.getAttribute('aria-pressed') === 'false'")
            st = p2.evaluate("() => ({ n: __s.letture.length, barra: !!document.querySelector('.lz-voce'), on: document.querySelector('[data-az=ascolta]').getAttribute('aria-pressed') })")
            ok(st['n'] == 1 and not st['barra'] and st['on'] == 'false', 'J1 «not_granted»: l\'ascolto si spegne da sé, barra tolta, un solo tentativo (%s)' % st)
            p2.locator('.lz-dom .lz-q').nth(0).locator('.qz-opz-b', has_text='Dalla concentrazione').click()
            p2.locator('.lz-nav .btn', has_text='Avanti').click()
            aspetta(p2, "() => Lezione.tutte()[0].pos === 1", 15000)
            ok(p2.evaluate("() => __s.letture.length") == 1, 'J1 la lezione resta usabile: «Avanti» porta al concetto 2, senza nuovi tentativi di voce')
        else:
            aspetta(p2, "() => __detto.length >= 3", 15000)
            d = p2.evaluate("() => __detto.slice()")
            ok(d[0] == 'Concetto 1 di 2: potenziale di membrana.' and any(x.startswith('Il potenziale a riposo') for x in d), 'J2 voce di Claude assente: legge la voce del sistema, dal titolo ai paragrafi (%s)' % d[:3])
            ok(bool(p2.locator('.lz-voce').count()), 'J2 la barra della voce c\'è anche con la voce del sistema')
        ok(not e2, '%s nessun errore di pagina (%s)' % (nome, e2[:2]))
        c2.close()

    os.makedirs(os.path.join(RAD, 'test', 'artifacts'), exist_ok=True)
    pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'lezione_lettore.png'))
    if os.environ.get('IMC_FOTO'): pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'lezione_lettore_360.png'))
    ok(not perr, 'nessun errore di pagina (%s)' % perr[:2])
    b.close()
srv.shutdown()
print('LEZIONE LETTORE: %d controlli falliti' % len(err) if err else 'TUTTO OK lezione lettore')
raise SystemExit(1 if err else 0)
