"""24/12/2026 (rilievo di D): «Ricalcola» per chi ha già studiato una parte, 360 px, servizi spenti, dati inventati, IT e EN.
«Conferma» si ferma solo se niente è fatto o iniziato e il piano nuovo non ha nessuna voce con un argomento (il riposo non è studio).
- argomenti fatti (nessuno, 7, 12 su 12) o iniziati × esame fra 4 o 9 giorni × mezz'ora o 6 ore × tutti i giorni o solo la domenica:
  o si salva, e le spunte restano, o si dice perché e il piano resta uguale;
- il caso di D: 7 fatti, 5 che non entrano, ore da 6 a 0,5: salva, tiene i ripassi e toglie il lavoro che non ci sta;
- dove da fare resta solo il riposo, l'anteprima lo dice prima di «Conferma» («non entra nessun ripasso»), e solo lì;
- niente fatto, ma una parte di lezione entra: si salva;
- più piani, uno senza niente: lo si dice prima di confermare, gli altri si salvano, quello resta com'era; «Annulla» rimette tutto.
Uso: python3 test/ricalcola_studiati.py"""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi, ricalcolo_pronto
from comune_ricalcola import strumenti

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
err = []
BIO, ECO = ('BIO', 'Biologia', 12, 40, 'ai-r1'), ('ECO', 'Economics', 10, 48, 'ai-r3')
# spunta le lezioni dei primi `f` argomenti e la prima parte dei due dopo (`i`)
SEGNA = """([f, i]) => { const pp = Studio.pkPiani().find(p => p.id === 'ai-r1'), l = u => pp.giorni.flatMap(g => g.voci).filter(v => v.uid === u && v.livelloCognitivo === 1 && !v.isRipassoFSRS);
  for (let n = 1; n <= f; n++) for (const v of l('U' + n)) Studio.segna('step-' + v.k, { fatta: true }); for (let n = f + 1; n <= f + i; n++) Studio.segna('step-' + l('U' + n)[0].k, { fatta: true }); }"""
PIANO = "id => JSON.stringify(Studio.pkPiani().find(p => p.id === id))"
CONTA = """id => { const p = Studio.pkPiani().find(x => x.id === id), l = p.giorni.filter(g => g.data >= ymd(oggi())).flatMap(g => g.voci).filter(v => v.uid && !Studio.stepFatto(v.k, p));
  return { voci: l.length, ripassi: l.filter(v => v.isRipassoFSRS).length }; }"""
SPUNTE = "() => [...Stato.rec.values()].filter(r => r.id.startsWith('prog-step-') && r.fatta).length"
AVV = "() => [...document.querySelectorAll('#avvisi .avviso')].map(x => x.textContent).join(' ')"
VIA = "() => document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove())"

