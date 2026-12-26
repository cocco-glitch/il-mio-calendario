"""banco.py <modo> <giri>: due finestre, una scrive e l'altra cancella o cambia account. Non cambia l'app: osserva DB.soli e i lucchetti da fuori."""
import sys, json, collections, os, time, random
T=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..'))+'/'; os.chdir(T); sys.path.insert(0, T+'test')
MODO, GIRI = sys.argv[1], int(sys.argv[2]); sys.argv=[sys.argv[0],'nessuno']
src=open('test/cambio_account.py',encoding='utf-8').read(); exec(src[:src.index("with sync_playwright() as p:")])
from drive_finto import dispositivo, vede
SPIA = """() => { const q = navigator.locks.request.bind(navigator.locks), v = DB.soli; window.__ramo = [];
  DB.soli = async () => { let chiesto = 0, avuto = 0; const t0 = performance.now(); navigator.locks.request = (n, o, f) => { if (/-scheda$/.test(n) && o.signal) { chiesto = 1; return q(n, o, () => { avuto = 1; return f(); }); } return q(n, o, f); };
    await v(); navigator.locks.request = q; const r = (chiesto ? avuto ? 'atteso' : 'scaduto' : 'nessuno'); __ramo.push(r); try { await __nota('ramo', r + ' ' + Math.round((performance.now() - t0) / 100) / 10 + 's'); } catch (_) {} }; }"""
SALUTO = "{ const v = BroadcastChannel.prototype.postMessage; BroadcastChannel.prototype.postMessage = function (m) { if (m && m.ciao && window.__ritarda !== 0) { setTimeout(() => { try { v.call(this, m); } catch (_) {} }, 6000); return; } return v.call(this, m); }; }"
DISCO = "async () => (await new Promise((ok, ko) => { const r = indexedDB.open('il-mio-calendario'); r.onsuccess = () => { const g = r.result.transaction('records').objectStore('records').getAll(); g.onsuccess = () => { ok(g.result); r.result.close(); }; }; r.onerror = ko; })).filter(r => /di UNO/.test(JSON.stringify(r))).map(r => r.id)"
# chi scrive: ogni `ogni` ms riscrive il record vecchio e ne crea uno nuovo; ogni salvataggio confermato si annota fuori dalla pagina
SCRIVE = """ogni => { let n = 0; const giro = () => { const r = Stato.prendi('vecchio'); if (r) { r.titolo = 'RISCRITTO di UNO ' + ++n; void Stato.salva(r); } const id = 'n' + n + '-' + Math.random().toString(36).slice(2, 6);
  Stato.salva({ id, type: 'appunto', updatedAt: 0, titolo: 'NUOVO di UNO', testo: '' }).then(() => __nota('sì', id), () => 0); }; giro(); window.__t = setInterval(giro, ogni); }"""
BLOCCA = """ms => { setTimeout(() => { const f = performance.now() + ms; while (performance.now() < f); void __nota('sveglia', 1); if (window.__inverso) void Drive.sincronizza(false); const r = Stato.prendi('vecchio'); r.titolo = 'RISCRITTO di UNO'; void Stato.salva(r); const id = 'dopo';
  Stato.salva({ id, type: 'appunto', updatedAt: 0, titolo: 'NUOVO di UNO', testo: '' }).then(() => __nota('sì', id), () => 0); }, 0); }"""
TRACCIA = """(() => { const tag = Math.random().toString(36).slice(2, 5), ora = () => (performance.timeOrigin + performance.now()).toFixed(1), di = t => console.log('TR ' + ora() + ' ' + tag + ' ' + t);
  const nomi = v => { try { return JSON.parse(v || '[]').map(x => x.id).filter(x => /^(vecchio$|n\d)/.test(x)); } catch (_) { return []; } };
  di('NASCE emergenza letta: ' + nomi(localStorage.getItem('imc-non-salvati')).slice(-3).join(',') + ' (' + nomi(localStorage.getItem('imc-non-salvati')).length + ')');
  const si = Storage.prototype.setItem, ri = Storage.prototype.removeItem; Storage.prototype.setItem = function (k, v) { if (k === 'imc-non-salvati') di('emergenza scritta: ' + nomi(v).slice(-2).join(',') + ' (' + nomi(v).length + ')'); if (k === 'imc-svuotato') di('segno ' + v); return si.call(this, k, v); };
  Storage.prototype.removeItem = function (k) { if (k === 'imc-non-salvati') di('emergenza tolta'); return ri.call(this, k); };
  const p = IDBObjectStore.prototype.put, c = IDBObjectStore.prototype.clear; IDBObjectStore.prototype.put = function (x) { if (/^(vecchio$|n\d)/.test(x && x.id)) { di('PUT ' + x.id + ' ' + (x.titolo || '') + ' <- ' + (new Error().stack.split('\\n').slice(2, 9).map(r => (r.match(/at (?:async )?([\w.$]+)/) || [])[1]).filter(Boolean).join(' < '))); this.transaction.addEventListener('complete', () => di('  fatto ' + x.id)); } return p.call(this, x); };
  IDBObjectStore.prototype.clear = function () { if (this.name === 'records') { di('CLEAR'); this.transaction.addEventListener('complete', () => di('  CLEAR fatto')); } return c.call(this); }; })()"""
