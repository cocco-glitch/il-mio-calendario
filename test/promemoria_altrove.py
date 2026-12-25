"""28/12/2026 (voce 4): un promemoria cambiato su un altro dispositivo mentre qui se ne tocca il menu («Rimanda a domani», «Segna fatto»).
Il menu teneva la copia presa all'apertura: salvarla perdeva titolo e note nuovi, e un promemoria eliminato ricompariva dappertutto. Due dispositivi, un Drive finto."""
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

    MENU = "() => { const t = Stato.prendi('t1'), x = document.createElement('button'); x.textContent = 'x'; document.body.append(x); apriMenuLungo(x, MenuLungo.task(t).filter(Boolean), t.titolo); }"
    DOMANI = "() => ymd(piuGiorni(oggi(), 1)) + 'T09:00'"
    SERIE = {'freq': 'D', 'interval': 1}
    def task(voce, altrove, **x):
        A, B = coppia(('t1', 'Consegna relazione', 'task', {'scadenza': '2026-12-20T09:00', 'priorita': 0, 'fatto': False, **x})); A.evaluate(MENU); arriva(A, B, altrove)
        A.locator('.lungo-voce', has_text=voce).click(); A.wait_for_function("() => document.querySelector('#avvisi .avviso')", timeout=8000); detto = A.evaluate(AVVISI); pari(A, B)
        r = [[vede(q, 't1', c) for c in ('titolo', 'note', 'scadenza', 'fatto')] if vede(q, 't1') != '(eliminato)' else None for q in (A, B)]; return r, detto, A
    nuovo = lambda B: cambia(B, 't1', titolo='Relazione di Chimica', note='aula 4')
    for voce in ('Rimanda a domani', 'Segna fatto'):
        rimanda = voce.startswith('Rim')
        r, detto, A = task(voce, None); att = ['Consegna relazione', None, A.evaluate(DOMANI) if rimanda else '2026-12-20T09:00', not rimanda]
        ok(r == [att] * 2 and ('Rimandato a domani' if rimanda else 'Fatto') in detto, voce + ', senza intoppi: come prima', [r, detto])
        r, detto, A = task(voce, nuovo); ok(r == [['Relazione di Chimica', 'aula 4', att[2], att[3]]] * 2, voce + ', titolo e nota cambiati altrove: restano, e il gesto vale', r)
        r, detto, A = task(voce, ELIMINA('t1')); ok(r == [None] * 2 and 'Questo promemoria non c’è più' in detto, voce + ', eliminato altrove: non ricompare, e si dice', [r, detto])
    r, detto, A = task('Segna fatto', lambda B: cambia(B, 't1', fatto=True)); ok([x[3] for x in r] == [True] * 2 and 'Cambiato su un altro dispositivo: «Consegna relazione». Ricontrolla.' in detto, 'Segna fatto, già fatto altrove: resta fatto, non torna da fare', r)
    r, detto, A = task('Segna fatto', lambda B: B.evaluate("() => spuntaTask(Stato.prendi('t1'))"), rrule=SERIE)
    ok([x[2:] for x in r] == [['2026-12-21T09:00', False]] * 2 and '«Consegna relazione» (scadenza). Ricontrolla.' in detto, 'Segna fatto, ricorrente già spuntato altrove: una scadenza avanti, non due', r)
    r, detto, A = task('Segna fatto', None, rrule=SERIE); ok([x[2:] for x in r] == [['2026-12-21T09:00', False]] * 2 and 'Prossima scadenza' in detto, 'Segna fatto, ricorrente, senza intoppi: come prima', [r, detto])
    A.locator('#avvisi .avviso button', has_text='Annulla').click(); A.evaluate('async () => { await Stato.scritto(); }'); ok(vede(A, 't1', 'scadenza') == '2026-12-20T09:00', 'Segna fatto, «Annulla» riporta la scadenza', vede(A, 't1', 'scadenza'))
    b.close()
print('\nTUTTO OK' if not err else '\n%d FALLITI' % len(err)); sys.exit(1 if err else 0)