with sync_playwright() as pw:
    br = pw.chromium.launch(); ok, pagina, piani, apri, num, cambia, fascia, foto = strumenti(br, BASE, err)
    def prepara(pg, giorni, ore, dom, pid='ai-r1'):
        """Dal foglio aperto: data dell'esame, ore, giorni di studio."""
        cambia(pg, lambda: pg.locator('.ric-piano input[type=date]').first.evaluate("(e, g) => { e.value = ymd(piuGiorni(oggi(), g)); e.dispatchEvent(new Event('change')); }", giorni))
        cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill(ore))
        if dom:
            pg.evaluate("() => { const l = [...document.querySelectorAll('.ric .pai-indice input[type=checkbox][value]')].filter(x => x.value !== '0' && x.checked); for (const x of l) x.click(); }"); pg.wait_for_selector('.ric-attesa'); ricalcolo_pronto(pg)
    def conferma(pg):
        """«Conferma», anche la seconda volta se prima mostra che cosa resta fuori. Torna (salvato, avviso)."""
        for _ in range(2):
            pg.evaluate(VIA); pg.wait_for_function("() => !document.querySelector('.ric-fermo')"); pg.locator('.foglio-testa button.forte').click(); pg.wait_for_function("() => document.querySelector('#avvisi .avviso')"); t = pg.evaluate(AVV)
            if 'Guarda che cosa resta fuori' not in t: break
        return pg.locator('.ric').count() == 0 or 'ricalcolat' in t.lower(), t

    # 1. argomenti fatti e iniziati, con un piano solo
    casi = [(f, i, g, o, d) for f, i in ((0, 0), (0, 2), (7, 0), (12, 0)) for g in (4, 9) for o in ('0,5', '6') for d in (False, True) if not (g == 9 and o == '6' and not d)]
    fermati, storti, riposo = [], [], []
    for f, i, g, o, d in casi:
        ctx, pg = pagina(); piani(pg, [BIO]); pg.evaluate(SEGNA, [f, i]); prima, sp = pg.evaluate(PIANO, 'ai-r1'), pg.evaluate(SPUNTE); apri(pg); prepara(pg, g, o, d); r = pg.locator('.ric-esito').inner_text(); si, t = conferma(pg); c = pg.evaluate(CONTA, 'ai-r1'); caso = '%d fatti, %d iniziati, %d giorni, %s h%s' % (f, i, g, o, ', solo domenica' if d else '')
        if not si:
            fermati.append(caso)
            if f or i or 'non entra nessuna lezione' not in t or pg.evaluate(PIANO, 'ai-r1') != prima: storti.append(caso + ': fermo, ' + t)
        elif pg.evaluate(SPUNTE) != sp or bool(sp) != bool(f + i) or (not f and not i and not c['voci']): storti.append(caso + ': salvato, %s' % c)
        if si and (not c['voci']) != ('non entra nessun ripasso' in r): storti.append(caso + ': prima di confermare diceva altro, %s' % c)
        if si and not c['voci']: riposo.append(caso)
        if (f, i, g, o, d) == (7, 0, 4, '0,5', False): ok(si and c['ripassi'] >= 7 and c['voci'] < 15, 'il caso di D: 7 fatti su 12, esame fra 4 giorni, da 6 a 0,5 ore: salva e tiene i ripassi (%s)' % c)
        if (f, i, g, o, d) == (0, 0, 4, '0,5', False): ok(si and c['voci'] > 0, 'niente fatto, ma una parte di lezione entra: salva (%s)' % c)
        ctx.close()
    ok(not storti, '%d casi con argomenti fatti o iniziati: salva con le spunte, o dice perché e non tocca il piano %s' % (len(casi), storti))
    ok(fermati and all(x.startswith('0 fatti, 0 iniziati') for x in fermati), 'si ferma solo chi non ha fatto niente e a cui non entra niente (%s)' % '; '.join(fermati))

    ok(riposo, 'dove resta solo il riposo l’anteprima dice «non entra nessun ripasso», e solo lì (%s)' % '; '.join(riposo))
    ctx, pg = pagina(); piani(pg, [BIO]); pg.evaluate(SEGNA, [7, 0]); apri(pg); prepara(pg, 2, '6', True); r = pg.locator('.ric-esito').inner_text(); foto(pg, 'studiati-riposo')
    ok('in questi ultimi giorni il piano non mette argomenti nuovi, e nei giorni scelti non entra nessun ripasso' in r, 'esame fra 2 giorni, solo domenica: dice che nei giorni scelti non entra nessun ripasso'); ctx.close()

    # 2. due piani: in Biologia non entra niente, Economics si ricalcola
    ctx, pg = pagina(); piani(pg, [BIO, ECO]); a, b = pg.evaluate(PIANO, 'ai-r1'), pg.evaluate(PIANO, 'ai-r3'); apri(pg); prepara(pg, 4, '6', True); r = pg.locator('.ric-esito').inner_text(); foto(pg, 'studiati-due-piani')
    ok('Per Biologia non entra nessuna lezione' in r and 'Resta com’è' in r, 'due piani, uno senza niente: lo dice prima di confermare')
    ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth && document.querySelector('.ric').scrollWidth <= document.querySelector('.ric').clientWidth"), 'a 360 px niente esce dal foglio')
    si, t = conferma(pg); dopo = pg.evaluate(PIANO, 'ai-r3')
    ok(si and dopo != b and pg.evaluate(CONTA, 'ai-r3')['voci'] > 0, 'gli altri si ricalcolano lo stesso'); ok(pg.evaluate(PIANO, 'ai-r1') == a and 'Per Biologia non entra nessuna lezione' in t, 'Biologia resta com’era, e l’avviso lo dice (%s)' % t[:150])
    pg.locator('#avvisi button', has_text='Annulla').click(); pg.wait_for_function("() => /Piani rimessi/.test(document.querySelector('#avvisi').textContent)"); pul = "id => { const p = JSON.parse(JSON.stringify(Studio.pkPiani().find(x => x.id === id))); return p.giorni; }"
    ok(pg.evaluate(pul, 'ai-r3') == json.loads(b)['giorni'] and pg.evaluate(PIANO, 'ai-r1') == a, '«Annulla» rimette Economics e non tocca Biologia'); ctx.close()
    # 3. gli stessi due piani, con 3 argomenti di Biologia fatti: si salvano tutti e due
    ctx, pg = pagina(); piani(pg, [BIO, ECO]); pg.evaluate(SEGNA, [3, 0]); a, sp = pg.evaluate(PIANO, 'ai-r1'), pg.evaluate(SPUNTE); apri(pg); prepara(pg, 4, '1', False); si, t = conferma(pg)
    ok(si and '2 piani ricalcolati' in t and 'non entra' not in t and pg.evaluate(PIANO, 'ai-r1') != a and pg.evaluate(CONTA, 'ai-r1')['ripassi'] >= 3 and pg.evaluate(SPUNTE) == sp, 'due piani, 3 argomenti fatti in quello stretto: salva tutti e due coi ripassi (%s)' % t[:60]); ctx.close()
    br.close()
print('TUTTO OK' if not err else 'ERRORI: ' + '; '.join(err)); raise SystemExit(bool(err))
