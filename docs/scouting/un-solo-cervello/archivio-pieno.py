"""N59, soglia B1 di D (27/12/2026): con l'archivio pieno, il solo girare nell'app non cambia nessun record, a layout acceso come a spento.
Uso: python3 docs/scouting/un-solo-cervello/archivio-pieno.py   (serve dist-prova-layout/, da prepara.mjs)
Tre piani finti più 4.000 record; si aprono tutti i livelli del layout nuovo, della Biblioteca e di Wind, poi le sezioni di prima. Si dice anche quanto ci mette una sezione ad aprirsi."""
import json, os, sys
R = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')); sys.path[:0] = [os.path.join(R, 'test'), os.path.join(os.path.dirname(os.path.abspath(__file__)), 'prova-app')]
from playwright.sync_api import sync_playwright
from comune import servi
import livelli as L
srv, BASE = servi(os.path.join(R, 'dist-prova-layout')); err = []
PIENO = """async () => { const g = n => ymd(piuGiorni(oggi(), n)), M = ['BIO', 'CHI', 'STO', 'ECO']; for (let i = 0; i < 1600; i++) Stato.salva({ id: 'x-ev' + i, type: 'evento', updatedAt: 0, titolo: 'Evento ' + i, inizio: g(i % 400 - 200) + 'T1' + i % 9 + ':00', fine: g(i % 400 - 200) + 'T1' + i % 9 + ':45', tuttoIlGiorno: false, categoriaId: '' }, true);
  for (let i = 0; i < 1000; i++) Stato.salva({ id: 'x-pr' + i, type: 'task', updatedAt: 0, titolo: 'Promemoria ' + i, scadenza: i % 7 ? g(i % 60 - 30) : null, priorita: i % 3, fatto: i % 4 === 0 }, true);
  for (let i = 0; i < 1000; i++) Stato.salva({ id: 'x-ap' + i, type: 'appunto', updatedAt: 0, titolo: 'Appunto ' + i, testo: '# Titolo\\n' + 'Una riga di prova. '.repeat(20), materia: M[i % 4] }, true);
  for (let i = 0; i < 400; i++) Stato.salva({ id: 'x-l' + i, type: 'libro', updatedAt: 0, nome: 'Libro ' + i, materia: M[i % 4], pdf: [{ id: 'drv-x' + i, nome: 'Libro ' + i + '.pdf', pagine: 90 }], fonte: 'auto', mappa: null }, true); await Stato.scritto(); disegna(); }"""
FOTO = "() => Stato.scritto().then(() => JSON.stringify(Object.fromEntries([...Stato.rec.values()].map(r => [r.type + ' ' + r.id, JSON.stringify(r)]))))"
def cambiati(a, z): a, z = json.loads(a), json.loads(z); return sorted(k for k in set(a) | set(z) if a.get(k) != z.get(k)), len(z)
def misura(f, n=[0]): n[0] = P.evaluate('() => performance.now()'); f(); return P.evaluate('() => performance.now()') - n[0]
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 390, 'height': 844}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce', bypass_csp=True); c.add_init_script(L.UTENTE); P = c.new_page(); P.err = []; P.on('pageerror', lambda e: P.err.append(str(e)))
    liv, _ = L.trova(P, BASE); L.entra(P, BASE, 1); P.evaluate(PIENO); P.evaluate(L.LETTI)
    for n in ('Home', 'Calendario', 'Studio', 'Biblioteca', 'Wind', 'Home'): P.locator('.tabbar button', has_text=n).click(); P.wait_for_timeout(600)
    prima = P.evaluate(FOTO); tempi = []
    for sc, via in liv: tempi.append((misura(lambda: L.vai(P, sc, via)), L.nome(sc, via)))
    P.locator('.tabbar button', has_text='Biblioteca').click(); P.wait_for_selector('.rm-bi')
    for q in L.BIB: tempi.append((misura(lambda: L.vai_bib(P, q)), 'biblioteca, ' + q))
    for q in L.WIND: tempi.append((misura(lambda: L.vai_wind(P, q)), 'wind, ' + (q or 'cima')))
    P.wait_for_timeout(3500); d, n = cambiati(prima, P.evaluate(FOTO)); tempi.sort(reverse=True); print('acceso: %d schermate, %d record, %d cambiati' % (len(tempi), n, len(d)), d[:10]); print('  più lente (12 fotogrammi compresi): ' + '; '.join('%s %.0f ms' % (k, t) for t, k in tempi[:4])); d and err.append('acceso')
    n > 4000 or err.append('archivio non pieno'); P.evaluate("() => { localStorage.removeItem('imc-rami'); disegna(); }"); P.wait_for_timeout(600); prima = P.evaluate(FOTO)
    for s in ('oggi', 'cal', 'studio', 'progressi', 'biblioteca', 'appunti', 'task', 'cerca', 'altro'): P.evaluate('s => vai(s)', s); P.wait_for_timeout(400)
    P.wait_for_timeout(3500); d, n = cambiati(prima, P.evaluate(FOTO)); print('spento: 9 sezioni, %d record, %d cambiati' % (n, len(d)), d[:10]); d and err.append('spento')
    P.evaluate("() => Stato.salva({ ...Stato.prendi('x-pr1'), titolo: 'Cambiato' })"); d, _ = cambiati(prima, P.evaluate(FOTO)); print('controprova: un record cambiato si vede: %s' % d); 'task x-pr1' in d or err.append('controprova'); P.err and err.append('errori: %s' % P.err[:3]); b.close()
srv.shutdown(); print('TUTTO OK' if not err else 'FALLITI: %s' % err); sys.exit(1 if err else 0)
