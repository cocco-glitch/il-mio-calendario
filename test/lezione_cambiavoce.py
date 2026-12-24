"""23/12/2026 (utente: dalla lezione, tenendo premuto 🔊, cambiare voce «non lo fa»): il foglio «Voce» fermava la lettura e la lezione restava
in pausa senza dirlo. Ora chi leggeva riparte da sé, alla chiusura del foglio, dal paragrafo a cui era.
- A lettura in corso, voce nuova: a foglio aperto tace, chiuso il foglio riparte dallo stesso paragrafo con la voce nuova, senza «Riprendi».
- B foglio aperto e chiuso senza toccare nulla: la lettura non si interrompe. «Prova la voce»: chiuso il foglio, riparte.
- C pausa dello studente: cambiata la voce resta in pausa; «Riprendi» usa la voce nuova, dallo stesso paragrafo.
- D voce di Claude assente (tts nullo): legge la voce del sistema; dopo «Prova la voce» riparte dal paragrafo a cui era, senza saltarne.
- E lezione chiusa a foglio aperto: nessuna lettura riparte. F un nuovo tentativo di salvataggio mentre legge non la tocca.
- G app installata (dist, senza Claude): scelta un'altra voce del dispositivo, chiuso il foglio la lezione riparte dallo stesso paragrafo con quella.
Servizi simulati: window.claude (lezione e tts), speechSynthesis. Chromium 360×780 su dist-artefatto."""
import os, re
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lezione_lettore.py')
exec(open(_p).read().split('with sync_playwright() as pw:')[0].replace('__file__', '_p'))   # finti e libro del lettore

# voce del sistema a comando: __fine() = fine della frase; cancel() la interrompe, come nei browser (onerror)
SISTEMA = """(() => { window.__tts = null; window.__detto = []; let u = null;
  const chiudi = f => { const x = u; u = null; x && x[f] && x[f](); }; window.__fine = () => { const c = !!u; chiudi('onend'); return c; };
  Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: { speaking: false, speak(x) { __detto.push(x.text); u = x; }, cancel() { chiudi('onerror'); }, getVoices: () => [{ lang: 'it-IT', localService: true, name: 'it', voiceURI: 'it' }] } });
  window.SpeechSynthesisUtterance = class { constructor(t) { this.text = t; } }; })()"""
