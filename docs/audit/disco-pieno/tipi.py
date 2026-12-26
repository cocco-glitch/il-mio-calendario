"""I cinque tipi di dato a disco pieno vero, con le funzioni dell'app: appunto, evento, progresso, carta (voto), foto.
A ogni giro: si riempie, si modifica, si tocca «Apri», si torna senza aver liberato spazio (l'avviso si rivede?), si libera, si torna, si chiude e si riapre.
  IMC_TEST_DIST=<build> PICCOLO=/tmp/piccolo python3 docs/audit/disco-pieno/tipi.py carta 20 0        tipo, giri, byte liberi, e per le foto i KB (300)
Il disco si prepara come in pieno.py; più tipi insieme vogliono un disco ciascuno."""
import sys, os, shutil, collections
qui = os.path.dirname(os.path.abspath(__file__)); testa = open(os.path.join(qui, 'pieno.py'), encoding='utf-8').read(); exec(compile(testa[:testa.index('SALVA=')], os.path.join(qui, 'pieno.py'), 'exec'))
if not os.path.ismount(T): sys.exit('%s non è un disco a parte' % T)
tipo,N,RESTO=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); KB=int(sys.argv[4]) if len(sys.argv)>4 else 300
V="s => { Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => s }); Object.defineProperty(document, 'hidden', { configurable: true, get: () => s === 'hidden' }); document.dispatchEvent(new Event('visibilitychange')); }"
PRIMA={'carta':"async () => { await Stato.salva({ id: 'mz', type: 'mazzo', updatedAt: 0, nome: 'Prova' }); await Stato.salva({ id: 'c1', type: 'carta', updatedAt: 0, mazzo: 'mz', f: 'Capitale?', r: 'Roma', tipo: 'base' }); }"}.get(tipo,"() => 0")
FA={'appunto':"() => { void Stato.salva({ id: 'nuovo', type: 'appunto', updatedAt: 0, titolo: 'P', testo: 'x'.repeat(30000) }); }",
 'evento':"() => { void Stato.salva({ id: 'nuovo', type: 'evento', updatedAt: 0, titolo: 'Lezione', inizio: '2027-01-05T09:00', fine: '2027-01-05T10:00' }); }",
 'progresso':"() => { Studio.segna('scheda-prova', { nota: 'letta fino a pagina 12', punteggio: 80 }); }",
 'carta':"() => { Carte.valuta(Carte.voci(['mz'])[0], 3); }",
 'foto':"async kb => { let s = ''; while (s.length < kb * 1024) s += Math.random().toString(36).slice(2); window.__f = 'data:image/jpeg;base64,' + btoa(s).slice(0, Math.floor(kb * 1024 / 4) * 4); void Stato.salva({ id: 'nuovo', type: 'appunto', updatedAt: 0, titolo: 'foglio', testo: '', mano: { t: [], w: 800, h: 600, im: [{ s: __f, x: 0, y: 0, w: 100, h: 100 }] } }); await Allegati.alleggerisci('nuovo'); }"}[tipo]
LEGGI={'appunto':"() => Stato.prendi('nuovo')?.testo.length === 30000",'evento':"() => Stato.prendi('nuovo')?.titolo === 'Lezione'",'progresso':"() => Stato.prendi('prog-scheda-prova')?.nota === 'letta fino a pagina 12'",'carta':"() => Stato.tutti('memoria').some(m => m.er === 'carta:c1' && m.n === 1)",
 'foto':"async kb => { const s = Stato.prendi('nuovo')?.mano?.im?.[0]?.s || ''; const d = s.startsWith('data:') ? s : s ? await Allegati.risolvi(s) : ''; return d.length > kb * 1000; }"}[tipo]
AV="() => [...document.querySelectorAll('#avvisi .avviso')].map(x => x.textContent)"
with sync_playwright() as p:
    c=collections.Counter()
    for giro in range(N):
        u=T+'q%d'%giro; os.makedirs(u); arg=dict(viewport={'width':360,'height':800},service_workers='block',locale='it-IT'); x=p.chromium.launch_persistent_context(u,**arg)
        def pagina(x): chiudi_rete(x,forza=True); g=x.new_page(); g.goto(ruolo_url(BASE+'index.html','ospite')); g.wait_for_selector('.tabbar'); g.wait_for_function("() => Stato.rec.has('impostazioni')"); g.wait_for_timeout(500); return g
        try:
            g=pagina(x); g.evaluate(PRIMA); g.evaluate('() => Stato.scritto()'); g.wait_for_timeout(300); riempi(RESTO); A=[KB] if tipo=='foto' else []
            if tipo in ('evento','progresso','carta'): satur=g.evaluate("""async () => { let n = 0; for (; n < 4000; n++) { try { await DB.salva([{ id: 'zav' + n, type: 'zavorra', updatedAt: 1, x: 'z'.repeat(n % 9 ? 300 : 4000) }]); } catch (_) { break; } } document.querySelectorAll('#avvisi .avviso').forEach(e => e.remove()); return n; }""")
            g.evaluate(FA,*A); g.wait_for_timeout(2500); av=g.evaluate(AV); n=g.evaluate('() => Stato.nonSalvati'); frase=any('torna qui: si salva' in a for a in av)
            # P4: tocca «Apri», va via e torna SENZA aver liberato spazio
            p4='-'
            if frase: g.locator('#avvisi .avviso',has_text='torna qui').get_by_role('button',name='Apri').click()
            g.evaluate(V,'hidden'); g.evaluate(V,'visible')
            if n:
                try: g.wait_for_function("() => /torna qui: si salva/.test(document.querySelector('#avvisi')?.textContent || '')",timeout=5000); p4='si rivede'
                except Exception: p4='NON SI RIVEDE'
            g.evaluate(V,'hidden'); os.path.exists(T+'zavorra') and os.remove(T+'zavorra'); g.evaluate(V,'visible'); g.wait_for_function('() => Stato.nonSalvati === 0',timeout=60000); g.wait_for_timeout(300); via=not any('torna qui' in a for a in g.evaluate(AV))
            x.close(); x=p.chromium.launch_persistent_context(u,**arg); g=pagina(x); r=g.evaluate(LEGGI,*A)
            c['in attesa %d | frase %s | %s | P4 %s | poi l’avviso %s | altri avvisi: %s'%(n,'sì' if frase else 'NO','SALVATA' if r else 'PERSA',p4,'va via' if via else 'RESTA',' // '.join(a[:70] for a in av if 'torna qui' not in a and 'non salvat' not in a))]+=1
        except Exception as e: c['INTERROTTO '+str(e)[:160].replace('\n',' ')]+=1
        x.close(); os.path.exists(T+'zavorra') and os.remove(T+'zavorra'); shutil.rmtree(u,ignore_errors=True)
    for k,v in c.items(): print(tipo,RESTO,'→',v,'×',k,flush=True)
os._exit(0)
