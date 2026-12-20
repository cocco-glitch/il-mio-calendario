"""C2 (20/12, sync dei piani). Segnalazione dell'utente: «a volte mi ritrovo programmi che avevo già eliminato», soprattutto dopo
gli aggiornamenti. Dispositivo Y con la copia vecchia: un piano (o un pacchetto del sito) eliminato su X 5 minuti fa. All'avvio, prima
che arrivi la lapide, Y fa una scrittura automatica (migrazione del titolo; pacchetto del sito reimportato con la memoria vuota) con
updatedAt = adesso, che batte la lapide più vecchia: il piano rinasce su tutti i dispositivi. Ora le scritture automatiche aspettano la
prima sync dell'avvio (Drive.primaSync) e non rimettono un piano eliminato (salvaPiano auto = scelta non dell'utente, K-17)."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# Y con Drive collegato ma la prima sync non ancora finita; nessuna sync vera (niente Google nei test)
COLLEGA = "() => { Drive.programma = () => {}; Drive.sincronizza = async () => {}; Drive.stato.email = 'prova@example.com'; }"
FINE = "() => { if (Drive.finePrima) Drive.finePrima(); return new Promise(ok => setTimeout(ok, 300)); }"
LAPIDE = "id => { const r = JSON.parse(JSON.stringify(Stato.rec.get(id) || { id, type: 'pacchetto' })); Stato.unisci([{ ...r, deleted: true, updatedAt: Date.now() - 300000 }]); }"

def pagina(b):
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pe = []
    pg.on('pageerror', lambda e: pe.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    return ctx, pg, pe

with sync_playwright() as p:
    b = p.chromium.launch()
    # 1. migrazione del titolo (MIGRAZIONI all'avvio) su un piano AI eliminato altrove
    ctx, pg, pe = pagina(b)
    pg.evaluate("""() => { Stato.salva({ id: 'pk-ai-t', type: 'pacchetto', updatedAt: 0, contenuto: { formato: 'pacchetto-studio', id: 'ai-t', tipo: 'piano',
        origine: 'ai_neuro', titolo: '🧠 Chimica entro 2027-01-11', aggiornato: '2026-12-01', giorni: [], unita: [], vincoliAI: { dataTarget: '2027-01-11', materiaCodice: 'C' } } });
      Stato.rec.get('pk-ai-t').updatedAt = Date.now() - 3600e3; }""")   # creato un'ora fa
    pg.evaluate(COLLEGA)
    pg.evaluate("() => PianiAI.migraTitoli()")
    pg.evaluate(LAPIDE, 'pk-ai-t')   # la sync porta la lapide di X (5 minuti fa)
    pg.evaluate(FINE)
    r = pg.evaluate("() => { const r = Stato.rec.get('pk-ai-t'); return { del: !!r.deleted, titolo: r.contenuto && r.contenuto.titolo }; }")
    ok(r['del'], 'piano AI eliminato su un altro dispositivo: la migrazione automatica non lo fa rinascere (%s)' % r)
    ok(not pe, 'nessun errore nella pagina %s' % pe[:2])
    ctx.close()
    # 2. pacchetto del sito reimportato con la memoria vuota (aggiornamento) sopra la lapide della nuvola
    ctx, pg, pe = pagina(b)
    pg.wait_for_function("() => !!Stato.prendi('pk-step-1')", timeout=15000)
    pg.evaluate("() => Stato.togliLocale(['pk-step-1'])")   # memoria vuota per questo record
    pg.evaluate(COLLEGA); pg.evaluate("() => { Drive.eProprietario = () => true; window.__sito = Studio.caricaDalSito(); }")
    pg.evaluate("() => Promise.race([window.__sito, new Promise(ok => setTimeout(ok, 1500))])")
    pg.evaluate(LAPIDE, 'pk-step-1')
    pg.evaluate(FINE); pg.evaluate("() => window.__sito")
    r = pg.evaluate("() => { const r = Stato.rec.get('pk-step-1'); return r ? !!r.deleted : 'assente'; }")
    ok(r is True, 'pacchetto del sito eliminato altrove: dopo un aggiornamento non rinasce sopra la lapide (%s)' % r)
    ok(not pe, 'nessun errore nella pagina %s' % pe[:2])
    ctx.close()
    # 3. etichetta dello stato: il giorno quando l'ultima sync non è di oggi
    ctx, pg, pe = pagina(b)
    r = pg.evaluate("""() => { Drive.stato.sync = 'ok'; Drive.stato.ultimoSync = Date.now() - 2 * 86400000; const vecchia = descrSync().testo;
      Drive.stato.ultimoSync = Date.now(); return [vecchia, descrSync().testo, new Date(Date.now() - 2 * 86400000).toLocaleDateString('it-IT', { day: 'numeric', month: 'short' })]; }""")
    ok(r[2] in r[0] and r[2] not in r[1] and r[1].startswith('Sincronizzato · '), 'stato «Sincronizzato»: giorno solo se non è oggi %s' % r[:2])
    ctx.close()
    b.close()
srv.shutdown()
if err: print('\n'.join('FAIL ' + e for e in err)); sys.exit(1)
print('TUTTO OK')
