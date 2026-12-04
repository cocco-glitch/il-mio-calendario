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
    function righeDi(pagine) {
        const out = [];
        for (const t of pagine) {
            const v = Pianificatore.righeIndice(t, false, true).filter(x => x.pagina != null);
            if (v.length < 3)
                continue;
            const righe = t.split(/\r?\n/).map(r => r.replace(/\s+/g, ' ').trim());
            const pag = v.map(x => ({ ...x, pagina: x.pagina, numerata: righe.some(r => { const i = r.indexOf(x.titolo.slice(0, 8)); return i > 0 && new RegExp('(^|\\s|§)' + esc(x.num) + '[.)]?\\s*[-–—:]?\\s*$', 'i').test(r.slice(0, i)); }) }));
            if (!pag.some(x => x.numerata) && sale(pag) < 0.75)
                continue;
            out.push(...pag);
        }
        return out;
    }
    function scegli(gruppi) {
        const punti = (r) => r.filter(x => x.numerata).length * 10 + sale(r);
        let v = gruppi.map(righeDi).filter(r => r.length >= 3).sort((a, b) => punti(b) - punti(a))[0] || [];
        const num = v.filter(x => x.numerata), conNum = num.length >= 3;
        if (conNum && num.length * 2 >= v.length)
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
        return v.map(x => ({ capitolo: (x.num + ' ' + x.titolo).trim(), pagina: x.pagina }));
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
        return { dubbie, mancanti, doppie };
    }
    return { scegli, daTesto, fine, vecchio, controlla };
})();
