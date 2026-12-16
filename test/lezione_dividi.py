"""16/12/2026 (R2 del giro di revisioni, voce 127): la divisione in concetti legge le pagine in tutte le forme che il prompt suggerisce.
Il prompt di «Dividi» chiede «le etichette tra [p. …]»: Claude (banco R2, 16 risposte su 16) risponde "[p. 36]", con le parentesi.
Prima l'app toglieva solo «p.»: nessuna etichetta riconosciuta → ogni concetto riceveva TUTTE le pagine della lezione (a 20 pagine:
20 pagine per schermata, spiegazioni ripetute e prompt enormi). Forme accettate (regola sulla forma, non su un libro):
"36", "p. 36", "[p. 36]", "[36]", "pp. 36-38", "[pp. 36–38]", "36-38"; un'etichetta che non esiste si scarta, come prima.
Chromium su dist-artefatto/, `sample` finto, nessuna AI vera. Due materie e due lingue (anatomia IT, economia EN)."""
import os, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA

RAD = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

ANAT = ['Il plesso brachiale nasce dalle radici da C5 a T1.', 'Le radici formano tre tronchi.', 'I tronchi formano i fasci.',
        'Il nervo mediano nasce dai fasci.', 'Il nervo ulnare innerva la mano.', 'Il nervo radiale innerva gli estensori.']
ECON = ['Exchange rates are set in the foreign exchange market.', 'Demand for a currency comes from exporters.',
        'Supply of a currency comes from importers.', 'Hedging reduces currency risk.', 'Purchasing power parity in the long run.']
DIVISIONI = {
  'Anatomia': [['Radici', ['[p. 41]']], ['Tronchi e fasci', ['[pp. 42-43]']], ['Nervi del braccio', ['p. 44', '[45]', '46']], ['Inventato', ['[p. 99]']]],
  'Economics': [['Foreign exchange market', ['[p. 712]']], ['Demand and supply of currency', ['pp. 713–714']], ['Hedging and PPP', ['715-716']]],
}
SAMPLE = """window.__div = %s; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => t.content).join('\\n');
  if (p.includes('domande di verifica')) return { text: JSON.stringify({ domande: [] }), modelTierApplied: o.modelTier };
  if (p.includes('Dividi queste pagine')) { const m = p.includes('plesso') ? 'Anatomia' : 'Economics';
    return { text: JSON.stringify({ concetti: window.__div[m].map(([titolo, pagine]) => ({ titolo, pagine })) }), modelTierApplied: o.modelTier }; }
  return { text: 'Spiegazione [p. 41].', modelTierApplied: o.modelTier, modelApplied: null }; } };""" % __import__('json').dumps(DIVISIONI)

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate("""async ([a, e]) => { await caricaFontiStudio(); await Promise.all([
      Stato.salva({ id: 'lzd-anat', type: 'libro', updatedAt: 0, nome: 'Anatomia', materia: 'Anatomia', fonte: 'mano',
        mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 6, stampDa: 41 }] }, pdf: [{ nome: 'a.pdf', id: 'locale-lzda', versione: 'v1', pagine: 6 }] }),
      Stato.salva({ id: 'lzd-econ', type: 'libro', updatedAt: 0, nome: 'Economics', materia: 'Economics', fonte: 'mano',
        mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 5, stampDa: 712 }] }, pdf: [{ nome: 'e.pdf', id: 'locale-lzde', versione: 'v1', pagine: 5 }] }),
      TestoPdf.inCache('bib:locale-lzda', 'eol', a), TestoPdf.inCache('bib:locale-lzde', 'eol', e)]); }""", [ANAT, ECON])
    pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
    for lid, k, atteso in [('lzd-anat', 6, [['Radici', [1]], ['Tronchi e fasci', [2, 3]], ['Nervi del braccio', [4, 5, 6]], ['Inventato', [1, 2, 3, 4, 5, 6]]]),
                           ('lzd-econ', 5, [['Foreign exchange market', [1]], ['Demand and supply of currency', [2, 3]], ['Hedging and PPP', [4, 5]]])]:
        p = list(range(1, k + 1))
        pg.evaluate("([id, p]) => { void Lezione.apri(id, p); }", [lid, p])
        pg.wait_for_function("([id, p]) => { const z = Lezione.prendi(Lezione.idDi(id, p)); return z && z.schermate && z.schermate.length > 0; }", arg=[lid, p], timeout=8000)
        sc = pg.evaluate("([id, p]) => Lezione.prendi(Lezione.idDi(id, p)).schermate.map(s => [s.concetto, s.pagine])", [lid, p])
        got = {c: q for c, q in sc}
        for c, q in atteso:
            if c == 'Inventato': ok(got.get(c) == q, '%s: etichetta che non esiste → tutte le pagine, come prima (%s)' % (lid, got.get(c)))
            else: ok(got.get(c) == q, '%s: «%s» = PDF %s (%s)' % (lid, c, q, got.get(c)))
        pg.evaluate("() => document.querySelectorAll('.visore').forEach(v => v.via ? v.via() : v.remove())")
    ok(not perr, 'nessun errore della pagina (%s)' % perr[:2])
    b.close()
srv.shutdown()
print('\n%d controlli falliti' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
