"""U-019 (R9, 08/12): il piano AI pianificava sopra gli impegni dell'app e nella griglia li copriva.
Prima: `PianiAI.dipendenze().occupato` leggeva solo Google `primary` (e solo col consenso), mai gli eventi dell'app;
la griglia disegnava le sessioni del piano a tutta larghezza DOPO gli eventi, sopra di loro.
Controlli (360 px, owner, 0 token, nessuna rete):
1. un piano creato col flusso vero (PianiAI.dipendenze) non mette sessioni sopra un impegno ripetuto ogni giorno 16:00–17:30
   né sopra un impegno singolo di domani 18:00–19:00; gli eventi «tutto il giorno» non tolgono ore;
2. un impegno aggiunto DOPO il piano, sopra una sessione: nella griglia del giorno evento e sessione si affiancano
   (nessuna sovrapposizione dei riquadri) e il centro di ciascuno riceve il tocco (non è coperto);
3. lo stesso nella settimana."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, BASE = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# riquadri della griglia per colonna: coppie che si sovrappongono e riquadri il cui centro tocca un altro elemento
GRIGLIA = """() => { const out = { n: 0, studio: 0, sovrapposti: [], coperti: [] };
  for (const c of document.querySelectorAll('.gr-col')) {
    const r = Array.from(c.querySelectorAll('.gr-ev')).map(e => ({ e, b: e.getBoundingClientRect(), t: e.textContent.trim().slice(0, 30) }));
    out.n += r.length; out.studio += r.filter(x => !x.e.querySelector('.gr-maniglia')).length;
    for (let i = 0; i < r.length; i++) for (let j = i + 1; j < r.length; j++) {
      const a = r[i].b, b = r[j].b, w = Math.min(a.right, b.right) - Math.max(a.left, b.left), h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
      if (w > 1 && h > 1) out.sovrapposti.push(r[i].t + ' / ' + r[j].t + ' ' + Math.round(w) + 'x' + Math.round(h) + ' (' + Math.round(a.width) + ' ' + Math.round(b.width) + ')');
    }
    for (const x of r) { x.e.scrollIntoView({ block: 'center' }); const b = x.e.getBoundingClientRect();
      const y = document.elementFromPoint(b.left + b.width / 2, b.top + Math.min(b.height / 2, 10)); if (!y || !x.e.contains(y)) out.coperti.push(x.t); }
  }
  return out; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')

    # 1. impegni dell'app, poi piano col flusso vero (unità note: 0 token)
    r = pg.evaluate("""async () => { await caricaChunk('motore-piano.js', () => typeof MotorePiano !== 'undefined');
      const oggi = new Date(); oggi.setHours(0, 0, 0, 0); const k = d => ymd(d), dom = piuGiorni(oggi, 1);
      Stato.unisci([
        { id: 'u019-r', type: 'evento', updatedAt: 1, titolo: 'Turno', inizio: k(oggi) + 'T16:00', fine: k(oggi) + 'T17:30', tuttoIlGiorno: false, rrule: { freq: 'D' } },
        { id: 'u019-s', type: 'evento', updatedAt: 1, titolo: 'Lezione', inizio: k(dom) + 'T18:00', fine: k(dom) + 'T19:00', tuttoIlGiorno: false },
        { id: 'u019-g', type: 'evento', updatedAt: 1, titolo: 'Compleanno', inizio: k(dom) + 'T00:00', fine: k(dom) + 'T23:59', tuttoIlGiorno: true },
      ]);
      const U = [1, 2, 3, 4].map(i => ({ uid: 'U' + i, titolo: 'Unità ' + i, prereq: i > 1 ? ['U' + (i - 1)] : [], densita: 3, minutiBase: 120, concettiChiave: [] }));
      const v = { materiaCodice: 'C', archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: k(piuGiorni(oggi, 21)), livelloPartenza: 'da_zero', livelloObiettivo: 4,
        finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: '15:00', oraFine: '21:00' })), maxOreGiorno: 4 };
      const x = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, unita: U, pid: 'ai-u019', titolo: 'Piano U-019' }));
      if (!x.piano) return { errore: x.fatt.stato };
      Studio.importa(x.piano);
      const occ = occorrenzeTra(oggi, piuGiorni(oggi, 22)).filter(o => !o.ev.tuttoIlGiorno), sopra = [];
      let n = 0, domani = 0;
      for (const g of x.piano.giorni) for (const s of g.voci) { if (!s.ora) continue; n++; if (g.data === k(dom)) domani += s.min;
        const a = daDt(g.data + 'T' + s.ora), z = new Date(a.getTime() + s.min * 60000);
        for (const o of occ) if (a < o.fine && z > o.inizio) sopra.push(g.data + ' ' + s.ora + '+' + s.min + ' su ' + o.ev.titolo + ' ' + hm(o.inizio)); }
      return { n, sopra, domani, occ: occ.length };
    }""")
    ok('errore' not in r, '1: piano creato (%s)' % r.get('errore', 'ok'))
    if 'errore' not in r:
        ok(r['n'] > 0 and r['occ'] > 20, '1: %d sessioni con orario, %d impegni nel periodo' % (r['n'], r['occ']))
        ok(not r['sopra'], '1: nessuna sessione sopra un impegno dell\'app (%d sopra: %s)' % (len(r['sopra']), r['sopra'][:3]))
        ok(r['domani'] > 0, '1: domani c\'è studio (%d min): il «tutto il giorno» e la lezione non chiudono la giornata' % r['domani'])

    # (le sessioni del piano si riconoscono perché non hanno la maniglia: si trascinano solo gli eventi)
    # 2. impegno aggiunto dopo il piano, sopra la prima sessione di domani: nella griglia si affiancano
    s = pg.evaluate("""() => { const dom = ymd(piuGiorni(oggi(), 1)), p = Studio.pkPiani().find(x => x.id === 'ai-u019');
      const g = p && p.giorni.find(g => g.data === dom), v = g && g.voci.find(v => v.ora);
      if (!v) return null;
      const a = daDt(dom + 'T' + v.ora), z = new Date(a.getTime() + 30 * 60000);
      Stato.salva({ id: 'u019-dopo', type: 'evento', updatedAt: 0, titolo: 'Visita', inizio: dtStr(a), fine: dtStr(z), tuttoIlGiorno: false });
      return { ora: v.ora, data: dom }; }""")
    ok(s is not None, '2: sessione di domani trovata (%s)' % s)
    if s:
        pg.evaluate("d => vai('cal', 'giorno', daYmd(d))", s['data']); pg.wait_for_selector('.gr-col .gr-ev')
        g = pg.evaluate(GRIGLIA)
        ok(g['studio'] > 0 and g['n'] > g['studio'], '2: giorno con %d riquadri, %d del piano' % (g['n'], g['studio']))
        ok(not g['sovrapposti'], '2: nessun riquadro sopra un altro (%s)' % g['sovrapposti'][:3])
        ok(not g['coperti'], '2: ogni riquadro riceve il tocco al centro (coperti: %s)' % g['coperti'][:3])
        pg.evaluate("() => Array.from(document.querySelectorAll('.gr-ev')).find(e => /Visita/.test(e.textContent)).scrollIntoView({ block: 'center' })")
        pg.screenshot(path=os.path.join(os.environ.get('IMC_SCHERMATE', '/tmp'), 'u019-giorno-360.png'))
        # 3. settimana
        pg.evaluate("d => vai('cal', 'settimana', daYmd(d))", s['data']); pg.wait_for_selector('.gr-col .gr-ev')
        w = pg.evaluate(GRIGLIA)
        ok(w['studio'] > 0 and not w['sovrapposti'], '3: settimana, %d riquadri, nessuno sopra un altro (%s)' % (w['n'], w['sovrapposti'][:3]))
    ok(not pagina_err, 'nessun errore in pagina (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
if err:
    print('FALLITI: %d' % len(err)); raise SystemExit(1)
print('TUTTO OK u019_piano_impegni: piano AI fuori dagli impegni dell\'app, griglia senza riquadri coperti')
