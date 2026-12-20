"use strict";
const Artefatto = (() => {
    let scaricatore = null;
    function prendiScaricatore() {
        const c = claudeRuntime();
        if (!c)
            return Promise.resolve(null);
        return scaricatore || (scaricatore = Promise.race([
            c.use('downloads').then(d => (d && typeof d.save === 'function' ? d : null)),
            new Promise(ok => setTimeout(() => ok(null), 15000)),
        ]).catch(() => null));
    }
    const rifiutato = (e) => /declin|cancel|abort|denied/i.test(String(e?.code
        || e?.message || e));
    if (typeof HTMLAnchorElement !== 'undefined')
        installaDownload();
    function installaDownload() {
        const clickOriginale = HTMLAnchorElement.prototype.click;
        HTMLAnchorElement.prototype.click = function () {
            const nome = this.getAttribute('download'), href = this.href || '';
            if (nome === null || !/^(blob|data):/.test(href) || !claudeRuntime()) {
                clickOriginale.call(this);
                return;
            }
            const dati = fetch(href).then(r => r.blob());
            void (async () => {
                const d = await prendiScaricatore();
                if (!d) {
                    avviso('Qui non si possono scaricare file: apri l’app dal sito per salvarlo.', 6000);
                    return;
                }
                await d.save({ filename: nome || 'file', data: await dati });
            })().catch(e => { if (!rifiutato(e))
                avviso('Download non riuscito: ' + String(e?.message || e).slice(0, 120), 6000); });
        };
    }
    const KM = 'imc-motore-claude', LIVELLI = ['quick', 'default', 'complex'];
    const NOME = { quick: 'Veloce', default: 'Standard', complex: 'Avanzato' };
    const AUTO = { modo: 'auto', genera: 'default', revisione: 'default', rapide: 'quick', paralleli: 2 };
    const MAX_BYTE = 250000;
    const livello = (x, d) => LIVELLI.includes(x) ? x : d;
    function scelte() {
        let j = {};
        try {
            j = JSON.parse(localStorage.getItem(KM) || '{}') || {};
        }
        catch (_) { }
        if (j.modo !== 'manuale')
            return { ...AUTO };
        const p = Math.round(Number(j.paralleli));
        return { modo: 'manuale', genera: livello(j.genera, AUTO.genera), revisione: livello(j.revisione, AUTO.revisione), rapide: livello(j.rapide, AUTO.rapide),
            paralleli: p >= 1 && p <= 4 ? p : AUTO.paralleli };
    }
    function salvaScelte(x) {
        try {
            localStorage.setItem(KM, JSON.stringify({ ...scelte(), ...x }));
        }
        catch (_) { }
        pompa();
        return scelte();
    }
    function livelloDi(ruolo, o, s = scelte()) {
        if (LIVELLI.includes(o.livello))
            return o.livello;
        if (o.evita || ruolo === 'revisiona')
            return s.revisione;
        return ruolo === 'veloce' || ruolo === 'micro' ? s.rapide : s.genera;
    }
    function blobDa(u) {
        const m = /^data:([^;,]+)?(;base64)?,([\s\S]*)$/.exec(u);
        if (!m)
            return null;
        try {
            const b = m[2] ? atob(m[3]) : decodeURIComponent(m[3]), a = new Uint8Array(b.length);
            for (let i = 0; i < b.length; i++)
                a[i] = b.charCodeAt(i);
            return new Blob([a], { type: m[1] || 'image/png' });
        }
        catch (_) {
            return null;
        }
    }
    function componi(msgs, comeJson, schema) {
        const sistema = [], turni = [], immagini = [];
        for (const m of msgs) {
            let t = '';
            if (Array.isArray(m.content))
                for (const c of m.content) {
                    if (c && c.type === 'image_url') {
                        const u = typeof c.image_url === 'string' ? c.image_url : String(c.image_url && c.image_url.url || ''), b = blobDa(u);
                        if (b)
                            immagini.push(b);
                    }
                    else if (c && typeof c.text === 'string')
                        t += (t ? '\n' : '') + c.text;
                }
            else
                t = String(m.content == null ? '' : m.content);
            if (m.role === 'system') {
                if (t)
                    sistema.push(t);
                continue;
            }
            const role = m.role === 'assistant' ? 'assistant' : 'user', ult = turni[turni.length - 1];
            if (ult && ult.role === role)
                ult.content += '\n\n' + t;
            else
                turni.push({ role, content: t });
        }
        if (!turni.length || turni[0].role !== 'user')
            turni.unshift({ role: 'user', content: '' });
        if (sistema.length)
            turni[0].content = 'ISTRUZIONI:\n' + sistema.join('\n\n') + (turni[0].content ? '\n\n' + turni[0].content : '');
        if (turni[turni.length - 1].role !== 'user')
            turni.push({ role: 'user', content: 'Continua.' });
        if (comeJson)
            turni[turni.length - 1].content += '\n\nRispondi solo con JSON valido, senza testo prima o dopo e senza blocchi di codice.'
                + (schema ? ' Forma richiesta (JSON Schema): ' + JSON.stringify(schema) : '');
        let accorciato = false;
        const byte = () => new TextEncoder().encode(JSON.stringify(turni)).length;
        for (let n = byte(); n > MAX_BYTE; n = byte()) {
            const lungo = turni.reduce((a, b) => b.content.length > a.content.length ? b : a), via = Math.ceil((n - MAX_BYTE) / 2) + 200;
            if (lungo.content.length <= via + 2000)
                break;
            lungo.content = lungo.content.slice(0, lungo.content.length - via) + '\n[…testo accorciato per il limite della richiesta]';
            accorciato = true;
        }
        return { turni, immagini, accorciato };
    }
    let inVolo = 0, pausaFino = 0;
    const coda = [];
    function pompa() {
        const lim = scelte().paralleli;
        while (inVolo < lim && coda.length && Date.now() >= pausaFino) {
            inVolo++;
            coda.shift()();
        }
        if (coda.length && Date.now() < pausaFino)
            setTimeout(pompa, pausaFino - Date.now() + 50);
    }
    async function conPosto(fn) {
        await new Promise(ok => { coda.push(ok); pompa(); });
        try {
            return await fn();
        }
        finally {
            inVolo--;
            pompa();
        }
    }
    let motore = null;
    function prendiMotore() {
        const c = claudeRuntime();
        if (!c)
            return Promise.resolve(null);
        return motore || (motore = c.use('sample').then(f => (typeof f === 'function' ? f : null), () => null));
    }
    const errore = (msg, extra = {}) => Object.assign(new Error(msg), extra);
    const stato = { chiamate: 0, errori: 0, ultimo: '', ms: 0 };
    async function chiama(f, turni, o) {
        for (let giro = 0;; giro++) {
            try {
                return await conPosto(() => f(turni, o));
            }
            catch (e) {
                const x = (e || {}), cod = String(x.code || '');
                stato.errori++;
                if (cod === 'upstream_error' && giro === 0)
                    continue;
                if (cod === 'rate_limited' && x.reason === 'usage_limit')
                    throw errore('Claude: hai raggiunto il limite di utilizzo del tuo piano. Riprova più tardi.', { stato: 429, riprovaIl: Date.now() + 30 * 60e3 });
                if (cod === 'rate_limited') {
                    pausaFino = Date.now() + 20e3;
                    setTimeout(pompa, 20050);
                    throw errore('Claude: troppe richieste ravvicinate, riprovo tra poco.', { stato: 429, transitorio: true, riprovaIl: pausaFino });
                }
                if (['not_granted', 'sampling_disabled', 'not_declared', 'capability_disabled'].includes(cod))
                    throw errore('Claude non è autorizzato in questa pagina: tocca «Consenti» quando il visore lo chiede.', { stato: 403 });
                throw errore('Claude: ' + String(x.message || cod || e).slice(0, 160), { stato: 500, transitorio: cod === 'upstream_error', riprovaIl: Date.now() + 30e3 });
            }
        }
    }
    async function invia(msgs, ruolo, o, comeJson, json) {
        const f = await prendiMotore();
        if (!f)
            throw errore('Claude non è disponibile in questa pagina.', { stato: 403 });
        const { turni, immagini, accorciato } = componi(msgs, comeJson, o.schema);
        if (accorciato && o.tronca === false)
            throw errore('Testo troppo lungo per una richiesta a Claude.', { stato: 413 });
        const s = scelte(), opz = { modelTier: livelloDi(ruolo, o, s), cache: !o.rifatta, onText: o.onText };
        if (immagini.length)
            opz.images = immagini.slice(0, 8);
        const t0 = Date.now();
        let r = await chiama(f, turni, opz), testo = String(r.text || '').trim();
        const pulito = (t) => t.replace(/^```(?:json)?\s*|\s*```$/g, '');
        let j;
        if (comeJson) {
            try {
                j = json(pulito(testo));
            }
            catch (_) {
                r = await chiama(f, turni.concat([{ role: 'assistant', content: testo.slice(0, 4000) }, { role: 'user', content: 'Il JSON non era valido. Riscrivilo identico ma valido, solo JSON.' }]), { ...opz, cache: false, images: undefined });
                testo = String(r.text || '').trim();
                try {
                    j = json(pulito(testo));
                }
                catch (_) {
                    throw errore('Claude ha risposto con un JSON illeggibile' + (r.truncated ? ' (risposta troncata)' : '') + '.', { stato: 500, transitorio: true, riprovaIl: Date.now() + 2e3 });
                }
            }
        }
        if (!testo)
            throw errore('risposta vuota', { stato: 500, transitorio: true, riprovaIl: Date.now() + 5e3 });
        const liv = livello(r.modelTierApplied, opz.modelTier);
        stato.chiamate++;
        stato.ms = Date.now() - t0;
        stato.ultimo = r.modelApplied ? String(r.modelApplied) : 'livello ' + NOME[liv];
        const out = { testo, prov: 'claude',
            modello: r.modelApplied ? String(r.modelApplied) : 'Claude · ' + NOME[liv],
            uso: { in: Math.ceil(JSON.stringify(turni).length / 4), out: Math.ceil(testo.length / 4) } };
        if (comeJson)
            out.j = j;
        return out;
    }
    function pannello() {
        const corpo = h('div'), esito = h('div.tenue.piccolo', { 'aria-live': 'polite' });
        const scegli = (etichetta, valori, att, salva) => riga(etichetta, h('select', { 'aria-label': etichetta, onchange: (e) => { salva(e.target.value); disegna(); } }, ...valori.map(([v, t]) => h('option', { value: v, selected: v === att }, t))));
        const livelli = LIVELLI.map(l => [l, NOME[l]]);
        function disegna() {
            const s = scelte();
            corpo.replaceChildren(scegli('Modalità', [['auto', 'Automatica'], ['manuale', 'Manuale']], s.modo, v => salvaScelte({ modo: v === 'manuale' ? 'manuale' : 'auto' })), ...(s.modo === 'auto' ? [h('div.tenue.piccolo', null, 'Standard per quiz, spiegazioni e revisioni; Veloce per le risposte brevi; 2 lavori insieme.')] : [
                scegli('Quiz e spiegazioni', livelli, s.genera, v => salvaScelte({ genera: livello(v, AUTO.genera) })),
                scegli('Revisione dei quiz', livelli, s.revisione, v => salvaScelte({ revisione: livello(v, AUTO.revisione) })),
                scegli('Risposte brevi', livelli, s.rapide, v => salvaScelte({ rapide: livello(v, AUTO.rapide) })),
                scegli('Lavori in parallelo', ['1', '2', '3', '4'].map(n => [n, n]), String(s.paralleli), v => salvaScelte({ paralleli: Number(v) })),
                h('div.tenue.piccolo', null, s.paralleli >= 3 ? 'Con 3 o più lavori, le domande in dubbio passano a 3 giudici (livello Avanzato): con 2 voti su 3 tornano pronte.'
                    : 'Da 3 lavori in su, 3 giudici votano le domande in dubbio.')
            ]), h('div.tenue.piccolo', null, stato.chiamate ? 'In questa visita: ' + stato.chiamate + (stato.chiamate === 1 ? ' risposta' : ' risposte') + ', ultima con ' + stato.ultimo + ' in ' + (stato.ms / 1000).toFixed(1).replace('.', ',') + ' s.' : 'Nessuna risposta ancora in questa visita.'));
        }
        const prova = async (ev) => {
            const b = ev.currentTarget;
            b.disabled = true;
            esito.textContent = '… prova in corso';
            try {
                const x = await invia([{ role: 'user', content: 'Rispondi solo: ok' }], 'micro', { rifatta: true }, false, JSON.parse);
                esito.textContent = x.testo ? 'Claude risponde (' + stato.ultimo + ').' : '';
                disegna();
            }
            catch (e) {
                esito.textContent = e instanceof Error ? e.message : String(e);
            }
            finally {
                b.disabled = false;
            }
        };
        disegna();
        return h('details.chiave-ai.chiave-claude.motore-claude', { open: true }, h('summary', null, 'Motore AI: Claude'), h('div.tenue.piccolo', null, 'Dentro Claude l’app usa il tuo piano Claude: niente chiavi e niente costi a parte. Il visore chiede il permesso al primo uso.'), corpo, h('div.bottoni', null, h('button.btn.neutro', { onclick: prova, 'aria-label': 'Prova il motore Claude' }, 'Prova')), esito);
    }
    const PACCHI = 64, TETTO = 250000, KR = 'imc-nuvola-rec', CAPIENZA = 100e6;
    const nuvola = { stato: 'spenta', ultimo: 0, migrati: 0, messaggio: '' };
    const hash = (id, m) => { let x = 0; for (let i = 0; i < id.length; i++)
        x = (Math.imul(x, m) + id.charCodeAt(i)) >>> 0; return x; };
    const paccoDi = (id) => 'p' + (hash(id, 31) % PACCHI);
    const grandeDi = (id) => 'g' + hash(id, 31).toString(36) + hash(id, 131).toString(36);
    function documentiGrandi(x) {
        const g = grandeDi(x.id), testo = JSON.stringify(x);
        const pezzi = [];
        let i = 0;
        const passo = TETTO - 1000;
        while (i < testo.length) {
            let t = testo.slice(i, i + passo);
            while (JSON.stringify(t).length > TETTO - 400)
                t = t.slice(0, Math.floor(t.length * 0.8));
            pezzi.push(t);
            i += t.length;
        }
        return pezzi.map((t, k) => [g + '-' + k, { v: 1, z: { id: x.id, u: x.updatedAt || 0, k, n: pezzi.length, s: t } }]);
    }
    const valido = (r) => !!r && typeof r.id === 'string' && typeof r.type === 'string';
    const conTempo = (p, ms) => Promise.race([p, new Promise(ok => setTimeout(() => ok(null), ms))]).catch(() => null);
    let spazio = null;
    function prendiSpazio() {
        const c = claudeRuntime();
        if (!c)
            return Promise.resolve(null);
        return spazio || (spazio = (async () => {
            const [db, utente] = await Promise.all([conTempo(c.use('db'), 20e3), conTempo(c.use('user'), 20e3)]);
            const id = db && utente ? await conTempo(utente.id(), 20e3) : null;
            return db && utente && id ? { db, coll: 'data/users/' + id, utente } : null;
        })());
    }
    async function scrivi(ref, corpo) {
        try {
            await ref.set(corpo);
        }
        catch (e) {
            const c = String(e?.code || '');
            if (c !== 'resource_exhausted' && c !== 'unavailable')
                throw e;
            await new Promise(ok => setTimeout(ok, c === 'unavailable' ? 1000 + Math.random() * 1000 : 4000));
            await ref.set(corpo);
        }
    }
    let inCorso = false, ancora = false, timer = 0;
    const segna = (s, m = '') => { nuvola.stato = s; nuvola.messaggio = m; if (typeof Drive !== 'undefined')
        Drive.cambia(s === 'ok' ? 'ok' : s === 'incorso' ? 'incorso' : s === 'errore' ? 'errore' : 'attesa', m); };
    async function sincronizza() {
        if (inCorso) {
            ancora = true;
            return;
        }
        inCorso = true;
        try {
            const sp = await prendiSpazio();
            if (!sp) {
                segna('assente', 'Copia nella tua area di Claude non disponibile qui: i dati restano su questo dispositivo.');
                return;
            }
            segna('incorso');
            const r = sp.db.collection(sp.coll), snap = await r.get(), remoti = new Map(), agg = new Map();
            const grandi = new Map(), pezzi = new Map();
            const prendi = (x) => { const y = agg.get(x.id); if (!y || (x.updatedAt || 0) > (y.updatedAt || 0))
                agg.set(x.id, x); };
            for (const d of snap.docs) {
                const c = d.data(), o = c?.r, z = c?.z;
                if (z && typeof z.id === 'string') {
                    pezzi.set(z.id, (pezzi.get(z.id) || []).concat(z));
                    grandi.set(z.id, (grandi.get(z.id) || []).concat(d.id));
                }
                else if (o && typeof o === 'object') {
                    remoti.set(d.id, o);
                    for (const k in o)
                        if (valido(o[k]))
                            prendi(o[k]);
                }
            }
            for (const l of pezzi.values()) {
                const u = Math.max(...l.map(x => x.u)), v = l.filter(x => x.u === u).sort((a, b) => a.k - b.k);
                if (v.length && v.length === v[0].n && v.every((x, i) => x.k === i))
                    try {
                        const x = JSON.parse(v.map(y => y.s).join(''));
                        if (valido(x))
                            prendi(x);
                    }
                    catch (_) { }
            }
            const esterni = Array.from(agg.values());
            let daRec = 0;
            const migrata = (() => { try {
                return !!localStorage.getItem(KR);
            }
            catch (_) {
                return true;
            } })();
            if (!migrata && await sp.utente.isOwner()) {
                const q = await sp.db.collection('rec').get().catch(() => null);
                if (q && !q.metadata.fromCache) {
                    const v = q.docs.map(d => d.data()).filter(valido);
                    esterni.push(...v);
                    daRec = v.length + 1;
                }
            }
            const v = esterni.map(x => JSON.parse(JSON.stringify(x)));
            if (v.length)
                if (daRec || !nuvola.ultimo)
                    await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined').then(() => Riepilogo.unisci(v, 'Dalla copia di Claude'), () => Stato.unisci(v));
                else
                    Stato.unisci(v);
            if (snap.metadata.fromCache) {
                segna('attesa', 'Copia di Claude non confermata: riprovo alla prossima modifica.');
                return;
            }
            const miei = Stato.esporta(), locali = new Map(miei.map(x => [x.id, x])), sporchi = new Set();
            for (const x of miei) {
                const y = agg.get(x.id);
                if (!y || (x.updatedAt || 0) > (y.updatedAt || 0) || (x.type === 'statq' && JSON.stringify(x) !== JSON.stringify(y)))
                    sporchi.add(paccoDi(x.id));
            }
            const vuoto = { v: 1 };
            for (const p of sporchi) {
                const ref = r.doc(p), fresco = await ref.get().catch(() => null), base = { ...((fresco && fresco.exists && fresco.data()?.r) || remoti.get(p) || {}) };
                for (const k in base)
                    if (!locali.has(k) && base[k].deleted)
                        delete base[k];
                for (const x of miei)
                    if (paccoDi(x.id) === p)
                        base[x.id] = x;
                const fuori = [];
                let testo = JSON.stringify({ v: 1, r: base });
                while (testo.length > TETTO) {
                    const k = Object.keys(base).reduce((a, b) => JSON.stringify(base[b]).length > JSON.stringify(base[a]).length ? b : a);
                    fuori.push(base[k]);
                    delete base[k];
                    testo = JSON.stringify({ v: 1, r: base });
                }
                for (const x of fuori) {
                    const y = agg.get(x.id), docs = documentiGrandi(x), nomi = new Set(docs.map(d => d[0]));
                    if (y && (y.updatedAt || 0) === (x.updatedAt || 0) && JSON.stringify(y) === JSON.stringify(x) && (grandi.get(x.id) || []).every(n => nomi.has(n)))
                        continue;
                    for (const [n, c] of docs)
                        await scrivi(r.doc(n), c);
                    for (const n of grandi.get(x.id) || [])
                        if (!nomi.has(n))
                            await scrivi(r.doc(n), vuoto);
                }
                await scrivi(ref, JSON.parse(testo));
                for (const k in base)
                    for (const n of grandi.get(k) || [])
                        await scrivi(r.doc(n), vuoto);
            }
            if (daRec) {
                nuvola.migrati = daRec - 1;
                try {
                    localStorage.setItem(KR, '1');
                }
                catch (_) { }
            }
            nuvola.ultimo = Date.now();
            Drive.stato.ultimoSync = nuvola.ultimo;
            segna('ok');
        }
        catch (e) {
            const c = String(e?.code || '');
            segna('errore', c === 'quota_exceeded' ? 'Spazio di Claude pieno: i dati restano su questo dispositivo.' : 'Copia di Claude non aggiornata: ' + String(e?.message || e).slice(0, 120));
        }
        finally {
            inCorso = false;
            Drive.finePrima?.();
            if (ancora) {
                ancora = false;
                programma();
            }
        }
    }
    function programma() { clearTimeout(timer); timer = setTimeout(() => { void sincronizza(); }, 3000); }
    let mcp = null;
    const prendiMcp = () => { const c = claudeRuntime(); return !c ? Promise.resolve(null) : mcp || (mcp = conTempo(c.use('mcp'), 20e3)); };
    const SPIEGA = { server_not_connected: 'Google Drive non è collegato a Claude: collegalo dai connettori di Claude e riprova',
        needs_reauth: 'Ricollega Google Drive dai connettori di Claude e riprova', not_granted: 'Accesso a Google Drive non concesso a questa pagina', rate_limited: 'Troppe richieste a Drive: riprova tra un minuto' };
    async function strumento(nome, input) {
        const m = await prendiMcp();
        if (!m)
            throw errore('Il connettore Google Drive non è disponibile in questa pagina', { codice: 'assente' });
        try {
            return await m.callTool('Google Drive', nome, input);
        }
        catch (e) {
            const c = String(e?.code || ''), t = String(e?.message || c || e);
            throw errore(SPIEGA[c] || (/no reply|request failed/i.test(t) ? 'Claude non ha risposto: riprovo tra 10 minuti' : 'Drive ha rifiutato la richiesta: ' + t.slice(0, 160)), { codice: c });
        }
    }
    function oggetto(r) {
        if (r && r.payload && typeof r.payload === 'object')
            return r.payload;
        for (const c of (r && r.content) || []) {
            const x = c;
            if (x && x.type === 'text' && x.text) {
                try {
                    return JSON.parse(x.text);
                }
                catch (_) { }
            }
        }
        return {};
    }
    const daB64 = (x, tipo) => { const s = atob(x.replace(/\s/g, '')), u = new Uint8Array(s.length); for (let i = 0; i < s.length; i++)
        u[i] = s.charCodeAt(i); return new Blob([u], { type: tipo }); };
    function contenuto(r, tipo) {
        const p = (r && r.payload || {});
        for (const c of (r && r.content) || []) {
            const x = c.resource;
            if (x && typeof x.blob === 'string')
                return daB64(x.blob, x.mimeType || tipo);
            if (x && typeof x.text === 'string')
                return new Blob([x.text], { type: x.mimeType || tipo });
        }
        if (typeof p.content === 'string' && p.content[0] !== '(')
            return daB64(p.content, p.mimeType || tipo);
        throw errore('Drive non ha restituito il contenuto del file', { codice: 'vuoto' });
    }
    const traduci = (q) => q.replace(/\bname\s+contains\b/g, 'title contains').replace(/\bname\s*(!?=)\s*/g, 'title $1 ')
        .replace(/'([^'\\]*(?:\\.[^'\\]*)*)'\s+in\s+parents/g, "parentId = '$1'");
    const daFile = (f) => ({ id: f.id, name: f.title ?? f.name ?? '', mimeType: f.mimeType || '', modifiedTime: f.modifiedTime || '', size: f.fileSize ?? f.size,
        webViewLink: f.viewUrl || f.webViewLink || 'https://drive.google.com/file/d/' + f.id + '/view', parents: f.parentId ? [f.parentId] : f.parents });
    const json = (x) => new Response(JSON.stringify(x), { headers: { 'content-type': 'application/json' } });
    async function drive(indirizzo, opz = {}) {
        const u = new URL(String(indirizzo)), q = Object.fromEntries(u.searchParams), metodo = (opz.method || 'GET').toUpperCase();
        const m = /^\/drive\/v3\/files(?:\/([^/]+))?(\/export)?$/.exec(u.pathname);
        if (u.hostname !== 'www.googleapis.com' || !m || metodo !== 'GET')
            throw errore('In Claude Google Drive è in sola lettura: per salvare su Drive usa l’app dal sito.', { codice: 'sola_lettura' });
        const id = m[1] && decodeURIComponent(m[1]);
        if (!id) {
            const voluti = Math.min(Number(q.pageSize) || 100, 1000), out = [];
            let token = q.pageToken || '', giri = 0;
            do {
                const r = oggetto(await strumento('search_files', { query: traduci(q.q || 'trashed = false'), pageSize: Math.min(voluti - out.length, 100), excludeContentSnippets: true,
                    ...(/modifiedTime/.test(q.orderBy || '') ? { orderBy: 'modifiedTime desc' } : {}), ...(token ? { pageToken: token } : {}) }));
                out.push(...(r.files || []).map(daFile));
                token = r.nextPageToken || '';
            } while (token && out.length < voluti && ++giri < 10);
            if (/^name/.test(q.orderBy || ''))
                out.sort((a, b) => a.name.localeCompare(b.name, 'it', { numeric: true }));
            return json({ files: out, nextPageToken: token && out.length >= voluti ? token : undefined });
        }
        if (m[2] || q.alt === 'media')
            return new Response(contenuto(await strumento('download_file_content', { fileId: id, ...(m[2] ? { exportMimeType: q.mimeType || 'text/plain' } : {}) }), q.mimeType || 'application/octet-stream'));
        return json(daFile(oggetto(await strumento('get_file_metadata', { fileId: id, excludeContentSnippets: true }))));
    }
    async function provaDrive() {
        try {
            await strumento('search_files', { query: 'trashed = false', pageSize: 1, excludeContentSnippets: true });
            avviso('Google Drive collegato tramite Claude.');
        }
        catch (e) {
            avviso(String(e.message) + '.', 8000);
        }
    }
    function schedaDrive(box) {
        box.replaceChildren(h('div.tenue.piccolo', null, 'I dati si copiano nella tua area privata di Claude: li vedi solo tu, anche da un altro dispositivo con lo stesso account Claude.'), h('div.tenue.piccolo', null, 'Google Drive passa dal connettore di Claude, file fino a 10 MB. I dati della PWA arrivano da lì (la PWA li salva al massimo ogni 10 minuti) e ciò che fai qui torna alla PWA nella stessa cartella. Backup giornaliero, PDF e audio su Drive solo dall\'app installata.'), h('div.tenue.piccolo.ponte-esito', null, typeof Ponte !== 'undefined' ? Ponte.esito() : ''), h('div.bottoni', null, h('button.btn', { type: 'button', onclick: () => void sincronizza() }, 'Copia ora'), h('button.btn.neutro', { type: 'button', onclick: () => void provaDrive() }, 'Prova Drive')), h('div.bottoni', null, h('button.btn.neutro', { type: 'button', onclick: () => void caricaFontiDrive().then(() => Ponte.daPwa(true)) }, 'Sincronizza con la PWA')));
    }
    if (typeof Stato !== 'undefined' && claudeRuntime())
        setTimeout(() => { void sincronizza().then(caricaFontiDrive).then(() => Ponte.daPwa(false)).catch(() => 0); }, 1500);
    return { prendiScaricatore, invia, pannello, scelte, salvaScelte, livelloDi, componi, sincronizza, programma, drive, strumento, provaDrive, schedaDrive, paccoDi, nuvola, capienza: CAPIENZA };
})();
