"""Allineamento 1 (08/12, dopo U-019): due piani AI attivi si sovrapponevano. Il pianificatore vedeva gli impegni dell'app e di
Google, non le sessioni degli altri piani AI (`minutiAltriPiani` li salta, l'occupato non li conteneva).
Controlli (360 px, owner, 0 token, nessuna rete):
1. piano A (Chimica) e poi piano B (Fisica) con le stesse finestre: nessuna sessione di B sopra una di A;
2. «Ricalcola da oggi» di A: A non si scansa da sé (ha ancora sessioni, non diventa critico) e non va sopra B;
3. nella griglia del primo giorno con entrambi, nessun riquadro sopra un altro;
4. due ricalcoli di fila di A danno gli stessi orari da domani (A non vede le proprie sessioni come impegni). Creazione → primo
   ricalcolo: la differenza annotata l'08/12 (48' → 30') era la gara con i piani del sito, corretta il 09/12 (`piano_ricalcola_avvio`);
5. una sessione di A spostata a mano conta alla data nuova: un piano C nuovo non ci va sopra;
6. l'anticipo dopo un'illusione (dopoQuiz, allineamento 3) non va sopra un impegno dell'app."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, BASE = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

SOPRA = """([a, b]) => { const P = Studio.pkPiani(), A = P.find(p => p.id === a), B = P.find(p => p.id === b), iv = p => p.giorni.flatMap(g => g.voci.filter(v => v.ora && v.min)
    .map(v => { const s = daDt(Studio.dataVoce(v, g, p.id) + 'T' + v.ora); return [s, new Date(+s + v.min * 6e4), g.data + ' ' + v.ora]; }));
  const ia = iv(A), ib = iv(B), out = [];
  for (const x of ib) for (const y of ia) if (x[0] < y[1] && x[1] > y[0]) out.push(x[2] + ' su ' + y[2]);
  return { a: ia.length, b: ib.length, sopra: out }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    # orologio fisso (08/12): con l'ora reale, di sera le finestre 09-20 non lasciano posto all'anticipo del punto 6 e il test diventava rosso
    pg.clock.install(time='2026-12-08T10:00:00+01:00')
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    r = pg.evaluate("""async () => {
      const oggi = new Date(); oggi.setHours(0, 0, 0, 0); const k = d => ymd(d);
      const crea = async (id, mat) => { await caricaChunk('motore-piano.js', () => typeof MotorePiano !== 'undefined');
        const U = [1, 2, 3, 4].map(i => ({ uid: mat + i, titolo: mat + ' ' + i, prereq: i > 1 ? [mat + (i - 1)] : [], densita: 3, minutiBase: 120, concettiChiave: [] }));
        const v = { materiaCodice: mat, archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: k(piuGiorni(oggi, 21)), livelloPartenza: 'da_zero', livelloObiettivo: 4,
          finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: '09:00', oraFine: '20:00' })), maxOreGiorno: 3 };
        const x = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, unita: U, pid: id, titolo: 'Piano ' + mat }));
        if (!x.piano) return x.fatt.stato;
        x.piano.unita = U; x.piano.vincoliAI = v; PianiAI.salvaPiano(x.piano); return '';
      };
      return (await crea('ai-chi', 'C')) || (await crea('ai-fis', 'F')) || 'ok';
    }""")
    ok(r == 'ok', '1: due piani creati (%s)' % r)
    s1 = pg.evaluate(SOPRA, ['ai-chi', 'ai-fis'])
    ok(s1['a'] > 0 and s1['b'] > 0, '1: sessioni con orario: Chimica %d, Fisica %d' % (s1['a'], s1['b']))
    ok(not s1['sopra'], '1: nessuna sessione di Fisica sopra Chimica (%d: %s)' % (len(s1['sopra']), s1['sopra'][:3]))
    # 2. ricalcolo di A
    esito = pg.evaluate("""async () => { await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined');
      return AdattaPiano.ricalcola(Studio.pkPiani().find(p => p.id === 'ai-chi')); }""")
    s2 = pg.evaluate(SOPRA, ['ai-fis', 'ai-chi'])
    ok(esito is True and s2['b'] > 0, '2: «Ricalcola» di Chimica riuscito, %d sessioni (non si scansa da sé)' % s2['b'])
    ok(not s2['sopra'], '2: dopo il ricalcolo Chimica non va sopra Fisica (%s)' % s2['sopra'][:3])
    ORE = "id => Studio.pkPiani().find(p => p.id === id).giorni.filter(g => g.data > ymd(new Date())).flatMap(g => g.voci.filter(v => v.ora).map(v => g.data + ' ' + v.ora + ' ' + v.min)).sort()"
    uno = pg.evaluate(ORE, 'ai-chi')
    pg.evaluate("() => AdattaPiano.ricalcola(Studio.pkPiani().find(p => p.id === 'ai-chi'))")
    due = pg.evaluate(ORE, 'ai-chi')
    ok(uno == due and len(uno) > 0, '4: due ricalcoli di fila, stessi orari da domani (%d e %d sessioni)' % (len(uno), len(due)))
    # 5. sessione di A spostata al giorno dell'esame (lì A e B non hanno niente), poi piano C con la data un giorno dopo
    m = pg.evaluate("""async () => { await caricaChunk('motore-piano.js', () => typeof MotorePiano !== 'undefined'); const A = Studio.pkPiani().find(p => p.id === 'ai-chi'), g = A.giorni.find(g => g.data > ymd(new Date()) && g.voci.some(v => v.ora && !v.speciale));
      const v = g.voci.find(v => v.ora && !v.speciale), dest = A.vincoliAI.dataTarget; Studio.sposta(v.k, dest, 'ai-chi');
      const U = [1, 2, 3].map(i => ({ uid: 'B' + i, titolo: 'Bio ' + i, prereq: [], densita: 3, minutiBase: 90, concettiChiave: [] }));
      const vv = { ...A.vincoliAI, materiaCodice: 'B', dataTarget: ymd(piuGiorni(daYmd(dest), 1)) };
      const x = await Pianificatore.creaPiano(vv, PianiAI.dipendenze({ usaAI: false, unita: U, pid: 'ai-bio', titolo: 'Piano B' }));
      if (!x.piano) return { errore: x.fatt.stato }; x.piano.unita = U; x.piano.vincoliAI = vv; PianiAI.salvaPiano(x.piano);
      const occ = await PianiAI.dipendenze({ usaAI: false, pid: 'ai-fis' }).occupato(dest, dest);
      return { dest, ora: v.ora, visto: occ.some(o => o.inizio === dest + 'T' + v.ora) }; }""")
    ok('errore' not in m, '5: sessione di Chimica spostata al %s ore %s, piano C creato' % (m.get('dest'), m.get('ora')))
    ok(m.get('visto'), '5: l\'occupato visto da un altro piano ha la sessione spostata alla data nuova (%s)' % m.get('visto'))
    s5 = pg.evaluate(SOPRA, ['ai-chi', 'ai-bio'])
    ok(not s5['sopra'], '5: il piano C non va sopra la sessione spostata né sopra Chimica (%s)' % s5['sopra'][:3])
    # 6. anticipo dopo un'illusione con un impegno dell'app dove l'attività andrebbe
    h = pg.evaluate("""() => { const A = Studio.pkPiani().find(p => p.id === 'ai-chi'), oggi = ymd(new Date());
      const r = Pianificatore.hookIpercorrezione(A, { oggi, sk: 'C-3.1.1-1', caso: 'illusione_competenza', materia: 'C' });
      if (!r) return { errore: 'nessun anticipo possibile nemmeno senza impegni' };
      const v = r.piano.giorni.find(g => g.data === r.a).voci.find(v => v.k === r.k), i = daDt(r.a + 'T' + v.ora), f = new Date(+i + v.min * 6e4);
      Stato.salva({ id: 'imp-a3', type: 'evento', updatedAt: 0, titolo: 'Visita', inizio: dtStr(i), fine: dtStr(f), tuttoIlGiorno: false });
      PianiAI.dopoQuiz('C-3.1.1-1', 'illusione_competenza');
      const B = Studio.pkPiani().find(p => p.id === 'ai-chi'), sopra = [];
      for (const g of B.giorni) for (const x of g.voci) { if (!x.ora || x.speciale) continue; const s = daDt(Studio.dataVoce(x, g, 'ai-chi') + 'T' + x.ora), e = new Date(+s + x.min * 6e4); if (s < f && e > i) sopra.push(g.data + ' ' + x.ora); }
      return { a: r.a, ora: v.ora, sopra }; }""")
    ok('errore' not in h, '6: senza impegni l\'anticipo andrebbe al %s ore %s (%s)' % (h.get('a'), h.get('ora'), h.get('errore', 'ok')))
    ok(not h.get('sopra'), '6: con la «Visita» lì, dopoQuiz non mette niente sopra l\'impegno (%s)' % h.get('sopra'))
    # 3. griglia
    g = pg.evaluate("""() => { const d = Studio.pkPiani().find(p => p.id === 'ai-fis').giorni.find(g => g.voci.some(v => v.ora)).data; vai('cal', 'giorno', daYmd(d)); return d; }""")
    pg.wait_for_selector('.gr-col .gr-ev')
    sov = pg.evaluate("""() => { const r = Array.from(document.querySelectorAll('.gr-col .gr-ev')).map(e => e.getBoundingClientRect()), out = [];
      for (let i = 0; i < r.length; i++) for (let j = i + 1; j < r.length; j++) { const a = r[i], b = r[j];
        if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1) out.push(i + '/' + j); }
      return { n: r.length, out }; }""")
    ok(sov['n'] > 1 and not sov['out'], '3: griglia del %s, %d riquadri, nessuno sopra un altro (%s)' % (g, sov['n'], sov['out'][:3]))
    pg.screenshot(path=os.path.join(os.environ.get('IMC_SCHERMATE', '/tmp'), 'allinea1-giorno-360.png'))
    ok(not pagina_err, 'nessun errore in pagina (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
if err:
    print('FALLITI: %d' % len(err)); raise SystemExit(1)
print('TUTTO OK allinea_piani_ai: due piani AI senza sovrapposizioni, anche dopo il ricalcolo')
