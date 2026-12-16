"use strict";
const Uso = (() => {
    const SOGLIA = 180, PASSO = 5000, NOMI = { lz: 'lezione', let: 'lettore', map: 'mappe', pen: 'penna', voc: 'ascolto', aul: 'aula', ria: 'riascolto' };
    const segs = [], acc = new Map();
    let tocco = Date.now(), prima = Date.now(), salvato = Date.now(), timer = 0, pronto = false;
    const segna = () => { tocco = Date.now(); };
    function avvia() {
        pronto = true;
        for (const t of ['pointerdown', 'keydown', 'wheel', 'scroll', 'touchmove'])
            document.addEventListener(t, segna, { capture: true, passive: true });
        document.addEventListener('visibilitychange', () => { if (document.visibilityState !== 'visible') {
            passo();
            void salva();
        }
        else
            prima = Date.now(); });
        addEventListener('pagehide', () => { passo(); void salva(); });
        setTimeout(() => { try {
            riassumi();
        }
        catch (e) {
            Registro.errore('archivio', e, 'avviso');
        } }, 3000);
    }
    const idRec = (g) => 'uso-' + g + '-' + Privacy.idDispositivo();
    const pulita = (k) => String(k || '').replace(/\s+/g, ' ').slice(0, 80);
    function somma(x, sec, n) {
        const c = x.s + '\u0000' + x.k, d = new Date(), r = acc.get(c) || [x.s, x.k, d.getHours() * 60 + d.getMinutes(), 0, 0];
        r[3] += sec;
        r[4] += n;
        acc.set(c, r);
    }
    function salva() {
        if (!acc.size)
            return Promise.resolve();
        const g = ymd(new Date()), id = idRec(g), r = Stato.prendi(id) || { id, type: 'uso', updatedAt: 0, g, dev: Privacy.idDispositivo(), soglia: SOGLIA, l: [] };
        for (const [s, k, m0, sec, n] of acc.values()) {
            const y = r.l.find(z => z[0] === s && z[1] === k);
            if (y) {
                y[3] = Math.round(y[3] + sec);
                y[4] += n;
            }
            else
                r.l.push([s, k, m0, Math.round(sec), n]);
        }
        acc.clear();
        salvato = Date.now();
        return Stato.salva(r, true);
    }
    function passo() {
        const ora = Date.now(), dt = Math.min(ora - prima, 2 * PASSO) / 1000;
        prima = ora;
        for (let i = segs.length - 1; i >= 0; i--) {
            const x = segs[i], v = x.vivo ? x.vivo() : undefined;
            if (v === 'pausa')
                x.ult = ora;
            if (x.el ? !x.el.isConnected : v === null || ora - x.ult > SOGLIA * 1000)
                segs.splice(i, 1);
        }
        const su = [...segs].reverse().find(x => x.el);
        if (su && document.visibilityState === 'visible' && ora - tocco < SOGLIA * 1000)
            somma(su, dt, 0);
        for (const x of segs)
            if (x.vivo && x.vivo() === true) {
                x.ult = ora;
                somma(x, dt, 0);
            }
        if (!segs.length) {
            clearInterval(timer);
            timer = 0;
            void salva();
        }
        else if (acc.size && ora - salvato > 60000)
            void salva();
    }
    function a(s, k, el, vivo) {
        k = pulita(k);
        if (!pronto)
            avvia();
        const c = segs.find(x => x.s === s && x.k === k && x.el === el);
        if (c) {
            c.ult = Date.now();
            return;
        }
        if (!timer) {
            prima = Date.now();
            timer = setInterval(passo, PASSO);
        }
        const x = { s, k, el, vivo, ult: Date.now() };
        segs.push(x);
        tocco = Date.now();
        somma(x, 0, 1);
    }
    const lunedi = (g) => { const d = new Date(g + 'T12:00:00'); d.setDate(d.getDate() - (d.getDay() + 6) % 7); return ymd(d); };
    function riassumi(oggiG = ymd(new Date())) {
        const d = new Date(oggiG + 'T12:00:00');
        d.setFullYear(d.getFullYear() - 1);
        const lim = ymd(d), dev = Privacy.idDispositivo();
        const vecchi = Stato.tutti('uso').filter(r => !r.deleted && !r.sett && r.dev === dev && r.g < lim);
        for (const r of vecchi) {
            const g = lunedi(r.g), id = 'uso-s' + g + '-' + dev, w = Stato.prendi(id) || { id, type: 'uso', updatedAt: 0, g, dev, soglia: r.soglia, l: [], sett: 1 };
            for (const [s, k, , sec, n] of r.l) {
                const y = w.l.find(z => z[0] === s && z[1] === k);
                if (y) {
                    y[3] += sec;
                    y[4] += n;
                }
                else
                    w.l.push([s, k, -1, sec, n]);
            }
            void Stato.salva(w, true);
            Stato.elimina(r.id);
        }
        return vecchi.length;
    }
    function leggi(da = '0000', a = '9999') {
        const o = [], dentro = (g) => g >= da && g <= a.slice(0, 10), su = (n) => Math.round(n * 100) / 100;
        const metti = (e) => { if (dentro(e.g))
            o.push(e); };
        for (const r of Stato.tutti('uso'))
            if (!r.deleted)
                for (const [s, k, , sec, n] of r.l)
                    metti({ g: r.g, s: NOMI[s] || s, f: 'uso', k, sec, n });
        for (const r of Stato.tutti('sessione'))
            if (!r.deleted)
                metti({ g: r.data, s: 'timer', f: 'sessione', k: r.k || '', sec: (r.minuti || 0) * 60, n: 1 });
        for (const r of Stato.tutti('quizsessione'))
            if (!r.deleted && r.inizio) {
                const P = (r.stato?.P || []).filter(v => v.ok === true || v.ok === false);
                if (P.length)
                    metti({ g: ymd(new Date(r.inizio)), s: 'quiz', f: 'quizsessione', k: r.scheda?.id || '', sec: Math.round(P.reduce((t, v) => t + (v.ms || 0), 0) / 1000), n: P.length, esito: su(P.filter(v => v.ok).length / P.length) });
            }
        for (const r of Stato.tutti('memoria'))
            if (!r.deleted) {
                const tipo = r.er.split(':')[0];
                if (tipo === 'con') {
                    for (const [g, giuste, tot] of r.ver || [])
                        if (tot)
                            metti({ g, s: 'verifica', f: 'memoria', k: r.er, sec: 0, n: tot, esito: su(giuste / tot) });
                    continue;
                }
                for (const [g, voto, , sec] of r.log || [])
                    metti({ g, s: tipo === 'carta' ? 'carte' : 'ripasso', f: 'memoria', k: r.er, sec: sec || 0, n: 1, esito: voto > 1 ? 1 : 0 });
            }
        for (const r of Stato.tutti('simulazione'))
            if (!r.deleted)
                metti({ g: r.data, s: 'simulazione', f: 'simulazione', k: r.fileId || '', sec: (r.minuti || 0) * 60, n: r.totale || 1, esito: su((r.pct || 0) / 100) });
        for (const r of Stato.tutti('pretest'))
            if (!r.deleted)
                metti({ g: r.data, s: 'pretest', f: 'pretest', k: r.k, sec: 0, n: r.totale || 1, esito: su(r.pct / 100) });
        for (const r of Stato.tutti('sessioneora'))
            if (!r.deleted && r.inizio)
                for (const v of r.voci || [])
                    if (v.tipo !== 'pausa')
                        metti({ g: ymd(new Date(r.inizio)), s: 'studia-' + (v.metodo || v.tipo), f: 'sessioneora', k: v.k || v.id || '', sec: v.sec || 0, n: 1, esito: v.fatto ? 1 : v.esclusa ? 0 : undefined });
        return o.sort((x, y) => x.g < y.g ? -1 : x.g > y.g ? 1 : 0);
    }
    function perVoce(timer) {
        const lz = new Map(), sec = new Map(), m = new Map();
        const pdf = new Map();
        for (const b of Stato.tutti('libro'))
            for (const f of b.pdf)
                pdf.set(f.id, [b.id, (f.segmentoDa || 1) - 1]);
        const vs = Studio.pkPiani().flatMap(p => p.giorni.flatMap(g => g.voci.filter(v => v.livelloCognitivo === 1 && !v.isRipassoFSRS).map(v => ({ v, d: g.data, p }))));
        for (const l of Stato.tutti('lezione')) {
            const P = l.pagine, a = P[0], z = P[P.length - 1];
            let k = l.piano || '', n = 0;
            if (!k)
                for (const { v } of vs) {
                    const r = v.sorgenteRef, x = r && pdf.get(r.fileId), c = x && x[0] === l.fileId ? Math.min(z, x[1] + r.pagine[r.pagine.length - 1]) - Math.max(a, x[1] + r.pagine[0]) + 1 : 0;
                    if (c > n) {
                        n = c;
                        k = v.k;
                    }
                }
            if (!l.deleted && a != null && k)
                lz.set(l.fileId + ':' + a + '-' + z, k);
        }
        if (!lz.size)
            return m;
        const voce = (k0, g) => { const o = vs.find(x => x.v.k === k0); return o && vs.find(x => x.p === o.p && x.d === g && x.v.uid === o.v.uid)?.v.k || k0; };
        for (const e of leggi()) {
            const k0 = e.s === 'lezione' && lz.get(e.k);
            if (!k0)
                continue;
            const k = voce(k0, e.g);
            if (!timer.has(k + '|' + e.g))
                sec.set(k, (sec.get(k) || 0) + e.sec);
        }
        sec.forEach((x, k) => m.set(k, Math.round(x / 60)));
        return m;
    }
    const giorni = () => new Set(Stato.tutti('uso').filter(r => !r.deleted && !r.sett).map(r => r.g)).size;
    function esporta() {
        const t = JSON.stringify(Stato.tutti('uso').filter(r => !r.deleted).map(({ g, dev, soglia, l, sett }) => ({ g, dev, soglia, l, sett })));
        const x = h('a', { href: URL.createObjectURL(new Blob([t], { type: 'application/json' })), download: 'registro-uso-' + ymd(oggi()) + '.json' });
        document.body.appendChild(x);
        x.click();
        x.remove();
        setTimeout(() => URL.revokeObjectURL(x.href), 1000);
    }
    async function svuota() {
        if (await chiedi('Svuotare il registro d’uso?', [{ testo: 'Svuota', valore: 'si', pericolo: true }], 'Tempi e strumenti usati verranno cancellati da tutti i dispositivi. Quiz, flashcard e risultati restano.') !== 'si')
            return false;
        acc.clear();
        for (const r of Stato.tutti('uso'))
            if (!r.deleted)
                Stato.elimina(r.id);
        return true;
    }
    function problemi() {
        const extra = () => 'Salvataggio: ' + DB.modo + (IA.rigaDiagnostica() ? ' · AI: ' + IA.rigaDiagnostica() : '');
        const pre = h('pre.registro-anteprima', { tabindex: '0', 'aria-label': 'Anteprima del registro' });
        const aggiorna = () => { pre.textContent = Registro.testo(extra()); };
        aggiorna();
        const condividi = async () => {
            const t = Registro.testo(extra());
            if (navigator.share)
                try {
                    await navigator.share({ text: t });
                    return;
                }
                catch (e) {
                    if (e.name === 'AbortError')
                        return;
                }
            copia();
        };
        const copia = () => navigator.clipboard.writeText(Registro.testo(extra())).then(() => avviso('Registro copiato: incollalo nel messaggio.'), () => avviso('Non riesco a copiarlo: usa «Scarica .txt».'));
        const scarica = () => {
            const x = h('a', { href: URL.createObjectURL(new Blob([Registro.testo(extra())], { type: 'text/plain' })), download: 'registro-calendario-' + ymd(oggi()) + '.txt' });
            document.body.appendChild(x);
            x.click();
            x.remove();
            setTimeout(() => URL.revokeObjectURL(x.href), 1000);
        };
        const svuotaR = async () => {
            if (await chiedi('Svuotare il registro?', [{ testo: 'Svuota', valore: 'si', pericolo: true }], 'Problemi e ultime azioni registrati su questo dispositivo verranno cancellati.') !== 'si')
                return;
            Registro.svuota();
            aggiorna();
            avviso('Registro svuotato.');
        };
        void salva();
        const riga = h('p.tenue.piccolo.uso-riga'), conta = () => { riga.textContent = 'Registro d’uso: ' + giorni() + (giorni() === 1 ? ' giorno' : ' giorni') + '. Solo strumenti e tempi, nessun testo: serve a calibrare il piano.'; };
        conta();
        foglio({ titolo: 'Problemi tecnici', senzaBozza: true, corpo: h('div', null, h('p.tenue.piccolo', null, 'Errori e ultime azioni di questo dispositivo. Non contiene testi, appunti o chiavi: restano qui finché non li condividi tu.'), pre, h('div.bottoni.registro-azioni', null, h('button.btn', { type: 'button', onclick: () => void condividi() }, 'Condividi'), h('button.btn.neutro', { type: 'button', onclick: copia }, 'Copia'), h('button.btn.neutro', { type: 'button', onclick: scarica }, 'Scarica .txt'), h('button.btn.neutro', { type: 'button', onclick: () => void svuotaR() }, 'Svuota')), riga, h('div.bottoni.registro-azioni', null, h('button.btn.neutro', { type: 'button', onclick: esporta }, 'Esporta l’uso'), h('button.btn.neutro', { type: 'button', onclick: () => void svuota().then(x => { if (x) {
                    conta();
                    avviso('Registro d’uso svuotato.');
                } }) }, 'Svuota l’uso'))) });
    }
    return { a, salva, leggi, perVoce, riassumi, giorni, problemi, attivi: () => segs.map(x => x.s + ':' + x.k), SOGLIA };
})();
