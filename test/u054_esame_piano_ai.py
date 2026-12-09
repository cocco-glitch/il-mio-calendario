"""U-054 (riparo S): la data d'esame di un piano AI (vincoliAI.dataTarget) vale come esame.
Prima esamiNoti() leggeva solo gli esami salvati e i piani generati col campo `generato.esame`: con soltanto un piano AI
a 5 giorni dall'esame, la modalità esame restava spenta, Oggi non mostrava l'esame e la ritenzione dei ripassi restava
0,90 invece di 0,95 (Ripassi.ritenzione contava solo gli esami salvati). Ora esamiNoti() aggiunge la data dei piani AI
attivi (non nascosti) e Ripassi.ritenzione usa esamiNoti(): una sola lista di esami per tutta l'app."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete

srv, BASE = servi()
err, fallimenti = [], 0
def ok(c, m):
    global fallimenti
    print(('  ok  ' if c else '  FAIL ') + m)
    if not c: fallimenti += 1

PIANO = """() => { const oggi = ymd(new Date()), es = ymd(new Date(Date.now() + 5 * 864e5));
  Stato.salva({ id: 'pk-ai-u054', type: 'pacchetto', updatedAt: 0, contenuto: { formato: 'pacchetto-studio', versione: 1, tipo: 'piano', id: 'ai-u054',
    titolo: '🧠 Chimica entro ' + es, aggiornato: oggi, origine: 'ai_neuro', proprio: true, giorniTeoria: 1, vincoliAI: { materiaCodice: 'C', dataTarget: es },
    giorni: [{ data: oggi, voci: [{ k: 'C~ai-u054~u1', t: 'Gas', uid: 'u1', min: 30 }] }] } });
  Stato.notifica(); return es; }"""

with sync_playwright() as p:
    ctx = p.chromium.launch().new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { imp().ritenzione = 0.9; }")   # senza scelta manuale vale la ritenzione del profilo (0,88)
    ok(pg.evaluate("() => esamiNoti().length") == 0 and pg.evaluate("() => Ripassi.ritenzione(ymd(new Date()))") == 0.9, 'senza esami: nessun esame noto, ritenzione 0,90')
    es = pg.evaluate(PIANO)
    pg.wait_for_function("() => Studio.pianiAttivi().some(p => p.id === 'ai-u054')")
    noti = pg.evaluate("() => esamiNoti()")
    ok(any(e['data'] == es and e.get('materie') == ['C'] for e in noti), 'il piano AI dà un esame il %s con la sua materia (%s)' % (es, noti))
    ok(pg.evaluate("() => modalitaEsame()") == 5, 'modalità esame accesa: mancano 5 giorni (%s)' % pg.evaluate("() => modalitaEsame()"))
    r = pg.evaluate("() => Ripassi.ritenzione(ymd(new Date()))")
    ok(r == 0.95, 'ritenzione dei ripassi 0,95 nei 14 giorni prima dell\'esame del piano (%s)' % r)
    # un esame salvato con la stessa data non si duplica
    pg.evaluate("es => { Stato.salva({ id: 'es-u054', type: 'esame', updatedAt: 0, nome: 'Chimica', data: es }); Stato.notifica(); }", es)
    n = pg.evaluate("es => esamiNoti().filter(e => e.data === es).length", es)
    ok(n == 1, 'con un esame salvato nello stesso giorno resta un solo esame (%d)' % n)
    # piano nascosto: la sua data non conta più
    pg.evaluate("() => { Stato.salva({ ...Stato.prendi('es-u054'), deleted: true }); Studio.nascondiPiano('ai-u054', true); Stato.notifica(); }")
    ok(pg.evaluate("() => esamiNoti().length") == 0 and pg.evaluate("() => Ripassi.ritenzione(ymd(new Date()))") == 0.9, 'piano nascosto: nessun esame, ritenzione di nuovo 0,90')
    ok(not err, 'nessun errore JS: %s' % err[:3])
srv.shutdown()
print('TUTTO OK' if not fallimenti else 'FALLITI: %d' % fallimenti)
sys.exit(1 if fallimenti else 0)
