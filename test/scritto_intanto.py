"""25/12/2026: ciò che si cambia mentre l'app sta mandando o alleggerendo un appunto non sparisce (stesso schema di 6g.1.at: un record vivo riletto, o riscritto con la copia di prima, dopo un'attesa).
- S1 «Salva su Drive» dell'appunto: riaperto e continuato coi tasti mentre sale; il seguito resta, l'appunto non risulta copiato e il giro dopo lo manda;
- S2 eliminato mentre sale: non torna;
- S4 mentre sale cambiano titolo, tratti a mano e foto: restano, e la copia risulta da aggiornare; S5 due copie dello stesso appunto partite insieme: un file solo;
- S6 la rete cade fra l'immagine e il testo: non risulta copiato, e il giro dopo riusa la stessa immagine; S7 modifica arrivata dall'altro dispositivo mentre sale: resta, e risulta da aggiornare;
- S3 foglio a mano con un'immagine incorporata: un tratto fatto mentre l'immagine si sposta in archivio resta, e l'immagine è alleggerita.
Il ponte (Claude → PWA) lo prova ponte.mjs, C21. Drive finto, dati inventati. Uso: python3 test/scritto_intanto.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, a_mano, crea, dispositivo, sync, tutto_su
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:300]))
    if not c: err.append(m)
FERMA = "() => { window.__via = null; if (!window.__vera) window.__vera = window.fetch; let una = 0; window.fetch = async (u, o) => { const r = await __vera(u, o); if (String(u).includes('/upload/') && !una++) await new Promise(k => { window.__via = k; }); return r; }; }"
with sync_playwright() as p:
    b = p.chromium.launch(); d = Drive(); c = dispositivo(b, BASE, d); a_mano(c); sync(c); copia = lambda: [x['body'] for x in d.f.values() if x['name'] == 'Vena cava.md']
    crea(c, 'ap', 'Vena cava', 'appunto', testo='inizio'); tutto_su(c); c.evaluate(FERMA); c.evaluate("() => { window.__f = Appunti.suDrive(Stato.prendi('ap')); }"); c.wait_for_function('() => !!window.__via')
    c.evaluate("() => apriAppunto(Stato.prendi('ap'))"); c.locator('.appunto-testo').click(); c.keyboard.press('End'); c.keyboard.type(' e il seguito'); c.evaluate("() => { document.querySelector('dialog.visore').chiudi(); }"); c.evaluate('() => { __via(); return __f; }')
    r = c.evaluate("() => { const a = Stato.prendi('ap'); return [a.testo, !!a.drive, Appunti.daSalvareSuDrive(a)]; }"); ok(r == ['inizio e il seguito', True, True], 'S1 scritto mentre la copia sale: il testo resta, e la copia risulta da aggiornare', r)
    c.evaluate("() => Appunti.suDrive(Stato.prendi('ap'))"); r = copia(); ok(len(r) == 1 and 'inizio e il seguito' in r[0] and not c.evaluate("() => Appunti.daSalvareSuDrive(Stato.prendi('ap'))"), 'S1 al giro dopo la copia è quella giusta, sullo stesso file', r)
    c.evaluate(FERMA); c.evaluate("() => { window.__f = Appunti.suDrive(Stato.prendi('ap')); }"); c.wait_for_function('() => !!window.__via'); c.evaluate("async () => { await Stato.elimina('ap'); __via(); await __f; }"); ok(c.evaluate("() => !Stato.prendi('ap') || !!Stato.rec.get('ap').deleted"), 'S2 eliminato mentre la copia sale: non torna')
    # S4-S7
    MANO = {'t': ['p#000;2;1,1,5 9,9,5'], 'h': 300, 'sf': 'righe'}; file = lambda fine: [x for x in d.f.values() if x['name'].endswith(fine)]; manda = "i => { window.__f = Appunti.suDrive(Stato.prendi(i)); window.__f.catch(() => {}); }"; stato = "i => { const a = Stato.prendi(i); return [a.titolo, a.testo, (a.mano?.t || []).length, (a.mano?.im || []).length, Appunti.daSalvareSuDrive(a)]; }"
    PNG = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
    for che, cosa, atteso in (('il titolo', "a.titolo = 'Mitosi';", ['Mitosi', 't', 1, 0, True]), ('un tratto', "a.mano = { ...a.mano, t: [...a.mano.t, a.mano.t[0]] };", ['Meiosi', 't', 2, 0, True]), ('una foto', "a.mano = { ...a.mano, im: [{ s: '%s', x: 1, y: 1, w: 9, h: 9 }] };" % PNG, ['Meiosi', 't', 1, 1, True])):
        i = 'm-' + che[-3:]; crea(c, i, 'Meiosi', 'appunto', testo='t', mano=MANO); c.evaluate(FERMA); c.evaluate(manda, i); c.wait_for_function('() => !!window.__via'); c.evaluate("async i => { const a = JSON.parse(JSON.stringify(Stato.prendi(i))); " + cosa + " await Stato.salva(a); __via(); await __f; }", i)
        r = c.evaluate(stato, i); ok(r == atteso, 'S4 cambia %s mentre la copia sale: resta, e la copia è da aggiornare' % che, r); c.evaluate("i => Appunti.suDrive(Stato.prendi(i))", i); ok(not c.evaluate(stato, i)[4], 'S4 %s: dopo il giro seguente è copiato' % che)
    crea(c, 'due', 'Osmosi', 'appunto', testo='t', mano=MANO); c.evaluate("() => { const a = Stato.prendi('due'); return Promise.all([Appunti.suDrive(a), Appunti.suDrive(a)]); }"); r = [len(file('Osmosi.md')), len(file('Osmosi.png'))]; ok(r == [1, 1], 'S5 due copie partite insieme: un testo e un’immagine soli su Drive', r)
    crea(c, 'giu', 'Diffusione', 'appunto', testo='t', mano=MANO); d.prima = lambda m, u, corpo: (503, 'giù') if u.startswith('/upload/') and 'Diffusione.md' in corpo else None; r = c.evaluate("() => Appunti.suDrive(Stato.prendi('giu')).then(() => 'su', () => 'errore')"); d.prima = None
    ok(r == 'errore' and c.evaluate(stato, 'giu')[4] and len(file('Diffusione.png')) == 1, 'S6 rete caduta fra immagine e testo: lo dice, e non risulta copiato', r); c.evaluate("() => Appunti.suDrive(Stato.prendi('giu'))"); r = [len(file('Diffusione.md')), len(file('Diffusione.png')), c.evaluate(stato, 'giu')[4]]; ok(r == [1, 1, False], 'S6 al giro dopo: un file per ciascuno, copiato', r)
    crea(c, 'alt', 'Enzimi', 'appunto', testo='di qua'); tutto_su(c); e = dispositivo(b, BASE, d); a_mano(e); sync(e); c.evaluate(FERMA); c.evaluate(manda, 'alt'); c.wait_for_function('() => !!window.__via'); e.evaluate("() => Stato.salva({ ...Stato.prendi('alt'), testo: 'di qua e di là' })"); tutto_su(e); sync(c)
    c.evaluate('() => { __via(); return __f; }'); r = c.evaluate(stato, 'alt'); ok(r[1] == 'di qua e di là' and r[4], 'S7 modifica dell’altro dispositivo mentre la copia sale: resta, e la copia è da aggiornare', r); tutto_su(c); sync(e); r = e.evaluate("() => { const a = Stato.prendi('alt'); return [a.testo, !!a.drive]; }"); ok(r == ['di qua e di là', True], 'S7 e sull’altro dispositivo è uguale', r); ok(not e.errori, 'S7 nessun errore di pagina', e.errori[:2])
    r = c.evaluate("""async () => { const im = 'data:image/png;base64,' + 'A'.repeat(4000); await Stato.salva({ id: 'ap2', type: 'appunto', updatedAt: 0, titolo: 'M', testo: '', mano: { v: 1, w: 100, h: 100, t: [], im: [{ s: im, x: 0, y: 0, w: 10, h: 10 }] } });
      const f = Allegati.alleggerisci('ap2'), a = Stato.prendi('ap2'); await Stato.salva({ ...a, mano: { ...a.mano, t: ['TRATTO'] } }); await f; await Allegati.alleggerisci('ap2'); const m = Stato.prendi('ap2').mano; return [m.t, m.im.length, m.im[0].s.startsWith('data:')]; }""")
    ok(r == [['TRATTO'], 1, False], 'S3 tratto fatto mentre l’immagine si alleggerisce: ci sono tutti e due', r); ok(not c.errori, 'nessun errore di pagina', c.errori[:2]); b.close()
srv.shutdown(); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); raise SystemExit(1 if err else 0)
