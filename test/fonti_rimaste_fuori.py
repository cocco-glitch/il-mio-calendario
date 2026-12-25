"""27/12/2026: «Cerca materiale su Drive» del Centro quiz lasciava fuori dei file senza dirlo (più di 200 in una cartella, più di 6 cartelle, più di 40 per nome, le sottocartelle), mostrava 25 dispense
ma le usava tutte, perdeva la seconda parte di un libro scritta a mano, e un nome scritto a mano finiva oltre i 12 che il prompt cita.
Dai comandi veri: Centro, passo 1, ricerca, spunte, «Avanti», prompt del passo 2. Drive finto a pagine, dati inventati, IT ed EN. Uso: python3 test/fonti_rimaste_fuori.py"""
import json, os, re, tempfile, time, unicodedata
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo

srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
CART, PDF = 'application/vnd.google-apps.folder', 'application/pdf'
FRASE = "Su Drive c'è altro, rimasto fuori: se ti serve, scrivi i nomi dei file più sotto, in «Fonti senza Drive»."
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

class Drv(Drive):
    """Elenchi a pagine come Google, coi filtri per nome, tipo e cartella."""
    def chiama(s, metodo, url, corpo):
        u = urlparse(url); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if metodo != 'GET' or not u.path.endswith('/files') or 'pageSize' not in q: return super().chiama(metodo, url, corpo)
        t = q['q']; par = re.search(r"'([^']+)' in parents", t); nome = re.search(r"name contains '([^']+)'", t); si = re.search(r"mimeType = '([^']+)'", t); no = re.search(r"mimeType != '([^']+)'", t)
        l = [x for x in s.f.values() if not x.get('trashed') and (not par or par[1] in x['parents']) and (not nome or nome[1].lower() in x['name'].lower()) and (not si or x['mimeType'] == si[1]) and (not no or x['mimeType'] != no[1])]
        a = int(q.get('pageToken', 0)); n = min(int(q['pageSize']), 1000)
        return [200, json.dumps({'files': l[a:a + n], **({'nextPageToken': str(a + n)} if a + n < len(l) else {})})]
    def riempi(s, voci):
        for i in [i for i, x in s.f.items() if x.get('prova')]: del s.f[i]
        for i, nome, padre, cart in voci: s.f[i] = {'id': i, 'name': nome, 'parents': [padre], 'mimeType': CART if cart else PDF, 'modifiedTime': '2026-12-01T10:00:00.000Z', 'prova': 1}

ns = {}; src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v063_centro.py'), encoding='utf8').read(); exec(src[src.index('def pdf_libro'):src.index('PDF = os.path')], ns); TMP = tempfile.mkdtemp()
def cartella(mat, n, k=0): return [('c%d' % k, '%s %d' % (mat, k + 1), 'root', 1)] + [('c%df%d' % (k, i), 'dispensa %s%d-%d.pdf' % (chr(97 + i % 26) * 3, k, i), 'c%d' % k, 0) for i in range(n)]
def apri(pg, mat):
    pg.evaluate("() => { document.querySelectorAll('.visore, .foglio-sfondo, dialog, .aiuto').forEach(x => x.remove()); return Promise.all(Stato.tutti('creazione').map(r => Stato.elimina(r.id))); }")
    pg.evaluate("() => conStrumentiQuiz(() => CentroUI.apri())"); z = pg.locator('.centro-zona'); z.wait_for()
    z.locator('select[aria-label="Materia"]').select_option(label=mat); z.locator('input[aria-label^="Step"]').fill('1.1'); return z
stato = lambda z: z.locator('.fonti > [role=status]')
def cerca(pg, mat, voci):
    pg.drv.riempi(voci); z = apri(pg, mat); z.get_by_role('button', name='Cerca materiale su Drive').click()
    pg.wait_for_function("() => /Trovati|Nessun|non riuscita/.test(document.querySelector('.centro-zona .fonti > [role=status]').textContent)"); return z
def avanti(pg, z):
    z.get_by_role('button', name='Avanti →').click(); pg.wait_for_function("() => /Passo 2/.test(document.querySelector('.centro-passo')?.textContent || '')")
    return pg.evaluate("() => ({ f: Stato.tutti('creazione')[0].fonti, t: [...document.querySelectorAll('.centro-zona textarea')].map(x => x.value).join(' ') })")

