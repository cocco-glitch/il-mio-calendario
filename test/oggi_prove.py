"""26/12/2026 (6g.1.bt): Oggi nomina simulazioni, verifiche e revisioni del piano. Prima la tessera, l'Agenda di oggi e «Adesso» leggevano solo gli step: con un esame l'11/01,
l'8 (simulazione) si vedevano solo i ripassi e il 9 (90 minuti di revisione per piano) c'era scritto «niente oggi».
Orologio all'8 e al 9/01, con 1 e 3 piani, dati inventati, servizi spenti.
- P1 tessera, P2 Agenda (una riga ciascuna, prima dei promemoria, il tocco la apre), P3 «Adesso» ne nomina una sola e «Inizia» la apre;
- P4 simulazione fatta = il suo record: si conta e non si propone più; di un altro piano non vale; annullata, torna da fare;
- P5 revisione: senza simulazione, senza errori o già rivista ieri non si conta («0 su N» per sempre) e «Adesso» non la propone; finita davvero si segna da sé, chiusa a metà no;
- P7 quiz cumulativo della settimana finale: riga in Agenda, fuori dal conto e da «Adesso», ma la tessera non dice «niente oggi»; P8 «Inizia la giornata» elenca le stesse prove;
- P6 riposo, riserva, buffer e simili restano fuori; le prove dei giorni passati non sono «in ritardo»; a 360 px niente scorre di lato.
Uso: python3 test/oggi_prove.py [cartella per le foto]"""
import re, sys
from playwright.sync_api import sync_playwright
from comune import chiudi_rete, ruolo_url, servi
from comune_ricalcola import CREA

