"""Piano finto e materiali finti (lezioni, quiz, carte, timer) per i test di «Ricalcola»: ricalcola_fatto.py, ricalcola_anteprima.py.
Argomenti: [codice materia, nome, unità, giorni all'esame, vincoli in più, id del piano]."""
import os
from comune import chiudi_rete, ricalcolo_pronto, ruolo_url

CREA = """async ([cod, nome, n, giorni, opz, pid = 'ai-rf']) => { await Studio.pronto(); await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); await caricaChunk('uso.js', () => typeof Uso !== 'undefined');
  const U = Array.from({ length: n }, (_, i) => ({ uid: 'U' + (i + 1), titolo: nome + ' ' + (i + 1), prereq: [], densita: 3, minutiBase: 160, concettiChiave: [] })), data = ymd(piuGiorni(oggi(), giorni));
  const v = { materiaCodice: cod, archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: data, livelloPartenza: 'intermedio', livelloObiettivo: 4, giorniFinale: Pianificatore.giorniFinaleDi(ymd(oggi()), data),
    finestreSettimanali: [1, 2, 3, 4, 5, 6, 0].map(g => ({ giornoSettimana: g, oraInizio: '08:00', oraFine: '21:00' })), maxOreGiorno: 6, livelloIntensita: 3, profiloBio: { cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 50 }, ...opz };
  const x = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, unita: U, pid, titolo: 'Piano ' + nome }));
  if (!x.piano.gradino) x.piano.unita = U; PianiAI.salvaPiano(x.piano);
  window.P = () => Studio.pkPiani().find(p => p.id === pid);
  window.V = (u, l) => P().giorni.flatMap(g => g.voci).filter(v => v.uid === u && (!l || v.livelloCognitivo === l) && !v.isRipassoFSRS);
  window.daFare = (u, l) => V(u, l).filter(v => !Studio.stepFatto(v.k, P())).reduce((a, v) => a + v.min, 0);
  window.fatte = (u, l) => V(u, l).filter(v => Studio.stepFatto(v.k, P())).length;
  const s = r => Stato.salva({ updatedAt: 0, ...r }, true);
  window.lez = (u, n, pos, id = 'lz-' + u, piano) => s({ id, type: 'lezione', v: 1, fileId: 'lib-x', pagine: [1, 2], titolo: 'x', livello: 'media', pos, piano: piano === undefined ? V(u, 1)[0].k : piano, schermate: Array.from({ length: n }, (_, i) => ({ concetto: 'c' + i, pagine: [1], testo: 't', livello: 'media', domande: [] })) });
  window.quiz = (u, n, risposte, id = 'qc-' + u) => { s({ id, type: 'qcreato', titolo: 'q', materia: 'x', creato: new Date().toISOString(), ...(u ? { pianoId: pid, uid: u } : {}), domande: Array.from({ length: n }, (_, i) => ({ id: id + '-' + i, sk: id, t: 'fill', lv: 'Completamento', q: 'a' + i, a: ['1'], show: '1', e: 'b' })) });
    for (let i = 0; i < risposte; i++) s({ id: 'sq-' + id + '-' + i, type: 'statq', sk: id, n: 1, ok: i % 2, esito: !!(i % 2), ultima: ymd(piuGiorni(oggi(), i % 2 ? 0 : -1)) }); };
  window.carte = (u, n, viste) => { const mz = creaMazzoPiano(pid, u, 'm'); for (let i = 0; i < n; i++) { s({ id: 'ca-' + u + i, type: 'carta', mazzo: mz, f: 'f' + i, r: 'r', tipo: 'base' });
    if (i < viste) s({ id: 'mem-cr-ca-' + u + i, type: 'memoria', er: 'carta:ca-' + u + i, d: 5, s: 3, due: ymd(piuGiorni(oggi(), 3)), ultimo: ymd(oggi()), log: [] }); } return Carte.voci().filter(v => v.c.mazzo === mz && Carte.mem(v)).length; };
  window.timer = (k, m) => { const d = new Date(); s({ id: 'ses-' + uid(), type: 'sessione', data: ymd(d), inizio: dtStr(d), dev: Privacy.idDispositivo(), minuti: m, m: materiaDi(k), k, titolo: 'x' }); };
  window.ric = async () => { await AdattaPiano.ricalcola(P()); document.querySelectorAll('dialog[open]').forEach(d => d.close()); return P().rev || 0; };
  return { n: P().giorni.length, l1: V('U1', 1).map(v => v.min), g: P().gradino ? P().gradino.g : 0, fuori: (P().unitaFuori || []).length, chunk: typeof Materiali !== 'undefined' }; }"""

