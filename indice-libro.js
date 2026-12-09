"use strict";
const IndiceArgomenti = (() => {
    const esc = (t) => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const arabo = (n) => /^\d+(\.\d+)*$/.test(n);
    const numero = (v) => (/^\s*(\d+(?:\.\d+)*)\s/.exec(v.capitolo) || ['', ''])[1];
    const sale = (v) => v.length < 2 ? 1 : v.slice(1).filter((x, i) => x.pagina >= v[i].pagina).length / (v.length - 1);
    function confronta(a, b) {
        const x = a.split('.').map(Number), y = b.split('.').map(Number);
        for (let i = 0; i < Math.max(x.length, y.length); i++) {
            if (x[i] == null)
                return -1;
            if (y[i] == null)
                return 1;
            if (x[i] !== y[i])
                return x[i] - y[i];
        }
        return 0;
    }
    const CAP = /^(?:capitolo|cap\.|chapter|unit[àa]|modulo|lezione|lesson)\s+(\d{1,2}|[IVXL]{1,5})\b[.:–—-]?\s*/i, PUNTO = /^[❱›»•▪■►▶]\s*/;
    const ROM = { I: 1, V: 5, X: 10, L: 50 };
    const daRomano = (s) => /^\d+$/.test(s) ? +s : [...s.toUpperCase()].reduce((t, c, i, a) => t + (ROM[c] < (ROM[a[i + 1]] || 0) ? -ROM[c] : ROM[c]), 0);
    function prepara(pagine) {
        const tutto = pagine.join('\n'), numerato = (tutto.match(/^\s*\d{1,2}\.\d{1,2}\s/gm) || []).length >= 3, punti = /^\s*[❱›»•▪■►▶]/m.test(tutto);
        let cap = 0, sez = 0, sub = 0;
        const voce = (r, punto) => {
            const c = CAP.exec(r);
            if (c) {
                cap = daRomano(c[1]);
                sez = sub = 0;
                return cap + ' ' + r.slice(c[0].length);
            }
            if (!cap || numerato || /^\d+\.\d/.test(r) || !/\s\d{1,4}$/.test(r))
                return r;
            const n = /^(\d{1,2})[.)]?\s+(?=\D)/.exec(r);
            if (n) {
                sez = +n[1];
                sub = 0;
                return cap + '.' + sez + ' ' + r.slice(n[0].length);
            }
            if (punto || !punti || !sez) {
                sez++;
                sub = 0;
                return cap + '.' + sez + ' ' + r;
            }
            return cap + '.' + sez + '.' + ++sub + ' ' + r;
        };
        return pagine.map(t => {
            const out = [];
            let attesa = [], punto = false, qr = false;
            const svuota = () => { attesa.forEach(r => out.push(voce(r, false))); attesa = []; };
            for (const r0 of t.split(/\r?\n/)) {
                let r = r0.replace(/\s+/g, ' ').trim();
                if (!r || /\d:\d\d$|\.indd\b/i.test(r) || /^(?:[IVXLC\d]+ )?(?:indice(?: generale| dei contenuti)?|sommario|contents)(?: [IVXLC\d]+)?$/i.test(r))
                    continue;
                if (/\s\d{1,4} CAPITOLO \d{1,2}$|^CAPITOLO \d{1,2} \d{1,4}\s/.test(r) || /^QR ?\d/.test(r) && (qr = true)) {
                    svuota();
                    continue;
                }
                const p = PUNTO.test(r);
                r = r.replace(PUNTO, '');
                if (qr && !p && !CAP.test(r) && !/\s\d{1,4}$/.test(r))
                    continue;
                qr = false;
                if (p || CAP.test(r) || /^\d{1,2}(?:\.\d{1,2})*[.)]?\s/.test(r) || /^[A-Z]\.\s/.test(r) || attesa.length > 2) {
                    svuota();
                    punto = p;
                }
                if (/^\d{1,4}$/.test(r) && !attesa.length)
                    continue;
                attesa.push(r);
                const j = attesa.reduce((a, b) => /-$/.test(a) ? a + b : a + ' ' + b);
                if (/\s\d{1,4}$/.test(j) && j.replace(CAP, '')) {
                    out.push(voce(j, punto));
                    attesa = [];
                    punto = false;
                }
            }
            svuota();
            return out.join('\n');
        });
    }
    function righeDi(pagine) {
        const file = [];
        let ultima = -9;
        prepara(pagine).forEach((t, n) => {
            const v = Pianificatore.righeIndice(t, false, true).filter(x => x.pagina != null);
            if (v.length < 3)
                return;
            const righe = t.split(/\r?\n/).map(r => r.replace(/\s+/g, ' ').trim());
            const pag = v.map(x => ({ ...x, pagina: x.pagina, numerata: righe.some(r => { const i = r.indexOf(x.titolo.slice(0, 8)); return i > 0 && new RegExp('(^|\\s|§)' + esc(x.num) + '[.)]?\\s*[-–—:]?\\s*$', 'i').test(r.slice(0, i)); }) }));
            if (!pag.some(x => x.numerata) && sale(pag) < 0.75)
                return;
            if (n - ultima > 2)
                file.push([]);
            file[file.length - 1].push(...pag);
            ultima = n;
        });
        return file.sort((a, b) => b.length - a.length)[0] || [];
    }
    function scegli(gruppi) {
        const punti = (r) => r.filter(x => x.numerata).length * 10 + sale(r);
        let v = gruppi.map(righeDi).filter(r => r.length >= 3).sort((a, b) => punti(b) - punti(a))[0] || [];
        const num = v.filter(x => x.numerata), conNum = num.length >= 3;
        if (conNum && (num.length * 2 >= v.length || num.filter(x => /^\d+\.\d/.test(x.num)).length >= 3))
            v = num;
        const visti = new Set();
        v = v.filter(x => { const k = conNum ? x.num : x.num + '|' + x.titolo + '|' + x.pagina; if (visti.has(k))
            return false; visti.add(k); return true; });
        if (conNum) {
            const ar = v.filter(x => arabo(x.num));
            if (ar.length >= 3)
                v = ar.filter(x => !ar.some(y => y.num.startsWith(x.num + '.')))
                    .map((x, i) => ({ x, i })).sort((a, b) => confronta(a.x.num, b.x.num) || a.i - b.i).map(o => o.x);
        }
        return v.map(x => ({ capitolo: (conNum ? x.num + ' ' + x.titolo : x.titolo).trim(), pagina: x.pagina }));
    }
    function daTesto(testo) {
        const v = scegli([[testo]]);
        return v.length ? v : Pianificatore.righeIndice(testo).filter(x => x.pagina != null).map(x => ({ capitolo: x.num + ' ' + x.titolo, pagina: x.pagina }));
    }
    function fine(indice, i) {
        const a = parseInt(String(indice[i].pagina), 10), b = indice[i + 1] ? parseInt(String(indice[i + 1].pagina), 10) : NaN;
        return a > 0 && b > a && /^\d+$/.test(String(indice[i].pagina)) ? b - 1 : indice[i].pagina;
    }
    const vecchio = (indice) => { const n = indice.map(numero).filter(Boolean); return n.some(x => n.some(y => y.startsWith(x + '.'))); };
    function controlla(indice) {
        const pag = indice.map(v => parseInt(String(v.pagina), 10)), n = pag.length, lun = Array(n).fill(1), da = Array(n).fill(-1);
        let ult = -1;
        for (let i = 0; i < n; i++) {
            if (isNaN(pag[i]))
                continue;
            for (let j = 0; j < i; j++)
                if (!isNaN(pag[j]) && pag[j] <= pag[i] && lun[j] + 1 > lun[i]) {
                    lun[i] = lun[j] + 1;
                    da[i] = j;
                }
            if (ult < 0 || lun[i] > lun[ult] || lun[i] === lun[ult] && pag[i] < pag[ult])
                ult = i;
        }
        const buone = new Set();
        for (let i = ult; i >= 0; i = da[i])
            buone.add(i);
        const dubbie = new Set();
        pag.forEach((p, i) => { if (!isNaN(p) && !buone.has(i))
            dubbie.add(i); });
        const ultimo = {}, mancanti = [];
        for (const v of indice) {
            const parti = numero(v).split('.').filter(Boolean);
            parti.forEach((_, d) => {
                const padre = parti.slice(0, d).join('.'), k = +parti[d], prima = ultimo[padre] ?? (d ? 0 : undefined);
                if (prima != null)
                    for (let x = prima + 1; x < k && mancanti.length < 12; x++)
                        mancanti.push((padre ? padre + '.' : '') + x);
                ultimo[padre] = Math.max(prima ?? 0, k);
            });
        }
        const doppie = new Set(), primo = {};
        indice.forEach((v, i) => {
            const k = numero(v) || v.capitolo.trim().toLowerCase() + '|' + v.pagina, j = primo[k];
            if (j == null) {
                primo[k] = i;
                return;
            }
            if (dubbie.has(j) && !dubbie.has(i)) {
                doppie.add(j);
                primo[k] = i;
            }
            else
                doppie.add(i);
        });
        doppie.forEach(i => dubbie.delete(i));
        const quante = indice.map((v, i) => { const a = parseInt(String(v.pagina), 10), b = parseInt(String(fine(indice, i)), 10); return a > 0 && b >= a ? b - a + 1 : 0; });
        const med = quante.filter(Boolean).sort((a, b) => a - b), m = med[med.length >> 1] || 1, lunghe = new Set();
        quante.forEach((x, i) => { if (x > 25 && x > 3 * m && ![i, i + 1].some(j => dubbie.has(j) || doppie.has(j)))
            lunghe.add(i); });
        return { dubbie, mancanti, doppie, lunghe, quante };
    }
    function controllaPagina(indice, i, t) {
        if (!/^(\d{1,4}|[ivxlcdm]{1,8})$/i.test(t))
            return 'Scrivi la pagina in cifre (es. 35) o in romani (es. xii).';
        const cifre = (p) => /^\d+$/.test(String(p)), a = indice[i - 1], b = indice[i + 1];
        return a && b && cifre(a.pagina) === cifre(b.pagina) && cifre(a.pagina) !== cifre(t) ? 'Gli argomenti vicini hanno pagine in ' + (cifre(t) ? 'romani' : 'cifre') + ': scrivila così.' : '';
    }
    return { scegli, daTesto, fine, vecchio, controlla, controllaPagina };
})();
