"""24/12/2026 (trovato scrivendo orologio_avanti, confermato da D sul sito): con due dispositivi sfasati di oltre 24 ore la correzione o l'eliminazione fatta su quello
«indietro» spariva alla sincronizzazione, con lo stato «ok» e zero modifiche da spedire. La data oltre domani (U-045) tornava «adesso» a ogni lettura di Drive, quindi la
versione vecchia sembrava sempre la più nuova. App vera su due dispositivi, Drive finto (drive_finto.py), dati inventati.
Le storie lunghe, le date assurde, la ricreazione di un eliminato e l'app non aggiornata sono in orologi.mjs."""
import datetime, sys
from playwright.sync_api import sync_playwright
from comune import servi, attendi_async
from drive_finto import Drive, dispositivo, sync, a_mano
srv, base = servi(); err = []; T = [0]
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def ora(pg, ore): T[0] += 60; pg.ore = ore; pg.clock.set_fixed_time(datetime.datetime(2026, 12, 24, 10, tzinfo=datetime.timezone.utc) + datetime.timedelta(hours=ore, seconds=T[0]))
def giro(*l):
    for x in l: ora(x, x.ore); sync(x)
# tipo → campo che si corregge, altri campi obbligatori
TIPI = {'evento': ('titolo', dict(inizio='2026-12-23T09:00', fine='2026-12-23T10:00', tuttoIlGiorno=False)), 'task': ('titolo', {}), 'appunto': ('titolo', dict(testo='')), 'categoria': ('nome', dict(colore='#336699', ordine=9)),
        'mazzo': ('nome', {}), 'carta': ('r', dict(mazzo='x-mazzo', f='Domanda?', tipo='base')), 'esame': ('titolo', dict(data='2027-01-20')), 'materia': ('nome', {}), 'cartella': ('nome', {}), 'posto': ('dove', {}),
        'mappa': ('titolo', dict(nodi=[dict(id='n1', padre=None, t='Centro')])), 'progresso': ('nota', dict(fatta=False)), 'sessione': ('nota', dict(m='Prova', data='2026-12-20', min=20)), 'libro': ('titolo', {}), 'spiegazione': ('testo', {})}
CREA = "async ([T, v]) => { for (const t in T) for (const c of ['', '-via']) await Stato.salva({ ...T[t][1], id: 'x-' + t + c, type: t, updatedAt: 0, [T[t][0]]: v }); await Stato.scritto(); }"
CAMBIA = "async ([T, v]) => { for (const t in T) { const r = Stato.prendi('x-' + t); r[T[t][0]] = v; await Stato.salva(r); } const i = Stato.prendi('impostazioni'); i.tema = v === 'Corretto' ? 'chiaro' : 'scuro'; await Stato.salva(i); await Stato.scritto(); }"
VIA = "async T => { for (const t in T) await Stato.elimina('x-' + t + '-via'); await Stato.scritto(); }"
VEDE = "T => { const o = {}; for (const t in T) { const a = Stato.rec.get('x-' + t), b = Stato.rec.get('x-' + t + '-via'); o[t] = [a ? a[T[t][0]] : null, !b || !!b.deleted]; } o.impostazioni = [Stato.rec.get('impostazioni').tema === 'chiaro' ? 'Corretto' : 'no', true]; return o; }"
def persi(v): return [t + (' (correzione)' if x[0] != 'Corretto' else '') + ('' if x[1] else ' (eliminazione)') for t, x in v.items() if x != ['Corretto', True]]
def su_drive(d):
    r = d.record(); v = {t: [r.get('x-' + t, {}).get(c), 'x-%s-via' % t not in r or bool(r['x-%s-via' % t].get('deleted'))] for t, (c, _) in TIPI.items()}
    v['impostazioni'] = ['Corretto' if r['impostazioni'].get('tema') == 'chiaro' else 'no', True]; return v
def arriva(pg):   # ogni giro lascia un segnale dopo le sue scritture: quando l'altra scheda lo vede, ha già ricevuto tutto il resto
    altra = next(x for x in pg.context.pages if x is not pg); T.append(len(T)); n = 'segnale %d' % len(T)
    altra.evaluate("async n => { await Stato.salva({ id: 'x-segnale', type: 'nota', titolo: n, testo: '', updatedAt: 0 }); await Stato.scritto(); }", n); pg.wait_for_function("n => Stato.rec.get('x-segnale')?.titolo === n", arg=n, polling=50)
