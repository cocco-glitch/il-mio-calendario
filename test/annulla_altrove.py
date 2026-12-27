"""25/12/2026 (rilievo di D, «copia vecchia riscritta»): «Annulla», «Ripianifica» e il de-load rimettevano la copia del piano presa prima. Se intanto il piano è cambiato o
è stato eliminato su un altro dispositivo, ora resta com'è e l'app lo dice. Due piani inventati (IT, EN), 360 px, rete chiusa. Finti: l'anticipo e la fatica dopo un quiz.
- A1 «Ripianifica»: il cambio arriva con l'anteprima aperta (si rifà il conto) o prima di «Annulla»;
- A2 «Ricalcola»: il cambio arriva prima di «Annulla»; piano eliminato con l'anteprima aperta: il foglio si chiude e lo dice (prima ripeteva «ho rifatto il conto» senza uscita);
- A3 «Annulla» di una risposta del quiz: anticipo e de-load; il de-load che finisce il conto dopo il cambio non si salva;
- A4 «Annulla» di «Elimina argomento»: torna l'argomento, non il corso intero;
- A5 senza cambi da altrove tutti gli «Annulla» rimettono il piano com'era. Uso: python3 test/annulla_altrove.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, ricalcolo_pronto
from comune_ricalcola import CREA, APRI

srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, dato=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (dato,)))
    if not c: err.append(m)
ALTROVE = """f => { const id = f[0]; const r = JSON.parse(JSON.stringify(Stato.rec.get('pk-' + id))); r.updatedAt = Date.now() + 5; if (f[1] === 'via') { delete r.contenuto; r.deleted = true; } else { r.contenuto.titolo = 'Fatto altrove'; r.contenuto.rev = (r.contenuto.rev || 0) + 3; r.contenuto.aggiornato = new Date(r.updatedAt).toISOString(); } Stato.unisci([r], 'unisci', true); }"""
ORA = "id => { const p = Stato.prendi('pk-' + id)?.contenuto; return p ? p.titolo : 'eliminato'; }"
NUDO = "id => { const p = Stato.prendi('pk-' + id)?.contenuto; return p && JSON.stringify(StatQC.canon({ ...p, aggiornato: 0, ric: 0 })); }"
# due giorni di studio passati e non fatti, e un buffer vuoto avanti: «Ripianifica» lo usa
RITARDO = """async id => { const r = JSON.parse(JSON.stringify(Stato.rec.get('pk-' + id))), p = r.contenuto; p.giorni.slice(0, 1).forEach(g => { g.data = ymd(piuGiorni(new Date(), -2)); });
  if (!p.giorni.some(g => g.voci.some(v => v.isBuffer))) p.giorni[4].voci.push({ k: 'BUF~1', t: 'Buffer', min: 400, isBuffer: true, speciale: true }); else p.giorni.forEach(g => g.voci.forEach(v => { if (v.isBuffer) v.min = 400; })); await Stato.salva(r, true);
  return Ripianifica.proponi('presto', ymd(new Date()), Studio.pkPiani().find(x => x.id === id)).filter(x => x.buffer).length; }"""
ANTICIPO = "() => { Pianificatore.hookIpercorrezione = p => ({ piano: { ...JSON.parse(JSON.stringify(p)), titolo: 'Anticipato' }, da: '2026-12-27', a: '2026-12-26' }); window.annulla = PianiAI.dopoQuiz('x', 'lucky_guess'); }"
FATICA = "() => { Pianificatore.monitoraAffaticamento = () => ({ trigger: true, condA: false }); window.annulla = PianiAI.controllaFatica(); }"
DELOAD = "id => !!Stato.prendi('pk-' + id)?.contenuto?.deload"
# 26/12: il piano nasce con le ore che restano oggi. Fra le 19:47 e le 20:24 nel primo giorno ci sta una voce sola, «Ripianifica» sposta quella e A1 (almeno due) era rosso senza un difetto dell'app.
# Qui sono sempre le 9 di oggi: si sposta solo Date, i timer restano veri (vedi gsi_pronto in comune.py)
MATTINA = """(() => { const V = Date, a = new V(), d = new V(a.getFullYear(), a.getMonth(), a.getDate(), 9).getTime() - a.getTime();
  window.Date = class Date extends V { constructor(...x) { if (x.length) super(...x); else super(V.now() + d); } static now() { return V.now() + d; } }; })()"""
CASI = (('cambiato', 'Fatto altrove', 'Il piano è cambiato intanto: resta com’è.'), ('via', 'eliminato', 'Questo piano non c’è più: è stato eliminato da un altro dispositivo.'))

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for cod, nome in (('BIO', 'Biologia'), ('ECO', 'Economics')):
        print(nome); pid = 'ai-' + cod.lower()
        def piano():
            x = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome', reduced_motion='reduce'); chiudi_rete(x, forza=True); x.add_init_script(MATTINA); pg = x.new_page(); pg.on('pageerror', lambda e: err.append('pageerror ' + str(e)))
            pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar'); pg.evaluate("c => Stato.salva({ id: 'mat-' + c[0], type: 'materia', updatedAt: 0, codice: c[0], nome: c[1] }, true)", [cod, nome]); pg.evaluate(CREA, [cod, nome, 5, 24, {}, pid])
            pg.evaluate("() => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); Object.defineProperty(Drive, 'primaFatta', { get: () => true, configurable: true }); }"); return pg
        avviso = lambda pg: ' '.join(pg.locator('#avvisi').all_inner_texts())
        altrove = lambda pg, come: pg.evaluate(ALTROVE, [pid, come])
        tasto = lambda pg, t: pg.locator('.foglio-testa button', has_text=t).last.click()
        annulla = lambda pg: pg.locator('.avviso-azione', has_text='Annulla').last.click()
        def ripianifica(pg):
            n = pg.evaluate(RITARDO, pid); pg.evaluate("id => apriRipianifica(Studio.pkPiani().find(x => x.id === id))", pid); pg.locator('.segmenti button', has_text='Prima possibile').first.click(); return n
        def ricalcola(pg): pg.evaluate(APRI, pid); ricalcolo_pronto(pg)
        def conferma(pg): tasto(pg, 'Conferma'); pg.locator('.avviso-azione', has_text='Annulla').last.wait_for()
        def vedi(pg, etichetta, atteso, frase):
            r = pg.evaluate(ORA, pid); ok(r == atteso and frase in avviso(pg), etichetta, [r, avviso(pg)]); pg.context.close()
        for come, atteso, frase in CASI:
            # A1
            pg = piano(); n = ripianifica(pg); altrove(pg, come); tasto(pg, 'Conferma'); ok(n > 0, 'A1 il ritardo usa un buffer', n); vedi(pg, 'A1 Ripianifica, piano %s con l’anteprima aperta' % come, atteso, frase if come == 'via' else 'Un piano è cambiato intanto: ho rifatto il conto.')
            pg = piano(); ripianifica(pg); tasto(pg, 'Conferma'); altrove(pg, come); annulla(pg); vedi(pg, 'A1 «Annulla» di Ripianifica, piano %s prima' % come, atteso, frase)
            # A2
            pg = piano(); ricalcola(pg); conferma(pg); altrove(pg, come); annulla(pg); pg.wait_for_function("() => /resta com|non c’è più|rimess/i.test(document.getElementById('avvisi').textContent)"); vedi(pg, 'A2 «Annulla» di Ricalcola, piano %s prima' % come, atteso, frase)
            # A3
            pg = piano(); pg.evaluate(ANTICIPO); altrove(pg, come); pg.evaluate('() => window.annulla()'); vedi(pg, 'A3 «Annulla» dell’anticipo, piano %s prima' % come, atteso, frase)
            pg = piano(); pg.evaluate(FATICA); pg.wait_for_function(DELOAD, arg=pid, timeout=30000); altrove(pg, come); pg.evaluate('() => window.annulla()'); vedi(pg, 'A3 «Annulla» del de-load, piano %s prima' % come, atteso, frase)
            pg = piano(); pg.evaluate("() => { window.finito = 0; Pianificatore.creaPiano = (f => async (...a) => { const x = await f(...a); window.pronto = 1; await new Promise(r => { window.vai = r; }); setTimeout(() => { window.finito = 1; }, 300); return x; })(Pianificatore.creaPiano); }"); pg.evaluate(FATICA)
            pg.wait_for_function('() => window.pronto', timeout=30000); altrove(pg, come); pg.evaluate('() => window.vai()'); pg.wait_for_function('() => window.finito'); r = pg.evaluate(ORA, pid); ok(r == atteso and not pg.evaluate(DELOAD, pid), 'A3 de-load, piano %s mentre fa il conto: non si salva' % come, r); pg.context.close()
        pg = piano(); ricalcola(pg); altrove(pg, 'via'); tasto(pg, 'Conferma'); pg.wait_for_function("() => /non c’è più|rifatto/.test(document.getElementById('avvisi').textContent)"); ok(pg.locator('.foglio').count() == 0, 'A2 piano eliminato con l’anteprima aperta: il foglio si chiude'); vedi(pg, 'A2 e lo dice', 'eliminato', CASI[1][2])
        # A1, voci spostate (rilievo di D): dopo «Conferma» una voce la sposto altrove, poi «Annulla»: quella resta dov'è, le altre tornano, un avviso solo
        SP = "() => Object.fromEntries(Stato.tutti('spostamento').map(r => [r.id, r.data]))"
        pg = piano(); ripianifica(pg); tasto(pg, 'Conferma'); s = pg.evaluate(SP); una = sorted(s)[0]; pg.evaluate("id => { const r = { ...JSON.parse(JSON.stringify(Stato.rec.get(id))), data: '2027-01-05', updatedAt: Date.now() + 5 }; Stato.unisci([r], 'unisci', true); }", una); annulla(pg); r = pg.evaluate(SP); t = avviso(pg)
        ok(len(s) > 1 and r == {una: '2027-01-05'}, 'A1 «Annulla» di Ripianifica: la voce spostata altrove resta dov’è, le altre tornano', [s, r]); ok('Spostamenti annullati.' in t and 'resta com’è' not in t, 'A1 un avviso solo', t); pg.context.close()
        pg = piano(); ripianifica(pg); tasto(pg, 'Conferma'); s = pg.evaluate(SP); altrove(pg, 'cambiato'); annulla(pg); t = avviso(pg); ok(pg.evaluate(SP) == s and 'resta com’è' in t and 'Spostamenti annullati.' not in t, 'A1 piano cambiato altrove: resta tutto com’è e gli avvisi non si contraddicono', t); pg.context.close()
        # A2, due piani (rilievo di D): uno cambiato o eliminato altrove; l'altro torna, e un avviso solo dice quale resta
        for come, atteso, _ in CASI:
            pg = piano(); pg.evaluate("c => Stato.salva({ id: 'mat-' + c[0], type: 'materia', updatedAt: 0, codice: c[0], nome: c[1] }, true)", ['CHI', 'Chimica']); pg.evaluate(CREA, ['CHI', 'Chimica', 4, 26, {}, 'ai-chi']); p0 = pg.evaluate(NUDO, 'ai-chi'); ricalcola(pg); conferma(pg); m = pg.evaluate(NUDO, 'ai-chi'); altrove(pg, come); annulla(pg)
            pg.wait_for_function("() => /Rimessi com|resta com|non c’è più/.test(document.getElementById('avvisi').textContent)"); t = avviso(pg); ok(m != p0 == pg.evaluate(NUDO, 'ai-chi') and pg.evaluate(ORA, pid) == atteso, 'A2 due piani, uno %s altrove: torna solo l’altro' % come, pg.evaluate(ORA, pid))
            ok('Rimessi com’erano: Chimica. Cambiati o eliminati intanto, non toccati: %s.' % nome in t and 'resta com’è' not in t and 'non c’è più' not in t, 'A2 due piani: un avviso solo, con i nomi', t); pg.context.close()
        # A5
        pg = piano(); ripianifica(pg); p0 = pg.evaluate(NUDO, pid); tasto(pg, 'Conferma'); m = pg.evaluate(NUDO, pid); annulla(pg); ok(m != p0 == pg.evaluate(NUDO, pid), 'A5 Ripianifica e «Annulla»: com’era'); pg.context.close()
        pg = piano(); p0 = pg.evaluate(NUDO, pid); ricalcola(pg); conferma(pg); m = pg.evaluate(NUDO, pid); annulla(pg); pg.wait_for_function("() => /rimess/i.test(document.getElementById('avvisi').textContent)"); ok(m != p0 == pg.evaluate(NUDO, pid), 'A5 Ricalcola e «Annulla»: com’era'); pg.context.close()
        pg = piano(); p0 = pg.evaluate(NUDO, pid); pg.evaluate(ANTICIPO); pg.evaluate("() => { window.primo = window.annulla; }"); pg.evaluate(FATICA); pg.wait_for_function(DELOAD, arg=pid, timeout=30000); pg.evaluate('() => { window.annulla(); window.primo(); }'); ok(p0 == pg.evaluate(NUDO, pid), 'A5 anticipo e de-load, disfatti a ritroso: com’era'); pg.context.close()
        # A4
        for come in ('niente', 'altro argomento', 'via'):
            pg = piano(); pg.evaluate("""c => { const s = (k, t) => ({ k, n: k.slice(-3), titolo: t, posizione: '', microstep: [] }); Stato.salva({ id: 'pk-corso-p', type: 'pacchetto', updatedAt: 0, contenuto: { formato: 'pacchetto-studio', tipo: 'step', id: 'corso-p', step: 1000, titolo: c, aggiornato: ymd(new Date()), proprio: true, risorse: { libri: {}, quiz: {} }, materie: [{ m: 'QQ', nome: c, libro: '', sottostep: [s('QQ1.1', 'Uno'), s('QQ1.2', 'Due')] }] } }); const p = Studio.pkStep().find(x => x.id === 'corso-p'), m = p.materie[0]; editorSottostep(p, m, m.sottostep[0]); }""", nome)
            pg.locator('.foglio button', has_text='Elimina').click(); pg.locator('dialog[open]').last.locator('button', has_text='Elimina').click(); pg.locator('.foglio').wait_for(state='detached')
            if come != 'niente': pg.evaluate("f => { const r = JSON.parse(JSON.stringify(Stato.rec.get('pk-corso-p'))); r.updatedAt = Date.now() + 5; if (f === 'via') { delete r.contenuto; r.deleted = true; } else r.contenuto.materie[0].sottostep.push({ k: 'QQ1.3', n: '1.3', titolo: 'Altrove', posizione: '', microstep: [] }); Stato.unisci([r], 'unisci', true); }", come)
            annulla(pg); r = pg.evaluate("() => (Stato.prendi('pk-corso-p')?.contenuto.materie[0].sottostep || []).map(s => s.titolo)"); ok(r == {'niente': ['Uno', 'Due'], 'altro argomento': ['Uno', 'Due', 'Altrove'], 'via': []}[come], 'A4 «Annulla» di «Elimina argomento», intanto altrove: ' + come, r); pg.context.close()
    b.close()
srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
