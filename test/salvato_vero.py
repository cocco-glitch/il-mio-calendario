"""23/12/2026 (regola «dall'errore al sistema», voce 43): l'app dice «salvato» solo se la scrittura è riuscita davvero.
Build vera in Chromium. Simulata la memoria del dispositivo piena: `localStorage.setItem` (gruppo A) o la scrittura in IndexedDB (gruppi B e C) rifiutano.
- A ciò che sta in localStorage: profilo di studio e lista delle fonti escluse. Prima dicevano «aggiornato» e «✓ Lista salvata», senza nessun avviso.
- S la funzione comune `seSalvato`: normale, disco pieno, disco muto (mai una risposta), testo cambiato da altri; e i ms che aggiunge.
- B i messaggi che restano nella schermata: appunto, Wind, Biblioteca (pagina e foglio), con «Annulla» che resta. C l'avviso del quiz scritto a mano.
  Le schermate che chiedono un giro intero hanno la stessa prova nel loro test: quizsessione, componiquiz, finequiz, importaparti, v063_centro, pdf_wind.
Uso: python3 test/salvato_vero.py"""
from playwright.sync_api import sync_playwright
from comune import ai_libri, attesa, disco, servi
srv, URL = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
LS = "si => { window.__set = window.__set || Storage.prototype.setItem; Storage.prototype.setItem = si ? function () { throw new DOMException('piena', 'QuotaExceededError'); } : window.__set; }"
AVVISI = "() => [...document.querySelectorAll('.avviso')].map(e => e.innerText.replace(/\\n/g, ' ')).join(' | ')"

