"""Materiali legati alla voce di un piano intelligente (22/12/2026, SCOUT 20 pezzo 0). La chiave della voce è «materia~piano~unità~livello» e «Ricalcola» ne
cambia solo l'ultimo pezzo: il legame che resta sono i primi tre. Prima: l'appunto creato dal menu della voce non aveva legame («Senza step») e non si
ritrovava; la mappa di un piano compariva in un altro piano con la stessa sigla d'unità (U1, U2…); dopo «Ricalcola» la lezione non si trovava.
- V1 appunto dal menu vero della voce: legato, sotto la sua materia, ritrovato dopo «Ricalcola» e non dal piano accanto; V2 richiamo ritrovato, e «Nuovo appunto» resta;
- V3 appunti già salvati senza legame: ritrovati dal titolo che scriveva il menu solo se l'unità è una sola, e mai riscritti;
- V4 mappe: ognuna al suo piano, con e senza libro; V5 mappe già salvate: libro e titolo decidono, nel dubbio nessuna, mai riscritte; piano rifatto da capo;
- V6 lezione ritrovata dopo «Ricalcola» quando il PDF del piano ha un altro id, e non quella di un altro piano; V7 menu ≤ 6 voci, corsi a schede come prima.
Quattro materie, IT e EN, dati sintetici, 360 px. Simulati: niente AI; accesso (ruolo_url)."""
import json
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete
srv, BASE = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
BANCO = r"""async () => { await Studio.pronto(); await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'); await caricaChunk('mappe.js', () => typeof Mappe !== 'undefined');
  const oggi = new Date(); oggi.setHours(0, 0, 0, 0);
  const U = (uid, titolo, fileId, pagine) => ({ uid, titolo, prereq: [], densita: 3, minutiBase: 300, concettiChiave: [], ...(fileId ? { fileId, nomeFile: fileId + '.pdf', pagine } : {}) });
  const crea = async (pid, cod, unita, rev) => { await caricaChunk('motore-piano.js', () => typeof MotorePiano !== 'undefined'); const v = { materiaCodice: cod, archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: ymd(piuGiorni(oggi, 45)), livelloPartenza: 'da_zero', livelloObiettivo: 4,
      finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: '08:00', oraFine: '21:00' })), maxOreGiorno: 8 };
    const x = await Pianificatore.creaPiano(v, { ...PianiAI.dipendenze({ usaAI: false, unita, pid, titolo: 'Piano ' + pid }), ...(rev ? { rev } : {}) }); x.piano.unita = unita; x.piano.vincoliAI = v; PianiAI.salvaPiano(x.piano); };
  const libro = (id, nome, materia, pdf) => Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia, fonte: 'auto', mappa: null, pdf: [{ nome: pdf + '.pdf', id: pdf, versione: 'v', pagine: 300 }] }, true);
  libro('lib-bio', 'Biologia', 'Biologia', 'pdfB'); libro('lib-eco', 'Principles of Economics', 'Economics', 'pdfE'); libro('lib-phy', 'University Physics', 'Physics', 'copia nuova');
  const P = pid => Studio.pkPiani().find(p => p.id === pid), voce = (pid, uid, liv) => { const p = P(pid); for (const g of p.giorni) for (const v of g.voci) if (v.uid === uid && v.livelloCognitivo === liv && !v.isRipassoFSRS) return { p, v, g }; };
  const menu = (pid, uid, liv) => { const x = voce(pid, uid, liv); return MenuLungo.voce(x.v, x.p, x.g); };
  window.L = { U, crea, P, voce, menu, testi: (...a) => L.menu(...a).map(x => x.t), mappa: (pid, uid) => { const x = voce(pid, uid, 2) || voce(pid, uid, 1); return mappaUnita(x.p, x.v).m?.id; },
    foto: () => JSON.stringify(Stato.esporta().filter(r => /^(appunto|mappa)$/.test(r.type)).map(r => [r.id, r.updatedAt, r.sub, r.unita, r.fonte]).sort()) };
  L.bio = [U('U1', 'Trasporto di membrana', 'pdfB', [1, 9]), U('U2', 'Ciclo cellulare', 'pdfB', [10, 20])]; L.eco = [U('U1', 'Market equilibrium', 'pdfE', [1, 9]), U('U2', 'Elasticity', 'pdfE', [10, 20])];
  L.sto = [U('U1', 'La Restaurazione')]; L.phy = [U('U1', 'Kinematics', 'manca', [1, 9])];
  await crea('ai-bio', 'B', L.bio); await crea('ai-eco', 'E', L.eco); await crea('ai-sto', 'S', L.sto); await crea('ai-phy', 'F', L.phy); }"""
