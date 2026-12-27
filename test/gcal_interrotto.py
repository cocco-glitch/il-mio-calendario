"""28/12/2026 (voce 7): copia su Google Calendar interrotta a metà, o fatta da due finestre.
Il registro di ciò che è stato copiato si scriveva solo alla fine: un evento già copiato e poi eliminato nell'app restava per sempre su Google.
Google Calendar finto: nessuna rete, dati inventati."""
import json, os, sys
from urllib.parse import unquote
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, tutto_su, a_mano, crea, cambia

srv, BASE = servi(os.environ.get('IMC_TEST_DIST', os.path.abspath('dist')))
err = []
def ok(c, m, x=''):
    print('  ok  ' + m if c else '  FAIL %s %s' % (m, x), flush=True)
    if not c: err.append(m)

class DriveCal(Drive):
    """Drive finto più Google Calendar. `stop(metodo, quanti)`: None, oppure lo stato da rispondere; `dopo` = l'evento si scrive ma la risposta non torna."""
    def __init__(s): super().__init__(); s.cal = {}; s.stop = None; s.dopo = None; s.scritti = 0
    def chiama(s, metodo, url, corpo):
        if '/calendar/v3/' not in url: return super().chiama(metodo, url, corpo)
        p = [unquote(x) for x in url.split('/calendar/v3/')[1].split('?')[0].split('/')]
        if p == ['calendars']: i = 'cal%d' % (len(s.cal) + 1); s.cal[i] = {}; return [200, json.dumps({'id': i})]
        if len(p) == 2: return [200, json.dumps({'id': p[1]})] if p[1] in s.cal else [404, '{}']
        ev = s.cal[p[1]]; st = s.stop and s.stop(metodo, len(ev))
        if st: return [st, 'no']
        if metodo == 'DELETE': return [200, '{}'] if ev.pop(p[3], None) else [404, '{}']
        c = json.loads(corpo)
        if metodo == 'PUT' and p[3] not in ev: return [404, '{}']
        ev[c['id']] = c; s.scritti += 1; return [401, 'scaduto'] if s.dopo and s.dopo(len(ev)) else [200, '{}']
    def vedi(s): return sorted(e['summary'] for c in s.cal.values() for e in c.values())
