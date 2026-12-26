"""28/12/2026 (trovato da G): in «Ricalcola» un taglio, anche quello «Consigliato», poteva togliere simulazione e revisione dell'ultima settimana senza dirlo.
- per ogni taglio: se nel piano salvato manca una simulazione, il taglio l'aveva detto prima di «Conferma» e resta nella nota; se non manca, non lo dice; con più piani c'è la materia;
- un taglio che toglie una simulazione che senza tagli ci sarebbe non è mai «Consigliato»; senza tagli lo dice il foglio in alto.
Esame l'11/01, orologio al 23/12, dati inventati. Uso: python3 test/tagli_simulazione.py [cartella per le foto]"""
import os, re, sys
from playwright.sync_api import sync_playwright
from comune import conferma_ricalcolo, ricalcolo_pronto, servi
from comune_ricalcola import strumenti
srv, BASE = servi(os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))); err = []
SIM = "() => Object.fromEntries(Studio.pkPiani().filter(p => PianiAI.eAI(p)).map(p => [p.id, { sim: p.giorni.flatMap(g => g.voci.filter(v => /^📝/.test(v.t)).map(() => g.data)), nota: p.nota || '' }]))"
TUTTE = {'2027-01-05': 'del 5 gennaio', '2027-01-08': 'dell’8 gennaio'}; MAT = [('BIO', 'Biologia', 'ai-r1'), ('CHI', 'Chimica', 'ai-r2'), ('ECO', 'Economics', 'ai-r3')]
with sync_playwright() as p:
    b = p.chromium.launch(); ok, pagina, piani, apri, num, cambia, fascia, foto = strumenti(b, BASE, err); tolte = ripete = 0
    for argomenti, ore in (((14,), '1,5'), ((12, 10, 8), '4'), ((8, 8, 8), '3'), ((14, 12, 10), '2')):
        ctx, pg = pagina(); piani(pg, [(c, m, n, 19, i) for (c, m, i), n in zip(MAT, argomenti)]); prima = pg.evaluate("() => JSON.stringify(Studio.pkPiani().filter(p => PianiAI.eAI(p)))"); caso = '%d piani, %s ore' % (len(argomenti), ore)
        def foglio():
            pg.evaluate("s => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); for (const p of JSON.parse(s)) PianiAI.salvaPiano(p); }", prima); apri(pg); c = pg.locator('.ric input[aria-label="Ore al giorno"]').first
            c.fill(ore); c.dispatch_event('change'); pg.wait_for_selector('.ric-attesa'); ricalcolo_pronto(pg)
        foglio(); tagli = pg.evaluate("() => [...document.querySelectorAll('.pai-gradino')].map(x => [x.dataset.g, x.classList.contains('consigliato')])"); base = None; storti, consigliati = [], []
        if len(sys.argv) > 1: pg.locator('.pai-scala').scroll_into_view_if_needed(); pg.screenshot(path='%s/tagli-%d-%s.png' % (sys.argv[1], len(argomenti), ore))
        for g, cons in [(None, False)] + tagli:
            if g: foglio(); pg.locator('.pai-gradino[data-g="%s"]' % g).click()
            t = pg.locator('.pai-gradino[data-g="%s"]' % g if g else '.ric-esito > section >> nth=0').inner_text(); ripete = max(ripete, t.count('simulazione')); conferma_ricalcolo(pg); s = pg.evaluate(SIM); base = base or s
            for cod, nome, i in MAT[:len(argomenti)]:
                for d, detta in TUTTE.items():
                    manca = d not in s[i]['sim']; tolte += manca and g is not None
                    m = re.search(r'la simulazione ([^:]*?\d°? gennaio(?=[.:]))', t); pezzo = '' if not m else m[1] if len(argomenti) == 1 else next((x for x in m[1].split(', ') if x.startswith('di %s ' % nome)), '')
                    if manca != ('nessuna simulazione' in t or detta in pezzo) or manca != (detta in s[i]['nota'].split('Piano parziale')[0]): storti.append((g, nome, d, manca, t[-200:], s[i]['nota'][:120]))
            if cons and any(set(base[i]['sim']) - set(s[i]['sim']) for i in s): consigliati.append(g)
        ok(len(tagli) >= 2 and not storti, '%s, %d tagli: ogni simulazione che manca è detta prima di «Conferma» e nella nota, e solo quelle (%s)' % (caso, len(tagli), storti[:2])); ok(not consigliati, '%s: nessun taglio «Consigliato» toglie una simulazione (%s)' % (caso, consigliati)); ctx.close()
    ok(tolte > 20, 'la prova copre i tagli che tolgono simulazioni (%d)' % tolte); ok(ripete == 1, 'una frase sola per taglio, anche con tre piani (%d)' % ripete); b.close()
srv.shutdown(); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); raise SystemExit(1 if err else 0)
