"""24/12/2026 (ok dell'utente): il calcolo dei piani è un pezzo a parte, motore-piano.js, che si carica al primo uso. 360 px, dati inventati, servizi spenti.
- S1 app.js non chiama le funzioni del pezzo (ci sono solo dopo il caricamento); fuori da app.js le chiamano solo i pezzi che arrivano dopo di lui;
- R1 rete assente quando serve: «Crea piano» e «Ricalcola» lo dicono, nessun piano nasce o cambia; tornata la rete, al tocco dopo funzionano senza ricaricare l'app;
- R2 rete lenta (5 s): l'app dice che sta caricando, poi il foglio si apre da solo;
- R3 il pezzo arriva da una versione diversa dell'app (N34/N39): non si esegue, frase e «Ricarica», il piano resta com'era;
- R4 il pezzo arriva guasto (una pagina HTML al posto del file): come senza rete;
- R5 fine quiz e unione fra dispositivi non hanno bisogno del pezzo.
Uso: python3 test/motore_piano.py"""
import glob, os, re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, ricalcolo_pronto
from comune_ricalcola import CREA

QUI = os.path.dirname(os.path.abspath(__file__)); RAD = os.path.join(QUI, '..'); DIST = os.environ.get('IMC_TEST_DIST') or os.path.join(RAD, 'dist')
srv, BASE = servi(DIST); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def leggi(f):
    with open(f, encoding='utf8') as x: return x.read()

# S1
m = leggi(os.path.join(RAD, 'src', 'su-richiesta', '07-motorepiano.ts')); i = m.rindex('return {'); nomi = set(re.findall(r'\w+', m[i + 8:m.index('}', i)]))
def usa(t):
    diretti = set(re.findall(r'\bPianificatore\.(\w+)', t)); presi = {x.split(':')[0].strip() for g in re.findall(r'\{([^{}]*)\}\s*=\s*Pianificatore\b', t) for x in g.split(',')}
    return sorted((diretti | presi) & nomi)
app = {os.path.basename(f): usa(leggi(f)) for f in glob.glob(os.path.join(RAD, 'src', '*.ts'))}; app = {k: v for k, v in app.items() if v}
altri = {os.path.basename(f) for f in glob.glob(os.path.join(RAD, 'src', 'su-richiesta', '*.ts')) if usa(leggi(f))}
DOPO = {'07-adattapiano.ts', '07-contiricalcolo.ts', '07-mappapiano.ts', '07-pianocrea.ts', '07-ricalcola.ts', '07-sceltaargomenti.ts'}   # piano-adatta, piano-mappa, piano-crea (con contiricalcolo: caricaChunk mette il motore prima); ricalcola.js parte da AdattaPiano.modifica; scegli-argomenti.js (N93) solo da ricalcola.js
ok({'creaPiano', 'scala', 'unitaDaStruttura'} <= nomi and usa('Pianificatore.creaPiano(1); const { scala } = Pianificatore;') == ['creaPiano', 'scala'], 'S1 il controllo riconosce le funzioni del pezzo (%d)' % len(nomi))
ok(not app, 'S1 app.js non chiama le funzioni di motore-piano.js (%s)' % app); ok(altri <= DOPO, 'S1 fuori le chiamano solo i pezzi caricati dopo (%s)' % sorted(altri - DOPO))
chi = [os.path.basename(f) for c in ('*.ts', 'su-richiesta/*.ts') for f in glob.glob(os.path.join(RAD, 'src', c)) if "caricaChunk('scegli-argomenti.js'" in leggi(f)]; ok(chi == ['07-ricalcola.ts'], 'S1 scegli-argomenti.js si carica solo da «Ricalcola», col motore già pronto (%s)' % chi)

