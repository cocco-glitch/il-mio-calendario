"""Intensità 4 «Personalizzata» (14/12): le ore al giorno le sceglie l'utente (0,5–14 h) e non si tagliano mai.
Il resto del piano usa i parametri del livello più vicino per ore (fino a 2,5 h Leggero, fino a 4,5 h Standard, oltre Intensivo).
Controlli (360 px, owner, 0 token, nessuna rete, orologio fisso):
1. creatore: scelta «4 · Personalizzata», 9 h → il livello non cambia con le ore, campo libero fino a 14, avviso «oltre 7 ore»;
2. «Crea» → vincoli con maxOreGiorno 9 (non tagliato a 7), personalizzata, parametri = Intensivo; il pianificatore conta giorni da 9 h, nessun giorno pianificato oltre 9 (u187: prima «giorni oltre 7 h», raggiunti solo coi blocchi gonfiati);
3. configPer: 2 h → parametri di Leggero, 4 h → Standard, 20 h → 14 (tetto del campo);
4. sonno < 6 h: avviso a parole visibile, ma livello e ore invariati (con l'Intensivo normale il livello scende a 2, come prima);
5. «⚙ Ore e livello» del piano: «4 · Personalizzata» scelta, 10 h → nessun cambio di livello, «Ricalcola» tiene 10 h;
6. un piano salvato con livello 4 «vecchio» (senza `personalizzata`) resta 3: nel selettore, nei guard-rail e nel ricalcolo."""
import os
from playwright.sync_api import sync_playwright
from comune import conferma_ricalcolo, ricalcolo_pronto, servi, ruolo_url, scegli_materia, attesa, FERMO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, BASE = servi(root)
FOTO = os.environ.get('PERS_FOTO', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'artifacts'))
os.makedirs(FOTO, exist_ok=True)
err = []
def ok(c, m, dato=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (dato,)))
    if not c: err.append(m)

INDICE = lambda n: '\n'.join('%d Capitolo %d ..... %d' % (i + 1, i + 1, 1 + i * 12) for i in range(n))
ESITO = "() => { const e = [...document.querySelectorAll('.foglio .tenue.piccolo')].find(x => /Piano critico|Piano non creato/.test(x.textContent)); return e ? e.textContent : ''; }"
INTENSITA = 'details.pai-avanzate label.riga:has(span.riga-eti:text-is("Intensità")) select'
ORE = '.pai-base input[aria-label="Ore al giorno"]'
# spia sui vincoli passati al Pianificatore (copia: il piano non cambia)
SPIA = """() => { if (window.__spia) return; window.__spia = true; const o = Pianificatore.creaPiano;
  Pianificatore.creaPiano = (v, d) => { window.__v = JSON.parse(JSON.stringify(v)); return o(v, d); }; }"""
PARAMETRI = """([l, ore]) => { const c = AdattaPiano.configPer(l, ore), { nome, oreRealiMin, oreRealiMax, ...resto } = c;
  const base = Pianificatore.configLivello(c.livello), { nome: n2, oreRealiMin: a2, oreRealiMax: b2, ...resto2 } = base;
  return { livello: c.livello, nome, ore: [oreRealiMin, oreRealiMax], uguali: JSON.stringify(resto) === JSON.stringify(resto2) }; }"""
GIORNI = """id => { const p = Studio.pkPiani().find(x => x.id === id), tot = p.giorni.map(g => g.voci.filter(v => !v.speciale && v.min).reduce((a, v) => a + v.min, 0));
  // u187 (20/12): la capacità del giorno che il pianificatore usa (9 h, non le 7 del livello 3). Prima si contavano i giorni pianificati
  // oltre 7 h, ma ci arrivavano solo grazie ai blocchi gonfiati a 30′ (1 giorno da 438′ su 8); con i minuti veri il giorno più pieno fa 391′
  const cap = Math.max(...Pianificatore.capacita(p.vincoliAI, ymd(piuGiorni(new Date(), 1)), []).map(g => g.minuti));
  return { max: Math.max(...tot), n: tot.filter(m => m > 7 * 60).length, cap, livello: p.livelloIntensita, v: p.vincoliAI, avvisi: p.avvisiBio || [] }; }"""

