"""La copia di una registrazione su Drive interrotta in ogni punto (25/12/2026; soglie di D: R1 nessuna registrazione persa, R2 mai un file incompleto o
diverso segnato come salvato, R3 da qui non si cancella prima, R4 si riprova senza doppioni).
Punti: prima di partire, a metà, sull'ultimo pezzo, dopo l'ultimo pezzo ma prima della risposta. Modi: cade la rete, oppure l'app si chiude lì e si riapre.
«Butta» durante una copia: subito, e su Drive niente a metà.
«Esci e cancella» con una copia che non risponde: si aspetta una volta sola e lo si dice.
Dopo ogni interruzione: l'audio è ancora qui, byte per byte; non risulta salvato; riprovando su Drive c'è UN file, identico.
L'audio non passa mai intero in memoria; senza l'impronta di Drive, da qui non si toglie.
Drive finto in Python (sopravvive all'app chiusa), con le regole di Google: un caricamento multipart entra tutto o niente, un id già usato risponde 409."""
import base64, hashlib, os, sys
QUI = os.path.dirname(os.path.abspath(__file__)); pre = open(os.path.join(QUI, 'cambio_account.py'), encoding='utf-8').read().split('\nclass Caso:')
exec(pre[0]); exec('class Caso:' + pre[1].split('\nCASI = {}')[0])
import re
from comune import attesa
# i byte dell'audio passano in base64: come testo si rovinerebbero, e il confronto non varrebbe
GIS = GIS.replace("testo:await o.body.get('file').text()", "testo:await o.body.get('file').text(),b64:/^audio/.test(o.body.get('file').type)?btoa(Array.from(new Uint8Array(await o.body.get('file').arrayBuffer()),x=>String.fromCharCode(x)).join('')):''")
GIS = GIS.replace("return new Response(t,{status:st", "if(st===0) throw new TypeError('Failed to fetch'); if(st===-1) return new Promise(()=>{}); return new Response(t,{status:st")
assert 'b64' in GIS and 'st===-1' in GIS
class Audio:
    """Davanti al Drive finto: tiene gli audio coi loro byte e cade dove si chiede."""
    def __init__(s, sotto): s.sotto, s.f, s.n, s.dove, s.come, s.tagliato, s.appeso, s.senza_sha = sotto, {}, 0, '', 0, 0, 0, False
    def dati(s, i): x = s.f[i]; return {'id': i, 'name': x['name'], 'size': str(len(x['by'])), 'trashed': x['trashed'], **({} if s.senza_sha else {'sha256Checksum': hashlib.sha256(x['by']).hexdigest()})}
    def chiama(s, m, u, c):
        p = u.split('?')[0].split('/files')[-1].strip('/'); giu = lambda: (setattr(s, 'appeso', s.appeso + 1), [s.come, ''])[1]
        if p == 'generateIds': s.n += 1; return [200, json.dumps({'ids': ['ris%d' % s.n]})]
        if '/upload/' in u and '"b64":"' in c.replace(' ', '') and json.loads(c)['b64']:
            j = json.loads(c); by = base64.b64decode(j['b64']); i = p or j['meta'].get('id')
            if not i: s.n += 1; i = 'aud%d' % s.n
            if s.dove in ('inizio', 'metà', 'ultimo'): return giu()   # multipart: finché non è arrivato tutto Drive non tiene niente
            if not p and i in s.f: return [409, '{"error":{"message":"fileIdInUse"}}']
            if p and i not in s.f: return [404, '{}']
            s.f[i] = {'name': j['meta'].get('name', ''), 'by': by[:len(by) - s.tagliato] if s.tagliato > 0 else bytes(len(by)) if s.tagliato < 0 else by, 'trashed': False, 'v': s.f.get(i, {}).get('v', 0) + 1}
            return giu() if s.dove == 'risposta' else [200, json.dumps(s.dati(i))]
        if p in s.f: return [200, json.dumps(s.dati(p))]
        if re.fullmatch(r'(ris|aud)\d+', p): return [404, '{}']
        return s.sotto.chiama(m, u, c)
    def vivi(s): return [x for x in s.f.values() if not x['trashed']]
