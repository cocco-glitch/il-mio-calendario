"""24/12/2026, sistema «piano» (1.4): righe dell'audit provate solo a mano, ora fissate. 360 px, servizi spenti, dati inventati (IT e EN).
- 13 obiettivo 1–4 e partenza: ogni livello aggiunge ore e tipo di lavoro; «Ripasso» e «Raffinamento» ne chiedono meno di «Da zero»;
- 17 un impegno aggiunto dopo la creazione: «Ricalcola» lo evita, e gli altri giorni restano pieni;
- 22 «Ricalcola» alle 20:40: niente prima di adesso; 23 il giorno in cui cambia l'ora: nessuna voce sovrapposta né fuori dagli orari;
- 25 «Da fare» e il suo «Annulla»; 26 «Mostra gli altri»; 27 taglio 5, poi 4, poi più ore: resta l'ultima scelta;
- 29 data, 30 giorni, orari, sera e intensità cambiati nel foglio: il piano salvato li rispetta; 31 «Ordine» con più piani cambia solo il piano aperto.
Uso: python3 test/piano_foglio.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, conferma_ricalcolo
from comune_ricalcola import GIORNI, strumenti

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
err = []
BIO, CHI = ('BIO', 'Biologia', 16, 19, 'ai-r1'), ('ECO', 'Economics', 12, 33, 'ai-r2')
# voci da fare con orario, dal più vicino: [data, inizio in minuti, fine in minuti, tipo, ripasso]
VOCI = """id => { const p = Studio.pkPiani().find(x => x.id === id), l = []; for (const g of p.giorni) if (g.data >= ymd(oggi())) for (const v of g.voci) { if (!v.ora || !v.min || Studio.stepFatto(v.k, p)) continue;
  const m = +v.ora.slice(0, 2) * 60 + +v.ora.slice(3); l.push([g.data, m, m + v.min, v.livelloCognitivo || 0, !!v.isRipassoFSRS]); } return l; }"""
CONTO = """async ([part, ob]) => { const U = Array.from({ length: 8 }, (_, i) => ({ uid: 'U' + i, titolo: 'T' + i, prereq: [], densita: 3, minutiBase: 160, concettiChiave: [] })), v = { ...P().vincoliAI, gradino: undefined, livelloPartenza: part, livelloObiettivo: ob };
  const r = await Pianificatore.creaPiano(v, { ...PianiAI.dipendenze({ usaAI: false, unita: U, pid: 'ai-z', titolo: 'z' }), occupato: async () => [] }); return { ore: Math.round(r.fatt.oreNecessarie * 10) / 10, tipi: [...new Set((r.piano ? r.piano.giorni : []).flatMap(g => g.voci).filter(v => v.livelloCognitivo && !v.isRipassoFSRS).flatMap(v => Pianificatore.livelliVoce(r.piano.vincoliAI, v.livelloCognitivo, { f: v.livelloFino, s: v.senza2 })))].sort() }; }"""

with sync_playwright() as pw:
    br = pw.chromium.launch(); ok, pagina, piani, apri, num, cambia, fascia, foto = strumenti(br, BASE, err)
    V = lambda pg, pid='ai-r1': pg.evaluate(VOCI, pid)
    vinc = lambda pg, pid='ai-r1': pg.evaluate("id => Studio.pkPiani().find(p => p.id === id).vincoliAI", pid)
    def avanzate(pg): pg.locator('.ric .pai-indice summary').click()
    def orologio(pg, t): pg.clock.set_fixed_time(t); pg.clock.resume()

    # 13
    ctx, pg = pagina(); piani(pg, [BIO]); ob = [pg.evaluate(CONTO, ['da_zero', i]) for i in (1, 2, 3, 4)]; pa = [pg.evaluate(CONTO, [x, 4])['ore'] for x in ('da_zero', 'ripasso', 'raffinamento')]
    ok(all(a['ore'] < b['ore'] and set(a['tipi']) < set(b['tipi']) for a, b in zip(ob, ob[1:])), '13 obiettivo 1–4: ogni livello aggiunge ore e tipo di lavoro (%s)' % ob)
    ok(pa[0] > pa[1] > pa[2] > 0, '13 partenza: da zero %s h, ripasso %s, raffinamento %s' % tuple(pa))

    # 17
    prima = V(pg); g = next(x[0] for x in prima if x[0] > '2026-12-23' and x[1] < 13 * 60)
    pg.evaluate("g => Stato.salva({ id: 'ev-1', type: 'evento', updatedAt: 0, titolo: 'Tirocinio', inizio: g + 'T08:00', fine: g + 'T13:00' }, true)", g); apri(pg); conferma_ricalcolo(pg); dopo = V(pg); del_g = [x for x in dopo if x[0] == g]
    ok(any(x[0] == g and x[1] < 780 for x in prima) and del_g and all(x[1] >= 780 for x in del_g), '17 impegno dalle 8 alle 13 aggiunto dopo: quel giorno si studia dalle 13 in poi (%s)' % del_g[:3])
    ok(any(x[0] != g and x[1] < 780 for x in dopo) and pg.evaluate(GIORNI)['sopra'] == 0, '17 gli altri giorni usano ancora la mattina, nessuna voce sovrapposta'); ctx.close()

    # 22 e 23 (in Italia l'ora cambia domenica 28 marzo 2027)
    ctx, pg = pagina(); piani(pg, [BIO]); orologio(pg, '2026-12-23T20:40:00+01:00'); apri(pg); conferma_ricalcolo(pg); v = V(pg); o = [x for x in v if x[0] == '2026-12-23']
    ok(v and all(x[1] >= 1240 for x in o) and pg.evaluate(GIORNI)['sopra'] == 0, '22 «Ricalcola» alle 20:40: niente prima delle 20:40 (oggi %s), domani si comincia (%s)' % (o, v[0][:2])); ctx.close()
    ctx, pg = pagina(); orologio(pg, '2027-03-26T07:00:00+01:00'); piani(pg, [BIO]); apri(pg); conferma_ricalcolo(pg); v = V(pg); d = [x for x in v if x[0] == '2027-03-28']; date = sorted({x[0] for x in v})
    ok(d and all(480 <= x[1] and x[2] <= 1260 for x in v) and pg.evaluate(GIORNI)['sopra'] == 0 and date[:4] == ['2027-03-26', '2027-03-27', '2027-03-28', '2027-03-29'], '23 cambio dell’ora: il 28 marzo ha le sue voci (%d), nessun giorno saltato o doppio (%s)' % (len(d), date[:4])); ctx.close()

    # 25, 26, 27
    ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', 30, 40, 'ai-r1')]); pg.evaluate("() => { for (let i = 1; i <= 25; i++) for (const v of V('U' + i, 1)) Studio.segna('step-' + v.k, { fatta: true }); }"); prima = pg.evaluate("() => JSON.stringify(P())"); apri(pg); n = num(pg)
    ok(n[0] == 25, '26 il foglio conta 25 argomenti già fatti (%s)' % n); pg.locator('[data-ric=fatti] summary').click(); righe = pg.locator('[data-ric=fatti] .ric-arg'); a = righe.count(); pg.get_by_role('button', name='Mostra gli altri 5').click(); b = righe.count(); ok((a, b) == (20, 25), '26 «Mostra gli altri 5»: da %d a %d righe' % (a, b))
    nome = righe.first.locator('b').inner_text(); cambia(pg, lambda: pg.get_by_role('button', name='Rimetti da fare: ' + nome, exact=True).click()); m = num(pg); t = pg.locator('[data-ric=fatti]').inner_text()
    ok(m[0] == 24 and m[1] == n[1] + 1 and 'Rimesso da fare' in t, '25 «Da fare»: %s → %s, e la riga lo dice' % (n, m)); cambia(pg, lambda: pg.get_by_role('button', name='Lascia come fatto: ' + nome, exact=True).click())
    ok(num(pg) == n and 'Rimesso da fare' not in pg.locator('[data-ric=fatti]').inner_text(), '25 «Annulla» rimette i numeri di prima (%s)' % num(pg)); ok(pg.evaluate("() => JSON.stringify(P())") == prima, '25 finché non si conferma il piano non cambia'); ctx.close()
    ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', 26, 12, 'ai-r1')], {'maxOreGiorno': 3}); apri(pg); f = num(pg)[2]; ok(f > 0, '27 con 3 ore non ci sta tutto (%d fuori)' % f)
    S = lambda g: pg.locator('.pai-gradino[data-g="%d"]' % g); scelti = lambda: pg.locator('.pai-gradino[aria-pressed=true]').evaluate_all('l => l.map(x => +x.dataset.g)')
    S(5).click(); a = scelti(); S(4).click(); b = scelti(); ok(a == [5] and b == [4], '27 taglio 5 poi 4: ne resta scelto uno solo (%s, %s)' % (a, b)); conferma_ricalcolo(pg); p = pg.evaluate("() => ({ g: P().gradino && P().gradino.g, v: P().vincoliAI.gradino, o: P().vincoliAI.maxOreGiorno })"); ok(p == {'g': 4, 'v': 4, 'o': 3}, '27 salvato il taglio 4 (%s)' % p)
    apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('10')); r = num(pg); conferma_ricalcolo(pg); p = pg.evaluate("() => ({ g: P().gradino ? P().gradino.g : 0, o: P().vincoliAI.maxOreGiorno, f: (P().unitaFuori || []).length, l: (P().lezioniFuori || []).length })")
    ok(r[2] == 0 and p == {'g': 0, 'o': 10, 'f': 0, 'l': 0}, '27 poi 10 ore: tutto dentro e il taglio è tolto (%s, %s)' % (r, p)); ctx.close()

    # 29 e 30, una alla volta sullo stesso piano
    ctx, pg = pagina(); piani(pg, [BIO]); pg.evaluate("() => { const p = JSON.parse(JSON.stringify(P())); p.titolo = PianiAI.titolo('BIO', p.vincoliAI.dataTarget); PianiAI.salvaPiano(p); }"); apri(pg); cambia(pg, lambda: pg.locator('.ric-piano input').fill('2027-01-25')); conferma_ricalcolo(pg); v = V(pg)
    ok(vinc(pg)['dataTarget'] == '2027-01-25' and '2027-01-11' < v[-1][0] < '2027-01-25' and pg.evaluate("() => P().titolo") .endswith('25 gen'), '29 data nuova: il piano arriva fino al %s, prima del 25 gennaio, e il titolo la segue (%s)' % (v[-1][0], pg.evaluate("() => P().titolo")))
    from datetime import date
    apri(pg); avanzate(pg); via = pg.locator('.ric .pai-indice input[type=checkbox][value="6"], .ric .pai-indice input[type=checkbox][value="0"]'); cambia(pg, lambda: [x.uncheck() for x in via.all()]); conferma_ricalcolo(pg); v = V(pg); w = {date.fromisoformat(x[0]).weekday() for x in v}; ok(v and not w & {5, 6} and len(w) == 5, '30 senza sabato e domenica: voci solo nei giorni %s' % sorted(w))
    apri(pg); avanzate(pg)
    def orari(): pg.get_by_label('Alle', exact=True).fill('20:00'); pg.get_by_label('Dalle', exact=True).fill('14:00')
    cambia(pg, orari); conferma_ricalcolo(pg); v = V(pg); ok(v and all(x[1] >= 840 and x[2] <= 1200 for x in v), '30 dalle 14 alle 20: tutte le voci fra %d:%02d e %d:%02d' % (*divmod(min(x[1] for x in v), 60), *divmod(max(x[2] for x in v), 60)))
    apri(pg); avanzate(pg)
    def tardi(): pg.get_by_label('Dalle', exact=True).fill('19:00'); pg.get_by_label('Alle', exact=True).fill('23:30')
    cambia(pg, tardi); conferma_ricalcolo(pg); v = V(pg); ok(v and max(x[2] for x in v) <= 1290, '30 dalle 19 alle 23:30 senza permesso: si ferma alle 21:30 (%d′)' % max(x[2] for x in v))
    apri(pg); avanzate(pg); cambia(pg, lambda: pg.locator('.ric .pai-sera input').check()); conferma_ricalcolo(pg); v = V(pg); ok(1290 < max(x[2] for x in v) <= 1410 and vinc(pg).get('limiteSera') == '23:30', '30 con «Studia fino alle 23:30»: l’ultima finisce a %d′, il limite è salvato' % max(x[2] for x in v))
    apri(pg); avanzate(pg); cambia(pg, lambda: pg.get_by_label('Intensità').select_option('1')); o = pg.get_by_label('Ore al giorno').input_value(); conferma_ricalcolo(pg); g = pg.evaluate(GIORNI); x = vinc(pg)
    ok(x['livelloIntensita'] == 1 and x['maxOreGiorno'] <= 3 and g['max'] <= x['maxOreGiorno'] * 60 + 2, '30 intensità 1: ore scese a %s, al massimo %d′ in un giorno' % (o, g['max'])); ctx.close()

    # 31
    ctx, pg = pagina(); piani(pg, [BIO, CHI], {'logica': 'argomento'}); apri(pg); avanzate(pg); cambia(pg, lambda: pg.get_by_label('Ordine dei materiali').select_option('corso')); conferma_ricalcolo(pg)
    a, b = vinc(pg).get('logica'), vinc(pg, 'ai-r2').get('logica'); ok((a, b) == ('corso', 'argomento'), '31 «Ordine» con due piani: cambia quello aperto (%s), non l’altro (%s)' % (a, b))
    u = pg.evaluate("() => { const l = []; for (const v of Studio.pkPiani().find(p => p.id === 'ai-r1').giorni.flatMap(g => g.voci)) if (v.livelloCognitivo === 1 && !v.isRipassoFSRS && !l.includes(v.uid)) l.push(v.uid); return l; }"); ok(u == ['U%d' % i for i in range(1, 17)], '31 «Ordine del corso»: le 16 lezioni vanno in fila (%s…)' % u[:4]); ctx.close()
    ctx, pg = pagina(); piani(pg, [BIO, CHI], {'logica': 'corso'})
    pg.evaluate("""() => { window.__ai = 0; Dominio.senzaAI = () => false; IA.testo = async m => { __ai++; const u = [...new Set([...m.map(x => x.content).join('\\n').matchAll(/^(U\\d+) \\|/gm)].map(x => x[1]))];
      return { testo: ['A1=Uno', 'A2=Due', 'A3=Tre', ...u.map((x, i) => x + '|3|0|0|A' + (i % 3 + 1) + '|-|concetto ' + x), 'FINE'].join('\\n') }; }; }""")
    ARG = "id => { const p = Studio.pkPiani().find(p => p.id === id); return p.unita.concat(p.unitaFuori || []).filter(u => u.arg).length; }"; apri(pg); avanzate(pg); cambia(pg, lambda: pg.get_by_label('Ordine dei materiali').select_option('argomento')); conferma_ricalcolo(pg); r = [[vinc(pg, i).get('logica'), pg.evaluate(ARG, i)] for i in ('ai-r1', 'ai-r2')]; n = pg.evaluate("() => __ai")
    ok(r == [['argomento', 16], ['corso', 0]] and n == 1, '31 «Per argomento» con l’AI e due piani: etichette e ordine solo per quello aperto (%s), %d chiamata' % (r, n)); ctx.close()
    br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
