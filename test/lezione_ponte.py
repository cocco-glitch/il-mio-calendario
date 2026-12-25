"""25/12/2026 (soglia L5 di D): la stessa lezione aperta nella PWA e nell'app dentro Claude, con il ponte vero (Ponte.forse, daPwa, versoPwa, daClaude) e le due build.
- D risposta data nella PWA, risposta e correzione date in Claude, tutte e due le lezioni aperte: dopo lo scambio e un altro tocco da ogni parte ci sono tutte, uguali di qua e di là;
- E lezione eliminata da una parte mentre l'altra la tiene aperta, nei due versi: non ricompare e chi legge lo sa.
Simulati: i file su Drive (in comune, window.__files), il connettore di Claude, la correzione (Correggi.applica, come il pulsante). Risposte e «Avanti» sono i pulsanti veri. 360 px, IT e EN, due materie.
Uso: python3 test/lezione_ponte.py"""
import json, os, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA
QUI = os.path.dirname(os.path.abspath(__file__)); RAD = os.path.join(QUI, '..'); ART = os.environ.get('IMC_TEST_ART')
if not ART: subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True); ART = os.path.join(RAD, 'dist-artefatto')
srv1, B1 = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(RAD, 'dist')); srv2, B2 = servi(ART); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:400]))
    if not c: err.append(m)
src = open(os.path.join(QUI, 'ponte_dati.py'), encoding='utf8').read()
def pezzo(n): i = src.index(n + ' = """') + len(n) + 6; return src[i:src.index('"""', i)]
PWA, VIS = pezzo('DRIVE_PWA'), pezzo('VISORE')
C = {'it': ('Anatomia', ['Il plesso nasce dal collo.', 'I tronchi sono quattro.'], 'I tronchi sono tre.', 'Da dove nasce il plesso?'), 'en': ('Statistics', ['A sample is drawn from a population.', 'The mean of the samples is skewed.'], 'The mean of the samples is normal.', 'What is a sample?')}
def lez(c):
    q = lambda t: dict(q=t, opts=['uno', 'due', 'tre', 'quattro'], giusta='uno', esiti=[], spieg='Spiega.')
    s = [dict(concetto=x, pagine=[i + 1], testo='\n\n'.join(c[1]), livello='media', domande=[q(c[3] + str(k)) for k in (1, 2)], vista=0) for i, x in enumerate(['Primo', 'Secondo'])]
    return dict(id='lz-x', type='lezione', v=1, updatedAt=0, fileId='lib-x', pagine=[1, 2], titolo='T', materia=c[0], livello='media', schermate=s, pos=0)
