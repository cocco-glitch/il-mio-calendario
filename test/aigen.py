# Test v0.27: Quiz Studio Q5 — domande AI (Groq simulato): controlli, esame alla cieca, coda, approvazione.
import json, os, re, subprocess, sys, tempfile, time
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url   # U-121 (R15): porta scelta dal sistema (prima 8771 fissa), rete esterna chiudibile con IMC_RETE_CHIUSA=1
srv, BASE = servi()
errori = []
GIUSTE = ['Aumenta di dieci volte', 'Il legame ionico', 'Diminuisce la pressione', 'Resta costante']
def dom(i, q, o, d=None):   # «cit»: «frase» non è nel testo della scheda → la proposta arriva senza citazione e con l'avviso
    return {"lv": "Applicativo", "q": q, "o": o, "ew": ["a", "b", "c", "d"], "e": ["Cosa chiede", "Concetto", "In sintesi"], "cit": "frase"}
GEN = {"domande": [
    dom(0, "Che cosa succede alla concentrazione quando il volume si riduce di dieci volte?", ["Aumenta di dieci volte", "Diminuisce di dieci volte", "Resta uguale", "Raddoppia", "Si dimezza"]),
    dom(1, "Quale legame si forma tra un metallo alcalino e un alogeno in condizioni ordinarie?", ["Il legame ionico", "Il legame covalente puro", "Il legame metallico", "Il legame a idrogeno", "Il legame dativo"]),
    dom(2, "Se la temperatura cala a volume costante cosa succede alla pressione del gas ideale?", ["Diminuisce la pressione", "Aumenta la pressione", "Raddoppia la pressione", "Si annulla", "Oscilla molto"]),
    dom(3, "Domanda con opzioni doppie inserita apposta per il test automatico", ["X", "X", "Y", "Z", "W"]),
    dom(4, "Questa domanda viene sbagliata dal controllo alla cieca apposta nel test?", ["Resta costante", "Cresce sempre", "Cala sempre", "Si annulla", "Raddoppia"]),
]}
def rispondi(route):
    if route.request.method == 'GET':   # v0.46: elenco modelli (GET /models) → vuoto, si usano i modelli di riserva
        route.fulfill(status=200, body='{"data":[]}', headers={'content-type': 'application/json', 'access-control-allow-origin': '*'}); return
    body = json.loads(route.request.post_data)
    u = body['messages'][-1]['content']
    if 'Risolvi ogni domanda' in u:
        out = []
        for n, blocco in enumerate(re.split(r'DOMANDA \d+\n', u)[1:], 1):
            righe = [r for r in blocco.split('\n') if re.match(r'^[A-E]\) ', r)]
            giusta = next((r[0] for r in righe if r[3:] in GIUSTE), 'A')
            if 'sbagliata dal controllo' in blocco: giusta = next(r[0] for r in righe if r[3:] not in GIUSTE)
            out.append({"n": n, "lettera": giusta, "ambigua": False, "motivo": ""})
        c = {"risposte": out}
    else:
        c = GEN
    route.fulfill(status=200, content_type='application/json', body=json.dumps({"choices": [{"message": {"content": json.dumps(c)}}]}))
