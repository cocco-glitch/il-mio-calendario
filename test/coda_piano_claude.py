"""17/12/2026 (utente: «il motore che crea i materiali nell'artefatto deve essere il mio abbonamento Claude, non una chiave API:
me l'ha chiesta mentre doveva partire subito»). Dentro claude.ai IA.invia passa già dal motore `sample` (piano Claude di chi guarda),
ma la coda pianificava il lotto solo sui fornitori con chiave (IA.pianificaBudgetCaratteri, IA.budgetComune → null): «Nessun provider
disponibile ha budget sufficiente», 0 chiamate al piano, «🔑 Serve una chiave AI» e «L'AI gratuita si ricarica…» a schermo.
- A artefatto, solo piano Claude: budget di «genera» non nullo con prov 'claude'; budgetComune non nullo.
- B «Prepara la giornata» nell'artefatto: domande pronte senza nessuna chiave; ogni chiamata AI passa da Artefatto.invia (il piano);
    «🟢 AI pronta», guida delle chiavi nascosta, niente «AI gratuita»; 360 px senza scorrimento.
- C trasporto reale: la capacità `sample` del visore viene chiamata (prima: 0 chiamate).
- D PWA: con la sola chiave Claude il budget è di Claude; con anche una chiave Groq resta quello dei gratuiti (comportamento di prima).
Pagine di biologia (IT) ed economics (EN). Servizi simulati: window.claude (sample, connettore Drive con il testo salvato),
mockCervello al posto del modello dietro Artefatto.invia, rete esterna bloccata."""
import os, sys, base64, json, hashlib
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attendi_async, attesa
from mock_cervello import MOCK_CERVELLO
import subprocess