ACCENDI = "async () => { GCal.programma = () => {}; const i = imp(); i.gcal = true; await Stato.salva(i, true); await GCal.allinea().catch(e => { window.__e = String(e); }); }"
ALLINEA = "async () => { await GCal.allinea(); }"

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])
    def nuovo(n):
        d = DriveCal(); A = dispositivo(b, BASE, d)
        for i in range(n): crea(A, 'ev%d' % i, 'Evento %d' % i)
        tutto_su(A)
        A.wait_for_function("() => Stato.tutti('esame').length > 0")   # 26/12: gli esami noti arrivano col piano, poco dopo l'accesso: a copia già fatta sembravano rimandati
        a_mano(A); return d, A
    def elimina(A, *ids): A.evaluate("async l => { l.forEach(i => Stato.elimina(i)); await Stato.scritto(); }", list(ids))

    d, A = nuovo(6); A.evaluate(ACCENDI); ok(d.vedi() == ['Evento %d' % i for i in range(6)], 'senza intoppi: tutti gli eventi su Google', d.vedi())
    n = d.scritti; A.evaluate(ALLINEA); ok(d.scritti == n, 'senza intoppi: la seconda volta non rimanda niente', d.scritti - n)
    cambia(A, 'ev3', titolo='Evento 3 spostato'); elimina(A, 'ev0'); A.evaluate(ALLINEA); ok(d.scritti == n + 1 and d.vedi() == ['Evento 1', 'Evento 2', 'Evento 3 spostato', 'Evento 4', 'Evento 5'], 'senza intoppi: parte solo ciò che è cambiato', [d.scritti - n, d.vedi()])

    for nome, attr, f in (('l’accesso scade dopo 4 eventi', 'stop', lambda m, n: 401 if n >= 4 and m != 'GET' else None), ('l’evento arriva ma la risposta no', 'dopo', lambda n: n >= 4)):
        d, A = nuovo(6); setattr(d, attr, f); A.evaluate(ACCENDI); meta = d.vedi(); setattr(d, attr, None)
        copiati = A.evaluate("t => Stato.tutti('evento').filter(e => t.includes(e.titolo)).map(e => e.id)", meta); elimina(A, *copiati); A.evaluate(ALLINEA)
        ok(len(meta) == 4 and d.vedi() == sorted(set('Evento %d' % i for i in range(6)) - set(meta)), nome + ': gli eventi copiati e poi eliminati spariscono da Google, gli altri arrivano', [meta, d.vedi()])
        n = d.scritti; A.evaluate(ALLINEA); ok(d.scritti == n, nome + ': poi niente si rimanda', d.scritti - n)

    # 28/12: le due cure insieme. Google diventa muto proprio fra «segnato» e «mandato» (tempo massimo vero, 45 s, 30 volte più veloce): la copia si ferma lì, poi si riprende
    MUTO = """a => { const t = AbortSignal.timeout.bind(AbortSignal); AbortSignal.timeout = ms => t(ms / 30); const v = window.fetch; window.__n = 0; window.__muto = a; window.__chieste = 0;
      window.fetch = async (u, o = {}) => { if (!String(u).includes('/calendar/v3/') || !__muto || o.method !== __muto.metodo || (!__muto.giu && ++__n < __muto.dopo)) return v(u, o);
        __muto.giu = true; __chieste++; if (__muto.arriva) await v(u, o); return new Promise((ok, ko) => { const s = o.signal; if (s.aborted) ko(s.reason); s.addEventListener('abort', () => ko(s.reason)); }); }; }"""
    PIANO = "async () => { await Stato.salva({ id: 'pk-g', type: 'pacchetto', updatedAt: 0, contenuto: { tipo: 'piano', id: 'pg', titolo: 'Piano di prova', giorni: [0, 1, 2].map(i => ({ data: ymd(piuGiorni(oggi(), i + 1)), voci: [{ k: 'X' + i, t: 'Blocco ' + i, min: 30, ora: '10:00' }] })) } }); }"
    for metodo in ('PUT', 'POST'):
        for arriva in (False, True):
            for dopo in (1, 4, 6):
                d, A = nuovo(4); caso = '%s muto alla %dª, %s' % (metodo, dopo, 'arrivato ma senza risposta' if arriva else 'mai arrivato'); A.evaluate(PIANO); A.evaluate(MUTO, {'metodo': metodo, 'dopo': dopo, 'arriva': arriva})
                A.evaluate(ACCENDI.replace('i.gcal = true;', 'i.gcal = i.gcalStudio = true;')); meta = d.vedi(); chieste = A.evaluate('() => __chieste'); A.evaluate('() => { __muto = null; }')
                tolti = [x for x in meta if x.startswith('Evento')][-1:]; A.evaluate("async t => { for (const e of Stato.tutti('evento')) if (t.includes(e.titolo)) Stato.elimina(e.id); if (t[1]) Stato.elimina('pk-g'); await Stato.scritto(); }", tolti + ['piano'] * (dopo == 6))   # l'ultimo evento arrivato si elimina prima di riprendere; fermi sui blocchi, anche il piano
                A.evaluate(ALLINEA); v = d.vedi(); atteso = sorted(['Evento %d' % i for i in range(4) if 'Evento %d' % i not in tolti] + ['Blocco %d' % i for i in range(3) if dopo < 6]); n = d.scritti; A.evaluate(ALLINEA)
                corto = lambda l: sorted(x.split(' · ')[-1] for x in l if '🎓' not in x);   # gli esami noti dell'app dipendono dalla data di oggi
                ok(chieste == 1 and corto(v) == corto(atteso), caso + ': si ferma alla prima, ripreso non manca e non resta niente', [chieste, len(meta), v]); ok(d.scritti == n and len(v) == len(set(v)), caso + ': nessun doppione, e poi niente si rimanda', [d.scritti - n, v]); A.context.close()

    # due finestre: B finisce dopo e non copre ciò che ha segnato A. Qui la copia parte solo quando la chiede la prova: anche la fine di una sincronia la avvia (06-drive.ts), e sotto carico quella
    # armata creando gli eventi (3 s) spediva ev2 da A prima di B, che non aveva più niente da mandare: l'attesa di __qui scadeva. Si aspetta quella in corso, poi il blocco si mette PRIMA della modifica
    # Limite: qui non si prova che a fine sincronia la copia parta da sola (in lista per dopo l'11/01)
    FERMA = "async () => { GCal.programma = () => {}; window.__copia = GCal.allinea; GCal.allinea = async () => 0; await __copia(); }"; COPIA = "async () => { await __copia(); }"
    d, A = nuovo(3); A.evaluate(ACCENDI); A.evaluate(FERMA); B = dispositivo(b, BASE, d, ctx=A.context); B.wait_for_function("() => imp().gcal && Stato.prendi('ev2')"); a_mano(B); B.evaluate(FERMA)
    B.evaluate("() => { const v = window.fetch; window.fetch = async (u, o) => { if (String(u).includes('/calendar/v3/') && (o || {}).method === 'PUT') { window.__qui = 1; while (!window.__via) await new Promise(k => setTimeout(k, 10)); } return v(u, o); }; }")
    cambia(B, 'ev2', titolo='Evento 2 spostato'); B.evaluate("() => { __copia().finally(() => { window.__f = 1; }); }")
    B.wait_for_function('() => window.__qui'); crea(A, 'evN', 'Esame'); A.evaluate(COPIA); B.evaluate('() => { window.__via = 1; }'); B.wait_for_function('() => window.__f')
    elimina(A, 'evN'); A.evaluate(COPIA); ok(d.vedi() == ['Evento 0', 'Evento 1', 'Evento 2 spostato'], 'due finestre: un evento copiato da una ed eliminato sparisce da Google', d.vedi())
    B.wait_for_function("() => (Stato.rec.get('evN') || {}).deleted"); n = d.scritti; A.evaluate(COPIA); B.evaluate(COPIA); ok(d.scritti == n, 'due finestre: poi nessuna delle due rimanda niente', d.scritti - n)
    b.close()
print('\nTUTTO OK' if not err else '\n%d FALLITI' % len(err)); sys.exit(1 if err else 0)
