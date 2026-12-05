"use strict";
const ProgrammaPiano = (() => {
    const VUOTE = new Set(('alla alle allo agli dalla dalle dallo degli della delle dello negli nella nelle nello sugli sulla sulle sullo come con per tra fra una uno del dei nel nei sul sui gli che non più loro sono anche '
        + 'the and for with from into this that their what which about over under onto '
        + 'introduzione cenni generale generali elementi concetti principi nozioni fondamenti parte modulo unita lezione argomenti argomento capitolo capitoli paragrafo '
        + 'programma esame corso syllabus contenuti studio introduction basic basics overview chapter chapters part unit lesson topics topic course content').split(' '));
    const senzaAccenti = (s) => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
    const radice = (w) => { let x = w.replace(/[aeiouy]+$/, ''); if (x.length > 4)
        x = x.replace(/s$/, ''); return x.slice(0, 7); };
    const radici = (s) => new Set(senzaAccenti(s).split(/[^a-z0-9]+/).filter(w => w.length >= 3 && !/^\d+$/.test(w) && !VUOTE.has(w)).map(radice).filter(w => w.length >= 3));
    const RE_SALTA = /^(testi|libri|bibliografi|materiale didattico|modalit|metodi di valutazione|valutazione|prerequisit|obiettivi|risultati di apprendimento|orario|ricevimento|docente|textbook|reading|reference|assessment|grading|prerequisite|learning outcome|office hour)/;
    const RE_CONTENUTI = /^(programma|contenuti|argomenti|syllabus|indice|content|topics|course outline|outline)/;
    const RE_ESCLUSI = /^(esclus|non (e|sono|fa|fanno) (oggetto|parte|in programma|richiest)|tranne|eccett|ad eccezione|excluded|excluding|except|not (included|required|covered))/;
    const RE_ETICHETTA = /^(modulo|unit[aà]|lezione|settimana|parte|blocco|module|unit|lesson|week|part|block)\s*[\divx]+\b\s*[:.)\-–—]?\s*/i;
    function argomentiProgramma(testo) {
        const argomenti = [], esclusi = [], capitoli = new Set();
        let salta = false;
        const capRe = /\b(?:cap(?:itol[oi])?|chapters?|ch)\.?\s*(\d{1,3}(?:\s*(?:[-–,]|e|and|to|a)\s*\d{1,3})*)/gi;
        for (const r0 of String(testo || '').slice(0, 20000).split(/\r?\n/)) {
            let r = r0.replace(/\s+/g, ' ').trim();
            if (!r)
                continue;
            const t = senzaAccenti(r).replace(/^[#*\-•·\d.)\s]+/, '');
            if (RE_SALTA.test(t) && r.length < 60) {
                salta = true;
                continue;
            }
            if (RE_CONTENUTI.test(t) && r.length < 40) {
                salta = false;
                continue;
            }
            if (salta)
                continue;
            const via = RE_ESCLUSI.test(t), dove = via ? esclusi : argomenti;
            if (via)
                r = r.replace(/^[^:]*:\s*/, '');
            if (!via)
                for (const m of r.matchAll(capRe)) {
                    const nums = m[1].split(/\s*(?:,|\be\b|\band\b)\s*/i);
                    for (const n of nums) {
                        const q = /(\d+)\s*(?:[-–]|to|a)\s*(\d+)/.exec(n);
                        if (q) {
                            for (let k = +q[1]; k <= Math.min(+q[2], +q[1] + 50); k++)
                                capitoli.add(k);
                        }
                        else if (/^\d+$/.test(n.trim()))
                            capitoli.add(+n.trim());
                    }
                }
            r = r.replace(capRe, ' ').replace(/\s+/g, ' ').trim().replace(/^[-•*·▪◦–—]\s*/, '').replace(/^\(?\d{1,2}(?:\.\d{1,2})*[.)]?\s+/, '').replace(RE_ETICHETTA, '');
            const pezzi = r.split(/\s*[;,•]\s*|\s+[-–—]\s+|:\s+/).map(x => x.replace(/[.\s]+$/, '').trim()).filter(x => radici(x).size);
            for (const p of pezzi)
                if (p.length <= 120 && !dove.includes(p))
                    dove.push(p);
        }
        return { argomenti: argomenti.slice(0, 300), capitoli: Array.from(capitoli).sort((a, b) => a - b), esclusi: esclusi.slice(0, 100) };
    }
    function abbinaProgramma(testo, unita) {
        const { argomenti, capitoli, esclusi } = argomentiProgramma(testo);
        const vuoto = { applicato: false, argomenti: argomenti.length, tenute: unita.map(u => u.uid), escluse: [], nonTrovati: [] };
        if (!argomenti.length && !capitoli.length)
            return { ...vuoto, motivo: 'nessun argomento riconosciuto nel programma' };
        const ru = unita.map(u => radici([u.titolo.replace(/\(introduzione\)/i, ''), u.sezione || '', ...(u.concettiChiave || [])].join(' ')));
        const tenute = new Set(), trovati = new Set(), via = new Set();
        const df = new Map();
        ru.forEach(s => s.forEach(x => df.set(x, (df.get(x) || 0) + 1)));
        const generica = (x) => unita.length >= 8 && (df.get(x) || 0) > unita.length * 0.2;
        const rt = unita.map(u => radici([u.titolo.replace(/\(introduzione\)/i, ''), ...(u.concettiChiave || [])].join(' ')));
        const rs = unita.map(u => radici(u.sezione || ''));
        const conta = (a, r) => {
            const ra = radici(a), dist = Array.from(ra).filter(x => !generica(x));
            if (!dist.length) {
                let c = 0;
                ra.forEach(x => { if (r.has(x))
                    c++; });
                return c && c === ra.size ? c * 10 : 0;
            }
            let c = 0, g = 0;
            dist.forEach(x => { if (r.has(x))
                c++; });
            ra.forEach(x => { if (generica(x) && r.has(x))
                g++; });
            return c && (c * 2 >= dist.length || c >= 2) ? c * 10 + g : 0;
        };
        const punti = (a, i) => {
            const ra = radici(a);
            if (rs[i].size && ra.size && Array.from(ra).every(x => rs[i].has(x)))
                return ra.size * 10;
            return conta(a, Array.from(ra).some(x => rt[i].has(x)) ? ru[i] : rt[i]);
        };
        const puntiVia = (a, i) => conta(a, ru[i]);
        unita.forEach((u, i) => { const e = Math.max(0, ...esclusi.map(a => puntiVia(a, i))); if (e && e >= Math.max(0, ...argomenti.map(a => punti(a, i))))
            via.add(u.uid); });
        unita.forEach(u => { const c = parseInt(String(u.num || '').split('.')[0], 10); if (capitoli.length && /^\d/.test(String(u.num || '')) && capitoli.includes(c))
            tenute.add(u.uid); });
        for (const a of argomenti)
            unita.forEach((u, i) => { if (punti(a, i)) {
                trovati.add(a);
                if (!via.has(u.uid))
                    tenute.add(u.uid);
            } });
        via.forEach(x => tenute.delete(x));
        const nonTrovati = argomenti.filter(a => !trovati.has(a));
        const quota = argomenti.length ? trovati.size / argomenti.length : 1;
        if (!tenute.size || (argomenti.length && quota < 0.3 && !capitoli.length))
            return { ...vuoto, nonTrovati, motivo: 'programma non abbinato all’indice (' + trovati.size + '/' + argomenti.length + ' argomenti): piano completo' };
        return { applicato: true, argomenti: argomenti.length, tenute: unita.filter(u => tenute.has(u.uid)).map(u => u.uid),
            escluse: unita.filter(u => !tenute.has(u.uid)).map(u => u.titolo), nonTrovati };
    }
    return { argomentiProgramma, abbinaProgramma };
})();