with sync_playwright() as p:
    b = p.chromium.launch()
    # ore di sfasamento di chi scrive (a) e di chi corregge (c); poi = l'ora di a quando sincronizza dopo: rimessa a posto oppure no
    for nome, oa, oc, poi in (('3 minuti avanti', .05, 0, 0), ('25 ore avanti', 25, 0, 0), ('3 giorni avanti, mai rimesso a posto', 72, 0, 72), ('un anno avanti', 8760, 0, 0), ('chi corregge è indietro di 25 ore', 0, -25, 0), ('chi corregge è indietro di 72 ore', 0, -72, 0)):
        d = Drive(); a, c = dispositivo(b, base, d), dispositivo(b, base, d)
        for x, o in ((a, 0), (c, oc)): a_mano(x); ora(x, o)
        giro(a, c); ora(a, oa); a.evaluate(CREA, [TIPI, 'Prima']); a.evaluate(CAMBIA, [TIPI, 'Sfasato']); giro(a); ora(a, poi); giro(c, a)
        q = c.evaluate(VEDE, TIPI); ok(all(q[t] == ['Sfasato', False] for t in TIPI), '%s: tutto arriva all’altro dispositivo %s' % (nome, [t for t in TIPI if q[t] != ['Sfasato', False]]))
        ora(c, oc); c.evaluate(CAMBIA, [TIPI, 'Corretto']); c.evaluate(VIA, TIPI); s = giro(c) or c.evaluate("() => [Drive.stato.sync, Drive.nonSpediti(Drive.stato.email)]")
        ok(s == ['ok', 0] and not persi(su_drive(d)), '%s: dopo la sola sincronizzazione di chi corregge è tutto su Drive; mancano %s (%s)' % (nome, persi(su_drive(d)), s))
        giro(a, c, a, c); ok(not persi(a.evaluate(VEDE, TIPI)) and not persi(c.evaluate(VEDE, TIPI)), '%s: %d tipi di dato, correzione ed eliminazione restano su tutti e due; persi %s e %s' % (nome, len(TIPI) + 1, persi(a.evaluate(VEDE, TIPI)), persi(c.evaluate(VEDE, TIPI))))
        su = lambda: sum(x == 'PATCH /upload/drive/v3/files/' + d.nomi('dati.json')[0]['id'] for x in d.log)   # la copia per Claude (dati.p1.json) è un altro file
        n = su(); giro(a, c, a, c, a, c); ok(su() == n > 0, '%s: dati fermi, sei sincronizzazioni, dati.json non si riscrive (%d; prima %d)' % (nome, su() - n, n))
        if oa == 8760:   # le date future sono già su Drive: un dispositivo nuovo, con l'ora giusta, corregge ancora
            e = dispositivo(b, base, d); a_mano(e); ora(e, 0); giro(e); e.evaluate("async T => { for (const t in T) { const r = Stato.prendi('x-' + t); r[T[t][0]] = 'Di nuovo'; await Stato.salva(r); } await Stato.scritto(); }", TIPI); giro(e, a, c, e)
            r = [[x.evaluate(VEDE, TIPI)[t][0] for t in TIPI] for x in (a, c, e)]; ok(r == [['Di nuovo'] * len(TIPI)] * 3, '%s: date future già su Drive, corregge un dispositivo nuovo e vale per tutti e tre %s' % (nome, '' if r == [['Di nuovo'] * len(TIPI)] * 3 else r)); e.context.close()
        c.reload(); c.wait_for_selector('.tabbar'); a_mano(c); ora(c, oc); giro(c, a); v = c.evaluate(VEDE, TIPI); ok(v == a.evaluate(VEDE, TIPI) and all(x[1] for x in v.values()) and all(x[0] in ('Corretto', 'Di nuovo') for x in v.values()), '%s: uguali anche dopo aver riaperto l’app' % nome)
        ok(not a.errori + c.errori, 'nessun errore di pagina %s' % (a.errori + c.errori)[:2]); a.context.close(); c.context.close()
    # due schede sullo stesso dispositivo (regressione trovata da D): ciò che una scheda corregge o elimina arriva all'altra, anche se il dato ha una data futura
    for nome, oa in (('data normale', 0), ('dato datato 3 giorni avanti', 72), ('dato datato un anno avanti', 8760)):
        d = Drive(); a, c = dispositivo(b, base, d), dispositivo(b, base, d)
        for x in (a, c): a_mano(x); ora(x, 0)
        ora(a, oa); a.evaluate(CREA, [TIPI, 'Prima']); giro(a, c); s = c.context.new_page(); s.goto(base + 'index.html'); s.wait_for_selector('.tabbar'); s.wait_for_function("() => Stato.rec.has('x-task')"); a_mano(s); ora(s, 0); ora(c, 0)
        c.evaluate(CAMBIA, [TIPI, 'Dalla prima']); arriva(s); r = [[t for t in TIPI if s.evaluate(VEDE, TIPI)[t][0] != 'Dalla prima']]
        ora(s, 0); s.evaluate(CAMBIA, [TIPI, 'Corretto']); arriva(c); r.append([t for t in TIPI if c.evaluate(VEDE, TIPI)[t][0] != 'Corretto'])
        ora(c, 0); c.evaluate(VIA, TIPI); arriva(s); r.append(persi(s.evaluate(VEDE, TIPI))); ok(r == [[], [], []], 'due schede, %s: correzioni ed eliminazioni si vedono subito nell’altra; mancano %s' % (nome, r)); a.context.close(); c.context.close()
    # la cartella di una materia, con una lapide datata nel futuro, rinasce quando ci si crea dentro qualcosa
    c = dispositivo(b, base, Drive()); a_mano(c); ora(c, 0); r = c.evaluate("""async () => { await caricaChunk('cartelle.js', () => typeof Cartelle !== 'undefined'); await Stato.salva({ id: 'x-l', type: 'libro', updatedAt: 0, nome: 'Zoologia generale', materia: 'Z', pdf: [{ id: 'f1', nome: 'a.pdf' }] });
      Stato.rec.set('cart-m-Z', { id: 'cart-m-Z', type: 'cartella', nome: 'Z', deleted: true, updatedAt: Date.now() + 3e10 }); await Stato.salva({ id: 'x-t', type: 'task', titolo: 'x', updatedAt: 0 }); await Cartelle.crea('Dentro', 'cart-m-Z'); await Stato.scritto(); return !!Stato.prendi('cart-m-Z'); }""")
    ok(r, 'cartella con una lapide datata nel futuro: rinasce'); c.context.close()
    # (i quattro tipi esclusi si uniscono campo per campo) le due versioni erano già diverse prima dell'aggiornamento: vince quella con la data futura, ma la correzione che copre resta nel cestino locale (rilievo di D)
    d = Drive(); a, c = dispositivo(b, base, d), dispositivo(b, base, d)
    for x in (a, c): a_mano(x); ora(x, 0)
    a.evaluate(CREA, [TIPI, 'Prima']); giro(a, c); ora(c, 0); c.evaluate(CAMBIA, [TIPI, 'Corretto']); ora(a, 8760); a.evaluate(CAMBIA, [TIPI, 'Sfasato']); giro(a, c)
    r = c.evaluate("""async T => { await new Promise(f => setTimeout(f, 500)); const e = (await CopieLocali.elenco()).find(x => x.tipo === 'cestino'), l = e ? await CopieLocali.leggi(e.k) : []; return Object.keys(T).filter(t => !['appunto', 'mappa', 'libro', 'progresso'].includes(t) && !l.some(r => r.id === 'x-' + t && r[T[t][0]] === 'Corretto')); }""", TIPI)
    # senza conflitto niente cestino (rilievo di D): 40 note già inviate, l'altro le cambia con 3 giorni avanti, qui nessuno le tocca
    d2 = Drive(); e, f = dispositivo(b, base, d2), dispositivo(b, base, d2)
    for x in (e, f): a_mano(x); ora(x, 0)
    NOTE = "async v => { for (let i = 0; i < 40; i++) await Stato.salva({ ...(Stato.prendi('n' + i) || { id: 'n' + i, type: 'task' }), titolo: v + i, updatedAt: 0 }); await Stato.scritto(); }"
    f.evaluate(NOTE, 'Prima '); giro(f, e); ora(f, 0); sync(f); ora(e, 72); e.evaluate(NOTE, 'Dopo '); giro(e, f)
    n = f.evaluate("async () => { await CopieLocali.cestino([], true); const c = (await CopieLocali.elenco()).find(x => x.tipo === 'cestino'); return [Array.from({ length: 40 }, (_, i) => Stato.prendi('n' + i).titolo).filter(t => t.startsWith('Dopo')).length, c ? (await CopieLocali.leggi(c.k)).filter(r => r.id[0] === 'n').length : 0]; }")
    ok(n == [40, 0], '40 note cambiate da un dispositivo 3 giorni avanti, mai toccate qui: arrivano tutte e nel cestino non va niente %s' % n); e.context.close(); f.context.close()
    # l'ultimo invio fatto con l'orologio di QUI un mese avanti, poi rimesso a posto: la data dell'invio è nel futuro e non dice niente, la correzione non inviata lascia la sua copia (D)
    d2 = Drive(); e, f = dispositivo(b, base, d2), dispositivo(b, base, d2)
    for x in (e, f): a_mano(x); ora(x, 0)
    e.evaluate(NOTE, 'Prima '); giro(e); ora(f, 720); giro(f); ora(f, 0); f.evaluate(NOTE, 'Corretta '); ora(e, 1440); e.evaluate(NOTE, 'Dopo '); giro(e, f)
    n = f.evaluate("async () => { await CopieLocali.cestino([], true); const c = (await CopieLocali.elenco()).find(x => x.tipo === 'cestino'); return [Stato.prendi('n0').titolo, c ? (await CopieLocali.leggi(c.k)).filter(r => /^Corretta/.test(r.titolo)).length : 0]; }")
    ok(n == ['Dopo 0', 40], 'ultimo invio datato nel futuro: le 40 correzioni non inviate sono nel cestino %s' % n); e.context.close(); f.context.close()
    # un piano ricalcolato altrove no: le sue spunte le riporta PianiAI.dopoUnione, e la versione vecchia nel cestino sarebbe solo un piano da non rimettere. Un corso corretto a mano invece sì
    PK = "async ([v]) => { for (const tipo of ['piano', 'step']) await Stato.salva({ id: 'pk-x-' + tipo, type: 'pacchetto', updatedAt: 0, contenuto: { formato: 'pacchetto-studio', tipo, id: 'x-' + tipo, titolo: v, aggiornato: ymd(new Date()), proprio: true, ...(tipo === 'piano' ? { giorni: [{ data: ymd(new Date()), voci: [] }] } : { step: 1, risorse: { libri: {}, quiz: {} }, materie: [{ m: 'Z', nome: 'Z', sottostep: [] }] }) } }); await Stato.scritto(); }"
    ora(a, 0); a.evaluate(PK, ['Prima']); giro(a, c); ora(c, 0); c.evaluate(PK, ['Corretto']); ora(a, 8760); a.evaluate(PK, ['Sfasato']); giro(a, c)
    q = lambda i: c.evaluate("async i => { const e = (await CopieLocali.elenco()).find(x => x.tipo === 'cestino'); return (await CopieLocali.leggi(e.k)).filter(r => r.id === i).map(r => r.contenuto.titolo); }", i)
    ok(attendi_async(c, "async () => { const e = (await CopieLocali.elenco()).find(x => x.tipo === 'cestino'); return (await CopieLocali.leggi(e.k)).some(r => r.id === 'pk-x-step'); }") is None and q('pk-x-step') == ['Corretto'] and not q('pk-x-piano') and c.evaluate("() => Stato.prendi('pk-x-piano').contenuto.titolo") == 'Sfasato', 'nel cestino il corso corretto (%s), non il piano sostituito (%s)' % (q('pk-x-step'), q('pk-x-piano')))
    ok(not r, 'versione futura sopra una correzione di qui: la correzione è nel cestino locale; mancano %s' % r); a.context.close(); c.context.close()
    b.close()
srv.shutdown(); print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