RICALCOLA = "async ([pid, k]) => { await L.crea(pid, L.P(pid).vincoliAI.materiaCodice, L[k], 2); return L.voce(pid, 'U1', 2).v.k; }"
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True, service_workers='block', viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome'); chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar'); pg.evaluate(BANCO)
    k0 = pg.evaluate("() => L.voce('ai-bio', 'U1', 2).v.k")

    # V1: dal menu vero, scrivendo nell'editor
    def scrivi(pid, uid, liv, testo):
        pg.evaluate("([p, u, l]) => { L.menu(p, u, l).find(x => /^Nuovo appunto/.test(x.t)).f(); }", [pid, uid, liv]); pg.wait_for_selector('.appunto-testo'); pg.locator('.appunto-testo').fill(testo)
        pg.wait_for_function("t => Stato.tutti('appunto').some(a => a.testo === t)", arg=testo)   # salvataggio automatico
        pg.click('.visore-testa button:has-text("Chiudi")'); pg.wait_for_selector('.appunto-testo', state='detached')
    scrivi('ai-bio', 'U1', 2, 'La pompa sodio-potassio.')
    a = pg.evaluate("() => { const a = Stato.tutti('appunto').find(x => /pompa/.test(x.testo)); return { sub: a.sub || '', materia: a.sub ? materiaDi(a.sub) : 'Senza step' }; }")
    ok(a == {'sub': k0, 'materia': 'B'}, 'V1 l’appunto creato dalla voce le resta legato, sotto la sua materia (%s)' % a)
    k1 = pg.evaluate(RICALCOLA, ['ai-bio', 'bio']); r = pg.evaluate("() => ({ suo: L.testi('ai-bio', 'U1', 2), altroLiv: L.testi('ai-bio', 'U1', 3), altraUnita: L.testi('ai-bio', 'U2', 3), altroPiano: L.testi('ai-eco', 'U1', 3) })")
    ha = lambda l: any(x.startswith('Appunto: ') for x in l)
    ok(k1 != k0 and ha(r['suo']) and ha(r['altroLiv']) and not ha(r['altraUnita']) and not ha(r['altroPiano']), 'V1 dopo «Ricalcola» (%s → %s) lo ritrovano le voci della stessa unità, non le altre (%s)' % (k0, k1, r))

    # V2: richiamo di fine lezione
    pg.evaluate("async () => { await caricaChunk('richiamo.js', () => typeof RichiamoFinale !== 'undefined'); const x = L.voce('ai-eco', 'U1', 1); RichiamoFinale.daRichiamo('lez:' + x.v.k, 'Supply equals demand', x.v.k, 'Richiamo · Market equilibrium'); }")
    t = pg.evaluate("() => L.testi('ai-eco', 'U1', 3)"); ok('Appunto: Richiamo · Market equilibrium' in t and any(x.startswith('Nuovo appunto') for x in t), 'V2 il richiamo si ritrova dalla voce e «Nuovo appunto» resta (%s)' % t)
    scrivi('ai-eco', 'U1', 3, 'Shifts of the curve.'); t = pg.evaluate("() => L.testi('ai-eco', 'U1', 3)"); ok(sum(x.startswith('Appunto: ') for x in t) == 1 and not any('Richiamo ·' in x and x.startswith('Appunto') for x in t), 'V2 con un appunto vero, il menu apre quello (%s)' % t)

    pg.evaluate("async () => { await caricaChunk('richiamo.js', () => typeof RichiamoFinale !== 'undefined'); const x = L.voce('ai-eco', 'U1', 1); RichiamoFinale.daRichiamo('lez:' + x.v.k, 'Supply equals demand, again', x.v.k); }")
    ok(any(x.startswith('Appunto: Market') for x in pg.evaluate("() => L.testi('ai-eco', 'U1', 3)")), 'V2 … anche se il richiamo è stato riscritto dopo')
    # il titolo somiglia a un passo di un corso a schede: il legame con la voce non si perde al salvataggio
    r = pg.evaluate("() => { const a = Stato.tutti('appunto').find(x => /Shifts/.test(x.testo)), f = Carte.collega; Carte.collega = () => ({ sub: 'B-1.1' }); try { Appunti.salva({ ...a }); } finally { Carte.collega = f; } return Stato.prendi(a.id).sub === a.sub; }")
    ok(r, 'V2 salvando di nuovo, il legame con la voce resta')

    # V3: dati già salvati
    foto = pg.evaluate("""() => { const s = (id, titolo, x) => Stato.salva({ id, type: 'appunto', titolo, testo: id, ...x }, true); s('ap-v1', 'La Restaurazione · L1 Comprensione'); s('ap-v2', 'Ciclo cellulare'); s('ap-v3', 'Elasticity · L2 Memoria', { subMano: 1 }); return L.foto(); }""")
    r = pg.evaluate("() => [L.testi('ai-sto', 'U1', 3), L.testi('ai-bio', 'U2', 3), L.testi('ai-eco', 'U2', 3)]")
    ok('Appunto: La Restaurazione · L1 Comprensione' in r[0] and not ha(r[1]) and not ha(r[2]), 'V3 appunto vecchio ritrovato dal titolo del menu; titolo scritto a mano o legame tolto apposta: no (%s)' % r)
    pg.evaluate("async () => { await L.crea('ai-st2', 'I', [L.U('U4', 'La Restaurazione')]); }"); r = pg.evaluate("() => [L.testi('ai-sto', 'U1', 3), L.testi('ai-st2', 'U4', 3)]")
    ok(not ha(r[0]) and not ha(r[1]) and pg.evaluate("() => L.foto()") == foto, 'V3 stesso titolo in due piani: nel dubbio nessuno, e i dati non cambiano')
    pg.evaluate("async () => { Stato.elimina('pk-ai-st2'); await 0; }")

    # V4: mappe nuove dal menu vero, con e senza libro nella Biblioteca
    def mappa(pid, ramo):
        pg.evaluate("p => { L.menu(p, 'U1', 2).find(x => x.t === 'Costruisci la mappa').f(); }", pid); pg.wait_for_selector('.mp-nodo'); pg.locator('.mp-nodo').first.click()
        pg.keyboard.press('Tab'); pg.keyboard.type(ramo); pg.keyboard.press('Enter'); pg.keyboard.press('Escape'); pg.wait_for_selector('.mp', state='detached')
        return pg.evaluate("r => Stato.tutti('mappa').find(m => m.nodi.some(n => n.t === r))?.id", ramo)
    trova = lambda *x: pg.evaluate("l => l.map(([p, u]) => L.mappa(p, u) || null)", [list(q) for q in x])
    mb = mappa('ai-bio', 'canali'); r = trova(('ai-bio', 'U1'), ('ai-eco', 'U1'), ('ai-sto', 'U1'))
    ok(r == [mb, None, None], 'V4 la mappa di U1 di biologia non compare in U1 di economia né di storia (%s)' % r)
    me = mappa('ai-eco', 'prezzo'); ms = mappa('ai-sto', 'Congresso di Vienna'); pg.evaluate(RICALCOLA, ['ai-eco', 'eco']); r = trova(('ai-bio', 'U1'), ('ai-eco', 'U1'), ('ai-sto', 'U1'), ('ai-bio', 'U2'))
    ok(None not in (mb, me, ms) and r == [mb, me, ms, None], 'V4 ognuna al suo piano, anche dopo «Ricalcola» e senza libro (%s)' % r)
    pg.evaluate("async m => { Stato.salva({ ...Stato.prendi(m), titolo: 'Domanda e offerta' }, true); await L.crea('ai-eo0', 'H', [L.U('U1', 'Taxes', 'pdfE', [30, 40])]); await L.crea('ai-st0', 'I', [L.U('U1', 'La Restaurazione')]); }", me)
    r = trova(('ai-eco', 'U1'), ('ai-eo0', 'U1'), ('ai-sto', 'U1'), ('ai-st0', 'U1')); ok(r == [me, None, ms, None], 'V4 mappa rinominata e un altro piano sullo stesso libro, o con lo stesso titolo: resta al suo (%s)' % r)
    pg.evaluate("() => { Stato.elimina('pk-ai-eo0'); Stato.elimina('pk-ai-st0'); }")
    # il piano eliminato e rifatto (id nuovo, stesso libro e stesso titolo) ritrova la sua mappa e l'appunto col titolo del menu
    pg.evaluate("async () => { Stato.elimina('pk-ai-bio'); await L.crea('ai-bi2', 'B', L.bio); }"); r = pg.evaluate("() => [L.mappa('ai-bi2', 'U1'), L.testi('ai-bi2', 'U1', 3).some(x => x.startsWith('Appunto: '))]")
    ok(r == [mb, True], 'V4 piano eliminato e rifatto: mappa e appunto si ritrovano (%s)' % r)

    # V5: mappe salvate prima (solo libro e 'u:' + sigla, o solo titolo)
    foto = pg.evaluate("""() => { for (const m of Stato.tutti('mappa')) Stato.elimina(m.id); const s = (id, titolo, fonte) => Stato.salva({ id, type: 'mappa', titolo, nodi: [{ id: 'n1', t: titolo, padre: null }], legami: [], ...(fonte ? { fonte } : {}) }, true);
      s('mp-1', 'Elastici', { libro: 'lib-eco', capitolo: 'u:U2' }); s('mp-2', 'Trasporto di membrana', { libro: 'lib-bio', capitolo: 'u:U1' }); s('mp-3', 'La Restaurazione'); return L.foto(); }""")
    r = trova(('ai-eco', 'U2'), ('ai-bi2', 'U2'), ('ai-bi2', 'U1'), ('ai-eco', 'U1'), ('ai-sto', 'U1'), ('ai-phy', 'U1'))
    ok(r == ['mp-1', None, 'mp-2', None, 'mp-3', None], 'V5 mappe vecchie: decide il libro, anche col titolo cambiato (%s)' % r)
    pg.evaluate("async () => { await L.crea('ai-eo2', 'G', [L.U('U1', 'Taxes', 'pdfE', [30, 40]), L.U('U2', 'Welfare', 'pdfE', [41, 50])]); }"); r = trova(('ai-eco', 'U2'), ('ai-eo2', 'U2'))
    ok(r == [None, None] and pg.evaluate("() => L.foto()") == foto, 'V5 due piani sullo stesso libro e titolo cambiato: nel dubbio nessuna, dati intatti (%s)' % r)
    pg.evaluate("async () => { await L.crea('ai-st3', 'I', [L.U('U4', 'La Restaurazione')]); }"); r = trova(('ai-sto', 'U1'), ('ai-st3', 'U4')); ok(r == [None, None], 'V5 mappa vecchia senza libro e titolo in due piani: nessuna (%s)' % r); pg.evaluate("() => Stato.elimina('pk-ai-st3')")
    pg.evaluate("() => vai('appunti')"); pg.wait_for_selector('.ap-comandi'); ok('Elastici' in pg.locator('.pagina').first.inner_text(), 'V5 … e resta nell’elenco degli Appunti')
    pg.evaluate("() => { Stato.salva({ ...Stato.prendi('mp-1'), titolo: 'Elasticity' }, true); }"); r = trova(('ai-eco', 'U2'), ('ai-eo2', 'U2')); ok(r == ['mp-1', None], 'V5 … col titolo dell’unità è la sua (%s)' % r)

    # V6: il libro c'è, ma il PDF con cui è nato il piano no (id diverso): le pagine non bastano, conta la voce
    pg.evaluate("""async () => { const k = L.voce('ai-phy', 'U1', 1).v.k, s = (pagine, piano, titolo) => Stato.salva({ id: Lezione.idDi('lib-phy', pagine), type: 'lezione', v: 1, fileId: 'lib-phy', pagine, titolo, piano, livello: 'media', pos: 0,
      schermate: [{ concetto: titolo, pagine: [1], testo: 'Testo [p. 1].', livello: 'media', domande: [] }] }, true); s([1, 2], k, 'Kinematics'); s([3, 4], 'F~altro~U1~L1', 'Un altro piano'); }""")
    def lezione(pid, n=0):
        pg.evaluate("async ([p, n]) => { document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove()); const q = L.P(p); await Lezione.dalPiano(q, q.giorni.flatMap(g => g.voci).filter(v => v.uid === 'U1' && v.livelloCognitivo === 1 && !v.isRipassoFSRS)[n]); }", [pid, n])
        return pg.evaluate("() => { const d = [...document.querySelectorAll('dialog[open]')].pop(), t = (d ? d.textContent : '') + ' | ' + [...document.querySelectorAll('#avvisi .avviso')].map(x => x.textContent).join(' '); document.querySelectorAll('dialog[open]').forEach(x => x.close()); return t; }")
    t0 = lezione('ai-phy'); k = pg.evaluate(RICALCOLA, ['ai-phy', 'phy']); t1 = lezione('ai-phy')
    ok('Kinematics' in t0 and '.r2' in k and 'Kinematics' in t1, 'V6 la lezione si ritrova dopo «Ricalcola» (prima: %s · dopo: %s)' % (t0[:60], t1[:90]))
    t3 = [lezione('ai-phy', n) for n in (1, 0, 2)]; n = pg.evaluate("() => Lezione.tutte().length")
    ok(all('Kinematics' in x for x in t3) and n == 2, 'V6 … da ogni parte di L1 della stessa unità, senza doppioni (%d lezioni)' % n)
    pg.evaluate("() => Stato.elimina(Lezione.idDi('lib-phy', [1, 2]))"); t2 = lezione('ai-phy'); ok('Un altro piano' not in t2, 'V6 quella di un altro piano no (%s)' % t2[:90])

    # V7
    r = pg.evaluate("() => { let m = 0; for (const p of Studio.pkPiani()) for (const g of p.giorni) for (const v of g.voci) m = Math.max(m, MenuLungo.voce(v, p, g).length); return m; }"); ok(0 < r <= 6, 'V7 menu della voce ≤ 6 voci in tutti i piani (%d)' % r)
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI: %s' % (len(err), err)))
raise SystemExit(1 if err else 0)