srv, BASE = servi(); err = []; FOTO = sys.argv[1] if len(sys.argv) > 1 else ''
def ok(c, m, x=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  ' + str(x)[:300]))
    if not c: err.append(m)
TRE = [('FIS', 'Fisiologia', 'ai-r1'), ('BIO', 'Biologia', 'ai-r2'), ('CHI', 'Chimica', 'ai-r3')]
MAT = "l => { for (const [c, n] of l) Stato.salva({ id: 'mat-' + c, type: 'materia', updatedAt: 0, codice: c, nome: n }); }"
VISTA = """() => ({ tessera: [...document.querySelectorAll('.og-tessera')].at(-1).innerText.replace(/\\s+/g, ' '), agenda: [...document.querySelectorAll('.ag-riga')].map(r => { const t = r.querySelector('.voce-titolo').textContent.trim(); return /^(✓ )?(Simulazione|Revisione|Verifica|Quiz cumulativo) · /.test(t) ? t + ' · ' + r.querySelector('.ag-ora').textContent : t; }),
  righe: [...document.querySelectorAll('.ag-riga')].map(r => Math.round(r.getBoundingClientRect().height)),
  adesso: (document.querySelector('.adesso-riassunto') || {}).title || '', bottone: document.querySelector('.studia-ora').textContent, durata: (document.querySelector('.adesso-testa') || {}).textContent || '', largo: document.documentElement.scrollWidth <= innerWidth })"""
SIM = "([piano, voce, data, errate, id]) => { Stato.salva({ id, type: 'simulazione', updatedAt: 0, data, ora: '10:00', fileId: 'app', nome: 'Sim', pct: 50, giuste: 1, totale: 2, minuti: 9, limite: 9, piano, voce, errate }); }"
FIN = "([pid, d]) => Studio.pkPiani().find(p => p.id === pid).giorni.flatMap(g => g.data === d ? g.voci : []).find(v => /~FIN~/.test(v.k)).k"

with sync_playwright() as pw:
    br = pw.chromium.launch()
    def pagina(n, giorno, ruolo='ospite'):
        c = br.new_context(viewport={'width': 360, 'height': 780}, device_scale_factor=2 if FOTO else 1, bypass_csp=True, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(c, forza=True)
        c.add_init_script("try { localStorage.setItem('imc-quiz-modo','neuro') } catch (e) {}"); pg = c.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        pg.clock.install(time='2026-12-14T09:00:00+01:00'); pg.goto(ruolo_url(BASE + 'index.html', ruolo)); pg.wait_for_selector('.tabbar'); pg.evaluate(MAT, [[c, m] for c, m, _ in TRE])
        for cod, nome, pid in TRE[:n]: pg.evaluate(CREA, [cod, nome, 6, 28, {'dataTarget': '2027-01-11', 'maxOreGiorno': 3}, pid])
        pg.clock.set_fixed_time(giorno + 'T09:00:00+01:00'); oggi(pg); return pg
    def oggi(pg):
        pg.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); UI.data = new Date(); vai('oggi'); }")
        pg.wait_for_function("() => { const r = document.querySelector('.card.adesso'); return !!r && !/…/.test(r.innerText) && !!document.querySelector('.agenda-oggi'); }")
    def vista(pg): oggi(pg); return pg.evaluate(VISTA)
    def conta(x): m = re.match(r'(\d+)/(\d+)', x['tessera']); return (int(m[1]), int(m[2])) if m else None

    for n in (1, 3):
        # ---------- 8/01: simulazione ----------
        pg = pagina(n, '2027-01-08'); passi = pg.evaluate("() => Studio.vociDelGiorno(oggi()).filter(x => !x.v.speciale).length"); x = vista(pg); nomi = ['Simulazione · %s · ' % m for _, m, _ in TRE[:n]]
        ok(conta(x) == (0, passi + n), '8/01, %d piani: la tessera conta %d prove oltre a %d step' % (n, n, passi), x['tessera'])
        prove = [a for a in x['agenda'] if a.startswith('Simulazione')]; ok(len(prove) == n and all(re.fullmatch(re.escape(m) + r'\d+ min', a) for m, a in zip(nomi, prove)), '8/01, %d piani: una riga ciascuna in Agenda' % n, x['agenda'])
        ok(re.match(r'Simulazione di Fisiologia, \d+ minuti\.', x['adesso']) and x['adesso'].count('Simulazione') == 1 and 'Inizia' in x['bottone'] and ' min' in x['durata'], '8/01, %d piani: «Adesso» ne nomina una' % n, x)
        pg.evaluate("() => { for (const [i, t] of ['Dispense', 'Tassa'].entries()) Stato.salva({ id: 't' + i, type: 'task', updatedAt: 0, titolo: t, priorita: 0, fatto: false, scadenza: ymd(piuGiorni(oggi(), -i)) }); }")
        y = vista(pg); ok(y['agenda'][:n] == prove and max(y['righe']) <= 58 and y['largo'] and len(y['agenda']) <= 4, '8/01, %d piani: prima dei promemoria, al più 4 righe, niente di lato' % n, y)
        if FOTO: pg.screenshot(path='%s/oggi_8gen_%d.png' % (FOTO, n))
        if n == 1:   # carte in scadenza: dopo la prova «Adesso» le nomina ancora
            pg.evaluate("() => { const m = Carte.nuovoMazzo('M'); Carte.riempi(m.id, [{ f: 'Uno', r: '1' }, { f: 'Due', r: '2' }, { f: 'Tre', r: '3' }]); for (const c of Carte.carteDi(m.id)) Stato.salva({ id: 'mem-cr-' + c.id, type: 'memoria', updatedAt: 0, er: 'carta:' + c.id, d: 5, s: 3, due: '2027-01-08', ultimo: '2027-01-04', log: [] }); }"); y = vista(pg)
            ok(re.fullmatch(r'Simulazione di Fisiologia, 120 minuti\. Poi: 3 carte\.', y['adesso']), '8/01: «Adesso» dice anche che cosa viene dopo', y['adesso'])
        aperti = []
        for dove in ('.agenda-oggi .voce-lista', '.studia-ora'):
            oggi(pg); pg.locator(dove).first.click()
            try: pg.wait_for_selector('.foglio >> text=Inizia la simulazione', timeout=6000); aperti.append(1)
            except Exception: aperti.append(0)
        ok(aperti == [1, 1], '8/01, %d piani: il tocco in Agenda e «Inizia» aprono la simulazione' % n, aperti)
        # fatta
        k = pg.evaluate(FIN, ['ai-r1', '2027-01-08']); pg.evaluate(SIM, ['altro', k, '2027-01-08', [], 'sim-x']); y = vista(pg); pg.evaluate(SIM, ['ai-r1', k, '2027-01-08', [['s', 'd']], 'sim-1']); z = vista(pg)
        ok(conta(y) == (0, passi + n) and conta(z) == (1, passi + n), '8/01, %d piani: fatta conta 1, di un altro piano no' % n, (y['tessera'], z['tessera']))
        ok('Fisiologia, ' not in z['adesso'] and (n == 1 or 'Simulazione di Biologia' in z['adesso']) and not any(a.startswith('Simulazione · Fisiologia') for a in z['agenda']), '8/01, %d piani: fatta, «Adesso» passa oltre' % n, z)
        pg.evaluate("() => Stato.elimina('sim-1')"); y = vista(pg); ok(conta(y) == (0, passi + n) and 'Simulazione di Fisiologia' in y['adesso'], '8/01, %d piani: annullata, torna da fare' % n, y); pg.context.close()

        # ---------- 9/01: revisione ----------
        pg = pagina(n, '2027-01-09'); passi = pg.evaluate("() => Studio.vociDelGiorno(oggi()).filter(x => !x.v.speciale).length"); base = (0, passi) if passi else None; rit = pg.evaluate("() => Studio.inRitardo().filter(v => v.speciale).length"); x = vista(pg)
        ok(sum(a.startswith('Revisione · ') for a in x['agenda']) == n and conta(x) == base and 'Revisione' not in x['adesso'] and not rit, '9/01, %d piani: senza simulazione la revisione è in Agenda ma non si conta né si propone' % n, x)
        for i, (_, _, pid) in enumerate(TRE[:n]): pg.evaluate(SIM, [pid, pg.evaluate(FIN, [pid, '2027-01-08']), '2027-01-08', [['s', 'd']], 'sim-%d' % i])
        y = vista(pg); ok(conta(y) == (0, passi + n) and re.match(r'Revisione degli errori di Fisiologia, \d+ minuti\.', y['adesso']), '9/01, %d piani: con gli errori di ieri si conta e «Adesso» la nomina' % n, y)
        if FOTO: pg.screenshot(path='%s/oggi_9gen_%d.png' % (FOTO, n))
        esiti = []
        for campo in ({'rivista': {'g': '2027-01-09'}}, {'rivista': {'g': '2027-01-08'}}, {'errate': []}):
            pg.evaluate("c => Stato.salva({ ...Stato.prendi('sim-0'), rivista: undefined, errate: [['s', 'd']], ...c })", campo); y = vista(pg); esiti.append((conta(y), 'errori di Fisiologia' in y['adesso']))
        ok(esiti == [((1, passi + n), False)] + [((0, passi + n - 1) if passi + n - 1 else None, False)] * 2, '9/01, %d piani: rivista oggi conta 1; rivista ieri o senza errori non si conta' % n, esiti); pg.context.close()

    # ---------- P7: quiz cumulativo, 7/01; P8: «Inizia la giornata» ----------
    MATTINO = "() => { conRituali(R => R.apriMattino()); }"
    def mattino(pg):
        oggi(pg); pg.evaluate(MATTINO); pg.wait_for_selector('.foglio >> text=Dal piano oggi'); return pg.locator('.foglio .modulo').last.inner_text().split('Dal piano oggi')[-1].replace('\n', ' ')
    pg = pagina(3, '2027-01-07'); x = vista(pg); ok([a for a in x['agenda'] if 'cumulativo' in a] == ['Quiz cumulativo · %s · 90 min' % m for _, m, _ in TRE] and x['largo'], '7/01: il quiz cumulativo ha la sua riga in Agenda', x)
    ok(x['tessera'].startswith('3 in programma') and 'umulativo' not in x['adesso'], '7/01: la tessera dice «3 in programma», mai «niente oggi»; «Adesso» non lo propone', x)
    if FOTO: pg.screenshot(path='%s/oggi_7gen_3.png' % FOTO)
    try: pg.locator('.agenda-oggi .voce-lista').first.click(timeout=4000); pg.wait_for_function("() => UI.scheda === 'studio'", timeout=4000); dove = pg.evaluate("() => UI.studioPiano")
    except Exception as e: dove = str(e)[:60]
    ok(dove == 'ai-r1', '7/01: il tocco apre il suo piano', dove)
    m = mattino(pg); ok(all('Quiz cumulativo · ' + n in m for _, n, _ in TRE) and 'Niente di nuovo' not in m, '7/01: «Inizia la giornata» elenca il quiz cumulativo', m); pg.context.close()
    pg = pagina(3, '2027-01-08'); m = mattino(pg); ok(all('Simulazione · %s 120 min' % n in m for _, n, _ in TRE) and 'Niente di nuovo' not in m and 'Sposta a domani' not in m, '8/01: «Inizia la giornata» elenca le tre simulazioni', m)
    if FOTO: pg.screenshot(path='%s/mattino_8gen_3.png' % FOTO)
    pg.evaluate(SIM, ['ai-r1', pg.evaluate(FIN, ['ai-r1', '2027-01-08']), '2027-01-08', [], 'sim-m']); m = mattino(pg); ok('Fisiologia' not in m and 'Simulazione · Biologia' in m, '8/01: quella fatta non c’è più', m); pg.context.close()

    # ---------- P6: le voci che non sono prove ----------
    pg = pagina(1, '2027-01-05'); fuori = pg.evaluate("""() => { const p = Studio.pkPiani().find(p => p.id === 'ai-r1'), g = p.giorni.find(g => g.data === ymd(oggi())) || p.giorni[0]; g.data = ymd(oggi()); g.voci = [['RISERVA-1', '🛟 Riserva'], ['RIPOSO', '😌 Riposo'], ['FIS~r1~BUF~1', '🧩 Buffer'],
      ['FIS~r1~DELOAD~1', '🛌 De-load'], ['FIS~r1~DIP~1', '🃏 Dip'], ['FIS~r1~OFF~1', '🃏 Offloading']].map(([k, t]) => ({ k, t, min: 30, speciale: true })); Stato.salva({ id: 'x', type: 'nota', updatedAt: 0, testo: 'x' }); return Studio.vociDelGiorno(oggi()).length; }""")
    x = vista(pg); ok(fuori == 6 and conta(x) is None and not x['agenda'], 'riposo, riserva, buffer, de-load, dip e offloading restano fuori', (fuori, x)); pg.context.close()

    # ---------- P5: il giro vero ----------
    pg = pagina(1, '2027-01-09', 'owner'); pg.wait_for_function("() => Studio.pkStep().length >= 3")
    errate = pg.evaluate("async () => { const B = await Banca.carica(3); for (const sk of Object.keys(B.schede)) { const l = trovaScheda(sk) ? B.domande.filter(d => d.sk === sk && d.t === 'mcq').slice(0, 2) : []; if (l.length === 2) return l.map(d => [sk, d.id]); } return []; }")
    pg.evaluate(SIM, ['ai-r1', pg.evaluate(FIN, ['ai-r1', '2027-01-08']), '2027-01-08', errate, 'sim-0']); RIV = "() => Stato.prendi('sim-0').rivista || ''"
    def rispondi():
        pg.click('.qz-cert [data-cert="2"]'); pg.locator('.qz-opz-b:not([data-seq])').first.click(); pg.wait_for_selector('#qz-why')
    oggi(pg); pg.locator('.studia-ora').click()
    try: pg.wait_for_selector('.qz-domanda', timeout=10000); aperta = 'Revisione degli errori' in pg.text_content('.qz-occhiello') and len(errate) == 2
    except Exception: aperta = False
    ok(aperta, '«Inizia» del 9/01 apre gli errori della simulazione', errate)
    if not aperta: print('ERRORI: %d' % len(err)); sys.exit(1)
    ok(pg.evaluate(RIV) == '', 'aperta e non finita: non è fatta'); rispondi(); pg.click('[data-az=avanti]'); pg.wait_for_function("() => !document.querySelector('#qz-why')"); rispondi(); ok(pg.evaluate(RIV) == '', 'ultima risposta data, giro non ancora chiuso: non è fatta'); pg.click('[data-az=avanti]')
    pg.wait_for_function("() => (Stato.prendi('sim-0').rivista || {}).g === '2027-01-09'", timeout=8000)
    x = vista(pg); k = pg.evaluate(FIN, ['ai-r1', '2027-01-09']); ok(pg.evaluate(RIV) == {'g': '2027-01-09', 'k': k} and conta(x) == (1, 1) and 'Revisione' not in x['adesso'], 'finito il giro la revisione si segna da sé, con la sua voce', x)
    pg.clock.set_fixed_time('2027-01-10T09:00:00+01:00'); ok(pg.evaluate("k => { const p = Studio.pkPiani().find(p => p.id === 'ai-r1'); return Studio.svolta(p.giorni.flatMap(g => g.voci).find(v => v.k === k), p); }", k) == '2027-01-09', 'il giorno dopo la voce risulta svolta il 9')
    br.close()
srv.shutdown(); print('TUTTO OK' if not err else 'ERRORI: %d' % len(err)); sys.exit(1 if err else 0)
