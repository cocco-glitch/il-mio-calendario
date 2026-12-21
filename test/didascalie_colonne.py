"""Didascalie a due colonne (A, 20/12; scheda docs/schede/2026-12-20-didascalie-due-colonne.md). Sintomo dell'utente, in tutte le
materie: la didascalia della figura prende la riga della colonna accanto («Figura 19.18cioè circa 15 volte maggiore…»).
- R1 (posizioni): PaginaLibro.righe(colonne) separava le colonne solo oltre 2,5 altezze di riga; con un'intercolonna stretta e il flusso
  intercalato la riga della didascalia prendeva la colonna accanto. Ora le colonne si ricavano dai margini sinistri frequenti della pagina.
- R2 (testo): Locale.didascalia tronca all'etichetta un «Figura N» attaccato senza spazio a una parola minuscola.
PDF di prova (test/pdf_colonne_intercalate.py): IT fisiologia, EN economia, e una pagina a una colonna (invariata). Node + Chromium, 0 token."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi
from pdf_colonne_intercalate import pdf, DIDA

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 780})
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    r = pg.evaluate("""async (a) => { await caricaPdfJs(); const doc = await TestoPdf.apri(new Uint8Array(a));
      await caricaChunk('pagina-libro.js', () => typeof PaginaLibro !== 'undefined'); await caricaChunk('figure-libro.js', () => typeof FigureLibro !== 'undefined');
      const out = []; for (let n = 1; n <= 3; n++) { const q = await doc.getPage(n), { ls } = await PaginaLibro.righe(q, true), f = await FigureLibro.trova(q, Locale.didascalia);
        const lr = await PaginaLibro.righe(q, false);
        out.push({ riga: (ls.find(x => /^Fig/.test(x.s.trim())) || {}).s, dida: f.map(x => x.dida), larghe: lr.ls.length }); }
      return out; }""", pdf())
    for i, (nome, x) in enumerate(zip(['IT fisiologia', 'EN economia', 'una colonna'], r)):
        ok(x['dida'] == [DIDA[i]], '%s: didascalia intera e senza la colonna accanto (%s)' % (nome, x['dida']))
        ok(x['riga'] and x['riga'].startswith(DIDA[i][:30]) and 'cioè' not in x['riga'] and 'buyers' not in x['riga'] and 'quantity demanded' not in x['riga'], '%s: la riga della didascalia resta nella sua colonna (%r)' % (nome, x['riga']))
    # Percorso visibile (Chromium 360 px): lezione con il PDF a due colonne → figura dopo il paragrafo che la nomina → tocco → visore.
    # Il testo della pagina è quello del flusso PDF ('eol'), dove la colonna accanto si attacca all'etichetta (R2 + R1 insieme).
    v = pg.evaluate("""async (a) => { await caricaFontiStudio(); await PdfCache.conserva('locale-dc', new Uint8Array(a), 'v1');
      await Stato.salva({ id: 'dc-lib', type: 'libro', updatedAt: 0, nome: 'Fisiologia', materia: 'Fisiologia', fonte: 'auto', mappa: null,
        pdf: [{ nome: 'due-colonne.pdf', id: 'locale-dc', versione: 'v1', pagine: 3 }] });
      await caricaChunk('figure-libro.js', () => typeof FigureLibro !== 'undefined');
      const t = document.createElement('div'), f = document.createElement('div'), p = document.createElement('p'); t.className = 'lz-testo';
      p.textContent = 'La Figura 4.12 mostra la conduzione saltatoria.'; t.append(p); document.querySelector('main, body').prepend(t, f);
      await FigureLibro.metti(f, t, Stato.prendi('dc-lib'), [{ n: 1, s: '1', testo: 'Nel neurone…\\nFigura 4.12cioè circa 15 volte maggiore della velocità di un assone\\n…' }]);
      const b = t.querySelector('.lz-fig'); if (!b) return null; const s = b.querySelector('span').cloneNode(true); s.querySelector('.linguetta')?.remove(); return s.textContent.trim(); }""", pdf())
    ok(v == DIDA[0], 'lezione: la figura porta la didascalia intera, senza la colonna accanto (%r)' % v)
    if v:
        pg.locator('.lz-testo .lz-fig').first.click(); pg.wait_for_selector('.fig-zoom-dida')
        z = pg.evaluate("() => ({ d: document.querySelector('.fig-zoom-dida').textContent, w: document.documentElement.scrollWidth })")
        ok(z['d'] == DIDA[0] and z['w'] <= 360, 'visore a 360 px: didascalia intera, niente scorrimento orizzontale (%s)' % z)
        pg.wait_for_function("() => !document.getAnimations().some(a => a.playState === 'running' && a.effect.getTiming().iterations !== Infinity)")
        pg.screenshot(path=os.path.join(QUI, 'artifacts', 'didascalie_colonne_360.png'))
    # R2: etichetta attaccata a una minuscola → solo l'etichetta (IT, EN); negativi intatti
    casi = {'Figura 19.18cioè circa 15 volte maggiore': 'Figura 19.18', 'Figure 7.3whereas the market price': 'Figure 7.3',
            'Tabella 2.1nella colonna accanto': 'Tabella 2.1', 'Figura 3b Le cellule': 'Figura 3b Le cellule',
            'Fig. 2.1 Il cuore': 'Fig. 2.1 Il cuore', 'Table 4 Prices by year': 'Table 4 Prices by year'}
    got = pg.evaluate("c => Object.fromEntries(Object.keys(c).map(k => [k, Locale.didascalia(k)]))", casi)
    for k, v in casi.items(): ok(got[k] == v, 'R2: %r → %r (atteso %r)' % (k, got[k], v))
    b.close()
srv.shutdown()
if err: print('\n'.join('FAIL ' + e for e in err)); raise SystemExit(1)
print('TUTTO OK')
