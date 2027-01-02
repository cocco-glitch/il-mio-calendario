# Prova di carico (v0.17): ~4.600 record simulati, tempi di disegno con CPU rallentata 4x, dimensione dei dati.
# Uso: node build.mjs && python3 test/prestazioni.py   (codice di uscita 1 se un controllo fallisce)
# v0.57 (BP6): asserzioni sui budget di CONSTRAINTS.md (tempi, primo disegno < 200 ms di Mese ed Errori, peso app.js).
import json, http.server, threading, functools, gzip, os
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, RADICE
from comune_base import base, verdetto, PAGINE
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'   # Windows: con HTTP/1.0 la chiusura del socket a volte tronca app.js (ERR_CONNECTION_RESET)
srv, _ = servi()
srv.RequestHandlerClass.log_message=lambda *a:None
# R15 U-120 (06/12): un solo campione oscillava col carico della macchina (8 giri in serie: «oggi» 52–122 ms; con 3 processi
# di carico 4 giri rossi su 6, fino a 173 ms contro 130). Le soglie NON cambiano; cambia lo stimatore:
#  - PAGINE pagine nuove (dati ricaricati da zero): le misure che esistono una volta sola per pagina (unione, primo disegno
#    di Mese ed Errori) si giudicano sulla mediana dei PAGINE valori;
#  - viste e salvataggio (nelle prime CON_VISTE pagine): un giro di riscaldamento non misurato, poi CAMPIONI misure per
#    tentativo; si giudica la mediana di tutti i campioni (15).
#  Nessuna ripetizione «solo se fallisce»: ripetere solo i rossi e tenere il primo verde abbasserebbe di fatto la soglia
#  (un'app lenta passerebbe con probabilità p + (1−p)·p² > p); la mediana sempre calcolata è più severa con un'app lenta
#  (p³ + 3p²(1−p) < p se p < ½) e più stabile con una veloce.
# 24/12: i primi disegni di Mese ed Errori si confrontano con la base (origin/main) misurata nello stesso giro, PAGINE pagine a testa in ordine alternato a caso
# (comune_base.py). Il limite resta 200 ms e non c'è un secondo giro: il rosso dice se è l'app (oltre 1,25 volte la base) o la macchina (oltre 200 anche la base).
# 25/12: anche «Oggi», in tutte le pagine e non più in 3: 15 campioni di 3 pagine non sono 15 misure indipendenti, e bastavano 2 pagine lente su 3 per un rosso (136 ms con
#  l'app uguale: 0 ms di differenza su 120 giri). Il tetto resta 130 ms; in più vede un'app 1,5 volte più lenta (99% delle volte a macchina ferma), che prima passava.
import random, statistics
CON_VISTE, CAMPIONI = 3, 5
CARICA = """(()=>{const t0=performance.now(), R=[], P=k=>Studio.schedeDi(Studio.trovaSotto(k).sub);
      for (const pk of Studio.pkStep()) for (const m of pk.materie) for (const s of m.sottostep) Studio.schedeDi(s).forEach((x,i)=>R.push({id:'prog-'+x.id,type:'progresso',updatedAt:1,fatta:true,data:'2026-11-'+String(10+i%18).padStart(2,'0'),punteggio:50+(i*7)%50,deboli:[['Sbarramento',3,4],['Trabocchetto',1,3]]}));
      for(let i=0;i<600;i++)R.push({id:'dom-x'+i,type:'domanda',updatedAt:1,schedaId:'C-2.1.1-1',titolo:'t',q:'Domanda '+i+' sul tema numero '+i,giusta:'r',volte:1+i%3,giuste:0,ultima:'2026-12-01',esito:'sbagliata'});
      for(let i=0;i<3000;i++)R.push({id:'ntf-'+i,type:'notifica',updatedAt:1,at:0,h:'x',titolo:'t',deleted:i%2===0});
      for(let i=0;i<60;i++)R.push({id:'sim-'+i,type:'simulazione',updatedAt:1,data:'2026-12-01',ora:'09:00',fileId:'f',nome:'S',pct:60+i%30,minuti:45,limite:50,deboli:[['Completamento',8,16]]});
      for(let i=0;i<40;i++)R.push({id:'g-2026-11-'+String(1+i%28).padStart(2,'0')+'x'+i,type:'giorno',updatedAt:1,data:'2026-11-'+String(1+i%28).padStart(2,'0'),sonno:5+i%4,focus:1+i%5});
      for(let i=0;i<500;i++)R.push({id:'ev'+i,type:'evento',updatedAt:1,titolo:'Evento '+i,inizio:'2026-12-'+String(1+i%28).padStart(2,'0')+'T'+String(8+i%10).padStart(2,'0')+':00',fine:'2026-12-'+String(1+i%28).padStart(2,'0')+'T'+String(9+i%10).padStart(2,'0')+':00',tuttoIlGiorno:false,promemoria:[15]});
      Stato.unisci(R); Ripassi.inizializza(); return [R.length, Math.round(performance.now()-t0)]})()"""
