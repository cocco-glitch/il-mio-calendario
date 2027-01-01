"""31/12/2026 (chiesto da D, N88): «Completa» nel tardo pomeriggio. quiz_completa gira con l'orologio alle 10; qui le stesse mani alle 17:30 e alle 18:30 di Roma, con un piano
di studio 9-19 e due argomenti da 7 domande su 16. Alle 17:30 uno solo sta ancora in oggi e l'altro passa a domani; alle 18:30 passano tutti e due. Il giorno lo dice, le domande
dichiarate sono quelle che si fanno, «Completa» finisce, e ciò che è rimasto fuori si offre di nuovo. Servizi simulati: IA.chiedi → mockCervello (0 token); rete esterna bloccata."""
import re
from playwright.sync_api import sync_playwright
import quiz_completa as Q
from comune import attesa

ok, err = Q.ok, Q.err
STATI = "async () => Object.fromEntries((await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l => [l.specifica.microstep, [l.stato, l.risultati.length]]))"
# ora, argomenti per giorno, quelli già scelti all'apertura
CASI = (('17:30', {'Oggi': 1, 'Domani': 1}, 1), ('18:30', {'Domani': 2}, 2))

if __name__ == '__main__':
  with sync_playwright() as p:
    b = p.chromium.launch()
    for ora, giorni, scelti in CASI:
        Q.OROLOGIO = Q.orologio(ora); g = Q.pagina(b); r = g.evaluate(Q.CREA, [2, 7, None]); pid, serve = r['id'], r['serve']; ok(g.evaluate("() => new Date().toTimeString().slice(0, 5)")[:4] == ora[:4] and len(serve) == 2 and min(serve.values()) > 7, '%s premessa: ora giusta, due argomenti sotto il necessario' % ora, serve)
        g.evaluate("() => { IA.pianificaBudgetCaratteri = async () => ({ caratteri: 30000 }); IA.budgetComune = async () => null; }"); Q.giornata(g, pid)
        visti = {x[0]: int(x[1]) for x in re.findall(r'(Oggi|Domani)\n(\d+) argoment', g.inner_text('.gg-elenco'))}; ok(visti == giorni, '%s il giorno di ogni argomento è scritto: %s' % (ora, visti), g.inner_text('.gg-elenco')[:300])
        manca = [v - 7 for v in serve.values()][:scelti]; piede = g.inner_text('.gg-riep'); ok('%d domande da aggiungere' % sum(manca) in piede and ('1 argomento ·' if scelti == 1 else '2 argomenti ·') in piede and g.locator('.gg-va .btn').inner_text() == 'Completa', '%s dichiara %d domande, argomenti: %d' % (ora, sum(manca), scelti), piede)
        g.locator('.gg-va .btn').click(); attese = 'Pronti: %d domande' % sum(list(serve.values())[:scelti]); fin = attesa(lambda: g.wait_for_function("t => document.querySelector('[data-avanzamento]')?.classList.contains('fatto') && document.querySelector('[data-avanzamento]').innerText.includes(t)", arg=attese, timeout=30000));   # la frase, non solo «fatto»: per un attimo, prima di partire, vale per le 7 di prima
        s = g.evaluate(STATI); fatti = [u for u, (st, n) in s.items() if n == serve[u] and st == 'completato']
        ok(fin and len(fatti) == scelti and all(n == 7 for u, (st, n) in s.items() if u not in fatti), '%s finisce: completi %d, gli altri non toccati' % (ora, scelti), [fin, s])
        ok(attese == 'Pronti: %d domande' % sum(serve[u] for u in fatti), '%s lo schermo dice «%s»' % (ora, attese), g.inner_text('[data-avanzamento]')[:200]); Q.foto(g, 'sera-' + ora.replace(':', ''))
        Q.giornata(g, pid); piede = g.inner_text('.gg-riep'); resta = 2 - scelti; ok(('1 argomento · %d domande da aggiungere' % (serve[[u for u in s if u not in fatti][0]] - 7) if resta else 'Scegli una giornata') in piede, '%s riaprendo: %s' % (ora, 'offre quello di domani' if resta else 'non resta niente'), piede); ok(not g.evaluate(Q.FUORI), '%s a 360 px niente esce di lato' % ora); g.context.close()
    b.close()
  Q.srv.shutdown(); print('TUTTO OK' if not err else 'ERRORI: %d' % len(err)); raise SystemExit(bool(err))
