"""23/12/2026 (foto dell'utente): nelle carte nate dagli errori dei quiz si leggeva solo l'ultima parola della risposta, il resto era spiegazione.
- A: la risposta si legge tutta, a 360 px, su iPad e col testo a 1,25; la spiegazione è chiusa sotto e si apre con un tocco, senza dare un voto.
- B: in «Scelta» le opzioni sono risposte, senza spiegazione; in «Scrivi» la risposta breve giusta è giusta.
- C: una carta scritta dall'utente con più paragrafi resta intera. D: 🔊 legge la risposta, poi la spiegazione solo se la si apre.
- E: le carte nuove tengono come spiegazione la frase «In sintesi».
Uso: python3 test/carte_risposta.py [cartella foto]"""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, FERMO
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
SP = "Cosa chiede: la forma ionica dei due gruppi di un amminoacido in acqua neutra. Il concetto: gli amminoacidi sono acidi e basi deboli; a pH neutro il gruppo carbossilico perde un protone e quello amminico ne acquista uno. Passaggio 1: il gruppo carbossilico cede il protone e diventa negativo…"
R = ['Il gruppo carbossilico perde un protone, il gruppo amminico ne acquista uno', 'Resta neutro', 'By hydrogen bonds between base pairs', 'Il legame peptidico unisce il gruppo carbossilico di un amminoacido al gruppo amminico del successivo, con perdita di una molecola di acqua, e ha carattere parziale di doppio legame che ne impedisce la rotazione']
DATI = """([R, SP]) => { Stato.salva({ id: 'mz-err-x', type: 'mazzo', updatedAt: 0, nome: 'Struttura' }, true); Stato.salva({ id: 'mz-mio', type: 'mazzo', updatedAt: 0, nome: 'Mie' }, true);
  R.forEach((r, k) => Stato.salva({ id: 'cr-' + k, type: 'carta', updatedAt: 0, mazzo: 'mz-err-x', tipo: 'base', f: 'Domanda ' + k + ': che cosa succede in acqua neutra?', r: r + '\\n\\n' + SP }, true));
  Stato.salva({ id: 'cr-mia', type: 'carta', updatedAt: 0, mazzo: 'mz-mio', tipo: 'base', f: 'Le tre fasi?', r: 'Prima fase\\n\\nSeconda fase\\n\\nTerza fase' }, true); document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove());
  window.__detti = []; Ascolta.dici = f => { window.__detti.push(f().join(' ')); }; window.__voti = 0; const v = Carte.valuta; Carte.valuta = (...a) => { window.__voti++; return v(...a); }; }"""
APRI = "([id, m]) => { document.querySelectorAll('.visore').forEach(x => x.remove()); const i = imp(); i.modoCarte = m; Stato.salva(i, true); avviaCarte(undefined, 'Prova', { coda: Carte.voci().filter(v => !v.rev && v.c.id === id) }); }"
VEDE = """() => { const c = document.querySelector('.carta-faccia.retro').getBoundingClientRect(), g = document.createRange(), e = document.querySelector('.carta-risposta') || document.querySelector('.carta-faccia.retro'); g.selectNodeContents(e); const r = g.getBoundingClientRect(), v = document.querySelector('.carte-voti').getBoundingClientRect();
  return { dentro: r.top >= c.top && r.bottom <= c.bottom && r.left >= c.left && r.right <= c.right, sopraVoti: c.bottom <= v.top + 1, testo: e.innerText.trim(), voti: v.bottom <= innerHeight, largo: document.documentElement.scrollWidth <= innerWidth }; }"""
