"""«Metti in ordine» e «Abbinamento» (22/12/2026, voci 1 e 2 di B, bozza e direzione dell'utente).
A 360×780, 844×390 e 1024×768, in chiaro e in scuro, con testi corti e lunghi:
SEQUENZA
- S1 prima di rispondere ogni voce usa tutta la larghezza (prima stava nella colonna stretta della lettera);
- S2 dopo, ogni riga ha il segno ✓ o ✗ oltre al colore, e la parola per i lettori di schermo;
- S3 nessuno scorrimento laterale; il segno non copre il testo; contrasto dei testi ≥ 4,5:1.
0 errori JS. Servizi simulati: nessuno (domande fisse; fornitori AI bloccati)."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attendi_async, FERMO

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
FOTO = os.environ.get('IMC_FOTO', '')
err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
APRI = """async quale => {
  const l = ' con una descrizione distesa su più righe, per vedere come va a capo', c = { lv: 'Applicativo', e: ['Primo passo.', 'Secondo passo.'], cit: [{ t: 'Frase del libro citata parola per parola.', f: 'Manuale, p. 42' }] };
  const cp = [['Cuore', 'Pompa'], ['Rene', 'Filtra'], ['Polmone', 'Scambia gas'], ['Fegato', 'Metabolizza']];
  const Q = { seq: { t: 'sequenza', q: 'Metti in ordine le fasi della mitosi.', sequenzaOk: ['Profase', 'Metafase', 'Anafase', 'Telofase'] },
    seqlunga: { t: 'sequenza', q: 'Metti in ordine gli eventi.', sequenzaOk: ['Uno', 'Due', 'Tre', 'Quattro', 'Cinque', 'Sei', 'Sette'].map(x => x + l) },
    abb: { t: 'abbinamento', q: 'Abbina organo e funzione.', coppieOk: cp },
    abblunga: { t: 'abbinamento', q: 'Abbina ogni voce alla sua descrizione.', coppieOk: ['Uno', 'Due', 'Tre', 'Quattro', 'Cinque', 'Sei'].map(x => [x + ' termine composto', x + l]) },
    abbdoppi: { t: 'abbinamento', q: 'Abbina ogni opera al secolo.', coppieOk: [['Commedia', 'Trecento'], ['Decameron', 'Trecento'], ['Furioso', 'Cinquecento']] } };
  const t = trovaScheda('C-3.1.1-1'), due = { t: 'mcq', q: 'Seconda domanda?', o: ['Prima', 'Seconda', 'Terza', 'Quarta'] };
  await QuizApp.apri(t.pk, t.m, t.micro, t.s, () => [{ id: 'ti-1', sk: t.s.id, ...c, ...Q[quale], show: (Q[quale].sequenzaOk || Q[quale].coppieOk.map(x => x.join(' → '))).join(Q[quale].coppieOk ? '; ' : ' → ') }, { id: 'ti-2', sk: t.s.id, ...c, ...due }], { occh: 'Quiz cumulativo · 2 domande', titolo: 'Tutte le materie' }); }"""
# contrasto (WCAG) di ogni testo di un gruppo con il primo fondo pieno che ha dietro; larghezza oltre lo schermo
MIS = """s => { const cv = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const rgb = c => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = c; cv.fillRect(0, 0, 1, 1); return [...cv.getImageData(0, 0, 1, 1).data]; };
  const lum = c => { const v = c.slice(0, 3).map(x => (x /= 255) <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; };
  const fondo = e => { for (; e; e = e.parentElement) { const c = rgb(getComputedStyle(e).backgroundColor); if (c[3] > 250) return c; } return [255, 255, 255, 255]; };
  const c = document.querySelector('.visore-corpo');
  return { sw: Math.max(c.scrollWidth - c.clientWidth, document.documentElement.scrollWidth - innerWidth),
    contrasti: [...document.querySelectorAll(s)].map(e => { const a = lum(rgb(getComputedStyle(e).color)), b = lum(fondo(e)); return +((Math.max(a, b) + .05) / (Math.min(a, b) + .05)).toFixed(2); }) }; }"""

def apri(b, w, h, tema, quale):
    ctx = b.new_context(viewport={'width': w, 'height': h}, color_scheme=tema, service_workers='block', locale='it-IT', device_scale_factor=2 if FOTO else 1)
    pg = ctx.new_page(); pg.set_default_timeout(15000); pg.on('pageerror', lambda e: js.append(str(e)))
    for host in ['api.groq.com', 'generativelanguage.googleapis.com', 'api.xkiro.com', 'api.cohere.com', 'router.requesty.ai']:
        pg.route('https://' + host + '/**', lambda route: route.abort())
    pg.add_init_script("try { localStorage.setItem('imc-quiz-modo', 'neuro'); } catch (e) {}")
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    attendi_async(pg, "async () => { await Banca.carica(3); return !!trovaScheda('C-3.1.1-1'); }", timeout=15000)
    pg.evaluate(APRI, quale); pg.wait_for_selector('.qz-cert [data-cert]')
    pg.wait_for_function("() => [...document.styleSheets].some(s => /quiz-sessione/.test(s.href || ''))"); pg.wait_for_function(FERMO)
    return ctx, pg
def foto(pg, n):
    if FOTO:
        pg.evaluate("() => { document.querySelectorAll('#avvisi .avviso').forEach(e => e.remove()); document.querySelector('.qz-carta')?.scrollIntoView(); }"); pg.wait_for_function(FERMO)
        pg.screenshot(path=os.path.join(FOTO, 'quiz-tipi-' + n + '.png'))
MISURE = [(360, 780, 'light'), (360, 780, 'dark'), (844, 390, 'light'), (1024, 768, 'light')]

def sequenza(b):
    for w, h, tema in MISURE:
        for quale in ('seq', 'seqlunga'):
            n = f'{w}×{h} {tema} {quale}'; ctx, pg = apri(b, w, h, tema, quale)
            larg = pg.evaluate("() => [...document.querySelectorAll('[data-seq] > span')].map(e => e.offsetWidth / e.closest('.qz-opz').offsetWidth)")
            ok(min(larg) > .9, f'S1 {n}: le voci usano la larghezza ({min(larg):.2f})')
            pg.locator('.qz-cert [data-cert]').nth(1).click(); pg.locator('[data-seq]').first.click(); foto(pg, f'{quale}-{w}-{tema}-1')
            # ordine con almeno un errore e almeno un giusto: prima la prima voce, poi le altre dall'ultima
            pg.locator('[data-az=seqreset]').click()
            tot = pg.locator('[data-seq]').count()
            for i in [0] + list(range(tot - 1, 0, -1)): pg.locator(f'[data-seq="{i}"]').click()
            pg.wait_for_selector('.qz-verdetto'); pg.wait_for_function(FERMO); foto(pg, f'{quale}-{w}-{tema}-2')
            r = pg.evaluate("""() => [...document.querySelectorAll('.qz-seq li')].map(e => { const s = e.querySelector('svg'), q = s?.getBoundingClientRect(), g = document.createRange(); g.setStart(e, 0); g.setEnd(e, 1); const t = g.getBoundingClientRect();
              return { ok: e.classList.contains('ok'), segno: s?.querySelector('path').getAttribute('d') || '', parola: e.querySelector('.solo-lettori')?.textContent || '', libero: !!q && t.right <= q.left + .5 }; })""")
            ok(len(r) == tot and {x['segno'] for x in r if x['ok']} != {x['segno'] for x in r if not x['ok']} and all(x['segno'] and x['parola'] == ('Giusto.' if x['ok'] else 'Sbagliato.') for x in r) and any(x['ok'] for x in r) and any(not x['ok'] for x in r),
               f'S2 {n}: ogni riga ha segno e parola del suo esito ({[(x["ok"], x["parola"]) for x in r][:3]})')
            m = pg.evaluate(MIS, '.qz-seq li, .qz-seq li .tenue')
            ok(m['sw'] <= 0 and all(x['libero'] for x in r), f"S3 {n}: niente scorrimento laterale, testo libero dal segno (laterale {m['sw']})")
            ok(min(m['contrasti']) >= 4.5, f"S3 {n}: contrasto minimo {min(m['contrasti'])}")
            ctx.close()

with sync_playwright() as p:
    b = p.chromium.launch()
    sequenza(b)
    ok(not js, 'zero errori JS (%s)' % js[:3])
print('TUTTO OK' if not err else '%d FALLITI: %s' % (len(err), err)); srv.shutdown(); sys.exit(1 if err else 0)
