"""25/12/2026, data d'esame sbagliata nella base: il secondo appello è lunedì 11/01/2027 alle 11:00, l'app diceva domenica 10.
A chi parte da zero trova l'11 alle 11:00; un solo record per esame;
B chi ha già il 10 mai toccato passa all'11 da solo, una volta, e la correzione arriva su Drive;
C chi l'ha cambiato (data, ora, nota, nome, materie) o eliminato resta com'è; dopo la correzione l'utente può rimettere il 10 dall'editor, e resta (rilievo di D);
D due dispositivi: una data scelta a mano prima della correzione, e non ancora spedita, vince; niente doppioni;
E «Com'è andato»: con l'ora si chiede 4 ore dopo l'inizio (tre prove da 50 minuti e le pause), non a metà delle prove.
Simulati: Google e Drive (test/drive_finto.py), orologio della pagina. Dati inventati."""
import json, os, sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, tutto_su, a_mano, crea
srv, base = servi(); err = []; ID = 'esame-appello-2'
def ok(c, m, r=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (r,)))
    if not c: err.append(m)
VEC = {'id': ID, 'type': 'esame', 'updatedAt': 1796000000000, 'nome': 'Secondo appello semestre filtro', 'data': '2027-01-10', 'daSito': True}
SITO = "() => Stato.rec.get('pk-piano-raffinamento') && Stato.rec.get('esame-appello-1')"
LEGGI = "i => { const r = Stato.rec.get(i); return r ? r.deleted ? 'eliminato' : [r.data, r.ora || '', r.nome, r.nota || ''].join('|') : null; }"
QUANTI = "() => Stato.tutti('esame').filter(e => /Secondo appello/.test(e.nome)).length"
GIUSTO = '2027-01-11|11:00|Secondo appello semestre filtro|'
def ricarica(pg):
    """Riapre l'app: i pacchetti del sito si rileggono, dopo la prima sincronizzazione."""
    pg.evaluate('() => Stato.scritto()'); pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function(SITO, timeout=15000); pg.evaluate('() => Studio.caricaDalSito()'); return pg
PIANO = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'studio', 'pacchetti', 'piano.json'), encoding='utf-8'))
PIANO['aggiornato'] = '2026-12-19'; PIANO['esami'][1] = {k: v for k, v in PIANO['esami'][1].items() if k not in ('ora', 'era')} | {'data': '2027-01-10'}
def di_prima(pg):
    """Il dispositivo riceve ancora il pacchetto di prima (secondo appello il 10); `aggiorna` gli dà quello nuovo, alla prossima apertura."""
    pg.route('**/studio/piano.json', lambda r: r.fulfill(status=200, content_type='application/json', body=json.dumps(PIANO))); return pg
def aggiorna(pg): pg.unroute('**/studio/piano.json')
def con(b, rec):
    """Un dispositivo del proprietario che ha già `rec` nei dati (scritto con la sua ora, come arriva da Drive) e riapre l'app."""
    d = Drive(); a = di_prima(dispositivo(b, base, d)); sync(a); a.wait_for_function(SITO, timeout=15000)
    a.evaluate("async r => { Stato.rec.delete(r.id); Stato.unisci([r]); await Stato.scritto(); }", rec); aggiorna(a); return d, ricarica(a)
def editor(pg, data=None, ora=None):
    """Dai tasti, con l'editor vero: scrive solo i campi cambiati (Stato.salva con un campo messo a mano nascondeva il difetto)."""
    pg.evaluate('i => { editorEsame(Stato.prendi(i)); }', ID); f = pg.locator('dialog[open]').last; f.locator('input[type=date]').wait_for()
    if data is not None: f.locator('input[type=date]').fill(data)
    if ora is not None: f.locator('input[type=time]').fill(ora)
    f.locator('button', has_text='Salva').click(); pg.wait_for_function("() => !document.querySelector('dialog[open] input[type=date]')"); pg.evaluate('() => Stato.scritto()')
def tre(pg):
    """Riapre tre volte: che cosa si legge ogni volta."""
    return [ricarica(pg).evaluate(LEGGI, ID)[:11] for _ in range(3)]
