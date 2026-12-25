"""28/12/2026 (voce 3): una serie cambiata su un altro dispositivo mentre qui, dopo averne trascinato un giorno, è aperta la domanda «Solo questo evento / Tutta la serie».
La risposta salvava la copia presa prima della domanda: titolo e luogo nuovi persi, serie eliminata che ricompariva. Due dispositivi, un Drive finto."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, tutto_su, a_mano, crea, cambia, vede

srv, BASE = servi(os.environ.get('IMC_TEST_DIST', os.path.abspath('dist')))
err = []
def ok(c, m, x=''):
    print('  ok  ' + m if c else '  FAIL %s %s' % (m, x), flush=True)
    if not c: err.append(m)
ELIMINA = lambda id: lambda B: B.evaluate("id => Stato.elimina(id)", id)
AVVISI = "() => [...document.querySelectorAll('#avvisi .avviso')].map(a => a.innerText).join(' | ')"

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])
    def coppia(*rec):
        d = Drive(); A = dispositivo(b, BASE, d); B = dispositivo(b, BASE, d)
        for id, tit, tipo, x in rec: crea(A, id, tit, tipo, **x)
        tutto_su(A); tutto_su(B); sync(A); a_mano(A); a_mano(B); return A, B
    def arriva(A, B, altrove):
        if altrove: altrove(B); sync(B); sync(A)
    def pari(A, B): sync(A); sync(B); sync(A)

    SPOSTA = "() => { window.__f = 0; const o = occorrenzeTra(new Date(2026, 11, 20), new Date(2027, 0, 9)).filter(o => o.ev.id === 'e1')[1]; spostaOccorrenza(o, 60, 60).finally(() => { window.__f = 1; }); }"
    def evento(scelta, altrove):
        A, B = coppia(('e1', 'Lezione', 'evento', {'rrule': {'freq': 'W', 'interval': 1}})); A.evaluate(SPOSTA); A.get_by_text(scelta, exact=True).last.wait_for(); arriva(A, B, altrove)
        A.get_by_text(scelta, exact=True).last.click(); A.wait_for_function('() => window.__f'); detto = A.evaluate(AVVISI); pari(A, B)
        STATO = "() => { const e = Stato.prendi('e1'); return [e && [e.titolo, e.luogo || '', e.inizio.slice(11), (e.exdate || []).length], Stato.tutti('evento').filter(x => x.serieId === 'e1').map(x => [x.titolo, x.luogo || '', x.inizio.slice(5)])]; }"
        return [q.evaluate(STATO) for q in (A, B)], detto
    for scelta in ('Solo questo evento', 'Tutta la serie'):
        uno = scelta.startswith('Solo'); att = lambda t, l: [[t, l, '09:00', 1], [[t, l, '12-30T10:00']]] if uno else [[t, l, '10:00', 0], []]
        r, detto = evento(scelta, None); ok(r == [att('Lezione', '')] * 2, scelta + ', senza intoppi: come prima', r)
        r, detto = evento(scelta, lambda B: cambia(B, 'e1', titolo='Lezione di Fisiologia', luogo='Aula 4')); ok(r == [att('Lezione di Fisiologia', 'Aula 4')] * 2, scelta + ', titolo e luogo cambiati altrove: restano, e lo spostamento vale', r)
        r, detto = evento(scelta, ELIMINA('e1')); ok(r == [[None, []]] * 2 and 'Questo evento non c’è più' in detto, scelta + ', serie eliminata altrove: non ricompare, e si dice', [r, detto])
        r, detto = evento(scelta, lambda B: cambia(B, 'e1', inizio='2026-12-23T14:00', fine='2026-12-23T15:00'))
        ok(r == [[['Lezione', '', '14:00', 0], []]] * 2 and 'Cambiato su un altro dispositivo: «Lezione» (inizio, fine). Ricontrolla.' in detto, scelta + ', orario cambiato altrove: resta quello, e si dice', [r, detto])
    b.close()
print('\nTUTTO OK' if not err else '\n%d FALLITI' % len(err)); sys.exit(1 if err else 0)
