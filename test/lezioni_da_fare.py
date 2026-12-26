"""26/12 (trovato da G, riprodotto da F): con i piani creati dall'AI, «Adesso» diceva «Studio libero» e «Altra durata» «Hai fatto tutto quello che il piano
chiedeva fino a oggi» anche con 0 step fatti su 12: il motore non propone le voci di quei piani, e il vuoto passava per «tutto fatto».
360 px, rete chiusa, piani veri del motore, esame 11/01.
- L1 tre piani, primo giorno: «Adesso» nomina la prima lezione in ordine di piano e il tocco apre il suo piano con quella voce in vista, senza timer; il foglio nomina la stessa e dice quante ne mancano;
- L2 un piano finito e uno no: mai «Hai fatto tutto»; con tutti e due finiti sì, e «Adesso» torna «Studio libero»;
- L3 nessuno step previsto oggi: in pari come prima; con un arretrato si nomina l'arretrato;
- L4 «Anticipa» non salta la L1: se è spostata più avanti della L2, si propone lei;
- L5 riposo e piano non ancora iniziato: come prima; finché c'è un ripasso «Adesso» propone quello;
- L6 prova del piano di oggi non fatta, o esame passato con voci non fatte: mai «Hai fatto tutto»."""
import sys
from playwright.sync_api import sync_playwright
from comune import chiudi_rete, ruolo_url, servi
from comune_ricalcola import CREA

