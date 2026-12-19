# Test v0.15: "Studia ora" — composizione della sessione, avvio, avanzamento.
import os, http.server, threading, functools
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

with sync_playwright() as p:
    ctx = p.chromium.launch().new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='it-IT', timezone_id='Europe/Rome')
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.clock.install(time='2026-11-12T15:00:00+01:00')
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (!!Studio.pkPiano() && Studio.pkStep().length >= 3)")
    # C2.1 completato il 02/11 → ripasso oggi; una scheda di C2.1 con 50% → anche "da rifare"
    pg.evaluate("Studio.schedeDi(Studio.trovaSotto('C2.1').sub).filter(x => x.tipo === 'P').forEach((x, i) => Studio.segna(x.id, { fatta: true, data: '2026-11-11', punteggio: i ? 80 : 50 }))")
    # v0.50: si guarda il pulsante dentro la prima card, non la prima riga di innerText (instabile mentre la vista si ridisegna)
    pg.wait_for_function("(() => { const c = document.querySelector('.card'); return !!(c && c.querySelector('.studia-ora')); })()", timeout=5000)
    tit = pg.eval_on_selector_all('.card', 'els => els.slice(0, 2).map(e => (e.querySelector(".studia-ora") || e).textContent.trim().slice(0, 40))')
    # v0.58: la prima card è «Adesso» con [▶ Inizia] (avvio diretto) e «Altra durata» (scelta del tempo)
    ok('Inizia' in tit[0] and 'Adesso' in pg.inner_text('.card.adesso'), 'card Adesso in cima a Oggi: %s' % tit)
    pg.evaluate('caricaStrumentiQuiz()')   # blocco 4: Studia ora sta nel chunk su richiesta
    v = pg.evaluate("StudiaOra.componi(50).map(v => v.tipo + ':' + v.min)")
    ok(v[0].startswith('ripasso') and 'freddo:10' in v and v[-1] == 'richiamo:5', '50 min: ripasso, prova a freddo, …, richiamo finale: %s' % v)
    ok(sum(int(x.split(':')[1]) for x in v) <= 55 and 'pausa:5' in v, 'durata rispettata con una pausa')
    ok(pg.evaluate("StudiaOra.componi(25).filter(v => v.tipo === 'pausa').length") == 0, '25 min: niente pause')
    ok(pg.evaluate("StudiaOra.componi(90).filter(v => v.tipo === 'scheda').length") >= 3, '90 min: più schede dello step')
    pg.click('.card.adesso >> text=Altra durata'); pg.wait_for_selector('.foglio >> text=Quanto tempo hai?')
    pg.click('.foglio >> text=25 min'); pg.wait_for_timeout(100)
    pg.screenshot(path='test/studiaora.png')
    pg.click('.foglio button:has-text("Inizia")'); pg.wait_for_selector('.foglio >> text=Sessione in corso')
    t = pg.evaluate("JSON.parse(localStorage.getItem('imc-timer') || 'null')")
    ok(t and t['durata'] == 25, 'timer avviato per 25 minuti')
    ok('0 di' in pg.inner_text('.foglio'), 'sessione: 0 fatte')
    pg.get_by_text('Mostra attività', exact=False).click()
    pg.locator('.foglio .spunta').first.click(); pg.wait_for_timeout(100)
    ok('1 di' in pg.inner_text('.foglio'), 'spunto la prima voce')
    pg.locator('.foglio .voce-corpo', has_text='Prova a freddo').first.click(); pg.wait_for_timeout(200)
    ok(pg.locator('text=Inizia la prova').count() == 1, 'la voce apre la prova a freddo')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(100)
    pg.evaluate("document.querySelectorAll('.foglio-sfondo').forEach(e => e.remove()); vai('oggi')"); pg.wait_for_timeout(200)
    ok('Sessione in corso · 1/' in pg.inner_text('body'), 'Oggi: sessione in corso ripresa')
    pg.evaluate("StudiaOra.chiudi(); disegna()"); pg.wait_for_timeout(100)
    ok('Inizia' in pg.inner_text('.card.adesso'), 'sessione chiusa')
    pg.click('.card.adesso button:has-text("Inizia")'); pg.wait_for_selector('.foglio >> text=Sessione in corso', timeout=3000)
    ok(pg.evaluate("!!StudiaOra.leggi()"), 'Inizia: sessione avviata in 1 tocco')

    pg.evaluate("async () => { await StudiaOra.chiudi(); document.querySelectorAll('.foglio-sfondo').forEach(e => e.remove()); disegna(); }")
    globali = pg.evaluate('StudiaOra.prefGlobali()')
    pg.get_by_role('button', name='Altra durata', exact=True).click()
    foglio = pg.get_by_role('dialog', name='Studia ora', exact=True)   # R2: nome dall'h2, il ▶ è un'icona nascosta ai lettori di schermo
    foglio.locator('.studia-restringi > summary').click()   # U-200: ambito e metodi sono piegati in «Restringi»
    foglio.get_by_role('button', name='Scegli metodi', exact=True).click()
    for nome in ('Quiz','Flashcard','Appunti'):
        bottone = foglio.get_by_role('button', name=nome, exact=True)
        if (bottone.get_attribute('aria-pressed') == 'true') != (nome == 'Quiz'):
            bottone.click()
    foglio.get_by_role('spinbutton', name='Durata in minuti').fill('27')
    foglio.get_by_role('spinbutton', name='Durata in minuti').press('Tab')
    for w in (360,768,1280):
        pg.set_viewport_size({'width':w,'height':800})
        ok(foglio.get_by_role('spinbutton').input_value()=='27' and pg.evaluate('document.documentElement.scrollWidth<=innerWidth'),
           'scelta manuale e durata personalizzata utilizzabili a %d px' % w)
    foglio.get_by_role('button', name='Inizia', exact=True).click()
    pg.get_by_role('dialog', name='Sessione in corso', exact=True).wait_for()
    pg.evaluate('() => Stato.scritto()'); pg.reload(); pg.wait_for_selector('.tabbar')
    pg.evaluate('caricaMotoreStudio()')
    s = pg.evaluate('StudiaOra.leggi()')
    ok(s and s['minuti']==27 and s['pref']=={'quiz':True,'carte':False,'appunti':False,'solo':True}
       and s['voci'] and all(v['metodo'] in ('quiz','errori','diagnostico') for v in s['voci']),
       'fase 1: la scelta solo quiz sopravvive al reload e contiene soltanto attività quiz')
    ok(pg.evaluate('StudiaOra.prefGlobali()')==globali,'fase 6: la scelta per una sessione conserva le preferenze globali')
    pg.evaluate('StudiaOraUI.preferenze()')
    impostazioni = pg.get_by_role('dialog', name='Metodi di studio', exact=True)
    impostazioni.get_by_label('Metodo preferito a parità di priorità').select_option('carte')
    impostazioni.get_by_role('button', name='Salva', exact=True).click()
    pg.evaluate('() => Stato.scritto()'); pg.reload(); pg.wait_for_selector('.tabbar')
    pg.evaluate('async () => { await caricaMotoreStudio(); StudiaOraUI.preferenze(); }')
    ok(impostazioni.get_by_label('Metodo preferito a parità di priorità').input_value()=='carte',
       'fase 6: lo spareggio configurato resta nelle impostazioni alla riapertura')

    pg.keyboard.press('Escape')
    campione = pg.evaluate("""async () => {
      await StudiaOra.chiudi(); await caricaControlliSessione();
      const oggiK = ymd(oggi()), ids = [], domande = new Map(), originale = Banca.scheda;
      for (const k of ['C2.1', 'F2.1']) {
        const s = Studio.schedeDi(Studio.trovaSotto(k).sub).find(x => x.tipo === 'P');
        const d = {id:'ambito-domanda-' + k,sk:s.id,t:'mcq',q:'Domanda ' + k,o:['A','B']};
        domande.set(s.id,{domande:[d],immagini:{}});
        const mazzo = 'ambito-mazzo-' + k;
        Stato.salva({id:mazzo,type:'mazzo',sub:k,micro:trovaScheda(s.id).micro,nome:k,updatedAt:0},true);
        Stato.salva({id:'ambito-carta-' + k,type:'carta',mazzo,tipo:'base',f:'Fronte '+k,r:'Retro',concetto:'Bersaglio',updatedAt:0},true);
        const q = 'sq-' + d.id;
        ids.push(q);
        Stato.salva({id:q,type:'statq',sk:s.id,n:1,ok:0,ultima:oggiK,esito:false,neuro:{due:oggiK},updatedAt:0},true);
      }
      Banca.scheda=(pk,m,micro,s,...resto)=>domande.has(s.id)?Promise.resolve(domande.get(s.id)):originale(pk,m,micro,s,...resto);
      await Stato.scritto(); return ids;
    }""")
    ambito = pg.evaluate("""async () => {
      const candidati = StudiaOra.istantanea(oggi());
      const scegli = a => SessioneStudioUI.filtraAmbito(candidati, a, ymd(oggi()));
      const step = scegli({materia:'C',step:'C2.1'}), concetto = scegli({materia:'C',step:'C2.1',concetto:'Bersaglio'});
      const quiz = step.find(c => c.voce.tipo==='quiz').voce.ids;
      const r = await QuizRifare.domande(QuizRifare.MAX,new Set(quiz));
      return {quiz, effettive:r.domande.map(d=>'sq-'+d.id), carte:step.find(c=>c.voce.tipo==='carte').voce.ids,
        concetto:concetto.flatMap(c=>c.voce.ids || [])};
    }""")
    ok(ambito=={'quiz':[campione[0]],'effettive':[campione[0]],'carte':['ambito-carta-C2.1'],'concetto':['ambito-carta-C2.1']},
       'fase 6: il piano e il quiz effettivo filtrano lo step; il concetto usa collegamenti espliciti')
    pg.evaluate('StudiaOraUI.scegli()')
    if not foglio.locator('.studia-restringi').evaluate('d => d.open'): foglio.locator('.studia-restringi > summary').click()   # U-200
    foglio.get_by_label('Materia della sessione').select_option('C')
    foglio.get_by_label('Step della sessione',exact=True).select_option('C2.1')
    micro = pg.evaluate("Stato.prendi('ambito-mazzo-C2.1').micro")
    foglio.get_by_label('Micro-step della sessione').select_option(micro)
    foglio.get_by_label('Concetto della sessione').fill('Bersaglio')
    foglio.get_by_label('Concetto della sessione').press('Tab')
    foglio.get_by_role('button', name='Inizia', exact=True).click()
    pg.get_by_role('dialog', name='Sessione in corso', exact=True).wait_for()
    pg.evaluate('() => Stato.scritto()'); pg.reload(); pg.wait_for_selector('.tabbar')
    pg.evaluate('async () => { await caricaMotoreStudio(); await caricaControlliSessione(); }')
    ok(pg.evaluate("""() => {
      const s=StudiaOra.leggi(), carte=s.voci.find(v=>v.tipo==='carte');
      return s.ambito.step==='C2.1' && s.ambito.micro===Stato.prendi('ambito-mazzo-C2.1').micro && s.ambito.concetto==='Bersaglio' && carte.ids.join()==='ambito-carta-C2.1'
        && StudiaOra.candidati().every(c=>c.voce.ids?.join()==='ambito-carta-C2.1');
    }"""), 'fase 6: riapertura e ricomposizione mantengono l’ambito della sessione')

print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
