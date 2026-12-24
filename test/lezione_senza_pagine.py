"""24/12/2026: una lezione già scritta si apre anche se Drive non dà le pagine del libro (lento, muto o senza rete). Prima: «Leggo le pagine…» per 60 s, poi errore,
con il testo della lezione già sul dispositivo. Preparazione di lezione_figure_lente.py (build vera dell'artefatto a 360 px; Drive, voce e AI simulati).
- N si apre in circa 2 s, dice che le citazioni non sono controllate, le linguette non diventano «?»;
- O senza pagine Claude non scrive niente di nuovo: livello non scritto e «Chiedi a Wind» danno l'errore, nessuna chiamata parte;
- P Drive torna: «Prova di nuovo» controlla le citazioni e la risposta scritta a metà resta; le figure con «Mostra»;
- Q voce accesa: le pagine che arrivano non toccano il testo mentre legge, entrano a fine lettura.
- U le pagine arrivano a lezione chiusa o su un altro concetto: niente di fuori posto, e «non controllate» non resta mai salvato.
Uso: python3 test/lezione_senza_pagine.py"""
import os
_q = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lezione_figure_lente.py'); _s = open(_q, encoding='utf8').read()
exec(compile(_s[_s.index('import os, re'):_s.index('with sync_playwright() as pw:')], _q, 'exec'))
assert "async (t, o) => { const p = t.map" in CLAUDE; CLAUDE = CLAUDE.replace("async (t, o) => { const p = t.map", "async (t, o) => { window.__sm = (window.__sm || 0) + 1; const p = t.map", 1)
ST = "() => ({ f: document.querySelector('.lz-fonti').textContent, dub: document.querySelectorAll('.lz-testo .dubbia').length, lin: document.querySelectorAll('.lz-testo button.linguetta').length, sm: window.__sm || 0 })"
NC = 'Citazioni non controllate'
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for nome, L in (('IT, anatomia', IT), ('EN, economia', EN)):
        for modo in ('muto', 'mai', 'rifiuta') if L is IT else ('muto',):
            ctx, pg, x = prova(L, modo, salvato=False, scritta=True); s = pg.evaluate(ST)
            ok(x[0] is not None and x[0] < 4000 and NC in s['f'] and s['dub'] == 0 and s['lin'] == 2 and s['sm'] == 0 and not pg.perr, 'N %s, %s: aperta dopo %s ms, citazioni non controllate %s %s' % (nome, modo, x[0], s, pg.perr[:1]))
            if modo == 'muto':
                pg.get_by_role('button', name='Semplice', exact=True).click(); pg.wait_for_function("() => document.querySelector('.lz-testo').textContent.includes('Drive non ha risposto in tempo')", timeout=30000)
                ok(pg.evaluate(ST)['sm'] == 0, 'O %s: livello non scritto senza pagine: errore con la causa, a Claude non parte niente' % nome)
                c = pg.locator('.lz-bar textarea, .lz-bar input').first; c.fill('Perché?'); c.press('Enter'); pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 1500")); ok(pg.evaluate(ST)['sm'] == 0, 'O %s: «Chiedi a Wind» senza pagine non parte' % nome)
                pg.get_by_role('button', name='Medio', exact=True).click()
            ctx.close()
    ctx, pg, x = prova(IT, 'muto', salvato=False, scritta=True); r = pg.locator('.lz-fonti button', has_text='Prova di nuovo'); r.wait_for(timeout=30000)
    pg.evaluate("() => { const t = document.createElement('textarea'); t.id = 'mio'; t.value = 'a metà'; document.querySelector('.lz-dom').append(t); __poi = true; }"); pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 1100")); r.click()
    pg.wait_for_function("() => document.querySelector('.lz-fonti').textContent.includes('Citazioni trovate: 2 su 2')", timeout=20000); m = pg.get_by_role('button', name='Mostra le figure', exact=True); m.wait_for(timeout=15000); m.click(); pg.wait_for_selector('.lz-testo .lz-fig img', timeout=8000)
    ok(pg.evaluate("() => document.getElementById('mio')?.value") == 'a metà' and not pg.perr, 'P Drive torna: citazioni controllate, la risposta a metà resta, figure con «Mostra» %s' % pg.perr[:1]); ctx.close()
    ctx, pg, x = prova(IT, 'ok', 5000, salvato=False, scritta=True, voce=True); pg.wait_for_function("() => __s.sb > 0"); pg.evaluate("() => __accendi()"); pg.wait_for_function("() => __tts.active()")
    prima = pg.evaluate(ST)['f']; pg.evaluate("() => { window.__mosso = 0; new MutationObserver(l => { if (LezioneVoce.parla) __mosso += l.filter(m => m.addedNodes.length).length; }).observe(document.querySelector('.lz-testo'), { childList: true }); }")
    pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => __t0 + 9000")); durante = pg.evaluate(ST)['f']; pg.evaluate("() => { while (__passo()); }")
    pg.wait_for_function("() => document.querySelector('.lz-fonti').textContent.includes('Citazioni trovate: 2 su 2') && document.querySelector('.lz-testo .lz-fig img')", timeout=10000)
    ok(NC in prima and NC in durante and pg.evaluate("() => __mosso") == 0 and not pg.perr, 'Q voce accesa: testo fermo mentre legge, a fine lettura citazioni e figura %s' % pg.perr[:1]); ctx.close()
    # U le pagine arrivano a lezione chiusa, o dopo «Avanti»; «non controllate» non finisce mai nella lezione salvata
    SALVATA = "() => { const z = JSON.stringify(Lezione.tutte()); return z.includes('non controllate') || z.includes('mancano le pagine'); }"
    ctx, pg, x = prova(IT, 'tardi', salvato=False, scritta=True); prima = pg.evaluate("() => JSON.stringify(Lezione.tutte().map(z => z.schermate))")
    pg.evaluate("() => { document.querySelector('dialog.visore[open]').dispatchEvent(new Event('cancel', { cancelable: true })); }"); pg.wait_for_function("() => !document.querySelector('.lz')", timeout=8000); pg.evaluate("() => __via()"); pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 2500"))
    ok(pg.locator('.lz, .avviso').count() == 0 and pg.evaluate("() => JSON.stringify(Lezione.tutte().map(z => z.schermate))") == prima and not pg.perr, 'U pagine arrivate a lezione chiusa: niente a schermo, lezione salvata identica %s' % pg.perr[:1])
    pg.evaluate("() => { Lezione.apri('ft', [2], { titolo: 'Prova' }); }"); pg.wait_for_function("() => (document.querySelector('.lz-fonti')?.textContent || '').includes('Citazioni trovate: 2 su 2')", timeout=15000); ok(not pg.evaluate(SALVATA), 'U riaperta: citazioni controllate, «non controllate» non è salvato'); ctx.close()
    ctx, pg, x = prova(IT, 'tardi', salvato=False, scritta=True); pg.get_by_role('button', name='Avanti', exact=True).click(); pg.wait_for_function("() => document.querySelector('.lz-pos').textContent.startsWith('Concetto 2')"); c0 = pg.evaluate(ST)['f']; pg.evaluate("() => __via()")
    pg.wait_for_function("() => document.querySelector('.lz-fonti').textContent.includes('Citazioni trovate: 2 su 2')", timeout=15000); y = pg.evaluate("() => [document.querySelector('.lz-pos').textContent.slice(0, 10), document.querySelectorAll('.lz-testo > p').length]")
    pg.get_by_role('button', name='Indietro', exact=True).click(); pg.wait_for_function("() => document.querySelector('.lz-pos').textContent.startsWith('Concetto 1')"); f1 = pg.evaluate(ST)['f']
    ok(NC in c0 and y == ['Concetto 2', 2] and 'Citazioni trovate: 2 su 2' in f1 and not pg.evaluate(SALVATA) and not pg.perr, 'U pagine arrivate dopo «Avanti»: controllati il concetto a schermo e quello prima, niente di salvato %s' % pg.perr[:1]); ctx.close()
    b.close()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(bool(err))
