"""U-187 (R9, 08/12): il circuit breaker (de-load 48 h) spostava i capitoli nuovi di 2 giorni senza ricalcolare:
giorni oltre le ore massime, sessioni sovrapposte (le voci spostate tenevano il loro orario), L1 dopo L3 della stessa unità.
Flusso vero: piano col pianificatore (PianiAI.dipendenze, 0 token), poi PianiAI.controllaFatica() con il rilevatore della
fatica forzato a scattare (qui si prova cosa fa il de-load, non quando scatta: quello è nella suite Node).
Controlli (360 px, owner, nessuna rete):
1. de-load attivo: nelle 48 h nessun capitolo nuovo, c'è la voce de-load;
2. da fine de-load: nessun giorno oltre le ore massime del piano;
3. nessuna sessione sovrapposta a un'altra nello stesso giorno;
4. per ogni unità i livelli in ordine (L1 non dopo L2, L2 non dopo L3, ...) e i prerequisiti rispettati (L1 di U2 non prima di L1 di U1);
5. niente perso: ogni livello di ogni unità ha ancora i suoi minuti; nessun ripasso doppio;
6. «Annulla» del quiz (la funzione restituita) rimette il piano di prima;
7. «Annulla» subito, prima che il ricalcolo (asincrono, nel chunk) finisca: il piano resta quello di prima anche dopo;
8. piano che dalla fine del de-load non regge (critico): il de-load non si applica, il piano resta intatto, l'avviso dice perché."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attendi_async

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, BASE = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

ESAME = """() => { const p = Studio.pkPiani().find(x => x.id === 'ai-u187'); if (!p) return null;
  const oggiK = ymd(new Date()), fino = p.deload && p.deload.fino, cap = p.vincoliAI.maxOreGiorno * 60, out = { deload: !!(p.deload && p.deload.attivo), fino, oltre: [], sovrapposte: [], ordine: [], nuoviNelDeload: [], vociDeload: 0, minuti: {}, ripassi: {} };
  const primoL = {};
  for (const g of p.giorni) {
    let tot = 0; const t = [];
    for (const v of g.voci) {
      if (v.isDeload) out.vociDeload++;
      if (v.speciale || !v.min) continue;
      tot += v.min;
      if (v.ora) { const s = +v.ora.slice(0, 2) * 60 + +v.ora.slice(3, 5); t.push([s, s + v.min, v.k]); }
      if (v.isRipassoFSRS) { const r = v.uid + '~' + (/~(R\\d+)$/.exec(v.k) || [])[1]; out.ripassi[r] = (out.ripassi[r] || 0) + 1; continue; }
      if (v.livelloCognitivo) {
        const c = v.uid + '~L' + v.livelloCognitivo; out.minuti[c] = (out.minuti[c] || 0) + v.min;
        if (g.data >= oggiK && fino && g.data < fino && !v.isBuffer) out.nuoviNelDeload.push(g.data + ' ' + v.k);
        if (!primoL[c] || g.data < primoL[c]) primoL[c] = g.data;
        if (!primoL[c + '>'] || g.data > primoL[c + '>']) primoL[c + '>'] = g.data;
      }
    }
    if (fino && g.data >= fino && tot > cap) out.oltre.push(g.data + ' ' + tot + '/' + cap);
    t.sort((a, b) => a[0] - b[0]); for (let i = 1; i < t.length; i++) if (t[i][0] < t[i - 1][1]) out.sovrapposte.push(g.data + ' ' + t[i - 1][2].split('~').slice(-2).join('') + '/' + t[i][2].split('~').slice(-2).join(''));
  }
  // ordine: l'ultima parte del livello l non dopo la prima parte del livello l+1; L1 di U(i+1) non prima della prima di U(i)
  for (const u of (p.unita || [])) {
    for (let l = 1; l < 4; l++) { const a = primoL[u.uid + '~L' + l + '>'], b = primoL[u.uid + '~L' + (l + 1)]; if (a && b && a > b) out.ordine.push(u.uid + ' L' + l + ' ' + a + ' dopo L' + (l + 1) + ' ' + b); }
    for (const q of u.prereq || []) { const a = primoL[q + '~L1'], b = primoL[u.uid + '~L1']; if (a && b && a > b) out.ordine.push(u.uid + ' L1 ' + b + ' prima del prerequisito ' + q + ' ' + a); }
  }
  out.doppi = Object.entries(out.ripassi).filter(([k, n]) => n > 1).map(([k, n]) => k + '×' + n);
  return out; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')

    r = pg.evaluate("""async () => { await caricaChunk('motore-piano.js', () => typeof MotorePiano !== 'undefined');
      await Studio.pronto();   // come l'app (07-pianocrea.ts:251) e il ricalcolo (07-adattapiano.ts:52): prima a volte i piani del sito non c'erano ancora
      const oggi = new Date(); oggi.setHours(0, 0, 0, 0); const k = d => ymd(d);
      const U = [1, 2, 3, 4, 5, 6].map(i => ({ uid: 'U' + i, titolo: 'Unità ' + i, prereq: i > 1 ? ['U' + (i - 1)] : [], densita: 3, minutiBase: 150, concettiChiave: [] }));
      // domani, così le 48 h del de-load (da oggi) hanno capitoli da togliere anche se oggi è già sera
      const v = { materiaCodice: 'C', archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: k(piuGiorni(oggi, 28)), livelloPartenza: 'da_zero', livelloObiettivo: 4,
        finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: '08:00', oraFine: '20:00' })), maxOreGiorno: 3, livelloIntensita: 2 };
      const x = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, unita: U, pid: 'ai-u187', titolo: 'Piano U-187' }));
      if (!x.piano) return { errore: x.fatt.stato };
      x.piano.unita = U; x.piano.vincoliAI = v; PianiAI.salvaPiano(x.piano);
      return { ok: true, prima: JSON.stringify(Studio.pkPiani().find(p => p.id === 'ai-u187').giorni) };
    }""")
    ok('errore' not in r, 'piano creato (%s)' % r.get('errore', 'ok'))
    prima = r.get('prima')
    pre = pg.evaluate(ESAME)
    # il rilevatore scatta (condizione A); tutto il resto è il flusso vero
    pg.evaluate("""() => { Pianificatore.monitoraAffaticamento = () => ({ trigger: true, condA: true, condB: false, tasso2g: 0.8, mediaStorica: 0.2, risposte2g: 10, iper48: 0, iperPrima: 0 });
      window.__annullaFatica = PianiAI.controllaFatica(); }""")
    attendi_async(pg, "async () => { const p = Studio.pkPiani().find(x => x.id === 'ai-u187'); return !!(p && p.deload && p.deload.attivo); }", timeout=10000)
    d = pg.evaluate(ESAME)
    ok(d['deload'] and d['vociDeload'] > 0, '1: de-load attivo fino al %s, %d voci de-load' % (d['fino'], d['vociDeload']))
    ok(not d['nuoviNelDeload'], '1: nessun capitolo nuovo nelle 48 h (%s)' % d['nuoviNelDeload'][:3])
    ok(not d['oltre'], '2: nessun giorno oltre le ore massime dopo il de-load (%s)' % d['oltre'][:4])
    ok(not d['sovrapposte'], '3: nessuna sessione sovrapposta (%d: %s)' % (len(d['sovrapposte']), d['sovrapposte'][:4]))
    ok(not d['ordine'], '4: livelli e prerequisiti in ordine (%s)' % d['ordine'][:3])
    persi = [c for c in pre['minuti'] if d['minuti'].get(c, 0) < pre['minuti'][c] * 0.95]
    ok(not persi, '5: niente perso, ogni livello conserva i suoi minuti (%s)' % persi[:4])
    ok(not d['doppi'], '5: nessun ripasso doppio (%s)' % d['doppi'][:4])
    # la schermata del primo giorno dopo il de-load, a 360 px, con il piano ricalcolato
    pg.evaluate("d => { document.querySelectorAll('.avviso, .toast').forEach(x => x.remove()); vai('cal', 'giorno', daYmd(d)); }", d['fino'])
    pg.wait_for_selector('.gr-col .gr-ev')
    pg.evaluate("() => { const e = document.querySelector('.gr-col .gr-ev'); if (e) e.scrollIntoView({ block: 'start' }); }")
    pg.screenshot(path=os.path.join(os.environ.get('IMC_SCHERMATE', '/tmp'), 'u187-dopo-deload-360.png'))
    pg.evaluate("() => window.__annullaFatica()")
    dopo = pg.evaluate("() => JSON.stringify(Studio.pkPiani().find(p => p.id === 'ai-u187').giorni)")
    ok(dopo == prima, '6: «Annulla» rimette il piano di prima')
    # 7. annullato subito: il ricalcolo che arriva dopo non deve salvare
    # ricalcola avvolta per sapere quando ha finito davvero (il ricalcolo annullato non salva e non avvisa)
    pg.evaluate("""() => { window.__finiti = 0; const r = AdattaPiano.ricalcola;
      AdattaPiano.ricalcola = (...a) => r(...a).finally(() => { window.__finiti++; });
      window.__annullaFatica = PianiAI.controllaFatica(); window.__annullaFatica(); }""")
    pg.wait_for_function("() => window.__finiti === 1", timeout=10000)
    ok(pg.evaluate("() => JSON.stringify(Studio.pkPiani().find(p => p.id === 'ai-u187').giorni)") == prima, '7: annullato prima della fine del ricalcolo: il piano resta quello di prima')
    # 8. piano stretto: regge da oggi ma non dalla fine del de-load. Esame a 16 giorni: a 14 o meno il de-load non parte più (N185, riposo_automatico.py), fino al 02/01 qui erano 8
    c = pg.evaluate("""async () => { await caricaChunk('motore-piano.js', () => typeof MotorePiano !== 'undefined');
      const oggi = new Date(); oggi.setHours(0, 0, 0, 0); const k = d => ymd(d), dip = PianiAI.dipendenze({ usaAI: false, pid: 'ai-u187c', titolo: 'Stretto' });
      const v = { materiaCodice: 'C', archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: k(piuGiorni(oggi, 16)), livelloPartenza: 'da_zero', livelloObiettivo: 1, giorniFinale: 0,
        finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: '00:00', oraFine: '21:30' })), maxOreGiorno: 3, livelloIntensita: 2 };
      for (let m = 60; m <= 2400; m += 20) {
        const U = [1, 2, 3].map(i => ({ uid: 'C' + i, titolo: 'Cap ' + i, prereq: [], densita: 3, minutiBase: m, concettiChiave: [] }));
        const da = await Pianificatore.creaPiano(v, { ...dip, unita: U, adesso: '00:00' });
        if (!da.piano) return { errore: 'nessuna quantità regge da oggi ma non dal giorno +2', m };
        const dopo = await Pianificatore.creaPiano(v, { ...dip, unita: U, oggi: k(piuGiorni(oggi, 2)), adesso: undefined });
        if (!dopo.piano) { da.piano.unita = U; da.piano.vincoliAI = v; PianiAI.salvaPiano(da.piano); return { m, prima: JSON.stringify(Studio.pkPiani().find(p => p.id === 'ai-u187c')) }; }
      }
      return { errore: 'non trovato' }; }""")
    ok('errore' not in c, '8: piano stretto creato (%s min per capitolo)' % c.get('m'))
    if 'errore' not in c:
        pg.evaluate("() => { Studio.nascondiPiano('ai-u187', true); window.__annullaFatica = PianiAI.controllaFatica(); }")
        pg.wait_for_function("() => /niente de-load/.test(document.body.innerText)", timeout=10000)
        p8 = pg.evaluate("() => JSON.stringify(Studio.pkPiani().find(p => p.id === 'ai-u187c'))")
        ok(p8 == c['prima'], '8: critico dalla fine del de-load: piano intatto, avviso «niente de-load» con i rimedi')
    ok(not pagina_err, 'nessun errore in pagina (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
if err:
    print('FALLITI: %d' % len(err)); raise SystemExit(1)
print('TUTTO OK u187_deload: de-load con ricalcolo, ore e ordine rispettati, niente perso, annullabile')
