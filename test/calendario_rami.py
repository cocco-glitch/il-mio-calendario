"""N59 (26/12/2026, sì dell'utente: «togli l'Agenda dal Calendario», «vanno bene i puntini»): il Calendario a mappa (07-rami6calendario.ts), dietro l'interruttore. Dati finti: due piani, un esame, impegni di ogni tipo.
- C1 spento: le quattro viste di sempre, Agenda compresa, e il pezzo nuovo non si chiede; C2 acceso: Mese, Settimana, Da fare, un solo «＋» in testata;
- C3 ogni giorno, da dicembre ad aprile: gli impegni del giorno aperto sono quelli del Calendario di oggi, per identificativo; puntini = al massimo tre, a voce il numero vero; lo studio non è fra gli impegni;
- C4 l'anello è quello di Studio, giorno per giorno; un giorno senza voci non ha anello; l'esame è un quadrato, coi puntini se c'è altro;
- C5 casi scritti a mano: più giorni, tutto il giorno, a cavallo della mezzanotte, cambio dell'ora, ripetuto, mese da 4, 5 e 6 righe, categoria nascosta;
- C6 si scende e si torna: Studio apre la giornata a mappa e si risale sul giorno che si guardava; un giorno chiesto da fuori chiude i rami aperti;
- C7 Settimana: sette giorni, uno aperto per volta, con le righe di sempre; C8 Da fare: scaduti, oggi, prossimi, senza data, fatti; si aggiunge e si spunta;
- C9 frecce, dito, vai a una data, torna a oggi; tenendo premuto un giorno e la voce della barra non c'è più «Agenda»; chi la chiede arriva al Mese;
- C10 «Vedi a ore»: la griglia di sempre, giorno e settimana, l'evento si trascina e si allunga come oggi; C11 aprire e girare non scrive niente; «Vista iniziale» salvata resta com'è;
- C14 un conto solo dello studio, giorno per giorno: anello, blocco del Calendario, giornata a mappa; tutte le voci del piano ci sono, quelle fuori dal conto in «Altro del piano»; anche il giorno dopo l'esame;
- C15 lo stesso con tre piani e 60 impegni di ogni tipo, nel Mese e nella Settimana;
- C12 si crea dal «＋» con una frase, dai fogli e dal giorno libero; C13 44 px, niente fuori schermo né tagliato: 360, 414, 820 px, due temi, testo grande."""
from playwright.sync_api import sync_playwright
import re
from comune import servi, ruolo_url, chiudi_rete, dito
from comune_ricalcola import CREA
from comune_rami import Raccolta, con_lato, di_lato
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
ACCENDI = "async () => { await caricaChunk('rami.js', () => typeof Rami !== 'undefined'); localStorage.setItem('imc-rami', '1'); vai('cal', 'mese', oggi()); }"
MALE = con_lato(r"""() => { const m = document.querySelector('main'), v = e => { const b = e.getBoundingClientRect(); return b.width && b.height ? b : null; }, o = [];
  for (const e of m.querySelectorAll('.rm button')) { const b = v(e); if (b && (b.width < 43.5 || b.height < 43.5)) o.push('piccolo ' + (e.getAttribute('aria-label') || e.innerText).slice(0, 30) + ' ' + Math.round(b.width) + 'x' + Math.round(b.height)); }
  for (const e of m.querySelectorAll('.rm *')) { const b = v(e); if (b && (b.right > innerWidth + 1 || b.left < -1)) o.push('fuori ' + e.className + ' ' + e.textContent.slice(0, 20)); }
  for (const e of m.querySelectorAll('.rm b, .rm small, .rm h2, .segmenti button')) if (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline') o.push('tagliato ' + e.textContent.slice(0, 30));
  // una parola al massimo su tre righe: col testo grande due colonne la scrivevano una lettera per riga
  for (const e of m.querySelectorAll('.rm b, .rm small, .rm h2')) for (const n of e.childNodes) if (n.nodeType === 3) for (const w of n.data.matchAll(/[\p{L}]{4,}/gu)) { const r = document.createRange(); r.setStart(n, w.index); r.setEnd(n, w.index + w[0].length); if (new Set([...r.getClientRects()].map(q => Math.round(q.top))).size > 3) o.push('una lettera per riga ' + w[0]); }
  return o; }""")
