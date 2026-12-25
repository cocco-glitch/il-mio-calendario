"""Lezioni con richiamo attivo (18/12, scheda docs/scouting/2026-12-18-lezioni-richiamo-attivo.md, strada A scelta dall'utente).
Ogni lezione L1 pura del piano AI da almeno 20 minuti chiude con 4 minuti di richiamo libero, DENTRO i suoi minuti (recupero attivo [A]).
Un piano in italiano (biologia) e uno in inglese (economics), indici senza fonti reali:
1) pianificatore: le L1 pure ≥ 20 min dicono «Ultimi 4′ …»; ripassi, L1 a più livelli e voci < 20 min no; minuti delle voci invariati dal testo;
2) menu della voce (⋯ e tocco prolungato, stessa lista): «Richiamo · 4 min» sulle L1 ≥ 20 min, mai su L3; al massimo 6 voci;
3) dal ⋯ della riga in Studio › Piano: il foglio si apre, «Confronta» segna ✓ i concetti chiave scritti e ○ gli altri, con l'avvertenza;
4) «Salva negli Appunti»: appunto «Richiamo · <unità>», la riga «domanda :: risposta» diventa una flashcard;
5) 360 px senza scorrimento laterale, nessun errore JS."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, attesa

srv, BASE = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

INDICE = lambda n, t, passo: '\n'.join('%d %s %d ..... %d' % (i + 1, t, i + 1, 1 + i * passo) for i in range(n))
CASI = [('it', 'Biologia RL', INDICE(8, 'Cellula e membrana plasmatica', 16)), ('en', 'Economics RL', INDICE(8, 'Market demand and supply elasticity', 16))]
PROFILO = "() => localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 }))"
PIANO = "() => Studio.pkPiani().find(p => p.origine === 'ai_neuro')"
VOCI = """() => { const p = (%s)(); return p.giorni.flatMap(g => g.voci.map(v => ({ k: v.k, L: v.livelloCognitivo, fino: v.livelloFino || 0, min: v.min || 0, d: v.d || '', rip: !!v.isRipassoFSRS }))); }""" % PIANO

def crea(pg, nome, ind, ore):
    pg.evaluate("() => { PianiAI.apri(false); }"); pg.wait_for_selector('.pai-base .prof-riga')
    blk = pg.locator('.pai-materia').nth(0); sel = blk.locator('.campo-materia select')
    if sel.count(): sel.select_option('__nuova__')
    blk.locator('input.campo-materia-nuova').fill(nome)
    blk.locator('textarea[aria-label="Indice del libro"]').fill(ind)
    pg.locator('.pai-base input[aria-label="Ore al giorno"]').fill(str(ore))
    pg.locator('details.pai-avanzate > summary').click()
    ai = pg.locator('details.pai-avanzate label:has-text("Mappa gli argomenti") input[type=checkbox]')
    if ai.count() and ai.is_enabled() and ai.is_checked(): ai.uncheck()
    pg.locator('details.pai-avanzate > summary').click()
    crea = pg.locator('.foglio-testa button.forte', has_text='Crea').last; crea.click(position={'x': crea.bounding_box()['width'] - 5, 'y': 10})
    pg.wait_for_function("() => document.querySelector('.pai-scala') || (!document.querySelector('.pai-base') && UI.studioPiano)", timeout=120000)
    if pg.locator('.pai-scala').count(): pg.locator('.pai-gradino').first.click()
    pg.wait_for_function("() => !document.querySelector('.pai-base') && UI.studioPiano", timeout=120000)

with sync_playwright() as p:
    b = p.chromium.launch()
    for lingua, nome, ind in CASI:
        print('--', lingua, nome)
        ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
        chiudi_rete(ctx, forza=True)
        pg = ctx.new_page(); errors = []
        pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.goto(BASE + 'index.html'); pg.wait_for_function("() => typeof PianiAI !== 'undefined'")
        pg.evaluate(PROFILO)
        crea(pg, nome, ind, 3)
        vs = pg.evaluate(VOCI)
        pure = [v for v in vs if v['L'] == 1 and not v['rip'] and v['fino'] <= 1]
        lunghe = [v for v in pure if v['min'] >= 20]
        ok(len(lunghe) >= 1, 'ci sono lezioni L1 pure da almeno 20 min (%d su %d L1 pure)' % (len(lunghe), len(pure)))
        ok(all('Ultimi 4′' in v['d'] for v in lunghe), 'ogni L1 pura ≥ 20 min dice «Ultimi 4′» (richiamo dentro i suoi minuti)')
        ok(not any('Ultimi 4′' in v['d'] for v in vs if v not in lunghe), 'ripassi, L1 a più livelli, L3 e voci < 20 min: nessun richiamo')
        # menu: stessa lista per ⋯ e tocco prolungato
        menu = pg.evaluate("""() => { const p = (%s)(), out = [];
          for (const g of p.giorni) for (const v of g.voci) if (v.livelloCognitivo) { const m = MenuLungo.voce(v, p, g).map(x => x.t);
            out.push({ L: v.livelloCognitivo, fino: v.livelloFino || 0, min: v.min || 0, rip: !!v.isRipassoFSRS, n: m.length, r: m.some(t => /^Richiamo · 4 min$/.test(t)) }); }
          return out; }""" % PIANO)
        ok(all(m['r'] for m in menu if m['L'] == 1 and not m['rip'] and m['fino'] <= 1 and m['min'] >= 20), 'menu: «Richiamo · 4 min» su ogni L1 pura ≥ 20 min')
        ok(not any(m['r'] for m in menu if m['L'] != 1 or m['rip'] or m['fino'] > 1 or m['min'] < 20), 'menu: nessun richiamo su L3, ripassi, L1 a più livelli, voci brevi')
        ok(max(m['n'] for m in menu) <= 6, 'menu: al massimo 6 voci (regola ⭐), massimo %d' % max(m['n'] for m in menu))
        # concetti chiave dell'unità della prima lezione lunga (dall'indice se non ci sono: il test li fissa, uno per lingua)
        cc = ['membrana plasmatica', 'trasporto attivo', 'mitocondri'] if lingua == 'it' else ['price elasticity', 'market equilibrium', 'consumer surplus']
        info = pg.evaluate("""([cc]) => { const p = (%s)(); const g = p.giorni.find(g => g.voci.some(v => /Ultimi 4′/.test(v.d || ''))), v = g.voci.find(v => /Ultimi 4′/.test(v.d || ''));
          const u = (p.unita || []).find(u => u.uid === v.uid); u.concettiChiave = cc; PianiAI.salvaPiano(p); return { t: v.t, data: g.data, tit: u.titolo }; }""" % PIANO, [cc])
        # percorso reale: Studio › Piano, ⋯ della riga di quella lezione
        pg.evaluate("(d) => { document.querySelectorAll('.foglio-sfondo[open], .visore').forEach(x => x.close ? x.close() : x.remove()); Studio.vaiA && Studio.vaiA(d); vaiStudio('piano'); }", info['data'])
        tasto = pg.locator('button[aria-label="Azioni: %s"]' % info['t'].replace('"', '\\"'))
        if not tasto.count():   # la lezione può stare in un giorno successivo: si apre dal ⋯ raggiunto con la stessa lista del menu
            pg.evaluate("""(t) => { const p = (%s)(); for (const g of p.giorni) for (const v of g.voci) if (v.t === t) { MenuLungo.voce(v, p, g).find(x => /^Richiamo/.test(x.t)).f(); return; } }""" % PIANO, info['t'])
        else:
            tasto.first.click(); pg.locator('text=Richiamo · 4 min').first.click()
        pg.wait_for_selector('textarea[aria-label="Testo del richiamo"]', timeout=10000)
        ok(pg.locator('.foglio-testa', has_text='Richiamo · 4 min').count() >= 1 or pg.locator('text=Richiamo · 4 min').count() >= 1, 'il foglio «Richiamo · 4 min» si apre (percorso: %s)' % ('⋯ della riga' if tasto.count() else 'menu della voce'))
        scritto = ('La membrana plasmatica separa la cellula; il trasporto attivo usa ATP.\nChe cosa fa la pompa sodio-potassio? :: scambia 3 Na+ con 2 K+'
                   if lingua == 'it' else 'Price elasticity measures how demand reacts to price.\nWhat is elastic demand? :: elasticity above 1')
        pg.fill('textarea[aria-label="Testo del richiamo"]', scritto)
        pg.locator('button', has_text='Confronta').click(); pg.locator('.rich-esito li').first.wait_for(state='attached')   # 24/12: la regola arriva da un pezzo caricato al primo tocco
        righe = pg.locator('.foglio li').all_inner_texts()
        ok(any(r.startswith('✓') and cc[0] in r for r in righe), '«Confronta»: ✓ sul concetto scritto (%s)' % cc[0])
        ok(any(r.startswith('○') and cc[2] in r for r in righe), '«Confronta»: ○ sul concetto non scritto (%s)' % cc[2])
        ok(any('Controllo a parole, non a senso' in r for r in righe) and not any('pp. pp.' in r for r in righe), '«Confronta» dice che il controllo è a parole, non a senso (pagine scritte una volta)')
        larga = pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1")
        ok(larga, '360 px: nessuno scorrimento laterale col foglio aperto')
        pg.locator('button', has_text='Salva negli Appunti').click(position={'x': 10, 'y': 10})
        ap = pg.evaluate("(tit) => { const a = Appunti.tutti().find(a => a.titolo === 'Richiamo · ' + tit); return a ? { testo: a.testo, carte: Appunti.estraiCarte(a.testo).length, sub: a.sub || '' } : null; }", info['tit'])
        ok(bool(ap) and cc[0].split()[0] in ap['testo'].lower(), 'appunto «Richiamo · %s» salvato col testo' % info['tit'])
        legata = bool(ap) and pg.evaluate("(k) => { const p = (%s)(); return !!k && p.giorni.some(g => g.voci.some(v => v.k === k)); }" % PIANO, ap['sub'])
        ok(legata, '19/12: l\'appunto del richiamo è legato alla voce della lezione (fonte di «Dai tuoi appunti» nel foglio Quiz): %s' % (ap and ap['sub']))
        ok(bool(ap) and ap['carte'] >= 1, 'la riga «domanda :: risposta» è una flashcard (%s)' % (ap and ap['carte']))
        # allineamento 1: «Avvia timer» di una L1 lunga avvisa agli ultimi 4′, una volta sola, e «Richiamo» apre il foglio
        pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())")
        tm = pg.evaluate("""() => { const p = (%s)(); for (const g of p.giorni) for (const v of g.voci) if (/Ultimi 4′/.test(v.d || '')) {
            MenuLungo.voce(v, p, g).find(x => x.t === 'Avvia timer').f(); const t = JSON.parse(localStorage.getItem('imc-timer'));
            t.inizio = Date.now() - (t.durata - 3) * 60000; localStorage.setItem('imc-timer', JSON.stringify(t)); Timer.aggiorna(); return t.richiamo; } }""" % PIANO)
        ok(tm == 4, 'timer della lezione: richiamo a 4′ dalla fine (%s)' % tm)
        pg.wait_for_selector('#avvisi .avviso:has-text("Ultimi 4 minuti")', timeout=5000)
        detto = pg.evaluate("() => { Timer.aggiorna(); return JSON.parse(localStorage.getItem('imc-timer')).detto; }")
        n_av = pg.locator('#avvisi .avviso:has-text("Ultimi 4 minuti")').count()
        ok(detto is True and n_av == 1, 'timer: «Ultimi 4 minuti» una volta sola (avvisi %d, detto %s)' % (n_av, detto))
        pg.locator('#avvisi .avviso:has-text("Ultimi 4 minuti") button', has_text='Richiamo').click()
        ok(attesa(lambda: pg.wait_for_selector('textarea[aria-label="Testo del richiamo"]', timeout=8000)), 'timer: il pulsante «Richiamo» dell\'avviso apre il foglio')
        breve = pg.evaluate("""() => { Timer.ferma(); const p = (%s)(); for (const g of p.giorni) for (const v of g.voci) if (v.livelloCognitivo === 3 && v.min) {
            MenuLungo.voce(v, p, g).find(x => x.t === 'Avvia timer').f(); const t = JSON.parse(localStorage.getItem('imc-timer')); Timer.ferma(); return t.richiamo || 0; } return -1; }""" % PIANO)
        ok(breve in (0, -1), 'timer di una voce L3: nessun avviso di richiamo (%s)' % breve)
        ok(not errors, 'nessun errore JS %s' % errors[:2])
        ctx.close()
    b.close()
srv.shutdown()
print('FALLITO richiamo_lezione: %d errori' % len(err) if err else 'TUTTO OK richiamo_lezione: richiamo a fine lezione, IT ed EN')
sys.exit(1 if err else 0)