# l'avviso «ho scritto questi record» letto 250 ms dopo: chi cancella ha già finito
AVVISO = """{ const on = Object.getOwnPropertyDescriptor(BroadcastChannel.prototype, 'onmessage');
  Object.defineProperty(BroadcastChannel.prototype, 'onmessage', { configurable: true, get() { return on.get.call(this); }, set(f) { on.set.call(this, this.name === 'il-mio-calendario' ? e => e.data && e.data.r ? void setTimeout(() => f.call(this, e), 250) : f.call(this, e) : f); } }); }"""
# la finestra che scrive non viene a sapere della cancellazione: segno vecchio, nessun evento, nessun avviso «svuota» (il caso peggiore di una copia non aggiornata)
MUTA = """{ const K = 'imc-svuotato', gi = Storage.prototype.getItem; let v; window.__muta = () => { v = gi.call(localStorage, K); window.__m = 1; };
  Storage.prototype.getItem = function (k) { return window.__m && k === K && this === localStorage ? v : gi.call(this, k); };
  addEventListener('storage', e => { if (window.__m && e.key === K) e.stopImmediatePropagation(); }, true);
  const on = Object.getOwnPropertyDescriptor(BroadcastChannel.prototype, 'onmessage');
  Object.defineProperty(BroadcastChannel.prototype, 'onmessage', { configurable: true, get() { return on.get.call(this); }, set(f) { on.set.call(this, this.name === 'il-mio-calendario' ? e => window.__m && e.data && e.data.svuota ? undefined : f.call(this, e) : f); } }); }"""
def fai(q, js, *a):
    for k in range(6):
        try: q.wait_for_selector('.tabbar', timeout=15000); return q.evaluate(js, *a)
        except Exception as e:
            if k == 5 or 'context was destroyed' not in str(e) and 'navigat' not in str(e): raise
            time.sleep(.3)
