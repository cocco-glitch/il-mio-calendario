"use strict";
const AiClaude = (() => {
    const KC = 'imc-claude-chiave', KM = 'imc-claude-modello', KU = 'imc-claude-uso', KT = 'imc-claude-tetto';
    const MODELLI = [
        ['claude-opus-5-6', 'Opus 5.6 · il migliore', 4, 20],
        ['claude-sonnet-5-6', 'Sonnet 5.6 · metà costo', 2, 10],
        ['claude-haiku-5-5', 'Haiku 5.5 · economico', 0.1, 0.5]
    ];
    const fam = (id) => id.replace(/-\d.*$/, '');
    const della = (id) => MODELLI.find(m => fam(m[0]) === fam(id));
    const OPUS = 'claude-opus', SONNET = 'claude-sonnet', HAIKU = 'claude-haiku';
    const SFORZO = { genera: 'medium', revisiona: 'medium', lungo: 'medium', visione: 'medium', veloce: 'low', micro: 'low' };
    const ls = (k) => { try {
        return localStorage.getItem(k) || '';
    }
    catch (_) {
        return '';
    } };
    const chiave = () => ls(KC).trim();
    const modello = () => (della(ls(KM)) || MODELLI[0])[0];
    const tetto = () => { const n = parseFloat(ls(KT)); return isFinite(n) && n >= 0 ? n : 2; };
    const oggiK = () => ymd(new Date());
    const scrivi = (u) => { try {
        localStorage.setItem(KU, JSON.stringify(u));
    }
    catch (_) { } };
    const num = (x) => typeof x === 'number' && x > 0 && x < 1e15 ? x : 0;
    function uso() {
        let v = {};
        try {
            v = JSON.parse(ls(KU)) || {};
        }
        catch (_) { }
        const o = v.giorno === oggiK() ? v : {}, pren = {}, lavori = {};
        let dollari = num(o.dollari);
        for (const [k, n] of Object.entries(o.lavori || {}))
            if (num(n))
                lavori[k] = n;
        for (const [k, x] of Object.entries(v.pren || {}))
            if (num(x?.[0]) && num(x[1])) {
                if (Math.abs(Date.now() - x[1]) < SCADE)
                    pren[k] = x;
                else
                    dollari += x[0];
            }
        return { giorno: oggiK(), dollari, chiamate: num(o.chiamate), tin: num(o.tin), tout: num(o.tout), pren, lavori };
    }
    const insieme = async (f) => navigator.locks ? await navigator.locks.request('imc-spesa', f) : f();
    function conta(u, mod, ruolo, tin, tout) {
        const p = della(mod) || MODELLI[0];
        u.dollari += (tin * p[2] + tout * p[3]) / 1e6;
        u.chiamate++;
        u.tin += tin;
        u.tout += tout;
        const r = LAVORI[ruolo] || 'per scrivere';
        u.lavori[r] = (u.lavori[r] || 0) + 1;
    }
    const errore = (msg, extra = {}) => Object.assign(new Error(msg), extra);
    const USCITA = 16000, MINIMO = 4000, SCADE = 3e5;
    function prenota(corpo, attese = 0) {
        if (!tetto())
            throw errore('Tetto di spesa a 0: Claude è spento. Lo alzi in Altro › Studio e AI.');
        const minimo = Math.min(USCITA, Math.max(MINIMO, attese));
        const u = uso(), p = corpo.fallbacks ? MODELLI[0] : della(corpo.model);
        let foto = 0;
        const testo = JSON.stringify([corpo.system, corpo.messages, corpo.output_config], (k, v) => k === 'data' ? (foto++, '') : v), dentro = (testo.length / 3 + 500 + foto * 2500) * 1.25 * p[2] / 1e6;
        const impegnati = Object.values(u.pren).reduce((n, x) => n + x[0], 0);
        const parole = (d) => Math.min(USCITA, Math.floor((tetto() - d - dentro) * 1e6 / p[3]));
        if (parole(u.dollari) >= MINIMO && parole(u.dollari) < minimo)
            throw errore('Quello che resta oggi non basta per questo lavoro (' + dollari(u.dollari) + ' spesi su ' + dollari(tetto()) + '): riprova domani, o alza il tetto.');
        if (parole(u.dollari) < minimo)
            throw errore('Tetto di spesa di oggi raggiunto (' + dollari(u.dollari) + ' su ' + dollari(tetto()) + '): riprova domani, o alzalo in Altro › Studio e AI.', { riprovaIl: new Date(new Date().setHours(24, 0, 5, 0)).getTime() });
        const n = parole(u.dollari + impegnati);
        if (n < minimo)
            throw errore('Tetto di spesa impegnato da altre richieste: riprovo.', { transitorio: true, riprovaIl: Date.now() + 30e3 });
        const id = uid(), d = dentro + n * p[3] / 1e6;
        corpo.max_tokens = n;
        u.pren[id] = [d, Date.now()];
        scrivi(u);
        return [id, d];
    }
    const LAVORI = { revisiona: 'per rivedere', veloce: 'risposte brevi', micro: 'risposte brevi', visione: 'su immagini' };
    const dollari = (x) => x < 0.01 ? '< 0,01 $' : x.toFixed(2).replace('.', ',') + ' $';
    function traduci(msgs) {
        const system = msgs.filter(m => m.role === 'system').map(m => typeof m.content === 'string' ? m.content : '').join('\n\n');
        const messages = msgs.filter(m => m.role !== 'system').map(m => ({ role: m.role === 'assistant' ? 'assistant' : 'user',
            content: typeof m.content === 'string' ? m.content : (m.content || []).map((c) => {
                if (c && c.type === 'image_url') {
                    const u = String(c.image_url && c.image_url.url || ''), x = /^data:([^;]+);base64,(.*)$/.exec(u);
                    return x ? { type: 'image', source: { type: 'base64', media_type: x[1], data: x[2] } } : { type: 'image', source: { type: 'url', url: u } };
                }
                return { type: 'text', text: String(c && c.text || '') };
            }) }));
        if (!messages.length || messages[0].role !== 'user')
            messages.unshift({ role: 'user', content: '…' });
        return { system, messages };
    }
    function stretto(s) {
        if (Array.isArray(s))
            return s.map(stretto);
        if (!s || typeof s !== 'object')
            return s;
        const x = s, o = {};
        for (const k of Object.keys(x))
            o[k] = k === 'properties' ? Object.fromEntries(Object.entries(x.properties).map(([n, v]) => [n, stretto(v)])) : stretto(x[k]);
        if (o.type === 'object' && o.properties) {
            o.additionalProperties = false;
            o.required = Object.keys(o.properties);
        }
        return o;
    }
    async function manda(url, corpo, k) {
        const ctl = new AbortController(), t = setTimeout(() => ctl.abort(), 240e3);
        const intest = { 'content-type': 'application/json', 'x-api-key': k, 'anthropic-version': '2026-10-21', 'anthropic-dangerous-direct-browser-access': 'true' };
        if (corpo.fallbacks)
            intest['anthropic-beta'] = 'server-side-fallback-2026-07-01';
        try {
            const res = await fetch(url, { method: 'POST', headers: intest, body: JSON.stringify(corpo), signal: ctl.signal });
            return { res, j: await res.json().catch(() => ({})) };
        }
        catch (e) {
            throw errore(e instanceof Error && e.name === 'AbortError' ? 'Claude non ha risposto in 4 minuti.' : 'Claude non raggiungibile (rete).', { transitorio: true, riprovaIl: Date.now() + 30e3, fase: 'errore_rete' });
        }
        finally {
            clearTimeout(t);
        }
    }
    async function invia(url, msgs, ruolo, o, comeJson, json) {
        const k = chiave();
        if (!k)
            throw errore('Manca la chiave Claude: inseriscila in Altro › Studio e AI.');
        let f = o && o.economico ? HAIKU : fam(modello());
        if (o && o.evita && fam(o.evita) === f)
            f = f === SONNET ? OPUS : SONNET;
        const mod = della(f)[0];
        const { system, messages } = traduci(msgs);
        const corpo = { model: mod, max_tokens: USCITA, messages, output_config: { effort: SFORZO[ruolo] || 'medium' } };
        if (system)
            corpo.system = system;
        corpo.cache_control = { type: 'ephemeral' };
        if (f !== HAIKU)
            corpo.fallbacks = 'default';
        if (comeJson && o && o.schema)
            corpo.output_config.format = { type: 'json_schema', schema: stretto(o.schema) };
        else if (comeJson)
            corpo.system = (system ? system + '\n\n' : '') + 'Rispondi solo con un oggetto JSON valido, senza testo prima o dopo.';
        const paga = async () => {
            if (navigator.onLine === false)
                throw errore('Sei offline.', { transitorio: true, riprovaIl: Date.now() + 30e3, fase: 'errore_rete' });
            const [id, d] = await insieme(() => prenota(corpo, o?.attese)), via = Date.now(), chiudi = (f) => insieme(() => { const u = uso(); delete u.pren[id]; f(u); scrivi(u); });
            try {
                const x = await manda(url, corpo, k), us = x.j.usage || {};
                await chiudi(u => { if (x.res.ok)
                    conta(u, String(x.j.model || mod), ruolo, (us.input_tokens || 0) + 0.1 * (us.cache_read_input_tokens || 0) + 1.25 * (us.cache_creation_input_tokens || 0), us.output_tokens || 0); });
                return x;
            }
            catch (e) {
                await chiudi(u => { if (Date.now() - via > 3e3) {
                    u.dollari += d;
                    conta(u, mod, ruolo, 0, 0);
                } });
                throw e;
            }
        };
        let { res, j } = await paga();
        const aParole = () => { delete corpo.output_config.format; corpo.system = (system ? system + '\n\n' : '') + 'Rispondi solo con un oggetto JSON valido, senza testo prima o dopo.'; };
        if (res.status === 400 && !/too long|credit|billing/i.test(j?.error?.message || '') && (corpo.output_config.format || corpo.fallbacks)) {
            if (corpo.output_config.format)
                aParole();
            delete corpo.fallbacks;
            delete corpo.cache_control;
            ({ res, j } = await paga());
        }
        if (res.ok && j.stop_reason === 'schema_enforcement_failed') {
            aParole();
            ({ res, j } = await paga());
        }
        if (!res.ok) {
            const s = res.status, msg = String(j && j.error && j.error.message || 'errore ' + s), dopo = (parseFloat(res.headers.get('retry-after') || '') || 30) * 1e3;
            if (s === 401 || s === 403)
                throw errore('Chiave Claude non valida o senza permessi: controllala in Altro › Studio e AI.', { stato: s });
            if (s === 402 || /credit|billing/i.test(msg))
                throw errore('Credito Anthropic esaurito: ricarica su platform.claude.com › Billing.', { stato: s });
            if (s === 429 || s === 529 || s >= 500)
                throw errore((s === 429 ? 'Limite di Claude raggiunto' : 'Claude è sovraccarico') + ': riprovo tra poco.', { stato: s, transitorio: true, riprovaIl: Date.now() + dopo });
            throw errore('Claude: ' + msg.slice(0, 160), { stato: s });
        }
        const us = j.usage || {}, tin = (us.input_tokens || 0) + (us.cache_read_input_tokens || 0) + (us.cache_creation_input_tokens || 0), tout = us.output_tokens || 0;
        if (j.stop_reason === 'refusal')
            throw errore('Claude ha rifiutato questa richiesta (filtro di sicurezza).', { stato: 200 });
        const testo = (j.content || []).filter(b => b && b.type === 'text').map(b => b.text || '').join('').trim();
        if (!testo)
            throw errore('risposta vuota', { transitorio: true, riprovaIl: Date.now() + 5e3 });
        if (!comeJson && j.stop_reason === 'max_tokens')
            throw errore(corpo.max_tokens < USCITA ? 'Risposta tagliata: il tetto di spesa di oggi è quasi finito.' : 'Risposta troppo lunga: è arrivata tagliata.');
        const out = { testo, prov: 'claude', modello: String(j.model || mod), uso: { in: tin, out: tout } };
        if (comeJson) {
            try {
                out.j = json(testo);
            }
            catch (_) {
                throw errore('Claude ha risposto con un JSON illeggibile' + (j.stop_reason === 'max_tokens' ? ' (risposta troncata)' : '') + '.', { transitorio: true, riprovaIl: Date.now() + 2e3 });
            }
        }
        return out;
    }
    function campo(url) {
        const inp = h('input', { type: 'password', placeholder: 'sk-ant-…', value: chiave(), autocomplete: 'off', autocapitalize: 'none', autocorrect: 'off', spellcheck: false, 'aria-label': 'Chiave Claude', style: { fontFamily: 'monospace' } });
        const st = h('small.tenue', null), esito = h('div.tenue.piccolo', { 'aria-live': 'polite' }), spesa = h('div.tenue.piccolo', null);
        const segna = () => {
            st.textContent = ' · ' + (chiave() ? 'chiave salvata' : 'nessuna chiave');
            const x = uso();
            const voci = Object.entries(x.lavori).sort((a, b) => b[1] - a[1]).map(([t, n]) => n + ' ' + t).join(', ');
            spesa.textContent = 'Oggi: ' + x.chiamate + ' richieste' + (voci && ' (' + voci + ')') + ', spesa stimata ' + dollari(x.dollari) + ' su un tetto di ' + dollari(tetto()) + '.';
        };
        const salva = () => {
            const v = inp.value.replace(/\s+/g, '');
            inp.value = v;
            try {
                if (v)
                    localStorage.setItem(KC, v);
                else
                    localStorage.removeItem(KC);
            }
            catch (_) { }
            segna();
            avviso(!v ? 'Chiave Claude rimossa.' : /^sk-ant-/.test(v) ? 'Chiave Claude salvata su questo dispositivo.' : 'Salvata, ma non sembra una chiave Claude (inizia con sk-ant-).', 5000);
        };
        const incolla = async () => {
            try {
                const t = await navigator.clipboard.readText();
                if (!t) {
                    avviso('Gli appunti sono vuoti.');
                    return;
                }
                inp.value = t;
                salva();
            }
            catch (_) {
                inp.focus();
                avviso('Tieni premuto nel campo e scegli «Incolla».', 6000);
            }
        };
        const prova = async (ev) => {
            const b = ev.currentTarget;
            if (inp.value.replace(/\s+/g, '') !== chiave())
                salva();
            b.disabled = true;
            esito.textContent = '… prova in corso';
            try {
                const x = await invia(url, [{ role: 'user', content: 'Rispondi solo: ok' }], 'micro', {}, false, JSON.parse);
                esito.textContent = 'Claude risponde (' + x.modello + '): la chiave funziona.';
            }
            catch (e) {
                esito.textContent = e instanceof Error ? e.message : String(e);
            }
            finally {
                b.disabled = false;
                segna();
            }
        };
        const elimina = () => { if (!chiave() || !confirm('Eliminare la chiave Claude da questo dispositivo?'))
            return; inp.value = ''; salva(); };
        const sel = h('select', { 'aria-label': 'Modello Claude', onchange: (e) => { try {
                localStorage.setItem(KM, e.target.value);
            }
            catch (_) { } } }, ...MODELLI.map(m => h('option', { value: m[0], selected: m[0] === modello() }, m[1])));
        const lim = h('input', { type: 'number', min: '0', step: '0.5', inputmode: 'decimal', value: String(tetto()), 'aria-label': 'Tetto di spesa giornaliero in dollari', style: { width: '6em' },
            onchange: (e) => { try {
                localStorage.setItem(KT, String(Math.max(0, parseFloat(e.target.value) || 0)));
            }
            catch (_) { } segna(); } });
        segna();
        return h('details.chiave-ai.chiave-claude', { open: true }, h('summary', null, 'Claude (Anthropic)', st), h('div.tenue.piccolo', null, 'A pagamento sul tuo account Anthropic: platform.claude.com › API Keys. Con la chiave, spiegazioni, quiz e assistente usano Claude. La chiave resta solo su questo dispositivo: non viene mai copiata su Drive. Costo indicativo con ' + MODELLI[0][1].split(' · ')[0] + ': una spiegazione circa 2 centesimi, 10 domande di quiz circa 15-20 centesimi.'), riga('Chiave Claude', inp), riga('Modello', sel), riga('Tetto di spesa al giorno ($)', lim), spesa, riga('Mascotte assistente', interruttoreMascotte()), h('div.bottoni', null, h('button.btn', { onclick: incolla, 'aria-label': 'Incolla chiave Claude' }, 'Incolla chiave'), h('button.btn.neutro', { onclick: salva, 'aria-label': 'Salva chiave Claude' }, 'Salva'), h('button.btn.neutro', { onclick: prova, 'aria-label': 'Prova chiave Claude' }, 'Prova'), h('button.btn.neutro.pericolo', { onclick: elimina, 'aria-label': 'Elimina chiave Claude' }, 'Elimina')), esito);
    }
    return { invia, campo, uso, get attiva() { return !!chiave(); } };
})();
