# Test v0.41: calcoli dopo «=» (testo e a mano), lezione audio con autocorrezione, menu a tendina.
import os, http.server, threading, functools, json
from playwright.sync_api import sync_playwright
from comune import servi, attesa
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'   # Windows: con HTTP/1.0 la chiusura del socket a volte tronca app.js (ERR_CONNECTION_RESET)
srv, _ = servi(RADICE)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
with sync_playwright() as p:
    pg = p.chromium.launch().new_context(bypass_csp=True, viewport={'width': 820, 'height': 1100}, locale='it-IT').new_page()
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    r = pg.evaluate('''() => [Calcolo.formatta(Calcolo.valuta('12*3,5')), Calcolo.formatta(Calcolo.valuta('2(3+1)^2')), Calcolo.formatta(Calcolo.valuta('sin(30)')), Calcolo.formatta(Calcolo.valuta('√16 + 10%')),
      Calcolo.formatta(Calcolo.valuta('6,02·10^23 * 2')), Calcolo.formatta(Calcolo.valuta('m*a', { m: 2, a: 9.81 })), (() => { try { Calcolo.valuta('alert(1)'); return 'eseguito'; } catch (e) { return 'bloccato'; } })(),
      Calcolo.suggerisci('m = 2\\nF = m*9,81 =', 25), Calcolo.suggerisci('ciao =', 6), Calcolo.suggerisci('5 =', 3)]''')
    ok(r == ['42', '32', '0,5', '4,4', '1,204·10^24', '19,62', 'bloccato', '19,62', None, None], 'valutatore sicuro: %s' % r)
    # 23/12: potenza dopo una funzione, trovata sbagliata nei problemi di fisica (altezza massima, legge di Malus)
    CASI = {'sin(45)^2': .5, 'sin^2(45)': .5, 'sin(45)²': .5, 'cos(60)^2': .25, '20^2*sin(45)^2/(2*9,81)': 10.19368, 'log(1000)^2': 9, 'ln(10)^2': 5.301898, '√(16)^2': 16, '√2^2': 2, 'sin(30)': .5, '2sin(30)': 1, '-sin(30)^2': -.25, '(sin(30))^2': .25,
      '2^sin(90)': 2, 'sin(30)^-1': 2, 'sin(30)^2+cos(30)^2': 1, 'exp(0)': 1, 'exp(-1)*e': 1, 'log2(8)': 3, 'sin(rad(pi/2))': 1, 'PI': 3.141593, '2*g': 19.62, 'asin(0,5)': 30}
    r = pg.evaluate("l => l.map(x => { try { return Calcolo.valuta(x); } catch (e) { return e.message; } })", list(CASI)); no = [(k, x) for (k, v), x in zip(CASI.items(), r) if not (isinstance(x, (int, float)) and abs(x - v) < 1e-5)]
    ok(not no, 'funzioni e potenze: %d conti giusti %s' % (len(CASI) - len(no), no))
    ok(pg.evaluate("() => ['G*2', 'E*2'].map(x => { try { return Calcolo.valuta(x); } catch (e) { return 'chiede'; } })") == ['chiede', 'chiede'], 'G ed E maiuscole non diventano 9,81 e 2,718')
    # 23/12, seconda parte (revisione di D): prima questi risultati erano sbagliati e nessuno lo diceva. None = meglio niente
    RIGHE = {'-5+3=': '-2', '-2^2=': '-4', '-sin(30)^2=': '-0,25', '- 3*4=': '12', '* 3*4=': '12', 'm*3 + 2 =': None, '12 km * 3 + 4 =': None, '5 kg + 3 =': None, 'sin(30°) + 1 =': None, 'log10(100) + 1 =': None, '(2 + 3 * 4 =': None, 'Nel 2024 3*4=': None,
      'la velocità v + 3*2=': None, 'la velocità v - 3*2=': None, '5 kg per 3*2=': None, 'arcsin 0,5*2=': None, 'sin^-1(0,5) + 1=': None, 'La forza è 12*3,5=': '42', 'La forza vale -6*2=': '-12', 'Es. 3: la forza è 12*3=': '36', 'pari a 3*4=': '12', 'The force is 3*4=': '12', 'F = 3*4=': '12',
      '1.250,5*4=': '5002', '12.500,00/5=': '2500', '10 000/5=': '2000', '1.000.000*2=': '2000000', '1.234,5*2=': '2469', '1,234.5*2=': '2469', '1.250*4=': '5', '0.250*4=': '1', '10 20*2=': None, '3 100,5*2=': '6201',
      'sin 30 cos 60=': '0,25', 'sin 30=': '0,5', 'sin 2*30=': None, 'sin(180)=': '0', 'cos(90)+1=': '1', 'tan(90)=': None, 'tan(45)=': '1', '123456789+1=': '123456790', '1234567,8+1=': '1234568,8', '1234567,89*1=': '1234567,89', '2(3+1)=': '8', '5*sin(30)=': '2,5',
      'Nel 2024: 3*4 =': '12', 'Esercizio 3: 4*5 =': '20', 'Con g: 5*g =': '49,05', 'Costo in 3 mesi: 20*3 =': '60', '6:2+1=': '4', '6 : 2 + 1=': '4', 'sin 30^2=': None, 'sin 30²=': None, 'La somma (totale) 3+4 =': '7',
      '1) 3*4 =': '12', '1. 3*4 =': '12', 'a) 3*4 =': '12', '• 3*4=': '12', '> 3*4=': '12', '→ 3*4=': '12', '- 1) -3*4=': '-12', 'F = m*a = 12*3,5 =': '42', 'v = 3*2 = 6 =': None, '(3+4)*2 =': '14'}
    r = pg.evaluate("l => l.map(x => Calcolo.suggerisci(x, x.length))", list(RIGHE)); no = [(k, x) for (k, v), x in zip(RIGHE.items(), r) if x != v]
    ok(not no, 'righe degli appunti: %d giuste su %d %s' % (len(RIGHE) - len(no), len(RIGHE), no))
    r = pg.evaluate("() => ['1.250*4=', '1.234,5*2=', '0.250*4=', 'sin(pi/6)=', 'sin(rad(pi/6))=', '3*pi='].map(Calcolo.nota)"); ok(bool(r[0]) and '1,25' in r[0] and bool(r[3]) and not (r[1] or r[2] or r[4] or r[5]), 'dove si può leggere in due modi lo dice: %s' % r)
    # 23/12, scelta dell'utente: «200+10%» = 220, come sul telefono. Solo la percentuale da sola subito dopo + o −
    PERC = {'200+10%=': ('220', '10% di 200'), '200 - 10% =': ('180', '10% di 200'), '200−10%=': ('180', '10% di 200'), '200*10%=': ('20', ''), '10%*200=': ('20', ''), '10%+5%=': ('0,15', ''), '10%+5%-3%=': ('0,12', ''), '200+10%*50=': ('205', ''), '200+50*10%=': ('205', ''),
      '100+50+10%=': ('165', '10% di 150'), '200+10%-10%=': ('198', '10% di 200, 10% di 220'), '(200+10%)*2=': ('440', '10% di 200'), '2*(3+10%)=': ('6,6', '10% di 3'), '10%+200=': ('200,1', ''), '200+(10%)=': ('200,1', ''), '200+10%/2=': ('200,05', ''), '1.250+10%=': ('1,375', '1.250 letto 1,25'),
      'Il prezzo con IVA è 200+22%=': ('244', '22% di 200'), 'p = 200\nx = p+10%\nx*2=': ('440', '10% di 200'), 'p = 200\np+12,5%=': ('225', '12,5% di 200'), 'iva = 22%\n200+iva=': ('200,22', 'iva vale 0,22'), 'iva = 22%\n200*iva=': ('44', ''), '√16 + 10%=': ('4,4', '10% di 4'), '200+10%': ('220', '10% di 200')}
    r = pg.evaluate("l => l.map(x => { const y = x.replace(/=?$/, '='); return [Calcolo.suggerisci(y, y.length), Calcolo.nota(x)]; })", list(PERC))
    no = [(k, x) for (k, (v, n)), x in zip(PERC.items(), r) if x[0] != v or (n not in x[1] if n else x[1])]; ok(not no, 'percentuali come sul telefono: %d giuste su %d %s' % (len(PERC) - len(no), len(PERC), no))
    ok(pg.evaluate("() => [Calcolo.valuta('200+10%', {}, { ...Calcolo.FUN }), Calcolo.valuta('200+10%', {}, Calcolo.FUN, false)].map(x => +x.toFixed(6))") == [200.1, 200.1], 'nei problemi con calcolo e nel controllo dei quiz la formula non cambia significato')
    r = pg.evaluate("() => ['a = 1.000\\na*2=', 'b = 1.000\\na = 2\\na*2='].map(Calcolo.nota)"); ok('1.000 letto 1' in r[0] and not r[1], 'la lettura ambigua di una variabile si dice dove la si usa: %s' % r)
    x = 'a = 3\n-a^2='; ok(pg.evaluate("x => Calcolo.suggerisci(x, x.length)", x) == '-9', 'meno davanti a una variabile')
    pg.evaluate("localStorage.setItem('imc-groq-chiave', 'gsk_x')")
    pg.locator('.tabbar button', has_text='Appunti').click(); pg.wait_for_timeout(200)
    pg.click('.ap-comandi button[aria-label="Nuovo appunto"]'); pg.wait_for_selector('.appunto-testo')
    pg.fill('.appunto-titolo', 'Termochimica')
    pg.click('.appunto-testo'); pg.keyboard.type('v = 3\nv*4 =')
    ok(pg.locator('.calcolo-bolla:not([hidden])', has_text='12').count() == 1, 'bolla col risultato dopo «=»')
    pg.keyboard.press('Enter')
    ok(pg.input_value('.appunto-testo').endswith('v*4 = 12'), 'Invio inserisce il risultato')
    # menu a tendina
    pg.click('.appunto-barra .tendina-btn'); pg.wait_for_selector('.tendina-menu')
    ok(pg.locator('.tendina-menu button', has_text='Grassetto').count() == 1, 'menu a tendina della barra del testo')
    pg.mouse.click(5, 1090)
    attesa(lambda: pg.wait_for_function("() => !document.querySelector('.tendina-menu')", timeout=3000))   # prima 100 ms fissi: in CI non bastavano
    ok(pg.locator('.tendina-menu').count() == 0, 'il menu si chiude toccando fuori (sotto il punto: %s)' % pg.evaluate("(() => { const e = document.elementFromPoint(5, 1090); return e ? e.tagName + '.' + e.className : '-'; })()"))
    # v0.80.2: tocco fuori subito dopo l'apertura (sotto carico il timer di registrazione arrivava dopo il tocco: rosso solo in CI)
    r = pg.evaluate("""() => { document.querySelector('.appunto-barra .tendina-btn').click(); const aperto = !!document.querySelector('.tendina-menu');
      document.querySelector('.appunto-testo').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, composed: true }));
      return [aperto, !!document.querySelector('.tendina-menu')]; }""")
    ok(r == [True, False], 'il menu si chiude anche se il tocco fuori arriva subito dopo l\'apertura (%s)' % r)
    # audio: Whisper e revisore simulati
    pg.evaluate('''() => { window._chiamate = []; window.fetch = async (u, o) => {
      if (String(u).includes('/audio/transcriptions')) { const m = o.body.get('model'); _chiamate.push(m);
        const segs = m === 'whisper-large-v3-turbo' ? [{ start: 0, end: 5, text: 'Oggi parliamo di in talpa di reazione.', avg_logprob: -0.9 }, { start: 5, end: 9, text: 'La legge di Hess dice che conta solo lo stato iniziale e finale.', avg_logprob: -0.2 }]
          : [{ start: 0, end: 5, text: 'Oggi parliamo di entalpia di reazione.' }, { start: 5, end: 9, text: 'La legge di Hess dice che conta solo lo stato iniziale e finale.' }];
        return new Response(JSON.stringify({ segments: segs, duration: 9 }), { status: 200 }); }
      const b = JSON.parse(o.body), u2 = b.messages[1].content; _chiamate.push('chat');
      const c = u2.includes('Segmenti numerati') ? { dubbi: [{ i: 0, motivo: 'in talpa non ha senso' }], termini: ['entalpia', 'legge di Hess'] } : { correzioni: [{ i: 0, testo: 'Oggi parliamo di entalpia di reazione.', nota: 'in talpa → entalpia' }] };
      return new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify(c) } }] }), { status: 200 }); }; }''')
    pg.click('.appunto-barra > .tendina-btn'); pg.click('.tendina-menu button:has-text("Lezione audio")'); pg.wait_for_selector('.dialogo, .foglio, [role=dialog]')
    with pg.expect_file_chooser() as fc:
        pg.click('text=Carica un file audio')
    fc.value.set_files({'name': 'finto.m4a', 'mimeType': 'audio/mp4', 'buffer': bytes(2048)})   # file finto in memoria: niente percorsi /tmp (Windows)
    pg.wait_for_selector('.audio-pillola.pronta', timeout=15000)
    pg.click('.audio-pillola.pronta button'); pg.wait_for_selector('text=Trascrizione pronta')
    ok('in talpa' in pg.inner_text('.audio-prima') and 'entalpia' in pg.inner_text('.audio-dopo'), 'correzione mostrata con prima/dopo')
    ok(pg.evaluate("_chiamate") == ['whisper-large-v3-turbo', 'chat', 'whisper-large-v3', 'chat'], 'tre passaggi: trascrive, controlla, riascolta e corregge: %s' % pg.evaluate("_chiamate"))
    pg.screenshot(path='test/audio.png')
    # R16 (intervento 2, 06/12): «Salva anche l'audio su Drive» senza rete → avviso in italiano con «Riprova» (Drive simulato)
    pg.evaluate("() => { window.__n = 0; window.__sc = Drive.sottocartella; Drive.sottocartella = () => { window.__n++; return Promise.reject(new TypeError('Failed to fetch')); }; }")
    pg.click('.foglio button:has-text("Salva anche")')
    AV = "() => (Array.from(document.querySelectorAll('#avvisi .avviso')).find(a => /Audio non salvato|Drive:/.test(a.textContent)) || {}).textContent || ''"
    attesa(lambda: pg.wait_for_function(AV, timeout=5000))
    a = pg.evaluate(AV)
    ok('Audio non salvato su Drive. Connessione assente' in a and 'Failed' not in a, 'audio su Drive senza rete: messaggio in italiano (%s)' % a)
    rip = pg.locator('#avvisi .avviso', has_text='Audio non salvato').locator('button.avviso-azione', has_text='Riprova')
    if rip.count(): rip.first.click(); pg.wait_for_timeout(300)
    ok(pg.evaluate("window.__n") == 2, 'audio su Drive: «Riprova» rifà il salvataggio')
    pg.evaluate("() => { Drive.sottocartella = window.__sc; document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove()); }")
    pg.click('.foglio button:has-text("Aggiungi")'); pg.wait_for_timeout(200)
    t = pg.input_value('.appunto-testo')
    ok('## Lezione audio · finto' in t and '[0:00] Oggi parliamo di entalpia di reazione.' in t, 'trascrizione corretta aggiunta con il minuto')
    # calcolo a mano: «=» disegnato dopo l'espressione
    pg.click('.appunto-modo button:has-text("A mano")'); pg.wait_for_selector('.mano-vivo'); pg.wait_for_timeout(200)
    pg.evaluate('''async () => { await caricaChunk('mano-editor.js', () => typeof leggiImmagine !== 'undefined'); leggiImmagine = async () => '12*3,5'; }''')
    tr = '''(pts) => { const c = document.querySelector('.mano-vivo'), r = c.getBoundingClientRect();
      const e = (n, x, y) => c.dispatchEvent(new PointerEvent(n, { pointerId: 3, pointerType: 'pen', pressure: .5, clientX: r.left + x, clientY: r.top + y, bubbles: true, cancelable: true }));
      e('pointerdown', pts[0][0], pts[0][1]); pts.slice(1).forEach(q => e('pointermove', q[0], q[1])); const l = pts[pts.length - 1]; e('pointerup', l[0], l[1]); }'''
    pg.evaluate("PREF_MANO.stab = 0")
    pg.evaluate(tr, [[40 + i * 6, 100 + (i % 4) * 8] for i in range(20)])
    pg.evaluate(tr, [[200 + i * 4, 100] for i in range(8)])
    pg.evaluate(tr, [[200 + i * 4, 112] for i in range(8)])
    pg.wait_for_selector('text=Ho letto così', timeout=5000)
    ok(pg.inner_text('.calcolo-esito') == '= 42', 'a mano: legge l\'espressione, l\'app calcola 42')
    pg.click('.foglio button:has-text("Scrivi")'); pg.wait_for_timeout(200)
    pg.screenshot(path='test/calcolo-mano.png')
    pg.click('.visore-testa button:has-text("Chiudi")'); pg.wait_for_timeout(300)
    a = pg.evaluate("Appunti.tutti().find(a => a.titolo === 'Termochimica')")
    ok(any(i.get('r') == 1 for i in a['mano'].get('im', [])), 'risultato scritto accanto all\'uguale')
    # registrazione in sottofondo (microfono finto): la pillola non blocca la scrittura
    pg.evaluate('''() => { const st = new MediaStream(); navigator.mediaDevices.getUserMedia = async () => { const c = new AudioContext(), o = c.createOscillator(), d = c.createMediaStreamDestination(); o.connect(d); o.start(); return d.stream; }; }''')
    pg.locator('.nota-tessera', has_text='Termochimica').first.click(); pg.wait_for_selector('.appunto-testo')
    pg.click('.appunto-modo button:has-text("Testo")')
    pg.click('.appunto-barra > .tendina-btn'); pg.click('.tendina-menu button:has-text("Lezione audio")'); pg.click('.dialogo button:has-text("Registra ora")', position={'x': 10, 'y': 10})
    pg.wait_for_selector('.audio-pillola')
    pg.click('.appunto-testo'); pg.keyboard.type(' nota presa mentre registro')
    ok('nota presa mentre registro' in pg.input_value('.appunto-testo'), 'si scrive l\'appunto mentre la registrazione va in sottofondo')
    pg.screenshot(path='test/audio-sottofondo.png')
    pg.click('.audio-pillola button[aria-label="Fine e trascrivi"]')
    ok(attesa(lambda: pg.wait_for_selector('.audio-pillola.pronta', timeout=15000)), 'fine → trascrizione in sottofondo → «Rivedi»')
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
