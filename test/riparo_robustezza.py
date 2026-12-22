"""23/12/2026, caccia agli errori, zona sicurezza e robustezza (diario/progetti/caccia-errori-22-12.md). Dati inventati, AI e rete simulate.
- D-1 un esame senza data, una mappa senza nodi o un ripasso senza riferimento non fermano l'app, nemmeno se sono già salvati; restano da parte.
- D-2 il file di backup non contiene il codice delle notifiche e, importandone uno di un altro, restano le notifiche di qui.
  Il proprio backup su un dispositivo nuovo, poi collegato a Drive, non cancella il codice sugli altri (regressione trovata da D).
- D-3 risposte dell'AI troncate: il lotto si dimezza e alla quarta di fila il lavoro va in pausa (Claude e gratuiti); una risposta buona azzera il conto.
- D-4 Wind: ciò che crea chiede un tocco, senza conferma si apre al massimo una schermata, la pagina è segnata come materiale.
Uso: python3 test/riparo_robustezza.py"""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, wind
from mock_cervello import MOCK_CERVELLO

srv, base = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist'))
URL = ruolo_url(base + 'index.html', 'ospite')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

ROTTI = [{'id': 'es-rotto', 'type': 'esame', 'updatedAt': 5, 'nome': 'Appello, data da definire'}, {'id': 'mp-rotta', 'type': 'mappa', 'updatedAt': 5, 'titolo': 'M'}, {'id': 'mem-rotta', 'type': 'memoria', 'updatedAt': 5, 'due': '2026-12-01'}]
CODA = """async tipo => { await caricaStrumentiQuiz(); await CodaQuiz.svuotaTutto(); const acc = CodaQuiz.accountAttuale(); let ora = Date.now(), n = 0; const chieste = [];
  await CodaQuiz.aggiungi(acc, { tipo: 'testo', id: 'testo-x', versione: 'sha256:' + 'a'.repeat(64) }, { quantita: 8, materia: 'Statistica', argomento: 'Chi quadrato', step: '1', microstep: '1.1', maxPerBatch: 8 }, ora, { pagine: [{ n: 1, testo: TESTO.repeat(4) }], pagineVuote: 0 });
  const buona = mockCervello({ prov: 'mock' }), stato = async () => (await CodaQuiz.lista(acc))[0];
  for (let i = 0; i < 9 && !/pausa|completato/.test((await stato()).stato); i++) { ora += 36e5;
    await CodaQuizRunner.avanza(acc, 'prova', { ora: () => ora, chiama: async (m, o) => { n++; chieste.push(CodaQuiz.guasti ? CodaQuiz.guasti(await stato()) : -1);
      if (tipo === 'misto' && n >= 3 && !((await stato()).checkpoint || []).length) return buona(m, o); throw Object.assign(new Error('Claude ha risposto con un JSON illeggibile (risposta troncata).'), { transitorio: true }); } }); }
  const l = await stato(); return { stato: l.stato, n, chieste, motivo: l.ultimoErrore || '' }; }"""
TESTO = 'Il test del chi quadrato confronta frequenze osservate e attese in ogni cella della tabella. Con 2 gradi di libertà e alfa 0,05 il valore critico è 5,99. '

GRATIS = """async () => { await caricaStrumentiQuiz(); await CodaQuiz.svuotaTutto(); const acc = CodaQuiz.accountAttuale(); let ora = Date.now(), passi = 0; localStorage.setItem('imc-groq-chiave', 'gsk_' + 'x'.repeat(48));
  await CodaQuiz.aggiungi(acc, { tipo: 'testo', id: 'testo-g', versione: 'sha256:' + 'b'.repeat(64) }, { quantita: 8, materia: 'Statistica', argomento: 'Chi quadrato', step: '1', microstep: '1.1', maxPerBatch: 8 }, ora, { pagine: [{ n: 1, testo: TESTO.repeat(4) }], pagineVuote: 0 });
  const vero = window.fetch, t = Date.now; Date.now = () => ora; window.fetch = async u => new Response(JSON.stringify(/models$/.test(String(u)) ? { data: [{ id: 'openai/gpt-oss-120b' }, { id: 'openai/gpt-oss-20b' }] } : { choices: [{ message: { content: 'Ecco le domande: uno, due' }, finish_reason: 'stop' }] }));
  const stato = async () => (await CodaQuiz.lista(acc))[0]; for (let i = 0; i < 9 && (await stato()).stato !== 'in_pausa'; i++) { ora += 864e5; passi++; await CodaQuizRunner.avanza(acc, 'prova', { ora: () => ora }); }
  Date.now = t; window.fetch = vero; localStorage.removeItem('imc-groq-chiave'); const l = await stato(); return { stato: l.stato, passi, motivo: l.ultimoErrore || '' }; }"""
