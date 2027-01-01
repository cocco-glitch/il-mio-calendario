"""N93 (31/12/2026): «Scegli tu gli argomenti» da «Ricalcola», la logica (la schermata è provata a parte). Due piani, biologia e fisica, 14 giorni all'esame e troppo lavoro; IT e EN nei titoli.
- 1 senza scelta: gli argomenti fuori dopo «Conferma» tornano in un ricalcolo successivo con più ore; lezioni, quiz e carte loro restano;
- 2 la proposta sta nei minuti, tiene gli iniziati e divide a metà fra le materie; il conto somma i minuti interi;
- 3 «Conferma»: chi è tolto non è in calendario, né dopo altri ricalcoli né dopo il de-load né alla riapertura; chi è scelto è in calendario o è nominato; niente si salva prima;
- 4 rimesso dentro: torna, col lavoro già fatto; 5 «Annulla»: piani come prima; 6 prerequisito fuori: si dice; 7 ore per materia da 1 a 6; 8 tre piani, materia a 0 ore; 9 esame alle porte;
- 11 taglio dei ripassi cambiato dalla scelta: minuti rifatti, numero a dito fermo uguale a quello dopo «Avanti», salvato con «Conferma»; chiusa o conto fallito: quello di prima; 12 «in parte»: quiz o pezzo di lezione."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, ricalcolo_pronto, conferma_ricalcolo
from comune_ricalcola import strumenti
srv, base = servi(); err = []
FUTURO = "() => Studio.pkPiani().filter(p => PianiAI.eAI(p)).map(p => ({ id: p.id, via: p.vincoliAI.fuori || null, uf: (p.unitaFuori || []).map(u => u.uid).sort(), lf: (p.lezioniFuori || []).slice().sort(), dentro: [...new Set(p.giorni.filter(g => g.data >= ymd(oggi())).flatMap(g => g.voci).filter(v => v.uid && !Studio.stepFatto(v.k, p)).map(v => v.uid))].sort(), tutte: p.unita.concat(p.unitaFuori || []).map(u => u.uid).sort() }))"
GREZZI = "() => Studio.pkPiani().filter(p => PianiAI.eAI(p)).map(p => JSON.stringify({ ...p, aggiornato: 0 })).sort()"
AGGANCIA = "() => caricaChunk('scegli-argomenti.js', () => typeof SceltaUI !== 'undefined').then(() => { if (SceltaUI.vera) return; const f = SceltaUI.apri; SceltaUI.vera = 1; SceltaUI.apri = o => { SceltaUI.ultima = o; f(o); }; })"   # la prova tiene da parte ciò che la schermata riceve
with sync_playwright() as pw:
    br = pw.chromium.launch(); ok, pagina, piani, apri, num, cambia, fascia, foto = strumenti(br, base, err)
    ctx, pg = pagina(); piani(pg, [('BIO', 'Cellula', 30, 14, 'ai-r1'), ('FIS', 'Momentum', 30, 14, 'ai-r2')])
    # materiali e lavoro già fatto su un argomento
    pg.evaluate("() => { const p = Studio.pkPiani().find(p => p.id === 'ai-r1'), v = p.giorni.flatMap(g => g.voci).find(v => v.uid === 'U3' && v.livelloCognitivo === 1); Stato.salva({ id: 'lz-u3', type: 'lezione', v: 1, updatedAt: 0, fileId: 'x', pagine: [1], titolo: 'x', livello: 'media', pos: 1, piano: v ? v.k : 'BIO~r1~U3~L1', schermate: [0, 1, 2].map(i => ({ concetto: 'c' + i, pagine: [1], testo: 't', livello: 'media', domande: [], vista: i < 2 ? Date.now() : 0 })) }, true); }")
    cose = "() => Stato.esporta().filter(r => !['pacchetto', 'dispositivo', 'sceltapiano'].includes(r.type) && !r.deleted).length"
    # 1 senza scelta: chi resta fuori («Solo le unità più importanti») torna quando le ore bastano
    GR = "async ([g, ore]) => { await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); const p = Studio.pkPiani().find(p => p.id === 'ai-r0'), v = { ...p.vincoliAI, gradino: g, maxOreGiorno: ore, livelloIntensita: 3, personalizzata: true }; await AdattaPiano.ricalcola(p, v); document.querySelectorAll('dialog[open]').forEach(d => d.close()); }"
    piani(pg, [('BIO', 'Cellula', 30, 14, 'ai-r0')]); pg.evaluate(GR, [6, 3]); q = next(p for p in pg.evaluate(FUTURO) if p['id'] == 'ai-r0'); pg.evaluate(GR, [5, 12]); w = next(p for p in pg.evaluate(FUTURO) if p['id'] == 'ai-r0')
    ok(len(q['uf']) > 5 and set(q['uf']) & set(w['dentro']) and len(w['uf']) + len(w['lf']) < len(q['uf']) and q['tutte'] == w['tutte'], '1 gli esclusi restano nel piano e tornano con più ore (fuori %d → %d)' % (len(q['uf']), len(w['uf']) + len(w['lf'])))
    pg.evaluate("() => { Stato.elimina('pk-ai-r0'); }")
    apri(pg); prima = pg.evaluate(GREZZI); n0 = pg.evaluate(cose); print('  numeri fatti/restano/fuori', num(pg)); nf = num(pg)[2]; ok(nf > 0, '1 non ci sta tutto: %d fuori' % nf)
    def via(): pg.evaluate("() => document.querySelectorAll('dialog.sa').forEach(x => x.remove())")   # qui si provano i conti: la schermata si toglie, i suoi tasti li prova scegli_vista
    def scegli(): pg.evaluate(AGGANCIA); pg.wait_for_function("() => { const t = window.__t ||= performance.now(); if (performance.now() - t < 600) return false; delete window.__t; return true; }"); pg.locator('.ric-esito button', has_text='Scegli tu gli argomenti').click(); pg.wait_for_function("() => typeof SceltaUI !== 'undefined' && SceltaUI.ultima && !SceltaUI.ultima.usata"); pg.evaluate("() => { SceltaUI.ultima.usata = 1; }")
    scegli()
    r = pg.evaluate("""() => { const o = SceltaUI.ultima, c = SceltaArgomenti.conto(o.righe, o.scelti), t = performance.now(); for (let i = 0; i < 100; i++) SceltaArgomenti.conto(o.righe, o.scelti);
      return { n: o.righe.length, disp: o.disp, min: c.min, per: [...c.perMateria], salvata: o.salvata, k: c.n, iniz: o.righe.filter(x => x.iniziato).map(x => [x.id, o.scelti.has(x.id)]), tutto: o.righe.reduce((a, x) => a + x.minuti, 0), ms: (performance.now() - t) / 100, media7: o.media7 }; }""")
    print('  ', r); a, b = [x[1] for x in r['per']]
    ok(r['min'] <= r['disp'] and r['disp'] - r['min'] < 420 and not r['salvata'], '2 la proposta riempie le ore di ogni materia e non le supera'); ok(abs(a - b) <= 200, '2 divisa a metà fra le materie (%d e %d min)' % (a, b)); ok(r['iniz'] and all(x[1] for x in r['iniz']), '2 l’argomento iniziato è nella proposta', ) if r['iniz'] else ok(False, '2 nessun iniziato nel banco')
    ok(pg.evaluate(GREZZI) == prima, '3 prima di «Conferma» i piani non cambiano')
    q = pg.evaluate("async () => { const o = SceltaUI.ultima, y = await o.conOre(o.ore, new Map([['BIO', 7], ['FIS', 3]])), c = SceltaArgomenti.conto(y.righe, y.proposta).perMateria; return [o.disp, [...o.quote.values()], c.get('BIO'), c.get('FIS'), [...y.quote.values()]]; }"); ok(sum(q[1]) == sum(q[4]) == q[0] // 30 / 2 and abs(q[1][0] - q[1][1]) <= .5 and q[2] <= q[4][0] * 60 and q[3] <= q[4][1] * 60 and q[4][0] > 2 * q[4][1], '2 ore per materia: a metà in partenza, poi 70 e 30 %s' % q)
    # si corregge: fuori U1 di biologia, dentro U30 di fisica
    pg.evaluate("() => { const o = SceltaUI.ultima, s = new Set(o.scelti); s.delete('ai-r1|U1'); s.add('ai-r2|U30'); s.delete([...s].filter(x => x.startsWith('ai-r2') && x !== 'ai-r2|U30').pop()); return o.calcola(s, o.quote); }"); via(); ricalcolo_pronto(pg); print('   dopo la scelta', num(pg), pg.locator('.ric-frase').first.inner_text())
    ok(pg.evaluate(GREZZI) == prima, '3 tornati a «Ricalcola», ancora niente di salvato'); ok(pg.locator('[data-ric=scelta]').count() == 1, '3 «Fuori per tua scelta» si vede')
    def conferma(): conferma_ricalcolo(pg)
    conferma(); f = pg.evaluate(FUTURO)
    def regola(f, m):
        for p in f:
            via = set(p['via'] or []); ok(not via & set(p['dentro']) and via <= set(p['uf']), '3 %s, %s: nessun tolto in calendario (%d tolti)' % (m, p['id'], len(via)))
            persi = set(p['tutte']) - via - set(p['dentro']) - set(p['lf']); ok(not persi, '3 %s, %s: ogni scelto è in calendario o nominato %s' % (m, p['id'], sorted(persi)[:5]))
    regola(f, 'confermato'); ok(any('U1' in (p['via'] or []) for p in f if p['id'] == 'ai-r1') and all('U30' not in (p['via'] or []) for p in f if p['id'] == 'ai-r2'), '3 la correzione a mano vale')
    dopo = pg.evaluate(GREZZI); ok(pg.evaluate(cose) == n0, '1 nessun materiale tolto')
    for i in range(3): apri(pg); conferma()
    g = pg.evaluate(FUTURO); regola(g, 'dopo tre ricalcoli'); ok([p['via'] for p in g] == [p['via'] for p in f], '3 la scelta è la stessa')
    pg.evaluate("async () => { await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); for (const id of ['ai-r1', 'ai-r2']) await AdattaPiano.ricalcola(Studio.pkPiani().find(p => p.id === id)); document.querySelectorAll('dialog[open]').forEach(d => d.close()); await Stato.scritto(); }"); regola(pg.evaluate(FUTURO), 'ricalcolo senza anteprima')
    # 4 rimesso dentro
    apri(pg); scegli(); r = pg.evaluate("() => { const o = SceltaUI.ultima; return [o.salvata, o.scelti.has('ai-r1|U1'), o.scelti.has('ai-r2|U30')]; }"); ok(r == [True, False, True], '4 riaperta: è la scelta di prima', )
    pg.evaluate("() => { const o = SceltaUI.ultima, s = new Set(o.scelti); s.add('ai-r1|U1'); return o.calcola(s, o.quote); }"); via(); ricalcolo_pronto(pg); prima2 = pg.evaluate(GREZZI); conferma(); f = pg.evaluate(FUTURO); p1 = next(p for p in f if p['id'] == 'ai-r1'); ok('U1' in p1['dentro'] + p1['lf'] and 'U1' not in p1['via'], '4 rimesso dentro: torna'); regola(f, 'rimesso dentro')
    pg.locator('.avviso button', has_text='Annulla').last.click(); pg.wait_for_selector('.avviso:has-text("rimess")')
    ok(pg.evaluate(GREZZI) == prima2, '5 «Annulla»: piani identici a prima')
    m = pg.evaluate("() => { const f = (h, n, p) => [...SceltaArgomenti.riparti(h, ['A', 'B', 'C', 'D', 'E', 'F'].slice(0, n), p && new Map(p)).values()]; return [f(40, 1), f(40, 3), f(5, 6), f(41, 2), f(20, 3, [['A', 30], ['B', 0], ['C', 10]]), f(0, 2), f(7.5, 2, [['A', 0], ['B', 0]]), f(40.5, 1)]; }"); ok(m == [[40], [13.5, 13.5, 13], [1, 1, 1, 1, .5, .5], [20.5, 20.5], [15, 0, 5], [0, 0], [4, 3.5], [40.5]], '7 ore per materia: somma esatta, da 1 a 6 materie, 0 resta 0 %s' % m)
    m = pg.evaluate("() => { const l = [{ id: 'a|1', titolo: 'Uno', prereq: [] }, { id: 'a|2', titolo: 'Due', prereq: ['a|1'] }]; return [SceltaArgomenti.mancanti(l, new Set(['a|2'])), SceltaArgomenti.mancanti(l, new Set(['a|1', 'a|2']))]; }"); ok(m == [[{'id': 'a|2', 'prereq': ['Uno']}], []], '6 prerequisito fuori: si dice')
    ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1"), '360 px: niente scorrimento laterale'); ctx.close()
    # 8 tre piani già in «Senza ripassi», una materia a 0 ore: resta il taglio, le sue spunte si ricordano, le ore si riaprono nelle stesse proporzioni; esame alle porte: niente pulsante
    def riapri(): pg.evaluate("() => { if (typeof SceltaUI !== 'undefined' && SceltaUI.ultima) SceltaUI.ultima.usata = 1; }"); apri(pg); scegli()
    ctx, pg = pagina(); piani(pg, [('BIO', 'Cellula', 40, 11, 'ai-r1'), ('FIS', 'Momentum', 40, 11, 'ai-r2'), ('CHI', 'Orbitals', 40, 13, 'ai-r3')], {'maxOreGiorno': 7, 'personalizzata': True}); apri(pg); pg.locator('.pai-gradino[data-g="5"]').click(); conferma(); riapri()
    r = pg.evaluate("async () => { const o = SceltaUI.ultima, m = [...o.quote.keys()], h = Math.floor(o.disp / 60), y = await o.conOre(o.ore, new Map(m.map((x, i) => [x, i === 2 ? 0 : h / 2]))), chi = y.righe.filter(x => x.materia === 'CHI').slice(0, 7).map(x => x.id), k = await o.calcola(new Set([...y.proposta, ...chi]), y.quote); return { q: [...y.quote.values()], prop: [...y.proposta].filter(x => x.startsWith('ai-r3')).length, k, v: await o.conferma() }; }")
    via()
    f = pg.evaluate(FUTURO); ok(r['v'] and r['prop'] == 0 and not f[2]['dentro'] and f[0]['dentro'] and not any(x.startswith('ai-r3') for x in r['k']['nonEntrati']), '8 materia a 0 ore: niente in calendario, e non è detta «non entra» %s' % r['q'])
    ok(pg.evaluate("() => Studio.pkPiani().filter(p => PianiAI.eAI(p)).every(p => p.gradino.g === 5)"), '8 il taglio del piano resta'); ok(pg.evaluate("() => Studio.pkPiani().find(p => p.id === 'ai-r3').giorni.some(g => g.voci.some(v => /^📝/.test(v.t)))"), '8 a 0 ore la simulazione resta')
    riapri(); q = pg.evaluate("() => { const o = SceltaUI.ultima; return [[...o.quote.values()], o.disp, [...o.scelti].filter(x => x.startsWith('ai-r3')).length]; }"); ok(q[0][2] == 0 and abs(q[0][0] - q[0][1]) <= .5 and sum(q[0]) == q[1] // 30 / 2 and q[2] == 7, '8 riaperta: 0 resta 0, stesse proporzioni, spunte ricordate %s' % q)
    g0 = pg.evaluate(GREZZI); pg.evaluate("async () => { const o = SceltaUI.ultima; await o.calcola(new Set(), o.quote); o.chiusa(); }"); via(); ricalcolo_pronto(pg); ok(pg.evaluate(GREZZI) == g0, '8 chiusa senza confermare: niente salvato'); ctx.close()
    # 10 dritti alla scelta (dal pulsante in Studio), anche se ci sta tutto; chiusa, resta l'anteprima di sempre
    for n in (40, 4):
        ctx, pg = pagina(); piani(pg, [('BIO', 'Cellula', n, 14, 'ai-r1')]); pg.evaluate(AGGANCIA); pg.evaluate("() => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); AdattaPiano.modifica(Studio.pkPiani().find(p => p.id === 'ai-r1'), true); }"); pg.wait_for_selector('dialog.sa')
        r = pg.evaluate("() => { const o = SceltaUI.ultima, k = o.scelti.size; o.chiusa(); return [k, o.righe.length]; }"); via(); ricalcolo_pronto(pg); ok(0 < r[0] <= r[1] == n and (n < 9 or pg.locator('.pai-gradino').count() > 0), '10 dritti alla scelta con %d argomenti, poi «Ricalcola» intero %s' % (n, r)); ctx.close()
    ctx, pg = pagina(); piani(pg, [('BIO', 'Cellula', 40, 14, 'ai-r1'), ('FIS', 'Momentum', 40, 14, 'ai-r2')]); TG = "() => Studio.pkPiani().filter(p => PianiAI.eAI(p)).map(p => p.gradino ? p.gradino.g : 0)"; apri(pg); scegli(); g0 = pg.evaluate(GREZZI)
    r = pg.evaluate('''async () => { const o = SceltaUI.ultima, id = o.righe[0].id, m = x => x.find(y => y.id === id).minuti, a = m(o.righe), x = await o.conTaglio(5, o.quote), b = m(x.righe), S = new Set(x.proposta), p = await o.prova(S, x.quote, () => true), k = await o.calcola(S, x.quote);
      const f = Ricalcola.giro; let no = ''; Ricalcola.giro = async () => { throw new Error('prova'); }; try { await o.conTaglio(0, x.quote); } catch (e) { no = e.message; } Ricalcola.giro = f; const y = await o.conOre(o.ore, x.quote);
      return { nomi: o.tagli.map(t => t.nome), testi: o.tagli.map(t => t.testo).filter(Boolean).length, a, b, uguale: JSON.stringify(p) === JSON.stringify(k), no, c: m(y.righe) }; }''')
    ok(r['nomi'] == ['Con tutti i ripassi', 'Solo lezione e quiz', 'Un ripasso per argomento', 'Senza ripassi'] and r['testi'] == 3 and r['b'] < r['a'] and r['uguale'], '11 taglio dalla scelta: %d → %d min, a dito fermo come dopo «Avanti»' % (r['a'], r['b'])); ok(r['no'] == 'prova' and r['c'] == r['b'], '11 conto fallito: resta il taglio di prima'); ok(pg.evaluate(GREZZI) == g0, '11 niente salvato')
    pg.evaluate("() => { SceltaUI.ultima.chiusa(); }"); via(); ricalcolo_pronto(pg); ok(pg.locator('.pai-gradino[aria-pressed=true]').count() == 0, '11 chiusa: «Ricalcola» torna senza taglio'); scegli(); ok(pg.evaluate("() => SceltaUI.ultima.taglio") == 0, '11 riaperta: senza taglio')
    r = pg.evaluate("async () => { const o = SceltaUI.ultima, x = await o.conTaglio(5, o.quote), k = await o.calcola(new Set(x.righe.map(y => y.id)), x.quote), t = [k.inParte.length, k.inParte.filter(y => !y.lezione).length]; await o.calcola(x.proposta, x.quote); return [await o.conferma(), ...t]; }"); via(); ok(r[0] and pg.evaluate(TG) == [5, 5], '11 «Conferma»: il taglio scelto è salvato'); ok(r[1] > 0 and r[2] > r[1] * .8, '12 in parte: manca il quiz in %d su %d' % (r[2], r[1])); ctx.close()
    # 13 (D, 01/01, seme 88211 storia 8): con le prove per prime la simulazione di biologia scendeva da 120 a 50 minuti; con la regola di sempre no, e allora vale quella
    ctx, pg = pagina(); piani(pg, [('BIO', 'Cellula', 61, 13, 'ai-r1'), ('FIS', 'Momentum', 72, 16, 'ai-r2')], {'maxOreGiorno': 7, 'personalizzata': True})
    pg.evaluate("""async seme => { let s = seme; const r = () => (s = (s * 16807) % 2147483647) / 2147483647; for (const id of ['ai-r1', 'ai-r2']) { const p = JSON.parse(JSON.stringify(Studio.pkPiani().find(p => p.id === id))); for (const u of p.unita.concat(p.unitaFuori || [])) { u.minutiBase = 30 + Math.floor(r() * 210); u.priorita = r() < .3; } PianiAI.salvaPiano(p);
      for (const v of p.giorni.flatMap(g => g.voci)) if (v.uid && +v.uid.slice(1) % 5 === 0 && v.livelloCognitivo <= 1 + Math.floor(r() * 4)) Studio.segna('step-' + v.k, { fatta: true }); } await Stato.scritto(); }""", 89266); apri(pg); scegli()
    r = pg.evaluate("""async seme => { let s = seme; const r = () => (s = (s * 16807) % 2147483647) / 2147483647, o = SceltaUI.ultima, S = new Set(); let t = 0; for (const x of o.righe.map(x => [r(), x]).sort((a, b) => a[0] - b[0]).map(x => x[1])) if (t + x.minuti <= 1.1 * o.disp) { S.add(x.id); t += x.minuti; }
      const p = await o.prova(S, o.quote, () => true), k = await o.calcola(S, o.quote); return [k.prove, JSON.stringify(p) === JSON.stringify(k), await o.conferma()]; }""", 88219); via()
    sim = pg.evaluate("() => Studio.pkPiani().find(p => p.id === 'ai-r1').giorni.flatMap(g => g.voci).filter(v => /^📝/.test(v.t) && !Studio.stepFatto(v.k)).map(v => v.min)"); ok(r[2] and r[1] and not any(x['min'] * 2 < x['era'] for x in r[0]) and sim == [120], '13 nessuna prova scende sotto la metà se con la regola di sempre ci stava: simulazione %s' % sim); ctx.close()
    for resta in (8, 7, 5, 3):   # piano nato 18 giorni prima: il pulsante, se c'è, apre
        ctx, pg = pagina(); piani(pg, [('BIO', 'Cellula', 60, 18 + resta, 'ai-r1')]); pg.clock.set_system_time('2027-01-10T07:00:00+01:00'); apri(pg); b = pg.locator('.ric-esito button', has_text='Scegli tu gli argomenti'); n = b.count()
        if n: scegli(); n = pg.evaluate("() => SceltaUI.ultima.righe.length && SceltaUI.ultima.disp")
        ok(n > 0, '9 piano vecchio, %d giorni all’esame: la scelta si apre, %d min' % (resta, n)); ctx.close()
    ctx, pg = pagina(); piani(pg, [('BIO', 'Cellula', 40, 2, 'ai-r1')]); apri(pg); ok(not pg.locator('.ric-esito button', has_text='Scegli tu gli argomenti').count(), '9 esame fra due giorni: niente pulsante'); ctx.close(); br.close()
srv.shutdown(); print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
