"""S2 (23/12/2026): un mazzo a un compagno, in un file. Dati inventati, condivisione del telefono simulata.
1 nel file entra solo l'elenco chiuso (ogni campo privato è riempito con un segnaposto: non ne esce nessuno); 2 email, telefoni e codici fiscali restano fuori finché non si spuntano;
3 andata e ritorno: sotto-mazzi, completamenti, inverse, stesso ordine; 4 file ostile: script, __proto__, campi in più, immagini che chiamano un server, troppo grande; 5 stesso file due volte: si chiede; 6 a 360 px."""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
srv, base = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
FOTO = os.environ.get('FOTO')
SEMINA = """async () => { const P = 'SEGNAPOSTO', priv = { acc: P + '@example.com', concetto: P, ctx: P, gen: P, origine: { domande: [P], scheda: P }, campoDiDomani: P };
  const mz = (id, nome, padre) => ({ id, type: 'mazzo', updatedAt: 1234567, nome, padre, sub: P, micro: P, fonte: { id: P, tipo: 'file', agg: P }, tenuto: true, condiviso: P, acc: P });
  const c = (id, mazzo, f, r, x) => ({ id: P + id, type: 'carta', updatedAt: 7654321, mazzo, f, r, tipo: /\\{\\{/.test(f) ? 'cloze' : 'base', ...priv, ...x });
  localStorage.setItem('imc-email', JSON.stringify(P + '@example.com'));
  const l = [mz('mz-x', '⚠️ Cuore'), mz('mz-y', 'Valvole · errori', 'mz-x'), c(1, 'mz-x', 'Quante camere ha il cuore?', 'Quattro', { inversa: true, tag: 'anatomia' }), c(2, 'mz-x', 'Il {{nodo del seno}} dà il {{ritmo}}', ''),
    c(3, 'mz-x', 'Che cos’è? ![fig](drive:' + P + ')', 'La sistole ![x](https://' + P + '.example/a.png)', { tag: 'errore' }), c(4, 'mz-y', 'Valvola a sinistra?', 'Mitrale\\n\\nHa due lembi, a < b & c'),
    c(5, 'mz-y', 'Chi chiamo?', 'Anna, 347 1234567 o anna.prova@example.org'), c(6, 'mz-y', 'Paziente', 'CF RSSMRA80A01H501U'), c(7, 'mz-y', 'Quanto fa 1.234.567.890 + 2024-10-12?', 'numeri, non telefoni: 0,0035 e 120/80')];
  Stato.unisci(l); Stato.unisci([{ id: 'mem-cr-' + P + '1', type: 'memoria', updatedAt: 5, er: 'carta:' + P + '1', d: 5, s: 9, due: '2030-01-01', ultimo: '2026-12-01', n: 3, lapsi: 1, log: [['2026-12-01', 1]] }]);
  await conCondividi(); window.__file = []; navigator.canShare = () => true; navigator.share = async x => { __file.push({ nome: x.files[0].name, tipo: x.files[0].type, testo: await x.files[0].text(), altro: Object.keys(x) }); }; }"""
