"""N92.a (31/12/2026): le flashcard scritte in un appunto stanno nel mazzo dell'appunto, e l'argomento diceva «Da creare» anche se c'erano. Ora il mazzo sta nell'argomento del suo appunto (Materiali, sola lettura).
- A1 appunto salvato davvero: il mazzo è del suo argomento, uno solo, in due piani con le stesse sigle (italiano e inglese); A2 appunto di prima, riconosciuto dal titolo; copia «(altra versione)»;
- A3 appunto senza argomento: carte senza argomento; appunto spostato: le carte lo seguono; appunto eliminato: l'argomento torna senza carte; A4 la schermata dell'argomento le mostra e le apre, il passo le propone;
- A5 «Ricalcola» non cambia: una carta vista di un appunto non dà per fatto il livello 2; A6 leggere non scrive niente. Rete chiusa, dati finti."""
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, attesa
from comune_ricalcola import CREA
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
BANCO = """async () => { await caricaChunk('studio-nuovo.js', () => typeof Materiali !== 'undefined');
  window.k = (pid, u, l = 2) => Studio.pkPiani().find(p => p.id === pid).giorni.flatMap(g => g.voci).find(v => v.uid === u && v.livelloCognitivo === l && !v.isRipassoFSRS).k;
  window.app = (id, sub, testo, x = {}) => Appunti.salva({ id, type: 'appunto', updatedAt: 0, titolo: id, testo, ...(sub ? { sub, subMano: 1 } : {}), ...x });
  window.di = u => Materiali.dellUnita(u).map(m => m.t + ' ' + m.id).sort(); window.st = u => Materiali.stato(u).carte; window.u = id => Materiali.tutto().l.filter(m => m.id === id).map(m => m.u);
  window.vedi = async mz => { for (const v of Carte.voci().filter(v => v.c.mazzo === mz)) Stato.salva({ id: 'mem-cr-' + v.c.id, type: 'memoria', updatedAt: 0, er: 'carta:' + v.c.id, d: 5, s: 9, due: ymd(piuGiorni(oggi(), 9)), ultimo: ymd(oggi()), n: 1, log: [] }, true); await Stato.scritto(); }; }"""
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(ctx, forza=True)
    g = ctx.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.clock.install(time='2027-01-11T09:20:00+01:00'); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar')
    g.evaluate(CREA, ['ECO', 'Market equilibrium', 4, 30, {}, 'ai-r2']); g.evaluate(CREA, ['BIO', 'Membrana cellulare', 4, 30, {}, 'ai-r1']); g.evaluate(BANCO)
    g.evaluate("""() => { app('ap-m', k('ai-r1', 'U1'), 'La membrana è un doppio strato.\\nPompa sodio-potassio :: consuma ATP'); app('ap-e', k('ai-r2', 'U1', 1), 'Equilibrium :: supply equals demand\\nElasticity :: response to price'); }""")
    r = g.evaluate("() => [di('r1~U1'), di('r2~U1'), st('r1~U1'), st('r2~U1'), st('r1~U2'), u('mz-ap-m'), u('mz-ap-e')]")
    ok(r == [['app ap-m', 'carte mz-ap-m'], ['app ap-e', 'carte mz-ap-e'], 1, 1, 0, ['r1~U1'], ['r2~U1']], 'A1 le carte dell’appunto sono del suo argomento, una volta sola, ognuna nel suo piano', r)
    r = g.evaluate("() => { app('ap-t', '', 'Mitosi :: divisione', { titolo: 'Membrana cellulare 3 · L1 Comprensione' }); Stato.salva({ ...Stato.prendi('ap-t'), subMano: undefined }, true); app('ap-m2', k('ai-r1', 'U1'), 'Osmosi :: acqua che passa', { alt: 'ap-m' }); return [di('r1~U3'), di('r1~U1')]; }")
    ok(r == [['app ap-t', 'carte mz-ap-t'], ['app ap-m', 'app ap-m2', 'carte mz-ap-m', 'carte mz-ap-m2']], 'A2 appunto di prima e copia: le carte vanno dove va l’appunto', r)
    r = g.evaluate("""() => { app('ap-l', '', 'Idea :: libera'); const l = u('mz-ap-l'); app('ap-e', k('ai-r2', 'U2'), Stato.prendi('ap-e').testo); const s = [di('r2~U1'), di('r2~U2')]; Appunti.elimina(Stato.prendi('ap-m2')); return [l, ...s, di('r1~U1')]; }""")
    ok(r == [[''], [], ['app ap-e', 'carte mz-ap-e'], ['app ap-m', 'carte mz-ap-m']], 'A3 libero resta libero, spostato lo seguono, eliminato spariscono', r)

    SV = "async () => { await caricaChunk('piano-crea.js', () => typeof ContiRicalcolo !== 'undefined'); return ContiRicalcolo.svolti(Materiali.tutto().l).filter(s => s.t === 'carte'); }"
    PIANO = "async () => { await ric(); return P().giorni.flatMap(g => g.voci).filter(v => v.livelloCognitivo === 2 && !v.isRipassoFSRS).map(v => [v.uid, v.min]).sort().join(); }"
    prima = g.evaluate(PIANO); g.evaluate("() => vedi('mz-ap-m')"); r = [g.evaluate(SV), g.evaluate("() => st('r1~U1')"), g.evaluate(PIANO)]
    ok(r == [[], 2, prima] and 'U1,' in prima, 'A5 vista l’unica carta: a posto per l’argomento, ma «Ricalcola» non toglie il livello 2', [r, prima])
    f = "() => JSON.stringify(Stato.esporta().map(r => [r.id, r.updatedAt]).sort())"; a = g.evaluate(f); g.evaluate("() => { Materiali.tutto(); di('r1~U1'); }"); ok(a == g.evaluate(f), 'A6 leggere non scrive niente')

    g.evaluate("async () => { app('ap-n', k('ai-r1', 'U2'), 'Vescicola :: trasporto'); await caricaChunk('rami.js', () => typeof Rami !== 'undefined'); localStorage.setItem('imc-rami', '1'); vai('oggi'); await caricaChunk('rami-voci.js', () => typeof RamiGiorno !== 'undefined'); RamiPezzi.vaiA(['v|ai-r1|' + k('ai-r1', 'U2')]); }")
    RIGHE = "() => [...document.querySelectorAll('.rm button')].filter(e => e.offsetWidth).map(e => e.innerText.replace(/\\s+/g, ' ').trim())"
    attesa(g.wait_for_function, "() => [...document.querySelectorAll('.rm button')].some(e => /^Appunti/.test(e.innerText.trim()))"); r = g.evaluate(RIGHE)
    ok(any('Ripassa 1 carta' in x for x in r) and not any(x.startswith('Flashcard') and 'Da creare' in x for x in r), 'A4 la schermata dell’argomento propone le carte e non dice più «Da creare»', r)
    c = g.locator('.rm button', has_text='Ripassa 1 carta')
    if not c.count(): ok(False, 'A4 il pulsante apre proprio quella carta', 'il pulsante manca')
    else: c.last.click(); attesa(g.wait_for_function, "() => !!document.querySelector('.carte-mostra')"); ok('Vescicola' in g.inner_text('body'), 'A4 il pulsante apre proprio quella carta')
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI: %s' % (len(err), err)))
raise SystemExit(1 if err else 0)
