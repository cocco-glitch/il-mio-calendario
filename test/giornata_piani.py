"""N121 (01/01, schizzo di E approvato dall'utente): in «Prepara la giornata» più materie insieme, e niente più «Quale piano prepari?».
Giornata con casella a tre stati, dentro un riquadro per piano con la sua casella; due piani della stessa materia si distinguono dal titolo; un piano solo resta senza nome di materia.
Servizi simulati: CodaQuizUI.apri (si legge che cosa riceve), la lettura dei PDF; nessuna AI; rete esterna bloccata."""
from playwright.sync_api import sync_playwright
from quiz_completa import *
from coda_piani import PIANI, MATERIE

GEMELLI = [['B', 'pdf-bio', 'Biologia', 'membrana'], ['C', 'pdf-eco', 'Biologia', 'mitosi'], ['E', 'pdf-dir', 'Economics', 'demand']]
VEDI = """() => { const d = [...document.querySelectorAll('[data-giornata]')].pop(); return { giorni: [...d.querySelectorAll('[data-giorno]')].map(g => { const c = g.querySelector('[data-tutto]'); return { st: c.indeterminate ? 'metà' : c.checked ? 'sì' : 'no', aperta: !g.querySelector('.gg-lista').hidden,
  mat: [...g.querySelectorAll('[data-materia]')].map(m => [m.closest('label').innerText.trim().replace(/\\n+/g, '|'), m.indeterminate ? 'metà' : m.checked ? 'sì' : 'no']), arg: [...g.querySelectorAll('input[data-uid]')].map(x => [x.dataset.p.slice(-1) + x.dataset.uid, x.checked]) }; }), riep: d.querySelector('.gg-riep').textContent, spento: d.querySelector('.gg-va .btn').disabled }; }"""
MALE = """() => { const d = [...document.querySelectorAll('dialog[open]')].pop(), z = d.querySelector('.foglio').getBoundingClientRect(), o = []; for (const e of d.querySelectorAll('.gg *')) { const b = e.getBoundingClientRect(); if (!b.width || !b.height) continue; if (b.right > z.right + 1 || b.left < z.left - 1) o.push('fuori ' + e.className);
  if (e.matches('button, select, label') && b.height < 43.5) o.push('basso ' + e.textContent.slice(0, 30) + ' ' + Math.round(b.height)); if (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline' && !e.matches('select, input')) o.push('tagliato ' + e.textContent.slice(0, 30)); } return o; }"""
def apri(g, chi, nuovo=True):
    g.evaluate("async ([c, n]) => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); document.querySelectorAll('.foglio-sfondo, .aiuto').forEach(e => e.remove()); localStorage.setItem('imc-rami', n ? '1' : '0'); if (n) await caricaChunk('rami.js', () => typeof Rami !== 'undefined'); conGiornata(Array.isArray(c) ? c : typeof c === 'string' ? c : new Map(Object.entries(c))); }", [chi, nuovo])
    g.wait_for_function("() => !!document.querySelector('[data-giornata] .gg-riep')?.textContent"); g.wait_for_function(FERMO); return g.evaluate(VEDI)
PRENDI = "() => { window.__ricevuto = null; CodaQuizUI.apri = o => { window.__ricevuto = o; }; CodaQuizUI.puoPartire = async () => true; }"
def box(g, sel): return g.locator('[data-giornata] ' + sel)

