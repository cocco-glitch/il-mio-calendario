# Test v0.16: errori ricorrenti domanda per domanda (dalla sezione «Da rivedere» dei quiz).
import os, http.server, threading, functools, json
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'   # Windows: con HTTP/1.0 la chiusura del socket a volte tronca app.js (ERR_CONNECTION_RESET)
srv, _ = servi(RADICE)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# Stessa struttura del motore dei quiz: .review > details > summary + .inner p.pair (b.w / b.r) + p spiegazione
QUIZ = r'''<!doctype html><html><head></head><body><main id="app"></main><button id="r1">r1</button><button id="r2">r2</button><button id="rr">rr</button>
<script>var app=document.getElementById('app');
var Q={1:['Quanto vale R nei gas perfetti?','0,0821 L·atm/(mol·K)','R è la costante universale dei gas.'],2:['Che cos\'è la pressione parziale?','La pressione del singolo gas','Legge di Dalton.']};
function dom(n,retry){app.innerHTML='<div class="stat"><span>Domanda <b>1</b> di '+n+(retry?' · ripasso errori':'')+'</span></div>'}
function fine(ok,n,bad){var h='<div class="score"><div class="big">'+ok+'<small> / '+n+'</small></div><div class="pct">'+Math.round(ok*100/n)+'% di risposte corrette</div></div>';
 if(bad.length){h+='<div class="review"><h2>Da rivedere ('+bad.length+')</h2>';bad.forEach(function(k){h+='<details><summary>'+Q[k][0]+'</summary><div class="inner"><p class="pair"><b class="w">La tua risposta:</b> boh</p><p class="pair"><b class="r">Risposta corretta:</b> '+Q[k][1]+'</p><p>'+Q[k][2]+'</p><p class="pair">Ripassa: libro</p></div></details>'});h+='</div><div class="review"><h2>Cosa ripassare</h2><p class="pair"><b>2 errori:</b> libro</p></div>'}
 app.innerHTML=h}
function run(n,retry,ok,bad){dom(n,retry);setTimeout(function(){fine(ok,n,bad)},50)}
document.getElementById('r1').onclick=function(){run(10,false,8,[1,2])};
document.getElementById('r2').onclick=function(){run(10,false,9,[1])};
document.getElementById('rr').onclick=function(){run(1,true,1,[])};
</script></body></html>'''