STATO = "() => { const l = Stato.prendi('lz-x'), s = l && l.schermate[0]; return s ? [s.testo.split('\\n\\n')[1], s.domande.map(d => (d.esiti || []).join())] : null; }"
with sync_playwright() as p:
    b = p.chromium.launch()
    for lin, c in C.items():
        def pagina(base, init=''):
            k = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block'); k.route('**/accounts.google.com/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto')); k.add_init_script(MASCOTTE_SPENTA + ';' + init)
            g = k.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.goto(base + 'index.html'); g.wait_for_selector('.tabbar'); return g
        def apri(g):
            g.evaluate("async () => { await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'); await Lezione.apri('lib-x', [1, 2], { id: 'lz-x' }); }"); g.wait_for_selector('.visore .qz-lett')
        porta = lambda da, a: a.evaluate("f => { window.__files = f; }", da.evaluate("() => __files"))
        def scambio():   # PWA → Claude → PWA → Claude
            for _ in (1, 2):
                P.evaluate("async () => { await caricaFontiDrive(); await Ponte.daClaude(); await Ponte.forse(Date.now(), true); await Stato.scritto(); }"); porta(P, A)
                A.evaluate("async () => { await caricaFontiDrive(); await Ponte.aggiorna(true); await Ponte.versoPwa(); await Stato.scritto(); }"); porta(A, P)
            P.evaluate("async () => { await Ponte.daClaude(); await Stato.scritto(); }")
        def rispondi(g, k, t): g.locator('.visore .lz-q', has_text=c[3] + k).locator('.qz-opz-b', has_text=t).click(); g.locator('.visore .lz-q', has_text=c[3] + k).locator('.qz-verdetto').wait_for()
        def tocca(g, t, poi): g.locator('.visore button', has_text=t).first.click(); g.locator('.lz-pos', has_text=poi).wait_for()
        P = pagina(B1); P.evaluate(PWA); P.evaluate("""async ([l, m]) => { await Stato.salva({ id: 'lib-x', type: 'libro', updatedAt: 0, nome: 'L', materia: m, fonte: 'auto', mappa: null, pdf: [{ nome: 'x.pdf', id: 'locale-x', versione: 'v', pagine: 3 }] });
          await Stato.salva(l); await caricaFontiDrive(); await Ponte.forse(); await Stato.scritto(); }""", [lez(c), c[0]])
        A = pagina(B2, VIS.replace('__FILES__', json.dumps(P.evaluate("() => __files")))); A.wait_for_function("() => typeof Stato !== 'undefined' && !!Stato.prendi('lz-x')", timeout=15000)
        # D
        apri(P); apri(A); rispondi(P, '1', 'uno'); rispondi(A, '2', 'due')
        A.evaluate("async ([da, a]) => { await caricaChunk('correggi.js', () => typeof Correggi !== 'undefined'); const l = Stato.prendi('lz-x'); Correggi.applica(l, l.schermate[0], [{ t: Date.now(), p: 1, da, a }]); await Stato.scritto(); }", [c[1][1], c[2]])
        scambio(); att = [c[2], ['1', '0']]; r = [g.evaluate(STATO) for g in (P, A)]; ok(r == [att, att], 'D %s: scambiate a lezioni aperte' % lin, r)
        for g in (P, A): tocca(g, 'Avanti', 'Secondo'); tocca(g, 'Indietro', 'Primo')
        r = [g.evaluate(STATO) for g in (P, A)]; ok(r == [att, att], 'D %s: dopo «Avanti» e «Indietro» da tutte e due le parti non si è perso niente' % lin, r)
        r = [c[2] in g.locator('.visore .lz-testo').first.inner_text() for g in (P, A)]; ok(r == [True, True], 'D %s: la correzione si legge su tutte e due' % lin, r)
        scambio(); r = [g.evaluate(STATO) for g in (P, A)]; ok(r == [att, att], 'D %s: uguali anche dopo un altro scambio' % lin, r)
        # E
        for chi, altro, n in ((P, A, 'dalla PWA'), (A, P, 'da Claude')):
            if chi is A:
                l = lez(c); l['id'] = 'lz-y'; P.evaluate("async l => { await Stato.salva(l); await Stato.scritto(); }", l); scambio()
                for g in (P, A): g.evaluate("async () => { await Lezione.apri('lib-x', [1, 2], { id: 'lz-y' }); }"); g.locator('.lz-pos', has_text='Primo').last.wait_for()
            i = 'lz-x' if chi is P else 'lz-y'; chi.evaluate("i => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); Stato.elimina(i); return Stato.scritto(); }", i); scambio()
            altro.locator('.visore button', has_text='Avanti').last.click(); altro.locator('#avvisi', has_text='è stata eliminata da un altro dispositivo').wait_for(timeout=8000); scambio()
            r = [g.evaluate("i => !!Stato.prendi(i)", i) for g in (P, A)]; ok(r == [False, False], 'E %s: eliminata %s: chi legge lo sa e non ricompare' % (lin, n), r)
            altro.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())"); altro.evaluate("() => document.querySelectorAll('#avvisi > *').forEach(x => x.remove())")
        P.context.close(); A.context.close()
    b.close()
srv1.shutdown(); srv2.shutdown(); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); raise SystemExit(1 if err else 0)
