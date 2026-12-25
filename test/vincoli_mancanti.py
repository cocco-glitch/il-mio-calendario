"""N50 (25/12/2026): un piano intelligente senza i suoi vincoli (`vincoliAI` assente, null o a metà) non fa cadere le schermate che li leggono.
03-modello.ts completa già i piani che arrivano; qui il difetto si mette DOPO quel controllo, nel record in memoria, per provare la seconda difesa da sola.
Due materie, IT e EN; 360 px. Per ogni forma del guasto:
- A «Ricalcola…» sul piano rovinato: chiede i giorni, poi (se manca) la data dell'esame; «Conferma» salva il piano nuovo coi vincoli, e ciò che era fatto resta fatto;
- B «Ricalcola…» su un piano sano con accanto quello rovinato: si apre, e l'altro resta com'è;
- C la coda dei quiz con il piano rovinato scelto;
- D fatica (de-load), quote delle materie, ora libera e spunte portate da un altro dispositivo: nessun errore.
Servizi simulati: rete chiusa, niente AI né Drive. Uso: python3 test/vincoli_mancanti.py"""
from playwright.sync_api import sync_playwright
from comune import servi, ricalcolo_pronto, conferma_ricalcolo
import comune_ricalcola as cr
srv, base = servi(); err = []
ROMPI = """([pid, modo]) => { const c = [...Stato.rec.values()].find(r => r.type === 'pacchetto' && r.contenuto.id === pid).contenuto; if (modo === 'manca') delete c.vincoliAI; else c.vincoliAI = modo === 'nullo' ? null : modo === 'vuoti' ? {} : { materiaCodice: c.vincoliAI.materiaCodice, dataTarget: c.vincoliAI.dataTarget };
  Stato.salva({ id: 'cat-x' + modo, type: 'categoria', updatedAt: 0, nome: 'x' }, true); const v = c.vincoliAI; return !v || !v.finestreSettimanali; }"""
