"""23/12/2026 (regola «dall'errore al sistema», voce 43): l'app dice «salvato» solo se la scrittura è riuscita davvero.
Build vera in Chromium. Simulata la memoria del dispositivo piena: `localStorage.setItem` (gruppo A) o la scrittura in IndexedDB (gruppi B e C) rifiutano.
- A ciò che sta in localStorage: profilo di studio e lista delle fonti escluse. Prima dicevano «aggiornato» e «✓ Lista salvata», senza nessun avviso.
Uso: python3 test/salvato_vero.py"""
from playwright.sync_api import sync_playwright
from comune import attesa, servi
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
    b.close()
print('TUTTO OK' if not err else '%d ERRORI' % len(err)); raise SystemExit(1 if err else 0)
