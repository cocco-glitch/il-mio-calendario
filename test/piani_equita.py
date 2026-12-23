"""Piani-equità (18/12): nel wizard a più materie ogni materia tiene la sua parte della giornata anche dal gradino 3.
Caso dell'utente: Biologia, Chimica e Fisica create insieme al gradino 3 «Giornata intera» → in calendario 84 %, 25 % e 3 % delle
unità, perché il gradino 3 portava le ore di ogni materia a tutta la giornata e i piani nascono in sequenza (il primo prende tutto).
Tre materie di aree diverse, indici in italiano e in inglese (nessuna fonte reale), stessa data, gradino 3 scelto nella scala:
1) a ogni materia una quota (0–1) e il gruppo dei piani fratelli, salvati nei vincoli;
2) unità iniziate in calendario: la materia meno servita ha almeno il 60 % della quota di quella più servita;
3) minuti per materia proporzionali al bisogno: scarto dalla quota ≤ 8 punti (le pause dei blocchi contano nella quota); dal 23/12
   senza il riempitivo («Offloading»), che non è studio: 90′ al giorno per due materie e 0 per la terza spostavano la misura di 3 punti;
4) nessun giorno con sessioni sovrapposte tra i tre piani;
5) Ricalcola di un solo piano (l'ultimo) non gli toglie la sua parte: unità iniziate ≥ 90 % di prima;
6) materia eliminata dal gruppo: al Ricalcola la sua parte torna alle altre (quota rinormalizzata, più minuti).
Rosso prima (88b00d1): Fisica 0–10 % delle unità contro l'80 % di Biologia."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete

srv, BASE = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

INDICE = lambda n, t, passo: '\n'.join('%d %s %d ..... %d' % (i + 1, t, i + 1, 1 + i * passo) for i in range(n))
MATERIE = [('Biologia EQ', INDICE(30, 'Cellula e tessuti', 14)),
           ('Chimica EQ', INDICE(45, 'Legame e reazioni', 12)),
           ('Physics EQ', INDICE(40, 'Mechanics and waves chapter', 12))]
PROFILO = "() => localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 }))"
MISURA = """() => Studio.pkPiani().filter(p => p.origine === 'ai_neuro').map(p => {
    const uid = new Set(), sess = [];
    for (const g of p.giorni) for (const v of g.voci) { if (v.uid && !v.isRipassoFSRS) uid.add(v.uid); if (v.ora && v.min) sess.push([g.data, v.ora, v.min]); }
    return { id: p.id, m: p.vincoliAI.materiaCodice, q: p.vincoliAI.quota, gr: p.vincoliAI.gruppo || [], g: p.gradino && p.gradino.g, n: p.unita.length,
      iniziate: uid.size, minuti: p.giorni.reduce((s, g) => s + g.voci.reduce((t, v) => t + (v.isOffloading ? 0 : v.min || 0), 0), 0), sess };
  })"""

def sovrapposte(piani):
    """Sessioni di piani diversi che si accavallano nello stesso giorno."""
    hm = lambda s: int(s[:2]) * 60 + int(s[3:5])
    tutte = [(d, hm(o), hm(o) + m, x['id']) for x in piani for d, o, m in x['sess']]
    tutte.sort(); n = 0
    for i in range(1, len(tutte)):
        a, b = tutte[i - 1], tutte[i]
        if a[0] == b[0] and b[1] < a[2] and a[3] != b[3]: n += 1
    return n

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(BASE + 'index.html'); pg.wait_for_function("() => typeof PianiAI !== 'undefined'")
    pg.evaluate(PROFILO)
    pg.evaluate("() => { PianiAI.apri(false); }"); pg.wait_for_selector('.pai-base .prof-riga')
    for _ in range(len(MATERIE) - 1): pg.locator('button.pai-piu').click()
    for i, (nome, ind) in enumerate(MATERIE):
        blk = pg.locator('.pai-materia').nth(i); sel = blk.locator('.campo-materia select')
        if sel.count(): sel.select_option('__nuova__')
        blk.locator('input.campo-materia-nuova').fill(nome)
        blk.locator('textarea[aria-label="Indice del libro"]').fill(ind)
    pg.locator('.pai-base input[aria-label="Ore al giorno"]').fill('3')
    pg.locator('details.pai-avanzate > summary').click()
    ai = pg.locator('details.pai-avanzate label:has-text("Mappa gli argomenti") input[type=checkbox]')
    if ai.count() and ai.is_enabled() and ai.is_checked(): ai.uncheck()
    pg.locator('details.pai-avanzate > summary').click()
    pg.locator('.foglio-testa button.forte', has_text='Crea').last.click()
    pg.wait_for_selector('.pai-scala', timeout=60000)
    g3 = pg.locator('.pai-gradino').filter(has=pg.locator('.pai-g-num', has_text='3'))
    ok(g3.count() == 1, 'la scala offre il gradino 3')
    g3.click()
    pg.wait_for_function("() => !document.querySelector('.pai-base') && UI.studioPiano", timeout=120000)
    piani = sorted(pg.evaluate(MISURA), key=lambda x: x['id'])
    ok(len(piani) == 3 and all(x['g'] == 3 for x in piani), '3 piani al gradino 3 (%s)' % [(x['m'], x['g']) for x in piani])

    # 1) quota e gruppo nei vincoli
    q = [x['q'] or 0 for x in piani]
    ok(all(0 < y < 1 for y in q) and abs(sum(q) - 1) < 0.02, 'ogni materia ha una quota, somma 1 (%s)' % q)
    ids = sorted(x['id'] for x in piani)
    ok(all(sorted(x['gr']) == ids for x in piani), 'ogni piano conosce il suo gruppo (%s)' % piani[0]['gr'])

    # 2) unità iniziate: la meno servita ≥ 60 % della più servita
    cop = [x['iniziate'] / max(1, x['n']) for x in piani]
    print('     unità iniziate: ' + ', '.join('%s %d/%d (%.0f %%)' % (x['m'], x['iniziate'], x['n'], 100 * c) for x, c in zip(piani, cop)))
    ok(min(cop) >= 0.6 * max(cop), 'equità: la meno servita %.0f %% ≥ 60 %% della più servita %.0f %%' % (100 * min(cop), 100 * max(cop)))

    # 3) minuti proporzionali alla quota
    tot = sum(x['minuti'] for x in piani) or 1
    quote_min = [x['minuti'] / tot for x in piani]
    print('     minuti: ' + ', '.join('%s %d (%.0f %%, quota %.0f %%)' % (x['m'], x['minuti'], 100 * s, 100 * (x['q'] or 0)) for x, s in zip(piani, quote_min)))
    ok(all(abs(s - (x['q'] or 0)) <= 0.08 for x, s in zip(piani, quote_min)), 'minuti per materia entro 8 punti dalla quota')

    # 4) nessuna sovrapposizione tra piani
    ok(sovrapposte(piani) == 0, 'nessuna sessione sovrapposta tra i tre piani (%d)' % sovrapposte(piani))

    # 5) Ricalcola dell'ultimo piano: tiene la sua parte
    ultimo = piani[-1]
    pg.evaluate("async id => { await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); const p = Studio.pkPiani().find(x => x.id === id); await AdattaPiano.ricalcola(p); }", ultimo['id'])
    dopo = {x['id']: x for x in pg.evaluate(MISURA)}[ultimo['id']]
    ok(dopo['iniziate'] >= 0.9 * ultimo['iniziate'], 'Ricalcola di %s: unità iniziate %d → %d (≥ 90 %%)' % (ultimo['m'], ultimo['iniziate'], dopo['iniziate']))
    ok(sovrapposte(pg.evaluate(MISURA)) == 0, 'dopo Ricalcola nessuna sovrapposizione')
    # 6) materia eliminata: al Ricalcola la sua parte torna alle altre
    elim = piani[1]
    pg.evaluate("id => { Stato.elimina('pk-' + id); }", elim['id'])
    pg.evaluate("async id => { await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); await AdattaPiano.ricalcola(Studio.pkPiani().find(x => x.id === id)); }", ultimo['id'])
    d2 = {x['id']: x for x in pg.evaluate(MISURA)}
    ph = d2[ultimo['id']]
    atteso = round(ultimo['q'] / (ultimo['q'] + piani[0]['q']), 3)
    ok(elim['id'] not in ph['gr'] and abs((ph['q'] or 0) - atteso) < 0.002, '%s eliminata: quota di %s %.3f → %.3f (attesa %.3f), gruppo %s' % (elim['m'], ultimo['m'], ultimo['q'], ph['q'] or 0, atteso, ph['gr']))
    ok(ph['minuti'] > 1.15 * dopo['minuti'], 'con più giornata %s riceve più minuti: %d → %d' % (ultimo['m'], dopo['minuti'], ph['minuti']))
    ok(sovrapposte(list(d2.values())) == 0, 'dopo l\'eliminazione nessuna sovrapposizione')
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()
srv.shutdown()
print('piani-equità: %d controlli falliti' % len(err) if err else 'TUTTO OK piani-equità')
sys.exit(1 if err else 0)
