"""24/12/2026 (proposta E, ok di B; la giudica l'utente): in orizzontale da 1000 px la barra della voce è una colonna di 208 px e con 9 paragrafi ogni tratto era largo 19 px.
Da 5 paragrafi in su i tratti vanno su più file, 4 per fila; fino a 4 non cambia niente.
- B1 1024×768 e 1180×742, da 5 a 20 paragrafi: ogni tratto è largo almeno 44 px (area del dito 44×44); la barra, con Wind, sta tutta nello schermo e «Chiedi a Wind» si vede;
- B2 da 1 a 4 paragrafi, oltre 20, finestra bassa, e in verticale a 390 e 820 px: una fila sola alta 44 px, come prima;
- B3 il tocco al centro di ogni tratto porta a quel paragrafo; il dito trascinato sulla seconda fila, o oltre il bordo destro, resta nella sua fila; le frecce vanno in ordine.
Lezione già scritta; simulati Claude, voce e PDF. Uso: python3 test/barra_paragrafi.py"""
import json, os
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(QUI, 'lezione_ascolta.py'), encoding='utf8').read()
exec(compile(_s[_s.index('import json, os'):_s.index('with sync_playwright() as pw:')], 'lezione_ascolta.py', 'exec'))
MUTA = """(() => { const s = { speaking: true, pending: false, paused: false, pause() {}, resume() {}, cancel() {}, speak(u) { if (u.text.length > 30) (window.__detto ||= []).push(u.text); setTimeout(() => u.onstart && u.onstart({}), 5); }, getVoices: () => [{ lang: 'it-IT', localService: true, name: 'it', voiceURI: 'it' }] };
  Object.defineProperty(window, 'speechSynthesis', { value: s, configurable: true }); window.SpeechSynthesisUtterance = class { constructor(t) { this.text = t; this.rate = 1; } }; })()"""
MIS = """() => { const q = e => e.getBoundingClientRect(), t = document.querySelector('.lz-traccia'), s = [...t.children].map(q), b = q(document.querySelector('.lz-bar')), c = q(document.querySelector('.lz-chiedi'));
  return { n: s.length, larga: Math.round(Math.min(...s.map(r => r.width))), file: new Set(s.map(r => Math.round(r.y))).size, alta: Math.round(q(t).height), fondo: Math.round(b.bottom), chiedi: c.bottom <= innerHeight && c.top >= 0, wind: !!document.querySelector('.lz-bar .masc-tasto') }; }"""