with sync_playwright() as p:
    ctx = p.chromium.launch().new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='it-IT', timezone_id='Europe/Rome')
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.clock.install(time='2026-11-12T16:00:00+01:00')
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (Studio.pkStep().length >= 3)")
    sid = pg.evaluate("Studio.schedeDi(Studio.trovaSotto('C2.1').sub)[3].id")
    pg.evaluate("""(html => { const f = iframeQuiz('iframe', { id: 'q', sandbox: 'allow-scripts' }, Cattura.inietta(html));   /* R6 U-040: come i quiz veri */ f.style.cssText = 'position:fixed;bottom:0;left:0;width:200px;height:120px;z-index:99999'; document.body.appendChild(f); Cattura.osserva(f, '%s', 'Prova'); })(%s)""" % (sid, json.dumps(QUIZ)))
    fq = pg.frame_locator('#q'); fq.locator('#r1').wait_for()
    D = lambda: {d['q'][:12]: (d['volte'], d['giuste'], d['esito']) for d in pg.evaluate("Domande.tutte()")}

    fq.locator('#r1').click(); pg.wait_for_timeout(400)
    d = D()
    ok(d == {'Quanto vale ': (1, 0, 'sbagliata'), "Che cos'è la": (1, 0, 'sbagliata')}, 'primo quiz: 2 domande sbagliate %s' % d)
    r = pg.evaluate("Domande.tutte().find(x => x.q.startsWith('Quanto'))")
    ok(r['giusta'] == '0,0821 L·atm/(mol·K)' and r['spieg'] == 'R è la costante universale dei gas.' and 'C2.1' not in r['titolo'] and 'Chi 2.1' in r['titolo'], 'risposta corretta e spiegazione lette (%s)' % r['titolo'])
    fq.locator('#r2').click(); pg.wait_for_timeout(400)
    d = D()
    ok(d['Quanto vale '] == (2, 0, 'sbagliata') and d["Che cos'è la"] == (1, 1, 'giusta'), 'secondo quiz: Q1 ricorrente, Q2 risolta %s' % d)
    ok(pg.evaluate("Domande.ricorrenti().length") == 1, '1 domanda ricorrente')
    fq.locator('#rr').click(); pg.wait_for_timeout(400)
    d = D()
    ok(d['Quanto vale '] == (2, 1, 'giusta') and d["Che cos'è la"] == (1, 1, 'giusta'), 'rifai gli errori: Q1 ora giusta, Q2 non ricontata %s' % d)
    pg.locator('#avvisi .avviso').last.locator('button.avviso-azione', has_text='Annulla').dispatch_event('click'); pg.wait_for_timeout(200)
    ok(D()['Quanto vale '] == (2, 0, 'sbagliata'), 'annulla: Q1 torna sbagliata')
    # Interfaccia: Studio → Errori
    pg.evaluate("document.getElementById('q').remove(); UI.studioVista = 'errori'; vai('studio')"); pg.wait_for_selector('text=Domande sbagliate')
    t = pg.inner_text('body')
    ok('Ricorrenti 1' in t and 'Quanto vale R' in t and '0,0821' not in t, 'ricorrenti: domanda visibile, risposta nascosta')
    pg.click('text=Prima prova a rispondere, poi mostra la risposta'); pg.wait_for_timeout(100)
    ok('0,0821' in pg.inner_text('body'), 'mostra risposta')
    pg.screenshot(path='test/domande.png', full_page=True)
    pg.click('text=✓ La sapevo'); pg.wait_for_timeout(200)
    ok(pg.evaluate("Domande.ricorrenti().length") == 0 and 'Ricorrenti 0' in pg.inner_text('body'), 'la sapevo → esce dalle ricorrenti')
    # blocco 5 (decisione utente 26/11): con carteAuto 'proponi' (predefinito) i quiz HTML non creano carte da soli
    ok(pg.evaluate("Carte.carteDi('mz-errori').length") == 0, "carteAuto 'proponi': nessuna carta automatica dagli errori dei quiz HTML")
    # il pulsante «Ripassa gli errori come flashcard» le crea (scelta esplicita), in sotto-mazzi collegati
    nc = pg.evaluate("Carte.daErrori(Domande.tutte(), true).length")
    ok(nc >= 1 and pg.evaluate("Carte.mazzi().filter(m => m.padre === 'mz-errori').every(m => !!m.sub || m.id === 'mz-err-sim')"), 'errori diventati flashcard in sotto-mazzi collegati (%d)' % nc)
    ok(pg.evaluate("Carte.carte().filter(c => c.mazzo.startsWith('mz-err')).some(c => c.r.includes('0,0821'))"), 'retro = risposta giusta (+ spiegazione)')
    n2 = pg.evaluate("Carte.daErrori(Domande.tutte(), true).length")
    ok(n2 == 0 and pg.evaluate("Carte.carteDi('mz-errori').length") == nc, 'nessun doppione')
    ok(pg.evaluate("(() => { const i = imp(); Stato.salva({ ...i, carteAuto: 'mai' }); return Carte.daErrori(Domande.tutte()).length === 0 && Carte.daErrori(Domande.tutte(), true).length === 0; })()"), "carteAuto 'mai': niente carte automatiche; il pulsante manuale funziona ancora")
    # carteAuto 'auto': il quiz HTML crea da solo al massimo 5 carte, e «tocca per annullare» le toglie
    pg.evaluate("(() => { for (const c of Carte.carteDi('mz-errori')) Stato.elimina(c.id); const i = imp(); Stato.salva({ ...i, carteAuto: 'auto' }); })()")
    pg.evaluate("""(html => { const f = iframeQuiz('iframe', { id: 'q', sandbox: 'allow-scripts' }, Cattura.inietta(html));   /* R6 U-040: come i quiz veri */ f.style.cssText = 'position:fixed;bottom:0;left:0;width:200px;height:120px;z-index:99999'; document.body.appendChild(f); Cattura.osserva(f, '%s', 'Prova'); })(%s)""" % (sid, json.dumps(QUIZ)))
    fq.locator('#r1').wait_for(); fq.locator('#r1').click()
    pg.wait_for_function("() => (Carte.carteDi('mz-errori').length > 0)", timeout=10000)
    na = pg.evaluate("Carte.carteDi('mz-errori').length")
    ok(1 <= na <= 5 and not pg.locator('.foglio').count(), "carteAuto 'auto': %d carte create, nessun foglio per il quiz HTML" % na)
    ok(pg.locator('#avvisi .avviso', has=pg.locator('button.avviso-azione', has_text='Annulla')).filter(has_text='carte create').count() == 1, "il toast del salvataggio dice delle carte e resta l'unico da annullare")
    pg.locator('#avvisi .avviso button.avviso-azione', has_text='Annulla').last.dispatch_event('click')   # U-067: vero pulsante «Annulla»; pg.wait_for_timeout(200)
    ok(pg.evaluate("Carte.carteDi('mz-errori').length") == 0, "annulla del salvataggio: tolte anche le carte create in automatico")
    pg.evaluate("document.getElementById('q').remove(); vai('studio')")
    # 19/12 Oggi a 3 elementi: il riquadro «Schede da rifare» è uscito da Oggi; le ricorrenti si leggono in Studio › Errori
    pg.evaluate("Domande.segna(Domande.tutte()[0].id, false); Domande.segna(Domande.tutte()[0].id, false); vai('oggi')"); pg.wait_for_timeout(200)
    ok('domanda ricorrente' not in pg.inner_text('main'), 'Oggi: niente riquadro errori')
    pg.evaluate("vaiStudio('errori')"); pg.wait_for_timeout(300)
    nr = pg.evaluate("Domande.ricorrenti().length")
    ok(nr >= 1 and pg.locator('main .segmenti button.attivo', has_text='Ricorrenti %d' % nr).count() == 1, 'Studio › Errori: le ricorrenti (%d) in primo piano' % nr)

print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
