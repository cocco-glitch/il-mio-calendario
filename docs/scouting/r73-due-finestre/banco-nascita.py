"""R73: la finestra d nasce leggendo imc-email = UNO (com'era un attimo prima), mentre su disco l'account è già uscito o è già DUE. Poi sincronizza. casi: esce, due, sana"""
import sys, json, collections
caso, N = sys.argv[1], int(sys.argv[2])
from comune_account import *
# solo la prima lettura di imc-email è vecchia: è la corsa vera, il resto della pagina vede il disco
VECCHIA = "if (sessionStorage.vecchia) { delete sessionStorage.vecchia; const g = Storage.prototype.getItem; let n = 0; Storage.prototype.getItem = function (k) { if (k === 'imc-email' && this === localStorage && !n++) return JSON.stringify('uno@example.com'); return g.call(this, k); }; }"
DICE = "() => ({ mem: Drive.stato.email, disco: JSON.parse(localStorage.getItem('imc-email') || '\"\"'), acc: Privacy.accLocale(), titoli: Stato.esportaTutto().filter(r => !r.deleted && /di (UNO|DUE)/.test(r.titolo || '')).map(r => r.titolo).sort().join(', ') })"
with sync_playwright() as p:
    b = p.chromium.launch(); c0 = collections.Counter()
    for i in range(N):
        s = Caso(b); s.uno_dentro(); d = s.apri(); d.evaluate("() => { sessionStorage.chi = 'uno'; }")
        try:
            if caso != 'sana':
                s.a.evaluate("async () => { await Privacy.svuotaAccount(); Drive.logout(); location.reload(); }"); s.a.wait_for_timeout(1500); s.pronta(s.a)
            if caso == 'due':
                s.entra('due'); s.a.wait_for_timeout(500); crea(s.a, 'suo', 'VOTI di DUE')
                for _ in range(3): s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000)
            d.wait_for_timeout(500); d.add_init_script(VECCHIA); d.evaluate("() => { sessionStorage.chi = 'uno'; sessionStorage.vecchia = 1; location.reload(); }"); d.wait_for_timeout(2500); s.pronta(d); nata = d.evaluate(DICE)
            try: d.evaluate('() => Drive.sincronizza(false)')
            except Exception: pass
            d.wait_for_timeout(5000); d.wait_for_selector('.tabbar'); d.wait_for_timeout(800); f = d.evaluate(DICE); a = s.a.evaluate(DICE)
            c0['d nasce %s | dopo la sync: d %s | a %s | Drive UNO ha DUE: %s, Drive DUE ha UNO: %s' % (json.dumps(nata), json.dumps(f), json.dumps(a), 'di DUE' in s.su('uno'), 'di UNO' in s.su('due'))] += 1
        except Exception as e: c0['INTERROTTO ' + str(e)[:250].replace('\n', ' ')] += 1
        s.c.close()
    for k, v in c0.items(): print('  %d × %s' % (v, k), flush=True)
srv.shutdown()