if __name__ == '__main__':
  with sync_playwright() as p:
    b = p.chromium.launch()
    # 1. due materie nello stesso giorno: riquadri, caselle a tre stati, conto unico, che cosa arriva alla coda
    g = pagina(b); ids = g.evaluate(PIANI, [MATERIE[:2], 3, [0, 0]]); g.evaluate(PRENDI); v = apri(g, ids); foto(g, 'g121-due'); d = v['giorni'][0]
    ok(len(v['giorni']) == 3 and [x[0] for x in d['mat']] == ['Biologia', 'Economics'] and d['arg'] == [['BU1', True], ['EU1', True]] and d['st'] == 'sì' and d['aperta'] and not v['giorni'][1]['aperta'], 'oggi: un riquadro per materia, tutti e due gli argomenti già scelti', v)
    ok(v['riep'].startswith('2 argomenti, ') and not v['spento'], 'riepilogo unico', v['riep']); n2 = int(re.search(r', (\d+) domande', v['riep'])[1])
    box(g, '[data-materia]').nth(1).click(); v = g.evaluate(VEDI); d = v['giorni'][0]; ok(d['st'] == 'metà' and [x[1] for x in d['mat']] == ['sì', 'no'] and [x[1] for x in d['arg']] == [True, False] and v['riep'].startswith('1 argomento, '), 'tolta una materia: la giornata è a metà, l’altra resta', v); ok(int(re.search(r', (\d+) domande', v['riep'])[1]) * 2 == n2, 'U1 di una materia non trascina U1 dell’altra')
    box(g, '[data-tutto]').nth(1).click(); box(g, '[data-apri]').nth(1).click(); g.wait_for_function(FERMO); v = g.evaluate(VEDI); ok(v['giorni'][1] == {'st': 'sì', 'aperta': True, 'mat': [['Biologia', 'sì'], ['Economics', 'sì']], 'arg': [['BU2', True], ['EU2', True]]}, 'la casella della giornata sceglie tutte le materie', v['giorni'][1])
    box(g, 'select').select_option('3'); box(g, '.gg-va .btn').click(); g.wait_for_function("() => !!window.__ricevuto"); r = g.evaluate("() => __ricevuto"); ok(r == {'piani': [{'pianoId': ids[0], 'unita': ['U1', 'U2']}, {'pianoId': ids[1], 'unita': ['U2']}], 'carte': False, 'intensita': '3'}, 'alla coda arrivano i piani coi loro argomenti, e quante domande', r)
    v = apri(g, ids); box(g, '[data-materia]').nth(0).click(); box(g, '.gg-va .btn').click(); g.wait_for_function("() => __ricevuto.pianoId"); ok(g.evaluate("() => __ricevuto") == {'pianoId': ids[1], 'unita': ['U1'], 'carte': False, 'intensita': '2'}, 'una materia sola scelta: come prima', g.evaluate("() => __ricevuto"))
    # 2. dal giorno del layout nuovo: solo gli argomenti passati, ognuno nel suo piano
    v = apri(g, {ids[0]: ['U2'], ids[1]: ['U1', 'U3']}); ok([a[0] for x in v['giorni'] for a in x['arg'] if a[1]] == ['EU1', 'BU2', 'EU3'] and all(x['aperta'] for x in v['giorni']), 'argomenti già scelti, ognuno nel suo piano', v)
    # 3. un piano solo: niente nome di materia; anche a layout spento
    for n in (True, False):
        v = apri(g, ids[0], n); foto(g, 'g121-uno' + ('' if n else '-classico')); ok(all(not x['mat'] for x in v['giorni']) and v['giorni'][0]['arg'] == [['BU1', True]], 'un piano solo: niente nome di materia' + ('' if n else ' (layout di sempre)'), v)
    g.context.close()
    # 4. due piani della stessa materia, e un altro: i due si distinguono dal titolo
    g = pagina(b); ids = g.evaluate(PIANI, [GEMELLI, 2, [0, 0, 0]]); g.evaluate("async id => { const r = Stato.rec.get('pk-' + id); await Stato.salva({ ...r, contenuto: { ...r.contenuto, titolo: 'Esame di febbraio entro 2027-02-10' } }); }", ids[1]); v = apri(g, ids); foto(g, 'g121-gemelli'); ok([x[0] for x in v['giorni'][0]['mat']] == ['Biologia', 'Esame di febbraio|Biologia', 'Economics'], 'stessa materia: il titolo del piano, la materia sotto', v['giorni'][0]['mat'])
    # 5. misure: 320, 360 e 820 px, due temi, testo grande
    for w, tema, sc in ((320, 'chiaro', 1.3), (360, 'scuro', 1), (360, 'chiaro', 1), (820, 'chiaro', 1)):
        g.set_viewport_size({'width': w, 'height': 780}); g.evaluate("([t, s]) => { Stato.salva({ ...imp(), tema: t, scala: s }); applicaTema(); }", [tema, sc]); apri(g, ids); foto(g, 'g121-%d-%s' % (w, tema)); m = g.evaluate(MALE); ok(not m, '%d px, %s, testo %s: niente fuori, tagliato o sotto 44 px' % (w, tema, sc), m)
    b.close()
  print('TUTTO OK · N121 giornata_piani' if not err else 'FALLITI %d: %s' % (len(err), err)); raise SystemExit(1 if err else 0)
