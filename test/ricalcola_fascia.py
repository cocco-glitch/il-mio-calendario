"""26/12/2026: «Ricalcola» proponeva ore che nella fascia non ci stanno («Con 7 ore e mezza» con 15-19) e alzava l'intensità senza dirlo.
Otto casi a orologio fissato (17 giorni, 30 e 45 argomenti, fascia corta e larga, mattino e sera): la frase dice ore e intensità vere, il pulsante non supera mai la fascia, e premuto fa quello che ha detto.
- P2 fasce diverse fra i giorni: le ore dei giorni lunghi non sono promesse a tutti; P3 niente basta; P4 i giorni del ripasso finale decisi quando l'esame era lontano non chiudono più le lezioni nuove (R43, 28/12: prima si pretendeva la frase «finiscono il 27 dicembre… sposta l'esame»; adesso un rimedio che le fa entrare); P5 360 px, testo 1 e 1,25.
Materie e indici inventati, senza AI. Foto con RIC_FOTO=cartella. Uso: python3 test/ricalcola_fascia.py"""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ricalcolo_pronto, conferma_ricalcolo, MASCOTTE_SPENTA
from comune_ricalcola import CREA
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:300]))
    if not c: err.append(m)
OROLOGIO = "{const D=Date,k=D.parse('%s')-D.now();window.Date=class extends D{constructor(...a){a.length?super(...a):super(D.now()+k)}static now(){return D.now()+k}};}"
PIENO = "() => { const m = {}; for (const g of P().giorni) if (g.data >= ymd(oggi())) for (const v of g.voci) m[g.data] = (m[g.data] || 0) + (v.min || 0); return Math.max(...Object.values(m)); }"
num = lambda s: float(re.sub(r'\D.*', '', s)) + (.5 if 'e mezza' in s else 0)
def ore_min(h): return int(h[:2]) * 60 + int(h[3:])
with sync_playwright() as p:
    b = p.chromium.launch()
    def apri(n, da, a, ora, giorni=17, opz=None, fasce=None, scala=1, ore=2, mat=('BIO', 'Biologia')):
        c = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='UTC', service_workers='block', reduced_motion='reduce'); c.add_init_script(OROLOGIO % ('2026-12-25T%s:00Z' % ora)); c.add_init_script(MASCOTTE_SPENTA); chiudi_rete(c, forza=True)
        g = c.new_page(); g.errori = []; g.on('pageerror', lambda e: g.errori.append(str(e))); g.goto(BASE + 'index.html'); g.wait_for_selector('.tabbar')
        if scala != 1: g.evaluate("s => { Stato.salva({ ...imp(), scala: s }); applicaTema(); }", scala)
        f = [{'giornoSettimana': x, 'oraInizio': (fasce or {}).get(x, (da, a))[0], 'oraFine': (fasce or {}).get(x, (da, a))[1]} for x in (1, 2, 3, 4, 5, 6)]
        g.evaluate("c => Stato.salva({ id: 'mat-' + c[0], type: 'materia', updatedAt: 0, codice: c[0], nome: c[1] }, true)", list(mat))
        g.evaluate(CREA, [mat[0], mat[1], n, giorni, {'gradino': 1, 'finestreSettimanali': f, 'maxOreGiorno': ore, 'livelloIntensita': 2, 'giorniFinale': 7, 'profiloBio': {'cronotipo': 'intermedio', 'oreSonnoMedie': '7-9', 'bloccoMin': 45}, **(opz or {})}, 'ai-rf'])
        # il lavoro della misura del 25/12: circa 84 minuti ad argomento
        g.evaluate("() => { const p = JSON.parse(JSON.stringify(P())); for (const u of (p.unita || []).concat(p.unitaFuori || [])) u.minutiBase = %d; PianiAI.salvaPiano(p); }" % (opz or {}).get('_m', 60))
        g.evaluate("() => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); AdattaPiano.modifica(P()); }"); ricalcolo_pronto(g); return c, g
    def leggi(g):
        s = g.locator('.ric-serve'); k = s.locator('button'); return (s.locator('p').inner_text().strip(), k.inner_text() if k.count() else '') if s.count() else ('', '')
    visti = set(); quiz = set()
    for n, mat in ((30, ('BIO', 'Biologia')), (45, ('ECO', 'Economics'))):
        for da, a in (('15:00', '19:00'), ('09:00', '19:00')):
            for ora in ('09:00', '18:00'):
                caso = '%d argomenti, %s-%s, ore %s' % (n, da, a, ora); c, g = apri(n, da, a, ora, mat=mat); t, k = leggi(g); print('      ', caso, '|', t, '|', k)
                larga = 'Fra le 8 e le 23 sì' in t; fascia = 15 if larga else (ore_min(a) - ore_min(da)) / 60; m = re.search(r'(?:Con|con|fino a) (\d+ or[ae](?: e mezza)?)', t); visti.add('larga' if larga else 'intensità' if 'intensità' in t else 'ore' if t else 'niente')
                if not m: ok(not t and g.locator('.ric-num strong').nth(2).inner_text() == '0', caso + ': senza frase solo se ci sta tutto', t); c.close(); continue
                ok(num(m[1]) <= fascia, caso + ': le ore dette stanno nella fascia (%s su %g)' % (m[1], fascia)); prima = g.get_by_label('Intensità').input_value()
                g.locator('.ric-serve button').click(); g.wait_for_selector('.ric-attesa'); ricalcolo_pronto(g); dopo = g.get_by_label('Intensità').input_value(); messe = float(g.get_by_label('Ore al giorno').input_value().replace(',', '.'))
                ok(g.locator('.ric-num strong').nth(2).inner_text() == '0' and messe <= fascia, caso + ': premuto «%s» entrano tutte, e il campo non supera la fascia (%g)' % (k, messe), g.locator('.ric').inner_text())
                ok((dopo != prima) == ('intensità' in t) and (dopo == prima or 'l’intensità passa a' in g.locator('.ric-campi').inner_text()), caso + ': l’intensità cambia solo se la frase l’ha detto, e il foglio lo ripete (%s → %s)' % (prima, dopo))
                no = 'qualche quiz no' in g.locator('.ric-esito').inner_text(); quiz.add(no); ok(no or larga or 'tutte le lezioni e i quiz' in t, caso + ': se la frase non promette i quiz, il foglio dice «qualche quiz no» (%s)' % no, t); ok(not (no and 'e i quiz' in t), caso + ': mai i quiz promessi e poi fuori', t)
                conferma_ricalcolo(g); x = g.evaluate(PIENO); ok(x <= num(m[1]) * 60 and (larga or 'fino a' not in t or x > num(m[1]) * 60 - 30), caso + ': nel calendario il giorno più pieno è quello detto (%d minuti)' % x, t); ok(not g.errori, caso + ': nessun errore', g.errori[:2]); c.close()
    ok(True in quiz, 'almeno un caso con qualche quiz fuori, detto nel foglio', quiz); ok(len(visti - {'niente'}) >= 2, 'i casi provano frasi diverse', visti)
    c, g = apri(30, '18:00', '20:00', '09:00', fasce={6: ('09:00', '19:00'), 1: ('09:00', '19:00')}); t, k = leggi(g); print('       P2', t, '|', k)
    ok(bool(t) and (not t.startswith('Con ') or 'nei giorni più lunghi' in t), 'P2 fasce diverse: le ore dei giorni lunghi non sono promesse a tutti', t); c.close()
    c, g = apri(90, '15:00', '19:00', '09:00', giorni=8, opz={'giorniFinale': 2, '_m': 160}); t, k = leggi(g); ok(t == 'Nemmeno studiando dalle 8 alle 23 entrano tutte le lezioni: sposta la data dell’esame o togli qualcosa.' and not k, 'P3 niente basta: lo dice, senza pulsante', (t, k)); c.close()
    for s in (1, 1.25):
        c, g = apri(30, '15:00', '19:00', '18:00', giorni=10, scala=s, opz={'_m': 90}); t, k = leggi(g); ok('Fra le 8 e le 23 sì' in t and bool(k), 'P4 i giorni del ripasso finale non chiudono più le lezioni nuove: c’è un rimedio (testo %s)' % s, (t, k))
        g.locator('.ric-serve button').click(); g.wait_for_selector('.ric-attesa'); ricalcolo_pronto(g); q = g.locator('.ric-esito').inner_text(); ok(g.locator('.ric-num strong').nth(2).inner_text() == '0' and 'invece che al 27 dicembre, se no non entrerebbe tutto' in q, 'P4 premuto «%s» entrano tutte, e il foglio dice fino a quando' % k, q[:400])
        c.close(); c, g = apri(90, '15:00', '19:00', '09:00', giorni=8, scala=s, opz={'giorniFinale': 2, '_m': 160})
        for nome, arg in (('finale', None), ('intensita', (45, '15:00', '19:00', '18:00')), ('larga', (45, '18:00', '20:00', '18:00'))):
            if arg: c.close(); c, g = apri(*arg, scala=s)
            q = g.locator('.ric-serve'); q.scroll_into_view_if_needed(); r = g.evaluate("() => { const e = document.querySelector('.ric-serve'), q = e.getBoundingClientRect(), k = e.querySelector('button'); return [q.left >= 0 && q.right <= innerWidth + 1, e.scrollWidth <= e.clientWidth + 1, !k || k.scrollWidth <= k.clientWidth + 1]; }"); ok(r == [True] * 3, 'P5 %s, testo %s: intero a 360 px' % (nome, s), r)
            if os.environ.get('RIC_FOTO'): g.screenshot(path=os.path.join(os.environ['RIC_FOTO'], 'ric-%s-%s.png' % (nome, s)))
        c.close()
    b.close()
srv.shutdown(); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); raise SystemExit(1 if err else 0)