QUI = os.path.dirname(os.path.abspath(__file__))
RAD = os.path.join(QUI, '..')
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srvA, baseA = servi(os.path.join(RAD, 'dist-artefatto'))
srvP, baseP = servi(os.environ.get('IMC_TEST_DIST', os.path.join(RAD, 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

MOD = '2026-12-01T10:00:00.000Z'
EOL = ['La membrana cellulare\ncontiene un doppio strato fosfolipidico con proteine di trasporto. ',
       'Il trasporto attivo usa ATP\nper spostare ioni contro gradiente.\n',
       'Market equilibrium occurs\nwhere demand meets supply. ']
corpo = json.dumps({'formato': 'imc-testo-1', 'id': 'pdfG', 'modificato': MOD, 'parte': 0, 'parti': 1, 'da': 0, 'pagine': EOL})
FILES = [{'id': 'pdfG', 'title': 'Fasano bio.pdf', 'mimeType': 'application/pdf', 'modifiedTime': MOD, 'fileSize': '225503560'},
         {'id': 'txt-pdfG', 'title': 'testo-pdfG-' + hashlib.sha256(MOD.encode()).hexdigest()[:8] + '.json', 'mimeType': 'application/json',
          'modifiedTime': MOD, 'b64': base64.b64encode(corpo.encode()).decode()}]
# visore di claude.ai: `sample` (piano Claude) e connettore Drive; `sample` risponde '{}' (qui conta solo che venga chiamato)
VISORE = """(files) => { window.__v = { sample: 0, files };
  const mcp = { callTool: async (s, tool, inp) => {
    if (tool === 'search_files') { const m = /title contains '([^']+)'/.exec(inp.query || ''); return { payload: { files: __v.files.filter(f => !m || f.title.includes(m[1])) } }; }
    const f = __v.files.find(x => x.id === inp.fileId); if (!f) throw new Error('not found');
    if (tool === 'get_file_metadata') return { payload: f };
    if (f.mimeType === 'application/pdf') throw new Error('File too large for download, over limit of 10 MB.');
    return { payload: { content: f.b64, mimeType: f.mimeType } }; } };
  window.claude = { use: async c => c === 'mcp' ? mcp : c === 'sample' ? async (t, o) => { __v.sample++; return { text: '{}', modelTierApplied: o.modelTier, modelApplied: null }; } : null };
}"""
PIANO = """async () => { await caricaChunk('motore-piano.js', () => typeof MotorePiano !== 'undefined'); await caricaFontiStudio(); await Studio.pronto(); await caricaStrumentiQuiz(); await CodaQuiz.svuotaTutto();
  Stato.salva({ id: 'lib-bio', type: 'libro', updatedAt: 0, nome: 'Fasano', materia: 'Biologia', fonte: 'auto', mappa: null, pdf: [{ nome: 'Fasano bio.pdf', id: 'pdfG' }] }, true);
  const oggi = new Date(); oggi.setHours(0, 0, 0, 0);
  const U = [{ uid: 'U1', titolo: 'Membrana e mercato', prereq: [], densita: 3, minutiBase: 60, concettiChiave: [], fileId: 'pdfG', nomeFile: 'Fasano bio.pdf', pagine: [1, 3] }];
  const v = { materiaCodice: 'B', archetipo: 'scienze_sperimentali', sorgentiDriveIds: ['pdfG'], dataTarget: ymd(piuGiorni(oggi, 14)), livelloPartenza: 'da_zero', livelloObiettivo: 4,
    finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: '08:00', oraFine: '21:00' })), maxOreGiorno: 6 };
  const x = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, unita: U, pid: 'ai-cl', titolo: 'Piano Claude' }));
  x.piano.unita = U; x.piano.vincoliAI = v; PianiAI.salvaPiano(x.piano);
  const p = Studio.pkPiani().find(p => p.id === 'ai-cl');
  return PianificazioneQuiz.daPianoAI(p, (vv, g) => Studio.dataVoce(vv, g, p.id)).map(u => u.micro.id); }"""
# il modello dietro il piano: stesse risposte dei modelli veri (mockCervello), entrando da Artefatto.invia come fa IA.invia in Claude
MODELLO = """() => { window.__inv = 0; const m = mockCervello({ modello: 'Claude · Standard' });
  Artefatto.invia = async (msgs, r, o, comeJson) => { __inv++; const x = await m(msgs, { ...(o || {}), fase: r });
    return { testo: JSON.stringify(x.j), prov: 'claude', modello: 'Claude · Standard', uso: { in: 1, out: 1 }, ...(comeJson ? { j: x.j } : {}) }; }; }"""
PRONTE = "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).filter(l => l.specifica.pianoId === 'ai-cl').reduce((t, l) => t + CodaQuiz.valideDi(l.risultati || [], l.revisioni || []), 0)"
ERRORI = "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l => l.ultimoErrore || '').filter(Boolean)"
FOGLIO = "() => { const f = document.querySelector('.foglio, [role=dialog]'); return f ? f.innerText : ''; }"

with sync_playwright() as pw:
    br = pw.chromium.launch()
    def pagina(base, visore=True):
        ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
        ctx.add_init_script(MOCK_CERVELLO)
        ctx.route('https://**/*', lambda r: r.abort())
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(ruolo_url(base + 'index.html', 'owner')); pg.wait_for_function("() => (typeof Stato !== 'undefined' && !!document.querySelector('.tabbar'))")
        if visore: pg.evaluate(VISORE, FILES)
        return pg, errs

    # ---------- A + B. artefatto, solo piano Claude ----------
    pg, errs = pagina(baseA)
    ok(pg.evaluate("IA.unaChiave && IA.claude"), 'A il piano Claude conta come motore')
    b = pg.evaluate("IA.pianificaBudgetCaratteri('genera', 2000)")
    ok(bool(b) and b['prov'] == 'claude' and b['caratteri'] > 10000, 'A budget di «genera» sul piano Claude: %s' % b)
    ok((pg.evaluate("IA.budgetComune('genera', 2000, 5000)") or 0) > 5000, 'A budget comune sul piano Claude')
    ids = pg.evaluate(PIANO)
    pg.wait_for_function("() => (typeof Artefatto !== 'undefined')", timeout=10000)
    pg.evaluate(MODELLO)
    pg.evaluate("(ids) => { document.querySelectorAll('.aiuto, .visore, .foglio-sfondo').forEach(x => x.remove()); CodaQuizUI.apri({ pianoId: 'ai-cl', unita: ids, carte: true }); }", ids)
    attesa(lambda: attendi_async(pg, "async () => (" + PRONTE + ")().then(n => n > 0)", timeout=30000))
    n = pg.evaluate(PRONTE)
    ok(n > 0, 'B domande pronte senza nessuna chiave API: %d (errori: %s)' % (n, pg.evaluate(ERRORI)[:2]))
    ok(pg.evaluate("__inv") > 0, 'B ogni chiamata AI passa dal piano Claude (Artefatto.invia): %d' % pg.evaluate("__inv"))
    ok(pg.evaluate("Object.keys(localStorage).filter(k => /chiave|key/i.test(k) && localStorage.getItem(k)).length") == 0, 'B nessuna chiave API salvata')
    s = pg.evaluate(FOGLIO)
    ok('Serve una chiave AI' not in s or pg.evaluate("[...document.querySelectorAll('details')].every(d => !/Serve una chiave AI/.test(d.innerText) || d.hidden || !d.offsetParent)"),
       'B guida «Serve una chiave AI» nascosta')
    ok('AI gratuita' not in s and 'Nessun provider' not in s, 'B niente «AI gratuita» né «Nessun provider» a schermo: %r' % s[:200])
    ok(not pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"), 'B 360 px senza scorrimento')
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'coda_piano_claude.png'))
    ok(not errs, 'B nessun errore JS (%s)' % errs[:2])
    pg.context.close()

    # ---------- C. trasporto reale: la capacità `sample` ----------
    pg, errs = pagina(baseA)
    r = pg.evaluate("IA.chiedi([{ role: 'system', content: 'Rispondi in JSON.' }, { role: 'user', content: 'Prova' }], 'genera', {}).then(x => x.prov, e => 'errore: ' + e.message)")
    ok(pg.evaluate("__v.sample") > 0, 'C la capacità sample del visore (piano Claude) è chiamata: %d volte (%s)' % (pg.evaluate("__v.sample"), r))
    pg.context.close()

    # ---------- D. PWA ----------
    pg, errs = pagina(baseP, visore=False)
    pg.evaluate("localStorage.setItem('imc-claude-chiave', 'sk-ant-' + 'x'.repeat(40))")
    b = pg.evaluate("IA.pianificaBudgetCaratteri('genera', 2000)")
    ok(bool(b) and b['prov'] == 'claude', 'D PWA con la sola chiave Claude: budget di Claude (%s)' % (b and b['prov']))
    pg.evaluate("IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48))")
    b = pg.evaluate("IA.pianificaBudgetCaratteri('genera', 2000)")
    ok(bool(b) and b['prov'] == 'groq', 'D con anche Groq: budget dei gratuiti come prima (%s)' % (b and b['prov']))
    ok(not errs, 'D nessun errore JS (%s)' % errs[:2])
    br.close()

srvA.shutdown(); srvP.shutdown()
print('\n%s' % ('TUTTO OK' if not err else '%d FALLITI' % len(err)))
raise SystemExit(1 if err else 0)