def giro(b):
    s = Caso.__new__(Caso); s.due = {'uno': Drive(), 'due': Drive()}; s.due['due'].n = 500; s.errori = []; note = collections.defaultdict(list)
    def chiama(t, m, u, c): return [200, json.dumps({'email': t + '@example.com'})] if '/userinfo' in u else s.due[t].chiama(m, u, c)
    s.c = b.new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    s.c.route('**/*google*/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
    s.c.expose_function('__drv', chiama); s.c.expose_function('__nota', lambda k, v: note[k].append(v)); s.c.add_init_script(GIS)
    TR = []
    if os.environ.get('TRACCIA'): s.c.add_init_script(TRACCIA); s.c.on('console', lambda m: m.text.startswith('TR ') and TR.append(m.text))
    if 'avviso' in MODO: s.c.add_init_script(AVVISO)
    if 'muta' in MODO: s.c.add_init_script(MUTA)
    if 'saluto' in MODO: s.c.add_init_script(SALUTO)
    s.a = s.apri(); s.uno_dentro()
    if 'subito' in MODO: d = s.c.new_page(); d.goto(base + 'index.html'); d.wait_for_selector('.tabbar')
    else: d = s.apri()
    # d = aperta per ultima
    chi, altra = (s.a, d) if 'vecchia' in MODO else (d, s.a)   # chi cancella o cambia account; di norma la finestra appena aperta
    chi.evaluate(SPIA); lenta = 'lenta' in MODO; ogni = 3000 if 'uso' in MODO else 2; esito = collections.Counter()
    altra.evaluate("() => { const c = new BroadcastChannel('prova'); c.onmessage = e => { if (e.data === 1) { c.postMessage(2); %s } }; }" % ("(%s)(%d)" % (BLOCCA, int(os.environ.get('MS', 4500))) if lenta else "(%s)(%d)" % (SCRIVE, ogni)))
    chi.evaluate("() => { window.__altra = () => new Promise(r => { const c = new BroadcastChannel('prova'); c.onmessage = e => { if (e.data === 2) { c.close(); r(); } }; c.postMessage(1); }); }")
    pausa = random.choice((0, 20, 60, 200)) if 'uso' not in MODO else random.randint(0, 3000)
    if 'muta' in MODO: altra.evaluate('() => __muta()')
    altra.evaluate("i => { window.__viva = 1; window.__inverso = i; }", 'inverso' in MODO)
    if 'cambio' in MODO:
        chi.evaluate("() => Drive.logout()")
        chi.evaluate("ms => { const v = Stato.svuotaLocale; let una = 0; Stato.svuotaLocale = async function (...a) { if (!una++) { await __altra(); await new Promise(r => setTimeout(r, ms)); } return v.apply(Stato, a); }; }", 60 if lenta else pausa)
        try: r = s.entra('due', chi)
        except Exception as e:
            if 'destroyed' not in str(e): raise
            r = fai(chi, '() => [Drive.stato.sync, Drive.stato.messaggio, Drive.stato.email]')
        esito['DUE entrato' if r[2] == 'due@example.com' else 'DUE fermato'] += 1; dentro = r[2] == 'due@example.com'
        if dentro and 'inverso' in MODO:
            chi.evaluate("() => Stato.salva({ id: 'didue', type: 'appunto', updatedAt: 0, titolo: 'NATO di DUE', testo: '' })"); time.sleep(.3)
            esito['UNO ancora bloccata' if not note['sveglia'] else 'UNO già sveglia'] += 1
        if dentro:
            try: altra.wait_for_function("() => !window.__viva && document.querySelector('.tabbar') && typeof Drive !== 'undefined'", timeout=15000 if 'muta' not in MODO else 9000); s.pronta(altra)
            except Exception:
                if 'muta' not in MODO: raise
                esito['la finestra di UNO resta aperta e scrive'] += 1
            disco = chi.evaluate(DISCO)
            if disco: esito['TORNATO'] += 1
            for q in (chi, altra, chi):
                q.evaluate("() => Drive.sincronizza(false)"); q.wait_for_function(FERMO, timeout=20000)
            chi.reload(); s.pronta(chi); chi.evaluate("() => Drive.sincronizza(false)"); chi.wait_for_function("() => Drive.stato.sync !== 'incorso'", timeout=20000)
            if 'di UNO' in s.su('due'): esito['FUGA'] += 1
            if 'inverso' in MODO: esito['FUGA INVERSA (dato di DUE da UNO)' if 'di DUE' in s.su('uno') else 'niente di DUE da UNO'] += 1; esito['DUE ha il suo' if 'NATO di DUE' in s.su('due') else 'DUE HA PERSO IL SUO'] += 1
        else: fai(altra, "() => clearInterval(window.__t)")
        time.sleep(1); disco = fai(chi, DISCO); avvisate = fai(altra, "() => +(sessionStorage.getItem('imc-scartati') || 0) || [...document.querySelectorAll('.avviso')].filter(x => /non salvat/.test(x.textContent)).length")
        persi = [i for i in set(note['sì']) if i not in disco and '"%s"' % i not in s.su('uno').replace('\\', '')]
        if lenta and dentro and 'RISCRITTO' not in s.su('uno'): esito['modifica assente da UNO'] += 1
        if 'rientro' in MODO and dentro:
            for q in (chi, altra): fai(q, "() => Drive.logout()")
            r2 = s.entra('uno', chi); chi.wait_for_function("() => Drive.stato.sync !== 'incorso'", timeout=20000)
            t = fai(chi, "async () => [Stato.prendi('vecchio')?.titolo || 'niente', Stato.prendi('dopo')?.titolo || 'niente', ((await CopieLocali.elenco?.()) || []).map(c => c.k + ':' + c.n).join(',')]")
            esito['UNO rientra (%s) e vede vecchio=«%s», nuovo=«%s», copia da parte=%s' % (r2[2], *t)] += 1
        if persi:
            esito['PERSO, avvisato' if avvisate else 'PERSO'] += 1; print('   persi', len(persi), 'su', len(set(note['sì'])), 'confermati; posizioni', sorted(note['sì'].index(i) for i in persi)[:8], 'avviso', avvisate, 'dentro', dentro)
    else:
        for q in (chi, altra): q.evaluate("() => { window.__senzaRete = true; sessionStorage.senza = 1; }")   # se no la sincronia riscarica da Drive ciò che si è appena cancellato: non è un ritorno
        chi.evaluate("() => __altra()"); time.sleep(pausa / 1000 if not lenta else .06)
        chi.evaluate("async () => { await Privacy.svuotaAccount(); }")
        try: altra.wait_for_function("() => !window.__viva && document.querySelector('.tabbar')", timeout=15000 if 'muta' not in MODO else 9000)
        except Exception:
            if 'muta' not in MODO: raise
            esito['la finestra di UNO resta aperta e scrive'] += 1
        time.sleep(.2); disco = chi.evaluate(DISCO)
        if disco and TR:
            righe = sorted(TR, key=lambda r: float(r.split()[1])); k0 = max([k for k, r in enumerate(righe) if r.endswith(' CLEAR')] or [0]); t0 = float(righe[k0].split()[1])
            for r in righe[max(0, k0 - 5):k0 + 40]: q = r.split(' ', 3); print('   %+8.1f %s %s' % (float(q[1]) - t0, q[2], q[3][:230]))
        if disco: esito['TORNATO vecchio' if 'vecchio' in disco else 'TORNATO nuovo'] += 1
        else: esito['pulito'] += 1
    if s.errori: esito['errori di pagina'] += 1
    s.c.close(); return '+'.join(sorted(esito)), ' '.join(note['ramo'])
with sync_playwright() as p:
    b = p.chromium.launch()
    for _ in range(GIRI):
        try: print('|'.join(giro(b)), flush=True)
        except Exception as e: print('INTERROTTO|' + str(e).split('\n')[0][:160], flush=True)
    b.close()
srv.shutdown(); os._exit(0)
