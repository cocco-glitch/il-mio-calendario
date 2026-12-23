"use strict";
const Taratura = (() => {
    const MINIMO = 400, BASTANO = 1000, PASSO = 100, MARGINE = .05, ALTO = .85, POCHI = 100, MIN_K = .5, MAX_K = 2;
    const gg = (a, b) => Math.round((Date.parse(b + 'T12:00:00Z') - Date.parse(a + 'T12:00:00Z')) / 864e5);
    const caso = (seme) => { let a = seme >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };
    function osservazioni(recs) {
        const out = [];
        for (const m of recs) {
            if (m.deleted || !String(m.er).startsWith('carta:') || !Array.isArray(m.log))
                continue;
            if (m.log.some(x => !Array.isArray(x) || !/^\d{4}-\d\d-\d\d$/.test(x[0]) || typeof x[1] !== 'number'))
                continue;
            let st = null, u = '';
            const oss = [];
            for (const x of m.log) {
                const [g, v] = x;
                if (!(v > 0))
                    continue;
                const t = u ? Math.max(0, gg(u, g)) : 0;
                if (st && t > 0 && x[4] !== 'scelta')
                    oss.push({ id: m.id, g, t, s: st.s, y: v > 1 ? 1 : 0 });
                st = Fsrs.passo(st, v, t);
                u = g;
            }
            if (st && m.s > 0 && Math.abs(Math.log(st.s / m.s)) <= .05)
                out.push(...oss);
        }
        return out.sort((a, b) => a.g < b.g ? -1 : a.g > b.g ? 1 : a.id < b.id ? -1 : a.id > b.id ? 1 : 0);
    }
    function giudizio(oss) {
        const rnd = caso(7), per = new Map(), quanti = [oss.length, 0, 0];
        for (const o of oss) {
            const p = Fsrs.recuperabilita(o.t, o.s), a = p >= ALTO ? 1 : 0;
            let c = per.get(o.id);
            if (!c)
                per.set(o.id, c = [0, 0, 0, 0]);
            c[a] += o.y - p;
            c[2 + a]++;
            quanti[1 + a]++;
        }
        const cl = [...per.values()], boot = [[], [], []];
        for (let b = 0; b < 1000; b++) {
            const s = [0, 0, 0, 0];
            for (let k = 0; k < cl.length; k++) {
                const c = cl[Math.floor(rnd() * cl.length)];
                for (let j = 0; j < 4; j++)
                    s[j] += c[j];
            }
            [(s[0] + s[1]) / (s[2] + s[3]), s[0] / s[2], s[1] / s[3]].forEach((x, j) => { if (Number.isFinite(x))
                boot[j].push(x); });
        }
        const ic = boot.map((v, j) => { v.sort((a, b) => a - b); const q = (a) => v[Math.round(a * (v.length - 1))]; return quanti[j] < POCHI ? [-1, 1] : [q(.00833), q(.99167)]; });
        const entro = (i) => i[0] > -MARGINE && i[1] < MARGINE;
        return ic.some(i => (i[0] > 0 || i[1] < 0) && !entro(i)) ? 'storto' : entro(ic[0]) && entro(ic[2]) ? 'bene' : 'incerto';
    }
    const GRIGLIA = Array.from({ length: 41 }, (_, i) => 2 ** ((i - 20) / 8));
    const perdita = (o, k) => { const p = Math.min(.999, Math.max(.001, Fsrs.recuperabilita(o.t, o.s * k))); return -Math.log(o.y ? p : 1 - p); };
    function stima(l) {
        let k = 1, b = Infinity;
        for (const x of GRIGLIA) {
            let v = 5 * Math.log(x) ** 2;
            for (const o of l)
                v += perdita(o, x);
            if (v < b) {
                b = v;
                k = x;
            }
        }
        return k;
    }
    function guadagna(oss) {
        const n = oss.length, per = new Map(), rnd = caso(1), bs = [];
        for (let b = 0; b < 6; b++) {
            const i0 = Math.floor(n * (.4 + .1 * b)), i1 = Math.floor(n * (.5 + .1 * b)), prima = oss.filter(o => o.g < oss[i0].g);
            if (prima.length < 30)
                return false;
            const k = stima(prima);
            for (const o of oss.slice(i0, i1)) {
                let c = per.get(o.id);
                if (!c)
                    per.set(o.id, c = [0, 0]);
                c[0] += perdita(o, 1) - perdita(o, k);
                c[1]++;
            }
        }
        const c = [...per.values()];
        for (let i = 0; i < 300; i++) {
            let a = 0, q = 0;
            for (let j = 0; j < c.length; j++) {
                const x = c[Math.floor(rnd() * c.length)];
                a += x[0];
                q += x[1];
            }
            bs.push(a / q);
        }
        return bs.sort((x, y) => x - y)[15] > 0;
    }
    function valuta(tutte) {
        const n = tutte.length, su = Math.floor(n / PASSO) * PASSO;
        if (n < MINIMO)
            return { n, su: 0, esito: 'pochi', k: 1 };
        const oss = tutte.slice(0, su), g = giudizio(oss), k = Math.min(MAX_K, Math.max(MIN_K, stima(oss)));
        if (g === 'storto' && (k < .8 || k > 1.25) && guadagna(oss))
            return { n, su, esito: 'tara', k: Math.round(k * 100) / 100 };
        return { n, su, esito: g === 'bene' && su >= BASTANO ? 'bene' : 'incerto', k: 1 };
    }
    let ultimo = { firma: '', e: null };
    function ora(attesa) {
        const o = osservazioni(Stato.tutti('memoria')), su = Math.floor(o.length / PASSO) * PASSO, firma = su + '|' + Carte.hash(o.slice(0, su).map(x => x.id + x.g + x.y).join());
        if (attesa && su >= MINIMO && ultimo.firma !== firma)
            return null;
        if (!ultimo.e || ultimo.firma !== firma)
            ultimo = { firma, e: valuta(o) };
        return { ...ultimo.e, n: o.length };
    }
    const volte = (x) => x.toFixed(2).replace('.', ',').replace(/,?0+$/, '');
    const giorni = (k) => Math.max(1, Math.round(10 * k));
    function metti(t) { const i = imp(); i.taratura = t; Stato.salva(i); disegna(); }
    function riga(attesa = true) {
        const e = ora(attesa);
        if (!e) {
            const p = h('div');
            setTimeout(() => { if (p.isConnected)
                p.replaceWith(riga(false)); }, 300);
            return p;
        }
        const t = imp().taratura, attiva = Carte.forza(1) !== 1 ? t : null, nuova = e.esito === 'tara' && !(t?.no && e.su < t.no * 1.5) && (!attiva || Math.abs(Math.log(e.k / attiva.k)) > .14);
        const box = (titolo, testo, ...tasti) => h('section.card.taratura', { 'aria-label': 'Tempi dei ripassi' }, h('h2.card-titolo', null, titolo), h('p.tenue', null, testo), tasti.length ? h('div.bottoni', null, tasti) : null);
        const medi = (primo = false) => h('button.btn' + (primo ? '' : '.neutro'), { onclick: () => { metti({ no: e.su }); avviso('Ripassi con i tempi medi.'); } }, 'Torna ai tempi medi');
        const usa = (testo, piena = true) => h('button.btn' + (piena ? '' : '.neutro'), { onclick: () => { metti({ k: e.k, n: e.su, dal: ymd(new Date()) }); avviso('Ora i ripassi seguono i tuoi tempi.'); } }, testo);
        if (nuova)
            return box(e.k < 1 ? 'Dimentichi un po’ prima del previsto' : 'Ricordi un po’ più a lungo del previsto', 'Lo indicano ' + e.su + ' tuoi ripassi. Una carta che ' + (attiva ? 'con i tempi medi tornerebbe' : 'ora torna') + ' dopo 10 giorni tornerebbe dopo ' + giorni(e.k) + '. Vale dal prossimo ripasso di ogni carta e puoi tornare indietro quando vuoi.', usa(attiva ? 'Aggiorna i miei tempi' : 'Usa i miei tempi'), attiva ? medi() : h('button.btn.neutro', { onclick: () => metti({ no: e.su }) }, 'Non ora'));
        if (attiva && e.esito === 'bene')
            return box('Ora i tuoi ripassi sono nella media', 'Lo indicano ' + e.su + ' tuoi ripassi. La taratura accesa (' + volte(attiva.k) + ' volte i tempi medi) non serve più.', medi(true));
        if (attiva)
            return box('Ripassi con i tuoi tempi', 'Gli intervalli sono ' + volte(attiva.k) + ' volte quelli medi, secondo ' + (attiva.n || e.su) + ' tuoi ripassi.', medi());
        if (e.esito === 'tara')
            return box('Ripassi con i tempi medi', 'Li hai scelti tu. I tuoi ripassi ne suggeriscono di ' + (e.k < 1 ? 'più brevi.' : 'più lunghi.'), usa('Usa i miei tempi', false));
        return h('p.tenue.piccolo.taratura', null, e.esito === 'pochi' ? 'Tempi dei ripassi: ' + e.n + ' risposte utili su ' + MINIMO + '. Da lì l’app controlla se dimentichi più in fretta o più piano della media.'
            : e.esito === 'bene' ? 'Tempi dei ripassi: su ' + e.su + ' risposte i tempi medi vanno bene per te.'
                : 'Tempi dei ripassi: su ' + e.su + ' risposte non c’è un motivo certo per cambiare i tempi medi.');
    }
    return { osservazioni, valuta, riga, MINIMO };
})();