AVV = "() => [...document.querySelectorAll('#avvisi .avviso')].map(x => x.dataset.testo || x.textContent).join(' | ')"
PIANI = "() => Studio.pkPiani().filter(p => PianiAI.eAI(p)).map(p => JSON.stringify(p)).sort()"
PULISCI = "() => document.querySelectorAll('#avvisi .avviso, .aiuto').forEach(x => x.remove())"
MOTORE = re.compile(r'/motore-piano\.js')
with sync_playwright() as pw:
    br = pw.chromium.launch()
    def pagina(piano=None):
        """Con `piano` il piano nasce prima, in un'altra pagina: qui il pezzo non è ancora arrivato."""
        ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(ctx, forza=True); pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
        if piano:
            pg.evaluate("c => Stato.salva({ id: 'mat-' + c[0], type: 'materia', updatedAt: 0, codice: c[0], nome: c[1] }, true)", piano); pg.evaluate(CREA, [*piano, 8, 25, {'gradino': 1}, 'ai-r1']); pg.evaluate("() => Stato.svuotaCoda ? Stato.svuotaCoda() : new Promise(f => setTimeout(f, 800))"); pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => Studio.pkPiani().some(p => p.id === 'ai-r1')")
        ok(pg.evaluate("() => typeof MotorePiano === 'undefined' && typeof Pianificatore.creaPiano === 'undefined'"), 'all’avvio il pezzo non c’è'); pg.evaluate(PULISCI); return ctx, pg
    def crea(pg): pg.evaluate("() => { void PianiAI.apri(); }")
    def ricalcola(pg): pg.evaluate("() => { void PianiAI.adatta(A => A.modifica(Studio.pkPiani().find(p => p.id === 'ai-r1'))); }")   # senza restituire la promessa: con la rete ferma evaluate aspetterebbe per sempre
    aperto = {'crea': lambda pg: pg.wait_for_selector('.pai-base .prof-riga'), 'ricalcola': lambda pg: ricalcolo_pronto(pg)}

    for cosa, piano in (('crea', None), ('ricalcola', ['STO', 'Modern History'])):
        fai = crea if cosa == 'crea' else ricalcola
        for come, nome in (('assente', 'R1 rete assente'), ('html', 'R4 file guasto')):
            ctx, pg = pagina(piano); prima = pg.evaluate(PIANI)
            pg.route(MOTORE, (lambda r: r.abort()) if come == 'assente' else (lambda r: r.fulfill(body='<!doctype html><p>portale</p>', content_type='text/javascript')))
            n = len(err); fai(pg); pg.wait_for_function("() => document.querySelector('#avvisi .avviso')"); t = pg.evaluate(AVV)
            if come == 'html': err[n:] = [x for x in err[n:] if 'Unexpected token' not in x]   # l'errore di sintassi è quello del file finto
            ok('non disponibile: controlla la connessione.' in t and 'Error' not in t and pg.locator('.pai-base, .ric').count() == 0 and pg.evaluate(PIANI) == prima, '%s, %s: lo dice, niente si apre, nessun piano cambia (%s)' % (nome, cosa, t))
            pg.unroute(MOTORE); pg.evaluate(PULISCI); fai(pg); aperto[cosa](pg); ok(pg.evaluate(PIANI) == prima, '%s, %s: al tocco dopo si apre, senza ricaricare' % (nome, cosa)); ctx.close()

        ctx, pg = pagina(piano); fermi = []; pg.route(MOTORE, lambda r: fermi.append(r)); pg.locator('.tabbar button').first.click(); fai(pg)
        pg.wait_for_function("() => /Rete lenta/.test([...document.querySelectorAll('#avvisi .avviso')].map(x => x.textContent).join())", timeout=9000); ok(pg.locator('.pai-base, .ric').count() == 0, 'R2 rete lenta, %s: lo dice e aspetta' % cosa)
        fermi[0].continue_(); aperto[cosa](pg); ok(len(fermi) == 1, 'R2 rete lenta, %s: arrivato il pezzo si apre da solo, una richiesta sola (%d)' % (cosa, len(fermi))); ctx.close()

        # una build uscita a metà: stesso file con un altro segno di versione; col timer in corso l'app non si ricarica da sola
        ctx, pg = pagina(piano); prima = pg.evaluate(PIANI); pg.evaluate("() => localStorage.setItem('imc-timer', JSON.stringify({ inizio: Date.now(), durata: 25, fase: 'studio' }))"); altra = re.sub(r'IB="\w{4}"', 'IB="zzzz"', leggi(os.path.join(DIST, 'motore-piano.js')), count=1); ok('IB="zzzz"' in altra, 'R3 il file finto ha un altro segno di versione')
        pg.route(MOTORE, lambda r: r.fulfill(body=altra, content_type='text/javascript')); fai(pg); pg.locator('#avvisi .avviso-azione', has_text='Ricarica').wait_for()
        ok(pg.locator('.pai-base, .ric').count() == 0 and pg.evaluate(PIANI) == prima, 'R3 versione cambiata a metà, %s: frase e «Ricarica», niente si apre, il piano resta com’era (%s)' % (cosa, pg.evaluate(AVV))); ctx.close()

    # R5: quello che serve subito resta in app.js
    ctx, pg = pagina(); r = pg.evaluate("() => ['livelliDi', 'finestraFinale', 'consumaBuffer', 'riassorbi', 'attivaDeload', 'aggiornaDeload', 'normalizzaProfilo', 'occupatoDaApp', 'monitoraAffaticamento'].filter(k => typeof Pianificatore[k] !== 'function')")
    ok(not r, 'R5 fine quiz, de-load, unione e profilo: funzioni pronte senza il pezzo (%s)' % r); ctx.close(); br.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\nERRORI: %d %s' % (len(err), err[:4])); raise SystemExit(1 if err else 0)