# de-load di 48 h dal giorno più carico: minuti per giorno (come GIORNI) nella finestra del de-load
DELOAD = """id => { const p = Studio.pkPiani().find(x => x.id === id), tot = g => g.voci.filter(v => !v.speciale && v.min).reduce((a, v) => a + v.min, 0);
  const g0 = p.giorni.reduce((a, g) => tot(g) > tot(a) ? g : a), d = Pianificatore.attivaDeload(p, { oggi: g0.data });
  if (!d) return { ok: false };
  const fin = d.deload.fino, dentro = d.giorni.filter(g => g.data >= g0.data && g.data < fin).map(tot);
  return { ok: true, prima: tot(g0), max48: Math.max(0, ...dentro), giorni: dentro.length }; }"""

def apri(pg, n, data):
    pg.evaluate("() => { Studio.pianiAttivi().filter(p => !PianiAI.eAI(p)).forEach(p => Studio.nascondiPiano(p.id, true));\n      document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove()); PianiAI.apri(); }")
    pg.wait_for_selector('.pai-base .prof-riga')
    scegli_materia(pg, '.pai-base', 'Biochimica')
    pg.locator('.pai-base textarea').first.fill(INDICE(n))
    pg.locator('.pai-base input[type=date]').fill(data)
    for c in pg.locator('.pai-base label:has(input[type=checkbox]) input[type=checkbox]').all():
        if not c.is_checked(): c.check()   # tutti i giorni
    pg.locator('details.pai-avanzate > summary').click()
    pg.locator('details.pai-indice > summary').click()
    ai = pg.locator('details.pai-avanzate label:has-text("Mappa gli argomenti") input[type=checkbox]')
    if ai.count() and ai.is_enabled() and ai.is_checked(): ai.uncheck()
    t = pg.locator('details.pai-avanzate input[type=time]')
    t.nth(0).fill('07:00'); t.nth(1).fill('21:30')

