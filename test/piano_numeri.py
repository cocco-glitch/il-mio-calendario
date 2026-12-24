"""24/12/2026 (N16): gli stessi numeri in «Ricalcola» e in «Preparazione». Prima «Preparazione» contava le voci del calendario come argomenti: con 16 argomenti
diceva «0 di 144 argomenti» e stimava il tempo su 144. IT con tutto in calendario, EN con argomenti che non ci stanno. 360 px, servizi spenti, dati inventati.
Uso: python3 test/piano_numeri.py"""
from comune_ricalcola import strumenti
import os
from playwright.sync_api import sync_playwright
from comune import servi, conferma_ricalcolo

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
err = []

with sync_playwright() as pw:
    br = pw.chromium.launch(); ok, pagina, piani, apri, num, cambia, fascia, foto = strumenti(br, BASE, err)
    for nome, l, opz in (('Biologia, ci sta tutto', ('BIO', 'Biologia', 16, 19, 'ai-r1'), None), ('Economics, non ci sta', ('ECO', 'Economics', 60, 40, 'ai-r1'), {'maxOreGiorno': 2, 'livelloIntensita': 1})):
        ctx, pg = pagina(); piani(pg, [l], opz); pg.evaluate("() => { lez('U1', 4, 3); quiz('U1', 10, 10); V('U2', 1).forEach(v => Studio.segnaStepAMano(v.k, P(), true)); }")
        apri(pg); fatti, restano, fuori = num(pg); conferma_ricalcolo(pg); tot = l[2]
        pg.evaluate("() => { vaiStudio('piano', { piano: 'ai-r1' }); apriPreparazione(P()); }"); pg.locator('[data-prep=scenario]').wait_for(); t = {k: pg.locator('[data-prep="%s"]' % k).first.inner_text() for k in ('programma', 'materiali', 'rischio-piano', 'scenario')}
        ok(fatti == 2 and fatti + restano + fuori == tot and '%d di %d argomenti già studiati' % (fatti, tot) in t['programma'] and 'schede' not in t['programma'], '%s: %d già studiati su %d, come in «Ricalcola» (%s)' % (nome, fatti, tot, t['programma']))
        ok('di %d argomenti' % tot in t['materiali'] and '%d di %d senza minuti' % (fuori, tot - fatti) in t['rischio-piano'], '%s: %d senza minuti in calendario, quelli «fuori» (%s)' % (nome, fuori, t['rischio-piano']))
        ok('%d di %d hanno tempo sufficiente' % (restano, tot - fatti) in t['scenario'], '%s: la stima è sugli argomenti, non sulle voci (%s)' % (nome, t['scenario'])); ctx.close()
    br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