with sync_playwright() as p:
    b = p.chromium.launch(); foto = sys.argv[1] if len(sys.argv) > 1 else ''
    def pagina(w, h, scala=1, tema='light'):
        c = b.new_context(viewport={'width': w, 'height': h}, color_scheme=tema, service_workers='block', locale='it-IT', timezone_id='Europe/Rome'); chiudi_rete(c, forza=True); g = c.new_page(); g.set_default_timeout(8000)
        g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.goto(ruolo_url(BASE + 'index.html', 'owner')); g.wait_for_selector('.tabbar'); g.evaluate(DATI, [R, SP]); g.evaluate("s => document.documentElement.style.setProperty('--scala', String(s))", scala); return g
    for w, h, s, tema in ((360, 780, 1, 'light'), (360, 780, 1.25, 'dark'), (820, 1180, 1, 'dark'), (844, 390, 1, 'light')):
        g = pagina(w, h, s, tema)
        for k in (0, 1, 3):
            g.evaluate(APRI, ['cr-%d' % k, 'gira']); g.locator('.carte-mostra').click(); g.wait_for_selector('.carte-voti'); g.wait_for_function(FERMO); x = g.evaluate(VEDE)
            ok(x['dentro'] and x['sopraVoti'] and x['largo'] and x['testo'] == R[k], '%d×%d a %s: risposta di %d caratteri tutta nella carta %s' % (w, h, s, len(R[k]), '' if x['testo'] == R[k] else x))
            ok(x['voti'] or k == 3, '%d×%d a %s: i voti si vedono senza scorrere' % (w, h, s))
            if foto: g.screenshot(path='%s/carta_%d_%s_%d.png' % (foto, w, s, k))
        d = g.locator('.carta-perche'); ok(d.count() == 1 and not g.locator('.carta-perche > div').is_visible(), 'la spiegazione è chiusa')
        g.locator('.carta-perche summary').click(); g.locator('.carta-perche > div').wait_for(); t = g.inner_text('.carta-perche'); ok('Cosa chiede' not in t and 'Il concetto' in t, 'la spiegazione non ripete la domanda'); ok(g.evaluate("window.__voti") == 0 and 'Passaggio 1' in g.inner_text('.carta-perche') and g.evaluate(VEDE)['sopraVoti'], 'un tocco la apre, senza dare un voto')
        if foto: g.wait_for_function(FERMO); g.screenshot(path='%s/carta_%d_%s_aperta.png' % (foto, w, s))
        g.context.close()
    g = pagina(360, 780)
    g.evaluate(APRI, ['cr-0', 'scelta']); g.wait_for_selector('.carte-opzioni'); o = g.locator('.carte-opzioni .opzione > span:last-child').all_inner_texts()
    ok(len(o) >= 3 and all(x in R + ['Prima fase Seconda fase Terza fase'] for x in o), 'B: in «Scelta» solo risposte (%s)' % [x[:40] for x in o])
    g.evaluate(APRI, ['cr-1', 'scrivi']); g.locator('.carte-campo').fill('resta neutro'); g.locator('.carte-scrivi button').click(); ok(g.locator('.carte-campo.giusta').count() == 1, 'B: in «Scrivi» la risposta breve giusta è giusta')
    g.evaluate(APRI, ['cr-mia', 'gira']); g.locator('.carte-mostra').click(); ok(all(x in g.inner_text('.carta-faccia.retro') for x in ('Prima fase', 'Seconda fase', 'Terza fase')) and g.locator('.carta-perche').count() == 0, 'C: la carta scritta a mano resta intera')
    # D (23/12): nel mazzo degli errori, una risposta a paragrafi scritta o cambiata dallo studente non è una spiegazione
    g.evaluate("() => { const f = 'Le fasi?'; Stato.salva({ id: 'cr-p', type: 'carta', updatedAt: 0, mazzo: 'mz-err-x', tipo: 'base', f, r: 'Profase\\n\\nMetafase\\n\\nAnafase' }, true); Stato.salva({ id: 'cr-m', type: 'carta', updatedAt: 0, mazzo: 'mz-err-x', tipo: 'base', f, gen: 'vecchia', r: 'Le fasi sono:\\n\\n- una\\n- due' }, true); Stato.salva({ id: 'cr-g', type: 'carta', updatedAt: 0, mazzo: 'mz-err-x', tipo: 'base', f, gen: Carte.hash(f + '\\nTre\\n\\nPerché sì.'), r: 'Tre\\n\\nPerché sì.' }, true); Stato.salva({ id: 'cr-i', type: 'carta', updatedAt: 0, mazzo: 'mz-err-x', tipo: 'base', f, r: '![x](a.png)\\n\\nIl concetto: figura' }, true); }")
    x = g.evaluate("() => ['cr-p', 'cr-m', 'cr-g', 'cr-i'].map(k => partiCarta(Stato.prendi(k)))"); ok([bool(y[1]) for y in x] == [False, False, True, False] and x[2][0] == 'Tre', 'C: si separa solo la spiegazione scritta dall’app (%s)' % [y[0][:20] for y in x])
    g.evaluate(APRI, ['cr-3', 'gira']); a = g.evaluate("document.querySelector('.carta').getBoundingClientRect().height"); ok(a <= 232 and g.locator('.carta-faccia.retro[aria-hidden=true]').count() == 1, 'prima del giro la carta non dice quanto è lunga la risposta, nemmeno al lettore di schermo (%.0f px)' % a)
    g.locator('.carta').focus(); g.keyboard.press('Enter'); ok(g.locator('.carta.girata').count() == 1 and g.evaluate("document.activeElement.classList.contains('carta')") and g.locator('.carta-faccia.retro[aria-hidden]').count() == 0, 'Invio gira la carta e il fuoco resta lì')
    g.locator('.carta-perche summary').click(); g.wait_for_function(FERMO); q = g.locator('.carta-perche > div').bounding_box(); g.mouse.move(q['x'] + 40, q['y'] + 10); g.mouse.down(); g.mouse.move(q['x'] + 150, q['y'] + 80, steps=4); g.mouse.up(); ok(g.evaluate("window.__voti") == 0, 'scorrere in diagonale leggendo non dà un voto')
    g.evaluate("() => { window.__detti = []; }"); g.evaluate(APRI, ['cr-0', 'gira']); g.locator('.carte-mostra').click(); d = g.evaluate("window.__detti"); ok(d[-1] == R[0], 'D: la voce legge la risposta (%s)' % d[-1][:90])
    g.locator('.carta-perche summary').click(); g.wait_for_function("() => window.__detti.length >= 3"); ok('Il concetto' in g.evaluate("window.__detti")[-1], 'D: aperta la spiegazione, la legge')
    g.evaluate("async () => { await caricaMotoreStudio(); await caricaStrumentiQuiz(); }")
    x = g.evaluate("sp => FineQuiz.candidati([{ id: 'q', q: 'Che carica ha?', giusta: 'Zero', spieg: sp + ' In sintesi: a pH neutro le due cariche si annullano.', ok: false }])[0].r", SP); ok(x == 'Zero\n\na pH neutro le due cariche si annullano.', 'E: carta nuova, spiegazione = la sintesi (%s)' % x[:80])
    g.context.close(); b.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
