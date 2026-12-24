"""«Studio unico», scelte dell'utente del 22/12/2026 (D1–D6, via B). Interruttore acceso, 360 px, dati sintetici (semina_studio.js).
- D1 debole solo se il limite superiore dell'intervallo di Wilson al 95% è sotto l'85%, con almeno 8 risposte; la stessa regola nel dettaglio dei tipi;
- D2 Progressi › Memoria: il tempo di studio, timer e lezioni (oggi, 7 e 30 giorni) e il grafico dei 14 giorni, accanto al tempo per strumento;
- D3 riga in alto di Oggi: esame, «N di M step oggi», ritardo; ogni pezzo va a capo intero; senza esame restano gli step;
- D4 Materiali › Carte: il mazzo intero di ogni materia con le sue azioni, senza contare due volte le carte;
- D5 un corso a schede senza piano sta nella vista Piano; D6 col filtro Appunti il «+» scrive subito un appunto e lo dice al lettore di schermo;
- D7 il nome lungo del piano si tronca con «…», il conteggio accanto resta; D8 da spenta Studio e Oggi restano quelli di prima.
- C1 cercando il nome di una materia il mazzo intero non sta sopra «Niente con questo nome»; C2 dal «+» del filtro Appunti (tieni premuto) e dal ⋯ si crea una mappa;
- C3 il piano in pausa dice dove sta «Riprendi»; C4 dentro un mazzo aperto il «+» è «Crea»; C5 step di più piani: lo dice; C6 minuti dei 7 giorni per materia.
Uso: python3 test/studio_decisioni.py (IMC_TEST_DIST = un'altra build)"""
from playwright.sync_api import sync_playwright
import os
from comune import servi, ruolo_url, chiudi_rete
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
FUORI = "() => [...document.querySelectorAll('main *')].filter(e => e.getClientRects().length && e.getBoundingClientRect().right > innerWidth + 1).map(e => e.className + ' ' + e.textContent.slice(0, 24)).slice(0, 4)"
CORSO = """(cod) => Stato.salva({ id: 'pk-corso-x', type: 'pacchetto', updatedAt: 0, contenuto: { tipo: 'step', id: 'corso-x', step: 97, titolo: 'Corso di prova', aggiornato: '', proprio: true, risorse: { libri: {}, quiz: {} },
  materie: [{ m: cod, nome: 'Statistics', libro: '', sottostep: [{ k: cod + '97.1', n: '97.1', titolo: 'Sampling distributions', microstep: [{ n: '97.1.1', titolo: 'x', schede: [{ id: cod + '97.1.1-1', k: 1, n: 1, titolo: 'Mean of a sample', tipo: 'P', problemi: false, pagine: '1-4', quizFile: '' }] }] }] }] } }, true)"""
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
    pg.evaluate(open(os.path.join(QUI, 'semina_studio.js'), encoding='utf-8').read()); testo = lambda s: ' '.join(pg.inner_text(s).split())
    # D8 spenta
    pg.evaluate("() => vai('oggi')"); og = [pg.locator('.og-riepilogo .og-tessera').count(), pg.locator('.og-stato').count(), testo('.og-riepilogo')]
    pg.evaluate("() => vaiStudio('statistiche')"); st = testo('main')
    ok(og[0] == 3 and og[1] == 0 and 'step di oggi' in og[2] and 'Tempo di studio' in st and 'Tempo per strumento' not in st and pg.locator('main .grafico .colonna').count() == 14, 'D8 spenta: tessere di Oggi e «Tempo di studio» in Progressi come prima (%s)' % og)
    pg.evaluate("() => { const i = imp(); i.strutturaNuova = true; Stato.salva(i); }")
    # D1
    pg.evaluate("() => { UI.progVista = 'ora'; vai('progressi'); }"); pg.wait_for_selector('.sn-debole .sn-grande')
    casi = {(3, 10): 1, (6, 10): 1, (8, 10): 0, (13, 20): 1, (14, 20): 0, (5, 8): 0, (0, 7): 0, (20, 20): 0}; visti = {}
    for k, n in casi:
        visti[(k, n)] = pg.evaluate("""([k, n]) => { const g = Stato.prendi('prog-qc-e1'); Stato.salva({ ...g, deboli: [['Sbarramento', k, n]] }, true); disegna(); const c = [...document.querySelectorAll('.sn > .card')].find(x => x.querySelector('h2')?.textContent === 'Economics'), r = /(\\d+) punt/.exec(c.textContent.replace(/\\s+/g, ' ').replace(/(\\d)punt/, '$1 punt'));
          return [+r[1], c.textContent.includes(k + ' giuste su ' + n), [...document.querySelectorAll('.debole-gruppo')].filter(x => /Economics/.test(x.textContent)).map(x => x.querySelectorAll('.debole-tag').length)[0]]; }""", [k, n])
    ok(all(visti[c] == [v, bool(v), v] for c, v in casi.items()), 'D1 debole solo se è certo, con i numeri veri e la stessa regola nel dettaglio (%s)' % visti)
    d = pg.evaluate("""() => { const f = Stato.prendi('prog-qc-f1'), e = Stato.prendi('prog-qc-e1'); Stato.salva({ ...e, deboli: [['Sbarramento', 3, 10], ['Applicativo', 20, 60]] }, true); Stato.salva({ ...f, deboli: [] }, true); disegna(); const t = document.querySelector('.sn-debole').innerText.replace(/\\s+/g, ' '); Stato.salva(f, true); Stato.salva(e, true); return t; }""")
    ok('Domande applicative' in d and '40 su 60' in d, 'D1 il punto più debole è quello più certo: 20 su 60 prima di 3 su 10 (%s)' % d)
    # D2
    pg.evaluate("() => { UI.progVista = 'memoria'; vai('progressi'); }"); pg.wait_for_function("() => document.querySelector('.sn .debole-riga')")
    t = pg.evaluate("() => { const c = [...document.querySelectorAll('.sn > .card')], i = c.findIndex(x => x.querySelector('.grafico')); return i < 0 ? null : [c[i - 1].querySelector('h2').textContent, c[i].innerText.replace(/\\s+/g, ' '), c[i].querySelectorAll('.colonna').length, c[i].querySelectorAll('.pila > div').length, ['', 6, 29].map(n => durata(minutiStudio(piuGiorni(oggi(), -(n || 0)), oggi()))), [...c[i].querySelectorAll('.colonna > span')].map(x => x.textContent).join() === Array.from({ length: 14 }, (_, n) => piuGiorni(oggi(), n - 13).getDate()).join()]; }")
    ok(t and t[5] and t[0].startswith('Tempo per strumento') and all(x in t[1] for x in ('Tempo di studio', 'contati una volta', t[4][0] + ' oggi', t[4][1] + ' ultimi 7 giorni', t[4][2] + ' ultimi 30')) and t[2] == 14 and t[3] == 6, 'D2 tempo di studio: oggi, 7 e 30 giorni e 14 colonne, dopo il tempo per strumento (%s)' % t)
    st = pg.evaluate("() => { const s = [{ id: 'sess-e', data: ymd(oggi()), minuti: 20, m: 'ECO' }, { id: 'sess-n', data: ymd(oggi()), minuti: 5 }, { id: 'sess-v', data: ymd(piuGiorni(oggi(), -7)), minuti: 90, m: 'ECO' }]; s.forEach(x => Stato.salva({ type: 'sessione', updatedAt: 0, ...x }, true)); disegna(); const r = [...document.querySelectorAll('.sn-sette')].map(e => [...e.querySelectorAll('span')].map(x => x.textContent)), a = durata(minutiStudio(piuGiorni(oggi(), -6), oggi(), 'ECO')); s.forEach(x => Stato.elimina(x.id)); return [r, a]; }")
    ok(st == [[['Fisiologia', '5 h 15 min in 7 giorni'], ['Economics', '20 min in 7 giorni'], ['Senza materia', '5 min in 7 giorni']], '20 min'], 'C6 minuti di 7 giorni per materia, dal più studiato (%s)' % st)
    # D3
    RIGA = "() => { vai('oggi'); const e = document.querySelector('.og-stato'); return e && [e.textContent, [...e.children].map(x => x.getClientRects().length)]; }"
    r = pg.evaluate("() => { const v = Studio.vociDelGiorno(oggi()).filter(x => !x.v.speciale); return [v.filter(x => Studio.stepFatto(x.v.k, x.p)).length, v.length, new Set(v.map(x => x.p.id)).size]; }"); a = pg.evaluate(RIGA)
    ok(r[1] > 0 and r[2] == 2 and a == ['Fisiologia, esame tra 20 giorni · %d di %d step oggi, tutti i piani' % tuple(r[:2]), [1, 1]] and not pg.evaluate(FUORI), 'D3 esame e step di oggi, ogni pezzo intero (%s)' % a)
    pg.evaluate("() => { const x = Studio.vociDelGiorno(oggi()).find(y => !y.v.speciale); Studio.segnaStepAMano(x.v.k, x.p, true); const y = Studio.pkPiani().flatMap(p => p.giorni.filter(g => g.data < ymd(oggi())).flatMap(g => g.voci.map(v => [v, p])))[0]; Studio.segnaStepAMano(y[0].k, y[1], false); }"); c = pg.evaluate(RIGA)
    ok(c == ['Fisiologia, esame tra 20 giorni · %d di %d step oggi, tutti i piani · 1 in ritardo' % (r[0] + 1, r[1]), [1, 1, 1]] and not pg.evaluate(FUORI), 'D3 con un ritardo e uno step fatto (%s)' % c)
    pg.evaluate("() => { window.es0 = Stato.prendi('esame-1'); Stato.elimina('esame-1'); window.pk0 = Stato.tutti('pacchetto').filter(r => r.contenuto.vincoliAI); for (const r of pk0) Stato.salva({ ...r, contenuto: { ...r.contenuto, vincoliAI: { ...r.contenuto.vincoliAI, dataTarget: ymd(piuGiorni(oggi(), -1)) } } }); }"); e = pg.evaluate(RIGA); pg.evaluate("() => { Stato.salva({ ...es0, deleted: false }); pk0.forEach(r => Stato.salva(r)); }")
    n = pg.evaluate("() => { Stato.elimina('esame-1'); for (const r of pk0) { const v = { ...r.contenuto.vincoliAI }; delete v.dataTarget; Stato.salva({ ...r, contenuto: { ...r.contenuto, vincoliAI: v } }); } return esamiNoti().filter(e => e.data >= ymd(oggi())).length; }"); z = pg.evaluate(RIGA); pg.evaluate("() => { Stato.salva({ ...es0, deleted: false }); pk0.forEach(r => Stato.salva(r)); }")
    ok(n == 0 and z and z[0] == '%d di %d step oggi, tutti i piani · 1 in ritardo' % (r[0] + 1, r[1]), 'D3 senza nessun esame da dare restano gli step e il ritardo (%s)' % z)
    ok(e and e[0] == '%d di %d step oggi, tutti i piani' % (r[0] + 1, r[1]), 'D3 con gli esami di ieri restano gli step di oggi, e il lavoro rimasto non è più in ritardo (N23) (%s)' % e)
    u = pg.evaluate("() => { const r = Stato.prendi('pk-ai-eco'); Stato.elimina(r.id); vai('oggi'); const t = document.querySelector('.og-stato').textContent; Stato.salva({ ...r, deleted: false }); return t; }")
    ok(' step oggi' in u and 'tutti i piani' not in u, 'C5 con un piano solo non parla di «tutti i piani» (%s)' % u)
    # C3
    z = pg.evaluate("() => { const f = () => { const t = document.querySelector('main').innerText; return [/nome del piano/.test(t), /in «Gestisci»/.test(t), /in pausa/.test(t)]; }; Studio.nascondiPiano('ai-fis', true); vaiStudio('piano', { piano: 'ai-fis' }); const a = f(), n = document.querySelector('.piano-nome').getAttribute('aria-label') || document.querySelector('.piano-nome').textContent; const i = imp(); i.strutturaNuova = false; Stato.salva(i); disegna(); const b = f(); i.strutturaNuova = true; Stato.salva(i); Studio.nascondiPiano('ai-fis', false); return [a, b]; }")
    ok(z == [[True, False, True], [False, True, True]], 'C3 piano in pausa: «Riprendi» è nel menu del nome del piano; da spenta in «Gestisci» (%s)' % z)
    # D4
    pg.evaluate("() => { UI.studioVista = 'materiali'; UI.matTipo = 'carte'; UI.matCerca = ''; vai('studio'); }"); pg.wait_for_selector('.sn-elenco .voce-lista')
    i = pg.evaluate("() => [...document.querySelectorAll('[data-mazzi-interi] .voce-lista')].map(e => [e.querySelector('.voce-titolo').textContent, e.querySelector('.voce-sotto').textContent])")
    ok(sorted(i) == [['Economics', '8 carte · a posto'], ['Fisiologia', '30 carte · 14 da ripassare · 6 nuove']], 'D4 il mazzo intero di ogni materia (%s)' % i)
    n = pg.evaluate("() => { const t = Materiali.tutto(); return [t.l.length, t.l.filter(m => m.t === 'carte').reduce((s, m) => s + m.n, 0), Carte.conta().nuove + Carte.conta().ripasso, document.querySelector('.sn > .btn').textContent.trim()]; }")
    ok(n[0] == 13 and n[1] == n[2] == 20 and n[3] == 'Ripassa 20 carte', 'D4 niente doppio conteggio (%s)' % n)
    if i:
        q = pg.locator('[data-mazzi-interi] .voce-lista', has_text='Fisiologia'); q.dispatch_event('contextmenu'); pg.wait_for_selector('.lungo-menu'); mn = pg.evaluate("() => document.querySelector('.lungo-sfondo').innerText"); pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.lungo-menu') && performance.now() - lungoAppena > 650")
        q.click(); pg.wait_for_selector('main button:has-text("‹ Materiali")'); v = testo('main'); pg.evaluate("() => { UI.mazzoAperto = undefined; UI.matCerca = 'econ'; disegna(); }"); f = pg.evaluate("() => [...document.querySelectorAll('[data-mazzi-interi] .voce-titolo')].map(e => e.textContent)"); pg.evaluate("() => { UI.matCerca = ''; }")
        ok('Altre azioni' in mn and 'Ripassa 20 carte' in v and '30 carte' in v and 'Altro' in v and f == ['Economics'], 'D4 si apre, si ripassa tutto, ha le sue opzioni e si trova cercando (%s | %s | %s)' % (mn.replace('\n', ' ')[:70], v[:90], f))
    else: ok(False, 'D4 si apre, si ripassa tutto, ha le sue opzioni')
    c1 = pg.evaluate("() => { const f = q => { UI.matCerca = q; disegna(); const t = document.querySelector('.sn-elenco').innerText; return [!!document.querySelector('[data-mazzi-interi]'), /Niente con questo nome/.test(t)]; }, r = ['fisiologia', 'zzz'].map(f); UI.matCerca = ''; disegna(); return r; }")
    ok(c1 == [[True, False], [False, True]], 'C1 trovato il mazzo intero, niente «Niente con questo nome»; se non c’è nulla lo dice (%s)' % c1)
    c4 = pg.evaluate("() => { UI.matTipo = 'app'; UI.mazzoAperto = mazzoPiano('ai-fis', 'U1'); disegna(); const a = document.querySelector('.piu-testa').getAttribute('aria-label'); UI.mazzoAperto = undefined; UI.matTipo = 'carte'; disegna(); return a; }")
    ok(c4.startswith('Crea quiz'), 'C4 dentro un mazzo aperto il «+» è «Crea» (%s)' % c4)
    an = pg.evaluate("() => { const s = r => Stato.salva({ updatedAt: 0, ...r }, true); s({ id: 'mz-a', type: 'mazzo', nome: 'Chimica' }); s({ id: 'mz-b', type: 'mazzo', nome: 'Organica', padre: 'mz-a' }); s({ id: 'mz-c', type: 'mazzo', nome: 'Alcani', padre: 'mz-b' }); s({ id: 'cr-c', type: 'carta', mazzo: 'mz-c', f: 'a', r: 'b', tipo: 'base' }); s({ id: 'cr-a', type: 'carta', mazzo: 'mz-a', f: 'a', r: 'b', tipo: 'base' }); const r = Materiali.tutto().interi.map(m => [m.tit, m.n]).filter(x => !/Fisio|Econ/.test(x[0])); for (const k of ['mz-a', 'mz-b', 'mz-c', 'cr-a', 'cr-c']) Stato.elimina(k); return r; }")
    ok(an == [['Chimica', 2]], 'D4 mazzi annidati: un solo mazzo intero, con le carte di tutti i livelli (%s)' % an)
    # D6
    et = {}
    for m in ('', 'quiz', 'carte', 'lez', 'app'): pg.evaluate("m => { UI.matTipo = m; vai('studio'); }", m); et[m] = pg.get_attribute('.piu-testa', 'aria-label')
    pg.locator('.piu-testa').dispatch_event('contextmenu'); lu = pg.evaluate("() => [...document.querySelectorAll('.lungo-menu [role=menuitem], .lungo-menu button')].map(e => e.textContent)"); pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.lungo-menu') && performance.now() - lungoAppena > 650")
    pg.locator('.sn-cerca .tendina-btn').click(); me = pg.wait_for_function("() => { const t = [...document.querySelectorAll('[role=menu], .tendina-menu')].map(e => e.innerText).join(' '); return /Nuovo mazzo/.test(t) && t; }").json_value(); pg.keyboard.press('Escape')
    ok(len(lu) == 3 and all(x in ' '.join(lu) for x in ('Appunto', 'Mappa', 'Altro da creare')) and 'Nuova mappa' in me, 'C2 mappa dal «+» tenuto premuto e dal ⋯ (%s)' % lu)
    pg.click('.piu-testa'); pg.wait_for_function("() => document.querySelector('.appunto-modo, .crea') || /Da dove parto|Cosa vuoi creare/.test(document.body.innerText)"); ap = pg.evaluate("() => !!document.querySelector('.appunto-modo')")
    ok(et.pop('app') == 'Nuovo appunto' and set(et.values()) == {'Crea quiz, flashcard, appunti o mappe'} and ap, 'D6 filtro Appunti: il «+» apre un appunto nuovo e lo dice; con gli altri resta «Crea» (%s, %s)' % (et, ap))
    pg.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); UI.studioVista = 'piano'; vai('studio'); }"); ok(pg.get_attribute('.piu-testa', 'aria-label').startswith('Crea quiz'), 'D6 nella vista Piano il «+» è sempre «Crea»')
    # D7
    pg.evaluate("() => { const r = Stato.prendi('pk-ai-fis'), c = structuredClone(r.contenuto); c.titolo = 'Fisiologia umana e neurofisiologia clinica con elementi di biofisica delle membrane e della contrazione muscolare avanzata'; Stato.salva({ ...r, contenuto: c }); UI.studioVista = 'materiali'; UI.matTipo = ''; vai('studio'); }"); pg.wait_for_selector('.sn-elenco .card-testa')
    z = pg.evaluate("""() => { const e = [...document.querySelectorAll('.sn-elenco .card-testa > .tenue')].find(x => /^Fisiologia umana/.test(x.textContent)), n = document.createRange(); n.selectNodeContents(e.lastChild); const a = n.getBoundingClientRect(), t = e.querySelector('span'), b = e.getBoundingClientRect(); return [e.lastChild.textContent, a.right <= b.right + 1 && a.bottom <= b.bottom + 1 && a.width > 0, !!t && t.scrollWidth > t.clientWidth && getComputedStyle(t).textOverflow]; }""")
    ok(z[0].strip(' ·').isdigit() and z[1] and z[2] == 'ellipsis' and not pg.evaluate(FUORI), 'D7 nome lungo troncato con «…», il conteggio resta visibile (%s)' % z)
    # D5
    pg.evaluate("() => { for (const p of Studio.pkPiani()) Stato.elimina('pk-' + p.id); }"); pg.evaluate(CORSO, 'STA'); pg.evaluate("() => { UI.studioVista = 'piano'; UI.studioPiano = ''; vai('studio'); }"); t = testo('main')
    ok('Sampling distributions' in t and 'Statistics' in t and 'Nessun piano' not in t and not pg.evaluate(FUORI), 'D5 il corso senza piano sta nella vista Piano (%s)' % t[:110])
    s = pg.locator('main .voce-lista', has_text='Sampling distributions')
    ha = s.count()
    if ha: s.click(); pg.wait_for_function("() => UI.studioSub && /Mean of a sample/.test(document.querySelector('main').innerText)"); pg.evaluate("() => { UI.studioSub = null; disegna(); document.querySelector('.st-argomenti > summary').click(); }"); pg.wait_for_function("() => !document.querySelector('.st-argomenti').open && !argomentiAperti.size"); pg.evaluate("() => disegna()")   # l'evento «toggle» arriva dopo il clic: si ridisegna quando l'app ha saputo della chiusura
    ok(ha == 1 and not pg.evaluate("() => document.querySelector('.st-argomenti').open") and pg.locator('main button', has_text='iano').count() > 0, 'D5 l’argomento si apre, se chiudi l’elenco resta chiuso, e il piano si può creare da qui')
    pg.evaluate("() => Stato.elimina('pk-corso-x')"); pg.evaluate("() => disegna()"); ok('Nessun piano' in testo('main'), 'D5 senza corsi né piani resta l’invito a crearne uno')
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
