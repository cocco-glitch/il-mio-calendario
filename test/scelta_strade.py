"""N93 (01/01/2027, condizione e di D): il record della scelta a mano (`sceltapiano`) passa da tutte le strade come gli altri dati.
- E «Esci e cancella»: su Drive c'è, sul dispositivo non resta (memoria, disco, segno «Chiudi»);
- C cambio account: UNO esce senza cancellare, entra DUE: la scelta di UNO non è di DUE, né qui né nel suo Drive; UNO rientra e la ritrova;
- A app dentro Claude: si salva, si rilegge dopo un riavvio, sta nel backup e torna su un dispositivo vuoto.
Google e Drive finti, dati inventati."""
import json, os, sys
from comune_account import *
from comune import chiudi_rete, attesa
RAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
PIANO = """async () => { await Studio.pronto(); const g = ymd(oggi()), v = (u, l) => ({ k: 'BIO~s1~' + u + '~L' + l, t: u, uid: u, livelloCognitivo: l, min: 45, ora: '10:00' });
  Studio.importa({ formato: 'pacchetto-studio', tipo: 'piano', id: 'ai-s1', titolo: 'Piano di UNO', aggiornato: new Date().toISOString(), proprio: true, origine: 'ai_neuro', giorniTeoria: 1, giorni: [{ data: g, n: 1, voci: [v('U1', 1), v('U2', 1)] }], unita: ['U1', 'U2'].map(uid => ({ uid, titolo: uid, prereq: [], minutiBase: 60 })), vincoliAI: { materiaCodice: 'BIO', dataTarget: ymd(piuGiorni(oggi(), 14)), maxOreGiorno: 4, finestreSettimanali: [], sorgentiDriveIds: [] } }, false, true);
  await Stato.salva({ id: 'sce-ai-s1', type: 'sceltapiano', updatedAt: 0, fuori: ['U2'], ore: 7.5 }); await Stato.scritto(); }"""
QUI = "() => { const r = Stato.rec.get('sce-ai-s1'); return r && !r.deleted ? [r.fuori, r.ore] : null; }"
LETTA = "() => { const p = Studio.pkPiani().find(p => p.id === 'ai-s1'); return p ? [p.vincoliAI.fuori || null, p.vincoliAI.oreScelte ?? null] : null; }"
DISCO = "() => DB.tutti ? DB.tutti().then(l => l.filter(r => r.id === 'sce-ai-s1' || r.type === 'sceltapiano').length) : DB.uno('sce-ai-s1').then(r => r ? 1 : 0)"
SU = [['U2'], 7.5]
with sync_playwright() as p:
    b = p.chromium.launch()
    def uno(): c = Caso(b); c.uno_dentro(); c.a.evaluate(PIANO); c.a.evaluate("() => Drive.sincronizza(false)"); c.a.wait_for_function(FERMO, timeout=20000); return c
    c = uno(); ok(c.a.evaluate(QUI) == SU and c.a.evaluate(LETTA) == SU and c.a.evaluate(DISCO) == 1 and 'sceltapiano' in c.su('uno'), 'E la scelta è qui, sul disco e nel Drive di UNO')
    c.a.evaluate("() => { vai('cal'); vai('oggi'); }"); ok(c.a.locator('.avviso-tolti').count() == 1, 'E l’avviso c’è: U2 è in calendario'); c.a.locator('.avviso-tolti button', has_text='Chiudi').click(); ok(c.a.evaluate("() => !!localStorage.getItem('imc-tolti')"), 'E «Chiudi» lascia il segno di oggi')
    c.a.evaluate("() => { window.__qui = 1; void Privacy.esci(true); }"); c.a.wait_for_function("() => !window.__qui && typeof Stato !== 'undefined' && !!document.querySelector('.tabbar')", timeout=60000); c.a.evaluate("() => Studio.pronto()")
    ok(c.a.evaluate(QUI) is None and c.a.evaluate(DISCO) == 0, 'E «Esci e cancella»: la scelta non resta, né in memoria né sul disco'); ok(c.a.evaluate("() => localStorage.getItem('imc-tolti')") is None, 'E sparisce anche il segno di «Chiudi»'); ok('sceltapiano' in c.su('uno'), 'E nel Drive di UNO resta'); ok(not c.errori, 'E nessun errore %s' % c.errori[:2]); c.c.close()
    c = uno(); c.a.evaluate("() => Drive.logout()"); c.a.wait_for_function(FERMO, timeout=20000); c.entra('due'); ok(c.a.evaluate(QUI) is None and c.a.evaluate(LETTA) is None, 'C entra DUE: né piano né scelta di UNO'); c.a.evaluate("() => Drive.sincronizza(false)"); c.a.wait_for_function(FERMO, timeout=20000); ok('sceltapiano' not in c.su('due') and 'di UNO' not in c.su('due'), 'C nel Drive di DUE niente di UNO')
    c.a.evaluate("() => Drive.logout()"); c.a.wait_for_function(FERMO, timeout=20000); c.entra('uno'); c.a.evaluate("() => Drive.sincronizza(false)"); c.a.wait_for_function(FERMO, timeout=20000); ok(c.a.evaluate(QUI) == SU and c.a.evaluate(LETTA) == SU, 'C UNO rientra: la scelta è la sua'); ok(not c.errori, 'C nessun errore %s' % c.errori[:2]); c.c.close()
    sa, ba = servi(os.path.join(RAD, 'dist-artefatto')); e2 = []
    def claude():
        x = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(x, forza=True); q = x.new_page(); q.on('pageerror', lambda e: e2.append(str(e))); q.add_init_script("window.claude = { use: async () => null };"); q.goto(ba + 'index.html'); q.wait_for_selector('.tabbar'); return q
    q = claude(); ok(q.evaluate('() => IN_ARTEFATTO') is True, 'A è l’app dentro Claude'); q.evaluate(PIANO); q.reload(); q.wait_for_selector('.tabbar'); q.evaluate("() => Studio.pronto()"); ok(q.evaluate(QUI) == SU and q.evaluate(LETTA) == SU, 'A salvata e riletta dopo il riavvio')
    bk = q.evaluate("() => JSON.parse(JSON.stringify(Stato.esportaTutto()))"); ok(any(r.get('type') == 'sceltapiano' for r in bk), 'A sta nel backup')
    for modo in ('mancanti', 'ripristina'):
        w = claude(); w.evaluate("([r, m]) => { Stato.unisci(r, m); }", [bk, modo]); w.evaluate("() => Stato.scritto()"); w.reload(); w.wait_for_selector('.tabbar'); w.evaluate("() => Studio.pronto()"); ok(w.evaluate(QUI) == SU and w.evaluate(LETTA) == SU, 'A backup «%s» su un dispositivo vuoto: piano e scelta tornano' % modo); w.context.close()
    ok(not e2, 'A nessun errore %s' % e2[:2]); b.close()
srv.shutdown(); sa.shutdown(); print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