PAUSA = '.lz-voce [data-az="pausa"]'
def lezione(b, *finti):
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    for x in (SAMPLE, TTS, MASCOTTE_SPENTA, *finti): ctx.add_init_script(x)
    pg = ctx.new_page(); pg.errori = []; pg.on('pageerror', lambda e: pg.errori.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate(LIBRO, ['lz-bio', 'Fisiologia', 'Fisiologia', BIO])
    pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => { localStorage.setItem('imc-ascolta', '1'); Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrana', concetti: ['potenziale di membrana', 'pompa sodio potassio'] }); })")
    pg.wait_for_selector('.lz-dom .lz-q', timeout=15000); return ctx, pg
def in_lettura(b):
    """Lezione che sta leggendo p1, il secondo paragrafo."""
    ctx, pg = lezione(b); aspetta(pg, "() => __s.sb > 0"); pg.evaluate("() => __accendi()"); aspetta(pg, "() => __s.letture.length === 1")
    for t in ('Il potenziale', 'I canali'):
        aspetta(pg, "() => __tts.active()"); pg.evaluate("() => __passo()"); pg.wait_for_function("t => (document.querySelector('.lz-testo p.ora') || {}).textContent?.startsWith(t)", arg=t, timeout=8000)
    return ctx, pg
def foglio(pg):
    pg.locator('[data-az="ascolta"]').click(button='right'); voce = pg.locator('.lungo-menu').get_by_text('Scegli la voce')
    pg.wait_for_function("() => performance.now() - lungoAppena > 600"); voce.click(); s = pg.get_by_label('Voce per Ascolta'); s.wait_for(timeout=8000); return s
def chiudi(pg): pg.locator('.foglio').get_by_role('button', name=re.compile('^(Chiudi|Annulla)$')).first.click(); pg.wait_for_selector('.foglio-sfondo', state='detached')
def arriva(pg, js, m):
    try: aspetta(pg, js, 4000); ok(pg.evaluate(js), m)
    except Exception: ok(False, m + ' — ' + str(pg.evaluate("() => [document.querySelector('.lz-voce [data-az=pausa]')?.textContent, window.__s?.letture.map(l => l.r[0].id + ':' + l.r[0].voice), window.__detto]")))

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx, pg = in_lettura(b); foglio(pg).select_option('airy')
    ok(pg.evaluate("() => !__tts.active() && __s.letture.length === 1"), 'A a foglio aperto la lezione tace')
    chiudi(pg); arriva(pg, "() => __s.letture.length === 2 && __tts.active()", 'A chiuso il foglio la lezione riparte da sé')
    ok(pg.evaluate("() => { const r = __s.letture.at(-1).r; return r[0].id === 'p1' && r.every(x => x.voice === 'airy'); }"), 'A dallo stesso paragrafo (p1), con la voce nuova su ogni riga')
    ok(pg.locator(PAUSA).inner_text() == 'Pausa', 'A il tasto dice «Pausa», non «Riprendi»')
    n = pg.evaluate("() => [__s.letture.length, __s.ev.length]"); foglio(pg); chiudi(pg)
    ok(pg.evaluate("() => [__s.letture.length, __s.ev.length]") == n and pg.evaluate("() => __tts.active()"), 'B foglio aperto e chiuso: la lettura continua, nessuna fermata')
    foglio(pg); pg.get_by_text('Prova la voce', exact=True).click(); aspetta(pg, "() => __s.letture.at(-1).r[0].text.startsWith('Ciao, sono Wind')"); n = pg.evaluate("() => __s.letture.length"); chiudi(pg)
    arriva(pg, "() => __s.letture.length === %d && __s.letture.at(-1).r[0].id === 'p1' && __tts.active()" % (n + 1), 'B dopo «Prova la voce» la lezione riparte da p1')
    ok(not pg.errori, 'A-B nessun errore di pagina %s' % pg.errori[:2]); ctx.close()

    ctx, pg = in_lettura(b); pg.locator(PAUSA).click(); aspetta(pg, "() => __s.ev.includes('pause')"); foglio(pg).select_option('glassy'); chiudi(pg)
    pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
    ok(pg.evaluate("() => __s.letture.length") == 1 and pg.locator(PAUSA).inner_text() == 'Riprendi', 'C pausa dello studente: resta in pausa')
    pg.locator(PAUSA).click(); arriva(pg, "() => __s.letture.length === 2 && __s.letture[1].r[0].id === 'p1' && __s.letture[1].r[0].voice === 'glassy'", 'C «Riprendi»: da p1 con la voce nuova')
    ok(not pg.errori, 'C nessun errore di pagina %s' % pg.errori[:2]); ctx.close()

    ctx, pg = lezione(b, SISTEMA); aspetta(pg, "() => __detto.length === 1"); pg.evaluate("() => __fine()"); aspetta(pg, "() => __detto.length === 2")
    foglio(pg); pg.get_by_text('Prova la voce', exact=True).click(); aspetta(pg, "() => __detto.at(-1).startsWith('Ciao, sono Wind')"); chiudi(pg)
    arriva(pg, "() => __detto.at(-1).startsWith('Il potenziale a riposo') && __detto.length === 4", 'D voce del sistema: riparte dal paragrafo a cui era, senza saltarne')
    ok(pg.locator(PAUSA).inner_text() == 'Pausa' and not pg.errori, 'D il tasto dice «Pausa», nessun errore %s' % pg.errori[:2]); ctx.close()

    ctx, pg = in_lettura(b); pg.evaluate("() => { window.__p = document.querySelector('.lz-testo p.ora'); window.__l = [__s.letture.length, __s.ev.length]; }")
    v = pg.evaluate("""async () => { const vera = DB.salva, ora = Date.now(); let pieno = true; DB.salva = l => pieno && l.some(r => r.id === 'z1') ? Promise.reject(new DOMException('piena', 'QuotaExceededError')) : vera(l);
      const a = { id: 'z1', type: 'appunto', updatedAt: 0, titolo: 'mia', testo: 'mia' }; void Stato.salva(a); await Stato.scritto(); await vera([{ ...Stato.rec.get('z1'), titolo: 'più nuova', testo: 'più nuova', updatedAt: ora + 5000 }]);
      pieno = false; const n = Stato.nonSalvati; await Stato.ritenta(); await Stato.scritto(); await new Promise(r => requestAnimationFrame(() => setTimeout(r, 50))); return [n, Stato.prendi('z1').titolo]; }""")
    ok(v == [1, 'più nuova'] and pg.evaluate("() => __tts.active() && document.querySelector('.lz-testo p.ora') === __p && __p.isConnected && __s.letture.length === __l[0] && __s.ev.length === __l[1]"), 'F memoria piena, nuovo tentativo mentre la voce legge: la lettura continua e la lezione non si ridisegna (%s)' % v); ctx.close()

    ctx, pg = in_lettura(b); foglio(pg).select_option('airy'); pg.evaluate("() => { document.querySelector('.lz-nav').closest('.visore').querySelector('button').click(); }"); pg.wait_for_selector('.lz-nav', state='detached'); chiudi(pg)
    pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
    ok(pg.evaluate("() => __s.letture.length") == 1 and not pg.errori, 'E lezione chiusa: non riparte nulla %s' % pg.errori[:2]); ctx.close()

    srv2, base2 = servi(os.path.join(RAD, 'dist')); ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    for x in (MASCOTTE_SPENTA, SISTEMA.replace("window.__tts = null; ", "").replace("__detto.push(x.text);", "__detto.push([x.text, x.voice && x.voice.voiceURI]);").replace("name: 'it', voiceURI: 'it' }", "name: 'Alice', voiceURI: 'alice' }, { lang: 'it-IT', localService: true, name: 'Emma', voiceURI: 'emma' }"), "localStorage.setItem('imc-ascolta', '1')"): ctx.add_init_script(x)
    pg = ctx.new_page(); pg.errori = []; pg.on('pageerror', lambda e: pg.errori.append(str(e))); pg.goto(base2 + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate(LIBRO, ['lz-bio', 'Fisiologia', 'Fisiologia', BIO])
    pg.evaluate("""() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => Stato.salva({ id: Lezione.idDi('lz-bio', [1, 2, 3]), type: 'lezione', v: 1, updatedAt: 0, fileId: 'lz-bio', pagine: [1, 2, 3], titolo: 'Membrana', livello: 'media', pos: 0, schermate: [
      { concetto: 'membrana', pagine: [1], livello: 'media', testo: 'Il potenziale nasce dai gradienti [p. 1].\\n\\nI canali lo rendono negativo [p. 2].', domande: [{ q: 'Perché?', giusta: 'Perché sì [p. 1].', perche: true, esiti: [] }] }] }, true)).then(() => { void Lezione.apri('lz-bio', [1, 2, 3]); })""")
    aspetta(pg, "() => __detto.length === 1"); pg.evaluate("() => __fine()"); aspetta(pg, "() => __detto.length === 2"); pg.evaluate("() => __fine()"); aspetta(pg, "() => __detto.length === 3"); prima = pg.evaluate("() => __detto.at(-1)"); altra = 'emma' if prima[1] == 'alice' else 'alice'
    foglio(pg).select_option('s:' + altra); chiudi(pg)
    arriva(pg, "() => __detto.length === 4", 'G app installata: chiuso il foglio la lezione riparte da sé')
    ok(prima[0].startswith('I canali') and pg.evaluate("() => __detto.at(-1)") == [prima[0], altra] and pg.locator(PAUSA).inner_text() == 'Pausa', 'G app installata: stesso paragrafo, da %s a %s (%s)' % (prima[1], altra, pg.evaluate("() => __detto.slice(-2)")))
    ok(not pg.errori, 'G nessun errore di pagina %s' % pg.errori[:2]); ctx.close(); b.close(); srv2.shutdown()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