SEMINA = """async () => { const z = r => Stato.salva({ updatedAt: 0, ...r }, true), e = (id, titolo, inizio, fine, x = {}) => z({ id, type: 'evento', titolo, inizio, fine, tuttoIlGiorno: false, categoriaId: 'cat-salute', ...x }), t = (id, titolo, scadenza, x = {}) => z({ id, type: 'task', titolo, scadenza, priorita: 0, fatto: false, ...x });
  z({ id: 'es-1', type: 'esame', nome: 'Test di prova', data: '2027-01-27', materie: ['BIO', 'CHI'] }); z({ id: 'cat-via', type: 'categoria', nome: 'Nascosta', colore: '#888888', visibile: false, ordine: 99 });
  e('pal', 'Palestra', '2026-12-01T18:00', '2026-12-01T19:30', { rrule: { freq: 'W', interval: 1, byday: [1, 3] } }); e('via', 'Viaggio', '2027-01-22T00:00', '2027-01-24T23:59', { tuttoIlGiorno: true }); e('not', 'Turno di notte', '2027-01-15T22:00', '2027-01-16T06:00', { luogo: 'Reparto' });
  e('fin', 'Finisce a mezzanotte', '2027-01-18T21:00', '2027-01-19T00:00'); e('ore', 'Lezione del sabato', '2027-03-20T09:00', '2027-03-20T11:00', { rrule: { freq: 'D', interval: 1, until: '2027-03-31' } }); e('nas', 'Impegno nascosto', '2027-01-20T09:00', '2027-01-20T10:00', { categoriaId: 'cat-via' });
  for (let i = 0; i < 5; i++) e('pie' + i, 'Giornata piena ' + (i + 1), '2027-02-10T' + pad2(8 + i) + ':00', '2027-02-10T' + pad2(9 + i) + ':00'); e('esa', 'Pranzo dopo l’esame', '2027-01-27T13:00', '2027-01-27T14:00'); e('una', 'Dentista', '2027-01-14T16:00', '2027-01-14T17:00');
  t('t-sca', 'Pagare la mensa', '2027-01-10'); t('t-ogg', 'Stampare il programma', '2027-01-13'); t('t-ora', 'Chiamare la segreteria', '2027-01-14T12:00'); t('t-poi', 'Restituire il libro', '2027-02-02'); t('t-sen', 'Comprare i quaderni', undefined); t('t-fat', 'Già fatto', '2027-01-12', { fatto: true, fattoIl: '2027-01-12T10:00' });
  await Stato.scritto(); }"""
GIRO = """() => { const o = { giorni: 0, ev: 0, pro: 0, male: [] }, id = l => l.slice().sort().join(' ');
      for (let g = daYmd('2026-12-01'); ymd(g) <= '2027-04-30'; g = piuGiorni(g, 1)) { const d = ymd(g); UI.data = g; disegna(); o.giorni++;
        const ev = occorrenzeDelGiorno(g), pro = taskDelGiorno(g), att = [...ev.map(x => x.ev.id), ...pro.map(t => t.id)], box = document.querySelector('.rm-gi'), c = document.querySelector('.rm-q[data-g="' + d + '"]'), voce = c.getAttribute('aria-label'), male = x => o.male.push(d + ' ' + x); o.ev += ev.length; o.pro += pro.length;
        const visti = [...box.querySelectorAll('.rm-gg .rm-apri')].map(e => e.dataset.v).filter(v => v && v !== 'studio'); if (box.dataset.giorno !== d || id(visti) !== id(att)) male('impegni ' + visti + ' / ' + att);
        if (c.querySelectorAll('.rm-pu i').length !== Math.min(3, att.length)) male('puntini'); if (att.length ? !voce.includes(plurale(att.length, 'impegno', 'impegni') + ': ') : /impegn/.test(voce)) male('voce ' + voce);
        const st = Studio.vociDelGiorno(g).filter(x => eStudio(x.v) && !/~(DIP|OFF)~/.test(x.v.k)).length, bl = box.querySelector('[data-v="studio"]'); if (!!Studio.vociDelGiorno(g).length !== !!bl) male('studio ' + st);
        const t = RamiGiorno.tasto(d, false, () => {}), a = t.querySelector('svg').outerHTML; if (a !== c.querySelector('svg').outerHTML) male('anello'); if (!st && !esamiNoti().some(e => e.data === d) && c.querySelector('circle')) male('anello senza voci'); }
      return o; }"""
