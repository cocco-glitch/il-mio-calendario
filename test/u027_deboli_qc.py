"""U-027 tappa C2: «Punti deboli per tipo» (Statistiche) mette i quiz creati (id «qc-…») nella materia giusta invece che
nel gruppo «?»: la materia della voce del piano (voceId «CHI~…») o, senza piano, quella scritta nel quiz. Le schede del
programma (id «BIO1.1-…») restano come prima. Rosso prima: i quiz qc- finivano tutti in «?»."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, apri_pieghe

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_context(viewport={'width': 360, 'height': 800}).new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_function("() => typeof vai === 'function'")
    g = pg.evaluate("""async () => { await caricaChunk('progressi.js', () => typeof puntiDeboli !== 'undefined');
      const q = (id, o) => Stato.salva({ id, type: 'qcreato', updatedAt: 0, titolo: id, argomento: id, materia: 'Studio', cosa: 'misto', creato: '', fonti: [], domande: [], scartate: 0, modelli: [], ...o }, true);
      q('qc-piano', { materia: 'Chimica generale', voceId: 'CHI~ai1~U3~L1', pianoId: 'ai1' }); q('qc-libero', { materia: 'Storia' });
      const pr = (sk, d) => Stato.salva({ id: 'prog-' + sk, type: 'progresso', updatedAt: 0, deboli: d }, true);
      pr('qc-piano', [['Applicativo', 1, 4]]); pr('qc-libero', [['Sbarramento', 2, 2]]); pr('BIO1.1-1', [['Trabocchetto', 0, 3]]); pr('qc-orfano', [['Problema', 1, 2]]);
      return puntiDeboli().gruppi.map(x => [x.chiave, x.righe.map(r => r.tipo).join(',')]); }""")
    d = dict(g)
    ok(d.get('CHI') == 'Applicativo', 'quiz del piano AI nella materia della voce (CHI): %s' % g)
    ok(d.get('Storia') == 'Sbarramento', 'quiz libero nella materia scritta nel quiz: %s' % g)
    ok(d.get('BIO') == 'Trabocchetto', 'schede del programma invariate (BIO): %s' % g)
    ok(d.get('?') == 'Problema', 'solo un quiz senza record resta in «?»: %s' % g)
    pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove()); UI.studioVista = 'statistiche'; vai('studio'); 0")
    apri_pieghe(pg); pg.wait_for_selector('.debole-riga')   # 19/12: Progressi piega gli approfondimenti
    piega = pg.locator('.pr-piega', has_text='Punti deboli per tipo di domanda')   # il titolo sta nella riga della piega
    card = piega.inner_text()
    ok('Storia' in card and 'Applicativo' in card and card.count('?') <= 1, 'Studio › Progressi › Statistiche mostra i gruppi per materia (%s)' % card.replace('\n', ' | ')[:200])
    piega.screenshot(path='test/artifacts/u027-deboli-360.png')
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('U-027 C2: %d controlli falliti' % len(err) if err else 'TUTTO OK U-027 C2')
raise SystemExit(1 if err else 0)