with sync_playwright() as p:
    b = p.chromium.launch()
    def apri(quando=None):
        pg = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block').new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)))
        if quando: pg.clock.install(time=quando)
        pg.goto(URL + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())"); return pg

    # ---------- A: localStorage ----------
    pg = apri('2026-11-12T08:30:00+01:00'); pg.evaluate("() => { for (const d of ['07', '08', '09', '10', '11', '12']) Stato.salva({ id: 'g-2026-11-' + d, type: 'giorno', updatedAt: 0, data: '2026-11-' + d, sonno: 5 }, true); PianiAI.salvaProfilo({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 }); return caricaChunk('rituali.js', () => typeof Rituali !== 'undefined').then(() => { void Rituali.apriMattino(); }); }")
    for piena in (True, False):
        if not piena: pg.evaluate('() => { document.querySelectorAll(".avviso").forEach(x => x.remove()); void Rituali.apriMattino(); }')
        pg.locator('.foglio button', has_text='Fatto').last.click(); pg.locator('.dialogo-titolo', has_text='Aggiorno il profilo').wait_for(); pg.evaluate(LS, piena); pg.locator('button', has_text='Aggiorna').last.click()
        a = attesa(pg.locator('.avviso', has_text='rofilo').wait_for, timeout=3000); t = pg.evaluate(AVVISI); s = pg.evaluate("PianiAI.profiloSalvato().oreSonnoMedie")
        ok(a and (('non salvato' in t and 'aggiornato' not in t and s == '7-9') if piena else ('Profilo del piano aggiornato.' in t and s == '<6')), 'A profilo dal sonno, memoria %s: «%s»' % ('piena' if piena else 'libera', t))
    pg.context.close()
    pg = apri(); pg.evaluate("() => { void PianiAI.chiediProfilo(true); }"); pg.locator('.prof-azioni button', has_text='Salta').wait_for(); pg.evaluate(LS, True); pg.locator('.prof-azioni button', has_text='Salta').click()
    ok(attesa(pg.locator('.avviso', has_text='Profilo non salvato').wait_for, timeout=3000), 'A questionario del profilo, memoria piena: lo dice (%s)' % pg.evaluate(AVVISI)); pg.context.close()
    pg = apri(); pg.evaluate('() => conStrumentiQuiz(() => CentroUI.apri())'); pg.wait_for_selector('.centro-zona'); pg.evaluate("() => { document.querySelector('.centro-impostazioni').open = true; for (let e = document.querySelector('.centro-impostazioni'); e; e = e.parentElement) if (e.tagName === 'DETAILS') e.open = true; }")
    box, stato = pg.locator('.centro-impostazioni textarea'), pg.locator('.centro-impostazioni [role=status]')
    for piena in (True, False):
        pg.evaluate(LS, piena); box.fill('Editore Uno\nEditore Due'); pg.locator('.centro-impostazioni button', has_text='Salva lista').click(); t = stato.inner_text()
        ok(('non salvata' in t and box.input_value() == 'Editore Uno\nEditore Due') if piena else ('✓ Lista salvata (2)' in t and pg.evaluate('StrumentiQuiz.esclusi()') == ['Editore Uno', 'Editore Due']), 'A fonti escluse, memoria %s: «%s»%s' % ('piena' if piena else 'libera', t, ', e ciò che hai scritto resta' if piena else ''))
    ok(not pg.errs, 'A nessun errore di pagina %s' % pg.errs[:2]); pg.context.close()

    # ---------- S: la funzione comune ----------
    pg = apri(); X = "Stato.salva({ id: 'e1', type: 'evento', updatedAt: 0, titolo: 'Prova', inizio: '2027-01-02T10:00', fine: '2027-01-02T11:00' })"
    SCRIVI = "() => { document.querySelector('#zz')?.remove(); const e = document.createElement('p'); e.id = 'zz'; document.body.append(e); window.__t = []; const t0 = performance.now(); new MutationObserver(() => __t.push([e.textContent, Math.round(performance.now() - t0)])).observe(e, { childList: true }); void " + X + "; seSalvato(e, 'Fatto.'); }"
    ms = []
    for _ in range(20): pg.evaluate(SCRIVI); pg.wait_for_function("() => __t.length > 1"); ms.append(pg.evaluate("__t"))
    v = sorted(x[1][1] for x in ms); ok(all([y[0] for y in x] == ['…', 'Fatto.'] for x in ms) and v[10] <= 100, 'S disco libero: un messaggio appena nato dice «…» (mai vuoto), poi «Fatto.» in %d ms (mediana di 20, massimo %d)' % (v[10], v[-1]))
    disco(pg, 'pieno'); pg.evaluate(SCRIVI); a = attesa(pg.wait_for_function, "() => document.querySelector('#zz').textContent === 'Non ancora salvato'", timeout=3000); disco(pg)
    ok(a and attesa(pg.wait_for_function, "() => document.querySelector('#zz').textContent === 'Fatto.'", timeout=15000), 'S disco pieno: «Non ancora salvato», poi si corregge da sé (%s)' % pg.evaluate('__t'))
    disco(pg, 'muto'); pg.evaluate(SCRIVI); a = attesa(pg.wait_for_function, "() => document.querySelector('#zz').textContent === 'Non ancora salvato'", timeout=7000); t = pg.evaluate('__t'); disco(pg)
    ok(a and t[0][0] == '…' and t[0][1] < 1000 and 3500 < t[-1][1] < 6000 and attesa(pg.wait_for_function, "() => document.querySelector('#zz').textContent === 'Fatto.'", timeout=5000), 'S disco muto: «…» subito, dopo %s ms lo dice, e si corregge quando risponde' % (t and t[-1][1]))
    disco(pg, 'pieno'); pg.evaluate(SCRIVI); attesa(pg.wait_for_function, "() => __t.length > 1"); pg.evaluate("() => { document.querySelector('#zz').textContent = 'Altro'; }"); disco(pg); attesa(pg.wait_for_function, "() => !Stato.nonSalvati", timeout=15000); pg.evaluate("() => new Promise(r => setTimeout(r, 1300))")
    ok(pg.inner_text('#zz') == 'Altro', 'S se intanto un altro messaggio prende il posto, non lo copre (%s)' % pg.inner_text('#zz')); ok(not pg.errs, 'S nessun errore di pagina %s' % pg.errs[:2]); pg.context.close()

    # ---------- B: ciò che resta scritto nella schermata ----------
    def prova(nome, pg, dove, fai, bene, prima=None):
        """Disco pieno: mai `bene`, sempre «Non ancora salvato». Disco di nuovo libero: si corregge da sé."""
        disco(pg, 'pieno'); fai(); x = pg.locator(dove).last; a = attesa(x.filter(has_text='Non ancora salvato').wait_for, timeout=4000); t = x.inner_text() if x.count() else '(manca)'; disco(pg)
        z = attesa(pg.locator(dove).filter(has_text=bene).first.wait_for, timeout=15000)
        ok(a and bene not in t and z and not pg.errs, 'B %s: a disco pieno «%s», poi «%s» (%s, %s)' % (nome, t.replace('\n', ' ')[:70], bene, z, pg.errs[:2]))
    pg = apri(); pg.evaluate("() => Stato.salva({ id: 'ap-1', type: 'appunto', updatedAt: 0, creato: '2026-01-01', titolo: 'Prova', testo: '## Uno\\nIl primo paragrafo.\\n\\n## Due\\nIl secondo.' }).then(() => apriCornell(Stato.prendi('ap-1'), true))"); pg.locator('.cornell-azioni button', has_text='Scopri').first.click()
    prova('«Copri e ricorda»', pg, '.cornell-azioni >> nth=0', lambda: pg.locator('.carte-voti button', has_text='Bene').first.click(), 'registrato'); pg.context.close()
    pg = apri(); pg.evaluate("() => caricaChunk('mascotte.js', () => typeof Mascotte !== 'undefined').then(() => { Mascotte.apri(); })"); campo = pg.get_by_label('Messaggio per la mascotte'); campo.fill('Dentista domani alle 15')
    prova('Wind, evento', pg, '.masc-msg.lei', lambda: campo.press('Enter'), 'Fatto: '); ok(pg.locator('.masc-msg.lei').last.get_by_role('button', name='Annulla').count() == 1, 'B Wind, evento: «Annulla» resta anche dopo la correzione')
    prova('Wind, «Annulla»', pg, '.masc-msg.lei', lambda: pg.locator('.masc-msg.lei').last.get_by_role('button', name='Annulla').click(), 'Annullato: '); pg.context.close()
    LIBRI = "async () => { for (const [i, n] of [['a', 'Cell biology'], ['b', 'Storia romana']]) await Stato.salva({ id: 'lib-' + i, type: 'libro', updatedAt: 0, nome: n, materia: i === 'a' ? 'Biologia' : 'Storia', pdf: [{ id: 'drv-' + i, nome: n + '.pdf', pagine: 100 }], fonte: 'auto', mappa: null, indice: [{ capitolo: 'Uno', pagina: 1 }, { capitolo: 'Due', pagina: 20 }] }); }"
    pg = apri(); pg.evaluate(LIBRI); pg.evaluate("vai('biblioteca')"); pg.locator('.bc-cart').first.wait_for(); ai_libri(pg, 'Cell biology'); pg.get_by_role('button', name='Seleziona', exact=True).click(); pg.get_by_label('Seleziona il libro Cell biology').check()
    prova('Biblioteca, cestino', pg, '.bib-msg', lambda: pg.get_by_role('button', name='Metti nel cestino 1 libro').click(), 'nel cestino'); ok(pg.locator('.bib-msg').get_by_role('button', name='Annulla').count() == 1, 'B Biblioteca: «Annulla» resta')
    prova('Biblioteca, «Annulla»', pg, '.bib-msg', lambda: pg.locator('.bib-msg').get_by_role('button', name='Annulla').click(), 'Ripristinati'); ok(pg.evaluate("Stato.prendi('lib-a').pdf.length") == 1, 'B Biblioteca: il PDF è tornato')
    pg.evaluate("() => { BibliotecaUI.apri(); }"); pg.locator('.lista-file input[type=checkbox]').last.check()
    prova('foglio Biblioteca, cestino', pg, '.foglio', lambda: pg.locator('.foglio button', has_text='Nel cestino').click(), 'nel cestino; gli altri'); prova('foglio Biblioteca, «Annulla»', pg, '.foglio', lambda: pg.locator('.foglio button', has_text='Annulla').click(), 'Ripristinati'); pg.context.close()

    # ---------- C: quiz scritto a mano ----------
    pg = apri(); pg.evaluate("() => { void conCrea(() => CreaQuiz.leggero({ titolo: 'Prova' })); }"); pg.get_by_label('Domande in JSON o testo').fill('Il neurone è la cellula che trasmette i segnali nervosi. La sinapsi è la giunzione tra due neuroni.'); pg.get_by_placeholder("Nome della materia o dell'esame").fill('Neuroscienze')
    pg.locator('.cql-leggi').click(); pg.locator('.cql-salva', has_text='domand').wait_for(); disco(pg, 'pieno'); pg.locator('.cql-salva').click(); a = attesa(pg.locator('.avviso', has_text='Non ancora salvato').wait_for, timeout=5000); t = pg.evaluate(AVVISI); disco(pg)
    ok(a and 'Salvato: ' not in t and attesa(pg.locator('.avviso', has_text='Salvato: ').wait_for, timeout=15000) and not pg.errs, 'C quiz scritto a mano: a disco pieno «%s», poi «Salvato: …» (%s)' % (t[:90], pg.errs[:2])); pg.context.close()
    b.close()
print('TUTTO OK' if not err else '%d ERRORI' % len(err)); raise SystemExit(1 if err else 0)