with sync_playwright() as pw:
    b = pw.chromium.launch()
    def lezione(n, w, hh):
        testo = '\n\n'.join('Il punto numero %d dice una cosa sola e la dice piano [p. 3].' % (i + 1) for i in range(n))
        ctx = b.new_context(viewport={'width': w, 'height': hh}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', has_touch=True)
        for x in (SAMPLE, MUTA, "localStorage.setItem('imc-mascotte', '1')"): ctx.add_init_script(x)
        pg = ctx.new_page(); pg.perr = []; pg.on('pageerror', lambda e: pg.perr.append(str(e))); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
        pg.evaluate(LIBRO, ['lz-bio', 'Fisiologia', 'Fisiologia', BIO]); pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
        pg.evaluate("""t => Stato.salva({ id: Lezione.idDi('lz-bio', [1, 2, 3]), type: 'lezione', v: 1, updatedAt: 0, fileId: 'lz-bio', pagine: [1, 2, 3], titolo: 'Membrana', livello: 'media', pos: 0, schermate: [
          { concetto: 'membrana', pagine: [1], livello: 'media', testo: t, domande: [{ q: 'Perché?', giusta: 'Perché sì [p. 1].', perche: true, esiti: [] }] }] }, true).then(() => { void Lezione.apri('lz-bio', [1, 2, 3]); })""", testo); pg.wait_for_selector('.lz-testo p:not(.scheletro)', timeout=10000); pg.locator('.visore [data-az="ascolta"]').click()
        pg.wait_for_function("n => document.querySelectorAll('.lz-traccia span').length === n && !!document.querySelector('.lz-bar .masc-tasto')", arg=n, timeout=10000); return ctx, pg
    DITO = "([tipo, x, y]) => document.querySelector('.lz-traccia').dispatchEvent(new PointerEvent(tipo, { bubbles: true, clientX: x, clientY: y, pointerId: 1 }))"
    ORA = "() => +document.querySelector('.lz-traccia').getAttribute('aria-valuenow')"
    for w, hh in ((1024, 768), (1180, 742), (1133, 650)):
        for n in (5, 9, 12) + (() if hh < 660 else (16, 20)):
            ctx, pg = lezione(n, w, hh); m = pg.evaluate(MIS); ok(m['n'] == n and m['larga'] >= 44 and m['alta'] == 44 * -(-n // 4) and m['fondo'] <= hh and m['chiedi'] and m['wind'] and not pg.perr, 'B1 %d×%d, %d paragrafi: %s %s' % (w, hh, n, m, pg.perr[:1]))
            if n == 9:
                cc = pg.evaluate("() => [...document.querySelectorAll('.lz-traccia span')].map(s => { const r = s.getBoundingClientRect(); return [r.x + r.width / 2, r.y + 2]; })"); giu = []; pg.evaluate("() => { window.__detto = []; }")
                for k in (8, 0, 4, 3, 7, 1, 5, 2, 6): pg.evaluate(DITO, ['pointerdown', *cc[k]]); pg.evaluate(DITO, ['pointerup', *cc[k]]); pg.wait_for_function("k => __detto.length > k", arg=len(giu), timeout=5000); giu.append(pg.evaluate("() => [parseInt(document.querySelector('.lz-voce-n').textContent.slice(10)), parseInt(__detto.at(-1).slice(16))]"))
                ok(giu == [[k, k] for k in (9, 1, 5, 4, 8, 2, 6, 3, 7)], 'B3 %d×%d: tocco su ogni tratto: schermo e voce %s' % (w, hh, giu))
                pg.evaluate(DITO, ['pointerdown', *cc[4]]); r = [pg.evaluate(ORA)]
                for x, y in ((cc[6][0], cc[6][1] + 15), (cc[7][0] + 90, cc[7][1] - 15), (cc[4][0] - 90, cc[4][1]), (cc[8][0] + 90, cc[8][1] + 80)): pg.evaluate(DITO, ['pointermove', x, y]); r.append(pg.evaluate(ORA))
                pg.evaluate(DITO, ['pointercancel', 0, 0]); ok(r == [5, 7, 8, 5, 9], 'B3 %d×%d: dito trascinato, paragrafi %s' % (w, hh, r))
                pg.evaluate("() => document.querySelector('.lz-traccia').focus()"); prima = pg.evaluate(ORA); n1 = pg.evaluate("() => __detto.length"); pg.keyboard.press('ArrowLeft'); pg.wait_for_function("k => __detto.length > k", arg=n1, timeout=5000); dopo = pg.evaluate(ORA); ok(dopo == prima - 1, 'B3 %d×%d: freccia da %d a %d' % (w, hh, prima, dopo))
            ctx.close()
    for n, w, hh in ((1, 1024, 768), (4, 1024, 768), (4, 1180, 742), (24, 1024, 768), (9, 1024, 560), (13, 1133, 650), (9, 390, 780), (9, 820, 1180)):
        ctx, pg = lezione(n, w, hh); m = pg.evaluate(MIS); ok(m['n'] == n and m['file'] == 1 and m['alta'] == 44 and m['chiedi'] and not pg.perr, 'B2 %d×%d, %d paragrafi: una fila %s %s' % (w, hh, n, m, pg.perr[:1])); ctx.close()
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(bool(err))