CARTE = "nome => { const m = Carte.mazzi().filter(m => m.nome === nome).at(-1), g = m => [m.nome, Stato.tutti('carta').filter(c => c.mazzo === m.id).map(c => [c.f, c.r, c.tipo, !!c.inversa, c.tag || '']), Carte.figli(m.id).map(g)]; return m && g(m); }"
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block'); fuori = []
    ctx.route('https://**/*', lambda r: (fuori.append(r.request.url), r.abort())); pg = ctx.new_page(); pe = []; pg.on('pageerror', lambda e: pe.append(str(e)))
    pg.goto(ruolo_url(base + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar'); pg.evaluate("() => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); const i = imp(); i.scala = 1.25; void Stato.salva(i, true); applicaTema(); }"); pg.evaluate(SEMINA)
    fermo = lambda: pg.evaluate("() => Promise.all(document.getAnimations().filter(a => a.effect.getTiming().iterations !== Infinity).map(a => a.finished.catch(() => 0)))")
    pg.evaluate("() => opzioniMazzo(Stato.prendi('mz-x'))"); pg.get_by_role('button', name='Condividi o esporta').click(); pg.get_by_role('button', name='A un compagno').click(); f = pg.locator('[data-condividi]'); f.wait_for(); fermo(); t = f.inner_text()
    ok('7 carte in 2 mazzi' in t and '1 carta aveva un’immagine' in t and 'caso clinico' in t and pg.get_by_label('Nome del mazzo').input_value() == 'Cuore', 'l\'anteprima dice quante carte, l\'immagine che resta fuori, i nomi da rileggere (%s)' % t[:60].replace('\n', ' '))
    d = pg.locator('[data-dubbie] label'); ok(d.count() == 2 and pg.locator('[data-dubbie] mark').all_inner_texts() == ['347 1234567', 'anna.prova@example.org', 'RSSMRA80A01H501U'] and not pg.locator('[data-dubbie] input:checked').count(), 'telefono, email e codice fiscale in evidenza dentro la carta, fuori se non si spuntano; numeri e date no')
    ok(pg.evaluate("() => document.documentElement.scrollWidth <= 360 && [...document.querySelectorAll('[data-condividi], [data-condividi] *')].every(x => x.getBoundingClientRect().right <= 361)"), 'a 360 px e testo 1,25 niente esce dal foglio')
    if FOTO: pg.screenshot(path=FOTO + '/s2-anteprima.png'); f.evaluate('x => x.lastElementChild.scrollIntoView()'); pg.screenshot(path=FOTO + '/s2-anteprima2.png')
    pg.get_by_role('button', name='Condividi', exact=True).click(); pg.wait_for_function('() => __file.length === 1'); x = pg.evaluate('() => __file[0]'); j = json.loads(x['testo'])
    ok('SEGNAPOSTO' not in json.dumps(x) and '1234567' not in x['testo'] and '7654321' not in x['testo'] and 'errore' not in x['testo'].lower() and 'errori' not in x['testo'].lower(), 'nel file nessun campo privato, nessun id, data, account o traccia degli errori')
    chiavi = set(); [chiavi.update(o) for o in [j, *j['sotto'], *j['carte'], *j['sotto'][0]['carte']]]; ok(chiavi == {'formato', 'nome', 'carte', 'sotto', 'f', 'r', 'tag', 'inversa'} and x['altro'] == ['files'] and x['nome'] == 'Cuore (flashcard).txt', 'i campi sono solo quelli dell\'elenco (%s)' % sorted(chiavi))
    ok([len(j['carte']), len(j['sotto'][0]['carte']), j['sotto'][0]['nome']] == [3, 2, 'Valvole'], 'le due carte con dati personali non sono partite')
    # spuntata, parte
    pg.evaluate("() => CondividiMazzo.apri(Stato.prendi('mz-x'))"); pg.locator('[data-dubbie] input').first.check(); pg.get_by_label('Nome del mazzo').fill('Cuore per Marta'); pg.get_by_role('button', name='Condividi', exact=True).click(); pg.wait_for_function('() => __file.length === 2'); y = pg.evaluate('() => __file[1]'); ok('347 1234567' in y['testo'] and 'RSSMRA' not in y['testo'] and json.loads(y['testo'])['nome'] == 'Cuore per Marta', 'spuntata a mano, quella sola parte; il nome si cambia')
    pg.evaluate("() => CondividiMazzo.apri(Stato.prendi('mz-x'))"); pg.get_by_label('Nome del mazzo').fill('Cuore di anna.prova@example.org'); pg.get_by_role('button', name='Condividi', exact=True).click(); pg.get_by_text('Nel nome di un mazzo c’è').wait_for(); ok(pg.evaluate('() => __file.length') == 2, 'un\'email nel nome del mazzo: si ferma e lo dice'); pg.keyboard.press('Escape'); pg.wait_for_selector('[data-condividi]', state='detached')
    # senza condivisione del telefono: si scarica
    pg.evaluate("() => { navigator.canShare = () => false; CondividiMazzo.apri(Stato.prendi('mz-x')); }")
    with pg.expect_download() as dl: pg.get_by_role('button', name='Condividi', exact=True).click()
    ok(dl.value.suggested_filename == 'Cuore (flashcard).txt' and open(dl.value.path(), encoding='utf-8').read() == x['testo'], 'senza foglio di condivisione si scarica lo stesso file')

    # il compagno: un altro dispositivo, dal pulsante vero
    c2 = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block'); c2.route('https://**/*', lambda r: (fuori.append(r.request.url), r.abort())); q = c2.new_page(); q.on('pageerror', lambda e: pe.append(str(e))); q.goto(ruolo_url(base + 'index.html', 'ospite')); q.wait_for_selector('.tabbar'); q.evaluate("() => document.querySelectorAll('.aiuto').forEach(x => x.remove())")
    def ricevi(testo, nome='file.txt'):
        q.evaluate('() => { document.querySelectorAll(".avviso").forEach(x => x.remove()); void importaCarte(); }'); q.locator('.foglio input[type=file]').last.set_input_files([{'name': nome, 'mimeType': 'text/plain', 'buffer': testo.encode()}])
    ricevi(x['testo'], 'documento-senza-nome.txt'); q.locator('[data-ricevuto]').wait_for(); ok('5 carte in 2 mazzi' in q.inner_text('[data-ricevuto]') and not q.evaluate("() => Stato.tutti('carta').length"), 'chi riceve vede l\'anteprima, prima niente entra')
    if FOTO: q.evaluate("() => Promise.all(document.getAnimations().map(a => a.finished.catch(() => 0)))"); q.screenshot(path=FOTO + '/s2-ricevuto.png')
    q.get_by_role('button', name='Importa', exact=True).click(); q.wait_for_function("() => Stato.tutti('carta').length === 5"); r = q.evaluate(CARTE, 'Cuore')
    ok(r == ['Cuore', [['Quante camere ha il cuore?', 'Quattro', 'base', True, 'anatomia'], ['Il {{nodo del seno}} dà il {{ritmo}}', '', 'cloze', False, ''], ['Che cos’è?', 'La sistole', 'base', False, '']], [['Valvole', [['Valvola a sinistra?', 'Mitrale\n\nHa due lembi, a < b & c', 'base', False, ''], ['Quanto fa 1.234.567.890 + 2024-10-12?', 'numeri, non telefoni: 0,0035 e 120/80', 'base', False, '']], []]]], 'stesse carte, stesso ordine, sotto-mazzi, completamenti e inversa (%s)' % str(r)[:80])
    ok(q.evaluate("async () => { await conCondividi(); const m = Carte.mazzi().find(m => m.nome === 'Cuore'); return CondividiMazzo.scrivi(CondividiMazzo.puro(CondividiMazzo.grezzo(m))); }") == x['testo'], 'riesportato dal compagno, il file è identico'); ok(not q.evaluate("() => Stato.tutti('memoria').length"), 'e tutte sono da imparare')
    # due volte
    ricevi(x['testo']); q.get_by_text('«Cuore» c’è già').wait_for(); q.keyboard.press('Escape'); q.wait_for_selector('.dialogo', state='detached'); ok(q.evaluate("() => Stato.tutti('carta').length") == 5 and not q.locator('[data-ricevuto]').count(), 'stesso file due volte: chiede, «Annulla» non aggiunge niente')
    q.evaluate("async () => { const c = Stato.tutti('carta')[0]; c.r = 'Quattro, corretta da me'; await Stato.salva(c); const m = Carte.mazzi().find(m => m.nome === 'Cuore'); m.nome = 'Il mio cuore'; await Stato.salva(m); }"); ricevi(x['testo']); q.get_by_text('«Cuore» c’è già').wait_for(); q.get_by_role('button', name='Importa una copia').click(); q.locator('[data-ricevuto]').wait_for(); q.get_by_role('button', name='Importa', exact=True).click(); q.wait_for_function("() => Stato.tutti('carta').length === 10")
    ok(q.evaluate("() => Stato.tutti('carta').some(c => c.r === 'Quattro, corretta da me')"), 'lo riconosce anche se l\'ho rinominato e corretto; la copia non tocca il mio')
    # file ostile
    cattivo = '{"formato":"mazzo-flashcard","nome":"<img src=x onerror=window.__bucato=1>","__proto__":{"sporco":1},"id":"impostazioni","type":"impostazioni","carte":[{"f":"<script>window.__bucato=1</script>a","r":"<img src=x onerror=\\"window.__bucato=1\\">[b](javascript:window.__bucato=1) ![z](https://spia.example/p.png) ![a]![b](c)(https://spia.example/q.png)","__proto__":{"sporco":1},"constructor":{"prototype":{"sporco":1}},"id":"impostazioni","acc":"x","tipo":"evento","due":"2020-01-01"},null,7,"x",{"f":{"a":1},"r":[]},{"f":"solo fronte"}],"sotto":[null,{"nome":5,"carte":"no"}]}'
    ricevi(cattivo); q.locator('[data-ricevuto]').wait_for(); q.locator('[data-ricevuto] summary').click(); prima = q.evaluate('() => JSON.stringify(imp())'); q.get_by_role('button', name='Importa', exact=True).click(); q.wait_for_function("() => Stato.tutti('carta').length === 11")
    z = q.evaluate("() => { const c = Stato.tutti('carta').at(-1); UI.mazzoAperto = c.mazzo; vaiStudio('carte'); avviaCarte([c.mazzo]); return { chiavi: Object.keys(c).sort(), tipo: c.type, id: c.id, r: c.r, sporco: ({}).sporco, bucato: window.__bucato }; }"); q.locator('.carta').wait_for(); q.evaluate('() => new Promise(r => setTimeout(r, 300))')
    ok(z['tipo'] == 'carta' and z['id'].startswith('cr-') and z.get('sporco') is None and set(z['chiavi']) <= {'id', 'type', 'updatedAt', 'mazzo', 'f', 'r', 'tipo', 'inversa', 'tag', 'acc'} and 'spia' not in z['r'], 'file ostile: solo i campi ammessi, nessun prototipo toccato, nessuna immagine di altri (%s)' % z['chiavi'])
    ok(q.evaluate('() => window.__bucato === undefined') and q.evaluate('() => JSON.stringify(imp())') == prima and not any('spia' in u for u in fuori), 'nessuno script parte, le impostazioni non cambiano, nessuna richiesta al server indicato nel file')
    q.keyboard.press('Escape')
    for t, m in (('{"formato":"mazzo-flashcard","carte":[', 'il file è rovinato'), ('{"formato":"mazzo-flashcard","carte":[]}', 'non ha carte'), ('{"formato":"mazzo-flashcard","carte":[' + ','.join(['{"f":"a","r":"b"}'] * 5001) + ']}', 'più di 5.000 carte'), ('{"formato":"mazzo-flashcard","nome":"' + 'x' * 2100000 + '"}', 'supera 2 MB'), ('{"formato":"mazzo-flashcard","sotto":[' * 12 + ']}' * 12, 'troppi sotto-mazzi')):
        ricevi(t); q.get_by_text(m).first.wait_for(timeout=8000); ok(q.evaluate("() => Stato.tutti('carta').length") == 11, 'rifiutato e detto: «%s»' % m); q.evaluate("() => document.querySelectorAll('dialog.foglio, .foglio').length")
    ricevi('capitale\\tcittà'.replace('\\t', '\t'), 'altro.txt'); q.locator('[data-anteprima]').wait_for(); ok(q.locator('[data-ricevuto]').count() == 0, 'un file qualunque va all\'importazione di sempre')
    ok(not pe, 'nessun errore di pagina %s' % pe[:2]); b.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