with sync_playwright() as p:
    b = p.chromium.launch()
    d = Drive(); a = dispositivo(b, base, d); sync(a); a.wait_for_function(SITO, timeout=15000); a.evaluate('() => Studio.caricaDalSito()')
    r = [a.evaluate(LEGGI, ID), a.evaluate(LEGGI, 'esame-appello-1'), a.evaluate(QUANTI)]; ok(r == [GIUSTO, '2026-12-10||Primo appello semestre filtro|', 1], 'A da zero: secondo appello l\'11/01 alle 11:00, il primo resta il 10/12, nessun doppione', r); ok(not a.errori, 'A nessun errore di pagina', a.errori[:2]); a.context.close()

    d, a = con(b, VEC); r = [a.evaluate(LEGGI, ID), a.evaluate(QUANTI)]; ok(r == [GIUSTO, 1], 'B il 10 mai toccato passa all\'11 alle 11:00', r)
    tutto_su(a); r = d.record().get(ID, {}); ok((r.get('data'), r.get('ora')) == ('2027-01-11', '11:00'), 'B la correzione arriva su Drive', r)
    t = a.evaluate("i => Stato.rec.get(i).updatedAt", ID); ricarica(a); ok(a.evaluate("i => Stato.rec.get(i).updatedAt", ID) == t, 'B una volta sola: alla riapertura non si riscrive')
    editor(a, '2027-01-10', ''); r = tre(a); ok(r == ['2027-01-10|'] * 3, 'C corretto, poi rimesso al 10 senza ora dall\'editor: resta il 10, anche riaprendo tre volte', r); ok(not a.errori, 'B nessun errore di pagina', a.errori[:2]); a.context.close()

    d = Drive(); a = dispositivo(b, base, d); sync(a); a.wait_for_function(SITO, timeout=15000); a.evaluate('() => Studio.caricaDalSito()'); editor(a, '2027-01-10', ''); r = tre(a); ok(r == ['2027-01-10|'] * 3, 'C partito da zero con l\'11, poi messo al 10: resta il 10', r); a.context.close()
    d, a = con(b, {**VEC, 'data': '2027-01-11'}); r = [a.evaluate(LEGGI, ID), a.evaluate('i => Stato.rec.get(i).updatedAt', ID)]; ok(r == ['2027-01-11||Secondo appello semestre filtro|', VEC['updatedAt']], 'C chi ha già l\'11 scritto da sé: identico, nemmeno riscritto', r)
    editor(a, '2027-01-10'); r = tre(a); ok(r == ['2027-01-10|'] * 3, 'C e se poi mette il 10, resta', r); a.context.close()

    # il pacchetto del piano è cambiato: chi ha quello vecchio lo riceve una volta, poi non si risalva più
    d = Drive(); a = dispositivo(b, base, d); sync(a); a.wait_for_function(SITO, timeout=15000); V = "() => { const r = Stato.prendi('pk-piano'); return [r.updatedAt, r.contenuto.aggiornato > '2026-12-19', r.contenuto.esami[1].data]; }"
    a.evaluate("async () => { const r = Stato.prendi('pk-piano'), c = JSON.parse(JSON.stringify(r.contenuto)); c.aggiornato = '2026-12-19'; c.esami[1] = { id: c.esami[1].id, nome: c.esami[1].nome, data: '2027-01-10' }; await Stato.salva({ ...r, contenuto: c }); }")
    r0 = a.evaluate(V); ricarica(a); r1 = a.evaluate(V); ricarica(a); r2 = a.evaluate(V); ok(r0[1:] == [False, '2027-01-10'] and r1[0] > r0[0] and r1[1:] == [True, '2027-01-11'] and r2 == r1, 'B il pacchetto vecchio si aggiorna una volta sola', [r0, r1, r2]); a.context.close()

    # i piani di partenza sono archiviati con le «Vecchie schede» (22/12): qui si rendono visibili, se no non si vede né questo né altro
    # il piano di raffinamento allungato di un giorno (scheda D): chi ha quello vecchio tiene spunte, spostamenti, piano nascosto o eliminato
    RAFF = "() => { const r = Stato.rec.get('pk-piano-raffinamento'), p = Studio.pkPiani().find(x => x.id === 'piano-raffinamento'), q = k => { for (const g of p.giorni) for (const v of g.voci) if (v.k === k) return Studio.dataVoce(v, g, p.id) + (Studio.stepFatto(k, p) ? ' fatta' : ''); }; return r.deleted ? 'eliminato' : [q('R12'), q('R14'), q('R13'), q('C1.1'), Studio.pianiAttivi().includes(p)]; }"
    for caso, fai, atteso in (
        ('mai toccato', '', ['2027-01-08', '2027-01-09', '2027-01-10', '2026-12-11', True]),
        ('riposo e ripasso spuntati', "const p = Studio.pkPiani().find(x => x.id === 'piano-raffinamento'); for (const k of ['R12', 'R13']) Studio.segnaStepAMano(k, p, true);", ['2027-01-08 fatta', '2027-01-09', '2027-01-10 fatta', '2026-12-11', True]),
        ('voci spostate a mano', "Studio.sposta('C1.1', '2027-01-03', 'piano-raffinamento'); Studio.sposta('R13', '2027-01-07', 'piano-raffinamento');", ['2027-01-08', '2027-01-09', '2027-01-07', '2027-01-03', True]),
        ('piano nascosto', "Studio.nascondiPiano('piano-raffinamento', true);", ['2027-01-08', '2027-01-09', '2027-01-10', '2026-12-11', False]),
        ('piano eliminato', "Stato.elimina('pk-piano-raffinamento');", 'eliminato')):
        d = Drive(); a = dispositivo(b, base, d); sync(a); a.wait_for_function(SITO, timeout=15000)
        a.evaluate("async () => { const i = imp(); i.vecchieSchede = 'visibili'; await Stato.salva(i); const r = Stato.prendi('pk-piano-raffinamento'), c = JSON.parse(JSON.stringify(r.contenuto)), v = c.giorni.find(g => g.voci[0].k === 'R13').voci; c.giorni = c.giorni.filter(g => g.data < '2027-01-09').concat({ data: '2027-01-09', n: 30, voci: v }); c.aggiornato = '2026-12-19'; await Stato.salva({ ...r, contenuto: c }); %s await Stato.scritto(); }" % fai)
        ricarica(a); r = a.evaluate(RAFF); ricarica(a); ok(r == atteso and a.evaluate(RAFF) == r, 'B raffinamento, ' + caso, r); a.context.close()

    for nome, x, atteso in (('data scelta a mano', {'data': '2027-01-12'}, '2027-01-12||'), ('ora aggiunta', {'ora': '09:00'}, '2027-01-10|09:00|'), ('nota aggiunta', {'nota': 'Aula 3'}, '2027-01-10||'), ('nome cambiato', {'nome': 'Secondo appello, Roma'}, '2027-01-10||'), ('materie scelte', {'materie': ['C']}, '2027-01-10||'), ('eliminato', {'deleted': True}, 'eliminato')):
        d, a = con(b, {**VEC, **x}); r = a.evaluate(LEGGI, ID); ok(r.startswith(atteso), 'C %s: non si tocca' % nome, r); a.context.close()

    # D: il telefono ha scelto il 12 senza rete; il tablet corregge da solo l'esame mai toccato e spedisce per primo; poi il telefono torna in rete
    d = Drive(); tel = di_prima(dispositivo(b, base, d)); tab = di_prima(dispositivo(b, base, d))
    for x in (tel, tab): a_mano(x); sync(x); x.wait_for_function(SITO, timeout=15000); x.evaluate("async r => { Stato.rec.delete(r.id); Stato.unisci([r]); await Stato.scritto(); }", VEC)
    tel.evaluate("async () => { const r = Stato.prendi('esame-appello-2'), prima = JSON.parse(JSON.stringify(r)); await Stato.salva({ ...r, data: '2027-01-12', materie: [] }, false, prima); }")
    aggiorna(tel); aggiorna(tab); tab.evaluate('() => Studio.caricaDalSito()'); r = tab.evaluate(LEGGI, ID); ok(r == GIUSTO, 'D il tablet corregge da solo', r)
    sync(tab); sync(tel); sync(tab); r = [tel.evaluate(LEGGI, ID).split('|')[0], tab.evaluate(LEGGI, ID).split('|')[0], tel.evaluate(QUANTI), tab.evaluate(QUANTI)]; ok(r == ['2027-01-12', '2027-01-12', 1, 1], 'D la data scelta a mano vince anche se arriva dopo, un esame solo', r)
    tab.evaluate('() => Studio.caricaDalSito()'); tel.evaluate('() => Studio.caricaDalSito()'); ok(tab.evaluate(LEGGI, ID).startswith('2027-01-12') and tel.evaluate(LEGGI, ID).startswith('2027-01-12'), 'D e resta quella'); tel.context.close(); tab.context.close()

    # D: un dispositivo con l'app vecchia non corregge, e rispedisce i suoi dati prima e dopo
    d = Drive(); vec = di_prima(dispositivo(b, base, d)); nuo = di_prima(dispositivo(b, base, d))
    for x in (vec, nuo): a_mano(x); sync(x); x.wait_for_function(SITO, timeout=15000); x.evaluate("async r => { Stato.rec.delete(r.id); Stato.unisci([r]); await Stato.scritto(); }", VEC)
    crea(vec, 'e-v', 'dal vecchio'); tutto_su(vec); prima = d.record()[ID]['data']; sync(nuo); aggiorna(nuo); nuo.evaluate('() => Studio.caricaDalSito()'); tutto_su(nuo); crea(vec, 'e-v2', 'ancora'); tutto_su(vec); sync(nuo)
    r = [prima, d.record()[ID]['data'], nuo.evaluate(LEGGI, ID), vec.evaluate(LEGGI, ID)]; ok(r == ['2027-01-10', '2027-01-11', GIUSTO, GIUSTO], 'D dati.json di un dispositivo ancora vecchio: la correzione vale per tutti e due', r); vec.context.close(); nuo.context.close()

    # D: il 10 rimesso a mano con due dispositivi, uno fermo all'app vecchia (non legge mai i pacchetti nuovi): da chi corregge, dall'altro, o dall'altro senza rete
    for caso in ('da chi ha corretto', 'dal vecchio, dopo la correzione', 'dal vecchio senza rete, prima 12 e poi 10'):
        d = Drive(); vec = di_prima(dispositivo(b, base, d)); nuo = di_prima(dispositivo(b, base, d))
        for x in (vec, nuo): a_mano(x); sync(x); x.wait_for_function(SITO, timeout=15000); x.evaluate("async r => { Stato.rec.delete(r.id); Stato.unisci([r]); await Stato.scritto(); }", VEC)
        if caso.endswith('10'): editor(vec, '2027-01-12'); editor(vec, '2027-01-10')
        aggiorna(nuo); nuo.evaluate('() => Studio.caricaDalSito()'); g = nuo.evaluate(LEGGI, ID); tutto_su(nuo)
        if caso.startswith('da chi'): editor(nuo, '2027-01-10', ''); tutto_su(nuo); sync(vec)
        elif caso.endswith('correzione'): sync(vec); g = vec.evaluate(LEGGI, ID); editor(vec, '2027-01-10', ''); tutto_su(vec)
        else: tutto_su(vec)
        sync(nuo); crea(vec, 'e-z', 'ancora'); tutto_su(vec); sync(nuo); r = [g] + [(nuo.evaluate('() => Studio.caricaDalSito()'), nuo.evaluate(LEGGI, ID)[:11])[1] for _ in range(3)] + [vec.evaluate(LEGGI, ID)[:11], d.record()[ID]['data']]
        ok(r == [GIUSTO] + ['2027-01-10|'] * 4 + ['2027-01-10'], 'D il 10 rimesso a mano %s: resta su tutti e due e su Drive' % caso, r); vec.context.close(); nuo.context.close()

    CHIEDE = "() => { const q = esameDaChiedere(); return q ? q.e.nome : null; }"; IERI = "() => { for (const e of Stato.tutti('esame')) Stato.elimina(e.id); return Stato.salva({ id: 'es-x', type: 'esame', updatedAt: 0, nome: 'Anatomia', data: '2027-01-11', ora: '%s' || undefined }); }"
    OROLOGIO = "{const D=Date,k=D.parse('%s')-D.now();window.Date=class extends D{constructor(...a){a.length?super(...a):super(D.now()+k)}static now(){return D.now()+k}};}"
    for quando, ora, atteso in (('2027-01-11T09:00:00+01:00', '11:00', None), ('2027-01-11T13:30:00+01:00', '11:00', None), ('2027-01-11T15:05:00+01:00', '11:00', 'Anatomia'), ('2027-01-11T17:30:00+01:00', '', None), ('2027-01-11T18:05:00+01:00', '', 'Anatomia')):
        c = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); c.add_init_script(OROLOGIO % quando); g = c.new_page(); g.goto(base + 'index.html'); g.wait_for_selector('.tabbar'); g.evaluate(IERI % ora)
        r = g.evaluate(CHIEDE); ok(r == atteso, 'E alle %s, esame %s: %s' % (quando[11:16], 'alle ' + ora if ora else 'senza ora', 'chiede com\'è andato' if atteso else 'non lo chiede ancora'), r); c.close()
    b.close()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err)); sys.exit(bool(err))
