"""Variante L, blocco 3 (11/12/2026 notte, docs/architettura/quiz-variante-L.md): F lato quiz. Una domanda nata senza «perché» dei distrattori
(imc-quiz-perche = 'richiesta', ew vuoti) li riceve solo quando lo studente sbaglia: «🎯 Perché ho sbagliato» (Neuro.imbuto, 07-quizapp.ts).
⭐ Universalità: una domanda di biologia con fonte italiana e una di economia con fonte inglese, stesse attese (solo frase citata e struttura).
- A: con l'AI la micro-chiamata riceve la frase citata dalla fonte (prima non c'era: spiegazione non ancorata al libro); una sola chiamata,
  la spiegazione si salva e al secondo tocco torna senza rete.
- B: senza AI (nessuna chiave) si mostra la frase citata, non «Nessuna spiegazione pronta».
- C: rete giù (la micro-chiamata fallisce) → la frase citata, non l'errore.
- D: domanda con i suoi «perché» scritti prima (braccio A): si mostra quello, nessuna chiamata (livello 1 invariato).
- E: senza frase citata né pagina e senza AI resta il messaggio di prima (nessun testo inventato).
- G: senza frase citata ma con la pagina (sourceRef), senza AI → «Rileggi p. N» (allineamento del blocco 3, 3).
- H: il motivo dell'errore scelto dallo studente non si chiama come il tasto AI (allineamento del blocco 3, 1).
- F: voce tutorial «perche» in ELENCO (Aiuti), mostrata al primo errore sul tasto (portato in vista: il visore non scorre, overflow: clip);
  a 360 px niente scorrimento orizzontale; nessun errore JS.
Servizi simulati: IA.testo finto (registra il prompt) o in errore, rete esterna bloccata."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
url = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

DOMANDE = {
    'it': {'q': 'Che cosa usa il trasporto attivo primario per spostare ioni contro gradiente?', 'o': ['ATP', 'Proteine canale passive', 'Il solo gradiente osmotico', 'La pressione idrostatica', 'Vescicole di esocitosi'],
           'cit': 'Il trasporto attivo primario usa ATP per spostare ioni contro gradiente.'},
    'en': {'q': 'Che cosa crea un prezzo massimo fissato sotto l\'equilibrio?', 'o': ['Una carenza persistente', 'Un eccesso di offerta', 'Un aumento del prezzo', 'Nessun effetto sul mercato', 'Una riduzione della domanda'],
           'cit': 'A price ceiling below equilibrium creates a persistent shortage in the market.'},
}
APRI = """([d0, ew, chiave, rete, cit, pag]) => { localStorage.removeItem('imc-groq-chiave'); if (chiave) localStorage.setItem('imc-groq-chiave', 'gsk_x');
  window._chiesto = []; IA.testo = async (m) => { _chiesto.push(m.map(x => x.content).join('\\n')); if (!rete) throw new Error('Failed to fetch');
    return { testo: 'Hai scelto un **meccanismo passivo**: la fonte dice che serve ATP.', modello: 'finto' }; };
  Stato.tutti('spiegazione').forEach(s => Stato.elimina ? Stato.elimina(s.id) : 0);
  const t = trovaScheda('C-3.1.1-1'), d = { id: 'q-f-' + Math.random().toString(36).slice(2, 7), sk: t.s.id, t: 'mcq', lv: 'Sbarramento', q: d0.q, o: d0.o, ew,
    e: ['Cosa chiede: il punto', 'Il concetto: la frase citata (p. 11)', 'Passaggio 1: escludi le altre', 'In sintesi: la corretta'], ...(cit ? { cit: [{ t: d0.cit, f: 'Libro, p. 11' }] } : {}), ...(pag ? { sourceRef: { pagina: pag } } : {}) };
  QuizApp.apri(t.pk, t.m, t.micro, t.s, () => [d]); }"""

def sbaglia(pg, giusta):
    pg.wait_for_selector('.qz-opz-b')
    if pg.locator('[data-cert="2"]').count(): pg.click('[data-cert="2"]')
    bt = pg.locator('.qz-opz-b')
    for i in range(bt.count()):
        if not bt.nth(i).inner_text().strip().endswith(giusta): bt.nth(i).click(); return
def perche(pg):
    pg.wait_for_selector('[data-ai=perche]', timeout=5000)
    pg.evaluate("document.querySelectorAll('.aiuto').forEach(x => x.remove())")
    pg.click('[data-ai=perche]'); pg.wait_for_function("() => { const b = document.querySelector('.qz-ai'); return b && !/Genero la spiegazione/.test(b.textContent) && !!b.querySelector('.qz-ai-testo, p.tenue'); }", timeout=8000)
    if '*' in pg.inner_text('.qz-ai'): ok(False, 'asterischi a schermo: ' + pg.inner_text('.qz-ai')[:80])   # 22/12 notte: «**così**» si vedeva
    return pg.inner_text('.qz-ai'), pg.evaluate('_chiesto.slice()')
def chiudi(pg):
    pg.evaluate("document.querySelectorAll('.aiuto').forEach(x => x.remove())")
    if pg.locator('.qz-chiudi, [data-az=chiudi]').count(): pg.locator('.qz-chiudi, [data-az=chiudi]').first.click()
    pg.evaluate("document.querySelectorAll('.foglio, .qz, .visore').forEach(x => x.remove())")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.add_init_script("window.__aiutiAuto = true")
    pg.goto(url); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => typeof QuizApp !== 'undefined' && !!trovaScheda('C-3.1.1-1')")
    for lingua, d0 in DOMANDE.items():
        pg.evaluate(APRI, [d0, [], True, True, True])
        if lingua == 'it':   # il fumetto di «Strumenti» (primo uso del quiz) chiuso dall'utente: uno alla volta
            for _ in range(3):   # prima può arrivare quello di Oggi (la schermata sotto il quiz)
                pg.wait_for_selector('.aiuto button', timeout=5000); t = pg.inner_text('.aiuto')
                pg.evaluate("document.querySelector('.aiuto button').click()"); pg.wait_for_selector('.aiuto', state='detached')
                if 'Strumenti' in t: break
        sbaglia(pg, d0['o'][0])
        if lingua == 'it':
            attesa(lambda: pg.wait_for_function("() => /Perché ho sbagliato/.test(document.querySelector('.aiuto')?.textContent || '')", timeout=5000))
            aiuto = pg.evaluate("() => { const a = document.querySelector('.aiuto'); return a ? a.textContent : ''; }")
            ok('Perché ho sbagliato' in aiuto or 'perché' in aiuto.lower(), 'F: al primo errore il fumetto tutorial sul tasto «Perché ho sbagliato» (%s)' % aiuto[:90])
            pg.screenshot(path='test/artifacts/perche-tutorial-360.png')
            fermo = pg.evaluate("[document.querySelector('.visore').scrollTop, (() => { const r = document.querySelector('[data-ai=perche]').getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; })()]")
            ok(fermo == [0, True], 'F: il fumetto porta il tasto in vista senza far scorrere il quiz fuori dallo schermo (visore.scrollTop, tasto visibile = %s)' % fermo)
        testo, chiesto = perche(pg)
        ok(len(chiesto) == 1 and d0['cit'] in chiesto[0], 'A %s: la micro-chiamata riceve la frase citata (%d chiamate; %s)' % (lingua, len(chiesto), (chiesto[0][-160:] if chiesto else '')))
        ok('la fonte dice che serve ATP' in testo, 'A %s: spiegazione mostrata (%s)' % (lingua, testo[-80:].replace('\n', ' ')))
        salvate = pg.evaluate("Stato.tutti('spiegazione').filter(s => !s.deleted).length")
        ok(salvate >= 1, 'A %s: spiegazione salvata (%d)' % (lingua, salvate))
        if lingua == 'it': pg.screenshot(path='test/artifacts/perche-ai-360.png')
        chiudi(pg)
        pg.evaluate(APRI, [d0, [], False, True, True]); sbaglia(pg, d0['o'][0]); testo, chiesto = perche(pg)
        ok(d0['cit'] in testo and 'Nessuna spiegazione pronta' not in testo and not chiesto, 'B %s: senza AI la frase citata (%s)' % (lingua, testo[-110:].replace('\n', ' ')))
        if lingua == 'en': pg.screenshot(path='test/artifacts/perche-senza-ai-360.png')
        chiudi(pg)
        pg.evaluate(APRI, [d0, [], True, False, True]); sbaglia(pg, d0['o'][0]); testo, chiesto = perche(pg)
        ok(d0['cit'] in testo and 'Failed' not in testo, 'C %s: rete giù → la frase citata (%s)' % (lingua, testo[-110:].replace('\n', ' ')))
        chiudi(pg)
    d0 = DOMANDE['it']
    pg.evaluate(APRI, [d0, ['«Proteine canale passive» sono passive: non spostano contro gradiente.', '«Il solo gradiente» non basta.', '«La pressione idrostatica» non c\'entra.', '«Vescicole» servono ad altro.'], True, True, True])
    sbaglia(pg, d0['o'][0]); testo, chiesto = perche(pg)
    ok(not chiesto and ('passive' in testo or 'non basta' in testo or 'non c\'entra' in testo or 'ad altro' in testo), 'D: «perché» già scritto → mostrato, nessuna chiamata (%s)' % testo[-80:].replace('\n', ' '))
    chiudi(pg)
    pg.evaluate(APRI, [d0, [], False, True, False]); sbaglia(pg, d0['o'][0]); testo, chiesto = perche(pg)
    ok('Nessuna spiegazione pronta' in testo and not chiesto, 'E: senza citazione e senza AI il messaggio di prima (%s)' % testo[-80:].replace('\n', ' '))
    nomi = pg.evaluate("[document.querySelector('[data-causa-quiz] p')?.textContent || '', document.querySelector('[data-ai=perche]')?.textContent || '']")
    ok(nomi[0] and 'Perché ho sbagliato' not in nomi[0], 'H: il motivo scelto dallo studente non si chiama come il tasto AI (%s | %s)' % tuple(nomi))
    chiudi(pg)
    for lingua, pag in (('it', '47'), ('en', 'xii')):   # struttura del libro: numero di pagina arabo o romano, nessuna frase citata
        pg.evaluate(APRI, [DOMANDE[lingua], [], False, True, False, pag]); sbaglia(pg, DOMANDE[lingua]['o'][0]); testo, chiesto = perche(pg)
        if lingua == 'it': pg.screenshot(path='test/artifacts/perche-pagina-360.png')
        ok(('p. ' + pag) in testo and 'Nessuna spiegazione pronta' not in testo and not chiesto, 'G %s: senza frase citata ma con la pagina, senza AI → rimanda alla pagina (%s)' % (lingua, testo[-90:].replace('\n', ' ')))
        chiudi(pg)
    largo = pg.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    ok(largo, 'F: a 360 px niente scorrimento orizzontale')
    voce = pg.evaluate("(async () => { if (typeof Aiuti === 'undefined') await caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined'); return (Aiuti.ELENCO.find(a => a.id === 'perche') || {}).testo || ''; })()")
    ok('Perché ho sbagliato' in voce, 'F: voce «perche» in ELENCO (%s)' % voce[:90])
    ok(not pagina_err, 'F: nessun errore JS (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
