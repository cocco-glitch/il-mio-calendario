"""Revisori meno rigidi dove sbagliavano (09/12/2026, giudici Opus e Sonnet sulle 29 sospese del collaudo v2: 10 erano buone, 34%).
- A: il revisore cieco scrive «Le opzioni B, C ed E sono errate o irrilevanti» nominando SOLO distrattori → descrive i distrattori, la domanda resta pronta.
- B: lo stesso errore che nomina la lettera della corretta → sospesa con «contenuto: …».
- C: «applicazione_verificata: false» fuori dai lotti per applicazione → la domanda resta pronta e perde l'etichetta dell'applicazione.
- D: al secondo revisore la citazione arriva come solo testo, senza la pagina («p. 607 contro p. 619» bocciava domande buone).
- F: il revisore cieco sceglie un distrattore: arbitra il secondo revisore nella stessa chiamata («scelto_alla_cieca»); se conferma che è sbagliato → pronta.
- G: se il secondo revisore dice che il distrattore scelto è difendibile → sospesa con «altra opzione».
- J-N (09/12, giudici v3): rilievo che nomina solo distrattori anche con «implausibili» → pronta; «l'opzione B è anch'essa corretta» → sospesa;
  rilievo a parole senza lettere → lo decide il secondo revisore (pronta se non trova problemi, sospesa col suo esito se ne trova);
  «la risposta corretta deve essere: <la stessa>» → conferma, pronta.
- Q-R (09/12, giudici v4): «quale affermazione è falsa…»: i distrattori sono veri apposta; il secondo revisore lo sa («forma: negativa») e un
  distrattore «non sbagliato» non sospende la domanda se il cieco l'ha risolta; in forma positiva sì.
- O-P (09/12, giudici v4): il cieco scrive negli errori «…41% di c, corrispondente all'opzione D» (D giusta) → conferma, pronta; con una negazione → sospesa.
- S-U (09/12 notte, giudici v5: 7-11 buone su 17 sospese): «Le opzioni A, C, D ed E non descrivono correttamente… L'opzione B è corretta» con B giusta
  → conferma, pronta; «non descrivono correttamente» non è «anch'essa corretta»; «l'opzione C è corretta» con C distrattore → sospesa.
- V-X (stesse sospese: «manca l'apostrofo in 'del professionista'»): un rilievo SOLO d'italiano del cieco va al secondo revisore come «correggi»
  (stessa chiamata): se lo corregge → pronta col testo nuovo; se non trova l'errore e non segnala problemi → pronta; se conferma un problema
  senza correggerlo → non pronta.
- Y-Z (09/12 notte, giudici v5: 2 buone su 3 sospese così): il cieco sceglie un distrattore E scrive un rilievo di contenuto → arbitra il secondo
  revisore, che riceve il rilievo («rilievo_cieco»): pronta se conferma il distrattore sbagliato senza problemi, sospesa se gli dà ragione.
- E: nessun errore JS. Servizi simulati: mock del cervello (test/mock_cervello.py) con il revisore cieco riscritto qui."""
import os
from playwright.sync_api import sync_playwright
from comune import servi
from mock_cervello import MOCK_CERVELLO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# il mock scrive la corretta come «Giusta…»; qui si riscrivono l'esito cieco e si aggiunge l'applicazione alle domande
RIL = r"""
window.mockRil = modo => { const base = mockCervello({ prov: 'mock', sbaglia: modo.startsWith('cieca') ? () => true : undefined,
    ripara: modo === 'italiano-vero' ? d => ({ domanda: d.domanda.replace(/ risulta corretta/, ' è corretta') }) : undefined }); window._corr = '';
  return async (m, o) => { const sys = m[0].content, us = m[m.length - 1].content;
    if (sys.includes('revisore delle correzioni')) { window._corr = us;
      if (modo === 'negativa' || modo === 'positiva-vero') { const v = JSON.parse(us.split('\n')[1]);   // scambia «sbagliato» con «falso»: i distrattori veri sembrano corretti
        return { prov: 'mock', modello: 'mock', j: { correzioni: v.map(d => ({ i: d.i, corretta_ok: true, perche_ok: [true, true, true, true], passaggi_ok: true, distrattori_errati: [false, true, true, true], problema: '' })) } }; }
      if (modo === 'italiano-no') { const v = JSON.parse(us.split('\n')[1]);
        return { prov: 'mock', modello: 'mock', j: { correzioni: v.map(d => ({ i: d.i, corretta_ok: true, perche_ok: [true, true, true, true], passaggi_ok: true, distrattori_errati: [true, true, true, true], problema: 'L\'errore di concordanza c\'è.' })) } }; }
      if (modo === 'conferma-no' || modo === 'stessa') { const v = JSON.parse(us.split('\n')[1]);
        return { prov: 'mock', modello: 'mock', j: { correzioni: v.map(d => ({ i: d.i, corretta_ok: false, perche_ok: [true, true, true, true], passaggi_ok: true, distrattori_errati: [true, true, true, true],
          problema: modo === 'stessa' ? "La risposta corretta deve essere: '" + d.corretta + "'. La fonte lo conferma." : 'Manca la condizione sulle frequenze attese.' })) } }; }
      if (modo.startsWith('cieca')) { const v = JSON.parse(us.split('\n')[1]);
        return { prov: 'mock', modello: 'mock', j: { correzioni: v.map(d => ({ i: d.i, corretta_ok: true, perche_ok: [true, true, true, true], passaggi_ok: true, problema: '',
          distrattori_errati: [1, 2, 3, 4].map(n => modo.startsWith('cieca-si') || n !== d.scelto_alla_cieca) })) } }; } }
    const r = await base(m, o);
    if (r.j && Array.isArray(r.j.domande) && modo === 'negativa') r.j.domande.forEach(d => { d.q = 'Quale delle seguenti affermazioni sul test del chi quadrato è falsa?'; });
    if (r.j && Array.isArray(r.j.domande) && modo === 'positiva-vero') r.j.domande.forEach(d => { d.q = 'Quale affermazione sul test del chi quadrato è corretta?'; });
    if (r.j && Array.isArray(r.j.domande)) { r.j.applicazioni = ['Chi quadrato — calcola il valore critico']; r.j.domande.forEach(d => { d.applicazione = 'Chi quadrato — calcola il valore critico'; }); }
    if (us.startsWith('Risolvi ogni domanda')) { window._appRev = us.includes('Applicazione da verificare: Chi quadrato');
      const blocchi = us.split(/\n(?=\d+\) )/).filter(b => /^\d+\) /.test(b));
      r.j.esiti.forEach(x => { const bl = blocchi.find(b => b.startsWith(x.i + ') ')) || '', g = (bl.match(/\n\s+([A-E])\) Giusta/) || [0, 'A'])[1];
        const altre = 'ABCDE'.split('').filter(l => l !== g).slice(0, 3);
        if (modo === 'distrattori') x.errori_contenuto = 'Le opzioni ' + altre[0] + ', ' + altre[1] + ' ed ' + altre[2] + ' sono errate o irrilevanti secondo la fonte.';
        if (modo === 'corretta') x.errori_contenuto = 'L\'opzione ' + g + ' è errata: la fonte dice altro.';
        if (modo === 'implausibili') x.errori_contenuto = 'I distrattori ' + altre[0] + ' e ' + altre[1] + ' sono implausibili secondo la fonte.';
        if (modo === 'distrattore-vero') x.errori_contenuto = 'L\'opzione ' + altre[0] + ' è anch\'essa corretta secondo la fonte.';
        // 09/12 (giudici v4): il cieco ripete la corretta con la sua lettera nel campo errori → conferma; con una negazione resta un rilievo
        const tg = ((bl.match(new RegExp('\\n\\s+' + g + '\\) ([^\\n]*)')) || [])[1] || '').trim();
        if (modo === 'conferma-lettera') x.errori_contenuto = 'La fonte indica che ' + tg + ', corrispondente all\'opzione ' + g + '.';
        if (modo === 'nega-lettera') x.errori_contenuto = 'La fonte non dice che ' + tg + ': l\'opzione ' + g + ' è errata.';
        if (modo === 'negativa' || modo === 'positiva-vero') x.errori_contenuto = 'La fonte afferma che il valore critico vale 5,99 con due gradi di libertà.';
        if (modo === 'conferma' || modo === 'conferma-no') x.errori_contenuto = 'La fonte afferma che il valore critico vale 5,99 con due gradi di libertà.';
        if (modo === 'applicazione') x.applicazione_verificata = false;
        if (modo.endsWith('-cont')) x.errori_contenuto = 'La fonte dice che il valore critico vale 5,99 solo con due gradi di libertà.';
        // 09/12 notte (giudici v5): conferma esplicita della lettera giusta, negazioni di «correttamente», rilievi d'italiano
        const tutte4 = 'ABCDE'.split('').filter(l => l !== g);
        if (modo === 'conferma-esplicita') x.errori_contenuto = 'Le opzioni ' + tutte4.slice(0, 3).join(', ') + ' ed ' + tutte4[3] + ' non descrivono correttamente il valore critico. L\'opzione ' + g + ' è corretta perché la fonte lo afferma.';
        if (modo === 'non-correttamente') x.errori_contenuto = 'Le opzioni ' + altre[0] + ', ' + altre[1] + ' ed ' + altre[2] + ' non descrivono correttamente il test secondo la fonte.';
        if (modo === 'distrattore-corretto') x.errori_contenuto = 'L\'opzione ' + altre[0] + ' è corretta secondo la fonte.';
        if (modo.startsWith('italiano')) x.errori_italiano = 'Manca l\'apostrofo in «risulta corretta».';
        // 09/12 (giudici: 3 buone sospese per «Esito incompleto»): forme diverse dello stesso esito, non difetti della domanda
        if (modo === 'forme') { x.ambigua = 'false'; x.errori_contenuto = null; delete x.errori_italiano; x.risposta = 'Opzione ' + x.risposta + ') ' + 'testo'; }
        if (modo === 'senza-risposta') delete x.risposta; });
    }
    return r; }; };
0
"""
GIRO = """async ([modo]) => { const acc = CodaQuiz.accountAttuale(); await CodaQuiz.svuotaTutto();
  const l = await CodaQuizRunner.creaDaTesto(acc, 'Il test del chi quadrato confronta frequenze osservate e attese: con 2 gradi di libertà e alfa 0,05 il valore critico è 5,99. Le frequenze attese devono essere almeno 5 in ogni cella.', { quantita: 1, materia: 'Statistica', maxPerBatch: 1 }, 'ril-' + modo);
  const chiama = mockRil(modo); let r, k = 0;
  do { r = await CodaQuizRunner.avanza(acc, 'ril', { chiama, soloLavori: [l.id] }); } while (r.esito === 'checkpoint' && ++k < 1);
  const x = (await CodaQuiz.lista(acc)).find(y => y.id === l.id);
  return { pronte: (x.risultati || []).length, q: (x.risultati || []).map(d => d.domanda || d.q), appRev: window._appRev, app: (x.risultati || []).map(d => d.applicazione || ''), sospese: (x.revisioni || x.sospese || []).map(s => (s.motivi || [s.motivo]).join(' · ')), corr: window._corr }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort()); ctx.add_init_script(MOCK_CERVELLO)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate("caricaStrumentiQuiz()"); pg.wait_for_function("() => typeof CodaQuiz !== 'undefined' && typeof CodaQuizRunner !== 'undefined'")
    pg.evaluate(RIL)
    di = pg.evaluate(GIRO, ['distrattori'])
    ok(di['pronte'] == 1 and not di['sospese'], 'A: errore che nomina solo distrattori → pronta (%d, %s)' % (di['pronte'], di['sospese']))
    co = pg.evaluate(GIRO, ['corretta'])
    ok(co['pronte'] == 0 and any(m.startswith('contenuto:') for m in co['sospese']), 'B: errore sulla lettera della corretta → sospesa (%s)' % co['sospese'])
    ap = pg.evaluate(GIRO, ['applicazione'])
    ok(ap['appRev'] and ap['pronte'] == 1 and ap['app'] == [''] and not ap['sospese'], 'C: applicazione non confermata → pronta senza etichetta (revisore l’ha vista: %s; %d, %s, %s)' % (ap['appRev'], ap['pronte'], ap['app'], ap['sospese']))
    c = di['corr']
    ok('"citazioni":["' in c and '"f":' not in c, 'D: al secondo revisore solo il testo citato (%s…)' % c[c.find('"citazioni"'):c.find('"citazioni"') + 70])
    cl = pg.evaluate(GIRO, ['conferma-lettera'])
    ok(cl['pronte'] == 1 and not cl['sospese'], 'O: il cieco ripete la corretta con la sua lettera nel campo errori → conferma, pronta (%d, %s)' % (cl['pronte'], cl['sospese']))
    nl = pg.evaluate(GIRO, ['nega-lettera'])
    ok(nl['pronte'] == 0 and any(m.startswith('contenuto:') for m in nl['sospese']), 'P: la stessa frase con una negazione → sospesa (%s)' % nl['sospese'])
    ng = pg.evaluate(GIRO, ['negativa'])
    ok(ng['pronte'] == 1 and not ng['sospese'] and '"forma":"negativa"' in ng['corr'] and 'affermazioni VERE' in ng['corr'], 'Q: «quale è falsa…»: il secondo revisore sa che i distrattori sono veri; un distrattore «non sbagliato» non la sospende (%d, %s)' % (ng['pronte'], ng['sospese']))
    pv = pg.evaluate(GIRO, ['positiva-vero'])
    ok(pv['pronte'] == 0 and any('anch' in m for m in pv['sospese']) and '"forma"' not in pv['corr'], 'R: la stessa risposta su una domanda in forma positiva → sospesa (%s)' % pv['sospese'])
    cs = pg.evaluate(GIRO, ['cieca-si'])
    ok(cs['pronte'] == 1 and '"scelto_alla_cieca":' in cs['corr'] and not cs['sospese'], 'F: il cieco sceglie un distrattore, il secondo revisore conferma che è sbagliato → pronta (%d, %s)' % (cs['pronte'], cs['sospese']))
    cn = pg.evaluate(GIRO, ['cieca-no'])
    ok(cn['pronte'] == 0 and any('altra opzione' in m for m in cn['sospese']), 'G: il secondo revisore dà ragione al cieco → sospesa (%s)' % cn['sospese'])
    fo = pg.evaluate(GIRO, ['forme'])
    ok(fo['pronte'] == 1 and not fo['sospese'], 'H: «false» come testo, errori nulli o assenti, «Opzione B) …» → pronta (%d, %s)' % (fo['pronte'], fo['sospese']))
    sr = pg.evaluate(GIRO, ['senza-risposta'])
    ok(sr['pronte'] == 0 and any('incompleto' in m for m in sr['sospese']), 'I: senza la risposta del cieco resta sospesa (%s)' % sr['sospese'])
    # 09/12 (giudici v3: 6-10 buone su 23 sospese per rilievi del cieco che confermano la risposta o descrivono i distrattori)
    im = pg.evaluate(GIRO, ['implausibili'])
    ok(im['pronte'] == 1 and not im['sospese'], 'J: «i distrattori B e D sono implausibili» (solo distrattori) → pronta (%d, %s)' % (im['pronte'], im['sospese']))
    dv = pg.evaluate(GIRO, ['distrattore-vero'])
    ok(dv['pronte'] == 0 and any(m.startswith('contenuto:') for m in dv['sospese']), 'K: «l\'opzione B è anch\'essa corretta» → sospesa (%s)' % dv['sospese'])
    cf = pg.evaluate(GIRO, ['conferma'])
    ok(cf['pronte'] == 1 and not cf['sospese'] and '"corretta":' in cf['corr'], 'L: rilievo a parole senza lettere → al secondo revisore, che non trova problemi → pronta (%d, %s)' % (cf['pronte'], cf['sospese']))
    cn2 = pg.evaluate(GIRO, ['conferma-no'])
    ok(cn2['pronte'] == 0 and any(m.startswith('Correzione:') for m in cn2['sospese']), 'M: rilievo a parole e il secondo revisore trova un problema → sospesa con il suo esito (%s)' % cn2['sospese'])
    st = pg.evaluate(GIRO, ['stessa'])
    ok(st['pronte'] == 1 and not st['sospese'], 'N: «la corretta deve essere: <la stessa>» → è una conferma, pronta (%d, %s)' % (st['pronte'], st['sospese']))
    ce = pg.evaluate(GIRO, ['conferma-esplicita'])
    ok(ce['pronte'] == 1 and not ce['sospese'], 'S: «le opzioni … non descrivono correttamente; l\'opzione <giusta> è corretta» → conferma, pronta (%d, %s)' % (ce['pronte'], ce['sospese']))
    nc = pg.evaluate(GIRO, ['non-correttamente'])
    ok(nc['pronte'] == 1 and not nc['sospese'], 'T: «i distrattori … non descrivono correttamente» → descrive i distrattori, pronta (%d, %s)' % (nc['pronte'], nc['sospese']))
    dc = pg.evaluate(GIRO, ['distrattore-corretto'])
    ok(dc['pronte'] == 0 and any(m.startswith('contenuto:') for m in dc['sospese']), 'U: «l\'opzione <distrattore> è corretta» → sospesa (%s)' % dc['sospese'])
    itf = pg.evaluate(GIRO, ['italiano-falso'])
    ok(itf['pronte'] == 1 and not itf['sospese'] and 'italiano:' in itf['corr'], 'V: rilievo d\'italiano che il secondo revisore non conferma → pronta (%d, %s, chiesto: %s)' % (itf['pronte'], itf['sospese'], 'italiano:' in itf['corr']))
    itv = pg.evaluate(GIRO, ['italiano-vero'])
    ok(itv['pronte'] == 1 and itv['q'] and ' è corretta' in itv['q'][0], 'W: rilievo d\'italiano corretto dal secondo revisore nella stessa chiamata → pronta col testo nuovo (%d, %s)' % (itv['pronte'], itv['q']))
    itn = pg.evaluate(GIRO, ['italiano-no'])
    ok(itn['pronte'] == 0, 'X: errore d\'italiano confermato e non corretto → non pronta (%d, %s)' % (itn['pronte'], itn['sospese']))
    cc = pg.evaluate(GIRO, ['cieca-si-cont'])
    ok(cc['pronte'] == 1 and '"rilievo_cieco":' in cc['corr'] and '"scelto_alla_cieca":' in cc['corr'], 'Y: distrattore scelto alla cieca + rilievo di contenuto, il secondo revisore lo smentisce → pronta (%d, %s)' % (cc['pronte'], cc['sospese']))
    cnc = pg.evaluate(GIRO, ['cieca-no-cont'])
    ok(cnc['pronte'] == 0 and cnc['sospese'], 'Z: lo stesso, il secondo revisore dà ragione al cieco → sospesa (%s)' % cnc['sospese'])
    ok(not pagina_err, 'E: nessun errore JS (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