# primo disegno (INP): una sola interazione = un vai(), compresa l'impaginazione, su una vista mai aperta prima
PRIMO = "(()=>{const t=performance.now();%s;document.body.offsetHeight;return Math.round(performance.now()-t)})()"
VISTE = [('oggi',"vai('oggi')"),('agenda',"vai('cal','agenda')"),('mese',"vai('cal','mese')"),('errori',"UI.studioVista='errori';vai('studio')"),('statistiche',"UI.studioVista='statistiche';vai('studio')"),('esami',"UI.studioVista='esami';vai('studio')"),('altro',"vai('altro')")]
BUDGET = {'oggi': 130, 'agenda': 230, 'mese': 350, 'errori': 450, 'statistiche': 350}
mis, errs = {}, []   # mis: nome → valori in ms
DIST_BASE, NOME_BASE = base(); srv_b = servi(DIST_BASE)[0] if DIST_BASE else None
def tentativo(b, n, vecchia=False):
    ctx = b.new_context(bypass_csp=True, viewport={'width':390,'height':844},locale='it-IT',timezone_id='Europe/Rome')
    pg = ctx.new_page(); vecchia or pg.on('pageerror',lambda e:errs.append(str(e)))
    ctx.new_cdp_session(pg).send('Emulation.setCPUThrottlingRate',{'rate':4})
    pg.clock.install(time='2026-12-20T21:00:00+01:00')
    pg.goto(ruolo_url('http://127.0.0.1:%d/index.html'%(srv_b if vecchia else srv).server_address[1], 'owner')); pg.wait_for_function("() => (Studio.pkStep().length>=3)")
    t = pg.evaluate(CARICA); mis.setdefault('unione base' if vecchia else 'unione', []).append(t[1])
    if n == 0 and not vecchia: print('record caricati:', t[0])
    for nome, js in [('mese',"vai('cal','mese')"),('errori',"UI.studioVista='errori';vai('studio')")]:
        mis.setdefault(('base ' if vecchia else 'primo ') + nome, []).append(pg.evaluate(PRIMO % js))
    for nome, js in VISTE:   # riscaldamento: un giro non misurato
        pg.evaluate("(()=>{%s;disegna()})()" % js)
    misura = lambda js: pg.evaluate("(()=>{const r=[];for(let i=0;i<%d;i++){const t=performance.now();%s;disegna();r.push(Math.round(performance.now()-t))}return r})()" % (CAMPIONI, js))
    mis.setdefault('base oggi' if vecchia else 'oggi', []).append(statistics.median(misura(VISTE[0][1])))   # un valore per pagina
    if vecchia or n >= CON_VISTE: ctx.close(); return
    for nome, js in VISTE[1:]:
        mis.setdefault(nome, []).extend(misura(js))
    pg.evaluate("vai('oggi')")
    mis.setdefault('salvataggio', []).extend(pg.evaluate("(()=>{const r=[];for(let i=0;i<%d;i++){const t=performance.now();Stato.salva({id:'task-prova-tempi-'+i,type:'task',updatedAt:0,titolo:'Prova tempi '+i,fatto:false});disegna();r.push(Math.round(performance.now()-t))}return r})()" % CAMPIONI))
    if n == 0:
        print('notifiche calcola %d ms'%pg.evaluate("(()=>{const t=performance.now();Notifiche.calcola();return Math.round(performance.now()-t)})()"))
        print('dimensione dati.json: %d kB'%(pg.evaluate("JSON.stringify(Stato.esporta()).length")//1024)); print('lapidi rimosse:', pg.evaluate('Stato.pulisci()')); print('dopo la pulizia: %d kB'%(pg.evaluate("JSON.stringify(Stato.esporta()).length")//1024)); print('rientrano dalla sync:', pg.evaluate("Stato.unisci([{id:'ntf-0',type:'notifica',updatedAt:1,at:0,h:'x',titolo:'t',deleted:true}])"))
    ctx.close()
with sync_playwright() as p:
    b = p.chromium.launch()
    for n in range(PAGINE):
        for vecchia in random.Random(n).sample([False, True], 2):
            if DIST_BASE or not vecchia: tentativo(b, n, vecchia)
med = lambda k: round(statistics.median(mis[k]))
ok(med('unione') < 500, 'unione + memoria < 500 ms (mediana %d su %s)' % (med('unione'), mis['unione']))
for nome in ('mese', 'errori'):
    k, vecchie = 'primo ' + nome, mis.get('base ' + nome, []); v, m = verdetto(mis[k], vecchie)
    ok(v, 'primo disegno %s < 200 ms e al più 1,25 volte la base: %s (mediana %d su %s; base %s %s su %s)' % (nome, m, med(k), mis[k], NOME_BASE, med('base ' + nome) if vecchie else '-', vecchie))
ok(DIST_BASE or not os.environ.get('CI'), 'in CI la base c’è sempre (%s)' % NOME_BASE)
for nome, js in VISTE:
    print('%-12s %4d ms  campioni=%s' % (nome, med(nome), mis[nome]))
    if nome == 'oggi':
        vecchie = mis.get('base oggi', []); v, m = verdetto(mis[nome], vecchie, BUDGET[nome], 8)
        ok(v, 'oggi < %d ms e non più lenta della base in 8 pagine su 10: %s (mediana %d su %s; base %s %s su %s)' % (BUDGET[nome], m, med(nome), mis[nome], NOME_BASE, med('base oggi') if vecchie else '-', vecchie))
    elif nome in BUDGET: ok(med(nome) < BUDGET[nome], '%s < %d ms (mediana %d)' % (nome, BUDGET[nome], med(nome)))
ok(med('salvataggio') < 80, 'salvataggio su Oggi < 80 ms (mediana %d su %s)' % (med('salvataggio'), mis['salvataggio']))
print('errori:',errs or 'nessuno'); ok(not errs, 'nessun errore di pagina')
kb = len(gzip.compress(open(os.path.join(RADICE, 'app.js'), 'rb').read(), 9)) / 1024
ok(kb <= 304.25, 'app.js gzip <= 304,25 KB (%.2f KB)' % kb)   # 02/01 notte (A, N185, decide B fino a 304,5): 304 → 304,25, 311.384 B: il riposo automatico non tocca più un piano con le ore scelte a mano o a 14 giorni dall'esame. Lo chiama il quiz subito dopo un errore, quindi sta nell'avvio. Prima di alzare: una scrittura sola al posto di due (−2 B); la copia del piano in comune ne costava 12 in più. Prima, 02/01 (C, decide B): 303,5 → 304, 311.229 B: un record rovinato non ferma più la sincronizzazione e due copie uguali non alzano la data. Serve a ogni unione, quindi sta nell'avvio. Prima di alzare: un solo involucro al posto di tre e il ramo delle statistiche dentro fondiRec. Prima, 01/01 (unione N91 + N95 + N93 + N103, decide B): 303,25 → 303,5, 310.658 B: le flashcard di un appunto diviso in due versioni (N91, N103) e la scelta a mano (N93) insieme. Prima di alzare: le esportazioni mai usate di app.js rendono 6 B. Prima, 01/01 (N93, notte, decide B): 303 → 303,25, 310.453 B: la scelta a mano in un record suo e l'avviso quando un altro dispositivo la ignora. Prima di alzare: il doppio conto sta in scegli-argomenti.js, l'avviso riusa lo stile di «Modalità esame»
#   # 31/12 (sì di B): 302,5 → 303, N84.a: una lezione generata su due dispositivi tiene testo e domande della stessa copia (sync_lezione); con «Crea» 309.783 B. Prima, 27/12 (B): 302 → 302,5, R55: la copia di un PDF resta anche se l'originale su Drive è vuoto, eliminato o non scaricabile; prima si perdeva (pdf_originale.py). E R62, l'avviso «Non chiudere l'app». 309589 B. Prima, 27/12 (B): 301,75 → 302, R73: l'account cambiato in un'altra finestra; dati cancellati che tornavano, o cose di DUE nel Drive di UNO (account_altrove.py). Prima, 27/12 (B): 301,25 → 301,75, l'interruttore del layout nuovo e la via d'uscita se si rompe all'avvio (rami_rotto.py). Prima, 27/12: 301 → 301,25 (B, notte con libero arbitrio sui tetti): perdita di dati nel cambio di account, 308.284 B; prima si è tolto (tre attese uguali in una, un conto scritto due volte). 28/12: 300 → 301 (permesso notturno dell'utente, via B; si rivede dopo l'11/01): cure che proteggono i dati, e «Oggi» che nomina le prove. 307.828 B misurati; barra visibile su rete lenta 2.662 → 2.675 ms (20 avvii alternati). 09/12: 306 → 305 (filtro dei quiz in quiz-cervello.js); 305 → 300, l'editor a penna in mano-editor.js (intervento G)
# Audit 17/12 n. 18 (19/12): avvio a freddo su rete lenta, come lo vede il telefono la prima volta (niente cache né service worker).
#  Rete 1,6 Mbps / 150 ms e CPU 4x come nell'audit; file serviti in gzip come da GitHub Pages (il server di prova non comprime:
#  app.js in chiaro sono ~780 KB e la misura non direbbe niente). Primo contenuto = 'first-contentful-paint'.
#  Prima dello scheletro statico in index.html: 2.492 ms (mediana di 5), app pronta 2.656 ms. Dopo: 316 ms, app pronta 2.683 ms.
#  Soglia 1.000 ms (obiettivo dell'audit, «circa 1 s»): margine per macchine CI più lente.
_DIST = RADICE
_GZ = {}
class _Gzip(http.server.SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def do_GET(self):
        f = os.path.join(_DIST, self.path.split('?')[0].lstrip('/') or 'index.html')
        if not os.path.isfile(f) or not f.endswith(('.js', '.css', '.html', '.json', '.webmanifest', '.svg')): return super().do_GET()
        if f not in _GZ: _GZ[f] = gzip.compress(open(f, 'rb').read(), 6)
        self.send_response(200); self.send_header('Content-Type', self.guess_type(f)); self.send_header('Content-Encoding', 'gzip')
        self.send_header('Content-Length', str(len(_GZ[f]))); self.end_headers(); self.wfile.write(_GZ[f])
_srvz = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(_Gzip, directory=_DIST))
threading.Thread(target=_srvz.serve_forever, daemon=True).start()
fcp, pronta, resti = [], [], []
with sync_playwright() as p:
    b = p.chromium.launch()
    for _ in range(3):
        ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT')
        pg = ctx.new_page(); cdp = ctx.new_cdp_session(pg); pg.on('pageerror', lambda e: errs.append(str(e)))
        cdp.send('Network.enable'); cdp.send('Network.setCacheDisabled', {'cacheDisabled': True})
        cdp.send('Network.emulateNetworkConditions', {'offline': False, 'latency': 150, 'downloadThroughput': 200000, 'uploadThroughput': 93750})
        cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
        pg.goto('http://127.0.0.1:%d/index.html' % _srvz.server_address[1], wait_until='commit'); pg.wait_for_selector('.tabbar', timeout=60000)
        r = pg.evaluate("(()=>{const e=performance.getEntriesByName('first-contentful-paint')[0];return [e?Math.round(e.startTime):99999,Math.round(performance.now()),document.querySelectorAll('.sk').length]})()")
        fcp.append(r[0]); pronta.append(r[1]); resti.append(r[2]); ctx.close()
    b.close()
_srvz.shutdown()
ok(statistics.median(fcp) < 1000, 'avvio a freddo, rete lenta: primo contenuto < 1000 ms (mediana %d su %s; app pronta %s)' % (statistics.median(fcp), fcp, pronta))
ok(not any(resti), 'lo scheletro statico sparisce al primo disegno dell\'app (%s)' % resti)
ok(not errs, 'nessun errore di pagina all\'avvio a freddo (%s)' % (errs or 'nessuno'))
# Divisione del chunk (motore unificato): tetti vincolanti dei due chunk su richiesta
# 14/12 fusione F1: artefatto.js 8 KB = download dal visore (F1) + Nuvola privata e Drive col connettore (F3, docs/scouting/2026-12-14-fusione-artefatti.md)
# 15/12 allineamento 4 di B1 (ok dell'utente): lettore.js 4→5 KB = modalità testo del lettore quando il PDF non arriva (testo salvato su Drive)
# 16/12 PDF installabile in Claude: pdf-pezzi.js ≤ 3 KB (blocchi di byte grezzi nella PWA, PDF aperto a intervalli nell'artefatto)
# 18/12 (157, utente «approvo e procedi»): indice-segnalibri.js chunk nuovo, tetto 2 KB (749 B): indice di riserva dai segnalibri del PDF;
#   biblioteca.js 3.836 → 3.909/4.096 B, nessun tetto alzato.
# 18/12 (157, utente «Approvo 5 KB»): piano-programma.js 3 → 5 KB per il cercatore delle voci del programma nel testo delle pagine.
# 20/12 S1 sync piani, ok utente: artefatto.js 8 → 9 KB (documenti dei record grandi nella Nuvola); tolti contatore/messaggio scarti, doppio formato, commento: −81 B.
# 20/12 ponte (v)(vi), ok utente: fonti-drive.js 7 → 9 KB (indice imc-ponte-2, doppio formato in lettura, diagnosi); tolti 45 B oggi.
# 20/12 V1 (utente: eSpeak tolto): voci-locali.js 3.069 → 2.107 B; tetto 3 KB invariato (2 KB non basta: 2.107 > 2.048). public/voci (2,1 MB) fuori da dist/.
# 21/12 L-C (utente via B, «approva tutto»): biblioteca-viste.js nuovo chunk, tetto 3 KB: elenco «Lezioni» + Cestino uscito da biblioteca-pagina.js
#   (sottrazione: nessun tetto alzato).
# 22/12 (B, sì dell'utente): quiz-collega.js nuovo chunk, tetto 2,5 KB: domande di «Collegamento» in Crea › Quiz; quiz-cervello.js 29.740 → 30.400 B, tetto invariato.
# 22/12 (utente via B, «si a entrambe»): studio-nuovo.js nuovo chunk, tetto 10 KB: «Studio unico», caricato solo quando si apre
# 22/12 notte (B; all'utente lo chiede B col merge): testo-wind.js nuovo chunk, tetto 4 KB: prompt della spiegazione (uscito da lezione.js) e controlli a 0 token
#   dopo la risposta. conCarattere esce da app.js. Nessun tetto alzato.
# 22/12, ok utente: testo-wind.js 4 → 5 KB: gli esempi già raccontati nelle schermate prima. Tolto prima: istruzioni accorciate, pagine condivise in lezione.js.
# 23/12 notte (B, da confermare con l'utente): domande-ai.js (4 KB) e quiz-scrivi.js (7 KB) nuovi chunk, codice uscito da app.js
# 23/12 (M1, voce chiesta dall'utente; tetto: ok utente 23/12): correggi.js nuovo chunk, tetto 9 KB (5,2 → 8,9 con i controlli chiesti dalla revisione di D: frase intera, numeri con unità, giudice cieco, annullo): «C'è un errore?» nella lezione; ospita il prompt della rispiegazione uscito da lezione.js. Nessun tetto alzato
# 23/12 (M3, voce chiesta dall'utente): quiz-problemi.js nuovo chunk, tetto 12 KB (23/12 l'app rilegge la propria soluzione, ok utente; prima 11,5, ok utente 23/12; 7,1 → 11,1 con i rilievi di D: angoli in radianti, testo e dati confrontati con l'unità, secondo conto cieco, risposte scritte a parole, 100 delle percentuali, «a/2b» che si legge in due modi; provato prima a togliere: le sostituzioni del 100 riunite, −24 B): problemi con calcolo (conto, unità, scarto, motivo dell'errore, passaggi, prompt). Nessun tetto alzato
# 23/12 ripresi.js, ok utente: nuovo chunk, 3 KB, caricato all'ultima schermata della lezione; lezione.js resta a 13 KB
# 23/12: le domande della lezione da lezione.js (13 → 12,5 KB) a testo-wind.js (5 → 6,5 KB), che la lezione carica già all'apertura; serve spazio per «Chiedi a Wind»
# 31/12 (N83, sì di B, solo correzioni): chiedi-lezione.js 12,85 -> 13 KB (13.302 B): mai una riga «Calcolato dall'app» falsa e il segno sbagliato respinto. Prima si è portato `negativi` in 07-numeri.ts (studio-verifica.js, dentro il suo tetto) e tolte le ripetizioni: non bastava.
# 31/12 (N83, sì di B, ultimo aumento: da qui una cosa nuova entra se ne esce un'altra): chiedi-lezione.js 12,75 -> 12,85 KB (13.091 B): il secondo giro porta 6 pagine e il resto di 2 tagliate (39 frasi ritrovate in più e 0 perse su 1.686). Prima si è tolto un filtro e due calcoli ripetuti: non bastava.
# 31/12 (N83, sì di B): chiedi-lezione.js 12,35 -> 12,75 KB (12.980 B): la riga «Calcolato dall'app» sotto un risultato che nel libro non c'è. Prima si è tolto circa 100 B; dei pezzi rimasti il più grosso vale 32 B, e quasi tutti evitano una riga falsa.
# 31/12 (N83, seconda prova di D; sì di B): chiedi-lezione.js 12 -> 12,35 KB (12.606 B): la pagina citata sta solo accanto a ciò che dice, con la frase vera del libro. Prima si è tolto: prove lette due volte, varianti inglesi, due filtri in uno (-40 B).
# 31/12 (N83): chiedi-lezione.js 10 -> 12 KB (misurato 11,67): ricerca in tutto il libro col tratto, concetti già spiegati, secondo giro, riquadro «Non viene dal tuo libro».
# Tolti prima: la soglia sulle pagine deboli (perdeva la risposta 4 volte su 8), un ramo e una terza chiamata; il ritaglio è quello di Abbina
# 23/12 (voce dell'utente «Chiedi a Wind»; tetto 6 KB, ok utente 23/12): chiedi-lezione.js nuovo chunk, caricato con la lezione
# 23/12 (B, sì dell'utente): quiz-creato.js nuovo chunk, tetto 4 KB: la scheda del quiz creato, prima in app.js (CreaQuiz.apri).
# 23/12 (voce dell'utente «Wind personalizzabile»; tetto 7 KB, ok utente 23/12): wind-aspetto.js nuovo chunk, 7 KB: disegni 4,6 KB, scelta e aggancio dopo
# 23/12: (ok utente, via B) cartelle.js nuovo (3 KB): dove sta ogni materiale della Biblioteca. cartelle-viste.js e trascina.js (3 KB l'uno, ok utente 23/12): schermata e gesto
# 24/12 (N36, voce chiesta dall'utente; tetto 4 KB, ok utente 24/12): prepara-tutti.js nuovo chunk. Nessun tetto alzato
# 24/12 (N36, voce dell'utente; tetto: ok utente 24/12): drive-pwa.js 2 → 3,5 KB (1.649 → 3.198 B): il selettore di Drive con «Cartelle», «Seleziona tutti», «Mostra altri» ed errori con «Riprova». app.js non cambia
# 24/12 (N53, sì dell'utente a 3 KB): legami.js nuovo chunk: a quali argomenti dei piani serve una fonte. Nessun tetto alzato: il confronto (07-abbina) e la citazione
#   (07-citafonte) in motore-studio.js, l'elenco e il riepilogo in biblioteca-viste.js, i brani per «Chiedi a Wind» (07-brani) in testo-wind.js, dentro i tetti di prima. app.js: solo la forma del record
# 23/12 (ok utente): figura-voce.js nuovo (2 KB): la figura che si apre da sé mentre Wind ne parla, solo con la voce accesa
# 25/12 (perdite di audio, 3.3.i; permesso dell'utente via B): proteggi.js 2,25 → 2,5 KB: misura della copia su Drive prima di chiamarla salvata, lezione aperta in un'altra finestra, audio solo in memoria. Prima di alzare: due funzioni
#   esposte e mai usate tolte, il controllo dei lucchetti condiviso con lezioni-audio.js (`audioPreso`), la pulizia delle pillole lasciata alla ricarica del cambio di account
# 25/12 (difetto ALTO, 6g.1.ab; via B, da confermare con l'utente): proteggi.js 2 → 2,25 KB: «Esci e cancella» rispedisce finché tutto è su Drive e ricontrolla all'ultimo istante. Prima di alzare: tolti il messaggio dei registri e i controlli doppi
# 25/12 (casi 3 e 7; chunk a 3 KB confermato da B a nome dell'utente, testi e schermate approvati dall’utente il 25/12): libro-piano.js nuovo chunk: libro e pagine di un piano già creato. Nessun tetto alzato
# 25/12: editor-scheda.js 2 → 4,25 KB: ci entrano i fogli «Corso» e «Argomento», che escono da app.js (−2,4 KB all'avvio); insieme pesano quanto prima. Tetto di app.js invariato
# 25/12 (3.3.i, quinto commit; permesso generale dell'utente del 24/12, via B): audio-drive.js nuovo chunk, tetto 2 KB (941 B): id riservato prima di caricare, impronta SHA-256, l'audio si toglie da qui solo a copia confermata.
# Tolto prima: il caricamento esce da proteggi.js, che torna da 2,5 a 2,25 KB; si scarica solo quando c'è una registrazione da copiare.
# 27/12 (permesso notturno dell'utente, via B): backup.js 3 → 3,25 KB (3.144 B): si sommano la copia prima di «Ripristina tutto» e l'elenco di ciò che è solo qui in «Cancella i dati da qui». Prima di alzare: accorciato l'elenco (−7 B); il resto sono i testi approvati
# 28/12 (permesso notturno dell'utente, via B): piano-adatta.js 5 → 5,1 KB: le simulazioni svolte restano nel piano. Accorciato fino a 5.120 B esatti: la firma della build sposta il peso di 1-3 B, servono pochi byte di margine
# 28/12 (permesso notturno dell'utente, via B): ricalcola.js 8 → 8,1 KB (8.227 B): le frasi «Hai già fatto tutto» e «non ha una data». Prima di alzare: due controlli spostati in piano-crea.js
# 28/12 (permesso notturno dell'utente, via B): piano-crea.js 12,75 → 13 KB (13.225 B): la simulazione che un taglio toglie si dice prima di «Conferma», e quel taglio non si consiglia. Prima di alzare: una frase sola per tutti i piani, i conti in un posto solo
# 26/12: simula-piano.js nuovo chunk, tetto 2,5 KB (2.0 KB): la simulazione di un piano AI con le sue domande; motore-studio.js resta a 31, la revisione degli errori è uscita da lì
# 28/12 (deciso da B): lezione.js 12,5 → 12,75 KB: 12.800 B esatti con la risposta libera salvata mentre si scrive; la firma della build sposta il peso di 1-3 B
# 26/12 N59 (layout nuovo, sì dell'utente via B): home-nuova.js nuovo pezzo, tetto 6 KB (5,3; B aveva dato 9), e rami.js, tetto 4,5 KB (4,1): la parte comune a tutte le aree, stili compresi. Si eseguono solo a interruttore acceso; nessun tetto alzato
# 26/12 N59.10 (ok di B, solo sul ramo del layout nuovo): rami-voci.js nuovo pezzo, tetto 2,5 KB (2.440 B): il livello di un argomento coi materiali, uscito da home-nuova.js (6.919 → 5.093 B,
#   tetto fermo a 6) perché serve identico a Studio. rami.js 6,5 → 7 KB (7.135 B): freccia e nome del livello, colore della materia, misure della bozza scelta dall'utente. Prima di alzare: righe e
#   tessere ripetute scritte una volta sola (compresse non pesavano). Si caricano solo a interruttore acceso: l'avvio di chi non lo usa non cambia
# 26/12 N59.4 (ok di B, solo sul ramo del layout nuovo): rami-voci.js 2,5 → 12,5 KB (12.384 B): ora contiene anche la vista di un giorno (striscia, cerchi, mappa, strumenti sul posto), la stessa per Studio
#   e per Home › Oggi: in due copie peserebbe il doppio. studio-rami.js nuovo pezzo, 5,5 KB (5.115 B). Tolti prima: le parti della giornata e «Adesso» da home-nuova.js (4.476 → 3.037 B), i vecchi livelli
#   dei giorni da studio-rami.js (6.066 → 5.115 B). A interruttore spento la pagina non li chiede (studio_rami S10); il service worker li scarica in sottofondo, come tutti i pezzi
# 26/12 N59.4 (ok di B, solo sul ramo del layout nuovo): rami-voci.js 12,5 → 13,5 KB: «Adesso» segue l'ordine del piano (utente), si aggiorna all'ora giusta, «Inizia» avvia quell'attività, la riga dei ripassi,
#   i tasti dei progressi. Tolti prima: la riga «Da ripassare» di Oggi, «Comincia da qui» sulla mappa, il conto degli step in home-nuova.js
# 26/12 N59 Calendario (ok di B, solo sul ramo del layout nuovo): rami-voci.js 13,5 → 14 KB (14.306 B): impegni del giorno, cerchio e conto unico dello studio servono identici a Home, Studio e Calendario;
#   home-nuova.js cala 2.978 → 2.819 B, coi promemoria scaduti. calendario-rami.js nuovo pezzo, 6 KB (6.132 B; la prima stima, 5,5, non contava «Altro del piano» e il testo molto grande): Mese, Settimana, Da fare; «Vedi a ore» è la griglia di sempre.
#   rami.js 7 → 7,25 KB (7.401 B): area Calendario, schermata a ore con la freccia, menu della barra senza Giorno e Agenda. Provato prima: una funzione sola per caricare le aree, 0 B in meno
# 26/12 N59 Biblioteca (ok di B, solo sul ramo del layout nuovo): biblioteca-rami.js nuovo pezzo, 7,25 KB (7.343 B): cartelle, lista, libro aperto sul posto, selezione. Dai 7 previsti: aprire un libro fra 300 cambia solo due righe
#   (145 → 63 ms, processore 4x più lento). Tolti prima 220 B: un foglio di scelte (ora apriMenuLungo), due viste doppie, una ricerca riscritta. biblioteca-pagina.js 9.311 → 9.465 B, tetto fermo a 9,25 KB: passa le sue azioni, non le copia
# 26/12 N59 «Inizia» e riga compatta (ok di B, solo sul ramo del layout nuovo): rami-voci.js 14 → 14,5 KB (14.701 B): il timer parte solo dopo che qualcosa si è aperto, senza materiale si va in Studio con
#   l'attività aperta, tre tocchi valgono uno; uguale da Home, Studio e Wind. biblioteca-rami.js 7,25 → 7,5 KB (7.599 B): «Prepara tutti» in una riga, «Cerca in tutta l'app» in fondo ai risultati.
#   Provato prima: conti scritti a mano → plurale() in prepara-tutti.js, che resta a 4 KB; una condizione doppia sulla prova a freddo tolta dall'avvio, sta solo dove si sceglie il primo passo
# 26/12 N59 Wind (ok di B, solo sul ramo del layout nuovo): wind-rami.js nuovo pezzo, 6 KB: le ultime 30 chat, solo su questo dispositivo, e le schermate di Wind. A interruttore spento non si scarica all'avvio
# 26/12 N59 Impostazioni (ok di B, solo sul ramo del layout nuovo): impostazioni-rami.js nuovo pezzo, 9 KB (la prima stima era 6, poi 8,5: la pagina «Barra e vista iniziale» coi nomi della barra nuova): sposta le righe vive delle pagine di oggi, non le riscrive; 21 pagine interne, testo
#   molto grande e due colonne su iPad. Provato prima: tre ricerche doppie e il riquadro bianco unite. rami.js cala 7.401 → 7.295 B. Si scarica solo aprendo le Impostazioni col layout nuovo
# 26/12 N59 (ok di B, solo sul ramo del layout nuovo): wind-rami.js 6 → 6,5 KB (6.357 B): se le chat cedono il posto a memoria piena la lista lo dice (frase scelta dall'utente) e la chat aperta si risalva intera.
#   app.js aveva 6 B liberi: il segno sta tutto in questo pezzo
# 27/12 N59 avvisi (assetto overnight, sì di B alla cura; solo sul ramo del layout nuovo): studio-rami.js 5,5 → 6,25 KB (6.170 B): gli avvisi del piano in Studio e in «Il piano», che erano finiti in fondo a «Gestisci».
#   Provato prima: i testi e i pulsanti non sono riscritti, si prendono da PianiAI e righelloPiano. biblioteca-rami.js 7,5 → 7,75 KB (7.702 B, 22 oltre): «su un altro dispositivo» nell'elenco; provate tre scritture più corte, la migliore 7.691.
# 27/12 N59.20 (utente: «levando il rettangolo»): rami.js 7,25 → 7,3 KB (7.466 B): avvisi, suggerimenti e timer senza fondo nero, bordo d'avvertenza su quelli di perdita dati. Tolti prima: il fondo dei titoli e la barra con due altezze
# 27/12 N59 parole (sì di B): testi-rami.js nuovo pezzo, 2,5 KB: strade «Altro › …», nome dell'intensità, 13 suggerimenti. 0 B in app.js; si scarica dopo il primo disegno, solo col layout nuovo.
# 27/12 N59 fine del quiz (sì dell'utente; solo sul ramo del layout nuovo): finequiz-rami.js nuovo pezzo, 5,5 KB (5.411 B): sposta i pulsanti di oggi in quattro rami. 0 B in app.js, 76 B in quiz-pilota.js;
#   si scarica alla prima domanda di un quiz, solo col layout nuovo. Provato prima: i comandi non sono riscritti, blocchi e filo vengono da rami.js.
# 26/12 (R43, ok di B): ricalcola.js 8,1 → 8,3 KB (8.423 B): i giorni senza lezioni nuove si contano da oggi e le prove non si perdono. Prima di alzare: la frase delle ore spostata in piano-crea.js, tolta quella sui «7 giorni di ripasso finale»
# 26/12 (R43, ok di B): piano-crea.js 13 → 13,6 KB (13.867 B): quattro frasi approvate dall'utente (lezioni nuove più avanti, quiz fuori, lezioni a metà, motivo vero delle ore)
# 26/12 (R45, ok di B): ricalcola.js 8,3 → 8,4 KB: con più piani le prove hanno il loro posto prima delle lezioni degli altri. Prima di alzare: tolti il limite di 60 minuti della vigilia e la condizione su `nuovi`, ma si perdevano prove e lezioni; rimessi
# 26/12 (R45, ok di B): piano-crea.js 13,6 → 13,8 KB (14.061 B): la frase del quiz cumulativo senza posto, approvata dall'utente. Prima di alzare: un elenco «A, B e C» solo per due frasi
# 26/12 (R46, ok di B): ricalcola.js 8,4 → 8,5 KB: un «Conferma» alla volta e «Sto calcolando…». Prima di alzare: «Conferma» sbiadito solo in CSS, l'attesa accesa e spenta da una funzione sola
# 26/12 (R50, B aveva detto sì a 13,9; ne servono 14,2, dichiarato): piano-crea.js: tre frasi approvate dall'utente (prova di oggi senza posto, simulazione accorciata, «in quei giorni»). Prima di alzare: tolto il controllo sul giorno di studio di oggi, una tabella sola per simulazione e quiz
# 26/12 (R49, ok di B): backup.js 3,25 → 3,3 KB (+35 B): «Cancella i dati da qui» dice che non ha potuto controllare le copie anche se il pezzo che controlla non arriva. La frase è quella approvata dall'utente: non si accorcia
# 26/12 (R49, via B): fonti-indice.js 8 -> 9,1 KB (9.220 B): anche i PDF presi da Drive si controllano per contenuto e la domanda li nomina; le foto si confrontano con l'impronta, e quella rotta su Drive si ricopia come file nuovo. Tolto prima: il confronto dei byte sta in audio-drive.js, insieme a quello delle registrazioni. Si carica solo su richiesta: l'avvio non cambia.
# 27/12 (R46, soglie di D; ok di B): ricalcola.js 8,5 → 8,6 KB: conto caduto = niente da salvare, e l'elenco dei fuori si riapre per gli argomenti mai visti. Prima di alzare: tolti il confronto sul numero e una pausa scritta due volte.
# 27/12 (R71, ok di B): proteggi.js 2,5 → 2,5665 KB (2.620 B, più 8 per la firma della build): «Esci e cancella» e «Cancella i dati» si fermano se un'altra finestra ha una lezione solo in memoria. Prima di alzare: frase accorciata (−29 B)
# 27/12 (R72, ok di B): lezioni-audio.js 8,75 → 8,855 KB (9.059 B, più 8 per la firma): «Annulla» e ✕ non buttano più un audio solo in memoria. Prima di alzare: «Scarica» e ✕ scritti una volta sola per le due pillole, il pulsante della domanda è quello che c'era
# 27/12 N59.21 (rosso di D; sì di B alla cura nei soli pezzi del layout): rami-voci.js 14,5 → 14,75 KB (14.979 B): un record rovinato non fa più cadere Home, Studio e Calendario. Provato prima a togliere: titolo e
#   isolamento in una funzione sola ciascuno (−22 B); la cura in FORMA_REC ci stava nel tetto ma tocca app.js e il layout di prima: rimandata a dopo l'11/01
# 31/12 N75.1 (ok di B): crea-rami.js nuovo pezzo, tetto 6,25 KB: «Crea» del layout nuovo. giornata.js 3 → 3,25 KB: i tasti in alto e la stima usata da tutti e due i fogli. quiz-piano.js 6,5 → 7 KB: da lì passano gli ingressi del layout nuovo; provato prima a togliere: le righe «Pronti» sono una funzione sola
# 31/12 N78 (B alza dopo la misura): rami-voci.js 14,75 → 14,8 KB (15.138 B): la riga del giorno conta anche i quiz con meno domande del necessario; il conto sta in giornata.js, qui solo la richiesta
# 31/12 N78: strumenti-quiz.js 104 → 104,55 KB (106.999 B): «Completa» (stesso lavoro, solo le mancanti), «Ferma», stima dai lavori veri, due dispositivi. Tolti prima il tetto globale e la sua ridistribuzione
# 31/12 N84 (sì di B fino a 105): strumenti-quiz.js 104,55 → 105 KB: l'id di una domanda viene dal contenuto e quello di un lavoro anche dal dispositivo; prima due dispositivi si coprivano le domande (quiz_due_dispositivi.py)
# 31/12 N78 (sì di B fino a 105,5): strumenti-quiz.js 105 → 105,5 KB (107.545 B): «Completa» riconta le mancanti anche dopo la risposta dell'AI; prima due dispositivi insieme ne facevano 6 in più per argomento. Provato prima a togliere: unite le due chiusure e i due conti, restavano 39 B in più
# 02/01 notte (testa unica N157 + N158 + N185, sì di B): aiuti.js 12,8 → 12,9 KB, 13.136 B misurati: le voci «paigradini» e «paiavanzate» dicono i due cambi. Prima di alzare: una sola riga di novità per tre correzioni, al posto di quattro
# 02/01 (N157, sì di B): aiuti.js 12,75 → 12,8 KB, 13.079 B misurati, per la novità sul secondo tocco nei quiz. Prima di alzare: 4 testi più corti (13.062-13.073 B), il codice dei
#   fumetti (7 B) e la riga «Layout nuovo» in archivio, rimessa: è l'unica a dire dove si accende, e testi_rami se n'è accorta
# 01/01 (N85, figure grandi provate dall'utente sull'iPad; permesso di B sui tetti): aiuti.js 12,5 → 12,75 KB, 12.808 B misurati. La riga delle NOVITA che racconta la
#   figura grande costa 41 B. Prima di alzare: provato ad accorciarne il testo (2 B soli, gzip comprime quasi a zero una frase simile alle altre) e a togliere una riga
#   piu vecchia (29 B, ma toglieva all'utente una novita ancora valida). Fuori NON va la riga del layout nuovo: testi_rami la pretende per «Altro › Aspetto › Barra».
# 31/12 N92 (sì di B, misurato): argomento-rami.js nuovo pezzo, tetto 5,25 KB (5.295 B): la schermata di un argomento da L1 a L4. rami-voci.js 14,8 → 14,1 KB: ne escono il riquadro degli strumenti, l'argomento a rami e «La comprensione è domani»;
#   tolti anche gli stili che non usava più nessuno (in rami.js: resta a 7,3 KB)
# 01/01 N92 (sì di B, misurato): argomento-rami.js 5,25 → 5,35 KB (5.431 B). Con un solo quiz, appunto o mazzo la riga lo apre subito e dall'argomento non si arrivava più a farne un altro: tre voci nel menu ⋯, con le parole di prima.
#   Provato a togliere prima: la riga L4 è quella di L3 e non un ramo suo (21 B), le voci in un elenco solo (da 81 a 65 B)
# 01/01 N122 (schizzo approvato dall'utente; sì di B a 5 KB, 4.990 B misurati; la stima di E, 4 KB, era sbagliata): coda-rami.js nuovo pezzo, la coda dei quiz nel layout nuovo.
#   Prima di chiedere: filo dei rami e righe presi da crea-rami.js invece di riscriverli (-320 B). Si carica solo aprendo la coda a layout acceso: l'avvio non cambia
#   Sera: sì di B a 5,75 KB, 5.657 B misurati: si aggiunge la traduzione dai lavori veri alle righe. In 07-codaquizui.ts gli stessi byte li scaricherebbe anche chi usa il layout vecchio
# 01/01 N123+N124 (sì di B fino a 106): strumenti-quiz.js 105,5 → 105,75 KB, 108.256 B: «Pausa», «Annulla» e «Ferma» salvano il gruppo già pagato, «Ferma» ferma ogni piano e non riparte da sola. L'ordine della coda è ora una funzione sola, usata da `prossimo` e da chi lo mostra
# 01/01 N120 (sì di B fino a 3,5 e a 106): giornata.js 3,25 → 3,5 KB (quanto ci vuole a fare le domande), strumenti-quiz.js 105,75 → 106 KB, 108.444 B («In base al tempo», chi era pronto resta pronto). Tolti: la frase sul taglio, l'avviso «Tempo insufficiente»; un campo nuovo nel piano, che non serviva
# 01/01 N121 (sì di B): strumenti-quiz.js 106 → 107 KB, 109.385 B (più piani in una corsa: ogni piano coi suoi argomenti, libro, materia e conti). Tolti: i campi nascosti da cui passava la giornata, daUnitaAI e daPianoV1 (l'app non le usava)
# 01/01 N121 (da approvare): giornata.js 3,5 → 4,25 KB (più materie insieme, schizzo di E). Tolte: le due domande «Quale piano prepari?» (crea-rami.js e rami-voci.js scendono)
# 01/01 N122, aggancio (sì di B): coda-rami.js 5,75 → 7,85 KB, 7.969 B misurati (gesti sui lavori veri, «Annulla», «Aggiungi argomenti», avvisi; lo scarica solo il layout nuovo) e strumenti-quiz.js 107 → 107,65 KB, 110.173 B
# (il ponte verso la schermata, l'errore di ogni libro, rimettere un lavoro tolto dov'era). Provato prima a togliere: aggancio spostato fuori da strumenti-quiz, il conto dei minuti in comune, i tipi spostati
# 01/01 N122, lavori rovinati sul disco (sì di B): strumenti-quiz.js 107,65 → 107,8 KB, 110.334 B: ogni lavoro letto passa da `inForma`, prima uno rovinato toglieva tutta la coda (coda_rovinata.py). Tolte: la regola «chi può partire» scritta due volte e il filtro per account ripetuto in tre letture
TETTI = (('argomento-rami.js', 5.35), ('crea-rami.js', 6.25), ('finequiz-rami.js', 5.5), ('testi-rami.js', 2.55), ('rami.js', 7.3), ('rami-voci.js', 14.1), ('impostazioni-rami.js', 9), ('calendario-rami.js', 6), ('biblioteca-rami.js', 7.75), ('wind-rami.js', 6.5), ('studio-rami.js', 6.25), ('home-nuova.js', 6), ('simula-piano.js', 2.5), ('audio-drive.js', 2), ('motore-piano.js', 14.75), ('prepara-tutti.js', 4), ('legami.js', 3), ('libro-piano.js', 3), ('ricalcola.js', 9.85), ('wind-aspetto.js', 7), ('mano-disegno.js', 8), ('chiedi-lezione.js', 13), ('ripresi.js', 3), ('quiz-creato.js', 4), ('quiz-problemi.js', 12), ('correggi.js', 9), ('importa-quiz.js', 13), ('taratura.js', 4), ('domande-ai.js', 4), ('quiz-scrivi.js', 7), ('studio-nuovo.js', 10), ('quiz-collega.js', 2.5), ('figure-libro.js', 6.55), ('figura-voce.js', 3), ('rimbalzo.js', 3), ('posto.js', 2), ('leggio.js', 3), ('esito.js', 4), ('voci-locali.js', 3), ('quiz-foto.js', 3), ('pagina-libro.js', 2), ('quiz-estrai.js', 2), ('tour.js', 3), ('vento.js', 2), ('lezione-voce.js', 6.05), ('editor-scheda.js', 4.25), ('giornata.js', 4.3), ('ai-claude.js', 5.5), ('artefatto.js', 10), ('mascotte.js', 7), ('lezione.js', 12.75), ('testo-wind.js', 6.5), ('mappe-revisione.js', 7), ('motore-studio.js', 31.05), ('progressi.js', 2), ('strumenti-quiz.js', 107.8), ('quiz-cervello.js', 30), ('quiz-cantiere.js', 9), ('quiz-fatti.js', 2), ('mappa-concetti.js', 5), ('mappe.js', 8), ('mappe-editor.js', 8), ('mappe-mano.js', 4), ('voce-studio.js', 2), ('mano-editor.js', 20), ('aiuti.js', 12.9), ('suoni.js', 2), ('lezioni-audio.js', 8.855), ('registrazioni.js', 2), ('audio-dividi.js', 3), ('quiz-sessione.js', 12), ('quiz-configura.js', 4), ('profilo-studio.js', 4), ('piano-schede.js', 7.5), ('assistente.js', 6), ('backup.js', 3.35), ('uso.js', 4), ('unione.js', 1), ('spazio.js', 2), ('copia-pdf.js', 2.5), ('proteggi.js', 2.5665), ('richiamo.js', 2.25), ('scegli-argomenti.js', 10.5), ('rituali.js', 6), ('quiz-perche.js', 2), ('ics.js', 4), ('ics-piano.js', 3), ('quiz-calcolatrice.js', 3), ('quiz-pilota.js', 2), ('oggi-pilota.js', 3), ('carte-pilota.js', 2), ('cal-pilota.js', 2), ('appunti-pilota.js', 2), ('prog-pilota.js', 2), ('set-pilota.js', 2), ('fonti-studio.js', 13), ('fonti-drive.js', 9.25), ('drive-pwa.js', 3.5), ('fonti-indice.js', 9.1), ('mappa-libro.js', 2), ('piano-mappa.js', 6), ('piano-programma.js', 6), ('piano-adatta.js', 5.1), ('piano-crea.js', 14.25), ('lettore-file.js', 3), ('ocr-pdf.js', 2), ('biblioteca.js', 4.25), ('indice-libro.js', 3.75), ('indice-segnalibri.js', 2), ('diagnosi-indice.js', 5), ('biblioteca-ui.js', 6), ('biblioteca-pagina.js', 9.25), ('biblioteca-viste.js', 3), ('biblioteca-appunti.js', 2), ('lettore.js', 5), ('pdf-pezzi.js', 3), ('crea.js', 4), ('quiz-piano.js', 7), ('studio-verifica.js', 24), ('pronuncia.js', 7), ('sessione-studio.js', 9), ('preparazione.js', 8), ('archivio-quiz.js', 4), ('carte-ripasso.js', 4), ('cartelle.js', 3), ('cartelle-viste.js', 3), ('trascina.js', 3), ('coda-rami.js', 7.85))
# 24/12 (ok utente): copia-pdf.js 2 → 2,5 KB: caricamento a riprese da 4 MB (N35) e giro di riparazione dei PDF sostituiti (6g.1.aa). Tolti prima: lucchetto in Schermo,
#   lettura in PdfCache, impronta e fila doppie. Torna a 2 KB quando si toglie la riparazione (07-riparapdf.ts, tutti i libri già passati)
# 24/12 (decisione dell'agente in assetto overnight, da rivedere): audio-dividi.js nuovo chunk, tetto 3 KB (2.972 B): divide gli audio oltre 24 MB; esce da
#   lezioni-audio.js, il cui tetto scende da 10 a 8,5 KB. Nessun tetto alzato
# 22/12 (ok utente): esito.js nuovo (4 KB): questionario dopo l'esame e fotografia delle previsioni, solo su richiesta
# 22/12 (ok utente, «si a tutto»): leggio.js nuovo (3 KB): Wind al leggio mentre legge la lezione, solo con la voce accesa
# 22/12: posto.js nuovo (2 KB): il posto di Wind esce da lezione.js e vale anche nel quiz; lezione.js 14 → 13 KB
# 22/12 (ok utente): lezione-voce.js 5 → 5,5 KB: evidenziatore «Per frase» su iPhone e iPad, in prova. Tolto prima: il ridisegno doppio a ogni
#   onPosition; la divisione in frasi sta in Locale con le altre regole di lingua (app.js). Se la prova non piace si toglie e il tetto torna a 5.
# 22/12 (vale solo con l'ok dell'utente): pronuncia.js nuovo, tetto 7 KB: esce da studio-verifica.js, a voce accesa si scaricano ~8 KB in meno
# 02/01 N147 (sì di B, «del minimo»): motore-studio.js 31 → 31,05 KB, backup.js 3,3 → 3,35, giornata.js 4,25 → 4,3: nessun codice in più, avevano 1, 2 e 2-3 B liberi dopo i campi assenti (N136) e la firma della build ne sposta 2-4: rossi o verdi a caso
# 26/12: la firma della build (4 caratteri in fondo a ogni pezzo, build.mjs) cambia ogni volta e sposta il gzip di 2-4 B: chi ha meno di 4 B liberi è rosso o verde a caso
#   (prepara-tutti.js: 5% di 400 firme simulate, una spinta fermata). Qui un avviso, non un rosso: il tetto resta quello; chi tocca quel pezzo toglie prima qualche byte.
stretti = []
for nome, tetto in TETTI:
  b = len(gzip.compress(open(os.path.join(RADICE, nome), 'rb').read(), 9)); kc = b / 1024
  ok(kc <= tetto, '%s gzip <= %g KB (%.1f KB)' % (nome, tetto, kc))
  if 0 <= tetto * 1024 - b < 4: stretti.append('%s (%d)' % (nome, tetto * 1024 - b))
print('  misura  AVVISO, meno di 4 B dal tetto: ' + (', '.join(stretti) or 'nessuno'))
# 21/12 (utente, «sì a tutto»: L-B + redesign R; tetti dal mini-prompt «lezione.js 14 KB, lezione-voce.js 5 KB»): lezione.js 12 → 14 KB (posaWind,
#   riga delle fonti), lezione-voce.js 4 → 5 KB (evidenziatore che avanza con la voce). Provato prima a togliere: niente di morto nei due chunk.
# 16/12 (utente, R3 «Ascolta la lezione», scelta 3a: spazio senza alzare tetti): lezione-voce.js nuovo chunk, tetto 4 KB (3.699 B al primo giro: ascolto
#   ~3,1 KB + ritaglio delle figure uscito da lezione.js ~0,6 KB; la scheda stimava 2 KB). lezione.js 12.262 → 11.685 B, nessun tetto alzato.
# 16/12 notte (decisione dell'agente in assetto overnight, da rivedere): editor-scheda.js nuovo chunk, tetto 2 KB; l'editor della scheda di un corso
#   proprio esce da app.js (−~670 B) per fare posto a «Lezione con Wind» nel menu della voce del piano (R4). Nessun tetto alzato.
# 16/12 (utente, R6a registro d'uso, scheda docs/scouting/2026-12-16-registro-uso.md approvata): uso.js nuovo chunk, tetto 4 KB (3.471 B al primo giro, con il foglio «Problemi tecnici» uscito da backup.js)
# 15/12 (utente, scheda «A lezione con Wind» approvata il 15/12): lezione.js nuovo chunk, tetto 8 KB (stima della scheda 6–7 KB a L6);
# 16/12 (utente, «confermo tutto» sulla voce 120): tetto 12 KB, L2 era a 7.442 B e la stima corretta dà ~10–11,5 KB a L6
# 14/12 (utente, mappe concettuali): mappe.js 8 KB (blocco 1); col blocco 2 l'editor passa in mappe-editor.js, stesso tetto (la lista e la Lettura non lo caricano); mappe-mano.js 4 KB, le mappe sul foglio a mano (si carica solo se il foglio ne ha una)
# 14/12 (redesign, spazio in app.js): esercizi.js nuovo chunk, 07-genesercizi esce da app.js; tetto 11 KB
# 14/12 notte (decisione dell'agente in assetto overnight, da rivedere): oggi-pilota.js 2 → 3 KB per il righello del piano (allineamento 2 del redesign A: 1.9 → 2.4 KB)
# 17/12 (utente, «Sì, 30 KB»): quiz-cervello.js 29 → 30 KB per i rilievi sugli indizi riparati invece che sospesi (⭐ scarto minimo)
# 13/12 (utente): quiz-cervello.js 26 → 29 KB per le leve 1c + D1 del laboratorio a 0 token (doppioni di scala e di formula, relazioni fuori scala, convergenza a quota: 26.604 → 28.802 B)
# 09/12 sera (utente): strumenti-quiz.js 100 → 104 KB e quiz-cervello.js 20 → 24 KB per i confini dell'unità, il testo rimescolato e «correggi invece di scartare»
# 18/12 sera (utente, «Sì, tetto a 6 KB»): piano-programma.js 5 → 6 KB, 5.149 B con le regole di M3 (pagina dove finisce la sezione, trattino, voci coordinate)
# 31/12 (N93, C ed E, sì di B): «Scegli tu gli argomenti». scegli-argomenti.js nuovo, 10,25 KB (sì di B fino a 10.496 B, 10.344 misurati: conti di C e schermata di E; da 9,25 per il numero vero a dito fermo, le prove più corte per nome e il menu «Ripassi», con nomi e testi letti da «Ricalcola»); ricalcola.js 8,6 → 9 KB (il taglio che resta dopo la scelta, gli argomenti tolti, il ponte con la schermata), piano-crea.js 14,2 → 14,25 KB («Hai fatto tutto quello che hai scelto», 14.553 B), motore-piano.js 14 → 14,5 KB
#   (minuti interi per argomento, gli scelti senza posto per nome). Prima di alzare: apertura e conti spostati nel pezzo nuovo, l'elenco dei non entrati in motore-piano.js
# 31/12 (C, sì di B a 256 B in più; testo approvato dall'utente): richiamo.js 2 → 2,25 KB, 2.081 B: il richiamo rifatto si aggiunge a quello di prima e l'avviso lo dice (N89.b); senza l'avviso stava in 2.041 B
# 31/12 (C, sì di B fino a 12.800 B; riga approvata dall'utente): aiuti.js 12,25 → 12,5 KB per la novità dei quiz dal piano, 12.604 B; non tolto niente: le righe di NOVITÀ sono 10 su 12 e nessuna è superata
# 27/12 (B, coi testi approvati dall'utente): aiuti.js 12 → 12,25 KB per la guida e la novità del layout nuovo, 12.380 B; provato prima a togliere: con 8 novità su 12 ci stava, ma quelle del 27/12 parlano dei dati di chi legge
# 24/12 (utente, sì a 12 KB): aiuti.js 11 → 12 KB per le figure nella guida di «Ascolta» e la riga delle flashcard «Annulla»; prima 11.250/11.264 B, con le frasi sulla voce già accorciate
# 20/12 sera (utente, «sì alza aiuti a 11 KB»): aiuti.js 10 → 11 KB per il tutorial «Leggi selezione» e l'avviso Android; prima 10.237/10.240 B
# 19/12 (utente, «si»): NOVITA ridotta alle 12 righe che l'app usa, le altre in test/novita_archivio.json: aiuti.js 10.213 → 8.568 B, tetto 10 KB invariato
# 18/12 sera (utente, «Tetto a 10 KB»): aiuti.js 9 → 10 KB, era a 9.201/9.216 B con la NOVITA di piani-equità; la riga di M3 non ci stava
# 18/12 (utente, «tetto a 9 KB»): aiuti.js 8 → 9 KB, era a 8.192/8.192 B con la NOVITA della 155 V0 (voce del sistema scelta per qualità)
# 17/12 (utente, «sì procedi»): aiuti.js 7 → 8 KB, era a 7.168/7.168 B con la NOVITA della giornata e di Crea: ogni allineamento dei PDF oltre 10 MB porta la sua riga
# 12/12 (utente, allineamento del blocco 3 della variante L): aiuti.js 5 → 6 KB, era a 5.119/5.120 B con il tutorial «perche»: ogni schermata nuova porta la sua voce in ELENCO
# 11/12 sera (utente, «alziamo il tetto»): quiz-cervello.js 24 → 25 KB per lo schermo acceso di Crea quiz e per B+C dello scouting quiz-pochi-token
# 12/12 (utente, «confermo», voce 52): quiz-cervello.js 25 → 26 KB, era a 25.597/25.600 B; memoria delle domande del cantiere già provate nel lavoro
# 12/12 (variante L blocco 4, tetto proposto in docs/architettura/quiz-variante-L.md §2): quiz-cantiere.js ≤ 9 KB (12/12, utente: era 6, poi 7, poi 8; a 8,3 KB con la zona d'esercizio e le unità di tempo della voce 55), L1–L5 del cantiere
# 31/12 (N74.a): indice-libro.js 3 → 3,75 KB, era a 2.705/3.072 B; ora ha il confronto argomento → capitolo (3.761 B). In cambio quiz-piano.js 7 → 6,5 KB (6.515 B): il confronto sta nel pezzo
# che il foglio carica già. Provato a togliere: liste di parole al singolare (le desinenze le copre `stessa`)
# 18/12 (utente «si procedi», 157 allineamento 2): quiz-piano.js 6 → 7 KB, era a 6.121/6.144 B; quiz della sessione L1–L4 su tutta la fascia (6.247 B)
# 13/12 (utente, scouting U-082): quiz-piano.js 5 → 6 KB, era a 5.109/5.120 B; quiz dell'unità per livello di Bloom e daRifare spostato da app.js (5.827 B)
# 16/12 (utente, intervento 13 approvato con il tetto nuovo): motore-studio.js 30 → 31 KB, era a 30.720/30.720 B; tasto «Lezione» sui concetti deboli della padronanza (+79 B; la logica è in lezione.js)
# 16/12 (utente, L4 di «A lezione con Wind»): fonti-studio.js 12 → 13 KB, era a 12.287/12.288 B; tasto «Lezione con Wind» in Studia (la lezione resta in lezione.js)
# 17/12 (153, utente «Sì, 6 KB»): figure-libro.js ≤ 6 KB, chunk nuovo (figure ritagliate, visore, figure per Claude): 5.108 B; nulla in app.js, lezione.js 11.739 → 11.676 B
# 24/12 (E, utente: limiti di peso da alzare «se consigliato e se necessario»): figure-libro.js 6 → 6,25 KB (6.400 B), era a 6.128: figure vicine separate, didascalie senza ritaglio che mostrano la pagina; motivo e prove in CONSTRAINTS.md
# 25/12 (E, stessa regola dell'utente, ok di B): figure-libro.js 6,25 → 6,5 KB (6.656 B), ora 6.574: la tabella arriva al filetto che la chiude; prima si è tolto codice (una sola ricerca della fine della tabella); motivo e prove in CONSTRAINTS.md
# 26/12 (E, stessa regola dell'utente, ok di B): fonti-drive.js 9 → 9,25 KB (9.472 B), era a 9.213: il ponte aspetta il disco prima di segnare i dati come letti (persi 300 appunti su 300 chiudendo in quel momento); motivo e prove in CONSTRAINTS.md
# U-135 (09/12): ogni chunk di chunks.json (più strumenti-quiz.js, che si forma da solo) ha un tetto qui: un chunk nuovo senza tetto è rosso
_ch = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'chunks.json'), encoding='utf-8'))
_senza = sorted((set(_ch['chunk']) | {'strumenti-quiz.js'}) - {n for n, _ in TETTI})
ok(not _senza, 'ogni chunk di chunks.json ha un tetto (%s)' % (', '.join(_senza) or '%d chunk' % (len(_ch['chunk']) + 1)))
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
raise SystemExit(1 if err else 0)   # R15: prima usciva sempre con 0, anche con controlli rossi
