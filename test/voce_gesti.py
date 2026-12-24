"""24/12/2026: gesti ripetuti e cambio di voce con la voce del dispositivo, sulla voce finta di voce_annullata.py (fa come il sorgente di WebKit: la fine
della frase annullata arriva tardi e non dice di chi è). Per ognuno: ogni paragrafo si sente intero una volta sola, nell'ordine giusto, e lo schermo segna quello che si sente.
- G1 app installata (dist; nell'artefatto le voci del dispositivo non si scelgono): voce cambiata nel foglio «Voce» a metà paragrafo, con e senza «Prova la voce»: riparte da quel paragrafo con la voce nuova;
- G2 velocità toccata 3 volte di fila: riparte una volta sola, con l'ultima velocità;
- G3 avanti e indietro alternati, ogni 30, 240, 260 e 600 ms (l'attesa dopo un'interruzione è 250);
- G4 una telefonata a metà di quei gesti: «Riprendi» sullo stesso paragrafo e poi fino in fondo.
Simulati: voce, Claude, PDF. Su un iPhone vero non è provato. Uso: python3 test/voce_gesti.py"""
import os
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(QUI, 'voce_annullata.py'), encoding='utf8').read()
_p = _s[_s.index('import json, os, re'):_s.index("    # nome, da quale paragrafo si parte")]
exec(compile(_p[:_p.index('\nwith sync_playwright() as pw:')], 'voce_annullata.py', 'exec'))
# telefonata o schermo bloccato: WebKit svuota la coda e non manda eventi (SpeechSynthesis::suspend, come in voce_sospesa.py)
_a = "  Object.defineProperty(window, 'speechSynthesis'"; assert IOS.count(_a) == 1; IOS = IOS.replace(_a, "  window.__sospendi = () => { clearTimeout(tm); av = []; q = []; mio = cur = null; avviso = false; };\n" + _a)
import textwrap
_f = textwrap.dedent(_p[_p.index('    def pagina('):])
with sync_playwright() as pw:
    b = pw.chromium.launch(); exec(_f)
    VOCI = """(() => { const s = speechSynthesis, v = s.speak.bind(s); window.__conchi = []; s.getVoices = () => ['Alice', 'Federica'].map(n => ({ lang: 'it-IT', localService: true, name: n, voiceURI: n, default: false })); s.speak = u => { __conchi.push([u.text.slice(0, 12), u.voice?.name || '', u.rate]); v(u); }; })()"""
    def lezione(parte, **opz):
        ctx, pg = pagina(ritardo=60, tipo='end', **opz); pg.evaluate(VOCI); pg.evaluate(LIBRO, ['lz-bio', 'Fisiologia', 'Fisiologia', BIO]); pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
        pg.evaluate("() => { Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrana', concetti: ['potenziale di membrana'] }); }"); pg.wait_for_selector('.lz-testo p:not(.scheletro)', timeout=10000); pg.locator('.visore [data-az="ascolta"]').click()
        aspetta(pg, "() => __udito.at(-1)?.t.startsWith(%s) && performance.now() - __udito.at(-1).da > 150" % json.dumps(PP[parte - 1][:12]), 15000); return ctx, pg, pg.evaluate("() => [__udito.length, __conchi.length]")
    def fine(pg, n):
        """Attende la fine e dice: paragrafi sentiti interi dopo il gesto, sfasati con lo schermo, voci e velocità usate."""
        try: aspetta(pg, "() => __udito.at(-1).intero && document.querySelector('.lz-voce-n').textContent === 'Finito'", 20000); fin = True
        except Exception: fin = False
        u = pg.evaluate("n => __udito.slice(n)", n[0]); interi = [k_di(x['t']) for x in u if x['intero'] and k_di(x['t'])]
        sf = ['si sente %d, schermo %s' % (k_di(x['t']), x[q]['n']) for x in u for q in ('su', 'meta') if x['intero'] and k_di(x['t']) and x.get(q) and not x[q]['n'].startswith('Paragrafo %d ' % k_di(x['t']))]
        return fin, interi, sf, [c for c in pg.evaluate("n => __conchi.slice(n)", n[1]) if any(p.startswith(c[0]) for p in PP)]
    # G1
    srv2, base2 = servi(os.path.join(RAD, 'dist'))
    for prova in (False, True):
        ctx = b.new_context(viewport={'width': 414, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', has_touch=True)
        for x in ('window.__opz = ' + json.dumps(dict(ritardo=60, tipo='end')), IOS, VOCI, MASCOTTE_SPENTA, "localStorage.setItem('imc-ascolta', '1')"): ctx.add_init_script(x)
        pg = ctx.new_page(); pg.perr = []; pg.on('pageerror', lambda e: pg.perr.append(str(e))); pg.goto(base2 + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())"); pg.evaluate(LIBRO, ['lz-bio', 'Fisiologia', 'Fisiologia', BIO])
        pg.evaluate("""t => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => Stato.salva({ id: Lezione.idDi('lz-bio', [1, 2, 3]), type: 'lezione', v: 1, updatedAt: 0, fileId: 'lz-bio', pagine: [1, 2, 3], titolo: 'Membrana', livello: 'media', pos: 0, schermate: [
          { concetto: 'membrana', pagine: [1], livello: 'media', testo: t, domande: [{ q: 'Perché?', giusta: 'Perché sì [p. 1].', perche: true, esiti: [] }] }] }, true)).then(() => { void Lezione.apri('lz-bio', [1, 2, 3]); })""", '\n\n'.join(p + ' [p. 1].' for p in PP))
        aspetta(pg, "() => __udito.at(-1)?.t.startsWith(%s) && performance.now() - __udito.at(-1).da > 150" % json.dumps(PP[1][:12]), 15000); n = pg.evaluate("() => [__udito.length, __conchi.length]")
        pg.evaluate("async () => { await caricaChunk('voci-locali.js', () => typeof VociLocali !== 'undefined'); VociLocali.apri(); }"); pg.get_by_label('Voce per Ascolta').select_option('s:Federica')
        if prova: pg.get_by_role('button', name='Prova la voce').click(); pg.wait_for_function("() => __udito.at(-1).t.startsWith('Ciao')", timeout=5000)
        pg.evaluate("() => { const f = [...document.querySelectorAll('.foglio, dialog[open]')].at(-1); [...f.querySelectorAll('button')].find(b => /^(Chiudi|Fatto)/.test(b.ariaLabel || b.textContent)).click(); }"); fin, interi, sf, chi = fine(pg, n)
        ok(fin and interi == [2, 3, 4, 5] and not sf and all(c[1] == 'Federica' for c in chi) and not pg.perr, 'G1 voce cambiata%s: si sentono %s con %s %s %s' % (', provata' if prova else '', interi, sorted({c[1] for c in chi}), sf[:2], pg.perr[:1])); ctx.close()
    srv2.shutdown()
    # G2
    for ogni in (30, 260):
        ctx, pg, n = lezione(2); pg.evaluate(AZ('ritmo', 3, ogni)); pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now()") + 3 * ogni); r = pg.evaluate("() => Ascolta.ritmo()"); fin, interi, sf, chi = fine(pg, n)
        ok(fin and interi[-4:] == [2, 3, 4, 5] and len(interi) == 4 and not sf and r != 1 and all(c[2] == r for c in chi[-3:]) and not pg.perr, 'G2 velocità ×3 ogni %d ms: si sentono %s a %s× %s %s' % (ogni, interi, r, sf[:2], pg.perr[:1])); ctx.close()
    # G3: avanti, avanti, indietro, avanti, indietro, indietro: da 2 si torna a 2
    GIRO = "([az, ogni]) => new Promise(ok => az.forEach((x, i) => setTimeout(() => { document.querySelector('.lz-voce [data-az=' + x + ']').click(); if (i === az.length - 1) ok([document.querySelector('.lz-voce-n').textContent, __udito.length]); }, i * ogni)))"
    for ogni in (30, 240, 260, 600):
        ctx, pg, n = lezione(2, ms=16 if ogni > 200 else 9); q = pg.evaluate(GIRO, [['avanti', 'avanti', 'indietro', 'avanti', 'indietro', 'indietro'], ogni]); fin, interi, sf, _ = fine(pg, n)
        ok(fin and interi == [2, 3, 4, 5] and not sf and not pg.perr, 'G3 avanti e indietro ogni %d ms: a fine giro «%s», si sentono %s %s %s' % (ogni, q[0], interi, sf[:2], pg.perr[:1])); ctx.close()
    # G4: la telefonata arriva mentre l'app aspetta la fine della frase annullata, o quando la nuova è già partita
    for dopo in (100, 700):
        ctx, pg, n = lezione(2, ms=16); pg.evaluate("ms => { document.querySelector('.lz-voce [data-az=avanti]').click(); setTimeout(() => { __sospendi(); window.__giu = 1; }, ms); }", dopo); aspetta(pg, "() => window.__giu")
        if dopo > 250: aspetta(pg, "() => document.querySelector('.lz-voce [data-az=pausa]').textContent === 'Riprendi'", 6000); x = pg.evaluate("() => [document.querySelector('.lz-voce-n').textContent, LezioneVoce.parla]"); pg.evaluate("() => document.querySelector('.lz-voce [data-az=pausa]').click()")
        else: x = ['', False]
        fin, interi, sf, _ = fine(pg, n); ok(fin and interi == [3, 4, 5] and not sf and x[1] is False and (not x[0] or x[0].startswith('Paragrafo 3 ')) and not pg.perr, 'G4 «avanti» e telefonata %d ms dopo: %s, si sentono %s %s %s' % (dopo, x[0] or 'continua', interi, sf[:2], pg.perr[:1])); ctx.close()
    b.close()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(bool(err))