srv, BASE = servi(); err = []; FOTO = sys.argv[1] if len(sys.argv) > 1 else ''
def ok(c, m, x=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  ' + str(x)[:500]))
    if not c: err.append(m)
TRE = [('FIS', 'Fisiologia', 'ai-r1'), ('BIO', 'Biologia', 'ai-r2'), ('CHI', 'Chimica', 'ai-r3')]
FONTI = "() => { for (const p of Studio.pkPiani()) { const n = JSON.parse(JSON.stringify(p)); for (const g of n.giorni) for (const v of g.voci) if (v.livelloCognitivo) v.sorgenteRef = { fileId: 'lib-x', nomeFile: 'x.pdf', pagine: [1, 2, 3] }; Studio.importa(n, true); } }"
# spunta le voci di un piano (o di tutti) fino al giorno g compreso; `solo`: 'ripassi' o tutto
SPUNTA = "([pid, g, solo]) => { for (const p of Studio.pkPiani()) if (!pid || p.id === pid) for (const x of p.giorni) for (const v of x.voci) if (!v.speciale && Studio.dataVoce(v, x, p.id) <= g && (!solo || v.isRipassoFSRS) && !Studio.stepFatto(v.k, p)) Studio.segna('step-' + v.k, { fatta: true, data: g }, false); }"
# la prima da fare, calcolata a parte: oggi per ora, poi l'arretrato più vecchio
ATTESA = "() => { const g = ymd(oggi()), l = []; for (const p of Studio.pianiAttivi()) for (const x of p.giorni) for (const v of x.voci) { const d = Studio.dataVoce(v, x, p.id); if (!v.speciale && !v.isRipassoFSRS && d <= g && !Studio.stepFatto(v.k, p)) l.push([d === g ? 0 : 1, d, Studio.oraVoce(v, p.id) || '', Studio.nomeVoce(v), v.uid, v.livelloCognitivo]); } l.sort((a, b) => a[0] - b[0] || (a[1] + a[2] < b[1] + b[2] ? -1 : a[1] + a[2] > b[1] + b[2] ? 1 : 0)); return { n: l.length, prima: l[0]?.[3] }; }"
# [la voce nominata è dentro lo schermo nel Piano aperto, timer avviato]
VISTA = "nome => { const t = nome.split(' · ').slice(1).join(' · '), r = [...document.querySelectorAll('.piano-lista .voce-lista')].find(x => x.innerText.includes(t)), b = r?.getBoundingClientRect(); return [!!b && b.height > 0 && b.top >= 0 && b.bottom <= innerHeight, !!Timer.attivo()]; }"
with sync_playwright() as p:
    br = p.chromium.launch()
    def pagina(giorno, piani=TRE, nasce='2026-12-26'):
        c = br.new_context(viewport={'width': 360, 'height': 780}, device_scale_factor=2 if FOTO else 1, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(c, forza=True)
        pg = c.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.clock.install(time=nasce + 'T08:00:00+01:00'); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
        for cod, nome, pid in piani:
            pg.evaluate("([c, n]) => Stato.salva({ id: 'mat-' + c, type: 'materia', updatedAt: 0, codice: c, nome: n })", [cod, nome]); pg.evaluate(CREA, [cod, nome, 6, 16, {'dataTarget': '2027-01-11', 'maxOreGiorno': 3}, pid])
        pg.evaluate(FONTI); pg.clock.set_fixed_time(giorno + 'T08:00:00+01:00'); return pg
    def adesso(pg):
        pg.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); UI.data = new Date(); vai('oggi'); }")
        pg.wait_for_function("() => { const r = document.querySelector('.adesso-riassunto'); return r ? !!r.title : /Studio libero/.test(document.querySelector('.card.adesso')?.innerText || ''); }")
        return pg.evaluate("() => [document.querySelector('.adesso-riassunto')?.title || '', document.querySelector('.studia-ora').innerText.trim()]")
    def durata(pg):
        pg.click('.adesso button:has-text("Altra durata")'); pg.wait_for_selector('.foglio >> text=La tua sessione', timeout=6000); r = pg.evaluate("() => [...document.querySelectorAll('.foglio .gruppo p.piccolo, .foglio .gruppo .btn')].map(x => x.innerText.trim())"); return r
    def arriva(pg, js, arg=None):
        try: pg.wait_for_function(js, arg=arg, timeout=3000); return True
        except Exception: return False
    def tocca(pg, nome):
        pg.click('.studia-ora'); arriva(pg, "nome => (" + VISTA + ")(nome)[0]", nome); return pg.evaluate(VISTA, nome)
    def prova(m, f):
        try: f()
        except Exception as e: ok(False, m, 'si è fermata: ' + str(e).split('\n')[0])

    def l1():
        pg = pagina('2026-12-26'); at = pg.evaluate(ATTESA); a = adesso(pg)
        if FOTO: pg.screenshot(path=FOTO + '/lezioni_oggi.png')
        ok(at['n'] >= 6 and a == ['Dal piano di oggi: ' + at['prima'], 'Apri il piano'], 'tre piani, primo giorno: «Adesso» nomina la prima lezione in ordine di piano', (at, a))
        ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), 'niente scorrimento di lato a 360 px')
        m = tocca(pg, at['prima'])
        if FOTO: pg.screenshot(path=FOTO + '/lezioni_tocco.png')
        ok(m == [True, False], 'il tocco apre il piano giusto con quella voce in vista, e non avvia il timer', m)
        adesso(pg); d = durata(pg)
        if FOTO: pg.screenshot(path=FOTO + '/lezioni_durata.png')
        ok(d[:1] == ['Dal piano mancano %d attività fino a oggi: si aprono da qui.' % at['n']] and d[1:2] == ['Studia ' + at['prima']], '«Altra durata»: quante ne mancano e la stessa lezione di «Adesso»', d)
        pg.locator('.foglio .gruppo .btn').first.click(); ok(arriva(pg, "() => (document.querySelector('.lungo-menu')?.innerText || '').includes('Lezione con Wind')"), 'e da lì si apre'); pg.context.close()
    def l2():
        pg = pagina('2026-12-26', TRE[:2]); pg.evaluate(SPUNTA, ['ai-r1', '2027-01-11', '']); a = adesso(pg); d = durata(pg); at = pg.evaluate(ATTESA)
        ok('Biologia' in a[0] and a[0] == 'Dal piano di oggi: ' + at['prima'] and 'Hai fatto tutto' not in d[0] and str(at['n']) in d[0], 'un piano finito e uno no: non è tutto fatto', (a, d))
        pg.evaluate(SPUNTA, ['ai-r2', '2026-12-26', '']); a = adesso(pg); d = durata(pg); ok(a == ['', 'Studio libero'] and d[0].startswith('Hai fatto tutto quello che il piano chiedeva fino a oggi. La prossima attività è il 27 dicembre.') and d[1].startswith('Anticipa '), 'giornata finita davvero: come prima', (a, d))
        pg.evaluate(SPUNTA, ['', '2027-01-11', '']); a = adesso(pg); d = durata(pg); ok(a == ['', 'Studio libero'] and d[0] == 'Hai fatto tutto quello che il piano chiedeva fino a oggi.', 'piani finiti: come prima', (a, d)); pg.context.close()
    def l3():
        # un giorno senza step di studio (la settimana finale è di prove: si tolgono, per avere un giorno di riposo)
        pg = pagina('2027-01-07', TRE[:1]); pg.evaluate("() => { const n = JSON.parse(JSON.stringify(Studio.pkPiani()[0])); for (const g of n.giorni) if (g.data === '2027-01-07') g.voci = [{ k: 'RISERVA-1', t: 'Riposo', speciale: true }]; Studio.importa(n, true); }")
        una = pg.evaluate("() => { const p = Studio.pkPiani()[0], v = p.giorni.flatMap(g => g.voci).find(v => v.livelloCognitivo === 1 && !v.isRipassoFSRS); return v.k; }"); pg.evaluate(SPUNTA, ['', '2027-01-07', '']); a = adesso(pg); d = durata(pg)
        ok(a == ['', 'Studio libero'] and d[0].startswith('Hai fatto tutto'), 'riposo, in pari: come prima', (a, d))
        pg.evaluate("k => Studio.segna('step-' + k, { fatta: false }, false)", una); a = adesso(pg); d = durata(pg); nome = pg.evaluate("k => Studio.nomeVoce(Studio.pkPiani()[0].giorni.flatMap(g => g.voci).find(v => v.k === k))", una)
        ok(a[0] == 'In ritardo nel piano: ' + nome and d[:2] == ['Dal piano manca 1 attività fino a oggi: si apre da qui.', 'Studia ' + nome], 'nessuno step oggi ma un arretrato: si nomina quello, e si dice che è in ritardo', (a, d))
        adesso(pg); m = tocca(pg, nome); ok(m == [True, False], 'arretrato: il tocco apre anche i giorni passati, con la voce in vista', m); pg.context.close()
    def l4():
        pg = pagina('2026-12-26', TRE[:1]); pg.evaluate(SPUNTA, ['', '2026-12-26', '']); r = pg.evaluate("""() => { const n = JSON.parse(JSON.stringify(Studio.pkPiani()[0])), tutte = n.giorni.flatMap(g => g.voci), poi = n.giorni.filter(g => g.data > '2026-12-26');
          const l2 = poi.flatMap(g => g.voci).find(v => v.livelloCognitivo === 2 && !v.isRipassoFSRS), l1 = tutte.find(v => v.uid === l2.uid && v.livelloCognitivo === 1 && !v.isRipassoFSRS);
          for (const g of n.giorni) g.voci = g.voci.filter(v => v.k !== l1.k && v.k !== l2.k); poi[0].voci.unshift({ ...l2, ora: '06:00' }); poi[2].voci.push(l1); Studio.importa(n, true); Studio.segna('step-' + l1.k, { fatta: false }, false); return [Studio.nomeVoce(l1), Studio.nomeVoce(l2)]; }""")
        a = adesso(pg); d = durata(pg); ok(a[1] == 'Studio libero' and d[1:2] == ['Anticipa ' + r[0]], '«Anticipa» propone la L1 spostata più avanti, non la L2 dello stesso argomento', (r, a, d)); pg.context.close()
    def l5():
        pg = pagina('2026-12-25', TRE[:1]); a = adesso(pg); d = durata(pg); ok(a == ['', 'Studio libero'] and d[0].startswith('Oggi il piano non ha attività di studio. Il piano inizia il 26 dicembre.'), 'piano non ancora iniziato: come prima', (a, d)); pg.context.close()
        pg = pagina('2026-12-27', TRE); a = adesso(pg); ok('Ripasso' in a[0] and a[1] == 'Inizia', 'con un ripasso da fare «Adesso» propone quello, come prima', a)
        pg.evaluate(SPUNTA, ['', '2026-12-27', 'ripassi']); a = adesso(pg); at = pg.evaluate(ATTESA); ok(a[0] == 'Dal piano di oggi: ' + at['prima'], 'finiti i ripassi, la lezione', (a, at)); pg.context.close()
    def l6():
        pg = pagina('2027-01-08', TRE[:1]); pg.evaluate(SPUNTA, ['', '2027-01-08', '']); a = adesso(pg); d = durata(pg)
        ok(a[0].startswith('Simulazione di Fisiologia') and d[:2] == ['Dal piano manca 1 attività fino a oggi: si apre da qui.', 'Inizia Simulazione di Fisiologia'], 'simulazione di oggi da fare: non è tutto fatto, e il foglio la apre', (a, d)); pg.context.close()
        pg = pagina('2027-01-12', TRE[:1]); d = (adesso(pg), durata(pg))[1]; ok(d[0] == 'Oggi il piano non ha attività di studio.', 'esame passato senza aver studiato: niente «Hai fatto tutto»', d); pg.context.close()
    for m, f in (('L1', l1), ('L2', l2), ('L3', l3), ('L4', l4), ('L5', l5), ('L6', l6)): prova(m, f)
    br.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err)); sys.exit(1 if err else 0)
