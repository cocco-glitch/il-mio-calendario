"""Voce (1) di B, 20/12: «i tutorial ricompaiono». Dispositivo con la memoria vuota (aggiornamento, artefatto riaperto, iPad nuovo):
le impostazioni sono quelle di default (updatedAt 1, senza aiutiVisti). Il primo fumetto mostrato salvava aiutiVisti = [quello] con
updatedAt = adesso: alla sync vinceva l'ultimo scritto e cancellava la lista lunga della nuvola, così ricomparivano tutti.
Ora: (A) aiuti e benvenuto aspettano la prima sync dell'avvio (Drive.primaSync, come C2); (B) aiutiVisti si unisce per insieme
(cresce soltanto); le altre liste delle impostazioni restano «vince l'ultimo» perché si possono anche togliere voci. 0 chiamate esterne."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

COLLEGA = "() => { Drive.programma = () => {}; Drive.sincronizza = async () => {}; Drive.stato.email = 'prova@example.com'; }"
SPIA = """() => { window.__attese = 0; const p = Drive.primaSync; Drive.primaSync = () => { window.__attese++; return p(); }; }"""
# dopo la sync Aiuti.dopo si richiama da solo: si conta la chiamata (il fumetto si apre dentro dopo(), in modo sincrono)
SPIA_DOPO = """() => { window.__dopo = 0; const d = Aiuti.dopo; Aiuti.dopo = (...a) => { window.__dopo++; return d(...a); }; }"""
IMP = "() => { const i = Stato.prendi('impostazioni'); return { visti: i.aiutiVisti || [], nasc: i.widgetNascosti || [], t: i.updatedAt }; }"

def pagina(b, auto=False):
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    if auto: ctx.add_init_script("window.__aiutiAuto = true")
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pe = []
    pg.on('pageerror', lambda e: pe.append(str(e)))
    return ctx, pg, pe

with sync_playwright() as p:
    b = p.chromium.launch()
    # 1. unione per insieme di aiutiVisti, in entrambi i versi; widgetNascosti resta «vince l'ultimo»
    ctx, pg, pe = pagina(b)
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    r = pg.evaluate("""() => { const i = Stato.prendi('impostazioni'), t = Date.now() - 60000;
        Stato.salva({ ...i, aiutiVisti: ['adesso'], widgetNascosti: ['nota'], updatedAt: t }, true); Stato.rec.get('impostazioni').updatedAt = t;
        // la nuvola, più nuova: altri aiuti visti e un widget rimostrato (tolto da widgetNascosti)
        Stato.unisci([{ ...i, aiutiVisti: ['studia', 'lungoesame'], widgetNascosti: [], updatedAt: t + 1000 }]);
        const a = Stato.prendi('impostazioni');
        return { visti: a.aiutiVisti.slice().sort(), nasc: a.widgetNascosti, t: a.updatedAt, piuNuovo: a.updatedAt > t + 1000 }; }""")
    ok(r['visti'] == ['adesso', 'lungoesame', 'studia'], 'nuvola più nuova: aiutiVisti = unione dei due insiemi %s' % r['visti'])
    ok(r['nasc'] == [], 'widgetNascosti resta «vince l\'ultimo»: il widget rimostrato altrove non torna nascosto %s' % r['nasc'])
    ok(r['piuNuovo'], 'unione con voci in più rispetto alla nuvola: updatedAt oltre quello remoto, così la sync la rispedisce')
    r = pg.evaluate("""() => { const i = Stato.prendi('impostazioni'), t = i.updatedAt;
        Stato.unisci([{ ...i, aiutiVisti: ['cqlaltre'], updatedAt: t - 5000 }]);   // nuvola più vecchia con un aiuto che qui manca
        const a = Stato.prendi('impostazioni'); return { visti: a.aiutiVisti.slice().sort(), t: a.updatedAt === t }; }""")
    ok('cqlaltre' in r['visti'] and len(r['visti']) == 4 and r['t'], 'nuvola più vecchia: le sue voci si aggiungono, updatedAt locale invariato %s' % r)
    n = pg.evaluate("() => { const i = Stato.prendi('impostazioni'); return Stato.unisci([{ ...i, aiutiVisti: ['studia'], updatedAt: i.updatedAt - 1 }]); }")
    ok(n == 0, 'nessuna voce nuova: nessun cambiamento (niente scritture né ridisegni inutili)')
    ok(not pe, 'nessun errore nella pagina %s' % pe[:2])
    ctx.close()

    # 2. memoria vuota, prima sync non ancora finita: nessun fumetto; dopo la sync, che porta gli aiuti già visti, nessun fumetto visto
    ctx, pg, pe = pagina(b, auto=True)
    ctx.add_init_script(COLLEGA.join(['window.addEventListener("DOMContentLoaded", () => { try { (', ')(); } catch (e) {} });']))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate(COLLEGA); pg.evaluate(SPIA)
    pg.evaluate("() => { window.__aperti = 0; new MutationObserver(() => { if (document.querySelector('.aiuto')) window.__aperti++; }).observe(document.body, { childList: true, subtree: true }); }")
    pg.evaluate("() => UI.vai ? UI.vai('oggi') : disegna()")
    pg.wait_for_function("() => window.__attese > 0", timeout=5000)   # Aiuti.dopo è partito (400 ms dopo il disegno) e aspetta la sync
    prima = pg.evaluate("() => ({ aperti: window.__aperti, fatta: Drive.primaFatta, visti: (Stato.prendi('impostazioni').aiutiVisti || []).length })")
    ok(prima['fatta'] is False and prima['aperti'] == 0 and prima['visti'] == 0, 'prima della prima sync: nessun fumetto e nessun aiuto segnato %s' % prima)
    tutti = pg.evaluate("() => caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined').then(() => Aiuti.ELENCO.map(a => a.id))")
    pg.evaluate(SPIA_DOPO)
    pg.evaluate("""ids => { const i = Stato.prendi('impostazioni'); Stato.unisci([{ ...i, aiutiVisti: ids, updatedAt: Date.now() - 86400000 }]); Drive.finePrima(); }""", tutti)
    pg.wait_for_function("() => window.__dopo > 0", timeout=5000)
    dopo = pg.evaluate("() => ({ aperti: window.__aperti, visti: (Stato.prendi('impostazioni').aiutiVisti || []).length })")
    ok(dopo['aperti'] == 0 and dopo['visti'] == len(tutti), 'dopo la sync con tutti gli aiuti già visti: nessun fumetto ricompare, lista intatta %s/%d' % (dopo, len(tutti)))
    ok(not pe, 'nessun errore nella pagina %s' % pe[:2])
    ctx.close()

    # 3. stessa situazione senza aiuti visti nella nuvola: il fumetto del primo uso arriva, ma solo dopo la sync
    ctx, pg, pe = pagina(b, auto=True)
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate(COLLEGA); pg.evaluate(SPIA); pg.evaluate("() => UI.vai ? UI.vai('oggi') : disegna()")
    pg.wait_for_function("() => window.__attese > 0", timeout=5000)
    ok(pg.locator('.aiuto').count() == 0, 'sync non finita: il fumetto aspetta')
    # 25/12: contato prima che parta qualunque timer (solo microtask): così è il richiamo di Aiuti.dopo a mostrarlo, non un ridisegno di passaggio, che lo faceva comparire anche col richiamo tolto
    n = pg.evaluate("async () => { await caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined'); Drive.finePrima(); for (let i = 0; i < 20; i++) await null; return document.querySelectorAll('.aiuto').length; }")
    ok(n == 1, 'sync finita: il fumetto del primo uso compare da sé, senza aspettare un ridisegno (uno solo: %d)' % n)
    ok(not pe, 'nessun errore nella pagina %s' % pe[:2])
    ctx.close()

    # 3b. lo stesso per gli aiuti chiamati per nome (Aiuti.uno: quiz, lezione…): aspetta la sync, poi compare da sé; se il posto non c'è più, niente
    for resta in (True, False):
        ctx, pg, pe = pagina(b)
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.evaluate(COLLEGA)
        r = pg.evaluate("""async resta => { await caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined'); const n = () => document.querySelectorAll('.aiuto').length, a = Aiuti.ELENCO.find(x => { document.querySelectorAll('.aiuto').forEach(y => y.remove()); Aiuti.uno(x.id, true); return n(); });
            document.querySelectorAll('.aiuto').forEach(y => y.remove()); const i = Stato.prendi('impostazioni'); await Stato.salva({ ...i, aiutiVisti: [] }); Aiuti.uno(a.id); const prima = n(); if (!resta) document.querySelector('#app, main, body > div').replaceChildren();
            Drive.finePrima(); for (let k = 0; k < 20; k++) await null; return [Drive.primaFatta, prima, n()]; }""", resta)
        ok(r == [True, 0, 1 if resta else 0], 'aiuto chiamato per nome, posto %s (%s)' % ('ancora lì: compare dopo la sync' if resta else 'sparito: non compare', r))
        ok(not pe, 'nessun errore nella pagina %s' % pe[:2]); ctx.close()
    # 4. benvenuto dell'ospite: aspetta la prima sync (il profilo arriva dalla nuvola)
    ctx, pg, pe = pagina(b)
    pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
    # navigator.webdriver spegne il benvenuto nei test: qui si finge un browser normale solo per la domanda
    r = pg.evaluate("""() => { Drive.stato.email = 'prova@example.com'; Object.defineProperty(navigator, 'webdriver', { get: () => false, configurable: true });
        const prima = [Drive.primaFatta, Dominio.serveBenvenuto()]; Drive.finePrima(); return [...prima, Dominio.serveBenvenuto()]; }""")
    ok(r == [False, False, True], 'benvenuto: no prima della prima sync, sì dopo (profilo assente) %s' % r)
    ctx.close()
    # 5. memoria vuota (localStorage perso, app iOS) + nuvola con il profilo, oppure con «benvenuto saltato»: nessun tour
    for caso, nuvola in (('profilo', "Stato.unisci([{ id: 'profilo', type: 'profilo', updatedAt: Date.now() - 60000, modalita: 'standard', benvenuto: true }])"),
                         ('saltato', "Stato.unisci([{ ...Stato.prendi('impostazioni'), onboardingSaltato: true, updatedAt: Date.now() - 60000 }])")):
        ctx, pg, pe = pagina(b)
        pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
        r = pg.evaluate("""() => { Drive.stato.email = 'prova@example.com'; Object.defineProperty(navigator, 'webdriver', { get: () => false, configurable: true });
            try { localStorage.removeItem('imc-onboarding-saltato'); } catch (e) {}
            const prima = Dominio.serveBenvenuto(); %s; Drive.finePrima(); return [prima, Dominio.serveBenvenuto()]; }""" % nuvola)
        ok(r == [False, False], 'nuvola con %s, memoria vuota: il tour non riparte né prima né dopo la sync %s' % (caso, r))
        ok(not pe, 'nessun errore nella pagina %s' % pe[:2])
        ctx.close()
    # 6. «Salta» scrive il flag nelle impostazioni sincronizzate, non solo in localStorage
    ctx, pg, pe = pagina(b)
    pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
    r = pg.evaluate("""async () => { Object.defineProperty(navigator, 'webdriver', { get: () => false, configurable: true });
        const p = Dominio.benvenuto(true); await new Promise(ok => requestAnimationFrame(() => ok()));
        const s = [...document.querySelectorAll('button')].find(x => /salta/i.test(x.textContent || '')); if (s) s.click();
        return { salta: !!s, flag: !!Stato.prendi('impostazioni').onboardingSaltato }; }""")
    ok(r == {'salta': True, 'flag': True}, '«Salta» nella configurazione iniziale: onboardingSaltato nelle impostazioni %s' % r)
    ctx.close()
    b.close()
srv.shutdown()
if err: print('\n'.join('FAIL ' + e for e in err)); sys.exit(1)
print('TUTTO OK')