try:
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(bypass_csp=True, viewport={'width': 390, 'height': 844}); chiudi_rete(pg.context)
        pg.on('pageerror', lambda e: errori.append(str(e)))
        pg.route('https://api.groq.com/**', rispondi)
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_function("() => (Studio.pkStep().length >= 3)", timeout=20000)
        pg.evaluate("localStorage.setItem('imc-groq-chiave','gsk_finta')")
        assert pg.evaluate("typeof AIGenDomande") == 'undefined', 'le domande AI non si caricano all\'avvio'
        pg.evaluate("caricaChunk('domande-ai.js', () => typeof AIGenDomande !== 'undefined')")
        # controlli automatici
        assert pg.evaluate("AIGenDomande.controlla({q:'Domanda abbastanza lunga?',o:['a','b','c','d','e'],ew:['1','2','3','4'],e:['x','y']}, [])") is None
        assert pg.evaluate("AIGenDomande.controlla({q:'Domanda abbastanza lunga?',o:['a','b','c','d','e'],ew:['1','2','3','4'],e:['x','y']}, ['domanda abbastanza lunga'])")
        r = pg.evaluate("""async () => { const x = tutteLeSchede().find(x => !x.pk.proprio && x.pk.step === 3);
            window._x = x; return await AIGenDomande.genera(x.pk, x.mat.m, x.mi.n, x.s); }""")
        assert r['inCoda'] == 3, r
        assert len(r['scarti']) == 2, r
        assert pg.evaluate("AIGen.proposte().length") == 3
        # allineamento U-212 (08/12): la citazione resta solo se è nel testo della scheda, nella sua lingua; tradotta → tolta con avviso
        assert pg.evaluate("AIGen.proposte().every(p => p.campi.cit.length === 0 && /citazione non è nel testo/.test(p.avviso || ''))"), pg.evaluate("AIGen.proposte().map(p => [p.campi.cit, p.avviso])")
        EN = "«The amplitude is the distance between the resting position and the maximum displacement of the wave.» (Fisica p. 3)"
        assert pg.evaluate("t => AIGenDomande.verbatim('the resting position and the maximum displacement', t)", EN) == 'the resting position and the maximum displacement'
        assert pg.evaluate("t => AIGenDomande.verbatim(\"L'ampiezza è la distanza tra la posizione di riposo e lo spostamento massimo dell'onda.\", t)", EN) is None
        assert pg.evaluate("t => AIGenDomande.verbatim('The amplitude is the distance between the resting position and the maximum displacement', t)", EN).startswith('The amplitude')
        # coda: approva una, scarta una, modifica una
        pg.evaluate("AIGen.coda()"); pg.wait_for_selector('.aig-voce')
        assert pg.locator('.aig-voce').count() == 3
        assert pg.locator('.aig-giusta').first.inner_text().startswith('✓')
        pg.wait_for_timeout(800); pg.screenshot(path=os.path.join(tempfile.gettempdir(), 'aigen.png'))
        pg.locator('.aig-voce button:has-text("Approva")').first.click(); pg.wait_for_timeout(300)
        pg.locator('.aig-voce button:has-text("Scarta")').first.click(); pg.wait_for_timeout(300)
        assert pg.locator('.aig-voce').count() == 1
        assert pg.evaluate("Stato.tutti('modq').filter(r => r.nuova && r.qid.startsWith('q-ai-') && !r.deleted).length") == 1
        # la domanda approvata compare nella banca della scheda
        n = pg.evaluate("""async () => { const x = window._x; const B = await Banca.scheda(x.pk, x.mat.m, x.mi.n, x.s); return B.domande.filter(d => d.id.startsWith('q-ai-')).length; }""")
        assert n == 1, n
        # sezione in Studio → Errori
        assert pg.evaluate("AIGen.sezione().textContent.includes('Da approvare (1)')")
        assert pg.evaluate("AIGen.piuDebole() === null")
        pg.evaluate("Stato.salva({id:'sq-t',type:'statq',updatedAt:0,sk:window._x.s.id,n:4,ok:1,ultima:'',esito:false})")
        assert pg.evaluate("AIGen.piuDebole().s.id === window._x.s.id")
        # chiave mancante: errore chiaro
        pg.evaluate("localStorage.removeItem('imc-groq-chiave')")
        msg = pg.evaluate("async () => { try { const x = window._x; await AIGenDomande.genera(x.pk, x.mat.m, x.mi.n, x.s); return 'nessun errore'; } catch (e) { return e.message; } }")
        assert 'chiave' in msg.lower(), msg
        assert not errori, errori
        print('TUTTO OK domande AI: controlli, esame alla cieca, coda, approvazione')
        b.close()
finally:
    srv.shutdown()