PROVA = """async f => { try { await (new (Object.getPrototypeOf(async () => 0).constructor)(f))(); return ''; } catch (e) { return String(e && e.message || e); } }"""
with sync_playwright() as p:
    br = p.chromium.launch(); ok, pagina, piani, apri, num, cambia, fascia, foto = cr.strumenti(br, base, err)
    for modo in ('manca', 'nullo', 'vuoti', 'metà'):
        for i, (rotto, sano) in enumerate((('ai-r1', 'ai-r3'), ('ai-r3', 'ai-r1'))):
            if i and modo in ('nullo', 'vuoti'): continue
            ctx, pg = pagina(); pe = []; pg.on('pageerror', lambda e: pe.append(str(e))); T = '%s, %s: ' % (modo, 'Biologia' if rotto == 'ai-r1' else 'Economics')
            pg.evaluate("() => { window.__avv = []; window.addEventListener('unhandledrejection', e => __avv.push('promessa: ' + (e.reason && e.reason.message || e.reason))); const a = avviso; avviso = (t, ...x) => { if (/TypeError|undefined|null/.test(t)) __avv.push(t); return a(t, ...x); }; }")
            piani(pg, [cr.TRE[0], cr.TRE[2]]); ok(pg.evaluate(ROMPI, [rotto, modo]), T + 'il piano in memoria non ha più i suoi vincoli')
            puliti = lambda dove: ok(not pe and not pg.evaluate("() => __avv.splice(0)"), T + dove + ', nessun errore %s' % pe[:2]) or pe.clear()
            # D: chi legge i vincoli senza un foglio
            r = pg.evaluate("""async ([rotto, sano]) => { const out = {}, prova = async (n, f) => { try { await f(); out[n] = ''; } catch (e) { out[n] = String(e && e.message || e); } }, P = id => Studio.pkPiani().find(p => p.id === id);
              await prova('ora libera', () => { const v = P(rotto).giorni.flatMap(g => g.voci).find(v => v.ora && v.min); PianiAI.oraLibera(v.k, ymd(oggi()), rotto); });
              await prova('quote', () => PianiAI.gruppoVivo({ ...P(sano).vincoliAI, quota: 0.5, gruppo: [sano, rotto, 'ai-eliminato'] }, sano));
              const era = Drive.primaFatta; try { Object.defineProperty(Drive, 'primaFatta', { value: true, configurable: true }); } catch { out.drive = 'primaFatta non si simula'; }
              await prova('fatica', () => PianiAI.controllaFatica()());
              const r = [...Stato.rec.values()].find(r => r.type === 'pacchetto' && r.contenuto.id === rotto), k = r.contenuto.giorni.flatMap(g => g.voci).find(v => v.uid && v.livelloCognitivo).k; Studio.segna('step-' + k, { fatta: true });
              const prima = JSON.parse(JSON.stringify(r)); prima.contenuto.giorni.forEach(g => g.voci.forEach(v => { v.k = v.k; }));
              await prova('spunte', () => PianiAI.dopoUnione([r], new Map([[r.id, prima]])));
              return out; }""", [rotto, sano])
            for n, e in r.items(): ok(not e, T + n + (': ' + e if e else ''))
            # C: la coda dei quiz
            pg.evaluate("id => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); conStrumentiQuiz(() => CodaQuizUI.apri({ pianoId: id })); }", rotto); pg.wait_for_function("id => [...document.querySelectorAll('select')].some(s => s.value === id)", arg=rotto); pg.wait_for_function("() => document.querySelectorAll('.foglio input[type=checkbox], dialog input[type=checkbox]').length > 5")
            n = pg.locator('.foglio input[type=checkbox], dialog input[type=checkbox]').count(); ok(n > 5, T + 'la coda mostra gli argomenti del piano (%d)' % n); puliti('coda dei quiz')
            pg.evaluate("() => document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove())")
            # B: piano sano
            prima = pg.evaluate("id => JSON.stringify(Studio.pkPiani().find(p => p.id === id).giorni)", rotto)
            try: apri(pg, sano); aperto = pg.locator('.ric-num strong').count() > 0
            except Exception as e: aperto = False
            ok(aperto, T + 'accanto a lui, «Ricalcola» di un piano sano si apre'); puliti('Ricalcola del piano sano'); pg.evaluate("() => document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove())")
            ok(prima == pg.evaluate("id => JSON.stringify(Studio.pkPiani().find(p => p.id === id).giorni)", rotto), T + 'le voci del piano rovinato sono ancora tutte lì')
            # A: dai pulsanti
            pg.evaluate("() => { vai('oggi'); vaiStudio('piano'); }"); pg.get_by_text('Biologia 1', exact=False).first.wait_for(); puliti('Studio › Piano')
            pg.evaluate("id => AdattaPiano.modifica(Studio.pkPiani().find(p => p.id === id))", rotto)
            f = pg.locator('.foglio').last
            try: f.get_by_text('Scegli almeno un giorno di studio.').wait_for(timeout=8000); aperto = True
            except Exception: aperto = False
            ok(aperto, T + '«Ricalcola» del piano rovinato si apre e chiede i giorni di studio'); puliti('Ricalcola del piano rovinato')
            if aperto:
                fatte = "id => { const p = Studio.pkPiani().find(p => p.id === id), v = p.giorni.flatMap(g => g.voci); return { fatte: v.filter(x => Studio.stepFatto(x.k, p)).map(x => x.uid + '~' + x.livelloCognitivo), giorni: (p.vincoliAI.finestreSettimanali || []).length, data: p.vincoliAI.dataTarget, mat: p.vincoliAI.materiaCodice, chiavi: [...new Set(v.map(x => x.k.split('~')[0]))], voci: v.length, rev: p.rev || 0 }; }"
                era = pg.evaluate(fatte, rotto); f.get_by_label('Tutti i piani attivi').uncheck(); f.locator('summary', has_text='Avanzate').click()
                for n in range(1, 8): f.locator('input[type=checkbox][value="%d"]' % (n % 7)).first.check()
                f.get_by_label('Dalle', exact=True).fill('08:00'); f.get_by_label('Alle', exact=True).fill('21:00'); d = f.locator('input[type=date]').first; d.wait_for(timeout=20000); ricalcolo_pronto(pg)
                if modo != 'metà': d.fill('2027-01-20'); d.dispatch_event('change'); pg.wait_for_selector('.ric-attesa', state='attached')
                ricalcolo_pronto(pg); foto(pg, 'n50-%s-%s' % (modo, rotto)); conferma_ricalcolo(pg); pg.wait_for_function("([id, r]) => (Studio.pkPiani().find(p => p.id === id).rev || 0) > r", arg=[rotto, era['rev']]); poi = pg.evaluate(fatte, rotto)
                ok(poi['giorni'] == 7 and poi['data'] > '2027' and poi['voci'] > 10, T + 'scelti giorni e data, il piano è ricalcolato e salvato coi suoi vincoli'); ok(set(era['fatte']) <= set(poi['fatte']) and era['fatte'], T + 'ciò che era fatto resta fatto (%s, %s)' % (era['fatte'], poi['fatte'])); ok(poi['chiavi'] == era['chiavi'] == [poi['mat']], T + 'le voci nuove restano nella loro materia (%s)' % poi['chiavi']); puliti('dopo «Conferma»')
            ctx.close()
    br.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\nERRORI: %d' % len(err)); raise SystemExit(1 if err else 0)