with sync_playwright() as p:
    b = p.chromium.launch()
    for L, MAT, LIB in (('it', 'Istologia', 'Atlante'), ('en', 'Contract law', 'Casebook')):
        d = Drv(); pg = dispositivo(b, BASE, d); pg.drv = d; pg.set_viewport_size({'width': 360, 'height': 780}); pg.evaluate("async () => { await Drive.sincronizza(false); }")
        pg.evaluate("async n => { Drive.programma = () => {}; await Stato.salva({ id: 'mat-PRV', type: 'materia', updatedAt: 0, codice: 'PRV', nome: n, colore: '#447744' }); }", MAT)
        # 1. la frase c'è quando resta fuori qualcosa, e solo allora
        sotto = cartella(MAT, 3) + [('s', 'Slide', 'c0', 1), ('sf', 'lezione.pdf', 's', 0)]; letta = cartella(MAT, 3) + [('s', MAT + ' slide', 'c0', 1), ('sf', 'lezione.pdf', 's', 0)]
        nomi = lambda n: [('n%d' % i, '%s dispensa %s%d.pdf' % (MAT, chr(97 + i % 26) * 3, i), 'root', 0) for i in range(n)]
        for che, voci, trovati, fuori in (('200 in una cartella', cartella(MAT, 200), 200, False), ('201 in una cartella', cartella(MAT, 201), 200, True), ('6 cartelle', sum((cartella(MAT, 2, k) for k in range(6)), []), 12, False),
                                          ('7 cartelle', sum((cartella(MAT, 2, k) for k in range(7)), []), 12, True), ('una sottocartella', sotto, 3, True), ('una sottocartella già letta, col nome della materia', letta, 4, False),
                                          ('40 per nome', nomi(40), 40, False), ('41 per nome', nomi(41), 40, True), ('41 per nome, tutti nella cartella', [('c0', MAT, 'root', 1)] + [(i, n, 'c0', c) for i, n, _, c in nomi(41)], 41, False), ('solo una sottocartella', [('c0', MAT, 'root', 1), ('s', 'Slide', 'c0', 1), ('sf', 'lezione.pdf', 's', 0)], 0, True), ('niente', [], 0, False)):
            z = cerca(pg, MAT, voci); t = stato(z).inner_text(); n = int((re.search(r'Trovati (\d+)', t) or [0, 0])[1]); aperto = z.locator('.fonti details').evaluate('x => x.open')
            ok(n == trovati and (FRASE in t) == fuori == aperto, '%s, %s: trovati %d, frase %s, riquadro %s' % (L, che, n, 'sì' if FRASE in t else 'no', 'aperto' if aperto else 'chiuso'))
        # 2. ogni file usato si può vedere e togliere, dal telefono, in fretta
        t0 = time.time(); z = cerca(pg, MAT, cartella(MAT, 200)); ms = (time.time() - t0) * 1000; righe = z.locator('.fonti label.riga-tra'); altro = z.locator('.fonti .blocchi-altro'); r0 = righe.count()
        conto = lambda: z.locator('.fonti p [role=status]').inner_text().strip(); ok(conto() == '200 scelti su 200, compresi quelli non mostrati', '%s, il conto dice anche dei nascosti: «%s»' % (L, conto()))
        ok(r0 == 25 and altro.is_visible() and re.search(r'di 175$', altro.inner_text()), '%s, 200 dispense: %d a schermo e «%s»' % (L, r0, altro.inner_text() if altro.count() else ''))
        k = 0
        while altro.count() and k < 9: altro.click(); k += 1
        ok(righe.count() == 200, '%s, con %d tocchi si vedono tutte (%d); ricerca e schermata in %d ms' % (L, k, righe.count(), ms))
        ok(pg.evaluate("() => { const f = document.querySelector('.centro-zona'); return [...f.querySelectorAll('label.riga-tra, .fonti textarea, .fonti > [role=status]')].every(x => { const r = x.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + .5; }); }"), L + ', a 360 px niente esce dal bordo')
        for i in range(righe.count()): righe.nth(i).locator('input').set_checked(i < 3)
        c3 = conto(); r = avanti(pg, z); nel = sorted(set(re.findall(r'dispensa [a-z]+[-0-9]+\.pdf', r['t']))); ok(len(r['f']['slide']) == len(nel) == 3 and c3.startswith('3 scelti su 200') and 'e altri' not in r['t'].split('Slide e dispense')[1].split('\n')[0], '%s, tolte 197 spunte: «%s», nel prompt %s' % (L, c3, nel))
        # quanti nomi a mano passano: 12 per tipo, i primi della lista (testo del prompt fermo)
        z = cerca(pg, MAT, cartella(MAT, 200)); z.locator('.fonti details').evaluate('x => { x.open = true; }'); mano = ['Slide mia %d.pdf' % i for i in range(1, 16)]; ta = z.locator('.fonti textarea'); dodici = z.get_by_text("L'AI legge i primi 12 nomi di ogni tipo: metti in cima quelli che contano."); v = []
        for x in ([], mano[:12], mano[:12] + ['Trattato %s.pdf' % c for c in 'abcde'], mano[:13], mano[:12], mano): ta.fill('\n'.join(x)); v.append(dodici.count())
        ok(v == [0, 0, 0, 1, 0, 1], '%s, il limite dei 12 si dice solo quando i nomi a mano di un tipo sono di più, libri esclusi (%s)' % (L, v))
        r = avanti(pg, z); nel = [m for m in mano if '«%s»' % m in r['t']]
        ok(nel == mano[:12] and 'e altri 203' in r['t'], '%s, 15 nomi a mano e 200 da Drive: nel prompt i primi %d' % (L, len(nel)))
        # 3. i nomi scritti a mano: nel prompt anche con tante dispense, una volta sola, e le parti di un libro insieme
        for n in (3, 60, 300):
            z = cerca(pg, MAT, cartella(MAT, n)); z.locator('.fonti details').evaluate('x => { x.open = true; }'); z.locator('.fonti textarea').fill('Slide finali Bianchi.pdf\nSlide finali Bianchi.pdf\ndispensa aaa0-0.pdf'); r = avanti(pg, z); s = r['f']['slide']
            ok('«Slide finali Bianchi.pdf»' in r['t'] and len(s) == len(set(s)) == min(n, 200) + 1, '%s, %d dispense e una scritta a mano: nel prompt %s, %d fonti, %d diverse' % (L, n, 'c\'è' if '«Slide finali Bianchi.pdf»' in r['t'] else 'MANCA', len(s), len(set(s))))
        z = cerca(pg, MAT, [('c0', MAT, 'root', 1), ('p1', LIB + ' 1-300.pdf', 'c0', 0)]); z.locator('.fonti details').evaluate('x => { x.open = true; }'); z.locator('.fonti textarea').fill(LIB + ' 601-900.pdf\n' + LIB + ' 301-600.pdf\n' + LIB + ' 1-300.pdf')
        r = avanti(pg, z); lib = [[x['nome'], x['pdf'], x.get('segmenti')] for x in r['f']['libri']]
        ok(lib == [[LIB, [LIB + ' 1-300.pdf', LIB + ' 301-600.pdf', LIB + ' 601-900.pdf'], True]] and LIB + ' (3 PDF' in r['t'], '%s, prima parte da Drive e altre due a mano: un libro con tre parti (%s)' % (L, lib))
        z = cerca(pg, MAT, [('c0', MAT, 'root', 1), ('p1', LIB + ' 1-300.pdf', 'c0', 0)]); z.get_by_label('Usa ' + LIB).uncheck(); r = avanti(pg, z); ok(r['f']['libri'] == [], '%s, tolta la spunta al libro: non entra (%s)' % (L, r['f']['libri']))
        # 3b. (D) gli anni di un'edizione non sono pagine; le parti oltre pagina 1800 sì, se continuano le altre. Maiuscole e accenti scritti in due modi: lo stesso libro, col nome di Drive
        ACC = {'it': 'Società', 'en': 'Résumé'}[L]; NFD = unicodedata.normalize('NFD', ACC); E = LIB + ' 2019-2020'; G = [LIB + ' %s.pdf' % x for x in ('1501-1800', '1801-1950', '1951-2100')]
        for che, drv, mano, att in (('edizione su Drive, pagine a mano', [E + '.pdf'], [LIB + ' 1-300.pdf'], [[LIB, [LIB + ' 1-300.pdf']], [E, [E + '.pdf']]]), ('pagine su Drive, edizione a mano', [LIB + ' 1-300.pdf'], [E + '.pdf'], [[LIB, [LIB + ' 1-300.pdf']], [E, [E + '.pdf']]]),
                                    ('tutti e due su Drive', [LIB + ' 1-300.pdf', E + '.pdf'], [], [[LIB, [LIB + ' 1-300.pdf']], [E, [E + '.pdf']]]), ('due edizioni', [E + '.pdf', LIB + ' 2021-2022.pdf'], [], [[E, [E + '.pdf']], [LIB + ' 2021-2022', [LIB + ' 2021-2022.pdf']]]),
                                    ('trattato oltre pagina 1800, tutto su Drive', G[::-1], [], [[LIB, G]]), ('trattato oltre pagina 1800, il seguito a mano', G[:1], G[:0:-1], [[LIB, G]]),
                                    ('maiuscole diverse', [LIB + ' 1-300.pdf'], [LIB.lower() + ' 1-300.PDF', LIB.upper() + ' 301-600.pdf'], [[LIB, [LIB + ' 1-300.pdf', LIB.upper() + ' 301-600.pdf']]]), ('accenti in due modi', [ACC + ' 1-300.pdf'], [NFD + ' 1-300.pdf', NFD + ' 301-600.pdf'], [[ACC, [ACC + ' 1-300.pdf', NFD + ' 301-600.pdf']]])):
            z = cerca(pg, MAT, [('c0', MAT, 'root', 1)] + [('p%d' % i, n, 'c0', 0) for i, n in enumerate(drv)]); z.locator('.fonti details').evaluate('x => { x.open = true; }'); z.locator('.fonti textarea').fill('\n'.join(mano))
            r = avanti(pg, z); lib = sorted([x['nome'], x['pdf']] for x in r['f']['libri']); seg = 'a segmenti' in r['t']; ok(lib == sorted(att) and seg == any(re.search(r' (1-300|1501-1800)', f) for _, fs in att for f in fs) and all(n + ' (%d PDF' % len(fs) in r['t'] for n, fs in att), '%s, %s: nel prompt %s' % (L, che, lib))
        # 4. misurata solo la prima parte: le pagine già misurate sul libro intero restano; se il libro è nuovo, vale la misura fatta
        P1 = os.path.join(TMP, LIB + ' 1-24.pdf'); ns['pdf_libro'](P1); parti = [LIB + ' 1-24.pdf', LIB + ' 25-48.pdf']; INTERO = {'fonte': 'auto-testo', 'affidabilita': 'esatta', 'tratti': [{'pdfDa': 8, 'pdfA': 24, 'stampDa': 1}, {'pdfDa': 25, 'pdfA': 48, 'stampDa': 101}]}
        for gia in (True, False):
            pg.evaluate("async ([n, m, parti, mappa, gia]) => { await caricaStrumentiQuiz(); for (const l of Stato.tutti('libro')) await Stato.elimina(l.id), Stato.rec.delete(l.id); if (gia) await Stato.salva({ id: Centro.idLibro(m, n, parti), type: 'libro', updatedAt: 0, nome: n, materia: m, fonte: 'auto', mappa, misurata: mappa, pdf: parti.map((nome, i) => ({ nome, id: 'd' + i, segmentoDa: 1 + 24 * i })) }, true); }", [LIB, MAT, parti, INTERO, gia])
            z = apri(pg, MAT); z.locator('.fonti details').evaluate('x => { x.open = true; }'); z.locator('input[aria-label="Scegli i PDF del libro da misurare"]').set_input_files(P1); z.get_by_role('button', name='Misura pagine e leggibilità di ' + LIB).click(); pg.wait_for_function("() => /lettura \\d/.test(document.querySelector('.centro-zona .fonti').textContent)")
            z.locator('.fonti textarea').fill(parti[1]); r = avanti(pg, z); l = pg.evaluate("() => Stato.tutti('libro').filter(l => !l.deleted).map(l => [l.pdf.length, l.mappa && l.mappa.tratti])"); m = r['f']['libri'][0].get('mappa')
            ok(len(l) == 1 and l[0][0] == 2 and ((l[0][1] == INTERO['tratti'] == m['tratti']) if gia else bool(l[0][1])), '%s, libro %s, misurata una parte e scritta l\'altra: pagine %s' % (L, 'già misurato intero' if gia else 'nuovo', l))
        ok(not pg.errori, '%s, nessun errore di pagina (%s)' % (L, pg.errori[:2])); pg.context.close()
    b.close()
srv.shutdown()
print('\nTUTTO OK' if not err else '\nFALLITI: %d' % len(err)); raise SystemExit(1 if err else 0)
