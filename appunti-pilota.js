"use strict";
const AppuntiPilota = (() => {
    function testo(v) {
        const b = v.querySelector('.appunto-barra');
        if (!b || b.classList.contains('mp'))
            return;
        b.classList.add('mp');
    }
    return {
        aggancia(v) {
            const tutto = () => testo(v);
            tutto();
            new MutationObserver(tutto).observe(v, { childList: true, subtree: true });
        },
    };
})();

const AppuntoAperto = (() => {
    const firma = (m) => manoVuota(m) ? '' : JSON.stringify(m, (k, v) => k === 's' && typeof v === 'string' && v.startsWith('data:') ? Allegati.rifDi(v) : v);
    const campi = (x) => ({ titolo: x.titolo, testo: x.testo, riassunto: x.riassunto || '', mano: firma(x.mano) });
    const segue = (v, t, i) => {
        const n = Math.min(v.length, t.length);
        let a = 0, z = 0;
        while (a < n && v[a] === t[a])
            a++;
        while (z < n - a && v[v.length - 1 - z] === t[t.length - 1 - z])
            z++;
        if (i <= a)
            return i;
        if (i >= v.length - z)
            return i + t.length - v.length;
        for (const k of [80, 30, 12, 5]) {
            const s = Math.min(k, i), j = t.indexOf(v.slice(i - s, i + k));
            if (j >= 0)
                return j + s;
        }
        return Math.min(i, t.length - z);
    };
    function segui(o) {
        const { ap } = o, p0 = o.pagina();
        let base = campi(o.era), vista = o.era.updatedAt, foglio = p0 ? base.mano : '', penna = 0;
        const giu = () => Date.now() - penna < 15e3;
        function riprendi() {
            const x = Stato.prendi(ap.id);
            if (!x || x.updatedAt === vista)
                return;
            const l = campi(x), qui = campi(ap), sue = {};
            let due = false;
            for (const k of ['titolo', 'testo', 'riassunto', 'mano']) {
                const mio = qui[k] !== base[k] && l[k] !== qui[k];
                sue[k] = (mio ? ap : x)[k];
                if (mio && l[k] !== base[k])
                    due = true;
            }
            const step = ap.sub !== x.sub && o.sospeso() ? { sub: ap.sub, micro: ap.micro, subMano: ap.subMano } : {}, ricarica = o.pagina() && sue.mano === x.mano && l.mano !== base.mano;
            Object.assign(ap, x, sue, step);
            vista = x.updatedAt;
            base = l;
            if (due && Stato.altraVersione(ap, x))
                avviso('Questo appunto è cambiato anche su un altro dispositivo. Qui resta il tuo; l’altra versione è negli Appunti: «' + x.titolo.slice(0, 40) + ' (altra versione…)».', 12000);
            if (ricarica)
                o.apriPagina();
            o.caselle.forEach((c, k) => {
                const t = [ap.titolo, ap.testo, ap.riassunto || ''][k], v = c.value;
                if (v.trim() === t.trim())
                    return;
                const i = segue(v, t, c.selectionStart || 0), f = segue(v, t, c.selectionEnd || 0);
                c.value = t;
                if (document.activeElement === c)
                    c.setSelectionRange(i, f);
            });
        }
        const arriva = () => { if (!o.sospeso() && !giu()) {
            riprendi();
            o.dopo();
        } };
        o.zona.addEventListener('pointerdown', () => { penna = Date.now(); }, true);
        for (const e of ['pointerup', 'pointercancel'])
            addEventListener(e, () => { if (penna) {
                penna = 0;
                setTimeout(arriva);
            } }, { capture: true, signal: o.segnale });
        o.segnale.addEventListener('abort', Stato.ascolta(arriva));
        setTimeout(arriva);
        return {
            riprendi,
            aspetta: () => giu() && (Stato.prendi(ap.id)?.updatedAt ?? vista) !== vista,
            mano: (d) => firma(d) !== foglio,
            foglio: (d) => { foglio = firma(d); },
            salvato(d) { base = campi(ap); vista = ap.updatedAt; if (d)
                foglio = firma(d); },
        };
    }
    return { segui };
})();
