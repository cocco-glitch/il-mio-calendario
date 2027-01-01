"""N91 (31/12/2026), backup dai pulsanti («Esporta backup», «Importa backup», «Ripristina tutto»), dati inventati, 360 px:
A una carta passata a un'altra versione dell'appunto, poi ripassata altrove: il ripristino del backup vale su tutti e due i dispositivi, e se qui niente era cambiato restano i ripassi fatti sull'altro;
B un backup fatto con un'altra build (IMC_VECCHIA=<dist>, se no questa) si importa uguale, con «Ripristina tutto» e con «Unisci», e l'appunto si salva senza perdere carte né ripassi.
Simulati: Google e Drive (test/drive_finto.py)."""
import json, os, sys, tempfile
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, a_mano
srv, base = servi(); VEC = os.environ.get('IMC_VECCHIA'); sv, vec = servi(VEC) if VEC else (srv, base); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:700]), flush=True)
    if not c: err.append(m)
SALVA = "async ([id, testo]) => { const a = Stato.prendi(id); Appunti.salva(a ? { ...a, testo: testo ?? a.testo } : Appunti.nuovo({ id, titolo: 'T', testo })); await Stato.scritto(); }"
VOTA = "async f => { const c = Stato.tutti('carta').find(c => c.f === f); Carte.valuta({ c, rev: false }, 3); await Stato.scritto(); }"
CR = "() => Stato.tutti('carta').map(c => [c.f, (Stato.prendi('mem-cr-' + c.id) || {}).n || 0]).sort()"
CASI = (('Dove filtra il rene?', 'nel glomerulo', 'Chi scrisse Zeno?', 'Svevo'), ('What is demand?', 'willingness to buy', 'Where is glycolysis?', 'cytosol'))
cart = tempfile.mkdtemp()
def dati(x): x.evaluate("() => { UI.altroSez = 'dati'; vai('altro'); }"); x.get_by_role('button', name='Esporta backup').wait_for()
def esporta(x, nome):
    dati(x)
    with x.expect_download() as d: x.get_by_role('button', name='Esporta backup').click()
    f = os.path.join(cart, nome); d.value.save_as(f); return f
def importa(x, f, scelta):
    dati(x); x.get_by_role('button', name='Importa backup').click()
    with x.expect_file_chooser() as fc: x.get_by_role('menuitem', name='Da un backup', exact=True).click()
    fc.value.set_files(f); x.locator('dialog[open]').get_by_role('button', name=scelta, exact=True).click(); x.wait_for_function("() => [...document.querySelectorAll('.avviso')].some(a => /^(Ripristinato|Importato): /.test(a.textContent.trim()))"); x.evaluate("() => Stato.scritto()")
with sync_playwright() as p:
    b = p.chromium.launch()
    def nuovi(u, n=2): d = Drive(); D = [dispositivo(b, u, d) for _ in range(n)]; [(a_mano(x), x.set_viewport_size({'width': 360, 'height': 780})) for x in D]; return D
    def giri(D, k=3): [sync(x) for _ in range(k) for x in D]
    def diviso(D, ap, q1, r1, q2, r2):
        """Un appunto diviso in due; la carta q1, ripassata una volta, passa alla copia."""
        a, c = D; a.evaluate(SALVA, [ap, 'Testo.']); giri(D, 1); a.evaluate(SALVA, [ap, 'Testo.\n' + q1 + ' :: ' + r1]); a.evaluate(VOTA, q1); c.evaluate(SALVA, [ap, 'Testo.\n' + q2 + ' :: ' + r2]); giri(D); a.evaluate(SALVA, [ap, None]); giri(D)
    for k, (q1, r1, q2, r2) in enumerate(CASI):
        D = nuovi(base); a, c = D; diviso(D, 'ap-x', q1, r1, q2, r2); att = sorted([[q1, 1], [q2, 0]])
        ok([x.evaluate(CR) for x in D] == [att, att], 'A%d carta passata alla copia, un ripasso' % k); f = esporta(a, 'a%d.json' % k); c.evaluate(VOTA, q1); c.evaluate(VOTA, q1)
        if k: giri(D); ok(a.evaluate(CR) == sorted([[q1, 3], [q2, 0]]), 'A%d i due ripassi fatti dopo sono arrivati anche qui' % k, a.evaluate(CR))
        importa(a, f, 'Ripristina tutto'); giri(D); r = [x.evaluate(CR) for x in D]; m = [json.load(open(f))['records']]; ha = [x.get('sp') for x in m[0] if x['type'] == 'memoria' and not x.get('deleted')]
        ok(any(ha), 'A%d nel backup la memoria spostata ha `sp`' % k, ha); att = att if k else sorted([[q1, 3], [q2, 0]]); ok(r == [att, att], 'A1 «Ripristina tutto»: un ripasso sui due' if k else 'A0 qui era già come nel backup: i ripassi fatti sull’altro restano, tre sui due', r)
        ok(not a.errori + c.errori, 'nessun errore di pagina', a.errori + c.errori); [x.context.close() for x in D]
    D = nuovi(vec); print('  backup fatto con', 'IMC_VECCHIA' if VEC else 'questa build', D[0].evaluate('() => [VERSIONE, typeof UnioneMem.passa]')); [diviso(D, 'ap-%d' % i, *q) for i, q in enumerate(CASI)]; a = D[0]
    a.evaluate("async () => { const u = Date.now(); for (const r of [{ id: 'ev-1', type: 'evento', titolo: 'Lezione', inizio: '2027-01-07T09:00', fine: '2027-01-07T10:00' }, { id: 'tk-1', type: 'task', titolo: 'Ripasso', fatto: false, priorita: 0 }, { id: 'mt-1', type: 'materia', nome: 'Economia', codice: 'E', archetipo: 'giuridico_economico' }]) await Stato.salva({ ...r, updatedAt: u }); await Stato.scritto(); }")
    f = esporta(a, 'v.json'); recs = [r for r in json.load(open(f))['records'] if not r.get('deleted')]; prima = a.evaluate(CR); [x.context.close() for x in D]; ok(len(recs) > 10, 'B il backup ha %d elementi e %d carte su 4' % (len(recs), len(prima))); tutte = sorted([x, n] for q in CASI for x, n in ((q[0], 1), (q[2], 0)))   # con la versione di prima di N91 la carta della copia può mancare già lì
    for scelta in ('Ripristina tutto', 'Unisci'):   # il ripristino toglie `sp` apposta: così vince ovunque (parte A)
        x = nuovi(base, 1)[0]; importa(x, f, scelta); g = {r['id']: r for r in x.evaluate("() => Stato.esporta()")}; via = ('updatedAt', 'mt', 'vt') + (('sp',) if scelta == 'Ripristina tutto' else ()); s = lambda r: {k: v for k, v in r.items() if k not in via}
        diversi = [(r['id'], s(r), s(g.get(r['id'], {}))) for r in recs if r['type'] != 'impostazioni' and s(r) != s(g.get(r['id'], {}))]; ok(not diversi, 'B «%s»: %d elementi uguali a quelli del backup' % (scelta, len(recs)), diversi[:2])
        x.evaluate("async () => { for (const a of Stato.tutti('appunto')) Appunti.salva({ ...a }); await Stato.scritto(); }"); ok(x.evaluate(CR) == tutte, 'B «%s», poi salvati gli appunti: le quattro carte coi loro ripassi' % scelta, x.evaluate(CR)); ok(not x.errori, 'nessun errore di pagina', x.errori); x.context.close()
    b.close()
srv.shutdown(); print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