N = 3; BYTE = b''.join(bytes((k * 7 + j * 13) % 256 for j in range(5000)) for k in range(N))   # byte qualsiasi, non testo
METTI = """([id, n, piu]) => dbAudio().then(d => new Promise(ok => { const t = d.transaction(['reg', 'pezzi'], 'readwrite'); for (let k = 0; k < n; k++) t.objectStore('pezzi').put(new Blob([new Uint8Array(5000).map((_, j) => (k * 7 + j * 13) % 256)], { type: 'audio/mp4' }), id + '|' + String(k).padStart(6, '0'));
  t.objectStore('reg').put({ id, nome: 'Lezione 25/12/2026', tipo: 'audio/mp4', n, quando: '2026-12-25T08:00:00Z', ...piu }, id); t.oncomplete = () => { d.close(); ok(); }; }))"""
QUI_ORA = "id => dbAudio().then(d => new Promise(ok => { const t = d.transaction(['reg', 'pezzi']), r = t.objectStore('reg').get(id), z = t.objectStore('pezzi').getAll(IDBKeyRange.bound(id + '|', id + '|~')); t.oncomplete = async () => { d.close(); ok([r.result || null, Array.from(new Uint8Array(await new Blob(z.result).arrayBuffer()), x => x.toString(16).padStart(2, '0')).join('')]); }; }))"
SOLO_QUI = "() => Privacy.conProteggi().then(() => Proteggi.soloQui()).then(x => x.audio)"
class Prova(Caso):
    def __init__(s, b):
        super().__init__(b); s.d = Audio(s.due['uno']); s.due['uno'] = s.d; s.entra('uno'); s.quieta()
    def quieta(s): s.a.wait_for_function(FERMO, timeout=20000); s.a.evaluate("() => Privacy.conProteggi().then(() => Proteggi.inCorso)")
    def manda(s): s.a.evaluate("() => Privacy.conProteggi().then(() => Proteggi.caricaAudio())")
    def qui(s, i='reg-1'): r, h = s.a.evaluate(QUI_ORA, i); return r, bytes.fromhex(h)
    def riapri(s): s.a.reload(); s.pronta(s.a); s.entra('uno'); s.quieta()
    def chiudi(s, t): ok(not s.errori, t + ': nessun errore di pagina %s' % s.errori[:2]); s.c.close()
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for dove in ('inizio', 'metà', 'ultimo', 'risposta'):
        for come, nome in ((0, 'cade la rete'), (-1, 'app chiusa')):
            s = Prova(b); t = '%s, %s' % (dove, nome); s.a.evaluate(METTI, ['reg-1', N, {}]); s.d.dove, s.d.come = dove, come
            if come == 0: s.manda()
            else:
                s.a.evaluate("() => { void Privacy.conProteggi().then(() => Proteggi.caricaAudio()); }")
                for _ in range(100):
                    if s.d.appeso: break
                    s.a.evaluate("() => new Promise(r => setTimeout(r, 50))")
            ok(s.d.appeso == 1, t + ': interrotto lì (%d)' % s.d.appeso); r, by = s.qui(); ok(by == BYTE, t + ': l’audio è ancora qui, intero (%d byte)' % len(by)); ok(s.a.evaluate(SOLO_QUI) == 1, t + ': non risulta salvato')
            s.d.dove = ''
            if come: s.riapri()
            s.manda(); s.manda(); v = s.d.vivi(); ok(len(v) == 1, t + ': riprovando, un file solo su Drive (%d)' % len(v)); ok(all(x['by'] == BYTE for x in v), t + ': identico, byte per byte'); ok(s.a.evaluate(SOLO_QUI) == 0 and s.qui()[1] == BYTE, t + ': ora risulta salvato, e qui c’è ancora'); s.chiudi(t)
    s = Prova(b); s.a.evaluate(METTI, ['reg-1', N, {}]); s.d.tagliato = 700; s.manda(); ok(s.a.evaluate(SOLO_QUI) == 1, 'arrivato più corto: non risulta salvato'); s.d.tagliato = 0; s.manda(); ok([x['by'] == BYTE for x in s.d.vivi()] == [True] and s.a.evaluate(SOLO_QUI) == 0, 'e si rifà sullo stesso file'); s.chiudi('corto')
    s = Prova(b); s.a.evaluate(METTI, ['reg-1', N, {}]); s.d.tagliato = -1; s.manda(); ok(s.a.evaluate(SOLO_QUI) == 1, 'stessa misura ma byte diversi: non risulta salvato'); s.d.tagliato = 0; s.manda(); ok([x['by'] == BYTE for x in s.d.vivi()] == [True] and s.a.evaluate(SOLO_QUI) == 0, 'e si rifà sullo stesso file'); s.chiudi('diverso')
    s = Prova(b); s.a.evaluate(METTI, ['reg-1', N, {}]); s.d.dove, s.d.come = 'risposta', 0; s.manda(); s.d.dove = ''; [x.update(trashed=True) for x in s.d.f.values()]; s.manda(); ok(len(s.d.vivi()) == 1 and s.a.evaluate(SOLO_QUI) == 0, 'risposta persa e file nel cestino: se ne fa uno nuovo (%d)' % len(s.d.vivi())); s.manda(); ok(len(s.d.f) == 2, 'e uno solo'); s.chiudi('cestino')
    s = Prova(b); s.a.evaluate(METTI, ['reg-1', N, {}]); s.d.senza_sha = True; s.manda(); s.manda(); ok(len(s.d.vivi()) == 1 and s.a.evaluate(SOLO_QUI) == 0, 'Drive senza impronta: vale la misura'); s.chiudi('senza impronta')
    s = Prova(b); s.a.evaluate(METTI, ['reg-1', N, {}]); p2 = s.apri(); p2.evaluate("() => { __chi = 'uno'; }"); p2.wait_for_function(FERMO, timeout=20000); s.a.evaluate("() => { window.__p = Privacy.conProteggi().then(() => Proteggi.caricaAudio()); }"); p2.evaluate("() => Privacy.conProteggi().then(() => Proteggi.caricaAudio())"); s.a.evaluate('() => __p'); s.manda(); ok(len(s.d.vivi()) == 1, 'due finestre insieme: un file solo (%d)' % len(s.d.vivi())); s.chiudi('due finestre')
    # R3 (sì dell'utente): dopo «Aggiungi» l'audio resta qui finché la copia non è confermata, poi si toglie da solo
    AGGIUNTA = "id => caricaChunk('lezioni-audio.js', () => typeof Registrazioni !== 'undefined').then(() => Registrazioni.aggiunta(id))"
    IMP = "v => Stato.salva({ ...imp(), audioSuDrive: v })"
    s = Prova(b); s.a.evaluate(METTI, ['reg-1', N, {}]); s.d.dove, s.d.come = 'metà', 0; s.a.evaluate(AGGIUNTA, 'reg-1')
    r, by = s.qui(); ok(bool(r) and by == BYTE and s.a.evaluate(SOLO_QUI) == 1, 'aggiunta e copia fallita: l’audio resta, e conta come solo qui')
    s.d.dove = ''; s.manda(); r, by = s.qui(); ok(r is None and by == b'' and [x['by'] == BYTE for x in s.d.vivi()] == [True], 'copia confermata: qui si toglie da solo, su Drive è identico'); s.chiudi('aggiunta')
    s = Prova(b); s.a.evaluate(METTI, ['reg-1', N, {}]); s.d.tagliato = -1; s.a.evaluate(AGGIUNTA, 'reg-1'); ok(s.qui()[1] == BYTE, 'aggiunta e byte diversi su Drive: qui non si toglie'); s.chiudi('aggiunta diversa')
    # Drive non dà l'impronta: la segna copiata, ma dopo «Aggiungi» da qui non si toglie, e non si rimanda a ogni giro. Quando l'impronta c'è, si toglie
    s = Prova(b); s.a.evaluate(METTI, ['reg-1', N, {}]); s.d.senza_sha = True; s.a.evaluate(AGGIUNTA, 'reg-1'); s.manda(); r, by = s.qui(); v = s.d.vivi()
    ok(by == BYTE and r['mis'] == len(BYTE) and len(v) == 1 and v[0]['v'] == 1, 'aggiunta, Drive senza impronta: resta qui, copiata una volta sola (%d file, %d invii)' % (len(v), v[0]['v'] if v else 0)); s.d.senza_sha = False; s.manda(); ok(s.qui()[0] is None and s.d.vivi()[0]['v'] == 1, 'poi l’impronta c’è: si toglie, senza rimandarla'); s.chiudi('senza impronta')
    # 25/12 (B): l'audio intero non passa mai in memoria (su iPhone l'app poteva chiudersi, e la copia riparte a ogni apertura). 12 MB, a pezzi da 200 KB
    s = Prova(b); s.a.evaluate("""async () => { window.__max = 0; const v = n => { __max = Math.max(__max, n || 0); }; const a = Blob.prototype.arrayBuffer; Blob.prototype.arrayBuffer = function () { v(this.size); return a.call(this); }; const g = crypto.subtle.digest.bind(crypto.subtle); crypto.subtle.digest = (x, d) => { v(d.byteLength); return g(x, d); };
      const h = Response.prototype.arrayBuffer; Response.prototype.arrayBuffer = async function () { const b = await h.call(this); v(b.byteLength); return b; };
      const D = await dbAudio(); await new Promise(ok => { const t = D.transaction(['reg', 'pezzi'], 'readwrite'); for (let k = 0; k < 60; k++) t.objectStore('pezzi').put(new Blob([new Uint8Array(200000).map((_, j) => (k * 7 + j * 13) % 256)], { type: 'audio/mp4' }), 'reg-1|' + String(k).padStart(6, '0')); t.objectStore('reg').put({ id: 'reg-1', nome: 'Lunga', tipo: 'audio/mp4', n: 60, quando: '2026-12-25T08:00:00Z' }, 'reg-1'); t.oncomplete = () => { D.close(); ok(); }; });
      window.__su = 0; Drive.per = () => ({ sottocartella: async () => 'c', carica: async (n, c, b) => { __su++; window.__b = b; return 'x'; }, api: async p => p === 'files/generateIds' ? { ids: ['x'] } : window.__b ? { size: String(__b.size), sha256Checksum: __sha } : (() => { throw new Error('Drive 404'); })() }); }""")
    tanti = b''.join((bytes((k * 7 + j * 13) % 256 for j in range(256)) * 782)[:200000] for k in range(60)); s.a.evaluate('x => { window.__sha = x; }', hashlib.sha256(tanti).hexdigest())
    n = s.a.evaluate("() => Proteggi.caricaAudio()"); m = s.a.evaluate('() => [__max, __su]'); r = s.a.evaluate("() => dbAudio().then(d => new Promise(ok => { const q = d.transaction('reg').objectStore('reg').get('reg-1'); q.onsuccess = () => { d.close(); ok(q.result); }; }))")
    ok(n == 1 and m[1] == 1 and r['mis'] == 12000000, 'registrazione da 12 MB: copiata e confrontata (%s, %s)' % (n, r.get('mis'))); ok(m[0] < 1000000, 'e in memoria mai più di un pezzo (%d byte)' % m[0]); s.chiudi('memoria')
    s = Prova(b); s.a.evaluate(METTI, ['reg-1', N, {}]); s.d.dove = 'inizio'; s.a.evaluate(AGGIUNTA, 'reg-1'); s.d.dove = ''; s.a.evaluate(IMP, False); s.manda()
    ok(s.qui()[1] == BYTE and not s.d.vivi(), 'caricamento spento mentre aspetta: resta qui e non parte'); s.a.evaluate(IMP, True); s.manda(); ok(s.qui()[0] is None and len(s.d.vivi()) == 1, 'riacceso: parte e poi si toglie'); s.chiudi('spento')
    s = Prova(b); s.a.evaluate(IMP, False); s.a.evaluate(METTI, ['reg-1', N, {}]); s.a.evaluate(AGGIUNTA, 'reg-1'); ok(s.qui()[0] is None and not s.d.vivi(), 'caricamento già spento: come oggi, si toglie subito'); s.chiudi('già spento')
    s = Prova(b); s.a.evaluate(METTI, ['reg-1', N, {}]); s.a.evaluate(METTI, ['reg-2', N, {}]); s.d.dove = 'inizio'; s.a.evaluate(AGGIUNTA, 'reg-1'); s.a.evaluate(AGGIUNTA, 'reg-2'); ok(s.a.evaluate(SOLO_QUI) == 2, 'due che aspettano: tutte e due contano come solo qui')
    s.d.dove = ''; s.manda(); ok(s.qui()[0] is None and s.qui('reg-2')[0] is None and [x['by'] == BYTE for x in s.d.vivi()] == [True, True], 'due che aspettano: due file identici, e qui niente'); s.chiudi('due')
    # Drive scollegato mentre aspetta: la pagina riparte senza accesso, poi UNO rientra
    s = Prova(b); s.a.evaluate(METTI, ['reg-1', N, {}]); s.d.dove = 'inizio'; s.a.evaluate(AGGIUNTA, 'reg-1'); s.d.dove = ''; s.a.evaluate('() => Drive.logout()'); s.manda(); ok(s.qui()[1] == BYTE, 'Drive scollegato mentre aspetta: l’audio resta')
    s.entra('uno'); s.quieta(); s.manda(); ok(s.qui()[0] is None and len(s.d.vivi()) == 1, 'ricollegato: un file, poi qui si toglie'); s.chiudi('scollegato')
    # «Butta» mentre l'audio si sta copiando: da qui sparisce subito, senza aspettare la copia (prima la riga restava muta, fino a minuti). La copia arriva intera o non arriva, e la registrazione non ricompare
    for come, nome in ((0, 'fallisce'), (1, 'riesce'), (2, 'è appena arrivata su Drive')):
        s = Prova(b); s.a.evaluate(METTI, ['reg-1', N, {'app': 'Sinapsi'}]); s.a.evaluate(METTI, ['reg-2', N, {'app': 'Midollo'}]); s.a.evaluate("() => caricaChunk('lezioni-audio.js', () => typeof Lezioni !== 'undefined').then(() => { void lezioneAudioUI({ titolo: '', step: '', testo: '' }, () => {}); })"); s.a.locator('.dialogo button', has_text='Registrazioni salvate (2)').click(); s.a.locator('.reg-riga').first.wait_for()
        s.a.evaluate("dopo => { const v = window.fetch; window.__apri = null; window.fetch = async (u, o = {}) => { if (!window.__apri && /^audio/.test(o.body?.get?.('file')?.type || '')) { const x = dopo ? await v(u, o) : null; await new Promise(r => { __apri = r; }); if (x) return x; } return v(u, o); }; window.__p = Proteggi.caricaAudio(); }", come == 2); s.a.wait_for_function('() => window.__apri')
        prima = [x for x in ('reg-1', 'reg-2') if s.qui(x)[0].get('drive')]; ok(prima == ['reg-1'], '«Butta», la copia %s: si stava copiando la prima %s' % (nome, prima)); s.d.dove, s.d.come = ('' if come else 'metà'), 0
        s.a.locator('.reg-riga', has_text='Sinapsi').get_by_role('button', name='Butta').click(); s.a.locator('dialog .dialogo').last.get_by_role('button', name='Butta').click(); ok(attesa(lambda: s.a.wait_for_function("() => document.querySelectorAll('.reg-riga').length === 1", timeout=3000)), '«Butta» durante la copia che %s: la riga sparisce subito' % nome)
        ok(s.qui()[0] is None and s.qui()[1] == b'' and s.qui('reg-2')[1] == BYTE, '«Butta», la copia %s: tolta solo quella' % nome); s.a.evaluate('() => { __apri(); return __p; }'); s.d.dove = ''; s.manda(); ok(s.qui()[0] is None, '«Butta», la copia %s: non ricompare' % nome)
        ok([x['by'] == BYTE for x in s.d.vivi()] == [True] * (1 + (come > 0)) and s.a.evaluate(SOLO_QUI) == 0, '«Butta», la copia %s: su Drive niente a metà, e l’altra è salvata (%d file)' % (nome, len(s.d.vivi()))); s.chiudi('butta ' + nome)
    # buttata quella in coda, mentre si copia la prima: non parte proprio
    s = Prova(b); [s.a.evaluate(METTI, [i, N, {'app': n}]) for i, n in (('reg-1', 'Sinapsi'), ('reg-2', 'Midollo'))]; s.a.evaluate("() => { const v = window.fetch; window.__apri = null; window.fetch = async (u, o = {}) => { if (!window.__apri && /^audio/.test(o.body?.get?.('file')?.type || '')) await new Promise(r => { __apri = r; }); return v(u, o); }; window.__p = Proteggi.caricaAudio(); }"); s.a.wait_for_function('() => window.__apri')
    ok(s.a.evaluate("() => Proteggi.togli('reg-2')") is True, '«Butta» su quella in coda'); s.a.evaluate('() => { __apri(); return __p; }'); s.manda(); ok([x['by'] == BYTE for x in s.d.vivi()] == [True] and s.qui('reg-2')[0] is None and s.d.n == 1, '«Butta» su quella in coda: su Drive va solo l’altra, e non si riserva niente per lei (%d)' % s.d.n); s.chiudi('coda')
    # uscita e cambio di account: chi aspetta è solo qui
    s = Prova(b); s.a.evaluate(METTI, ['reg-1', N, {}]); s.d.dove = 'inizio'; s.a.evaluate(AGGIUNTA, 'reg-1'); s.a.evaluate("() => { void Privacy.esci(true); }"); s.a.locator('.dialogo', has_text='1 registrazione audio').wait_for(timeout=20000); ok(s.qui()[1] == BYTE, '«Esci e cancella» con una che aspetta: chiede prima, e non ha cancellato'); s.chiudi('esci')
    s = Prova(b); s.a.evaluate(METTI, ['reg-1', N, {}]); s.d.dove = 'inizio'; s.a.evaluate(AGGIUNTA, 'reg-1'); s.entra('due'); r, by = s.qui(); ok(by == BYTE and 'reg' not in ' '.join(s.due['due'].f) and s.a.evaluate('() => Drive.stato.email') != 'due@example.com', 'cambio di account con una che aspetta: DUE non entra e l’audio resta'); s.chiudi('cambio')
    # «Esci e cancella» con una copia che non risponde (D, 25/12: 242 s invece di 121): si aspetta quella in corso e basta, non si ricomincia da capo; intanto si vede perché si aspetta.
    # Il limite di tempo dell'app (120 s) qui è 4 s; la rete finta lo rispetta, come quella vera
    LIMITE = "() => { const t = AbortSignal.timeout.bind(AbortSignal); AbortSignal.timeout = ms => t(ms >= 12e4 ? 4000 : ms); const v = window.fetch; window.fetch = (u, o = {}) => o.signal ? Promise.race([v(u, o), new Promise((_, no) => o.signal.addEventListener('abort', () => no(o.signal.reason)))]) : v(u, o); }"
    ATTESA_DRIVE = "() => [...document.querySelectorAll('.avviso')].filter(x => x.textContent.includes('Aspetto la copia su Drive…')).length"
    for altra in (False, True):   # con un'altra registrazione che il giro automatico salta (in attesa dopo due chiusure dell'app): quella si prova, una volta
        t = 'esci con la copia appesa' + (', e una in attesa' if altra else ''); s = Prova(b); s.a.evaluate(LIMITE); s.a.evaluate(METTI, ['reg-1', N, {}])
        if altra: s.a.evaluate(METTI, ['reg-2', N, {}]); s.a.evaluate("() => localStorage.setItem('imc-audio-prova', JSON.stringify({ 'reg-2': { v: 2, t: Date.now() } }))")
        s.d.dove, s.d.come = 'metà', -1; s.a.evaluate("() => { void Privacy.conProteggi().then(() => Proteggi.caricaAudio()); }")
        for _ in range(100):
            if s.d.appeso: break
            s.a.evaluate("() => new Promise(r => setTimeout(r, 50))")
        if altra: s.d.dove = ''
        s.a.evaluate("() => { void Privacy.esci(true); }"); detto = attesa(lambda: s.a.wait_for_function(ATTESA_DRIVE, timeout=3500))
        if not attesa(lambda: s.a.locator('.dialogo', has_text='1 registrazione audio').wait_for(timeout=15000)): ok(False, t + ': la domanda su ciò che è solo qui (invii appesi %d)' % s.d.appeso); s.c.close(); continue
        ok(s.d.appeso == 1, t + ': la copia scaduta non si ricomincia (%d invii appesi)' % s.d.appeso); ok(detto, t + ': mentre aspetta lo dice'); ok(s.a.evaluate(ATTESA_DRIVE) == 0, t + ': con la domanda aperta l’avviso non c’è più')
        ok(s.qui()[1] == BYTE and len(s.d.vivi()) == altra, t + ': l’audio è ancora qui%s' % (', e l’altra è arrivata su Drive (%d)' % len(s.d.vivi()) if altra else '')); s.chiudi(t)
    b.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\nFALLITI: %d' % len(err)); sys.exit(1 if err else 0)
