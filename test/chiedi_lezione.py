"""23/12/2026 (voce dell'utente): «Chiedi a Wind» nella lezione, punto 1: la domanda parte con le pagine giuste. Build vera dell'artefatto in Chromium.
Simulati al confine: `sample` del visore (nessuna AI vera), Drive col testo salvato del libro. Una sola lezione, due materie nel libro (IT e EN).
- A nel prompt: concetto, spiegazione, la pagina del concetto e quella del libro che parla della domanda; la verifica aperta senza la sua soluzione;
- B la risposta cita la pagina della PROVA, non quella detta dal modello; una prova inventata: una sola seconda richiesta, poi «non lo confermo»;
- C la lezione resta identica. Uso: python3 test/chiedi_lezione.py"""
import os, json, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
RAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
P = ['La Dieta anseatica si riuniva per lo più a Lubecca e decideva sulle questioni comuni a tutte le città della lega.', 'Le città tedesche commerciavano sale, aringhe e pellicce lungo le rotte del Mar Baltico e del Mare del Nord.',
     'Una cocca di buone dimensioni trasportava circa cento tonnellate di merci con un equipaggio di una decina di uomini.', 'The demand curve slopes downward because buyers purchase smaller quantities at higher prices.']
SAMPLE = """window.__ch = []; window.__ris = []; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => { const p = turni.map(t => typeof t.content === 'string' ? t.content : JSON.stringify(t.content)).join('\\n');
  if (p.includes('ti fa una domanda')) { window.__ch.push(p); return { text: JSON.stringify(window.__ris.shift()), modelTierApplied: o.modelTier, modelApplied: null }; } return { text: '{}', modelTierApplied: o.modelTier, modelApplied: null }; } };"""
PREP = """async P => { await caricaFontiStudio(); await caricaFontiDrive(); PdfCache.prendi = async () => { throw new Error('PDF non sul dispositivo'); };
  const mod = '2026-12-01T10:00:00.000Z', imp = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(mod))), x => x.toString(16).padStart(2, '0')).join('').slice(0, 8);
  const files = [{ id: 'pdfH', name: 'Hansa.pdf', modifiedTime: mod }, { id: 't', name: 'testo-pdfH-' + imp + '.json', testo: JSON.stringify({ formato: 'imc-testo-1', id: 'pdfH', modificato: mod, parte: 0, parti: 1, da: 0, pagine: P }) }];
  Drive.cerca = async t => files.filter(f => f.name.startsWith(t)); Drive.scaricaTesto = async id => files.find(f => f.id === id).testo; Drive.api = async (p, o) => { const t = /name (?:contains|=) '([^']*)'/.exec(o.query.q)[1]; return { files: files.filter(f => f.name.includes(t)) }; };
  await Stato.salva({ id: 'libro-h', type: 'libro', updatedAt: 0, nome: 'Hansa', materia: 'Storia', fonte: 'auto', mappa: null, pdf: [{ nome: 'Hansa.pdf', id: 'pdfH', versione: 'a'.repeat(64), pagine: 4, driveModificato: mod }] }, true);
  await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'); const l = Lezione.nuova({ fileId: 'libro-h', pagine: [1, 2], titolo: 'La Hansa', materia: 'Storia' });
  l.schermate = [{ concetto: 'La Dieta', pagine: [1], livello: 'media', testo: 'SPIEGAZIONE della Dieta [p. 1].', domande: [{ q: 'Dove si riuniva di solito la Dieta?', opts: ['A Lubecca', 'A Bruges', 'A Londra'], giusta: 'A Lubecca' }, { q: 'Perché serviva?', giusta: 'SOLUZIONE-ATTESA.', perche: true }] }];
  await Lezione.salva(l); await Lezione.apri('libro-h', [1, 2]); window.__id = l.id; }"""
CHIEDI = """async ([q, ris]) => { window.__ch = []; window.__ris = ris; const l = Stato.prendi('libro-h'), t = (await testoLibro(l)).map(p => ({ ...p, s: String(p.n) })); const r = await Lezione.chiediWind(Lezione.prendi(window.__id), t.slice(0, 2), 0, q); return { r, ch: window.__ch }; }"""
FOTO = "() => { const { updatedAt, ...r } = Stato.prendi(window.__id); return JSON.stringify(r); }"
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); ctx.add_init_script(SAMPLE)
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(ruolo_url(base + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.wait_for_function('() => IN_ARTEFATTO'); pg.evaluate(PREP, P); pg.locator('.lz-testo', has_text='SPIEGAZIONE').wait_for(); prima = pg.evaluate(FOTO)
    x = pg.evaluate(CHIEDI, ['quante tonnellate portava una cocca?', [{'esito': 'libro', 'prove': [{'p': '2', 'frase': 'Una cocca di buone dimensioni trasportava circa cento tonnellate di merci'}], 'risposta': 'Circa cento tonnellate [p. 2].'}]])
    d = json.loads(x['ch'][0].split('=== DATI')[1]); ok(len(x['ch']) == 1 and d['concetto'] == 'La Dieta' and 'SPIEGAZIONE' in d['spiegazione'] and [y['p'] for y in d['pagine']] == ['1'] and '3' in [y['p'] for y in d['altre_pagine']],
       'A nel prompt: concetto, spiegazione, la pagina del concetto (%s) e quella che ne parla (%s)' % ([y['p'] for y in d['pagine']], [y['p'] for y in d['altre_pagine']]))
    ok(d['verifiche_aperte'] == ['Dove si riuniva di solito la Dieta?', 'Perché serviva?'] and 'SOLUZIONE-ATTESA' not in x['ch'][0] and 'giusta' not in json.dumps(d), 'A le verifiche aperte vanno senza la soluzione')
    ok(x['r'] == {'esito': 'libro', 'testo': 'Circa cento tonnellate [p. 3].'}, 'B la pagina citata è quella della prova, non quella detta dal modello: %s' % x['r'])
    falsa = {'esito': 'libro', 'prove': [{'p': '3', 'frase': 'Una cocca trasportava trecento tonnellate di grano e di vino francese'}], 'risposta': 'Trecento tonnellate [p. 3].'}; x = pg.evaluate(CHIEDI, ['quante tonnellate portava una cocca?', [falsa, falsa]])
    ok(len(x['ch']) == 2 and x['r']['esito'] == 'manca' and 'recento' not in x['r']['testo'], 'B prova inventata: una sola seconda richiesta, poi non la dà per certa: %s' % x['r'])
    ok(pg.evaluate(FOTO) == prima, 'C la lezione resta identica'); ok(not errs, 'nessun errore JS: %s' % errs[:3]); br.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d ERRORI' % len(err)); raise SystemExit(bool(err))
