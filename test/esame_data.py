"""25/12/2026, data d'esame sbagliata nella base: il secondo appello è lunedì 11/01/2027 alle 11:00, l'app diceva domenica 10.
A chi parte da zero trova l'11 alle 11:00; un solo record per esame;
Simulati: Google e Drive (test/drive_finto.py), orologio della pagina. Dati inventati."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, tutto_su, a_mano
srv, base = servi(); err = []; ID = 'esame-appello-2'
def ok(c, m, r=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (r,)))
    if not c: err.append(m)
VEC = {'id': ID, 'type': 'esame', 'updatedAt': 1796000000000, 'nome': 'Secondo appello semestre filtro', 'data': '2027-01-10', 'daSito': True}
SITO = "() => Stato.prendi('pk-piano-raffinamento') && Stato.rec.get('esame-appello-1')"
LEGGI = "i => { const r = Stato.rec.get(i); return r ? r.deleted ? 'eliminato' : [r.data, r.ora || '', r.nome, r.nota || ''].join('|') : null; }"
QUANTI = "() => Stato.tutti('esame').filter(e => /Secondo appello/.test(e.nome)).length"
GIUSTO = '2027-01-11|11:00|Secondo appello semestre filtro|'
def ricarica(pg):
    """Riapre l'app: i pacchetti del sito si rileggono, dopo la prima sincronizzazione."""
    pg.evaluate('() => Stato.scritto()'); pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function(SITO, timeout=15000); pg.evaluate('() => Studio.caricaDalSito()'); return pg
def con(b, rec):
    """Un dispositivo del proprietario che ha già `rec` nei dati (scritto con la sua ora, come arriva da Drive) e riapre l'app."""
    d = Drive(); a = dispositivo(b, base, d); sync(a); a.wait_for_function(SITO, timeout=15000)
    a.evaluate("async r => { Stato.rec.delete(r.id); Stato.unisci([r]); await Stato.scritto(); }", rec); return d, ricarica(a)
with sync_playwright() as p:
    b = p.chromium.launch()
    d = Drive(); a = dispositivo(b, base, d); sync(a); a.wait_for_function(SITO, timeout=15000); a.evaluate('() => Studio.caricaDalSito()')
    r = [a.evaluate(LEGGI, ID), a.evaluate(LEGGI, 'esame-appello-1'), a.evaluate(QUANTI)]; ok(r == [GIUSTO, '2026-12-10||Primo appello semestre filtro|', 1], 'A da zero: secondo appello l\'11/01 alle 11:00, il primo resta il 10/12, nessun doppione', r); ok(not a.errori, 'A nessun errore di pagina', a.errori[:2]); a.context.close()

    b.close()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err)); sys.exit(bool(err))