PIANI = "() => Studio.pkPiani().filter(p => PianiAI.eAI(p)).map(p => JSON.stringify({ ...p, aggiornato: 0 })).sort()"
# per giorno: minuti di studio da fare di tutti i piani AI, sovrapposizioni; per piano i minuti dei primi 10 giorni
GIORNI = """() => { const m = {}, o = [], per = {}; for (const p of Studio.pkPiani().filter(p => PianiAI.eAI(p) && !Studio.nascosto(p.id))) for (const g of p.giorni) if (g.data >= ymd(oggi())) for (const v of g.voci) { if (!v.ora || !v.min || Studio.stepFatto(v.k, p)) continue;
    m[g.data] = (m[g.data] || 0) + v.min; if (g.data <= ymd(piuGiorni(oggi(), 10))) per[p.id] = (per[p.id] || 0) + v.min; const a = daDt(g.data + 'T' + v.ora).getTime(); o.push([a, a + v.min * 6e4]); }
  o.sort((a, b) => a[0] - b[0]); return { max: Math.max(...Object.values(m)), sopra: o.filter((x, i) => i && x[0] < o[i - 1][1]).length, per, m }; }"""
APRI = "id => AdattaPiano.modifica(Studio.pkPiani().find(p => p.id === id))"
TRE = [('BIO', 'Biologia', 16, 19, 'ai-r1'), ('CHI', 'Chimica', 12, 33, 'ai-r2'), ('ECO', 'Economics', 10, 48, 'ai-r3')]

def ricalcoli_finiti(pg):
    """Aspetta che ogni ricalcolo automatico partito prima sia finito; se non ne è partito nessuno torna subito. Prima del gesto da provare va chiamata una volta: carica il pezzo e comincia a contarli."""
    pg.evaluate("""() => new Promise(ok => PianiAI.adatta(A => { if (window.__ric === undefined) { window.__ric = 0; const f = A.ricalcola; A.ricalcola = (...a) => { window.__ric++; return f(...a).finally(() => { window.__ric--; }); }; } ok(); }))""")
    pg.wait_for_function("() => window.__ric === 0", timeout=60000)


def strumenti(br, base, err):
    """Le funzioni dei test dell'anteprima (ricalcola_anteprima.py, ricalcola_ore.py): pagina, piani, apri, num, cambia, fascia, foto, ok."""
    FOTO = os.environ.get('RIC_FOTO')
    def ok(c, m):
        print(('  ok  ' if c else ' FAIL ') + m)
        if not c: err.append(m)
    def pagina(w=360, h=780, scala=1):
        ctx = br.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(ctx, forza=True); pg = ctx.new_page()
        pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.clock.install(time='2026-12-23T07:00:00+01:00'); pg.goto(ruolo_url(base + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
        if scala != 1: pg.evaluate("s => { Stato.salva({ ...imp(), scala: s }); applicaTema(); }", scala)
        return ctx, pg
    def piani(pg, l, opz=None):
        for cod, nome, n, g, pid in l: pg.evaluate("c => Stato.salva({ id: 'mat-' + c[0], type: 'materia', updatedAt: 0, codice: c[0], nome: c[1] }, true)", [cod, nome]); pg.evaluate(CREA, [cod, nome, n, g, {'gradino': 1, **(opz or {})}, pid])
    def apri(pg, pid='ai-r1'): pg.evaluate("() => document.querySelectorAll('.aiuto').forEach(x => x.remove())"); pg.evaluate(APRI, pid); ricalcolo_pronto(pg)
    num = lambda pg: [int(x) for x in pg.locator('.ric-num strong').all_inner_texts()]
    def cambia(pg, fai): fai(); pg.wait_for_selector('.ric-attesa'); ricalcolo_pronto(pg)
    def fascia(pg, da, a, sera=None): pg.evaluate("([da, a, s]) => { for (const x of Studio.pkPiani().filter(p => PianiAI.eAI(p))) { const p = JSON.parse(JSON.stringify(x)); p.vincoliAI.finestreSettimanali.forEach(f => { f.oraInizio = da; f.oraFine = a; }); if (s) p.vincoliAI.limiteSera = s; PianiAI.salvaPiano(p); } }", [da, a, sera])
    def foto(pg, nome):
        if FOTO: pg.wait_for_function("() => document.getAnimations().every(a => a.playState !== 'running')"); pg.screenshot(path=os.path.join(FOTO, nome + '.png'))
    return ok, pagina, piani, apri, num, cambia, fascia, foto