QUI = os.path.dirname(os.path.abspath(__file__)); FINTO = open(os.path.join(QUI, 'sync.py'), encoding='utf8').read(); FINTO = FINTO[FINTO.index('FINTO = r"""') + 12:]; FINTO = FINTO[:FINTO.index('"""')]

risposta, viste = {'j': {}}, []
def anthropic(route):
    cors = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'content-type': 'application/json'}
    if route.request.method == 'OPTIONS': route.fulfill(status=204, headers=cors); return
    c = json.loads(route.request.post_data or '{}'); viste.append(c)
    route.fulfill(status=200, headers=cors, body=json.dumps({'model': c['model'], 'stop_reason': 'end_turn', 'content': [{'type': 'text', 'text': json.dumps(risposta['j'])}], 'usage': {'input_tokens': 100, 'output_tokens': 20}}))

with sync_playwright() as pw:
    br = pw.chromium.launch()
    def pagina():
        ctx = br.new_context(viewport={'width': 390, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', accept_downloads=True); ctx.route('https://**/*', lambda r: r.abort()); ctx.route('https://api.anthropic.com/**', anthropic)
        ctx.add_init_script(MOCK_CERVELLO + '\nwindow.__mascotteAuto = true; window.TESTO = ' + json.dumps(TESTO)); pg = ctx.new_page(); pg.set_default_timeout(9000); e = []; pg.on('pageerror', lambda x: e.append(str(x)))
        pg.goto(URL); pg.wait_for_selector('.tabbar'); return ctx, pg, e
    # D-1: come scriveva la versione vecchia, direttamente nell'archivio del dispositivo, poi si riapre
    ctx, pg, e = pagina(); pg.evaluate("l => DB.salva(l)", ROTTI); pg.reload()
    try: pg.wait_for_selector('.tabbar', timeout=6000); viva = True
    except Exception: viva = False
    ok(viva, 'D-1 con i tre record rotti già salvati l’app si riavvia')
    if viva:
        for v in ('oggi', 'cal', 'studio', 'appunti', 'altro'): pg.evaluate("v => vai(v)", v)
        pg.evaluate("l => { Stato.unisci(l); }", [dict(r, id=r['id'] + '2') for r in ROTTI]); pg.evaluate("vai('oggi')")
        ok(not e and pg.locator('.tabbar').count() == 1 and 'non si apre' not in pg.inner_text('body'), 'D-1 nessuna vista guasta, nemmeno se arrivano da un backup o da Drive (%s)' % e[:2])
        ok(pg.evaluate("() => Stato.esportaTutto().filter(r => /rott/.test(r.id)).length") == 6, 'D-1 i record restano da parte: niente si perde')
        n = pg.evaluate("() => { Studio.importa({ formato: 'pacchetto-studio', tipo: 'step', id: 'prova-x', step: 900, titolo: 'X', aggiornato: '2026-12-01', risorse: { libri: {}, quiz: {} }, materie: [], esami: [{ id: 'es-p1', nome: 'Senza data' }, { id: 'es-p2', nome: 'Con data', data: '2027-01-20' }] }); return Stato.tutti('esame').map(x => x.id); }")
        ok(n == ['es-p2'], 'D-1 da un pacchetto entra solo l’esame con la data (%s)' % n)
    ctx.close()
    # D-2
    ctx, pg, e = pagina(); pg.evaluate("() => { const i = imp(); i.ntfy = true; i.ntfyTopic = 'codice-mio-segreto'; i.tema = 'scuro'; Stato.salva(i); }")
    with pg.expect_download() as d: pg.evaluate("() => { void scaricaDati('prova'); }")
    f = open(d.value.path(), encoding='utf-8').read(); ok('codice-mio-segreto' not in f and '"scuro"' in f, 'D-2 il codice delle notifiche non è nel file, il resto delle impostazioni sì')
    altro = json.loads(f); i = next(r for r in altro['records'] if r['type'] == 'impostazioni'); i.update(ntfy=True, ntfyTopic='codice-di-un-altro', tema='chiaro', updatedAt=i['updatedAt'] + 60000)
    pg.evaluate("async t => { await caricaChunk('backup.js', () => typeof Backup !== 'undefined'); await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined'); void Backup.importa([new File([t], 'x.json')]); }", json.dumps(altro))
    pg.get_by_role('button', name='Ripristina tutto').click(); pg.wait_for_function("() => imp().tema === 'chiaro'")
    ok(pg.evaluate("() => [imp().ntfy, imp().ntfyTopic]") == [True, 'codice-mio-segreto'], 'D-2 importato il file di un altro: il codice resta il mio (%s)' % pg.evaluate("() => imp().ntfyTopic"))
    # D-2: un'ora più vecchia della base deve restare tale, se no il risultato dipende da chi unisce per primo (caso trovato da D)
    r = pg.evaluate("""() => { let s = 7; const c = () => (s = (s * 16807) % 2147483647) / 2147483647, cp = x => JSON.parse(JSON.stringify(x)), U = (a, b) => UnioneCampi.unisci(cp(a), cp(b)), v = z => JSON.stringify([z.ntfyTopic ?? null, z.tema ?? null, z.scala ?? null]); let ordine = 0, persi = 0;
      for (let i = 0; i < 1500; i++) { const t = () => 1000 + Math.floor(c() * 40), base = { id: 'impostazioni', type: 'impostazioni', updatedAt: t(), tema: 'auto' };
        const A = { ...base, updatedAt: base.updatedAt + 5, ntfyTopic: 'mio', tema: 'scuro' }; UnioneCampi.segna(A, base);
        const file = { ...cp(A), ntfyTopic: undefined, updatedAt: c() < .5 ? A.updatedAt : t() + 40 }, N = UnioneCampi.notifiche(file, { ...base, updatedAt: 1 }), X = { ...cp(base), updatedAt: base.updatedAt + 9, scala: 1.1 }; UnioneCampi.segna(X, base);
        const r = [U(U(A, N), X), U(U(N, X), A), U(U(X, A), N), U(A, U(X, N))].map(v); if (new Set(r).size > 1) ordine++; if (r.some(x => !x.includes('mio'))) persi++; }
      return { ordine, persi }; }""")
    ok(r == {'ordine': 0, 'persi': 0}, 'D-2 1500 storie su tre dispositivi: stesso risultato in ogni ordine, nessun codice perso %s' % r); ctx.close()
    # D-2, regressione R-1: A con notifiche e Drive → backup → dispositivo nuovo → Drive → A
    for modo in ('Unisci', 'Ripristina tutto'):
        d = {'files': {}, 'next': 1, 'log': []}
        def disp():
            c = br.new_context(bypass_csp=True, service_workers='block', viewport={'width': 390, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', accept_downloads=True); x = c.new_page()
            for u in ('**/accounts.google.com/**', '**/apis.google.com/**'): c.route(u, lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
            x.add_init_script('window.__drive = ' + json.dumps(d) + ';' + FINTO); x.goto(base + 'index.html'); x.wait_for_selector('.tabbar'); return x
        def sinc(x):
            x.evaluate("d => { Object.assign(window.__drive, d); window.__drive.log = []; }", d); x.evaluate("() => Drive.sincronizza(true)"); x.wait_for_function("() => Drive.stato.sync === 'ok'"); z = x.evaluate("() => window.__drive"); d.update(files=z['files'], next=z['next'])
        A = disp(); A.evaluate("() => { const i = imp(); i.ntfy = true; i.ntfyTopic = 'codice-di-A'; i.accento = '#2fbf8f'; return Stato.salva(i); }"); sinc(A)
        with A.expect_download() as f: A.evaluate("() => { void scaricaDati('prova'); }")
        N = disp(); N.evaluate("async t => { await caricaChunk('backup.js', () => typeof Backup !== 'undefined'); await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined'); void Backup.importa([new File([t], 'x.json')]); }", open(f.value.path(), encoding='utf-8').read())
        N.get_by_role('button', name=modo, exact=True).click(); N.wait_for_function("() => imp().accento === '#2fbf8f'"); sinc(N); sinc(A); sinc(N); r = [x.evaluate("() => [imp().ntfy, imp().ntfyTopic]") for x in (A, N)]
        ok(r == [[True, 'codice-di-A']] * 2, 'D-2 il proprio backup su un dispositivo nuovo («%s»), poi Drive: il codice resta su tutti e due %s' % (modo, r)); A.context.close(); N.context.close()
    # D-3
    ctx, pg, e = pagina(); r = pg.evaluate(CODA, 'sempre')
    ok(r['stato'] == 'in_pausa' and r['n'] == 4 and 'Quattro risposte' in r['motivo'], 'D-3 sempre troncata: 4 chiamate, poi in pausa col motivo (%s)' % r)
    ok(r['chieste'] == [0, 1, 2, 3], 'D-3 a ogni guasto il lotto si dimezza (guasti %s)' % r['chieste'])
    r = pg.evaluate(CODA, 'misto'); ok(r['chieste'][:3] == [0, 1, 2] and 0 in r['chieste'][3:], 'D-3 una risposta buona azzera il conto (%s)' % r)
    r = pg.evaluate(GRATIS); ok(r['stato'] == 'in_pausa' and r['passi'] == 4, 'D-3 con i gratuiti, risposta che non è JSON: pausa dopo 4 passi (%s)' % r); ctx.close()
    # D-4
    ctx, pg, e = pagina(); pg.evaluate("() => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); localStorage.setItem('imc-claude-chiave', 'sk-ant-prova'); }"); pg.wait_for_function("() => typeof Mascotte !== 'undefined'")
    risposta['j'] = {'risposta': 'Ecco.', 'azioni': [{'tipo': 'mappa', 'titolo': 'X'}, {'tipo': 'lezione_audio'}, {'tipo': 'pacchetti'}]}
    n0 = pg.evaluate("() => Stato.tutti('appunto').length + Stato.tutti('mappa').length"); wind(pg).click(); pg.wait_for_selector('.masc-chat')
    pg.get_by_label('Messaggio per la mascotte').fill('riassumi questa pagina'); pg.keyboard.press('Enter'); pg.wait_for_function("() => /Ecco\\./.test(document.querySelector('.masc-chat').innerText)")
    ok(pg.locator('.masc-azione').count() == 2 and pg.evaluate("() => Stato.tutti('appunto').length + Stato.tutti('mappa').length") == n0, 'D-4 mappa e lezione audio chiedono un tocco e non creano nulla (%d schede)' % pg.locator('.masc-azione').count())
    risposta['j'] = {'risposta': 'Fatto due.', 'azioni': [{'tipo': 'apri', 'vista': 'calendario'}, {'tipo': 'apri', 'vista': 'biblioteca'}]}
    ok(pg.locator('.masc-chat').count() == 1, 'D-4 la chat resta aperta')
    pg.get_by_label('Messaggio per la mascotte').fill('apri tutto'); pg.keyboard.press('Enter'); pg.wait_for_function("() => UI.scheda === 'cal'")
    ok(pg.evaluate("() => new Promise(r => setTimeout(() => r(UI.scheda), 600))") == 'cal', 'D-4 di due schermate chieste insieme si apre solo la prima'); ctx.close(); br.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
