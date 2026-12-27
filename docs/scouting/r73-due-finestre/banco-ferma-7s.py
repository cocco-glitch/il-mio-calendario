"""La finestra d (UNO, coi suoi record in memoria) sta ferma mentre in a si passa a DUE. Appena si sveglia, la prima cosa che fa è una sync. argv: scrive|no, N"""
import sys, json, collections
scrive, N = sys.argv[1] != 'no', int(sys.argv[2]); lento = sys.argv[1] == 'lento'
from comune_account import *
COPIE = """() => new Promise(ok => { const r = indexedDB.open('imc-copie'); r.onsuccess = () => { const d = r.result; if (!d.objectStoreNames.length) { d.close(); return ok([]); } const g = d.transaction('copie').objectStore('copie').getAll(); g.onsuccess = () => { d.close(); ok(g.result.filter(c => c.tipo === 'cestino').map(c => c.k)); }; }; })"""
DETTO = "() => [...document.querySelectorAll('#avvisi .avviso')].map(x => x.textContent).filter(x => /non salvat/.test(x)).join(' | ')"
with sync_playwright() as p:
    b = p.chromium.launch(); c0 = collections.Counter()
    for i in range(N):
        s = Caso(b); s.uno_dentro(); d = s.apri(); d.evaluate("() => Drive.sincronizza(false)"); d.wait_for_function(FERMO)
        if lento: d.evaluate("() => { const v = CopieLocali.cestino; CopieLocali.cestino = async (...a) => { await new Promise(ok => setTimeout(ok, 1200)); return v.apply(CopieLocali, a); }; }")
        d.evaluate("""s => { setTimeout(() => { sessionStorage.passi = 'via'; const t = Date.now(); while (Date.now() - t < 7000); __chi = sessionStorage.chi = 'due'; sessionStorage.passi += ' sveglia ' + (Date.now() - t);
          if (s) void Stato.salva({ id: 'dopo', type: 'appunto', updatedAt: 0, titolo: 'NUOVO di UNO', testo: '' });
          const l = [], t0 = Date.now(), giro = () => { const m = Stato.esportaTutto().filter(r => /di UNO/.test(r.titolo || '')).length; void Drive.sincronizza(false);
            l.push([Date.now() - t0, Drive.stato.email.slice(0, 3), (localStorage.getItem('imc-email') || '').slice(1, 4), m].join(' ')); sessionStorage.sveglia = l.filter((x, i) => !i || x.split(' ').slice(1).join() !== l[i - 1].split(' ').slice(1).join()).concat('fino a ' + l.at(-1)).join(' | '); };
          giro(); addEventListener('pagehide', () => { sessionStorage.via = Date.now() - t0; }); const mc = new MessageChannel(); let u = Date.now(); mc.port1.onmessage = () => { if (Date.now() - u > 15) { u = Date.now(); giro(); } mc.port2.postMessage(0); }; mc.port2.postMessage(0); }, 200); }""", scrive)
        try:
            s.a.wait_for_timeout(900); s.a.evaluate('() => Drive.logout()'); r = s.entra('due'); prima = 'di UNO' in s.su('due'); d.wait_for_timeout(11000)
            print('   ', d.evaluate("() => sessionStorage.sveglia + ' | ricarica a ' + sessionStorage.via"), s.errori[:2], flush=True); print('      dice:', d.evaluate(DETTO) or 'NIENTE', '| cestino:', d.evaluate(COPIE), '| NUOVO nella copia d\'emergenza:', d.evaluate("() => /NUOVO di UNO/.test(localStorage.getItem('imc-non-salvati') || '')"), flush=True); c0['a: %s | Drive DUE ha UNO: prima %s, dopo %s | Drive UNO ha NUOVO: %s | a ha ancora %s' % (r[2], prima, 'di UNO' in s.su('due'), 'NUOVO' in s.su('uno'), s.a.evaluate("() => Drive.stato.email + '/' + Privacy.accLocale()"))] += 1
        except Exception as e: c0['INTERROTTO ' + str(e)[:250].replace('\n', ' ')] += 1
        s.c.close()
    for k, v in c0.items(): print('  %d × %s' % (v, k), flush=True)
srv.shutdown()