with sync_playwright() as p:
    b = p.chromium.launch(); chiesti = []
    def pagina(vista=None, da='2027-01-11', a='2027-01-13', giorni=16, piani=2, **k):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce', has_touch=True, **k); chiudi_rete(ctx, forza=True)
        g = ctx.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.on('request', lambda r: chiesti.append(r.url.split('?')[0].split('/')[-1]))
        g.clock.install(time=da + 'T09:20:00+01:00'); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar')
        for x in (['BIO', 'Biologia', 10, giorni, {'gradino': 1}, 'ai-r1'], ['CHI', 'Chimica', 8, giorni, {'gradino': 1}, 'ai-r2'], ['FIS', 'Fisica', 8, giorni, {'gradino': 1}, 'ai-r3'])[:piani]: g.evaluate(CREA, x)
        g.evaluate(SEMINA)
        if vista: g.evaluate("async v => { Stato.salva({ ...imp(), vistaIniziale: v }); localStorage.setItem('imc-rami', '1'); await Stato.scritto(); }", vista)
        g.clock.set_system_time(a + 'T09:20:00+01:00'); g.reload(); g.wait_for_selector('.tabbar'); g.evaluate('() => Studio.pronto()'); return g
    g = pagina(); cl = lambda q, t=None: (g.locator(q, has_text=t) if t else g.locator(q)).first.click()
    testo = lambda q: re.sub(r'\s+', ' ', g.locator(q).first.inner_text()).strip()
    g1 = lambda d: cl('.rm-q[data-g="%s"]' % d); vista = lambda t: cl('.rm-ca > .segmenti button', t)
    aperto = lambda: g.evaluate("() => document.querySelector('.rm-gi')?.dataset.giorno")
    riposo = lambda: g.wait_for_function("() => performance.now() - Math.max(toccato.t, lungoAppena) > 700")   # la guardia dell'app contro il doppio tocco nello stesso punto
    # C1 spento
    g.evaluate("() => vai('cal', 'agenda', oggi())"); s = g.locator('.pagina.cal .segmenti button').all_inner_texts()
    ok(s == ['Giorno', 'Settimana', 'Mese', 'Agenda'] and g.locator('.agenda').count() and g.locator('.fab').count() == 1 and 'calendario-rami.js' not in chiesti, 'C1 spento: quattro viste, Agenda compresa; il pezzo nuovo non si chiede', s)
    prima = g.evaluate("() => Stato.ver"); foto = "() => JSON.stringify([...Stato.tutti('evento'), ...Stato.tutti('task'), ...Stato.tutti('esame'), ...Stato.tutti('categoria'), imp()].map(r => r).sort((a, b) => a.id < b.id ? -1 : 1))"; f0 = g.evaluate(foto)
    # C2 acceso
    g.evaluate(ACCENDI); g.wait_for_selector('.rm-ca'); s = g.locator('.rm-ca > .segmenti button').all_inner_texts()
    ok(s == ['Mese', 'Settimana', 'Da fare'] and g.locator('.fab').count() == 0 and g.locator('.testata [aria-label="Nuovo"]').count() == 1 and testo('.testata h1') == 'Calendario', 'C2 acceso: tre viste, un solo «＋», in testata', s)
    ok(aperto() == '2027-01-13' and g.locator('.rm-q[aria-pressed=true]').count() == 1, 'C2 si parte da oggi, col giorno aperto', aperto())
    # C3, C4: ogni giorno da dicembre ad aprile, contro le funzioni del Calendario di oggi
    z = g.evaluate(GIRO)
    ok(z['giorni'] == 151 and z['ev'] > 50 and z['pro'] == 4 and not z['male'], 'C3 C4 %d giorni, %d eventi e %d promemoria: gli stessi di oggi, puntini, voce e anello giusti' % (z['giorni'], z['ev'], z['pro']), z['male'][:6])
    vaiA = lambda d: g.evaluate("d => { UI.data = daYmd(d); disegna(); }", d)
    blocchi = lambda: [re.sub(r'\s+', ' ', x).strip() for x in g.locator('.rm-gi .rm-b').all_inner_texts()]
    vaiA('2027-01-27'); c = g.locator('.rm-q[data-g="2027-01-27"]'); ok(c.locator('rect').count() == 1 and c.locator('.rm-pu i').count() == 1 and 'esame' in c.get_attribute('aria-label') and any(x.startswith('Esame Test di prova') for x in blocchi()), 'C4 giorno d’esame: quadrato pieno, più i puntini degli altri impegni', [c.get_attribute('aria-label'), blocchi()])
    # C5: attesi scritti a mano
    def giorno(d, attesi, nome):
        vaiA(d); t = ' | '.join(blocchi()); ok(all(x in t for x in attesi), 'C5 ' + nome, t)
    for d in ('2027-01-22', '2027-01-23', '2027-01-24'): giorno(d, ['tutto il giorno Viaggio'], 'più giorni, tutto il giorno: ' + d)
    vaiA('2027-01-25'); ok('Viaggio' not in ' '.join(blocchi()), 'C5 il giorno dopo il viaggio non c’è più', blocchi())
    giorno('2027-01-15', ['22:00 Turno di notte Reparto'], 'a cavallo della mezzanotte: la sera'); giorno('2027-01-16', ['fino alle 06:00 Turno di notte'], 'a cavallo della mezzanotte: la mattina dopo')
    vaiA('2027-01-19'); ok('Finisce a mezzanotte' not in ' '.join(blocchi()) and '18:00 Palestra' in ' '.join(blocchi()), 'C5 chi finisce a mezzanotte in punto non tocca il giorno dopo; il ripetuto c’è', blocchi())
    for d in ('2027-03-27', '2027-03-28', '2027-03-29'): giorno(d, ['09:00 Lezione del sabato'], 'cambio dell’ora, sempre alle 9: ' + d)
    vaiA('2027-01-20'); ok('nascosto' not in ' '.join(blocchi()), 'C5 una categoria nascosta resta nascosta', blocchi())
    vaiA('2027-02-10'); c = g.locator('.rm-q[data-g="2027-02-10"]'); ok(len([x for x in blocchi() if 'Giornata piena' in x]) == 5 and c.locator('.rm-pu i').count() == 3 and '5 impegni: ' in c.get_attribute('aria-label'), 'C5 cinque impegni: tre puntini, il numero a voce, tutti nel giorno aperto', blocchi())
    for d, n in (('2027-02-01', 28), ('2027-01-01', 35), ('2027-05-01', 42)): vaiA(d); ok(g.locator('.rm-q').count() == n and g.locator('.rm-q:not(.fuori)').count() == int(g.evaluate("d => String(new Date(+d.slice(0, 4), +d.slice(5, 7), 0).getDate())", d)), 'C5 %s: %d righe' % (d[:7], n // 7), g.locator('.rm-q').count())
    vaiA('2027-04-25'); ok('Giorno libero' in ' '.join(blocchi()), 'C5 giorno senza niente: «Giorno libero»', blocchi())
    # C6
    vaiA('2027-01-13'); s = testo('.rm-gi [data-v="studio"]'); n = g.evaluate("() => { const s = stepDiOggi(); return s[0] + ' su ' + s[1]; }"); ok(n in s, 'C6 oggi il blocco Studio ha i numeri dell’app (%s)' % n, s)
    cl('.rm-gi [data-v="studio"]'); g.wait_for_selector('.rm-str'); att = g.evaluate("() => studioDiOggi().length"); ok(testo('.testata h1') == 'Oggi' and g.get_by_role('button', name='Torna a Calendario').count() == 1 and g.locator('.fab').count() == 0, 'C6 Studio apre la giornata a mappa (%d attività)' % att, testo('.testata h1'))
    cl('.rm-str [data-g="2027-01-14"]'); ok('Dentista' in testo('.rm-gg'), 'C6 nella giornata ci sono anche gli impegni', testo('.rm-gg')); cl('.testata .indietro'); g.wait_for_selector('.rm-ca'); ok(aperto() == '2027-01-14', 'C6 si risale sul giorno che si guardava', aperto())
    cl('.rm-gi [data-v="studio"]'); g.wait_for_selector('.rm-str'); g.evaluate("() => vai('cal', 'giorno', daYmd('2027-02-10'))"); g.wait_for_selector('.rm-ca'); ok(aperto() == '2027-02-10', 'C6 un giorno chiesto da fuori (assistente, notifica) chiude i rami e si vede', aperto())
    # C7
    vaiA('2027-01-13'); vista('Settimana'); g.wait_for_selector('.rm-se'); ok(g.locator('.rm-se > .rm-b').count() == 7 and '11–17 gennaio' in testo('.rm-tes .rm-tronco') and g.locator('.rm-el').count() == 0, 'C7 sette giorni', testo('.rm-tes .rm-tronco'))
    tot = {}
    for i in range(7):
        cl('.rm-se > .rm-b >> nth=%d >> .rm-apri' % i); d = g.evaluate("() => document.querySelector('.rm-el')?.dataset.giorno"); tot[d] = g.evaluate("""d => { const g = daYmd(d), att = [...occorrenzeDelGiorno(g).map(o => o.ev.titolo), ...taskDelGiorno(g).map(t => t.titolo)], v = [...document.querySelectorAll('.rm-el .voce-lista .voce-titolo')].map(e => e.innerText.trim());
          return document.querySelectorAll('.rm-el').length === 1 && document.querySelectorAll('.rm-se [aria-expanded=true]').length === 1 && JSON.stringify(att) === JSON.stringify(v) && !!document.querySelector('.rm-el [data-v=studio]') === !!RamiGiorno.giorno(d).l.length; }""", d)
    ok(list(tot) == ['2027-01-%d' % x for x in range(11, 18)] and all(tot.values()), 'C7 uno aperto per volta, con tutti i suoi impegni e lo studio', tot)
    cl('.rm-se > .rm-b >> nth=5 >> .rm-apri'); ok('fino alle 06:00 · Reparto' in testo('.rm-el'), 'C7 le righe dicono orario e luogo come sempre', testo('.rm-el'))
    # C9 frecce, dito, data
    T = lambda: testo('.rm-tes b'); cl('[aria-label="Settimana dopo"]'); a = T(); cl('[aria-label="Settimana prima"]'); cl('[aria-label="Settimana prima"]'); ok((a, T()) == ('18–24 gennaio', '4–10 gennaio'), 'C9 frecce della settimana', [a, T()])
    vaiA('2026-12-30'); ok(T() == '28 dic–3 gen', 'C9 settimana fra due anni', T()); vista('Mese'); vaiA('2027-01-31'); cl('[aria-label="Mese dopo"]'); ok((T(), aperto()) == ('Febbraio 2027', '2027-02-28'), 'C9 dal 31 gennaio, avanti: 28 febbraio', [T(), aperto()])
    tocca = dito(g)
    q = g.locator('.rm-me').bounding_box(); y = q['y'] + 60; tocca('touchStart', 300, y); [tocca('touchMove', 300 - 15 * k, y) for k in range(1, 13)]; tocca('touchEnd', 120, y); ok(T() == 'Marzo 2027', 'C9 col dito si cambia mese', T())
    cl('.rm-tes .rm-tronco'); g.fill('dialog input[type=date]', '2028-12-25'); cl('dialog .btn', 'Vai'); ok((T(), aperto()) == ('Dicembre 2028', '2028-12-25') and g.locator('dialog[open]').count() == 0, 'C9 vai a una data, due anni avanti', [T(), aperto()])
    riposo(); cl('.rm-tes .rm-tronco'); cl('dialog .btn', 'Torna a oggi'); ok(aperto() == '2027-01-13', 'C9 torna a oggi', aperto())
    menu = lambda q: (g.locator(q).first.dispatch_event('contextmenu'), g.wait_for_selector('.lungo-menu'), riposo(), g.locator('.lungo-menu button').all_inner_texts())[3]
    m = [x.split('\n')[0] for x in menu('.rm-q[data-g="2027-01-21"]')]; ok(m == ['Apri il giorno', 'Settimana da qui', 'Nuovo evento', 'Nuovo promemoria'], 'C9 tenendo premuto un giorno', m)
    cl('.lungo-menu button', 'Settimana da qui'); g.wait_for_selector('.rm-se'); ok(T() == '18–24 gennaio' and g.evaluate("() => document.querySelector('.rm-el')?.dataset.giorno") == '2027-01-21', 'C9 «Settimana da qui» apre quella settimana su quel giorno', T())
    riposo(); m = [x.split('\n')[0] for x in menu('.tabbar button:has-text("Calendario")')]; ok(m == ['Settimana', 'Mese', 'Nuovo evento'], 'C9 tenendo premuto Calendario nella barra: niente Agenda', m); cl('.lungo-menu button', 'Mese'); g.wait_for_selector('.rm-me')
    g.evaluate("() => vai('cal', 'agenda')"); ok(g.locator('.rm-me').count() == 1 and g.locator('.agenda').count() == 0, 'C9 chi chiede l’Agenda arriva al Mese')
    # C10
    vaiA('2027-01-14'); cl('[data-v="ore"]'); g.wait_for_selector('.gr-ev'); s = g.locator('.pagina.cal .segmenti button:visible').all_inner_texts(); ok(s == ['Giorno', 'Settimana'] and g.locator('.gr-giorno').count() == 1 and g.locator('.fab').count() == 1 and g.locator('.rapido').count() == 1, 'C10 «Vedi a ore» dal giorno: la griglia di sempre, intera', s)
    ok(g.evaluate(foto) == f0, 'C11 aprire e girare in lungo e in largo non ha scritto niente')
    def trascina(q, dx, dy):
        e = g.locator(q).first; e.scroll_into_view_if_needed(); r = e.bounding_box(); x, y = r['x'] + r['width'] / 2, r['y'] + r['height'] / 2; g.mouse.move(x, y); g.mouse.down(); g.mouse.move(x + dx / 2, y + dy / 2); g.mouse.move(x + dx, y + dy); g.mouse.up()
    ora = g.evaluate("() => ORA_PX"); dent = lambda: g.evaluate("() => { const e = Stato.prendi('una'); return [e.inizio, e.fine]; }")
    trascina('.gr-ev:has-text("Dentista")', 0, ora); ok(dent() == ['2027-01-14T17:00', '2027-01-14T18:00'], 'C10 trascinato di un’ora', dent()); trascina('.gr-ev:has-text("Dentista") .gr-maniglia', 0, ora / 2); ok(dent() == ['2027-01-14T17:00', '2027-01-14T18:30'], 'C10 allungato di mezz’ora', dent())
    cl('.testata .indietro'); g.wait_for_selector('.rm-ca'); ok(aperto() == '2027-01-14' and '17:00 Dentista' in ' '.join(blocchi()), 'C10 si torna al mese, con l’orario nuovo', blocchi())
    vista('Settimana'); cl('[data-v="ore"]'); g.wait_for_selector('.gr-ev'); ok(g.locator('.gr-giorno').count() == 7, 'C10 «Vedi a ore» dalla settimana: sette colonne', g.locator('.gr-giorno').count()); g.evaluate("() => vai('cal', 'mese')"); g.wait_for_selector('.rm-me')
    # C8
    vista('Da fare'); gr = lambda: {x.split('\n')[0]: x for x in g.locator('.rm-fa .rm-apri').all_inner_texts()}; ok(list(gr()) == ['Scaduti', 'Oggi', 'Prossimi', 'Senza data'] and 'Stampare il programma' in testo('.rm-el') and '5 promemoria' in testo('.rm-gr'), 'C8 quattro gruppi, aperto quello di oggi', [gr(), testo('.rm-gr')])
    # E, 26/12: attorno al cerchietto 44 px toccabili, e la riga che apre il promemoria alta altrettanto, anche senza data
    ZONA = "() => { const o = []; for (const s of document.querySelectorAll('.rm-el .spunta')) { s.scrollIntoView({ block: 'center' }); const b = s.getBoundingClientRect(), x = b.left + b.width / 2, y = b.top + b.height / 2; for (const [i, j] of [[-21, 0], [21, 0], [0, -21], [0, 21]]) if (document.elementFromPoint(x + i, y + j)?.closest('.spunta') !== s) o.push([i, j]); } for (const c of document.querySelectorAll('.rm-el .voce-corpo')) if (c.getBoundingClientRect().height < 43.5) o.push(c.textContent); return [document.querySelectorAll('.rm-el .spunta').length, o]; }"
    cl('.rm-fa .rm-apri', 'Senza data'); z = g.evaluate(ZONA); ok(z[0] and not z[1], 'C8 il cerchietto si tocca su 44 px, la riga senza data pure', z); cl('.rm-fa .rm-apri', 'Oggi')
    v = {}
    for t in ('Scaduti', 'Prossimi', 'Senza data', 'Oggi'): cl('.rm-fa .rm-apri', t); v[t] = g.locator('.rm-el .voce-titolo').all_inner_texts()
    ok(v == {'Scaduti': ['Pagare la mensa'], 'Oggi': ['Stampare il programma'], 'Prossimi': ['Chiamare la segreteria', 'Restituire il libro'], 'Senza data': ['Comprare i quaderni']}, 'C8 ogni promemoria nel suo gruppo', v)
    cl('[data-v="fatti"]'); ok('Già fatto' in g.locator('.rm-el').last.inner_text(), 'C8 i fatti in fondo'); cl('[data-v="fatti"]'); g.fill('.rm-ca .rapido', 'Portare la tessera'); g.press('.rm-ca .rapido', 'Enter'); g.wait_for_selector('.rm-el .voce-titolo:text-is("Portare la tessera")')
    ok('Portare la tessera' in g.locator('.rm-el .voce-titolo').all_inner_texts(), 'C8 scritto e Invio: è in «Senza data», aperto', g.locator('.rm-el .voce-titolo').all_inner_texts())
    cl('.rm-fa .rm-apri', 'Scaduti'); cl('.rm-el .spunta'); g.wait_for_function("() => Stato.prendi('t-sca').fatto"); ok(g.evaluate("() => Stato.prendi('t-sca').fatto") and 'Scaduti' not in gr(), 'C8 spuntato: fatto, e il gruppo vuoto sparisce', gr())
    # C12
    vista('Mese'); vaiA('2027-04-25'); cl('.rm-gi .rm-apri', 'Giorno libero'); g.wait_for_selector('dialog[open]'); cl('dialog .rm-rg', 'Evento'); g.wait_for_selector('dialog[open] .foglio-testa'); s = g.evaluate("() => [...document.querySelectorAll('dialog[open] input')].map(i => i.value).join(' ')"); ok('2027-04-25' in s, 'C12 dal giorno libero: il foglio dell’evento è già su quel giorno', s)
    g.keyboard.press('Escape'); g.wait_for_function("() => !document.querySelector('dialog[open]')"); cl('.testata [aria-label="Nuovo"]'); g.fill('dialog .rapido', 'visita domani alle 15'); g.press('dialog .rapido', 'Enter'); g.wait_for_function("() => !document.querySelector('dialog[open]') && Stato.tutti('evento').some(e => /visita/i.test(e.titolo))"); vaiA('2027-01-14'); ok('15:00 Visita' in ' '.join(blocchi()), 'C12 con una frase: creato, e il foglio si chiude da sé', blocchi())
    # C13
    rac = Raccolta(MALE)
    for w, a in ((360, 780), (414, 896), (820, 1180)):
        for tema in ('chiaro', 'scuro'):
            for scala in (1, 1.3, 2):
                g.set_viewport_size({'width': w, 'height': a}); g.evaluate("([t, s]) => { Stato.salva({ ...imp(), tema: t, scala: s }); applicaTema(); }", [tema, scala])
                for v in ('Mese', 'Settimana', 'Da fare'):
                    vista(v); g.evaluate("() => { UI.data = daYmd('2027-02-10'); disegna(); }")
                    if v == 'Settimana':   # sempre con un giorno aperto: se dopo il tocco non c'è, la prova si ferma qui
                        g.evaluate("() => { const b = document.querySelectorAll('.rm-se .rm-apri'); if (![...b].some(x => x.getAttribute('aria-expanded') === 'true')) b[2].click(); }"); g.wait_for_selector('.rm-el', state='attached')
                    # al 200% (oltre il massimo dell'app, 125%) un giorno non può stare in 44 px di larghezza: almeno 24
                    rac.tieni = lambda x, q=scala: q < 2 or not int((re.search(r' (\d+)x\d+$', x) or [0, 0])[1]) >= 24; rac.guarda(g, '%d %s %s %s' % (w, tema, scala, v))
    rac.tieni = lambda x: True; e = rac.esito(g, 54); ok(e[0], 'C13 54 schermate: 44 px, niente fuori né tagliato', e[1])
    d = di_lato(g, [(v, lambda v=v: vista(v)) for v in ('Mese', 'Settimana', 'Da fare')]); ok(d[0], 'C13 la pagina non si sposta di lato; con un elemento di 2 o 20 px in più il controllo lo vede', d[1])
    # C14: la regola è quella di Oggi in studioDiOggi(), rifatta qui: attività di studio, senza servizio, senza le speciali che non si avviano
    CONTO = '''() => { const o = { giorni: 0, voci: 0, conta: 0, fuori: 0, male: [], con: '', soli: '' }, k = ymd(oggi()), id = l => l.map(x => x.p.id + x.v.k).sort().join(' ');
      for (let g = daYmd('2026-12-01'); ymd(g) <= '2027-02-28'; g = piuGiorni(g, 1)) { const d = ymd(g), tutte = Studio.vociDelGiorno(g); if (!tutte.length) continue; o.giorni++; const st = tutte.filter(x => eStudio(x.v) && !/~(DIP|OFF)~/.test(x.v.k));
        const n = d === k ? studioDiOggi().filter(x => x.fatto !== undefined).length : st.filter(x => !x.v.speciale || Studio.svolta(x.v, x.p) || voceAvviabile(x.v) && !eRevisione(x.v)).length, f = d === k ? studioDiOggi().filter(x => x.fatto).length : st.filter(x => x.v.speciale ? Studio.svolta(x.v, x.p) : Studio.stepFatto(x.v.k, x.p)).length;
        const q = d > k ? plurale(n, 'attività', 'attività') : f + ' su ' + n, male = x => o.male.push(d + ' atteso ' + q + ': ' + x), piu = tutte.length - st.length; o.voci += tutte.length; o.conta += n; o.fuori += piu; if (piu && n) o.con ||= d; if (piu && !st.length) o.soli ||= d;
        RamiPezzi.metti('cal', []); vai('cal', 'mese', g); const b = document.querySelector('.rm-gi [data-v=studio]'), voce = document.querySelector('.rm-q[data-g="' + d + '"]').getAttribute('aria-label').replace(/ fatt[ae]/, '');
        if (!b) { male('manca il blocco'); continue; } if (n ? !b.innerText.includes(q) || !voce.includes(q) : !b.innerText.includes('fuori dal conto') || b.innerText.includes('Altro del piano') !== !st.length || document.querySelector('.rm-q[data-g="' + d + '"] circle')) male(b.innerText + ' / ' + voce); if (/da recuperare/.test(b.innerText + voce)) male('da recuperare');
        b.click(); const t = document.querySelector('.rm-mp .rm-tronco small').innerText.replace(/ fatt[ae]/, ''), r = document.querySelector('.rm-gg [data-v=altre]'); if (n && !t.includes(q)) male('giornata ' + t); if (!!piu !== !!r || piu && !r.innerText.includes(plurale(piu, 'voce', 'voci'))) male('altro del piano ' + piu);
        const z = RamiGiorno.giorno(d); if (id([...z.l, ...z.altre]) !== id(tutte)) male('voci mancanti'); }
      RamiPezzi.metti('cal', []); vai('cal', 'mese', oggi()); return o; }'''
    for da, quando in (('2027-01-11', '2027-01-13'), ('2026-12-28', '2027-01-12')):   # nel secondo l'esame è l'11 gennaio: oggi è il giorno dopo
        g2 = pagina(da=da, a=quando, giorni=16 if da > '2027' else 14); g2.evaluate(ACCENDI); g2.wait_for_selector('.rm-ca'); z = g2.evaluate(CONTO); fin = g2.evaluate("() => Studio.pianiAttivi().filter(p => Studio.esamePassato(p)).length")
        ok(z['giorni'] > 9 and z['conta'] > 50 and not z['male'] and fin == (0 if da > '2027' else 2), 'C14 oggi %s, piani a esame passato %d: %d giorni, %d attività contate su %d voci, stesso numero nei tre posti' % (quando, fin, z['giorni'], z['conta'], z['voci']), [fin, z['male'][:5], z['giorni'], z['conta']]); print('      fuori dal conto %d, giorno misto %s, solo fuori %s' % (z['fuori'], z['con'], z['soli']))
        d = z['con'] or z['soli']
        if fin: ok(not g2.evaluate("() => Studio.inRitardo().length") and re.search(r'\d+ non fatt', g2.evaluate("() => { vai('cal', 'mese', daYmd('2027-01-08')); return document.querySelector('.rm-gi [data-v=studio]').innerText; }")), 'C14 dopo l’esame i giorni passati si vedono ancora, «non fatte», e niente è rimasto indietro')
        else: g2.evaluate("d => { vai('cal', 'mese', daYmd(d)); document.querySelector('.rm-gi [data-v=studio]').click(); document.querySelector('.rm-gg [data-v=altre]').click(); }", d); n = g2.locator('.rm-gg .rm-rg.alt').count(); att = g2.evaluate("d => Studio.vociDelGiorno(daYmd(d)).filter(x => !eStudio(x.v) || /~(DIP|OFF)~/.test(x.v.k)).length", d); ok(n == att > 0, 'C14 «Altro del piano» aperto: %d voci su %d (%s)' % (n, att, d), [n, att])
        if not fin:   # D, 26/12: un giorno con la sola revisione: non si conta (nessuna simulazione fatta), ma il blocco la nomina
            t = g2.evaluate("""async () => { const p = JSON.parse(JSON.stringify(Studio.pkPiani().find(x => x.id === 'ai-r1'))); p.giorni.push({ data: '2027-03-02', voci: [{ k: 'REV-9', t: '🔎 Revisione simulazione 9', speciale: true }] }); PianiAI.salvaPiano(p); await Stato.scritto(); vai('cal', 'mese', daYmd('2027-03-02')); return document.querySelector('.rm-gi [data-v=studio]').innerText; }"""); ok('Revisione' in t and 'Altro del piano' not in t and 'fuori dal conto' in t, 'C14 giorno con la sola revisione: il blocco dice «Revisione»', t)
        g2.context.close()
    # B12 di D: tre piani e 60 impegni di ogni tipo, sparsi su tutti i 151 giorni
    g3 = pagina(piani=3); n = g3.evaluate('''async () => { const e = (id, titolo, i, f, x = {}) => Stato.salva({ id, type: 'evento', updatedAt: 0, titolo, inizio: i, fine: f, tuttoIlGiorno: false, categoriaId: 'cat-salute', ...x }, true);
      for (let i = 0; i < 60; i++) { const g = piuGiorni(daYmd('2026-12-01'), (i * 53) % 151), d = ymd(g), dopo = n => ymd(piuGiorni(g, n)), o = pad2(7 + i % 13);
        e('q-sin' + i, 'Singolo ' + i, d + 'T' + o + ':15', d + 'T' + o + ':55'); e('q-tut' + i, 'Tutto il giorno ' + i, d + 'T00:00', d + 'T23:59', { tuttoIlGiorno: true }); e('q-piu' + i, 'Più giorni ' + i, d + 'T10:00', dopo(1 + i % 4) + 'T12:00'); e('q-not' + i, 'Notte ' + i, d + 'T22:30', dopo(1) + 'T05:00');
        e('q-ser' + i, 'Ripetuto ' + i, d + 'T' + o + ':00', d + 'T' + o + ':30', { rrule: { freq: i % 3 ? 'W' : 'D', interval: 1 + i % 4, until: dopo(40) }, exdate: [dopo(i % 3 ? 7 * (1 + i % 4) : 1 + i % 4)] });
        Stato.salva({ id: 'q-pro' + i, type: 'task', updatedAt: 0, titolo: 'Promemoria ' + i, scadenza: d + (i % 2 ? 'T12:00' : ''), priorita: i % 4, fatto: i % 10 === 9 }, true); Stato.salva({ id: 'q-sen' + i, type: 'task', updatedAt: 0, titolo: 'Senza data ' + i, priorita: 0, fatto: false }, true); }
      await Stato.scritto(); return Studio.pianiAttivi().length; }'''); g3.evaluate(ACCENDI); g3.wait_for_selector('.rm-ca'); z = g3.evaluate(GIRO); male = z['male']
    ok(n == 3 and z['giorni'] == 151 and z['ev'] > 600 and z['pro'] > 50 and not male, 'C15 tre piani, 60 impegni di ogni tipo: %d occorrenze e %d promemoria in %d giorni, tutti e una volta sola' % (z['ev'], z['pro'], z['giorni']), [n, z['ev'], z['pro'], len(male), male[:4]])
    s = g3.evaluate('''async () => { const o = [], F = () => new Promise(k => setTimeout(k, 0)); for (let g = lunedi(daYmd('2026-12-01')); ymd(g) <= '2027-04-30'; g = piuGiorni(g, 7)) for (let i = 0; i < 7; i++) { const x = piuGiorni(g, i), d = ymd(x), att = [...occorrenzeDelGiorno(x).map(e => e.ev.titolo), ...taskDelGiorno(x).map(t => t.titolo)].sort().join('|');
        RamiPezzi.metti('cal', []); vai('cal', 'settimana', x); const q = document.querySelectorAll('.rm-se > .rm-b .rm-apri')[i]; if (!document.querySelector('.rm-el')) q.click(); await F(); if (document.querySelector('.rm-el')?.dataset.giorno !== d) { o.push([d, 'aperto ' + document.querySelector('.rm-el')?.dataset.giorno]); continue; } const r = [...document.querySelectorAll('.rm-el .voce-lista .voce-titolo')].map(e => e.textContent.replace(/^!+ /, '')).filter(t => !/^Studio/.test(t)).sort().join('|'); if (r !== att) o.push([d, r.slice(0, 200), att.slice(0, 200)]); } return o; }''')
    ok(not s, 'C15 gli stessi anche nella Settimana, giorno per giorno', [len(s), s[:2]])
    g3.context.close()
    # C11 la vista iniziale salvata resta com'è
    for v, q in (('agenda', '.rm-me'), ('giorno', '.rm-me'), ('settimana', '.rm-se')):
        g = pagina(v); g.wait_for_selector(q); ok(g.evaluate('() => imp().vistaIniziale') == v, 'C11 vista iniziale «%s»: si apre, e resta salvata' % v)
        if v == 'agenda': g.evaluate("() => { localStorage.removeItem('imc-rami'); vai('cal', 'agenda'); }"); ok(g.locator('.agenda').count() >= 1, 'C11 rispento: l’Agenda c’è ancora')
        g.context.close()
    b.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\n%d FALLITI: %s' % (len(err), err)); raise SystemExit(1 if err else 0)