def crea_e_attendi(pg):
    pg.evaluate("() => { window.__v = null; }")
    pg.locator('.foglio-testa button.forte', has_text='Crea').last.click()
    pg.wait_for_function("() => (!document.querySelector('.pai-base') && UI.studioPiano && Studio.pkPiani().some(p => p.id === UI.studioPiano)) || /Piano critico|Piano non creato/.test([...document.querySelectorAll('.foglio .tenue.piccolo')].map(x => x.textContent).join(' '))", timeout=20000)
    return pg.evaluate("() => !document.querySelector('.pai-base') ? UI.studioPiano : null")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.clock.install(time='2026-12-10T06:00:00+01:00')
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 }))")
    attesa(lambda: pg.wait_for_function("() => Studio.pkPiani().length > 0", timeout=10000))
    pg.evaluate("() => Stato.tutti('evento').forEach(e => { e.deleted = true; Stato.salva(e); })")

    # 1. creatore con «4 · Personalizzata» e 9 h
    apri(pg, 34, '2026-12-28')
    pg.evaluate(SPIA)
    sel = pg.locator(INTENSITA)
    voci = sel.evaluate("s => [...s.options].map(o => o.value + '|' + o.textContent)")
    ok(voci[-1] == '4|4 · Personalizzata', '1: quarta voce «4 · Personalizzata» dopo Intensivo (nome corto: non si taglia a 360 px)', voci)
    sel.select_option('4')
    pg.locator(ORE).fill('9')
    stato = [pg.locator(ORE).input_value(), pg.evaluate("() => ['14', '14,5'].map(ore => ContiRicalcolo.campi({ ore, giorni: 1 }) === '').join()"), sel.input_value(), pg.locator('.pai-base > .tenue.piccolo:last-child').inner_text()]
    ok(stato[:3] == ['9', 'true,false', '4'], '1: ore 9, campo fino a 14, intensità resta 4 (le ore non cambiano più il livello)', stato)
    ok('Con tante ore' in stato[3] and 'le tue ore' in stato[3], '1: avviso a parole sulla resa oltre 7 ore', stato[3])
    largo = pg.evaluate("() => { const f = document.querySelector('.foglio'); return [f.scrollWidth, f.clientWidth]; }")
    ok(largo[0] <= largo[1] + 1, '1: foglio senza scorrimento orizzontale a 360 px (%d su %d)' % tuple(largo))
    sel.scroll_into_view_if_needed()
    pg.wait_for_function(FERMO)
    pg.screenshot(path=os.path.join(FOTO, 'crea-personalizzata-9h.png'))
    pg.locator(ORE).scroll_into_view_if_needed()
    pg.screenshot(path=os.path.join(FOTO, 'crea-personalizzata-9h-ore.png'))

    # 2. «Crea»: ore non tagliate, parametri di Intensivo, giorni fino a 9 h
    pid = crea_e_attendi(pg)
    v = pg.evaluate("() => window.__v")
    ok(v and v['maxOreGiorno'] == 9 and v.get('personalizzata') is True and v['livelloIntensita'] == 3,
       '2: vincoli maxOreGiorno 9 (non 7), personalizzata, parametri del livello 3', v and {k: v.get(k) for k in ('maxOreGiorno', 'personalizzata', 'livelloIntensita')})
    ok(pid, '2: piano creato', pg.evaluate(ESITO)[:200])
    if pid:
        g = pg.evaluate(GIORNI, pid)
        ok(g['cap'] == 9 * 60 and g['max'] <= 9 * 60, '2: giorni da 9 h per il pianificatore (%d min), nessuno pianificato oltre 9 h (massimo %d min)' % (g['cap'], g['max']), (g['cap'], g['max']))
        ok(g['livello'] == 3 and g['v'].get('personalizzata') is True and g['v']['maxOreGiorno'] == 9, '2: piano salvato: livello 3, personalizzata, 9 h', g['livello'])
        ok(any('Con tante ore' in a for a in g['avvisi']), '2: l\'avviso sulle ore resta nel piano', g['avvisi'])
        et = pg.evaluate("() => [...document.querySelectorAll('span.tenue.piccolo')].map(e => e.textContent.trim()).find(t => /Personalizzata ·|^L\\d$/.test(t)) || ''")
        ok(et == 'Personalizzata · 9 h', '2: in Studio l\'etichetta del piano dice «Personalizzata · 9 h», non «L3» (%r)' % et)
        tut = pg.evaluate("async () => { await caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined'); return Aiuti.ELENCO.find(a => a.id === 'paiavanzate').testo; }")
        ok('4 · Personalizzata' in tut and 'oltre 7' in tut, '2: tutorial «paiavanzate» spiega la Personalizzata', tut)
        d = pg.evaluate(DELOAD, pid)
        print('  · de-load 48 h su 9 h:', d)
        ok(d['ok'] and d['max48'] <= 0.7 * 9 * 60, '2: de-load sulla Personalizzata: nelle 48 h al massimo il 70%% delle ore scelte (%d min su %d)' % (d['max48'], 9 * 60), d)
    par = pg.evaluate(PARAMETRI, [4, 9])
    ok(par == {'livello': 3, 'nome': 'Personalizzata', 'ore': [9, 9], 'uguali': True}, '2: configPer(4, 9) = parametri di Intensivo con 9 h', par)

    # 3. parametri del livello più vicino per ore
    for ore, liv in ((2, 1), (2.5, 1), (4, 2), (4.5, 2), (5, 3), (14, 3)):
        par = pg.evaluate(PARAMETRI, [4, ore])
        ok(par['livello'] == liv and par['uguali'] and par['ore'] == [ore, ore], '3: %s h → parametri del livello %d' % (ore, liv), par)
    ok(pg.evaluate("() => [AdattaPiano.configPer(4, 20).oreRealiMax, AdattaPiano.configPer(4, 0.1).oreRealiMax, AdattaPiano.configPer(4, 6.3).oreRealiMax]") == [14, 0.5, 6.5],
       '3: ore tra 0,5 e 14 a passi di 0,5')

    # 4. sonno < 6 h: avviso visibile, livello e ore invariati
    pg.evaluate("() => localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '<6', bloccoMin: 45 }))")
    if pid: pg.evaluate("id => Studio.nascondiPiano(id, true)", pid)   # il primo piano occupa le stesse ore: in pausa
    apri(pg, 34, '2026-12-28')
    pg.locator(INTENSITA).select_option('4'); pg.locator(ORE).fill('9')
    box = pg.evaluate("() => document.querySelector('.pai-base > .tenue.piccolo:last-child').textContent")
    ok('Sotto le 6 ore di sonno' in box and 'Il piano non abbassa le tue ore' in box and '→' not in box, '4: avviso sul sonno a parole, nessun livello abbassato', box)
    pid4 = crea_e_attendi(pg)
    v = pg.evaluate("() => window.__v")
    ok(v and v['maxOreGiorno'] == 9 and v['livelloIntensita'] == 3, '4: con poco sonno vincoli ancora 9 h e livello 3', v and (v['maxOreGiorno'], v['livelloIntensita']))
    ok(pid4, '4: piano creato anche con poco sonno', pg.evaluate(ESITO)[:200])
    if pid4:
        g = pg.evaluate(GIORNI, pid4)
        ok(g['livello'] == 3 and g['cap'] == 9 * 60 and g['max'] <= 9 * 60 and any('6 ore di sonno' in a for a in g['avvisi']), '4: piano livello 3, giorni da 9 h, avviso sul sonno salvato', (g['livello'], g['cap'], g['max'], g['avvisi']))
    ctrl = pg.evaluate("() => [AdattaPiano.guardia(3, 7, { oreSonnoMedie: '<6' }).livello, Pianificatore.applicaGuardRailBiologici(3, { oreSonnoMedie: '<6' }).livello, AdattaPiano.guardia(4, 9, { oreSonnoMedie: '<6' }).livello]")
    ok(ctrl == [2, 2, 3], '4: l\'Intensivo normale con poco sonno scende ancora a 2; la Personalizzata no', ctrl)
    pg.evaluate("() => localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 }))")

    # 5. «⚙ Ore e livello» del piano personalizzato
    if pid:
        pg.evaluate("([a, b]) => { Studio.nascondiPiano(a, false); if (b) Studio.nascondiPiano(b, true); }", [pid, pid4])
        pg.evaluate("""id => { document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove()); AdattaPiano.modifica(Studio.pkPiani().find(p => p.id === id)); }""", pid)
        pg.wait_for_selector('.foglio input[aria-label="Ore al giorno"]')
        m = pg.evaluate("() => { const o = document.querySelector('.foglio input[aria-label=\"Ore al giorno\"]'), s = document.querySelector('.foglio select[aria-label=\"Intensità\"]'); return [o.value, ['14', '14,5'].map(ore => ContiRicalcolo.campi({ ore, giorni: 1 }) === '').join(), s.value, s.options[s.selectedIndex].textContent]; }")
        ok(m == ['9', 'true,false', '4', '4 · Personalizzata'], '5: «Ore e livello» mostra la Personalizzata con 9 h, campo fino a 14', m)
        pg.locator('.foglio input[aria-label="Ore al giorno"]').fill('10'); ricalcolo_pronto(pg)
        m = pg.evaluate("() => [document.querySelector('.foglio select[aria-label=\"Intensità\"]').value, [...document.querySelectorAll('.foglio .ric .tenue.piccolo')].map(x => x.textContent).join(' ')]")
        ok(m[0] == '4' and 'Con tante ore' in m[1], '5: 10 h → resta Personalizzata, avviso oltre 7 ore', m)
        pg.wait_for_function(FERMO)
        pg.screenshot(path=os.path.join(FOTO, 'adatta-personalizzata.png'))
        larg = pg.evaluate("() => { const f = document.querySelector('.foglio'); return [f.scrollWidth, f.clientWidth]; }")
        ok(larg[0] <= larg[1] + 1, '5: «Ore e livello» senza scorrimento orizzontale a 360 px (%d su %d)' % tuple(larg))
        conferma_ricalcolo(pg)
        pg.wait_for_function("id => { const p = Studio.pkPiani().find(x => x.id === id); return p && p.rev >= 1; }", arg=pid, timeout=20000)
        g = pg.evaluate(GIORNI, pid)
        ok(g['v']['maxOreGiorno'] == 10 and g['v'].get('personalizzata') is True and g['livello'] == 3 and g['max'] <= 10 * 60,
           '5: ricalcolo con 10 h, personalizzata, parametri L3 (massimo %d min)' % g['max'], g['v'].get('maxOreGiorno'))

    # 6. un piano salvato con livello 4 «vecchio» resta 3
    if pid:
        vecchio = pg.evaluate("""id => { const p = JSON.parse(JSON.stringify(Studio.pkPiani().find(x => x.id === id)));
          p.id = 'ai-vecchio4'; p.titolo = 'Piano vecchio L4'; p.livelloIntensita = 4; delete p.vincoliAI.personalizzata; p.vincoliAI.livelloIntensita = 4; p.vincoliAI.maxOreGiorno = 9; delete p.rev;
          PianiAI.salvaPiano(p); return Studio.pkPiani().some(x => x.id === 'ai-vecchio4'); }""", pid)
        ok(vecchio, '6: piano vecchio con livello 4 salvato')
        pg.evaluate("""() => { document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove()); AdattaPiano.modifica(Studio.pkPiani().find(p => p.id === 'ai-vecchio4')); }""")
        pg.wait_for_selector('.foglio input[aria-label="Ore al giorno"]')
        m = pg.evaluate("() => [document.querySelector('.foglio select[aria-label=\"Intensità\"]').value, ['14', '14,5'].map(ore => ContiRicalcolo.campi({ ore, giorni: 1 }) === '').join()]")
        ok(m == ['3', 'true,false'], '6: il vecchio 4 si mostra come 3 · Intensivo (non Personalizzata), campo fino a 14 h', m)
        ok(pg.evaluate("() => [Pianificatore.configLivello(4).livello, Pianificatore.applicaGuardRailBiologici(4, {}).livello, AdattaPiano.configPer(3, 9).oreRealiMax]") == [3, 3, 7], '6: guard-rail e config: 4 vecchio → 3, tetto del 3 a 7 h')
        # il ricalcolo da oggi (come all'apertura dei piani) lo tratta come 3, non come Personalizzata; le sue ore salvate restano quelle
        # 156 A (17/12): ricalcola si risolve a scelta fatta se non ci sta (scala dei gradini): si aspetta la stima, non la Promise
        ricalcolo_pronto(pg); pg.locator('.foglio-testa button', has_text='Annulla').click(); pg.wait_for_function("() => !document.querySelector('.ric')")   # il foglio si chiude a conto finito: il suo ultimo giro non deve finire nella spia
        pg.evaluate("() => { window.__v = null; document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove()); void AdattaPiano.ricalcola(Studio.pkPiani().find(p => p.id === 'ai-vecchio4')); }")
        pg.wait_for_function("() => window.__v && (document.querySelector('.foglio .pai-scala') || (Studio.pkPiani().find(x => x.id === 'ai-vecchio4').rev || 0) > 0)", timeout=20000)
        r = pg.evaluate("() => { const v = window.__v, p = Studio.pkPiani().find(x => x.id === 'ai-vecchio4'); return [v.livelloIntensita, !!v.personalizzata, v.maxOreGiorno, p.livelloIntensita, !!p.vincoliAI.personalizzata, p.rev || 0]; }")
        ok(r[:3] == [3, False, 9] and r[4] is False and (r[5] == 0 or r[3] == 3), '6: ricalcolo del vecchio 4: livello 3, non personalizzato, 9 h salvate invariate', r)

    ok(not pagina_err, 'nessun errore di pagina (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('\nTUTTO OK' if not err else '\nFALLITI: %d\n%s' % (len(err), '\n'.join(err)))
raise SystemExit(1 if err else 0)
